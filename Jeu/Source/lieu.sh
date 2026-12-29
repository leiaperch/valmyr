#!/bin/bash
# lieu.sh <Lieu> : reconstruit une seule scene puis l'application.
cd "$(dirname "$0")/.."
bash Source/unity.sh Valmyr.Edition.$1.Construire "$1" 30 | grep "error\|xception\|triangles\|code" | cut -c1-220
bash Source/unity.sh Valmyr.Edition.Atelier.Livrer livrer 10 | grep "error\|xception\|Succeeded\|code" | cut -c1-200
