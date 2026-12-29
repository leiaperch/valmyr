#!/bin/bash
# cuire_faubourgs.sh : cuit la lumiere indirecte des Faubourgs (crepuscule froid, soleil rouge derriere le colosse), copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=21,24
D=sortie/faubourgs; A=../../Assets/_Project/Art/Decor
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b ${FILS:+-t $FILS} --factory-startup -P cuisson.py -- "$(pwd -W)/$D" faubourgs.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/faubourgs.cuit.vmsh || exit 1
python installer_faubourgs.py $D/faubourgs.cuit.vmsh $A/faubourgs.vmsh || exit 1; echo COPIE
