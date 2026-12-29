#!/bin/bash
# cuire.sh : cuit la lumiere indirecte de l'auberge et des attables, comble les sommets enfouis, copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user"
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P cuisson.py -- "$(pwd -W)/sortie" auberge.vmsh,assises.vmsh route.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py sortie/auberge.cuit.vmsh sortie/assises.cuit.vmsh || exit 1
for n in auberge assises; do cp sortie/$n.cuit.vmsh ../../Assets/_Project/Art/Decor/$n.vmsh; done; echo COPIE
