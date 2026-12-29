#!/bin/bash
# unity.sh <methode> <journal> : lance une methode d'edition sans ouvrir l'editeur, puis resume le journal.
J="C:/Users/leiap/Documents/Projets/Valmyr/Jeu"; L="$J/Logs/$2.log"; mkdir -p "$J/Logs"
"/c/Program Files/Unity/Hub/Editor/6000.0.85f2/Editor/Unity.exe" -batchmode -accept-apiupdate -quit -projectPath "$J" -executeMethod "$1" -logFile "$L"
echo "code $?"; grep -E "error CS|^\[Valmyr\]|Exception|Shader error|error:|Aborting|No valid Unity" "$L" | sort | uniq -c | sort -rn | head -${3:-40}
