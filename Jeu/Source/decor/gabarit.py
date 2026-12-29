"""Passage libre sur l'echafaudage : triangles qui entrent dans la capsule du joueur le long du parcours. python gabarit.py"""
import json, numpy as np
from lire import charge
A = '../../Assets/_Project/Art/Decor/'; R, HAUT, PAS, MARCHE = .30, 1.78, .1, .40
v = lambda p: np.array([p['x'], p['y'], p['z']]) if isinstance(p, dict) else np.array(p, float)
P = [v(p) for p in json.load(open(A+'reperes_pic.json', encoding='utf-8'))['passage']]
S, N = [], []
for o in charge(A+'pic.vmsh'):
    if o[0] not in ('Echafaudage', 'Outils', 'Outils_bois', 'Ballots', 'Vaisselle'): continue
    T = o[2][o[6]]; c = T.mean(1); m = min(np.linalg.norm(c-p, axis=1).min() for p in P)
    T = T[np.min([np.linalg.norm(c-(a+(b-a)*t), axis=1) for a, b in zip(P, P[1:]) for t in (0, .5, 1)], 0) < 5]
    u = np.linspace(0, 1, 13); a, b = np.meshgrid(u, u); k = a+b <= 1.0001; a, b = a[k], b[k]
    for t in T: S.append(t[0]+a[:, None]*(t[1]-t[0])+b[:, None]*(t[2]-t[0])); N.append(o[0])
S = np.array(S); print(len(S), 'triangles proches')
for i, (a, b) in enumerate(zip(P, P[1:])):
    n = int(np.linalg.norm(b-a)/PAS)+1; pire = []
    for t in np.linspace(0, 1, n):
        q = a+(b-a)*t; d = S-q; h = np.hypot(d[..., 0], d[..., 2]) < R; g = h & (d[..., 1] > MARCHE) & (d[..., 1] < HAUT); k = g.any(1)
        if k.any(): pire.append((round(float(t), 2), round(float(d[..., 1][g].min()), 2), round(float(d[..., 1][g].max()), 2), sorted({N[j] for j in np.flatnonzero(k)})))
    print(f'troncon {i+1}', a.round(1), b.round(1), 'libre' if not pire else pire[:9])
