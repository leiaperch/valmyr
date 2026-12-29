#!/bin/bash
# argile.sh a.npz[,b.npz] sortie.jpg colonnes vue=... : planche d'argile
D=$(mktemp -d -p sortie/pic); F=$1; O=$2; N=$3; shift 3
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P argile.py -- "$F" "$D" "$@" 2>&1 | grep -E "Error|error|line "
python - "$D" "$O" "$N" "$@" <<'P'
import sys
from PIL import Image
D,O,N=sys.argv[1],sys.argv[2],int(sys.argv[3]); L=[x.split('=')[0] for x in sys.argv[4:]]; W=Image.new('RGB',(N*640,-(-len(L)//N)*480))
for i,n in enumerate(L): W.paste(Image.open(f'{D}/{n}.png').convert('RGB').resize((640,480)),(i%N*640,i//N*480))
W.save(O,quality=85)
P
rm -r "$D"
