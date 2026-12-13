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
run run_components.py              # test 39
run run_components.py extent
for g in 256 512 1024; do          # tests 40, 41
  for c in world us; do
    run run_comp.py $c off_$g off=true grid=$g
    run run_comp.py $c flow_$g grid=$g
    run run_comp.py $c flow_${g}_deliv grid=$g delivered=true
  done
done
run run_comp.py us flow_total_256 grid=256 width=total
run run_comp.py us flow_total_1024 grid=1024 width=total
run run_comp.py world flow_384 grid=384
run run_comp.py world flow_256_w300 grid=256 width=300000
run run_comp.py world flow_256_w500 grid=256 width=500000
run run_comp.py world flow_256_noreach grid=256 reach=0
for v in 1 2; do run run_comp.py world flow_256_clip$v grid=256 clip=$v; done
for v in 0.5 0.75 0.9; do
  run run_comp.py world flow_256_s$v grid=256 strength=$v
  run run_comp.py world flow_256_rem$v grid=256 remove=$v
done
run diag.py world comp_world_flow_256.pkl comp_world_flow_512.pkl comp_world_off_256.pkl
run run_ladder.py world 256 512    # test 42
run run_ladder.py world 128 256 512
run run_ladder.py world 256 512 delivered
run run_ladder.py world 384 768 delivered
run run_ladder.py world 512 1024 delivered
for s in synthetic degenerate; do for g in 256 1024; do run run_synth.py $s $g; done; done   # tests 43, 44
for s in parts share delivered; do run run_synth.py $s 1024; done
for g in 256 512; do               # test 45
  run run_sphere.py off grid$g
  run run_sphere.py log poly keep follow2000 grid$g
done
run run_comp.py counties off_1024_long off=true grid=1024                        # test 46
run run_comp.py counties flow_1024_long grid=1024 delivered=true
run run_comp.py counties flow_1024_total_deliv grid=1024 width=total delivered=true n_iter=600
run run_comp.py counties flow_512_deliv grid=512 delivered=true n_iter=600
run run_misc.py counties off_1024_long flow_1024_long flow_1024_total_deliv
run run_prescale.py world 512      # test 47
run run_prescale.py us 512
run run_misc.py second             # test 48
run run_misc.py mod
run run_time.py
run fig_phase1.py
ls ./*.png
