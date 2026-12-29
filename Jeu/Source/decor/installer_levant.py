"""installer_levant.py <cuit> <sortie> <reperes a ecrire> : penombre de la galerie, reperes en repere Unity."""
import json, sys
from installer_outils import eclairer, vec
R = json.load(open('sortie/levant/reperes.json'))
eclairer(sys.argv[1], sys.argv[2], {'Galerie': .16, 'Sol_galerie': .12, 'Etais': .12}, .03, (), (), {})
json.dump(dict(axe=[vec(p) for p in R['axe']], denier=vec(R['denier']), mains=[dict(p=vec(m['p']), n=vec(m['n'])) for m in R['mains']]), open(sys.argv[3], 'w'))
