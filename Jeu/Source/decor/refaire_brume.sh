#!/bin/bash
# refaire_brume.sh : regenere la Brume en gardant la lumiere deja cuite (brume.reference.vmsh). Relancer cuire_brume.sh apres un gros changement de volumes.
cd "$(dirname "$0")"; D=sortie/brume; A=../../Assets/_Project/Art/Decor
python brume.py $D $D/reperes.json >/dev/null || exit 1
python reprendre.py $D/brume.reference.vmsh $D/brume.vmsh $A/brume.vmsh; python reperes_unity.py $D $A/reperes_brume.json >/dev/null
