"""Installe les poses figees dans le decor et complete les reperes : python place.py sortie"""
import json, sys
import numpy as np
from forme import Lot, UP, rot
from terrain import SEUIL, SOCLE, hauteur
from route import MORT
D = sys.argv[1]; d = open(D+'/morts/poses.vmsh', 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0]); T = json.loads(d[4:4+n])
ici = lambda x, y, a: (rot(UP, a), np.array([SOCLE[0]+x, SOCLE[1]+y, SEUIL]))
z = np.mean([hauteur(MORT[0]+a, MORT[1]+b) for a in (-.3, .3) for b in (-.9, 0, .9)])
POSE = {'Assis1': ici(-1.55, 1.36, .05), 'Assis2': ici(-.55, -.24, np.pi+.1), 'Assis3': ici(3.6, -1.75, 1.75), 'Gisant': (np.eye(3), np.array([*MORT, z-.02]))}
L = Lot()
for o in T['objets']:
    p = 4+n+o['debut']; s, t = o['sommets'], o['triangles']; v = np.frombuffer(d, '<f4', s*3, p).reshape(-1, 3)[:, [0, 2, 1]]; uv = np.frombuffer(d, '<f4', s*2, p+s*24).reshape(-1, 2); i = np.frombuffer(d, '<i4', t*3, p+s*44).reshape(-1, 3)[:, [0, 2, 1]]
    R, c = POSE[o['nom']]; q = i[:, [0, 1, 2, 2]]; L(o['nom'], o['matiere']).quads((v@R.T+c)[q], uv[q])
L.ecrit(D+'/assises.vmsh', 60)
R, c = POSE['Gisant']; P, a, u = json.load(open(D+'/morts/poses.json'))['paume']; r = json.load(open(D+'/reperes.json')); r['paume'] = dict(p=(R@P+c).tolist(), a=(R@a).tolist(), n=(R@u).tolist()); json.dump(r, open(D+'/reperes.json', 'w')); print(r['paume'])
