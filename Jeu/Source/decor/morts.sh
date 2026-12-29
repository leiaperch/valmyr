#!/bin/bash
# morts.sh : construit les cinq morts et les poses figees, puis leur planche d'apercu.
cd "$(dirname "$0")"; A=$(cygpath -m "$PWD/../../Assets/_Project/Art"); D="$(pwd -W)/sortie/morts"; T="$(cygpath -m "${1:-$TEMP/vb}")"
export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user"
B(){ "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P "$@" 2>&1 | grep -E "^MORT|Error|poses|line "; }
B morts.py -- "$A" "$D" 0 1 2 & B morts.py -- "$A" "$D" 3 4 & B morts.py -- "$A" "$D" poses & wait
for m in marche poses; do B apercu_morts.py -- "$D" "$A" "$T/m_$m.png" $m & done; wait
python -c "
from PIL import Image;t='$T/';W=Image.new('RGB',(1500,1120));[W.paste(Image.open(t+f'm_{m}.png').convert('RGB'),(0,560*i)) for i,m in enumerate(('marche','poses'))];W.save(t+'m.jpg',quality=88)"
