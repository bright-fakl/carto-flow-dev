#!/bin/bash
cd $SCRATCH/validity
export PROTO=${PROTO:-p3} SNAP=25 SCHED=${SCHED:-600,150,400}
for cfg in ${CONFIGS}; do
  unset MSL MORPH_OPTS
  case $cfg in dt*) export MORPH_OPTS="{\"dt\":${cfg#dt}}";; msl*) export MSL=${cfg#msl};; esac
  for m in ${METHODS:-base vw1 vw10}; do
    unset HOOK INV EVERY
    case $m in base) export HOOK=none;; inv) export HOOK=none INV=1;; vw*inv) export HOOK=vw INV=1 EVERY=$(echo ${m#vw} | sed 's/inv//');; vw*) export HOOK=vw EVERY=${m#vw};; esac
    METHOD=$m LABEL=${PROTO}_${cfg}_$m ./run.sh runall.py county 1000 2>&1 | tail -1 | cut -c1-200
  done
done
