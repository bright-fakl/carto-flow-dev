#!/bin/bash
# Runs the sweep: one process per dataset and outline mode, in parallel; waits for all.
cd "$(dirname "$0")"
mkdir -p data/logs
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
for d in us europe africa ny; do
  for o in fixed pull free; do
    timeout 3000 uv run --project /home/fakl/carto-flow python -u run.py $d $o > data/logs/${d}_${o}.log 2>&1 &
  done
done
wait
