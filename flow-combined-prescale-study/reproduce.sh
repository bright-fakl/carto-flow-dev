#!/bin/sh
# Regenerates every number and figure of this page. Run from this directory; it takes about 20 minutes.
# Needs the sibling directory ../flow-prescale-study. CARTO_FLOW is the carto-flow checkout.
set -e
run() { echo "== $*"; uv run --project "${CARTO_FLOW:-../../carto-flow}" python "$@" 2>&1 | grep -v UserWarn || true; }

run time_us.py                       # test 1
run nocheck.py nocheck.pkl           # test 2
run cutoff.py                        # test 2
run run.py                           # test 3
run fig_blend.py
run run_push.py                      # test 4
run fig_push.py
run bench.py rigid all               # test 5
run bench.py blend all
run fig_optimized.py
run combs.py                         # test 6
run chk.py
run fig_combs.py
run trace.py                         # test 7
run fig_trace.py
run fig_fields.py
run run_comb.py us,world,syn0,syn1,syn2,syn3 "plain,two-stage,combined 0.02"      # test 8
cp comb_us_world_syn0_syn1_syn2_syn3.pkl comb_final.pkl
run run_comb.py world "combined 0.01 push,combined 0.02 push"
cp comb_world.pkl comb_push.pkl
run push_long.py
run fig_combined.py
run run_gated.py syn0,syn1,syn2,syn3,us,world "combined 0.02 tau 0.5,combined 0.02 tau 0.25"   # test 9
run fig_gated.py
run run_gauss.py syn0,syn1,syn2,syn3,us,world   # test 10
ls ./*.png
