#!/bin/bash
# Corps d'Uzhrael a une finesse donnee : uzhrael.sh <pas du corps> <pas de la tete> <nom>
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user"
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P uzhrael_corps.py -- "sortie/pic/$3.npz" "$1" "$2" 2>&1 | grep -E "Error|error|line|quads|grille"
