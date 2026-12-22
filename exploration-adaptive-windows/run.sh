#!/bin/bash
export NUMBA_NUM_THREADS=8 PYTHONPATH=~/cf-validity/src
cd ~/cf-validity
S=$1; shift; exec uv run --project ~/carto-flow python $SCRATCH/validity/$S "$@"
