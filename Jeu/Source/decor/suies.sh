#!/bin/bash
# suies.sh [parties] : engendre les parties des Suies en parallele, puis reunit les reperes
cd "$(dirname "$0")"; export PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; D=sortie/suies; mkdir -p $D
printf '%s\n' ${@:-fonderie rue_o rue_e ruelle place sols parvis} | xargs -P 4 -I{} sh -c "nice -n 19 python suies.py $D {} 2>&1 | tail -6"
python suies.py $D fusion $D/reperes.json
