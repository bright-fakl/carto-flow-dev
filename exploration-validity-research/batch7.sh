#!/bin/bash
cd $SCRATCH/validity
for n in 200 400 800; do for c in base vw1 vw10; do ./run.sh fine.py $c $n 2>&1 | tail -1 | cut -c1-200; done; done
