#!/bin/bash
# Refait le decor de l'Ossarium et y reporte la lumiere deja cuite ; pour un changement local, sans nouvelle cuisson.
set -e; A=../../Assets/_Project/Art/Decor; O=sortie/ossarium
python ossarium.py sortie/ossarium_neuf sortie/ossarium_neuf/reperes.json | tail -1 | cut -c1-80; python assembler.py sortie/ossarium_neuf/ossarium.vmsh,sortie/ossarium_neuf/corps.vmsh $O/ossarium.vmsh
cp sortie/ossarium_neuf/reperes.json $O/reperes.json; cp $O/ossarium.cuit.vmsh $O/avant.vmsh; python reporter_tout.py $O/ossarium.vmsh $O/avant.vmsh $O/ossarium.cuit.vmsh | tail -1; rm $O/avant.vmsh
python installer_ossarium.py $O/ossarium.cuit.vmsh $A/ossarium.vmsh $A/reperes_ossarium.json sortie/corps_vorhuna/flanc.json
