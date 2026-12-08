import draw
import lib2

P = []
for s, c, cut in [(0.3, 30, True), (1.0, 30, True), (1.0, 30, False), (1.0, 3, False), (1.0, 0, False), (1.0, 0, True)]:
    g, dt, _ = lib2.run_current("sa", strength=s, coast_weight=c, cut=cut)
    m = lib2.metrics("sa", g, dt)
    print(s, c, cut, f"t={dt:.1f} B={m['borders']/1e3:.0f} C={m['coast']/1e3:.0f} comp={m['comp']:.2f} lost={m['lost']} "
          f"gain={m['gained']} int_dev={m['int_dev']:.1f}/{m['n_int']} cw={m['coast_water']:.0f} arcfit={m['arcfit']:.4f}",
          flush=True)
    P.append((f"s={s} cw={c} cut={cut}\ncomp {m['comp']:.2f} lost {m['lost']} gain {m['gained']}", g))
draw.grid(lib2.H + "/figs/t_cur.png", P)
