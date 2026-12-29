#!/bin/bash
# cuire_cimetiere.sh : cuit la lumiere indirecte du cimetiere (soleil rouge bas derriere la main ouverte), calcule l'ombre lointaine, copie dans le projet Unity.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user" SOLEIL=12,-13
D=sortie/cimetiere; A=../../Assets/_Project/Art/Decor
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b ${FILS:+-t $FILS} --factory-startup -P cuisson.py -- "$(pwd -W)/$D" cimetiere.vmsh mains.vmsh 2>&1 | grep -E "^CUIT|Error|line "
python comble.py $D/cimetiere.cuit.vmsh || exit 1
python installer_cimetiere.py $D/cimetiere.cuit.vmsh $A/cimetiere.vmsh $A/reperes_cimetiere.json || exit 1; python ombres.py $D/cimetiere.vmsh $A/ombre_cimetiere.bytes 12,-13 $D/mains.vmsh; echo COPIE
