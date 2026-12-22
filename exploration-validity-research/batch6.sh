#!/bin/bash
cd $SCRATCH/validity
export START=base
for c in base vw1 vw10; do ./run.sh fine.py $c 1000 stall 2>&1 | tail -1; done
for n in 200 400; do for c in base vw1 vw10; do ./run.sh fine.py $c $n 2>&1 | tail -1; done; done
unset START
PROTO=p1 ./proto.sh
