"""Summaries of data/voronoi_runs.jsonl and data/isolated.jsonl as markdown tables."""

import json
from pathlib import Path

D = Path(__file__).resolve().parent / "data"


def f(x, nd=3):
    return "-" if x is None else f"{x:.{nd}f}"


def voronoi():
    rows = [json.loads(line) for line in open(D / "voronoi_runs.jsonl")]
    by = {}
    for r in rows:
        by.setdefault(tuple(r["job"]), {})[r["version"]] = r
    print("| input | mode | pre | w | grouping | seed | n/groups | sat before | left base | left patch | repair s base | repair s patch | total s base | total s patch | cells identical | area err base/patch (mean %) |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    stats = {"n": 0, "ident": 0, "patch_better": 0, "patch_worse": 0, "diff_same_left": 0, "err": 0}
    for job in sorted(by, key=lambda j: (j[1], j[2], j[3], j[0], j[4], j[5])):
        b, p = by[job].get("base", {}), by[job].get("patch", {})
        if "error" in b or "error" in p or not b or not p:
            print(f"| {job[0]} | {job[1]} | {job[2]} | {job[3]} | {job[4]} | {job[5]} | ERROR base={b.get('error','ok')[:60]} patch={p.get('error','ok')[:60]} |")
            stats["err"] += 1
            continue
        stats["n"] += 1
        ident = b["cells_md5"] == p["cells_md5"]
        stats["ident"] += ident
        lb, lp = b["n_sat_after"], p["n_sat_after"]
        stats["patch_better"] += lp < lb
        stats["patch_worse"] += lp > lb
        stats["diff_same_left"] += (not ident) and lp == lb
        print(
            f"| {job[0]} | {job[1]} | {job[2]} | {job[3]} | {job[4]} | {job[5]} | {b['n']}/{b['n_groups']} | "
            f"{b.get('n_sat_before', '-')} | {lb} | {lp} | {f(b['t_repair_contig'])} | {f(p['t_repair_contig'])} | "
            f"{f(b['t_total'], 1)} | {f(p['t_total'], 1)} | {'yes' if ident else 'NO'} | "
            f"{f(b.get('own_mean_area_err'))}/{f(p.get('own_mean_area_err'))} |"
        )
    print()
    print(stats)


def isolated():
    rows = [json.loads(line) for line in open(D / "isolated.jsonl")]
    n = len(rows)
    needs = [r for r in rows if r["n_disc_before"] > 0]
    ident = sum(r["same_slot"] for r in rows)
    ok_b = [r for r in rows if r["left_base"] == 0]
    ok_p = [r for r in rows if r["left_patch"] == 0]
    both_ok = [r for r in ok_b if r["left_patch"] == 0]
    print(f"instances {n}, with satellites before repair {len(needs)}")
    print(f"base fully repaired {len(ok_b)}, patch fully repaired {len(ok_p)}")
    print(f"identical slot_of {ident}/{n}; identical among base-success {sum(r['same_slot'] for r in ok_b)}/{len(ok_b)}")
    fix = [r for r in rows if r["left_base"] > 0 and r["left_patch"] == 0]
    worse = [r for r in rows if r["left_patch"] > r["left_base"] or r["extra_patch"] > r["extra_base"]]
    better = [r for r in rows if r["extra_patch"] < r["extra_base"]]
    print(f"patch fixes (base left>0, patch 0): {len(fix)}; patch worse (more left or more extra pieces): {len(worse)}; fewer extra pieces: {len(better)}")
    tb = sum(r["t_base"] for r in rows); tp = sum(r["t_patch"] for r in rows)
    print(f"total time base {tb:.1f}s patch {tp:.1f}s")
    slow = sorted(rows, key=lambda r: -r["t_base"])[:5]
    print("slowest base:", [(r["lattice"], r["k"], r["noise"], r["seed"], r["mcp"], round(r["t_base"], 2), round(r["t_patch"], 3)) for r in slow])
    slowp = sorted(rows, key=lambda r: -(r["t_patch"] - r["t_base"]))[:5]
    print("patch most slower:", [(r["lattice"], r["k"], r["noise"], r["seed"], r["mcp"], round(r["t_base"], 3), round(r["t_patch"], 3)) for r in slowp])
    print("\n| lattice | n | instances | base fixed | patch fixed | patch fixes | patch worse | identical | t base s | t patch s |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    ls = sorted({r["lattice"] for r in rows})
    for l in ls:
        rr = [r for r in rows if r["lattice"] == l]
        print(
            f"| {l} | {rr[0]['n']} | {len(rr)} | {sum(r['left_base']==0 for r in rr)} | {sum(r['left_patch']==0 for r in rr)} | "
            f"{sum(r['left_base']>0 and r['left_patch']==0 for r in rr)} | "
            f"{sum(r['left_patch']>r['left_base'] or r['extra_patch']>r['extra_base'] for r in rr)} | "
            f"{sum(r['same_slot'] for r in rr)} | {sum(r['t_base'] for r in rr):.2f} | {sum(r['t_patch'] for r in rr):.2f} |"
        )


if __name__ == "__main__":
    import sys

    (voronoi if sys.argv[1] == "voronoi" else isolated)()
