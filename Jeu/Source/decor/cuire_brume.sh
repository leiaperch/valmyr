#!/bin/bash
# cuire_brume.sh : cuit la lumiere indirecte de la Brume (jour gris du ciel, incendie noye a l'est), copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=10,87
D=sortie/brume; A=../../Assets/_Project/Art/Decor
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P cuisson.py -- "$(pwd -W)/$D" brume.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/brume.cuit.vmsh || exit 1
cp $D/brume.cuit.vmsh $A/brume.vmsh; echo COPIE
