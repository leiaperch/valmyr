#!/bin/bash
# cuire_pic.sh : cuit la lumiere indirecte du Pic (incendie a 13 degres de haut, azimut 66), copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=13,66
D=sortie/pic; A=../../Assets/_Project/Art/Decor
python retourne.py $D || exit 1
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P cuisson.py -- "$(pwd -W)/$D" pic.vmsh,chaines.vmsh,dieu.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/pic.cuit.vmsh $D/chaines.cuit.vmsh $D/dieu.cuit.vmsh || exit 1
for n in pic chaines dieu; do cp $D/$n.cuit.vmsh $A/$n.vmsh; done; cp $D/choc.vmsh $A/dieu_choc.vmsh; echo COPIE
