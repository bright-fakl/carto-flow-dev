#!/bin/bash
# Follow-up runs in parallel: calibration at low strength (outline weight 1) and a stronger outline pull (30).
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
rm -f data/extra_*.jsonl
for d in us ny africa europe; do
  timeout 1500 uv run --project /home/fakl/carto-flow python -u extra.py $d 1 0.003,0.01,0.03 > data/logs/extra_${d}_1.log 2>&1 &
  timeout 1500 uv run --project /home/fakl/carto-flow python -u extra.py $d 30 0.1,1.0 > data/logs/extra_${d}_30.log 2>&1 &
done
timeout 1500 uv run --project /home/fakl/carto-flow python -u resolution.py us > data/logs/resolution_us.log 2>&1 &
wait
