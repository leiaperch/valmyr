#!/bin/bash
# cuire_paludes.sh : cuit la lumiere indirecte des Paludes (crepuscule froid, incendie rasant au nord-est), copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=8,37
D=sortie/paludes; A=../../Assets/_Project/Art/Decor
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P cuisson.py -- "$(pwd -W)/$D" paludes.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/paludes.cuit.vmsh || exit 1
python installer_paludes.py $D/paludes.cuit.vmsh $A/paludes.vmsh || exit 1; echo COPIE
