exec(open(S + "/cases.py").read().split("cases = []")[0])
import carto_flow.flow_cartogram.algorithm as alg
Base = ss.StepController
class Rec(Base):
    log = []
    def __init__(s, *a, **k):
        super().__init__(*a, **k); s.fr = []; s.er = []; Rec.log.append(s)
    def update(s, e, score):
        s.er.append(float(np.max(np.abs(e)))); super().update(e, score); s.fr.append(s.fraction)
alg.StepController = Rec

print("== multires districts .2/.4: per level (grid status its, best err, final step fraction, first it at fraction<0.1/<0.01, max log2 at that it)")
for v in ("current", "floor1e-5", "cap1", "cap2"):
    use(v); Rec.log.clear()
    gdf = source("districts"); wf = CartogramWorkflow(gdf, "Population", options=opts("districts", 256, 0.2, (0.002, 0.004), n_iter=300))
    wf.morph_multiresolution(min_resolution=128, levels=3)
    for r, c in zip(wf.results[1:], Rec.log):
        f = np.array(c.fr); a = next((i for i in range(len(f)) if f[i] < 0.1), None); b = next((i for i in range(len(f)) if f[i] < 0.01), None)
        print(v, int(r.grid.sx), r.status.value, r.niterations, "err%", err(r.get_geometry(), gdf), "frac", f"{f[-1]:.1e}", a, b, None if a is None else f"{c.er[a]:.3f}", "start", f"{c.er[0]:.3f}", flush=True)

print("== late phase: spikes")
for v in ("current", "floor1e-5", "cap2"):
    for dt, rise in ((0.2, 0.01), (0.4, 0.01)):
        use(v); Rec.log.clear(); gdf = source("states")
        r = morph_gdf = create_flow_cartogram(gdf, "Population", options=opts("states", 256, dt, (1e-6, 1e-6), n_iter=300, stall_patience=None, snapshot_every=1, recompute_on_rise=rise))
        snaps = r.snapshots.snapshots
        t = np.array([true_errors(s.geometry, gdf["Population"]) for s in snaps])
        m = t.max(1) * 100; k = int(np.argmax(m[-50:])) + len(m) - 50; reg = int(t[k].argmax())
        valid = shapely.is_valid(np.asarray(list(snaps[k].geometry), dtype=object))
        print(v, dt, "spike it", k, f"{m[k]:.3g}%", "region", gdf.iloc[reg].get("State Name", gdf.iloc[reg].get("NAME", reg)), "area/target", f"{(1 + t[k][reg]):.2f}", "neighbors its", np.round(m[max(k-3,0):k+4], 3).tolist(), "frac", f"{Rec.log[0].fr[min(k, len(Rec.log[0].fr))-1]:.1e}", "invalid", int((~valid).sum()), "best err%", err(r.get_geometry(), gdf), "n above 1% in last 50", int((m[-50:] > 1).sum()), flush=True)
