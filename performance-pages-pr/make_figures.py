# Renders the figures of the performance pages from a local benchmark run.
# Run from a carto-flow checkout: uv run python make_figures.py
# It runs the new benchmark files (about 10 minutes), writes the JSON next to itself (not committed) and executes
# the notebooks in docs/performance/ against it in a scratch directory; the PNGs are the notebook outputs.
import base64, json, shutil, subprocess, tempfile
from pathlib import Path

root = Path.cwd()
out = Path(__file__).parent
bench = out / "benchmark_local.json"
files = ["test_voronoi_cartogram", "test_proportional_cartogram", "test_noncontiguous_cartogram",
         "test_dot_density", "test_symbol_cartogram"]
subprocess.run(["uv", "run", "pytest", *[f"benchmarks/{f}.py" for f in files], "--benchmark-enable",
                f"--benchmark-json={bench}", "-q"], cwd=root, check=True)
pages = ["voronoi", "proportional", "noncontiguous", "dot-density", "symbol-cartogram"]
with tempfile.TemporaryDirectory() as tmp:
    for p in pages:
        shutil.copy(root / "docs/performance" / f"{p}.ipynb", tmp)
    shutil.copy(bench, Path(tmp) / "benchmark_results.json")
    subprocess.run(["uv", "run", "jupyter", "nbconvert", "--execute", "--to", "notebook", "--inplace",
                    *[f"{p}.ipynb" for p in pages]], cwd=tmp, check=True)
    for p in pages:
        nb = json.loads((Path(tmp) / f"{p}.ipynb").read_text())
        k = 0
        for cell in nb["cells"]:
            for o in cell.get("outputs", []):
                if "image/png" in o.get("data", {}):
                    k += 1
                    (out / f"fig_{p}_{k}.png").write_bytes(base64.b64decode(o["data"]["image/png"]))
