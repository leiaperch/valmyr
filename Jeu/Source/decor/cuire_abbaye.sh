#!/bin/bash
# cuire_abbaye.sh : cuit la lumiere indirecte de l'Abbaye (incendie a 10 degres de haut, plein est), copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=10,87
D=sortie/abbaye; A=../../Assets/_Project/Art/Decor
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P cuisson.py -- "$(pwd -W)/$D" abbaye.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/abbaye.cuit.vmsh || exit 1
cp $D/abbaye.cuit.vmsh $A/abbaye.vmsh; echo COPIE
