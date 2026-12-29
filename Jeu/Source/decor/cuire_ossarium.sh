#!/bin/bash
# cuire_ossarium.sh [cible] [decor en plus] : lumiere indirecte de la caverne. Le soleil de la cuisson est la lueur de la cite, qui tombe droit par la Fosse.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=${SOLEIL:-87,20} CIEL_SANS=Voute,Stalactites,Fosse_puits
D=sortie/ossarium; c=${1:-ossarium.vmsh}
nice -n 19 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b ${FILS:+-t $FILS} --factory-startup -P cuisson.py -- "$(pwd -W)/$D" "$c" "$2" 2>&1 | grep -E "^CUIT|Error|line "
for f in ${c//,/ }; do python comble.py $D/${f%.vmsh}.cuit.vmsh; done; echo CUIT-FINI $c
