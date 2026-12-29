#!/bin/bash
# cuire_mechanarium.sh [cible] [decor en plus] : lumiere indirecte. Le soleil de la cuisson est l'incendie des combles, qui tombe du nord par les voutes crevees.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=${SOLEIL:-62,4}
D=sortie/mechanarium; c=${1:-mechanarium.vmsh}
nice -n 19 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b ${FILS:+-t $FILS} --factory-startup -P cuisson.py -- "$(pwd -W)/$D" "$c" "$2" 2>&1 | grep -E "^CUIT|Error|line "
for f in ${c//,/ }; do python comble.py $D/${f%.vmsh}.cuit.vmsh; done; echo CUIT-FINI $c
