#!/bin/bash
# mechanarium.sh [parties] : engendre les parties du Mechanarium en parallele, puis reunit les reperes
cd "$(dirname "$0")"; export PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; D=sortie/mechanarium; mkdir -p $D
printf '%s\n' ${@:-nef croisee choeur feu rangs salles coeur} | xargs -P 4 -I{} sh -c "nice -n 19 python mechanarium.py $D {} 2>&1 | tail -1 | cut -c1-300"
python mechanarium.py $D fusion $D/reperes.json
