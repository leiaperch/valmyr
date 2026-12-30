#!/bin/bash
# essai.sh <dossier> <options> : lance l'application en fenetre avec ses essais integres (son coupe), 170 s au plus.
S="$1"; shift; mkdir -p "$S"
timeout 170 "$(cd "$(dirname "$0")/../.." && pwd -W)/Application/Valmyr.exe" -screen-fullscreen 0 -screen-width 1600 -screen-height 900 -logFile "$S/journal.log" -sortie "$S" "$@"
echo "code $?"; cat "$S/rapport.txt"; grep -E "Exception|Error|error" "$S/journal.log" | sort | uniq -c | head
