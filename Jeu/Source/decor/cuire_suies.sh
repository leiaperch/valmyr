#!/bin/bash
# cuire_suies.sh [cible] [decor en plus] : cuit la lumiere indirecte des Suies (soleil rouge bas au nord-ouest). Sans argument : le quartier, avec la cathedrale et la tete comme obstacles.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=12,-24
D=sortie/suies; c=${1:-suies.vmsh}
nice -n 19 "/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b ${FILS:+-t $FILS} --factory-startup -P cuisson.py -- "$(pwd -W)/$D" "$c" "${2:-cathedrale.vmsh,tete.vmsh}" 2>&1 | grep -E "^CUIT|Error|line "
for f in ${c//,/ }; do python comble.py $D/${f%.vmsh}.cuit.vmsh; done; echo CUIT-FINI $c
