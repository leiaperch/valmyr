#!/bin/bash
# morts_seuls.sh : reconstruit les cinq marcheurs sans toucher aux poses figees de la salle, puis leur apercu.
cd "$(dirname "$0")"; A=$(cygpath -m "$PWD/../../Assets/_Project/Art"); D="$(pwd -W)/sortie/morts"
export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user"
B(){ "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P "$@" 2>&1 | grep -E "^MORT|Error|line "; }
B morts.py -- "$A" "$D" 0 1 & B morts.py -- "$A" "$D" 2 3 & B morts.py -- "$A" "$D" 4 & wait
B apercu_morts.py -- "$D" "$A" "$1" marche
cp "$D"/Mort?.fbx "$A/Morts/"
