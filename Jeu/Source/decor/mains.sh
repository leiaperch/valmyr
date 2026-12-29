#!/bin/bash
# mains.sh : sculpte les mains du pere, compose les deux gestes et les installe dans le projet.
cd "$(dirname "$0")"; export BLENDER_USER_RESOURCES="C:/Users/leiap/Documents/Projets/Valmyr/Jeu/Source/blender_user"; mkdir -p sortie/mains
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --factory-startup -P mains.py -- "$(pwd -W)/sortie/mains/mains.npz" 2>&1 < /dev/null | grep -E "MAIN|Error|line"
python mains_pose.py && cp sortie/mains/mains_lecture.vmsh sortie/mains/mains_reveil.vmsh ../../Assets/_Project/Art/Decor/
