"""Fumées de la cathédrale : rubans face à la grand-rue, un objet par ruban. Usage : python fumee_suies.py <sortie.vmsh>"""
import json, sys
import numpy as np
from forme import Lot

rng = np.random.default_rng(431)
RACINE = 'sortie/suies/'


def ruban(lot, nom, mat, base, haut, penche, l0, l1, lit, op, n=12):
    t = np.linspace(0, 1, n + 1); s = np.linspace(-1, 1, 5); g = rng.random()
    x = base[0] + penche * t ** 1.5; z = base[2] + haut * t; l = l0 + (l1 - l0) * t ** .75
    p = np.stack([np.stack([x + l * u, 0 * t + base[1], z], -1) for u in s])
    uv = np.stack([np.stack([0 * t + u, t], -1) for u in s])
    lot(nom, mat).grille(p, uv, np.broadcast_to([lit, g, op], p.shape))


def main():
    c = json.load(open(RACINE + 'cathedrale.json', encoding='utf-8')); lot = Lot(); k = 0
    chem = {tuple(p) for p in c['cheminees']}
    for p in c['fumees']:
        cheminee = tuple(p) in chem
        for j in range(1 if cheminee else 3):
            haut = rng.uniform(130, 190) if cheminee else rng.uniform(95, 210)
            base = (p[0] + (0 if cheminee else rng.uniform(-9, 9)), p[1] + 5 + j * 4, p[2] - (0 if cheminee else 3))
            ruban(lot, f'Fumee {k}', 'fumee', base, haut, rng.uniform(.3, .6) * haut, 2.2 if cheminee else rng.uniform(6, 10),
                  rng.uniform(.2, .32) * haut, .25 if cheminee else rng.uniform(.6, .95), .8 if cheminee else rng.uniform(.6, .92)); k += 1
    ruban(lot, 'Fumee colonne', 'colonne', (4, 345, 70), 540, 300, 24, 190, 1.1, 1, 16)
    lot.ecrit(sys.argv[1]); print(k + 1, 'rubans')


main()
