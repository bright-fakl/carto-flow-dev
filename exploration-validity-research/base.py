import sys; sys.path.insert(0, "$SCRATCH/validity")
import os, harness
print(harness.carto_flow.__file__)
harness.run(sys.argv[1] if len(sys.argv) > 1 else "county", int(sys.argv[2]) if len(sys.argv) > 2 else 1000, os.environ.get("LABEL", "baseline"))
