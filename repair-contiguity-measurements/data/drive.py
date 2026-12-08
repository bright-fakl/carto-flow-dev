"""Run the matrix of Voronoi runs for base (origin/main) and patch; write data/voronoi_runs.jsonl.

Each run is a subprocess with a 300 s limit.  base uses measurements/c7/base/src, patch uses src.
"""

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = "/home/fakl/carto-flow/.venv/bin/python"
SRC = {"base": ROOT / "measurements/c7/base/src", "patch": ROOT / "src"}
OUT = ROOT / "measurements/c7/data/voronoi_runs.jsonl"
CONT = ["europe", "africa", "asia", "south_america", "north_america"]

jobs = []  # (input, mode, premorph, weighted, grouping, seed)
# post-hoc repair, weighted by population
jobs.append(("us_states", "posthoc", 0, 1, "natural", 0))
for s in range(4):
    jobs.append(("us_states", "posthoc", 0, 1, "kmeans6", s))
    jobs.append(("us_states", "posthoc", 0, 1, "kmeans12", s))
for c in CONT:
    for k in (3, 6):
        for s in range(3):
            jobs.append((c, "posthoc", 0, 1, f"kmeans{k}", s))
for name in ("illinois", "ma_counties"):
    for k in (3, 5):
        for s in range(3):
            jobs.append((name, "posthoc", 0, 1, f"kmeans{k}", s))
jobs.append(("us_districts", "posthoc", 0, 1, "natural", 0))
for k in (30, 60):
    for s in range(2):
        jobs.append(("us_districts", "posthoc", 0, 1, f"kmeans{k}", s))
jobs.append(("us_counties", "posthoc", 0, 1, "natural", 0))
# unweighted
for inp, g in (("us_states", "natural"), ("us_districts", "natural"), ("illinois", "kmeans5"), ("europe", "kmeans6")):
    jobs.append((inp, "posthoc", 0, 0, g, 0))
# pre-morphing
for inp, g, s in (
    [("us_states", "natural", 0)]
    + [("us_states", "kmeans6", s) for s in range(3)]
    + [(c, "kmeans6", s) for c in CONT for s in range(2)]
    + [("illinois", "kmeans5", s) for s in range(2)]
    + [("ma_counties", "kmeans5", s) for s in range(2)]
    + [("us_districts", "natural", 0)]
):
    jobs.append((inp, "posthoc", 1, 1, g, s))
# online (fix_topology every 5, contiguity stage only)
for inp, g, s in (
    [("us_states", "natural", 0)]
    + [("us_states", "kmeans6", s) for s in range(3)]
    + [(c, "kmeans6", s) for c in CONT for s in range(2)]
    + [("illinois", "kmeans5", s) for s in range(2)]
    + [("ma_counties", "kmeans5", s) for s in range(2)]
    + [("us_districts", "natural", 0)]
    + [("us_districts", "kmeans30", 0)]
):
    jobs.append((inp, "online", 0, 0, g, s))  # unweighted: the documented use of fix_topology

only = sys.argv[1] if len(sys.argv) > 1 else None
if only:
    jobs = [j for j in jobs if j[0] == only or j[1] == only]


def run(job):
    rows = []
    for version in ("base", "patch"):
        env = dict(os.environ, PYTHONPATH=str(SRC[version]), MPLBACKEND="Agg")
        cmd = [PY, str(ROOT / "measurements/c7/run_one.py"), *map(str, job)]
        t = time.perf_counter()
        try:
            p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=300)
            line = [ln for ln in p.stdout.splitlines() if ln.startswith("RESULT ")]
            rec = json.loads(line[0][7:]) if line else {"error": (p.stderr or p.stdout)[-400:]}
        except subprocess.TimeoutExpired:
            rec = {"error": "timeout 300 s"}
        rec.update(version=version, job=list(job), wall=time.perf_counter() - t)
        rows.append(rec)
    with open(OUT, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return job


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        for j in ex.map(run, jobs):
            print("done", j, flush=True)
