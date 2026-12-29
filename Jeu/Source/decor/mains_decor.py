"""mains_decor.py <dossier des mains> <dossier du lieu> <solides unity.json> : mains de Vorhuna pour l'ombre et la cuisson, collisions pour la scene."""
import json, sys, numpy as np
from forme import Lot
S, D, U = sys.argv[1:4]; L = Lot()
for n in ('ouverte', 'fermee'):
    d = np.load(f'{S}/{n}.npz'); q = d['v'][d['t']]; L('Main_'+n, 'roche').quads(np.concatenate([q, q[:, 2:]], 1), np.zeros((len(q), 4, 2)))
L.ecrit(D+'/mains.vmsh'); u = lambda p: dict(x=p[0], y=p[2], z=p[1])
json.dump(dict(os=[dict(a=u(a), b=u(b), r=r) for m in json.load(open(S+'/solides.json')).values() for a, b, r in m]), open(U, 'w')); t = np.load(S+'/terre.npz'); np.savez(D+'/terre.npz', v=t['v'], t=t['t']); print('mains', D)
