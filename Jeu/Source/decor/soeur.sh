#!/bin/bash
# soeur.sh [dossier_apercu] [etapes] : construit la soeur de l'Abbaye, puis sa planche d'apercu.
cd "$(dirname "$0")"; N="${MORT:-soeur}"; A=$(cygpath -m "$PWD/../../Assets/_Project/Art"); D="$(pwd -W)/sortie/morts"; T="$(cygpath -m "${1:-$TEMP}")"
B(){ nice -n 10 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P "$@" 2>&1 | grep -E "^CORPS|^TISSU|^ETAPE|^MORT|Error|line "; }
if [ -n "$2" ]; then B soeur.py -- "$A" "$D" "$2"; else
  B soeur.py -- "$A" "$D" corps,robe; for e in mancheG mancheD; do B soeur.py -- "$A" "$D" $e & done; wait; B soeur.py -- "$A" "$D" pelerine,voile,ecrit; fi
 B apercu_soeur.py -- "$D" "$A" "$T/s_$N"
python -c "
from PIL import Image;W=Image.new('RGB',(1920,1120));[W.paste(Image.open('$T/s_${N}_%d.png'%i).convert('RGB'),(i%4*480,i//4*560)) for i in range(8)];W.save('$T/$N.jpg',quality=90)"
