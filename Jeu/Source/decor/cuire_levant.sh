#!/bin/bash
# cuire_levant.sh : lumiere indirecte de la galerie et des champs (soleil de l'aube), carte d'ombre, copie dans Unity
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=6.5,86
D=sortie/levant; A=../../Assets/_Project/Art/Decor
nice -n 19 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b ${FILS:+-t $FILS} --factory-startup -P cuisson.py -- "$(pwd -W)/$D" levant.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/levant.cuit.vmsh || exit 1; python installer_levant.py $D/levant.cuit.vmsh $A/levant.vmsh $A/reperes_levant.json || exit 1
CADRE=-20,-110 python ombres.py $D/levant.vmsh $A/ombre_levant.bytes 6.5,86; echo CUIT-FINI
