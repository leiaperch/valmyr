"""Verifie que le parcours du Pic se marche : pentes, passage sous le bras, rampes degagees, chaines hors du chemin."""
import json
import sys
import numpy as np
from scipy.spatial import cKDTree
import pic

S = sys.argv[1]; R = json.load(open(S+'/reperes.json')); D = np.load(S+'/dieu.npz')['v']; corps = cKDTree(D); h = pic.hauteur


def pente(P, nom):
    P = np.array(P); z = h(P[:, 0], P[:, 1]); d = np.linalg.norm(np.diff(P, axis=0), axis=1); a = np.degrees(np.arctan2(np.diff(z), d)); t = []
    for e in (.5, -.5): n = np.gradient(P, axis=0); n = np.stack([-n[:, 1], n[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); t.append(np.degrees(np.arctan((h(*(P+n*e).T)-z)/abs(e))))
    print(f'{nom:12} pente max {np.abs(a).max():.0f} deg, devers max {np.abs(t).max():.0f} deg, z {z.min():.1f} a {z.max():.1f}')


def degage(P, nom, haut=(.35, .9, 1.4, 1.85), marge=.42):
    P = np.array(P); q = np.concatenate([P+[0, 0, k] for k in haut]); d, i = corps.query(q); m = d < marge; print(f'{nom:12} distance mini au corps {d.min():.2f} m', 'GENE '+str(np.round(q[m][:4], 1).tolist()) if m.any() else 'ok')


def pas(a, b, n=.15): k = max(2, int(np.linalg.norm(np.subtract(b, a))/n)); return [np.add(a, np.subtract(b, a)*t) for t in np.linspace(0, 1, k)]


y = np.arange(-74, 86, .4); route = np.stack([pic.axe(y), y], 1); pente(route, 'route'); pente(pic.CHEMIN[4:, :2], 'sentier')
for s in (-1.2, 0, 1.2): q = route+[s, 0]; degage(np.c_[q, h(*q.T)], f'route {s:+}')
degage(np.c_[pic.CHEMIN[:, :2], h(*pic.CHEMIN[:, :2].T)], 'sentier'); p = np.array(R['passage']); r = np.concatenate([pas(a, b) for a, b in zip(p[:-1], p[1:])]); degage(r, 'rampes')
m = np.concatenate([pas((4.4, -12), (6.6, -8.2)), pas((6.6, -8.2), (7.2, -4.6))]); pente(m, 'talus'); m = np.array(m); print('devant la paume z', np.round(h(*m[-1]), 2), 'paume', np.round(D[(np.hypot(D[:, 0]-7, D[:, 1]+2.1) < .7)][:, 2].max(), 2))
C = np.load(S+'/chaines_pts.npz'); k = cKDTree(C['p'])
for nom, P in (('route', np.c_[route, h(*route.T)]), ('sentier', np.c_[pic.CHEMIN[:, :2], h(*pic.CHEMIN[:, :2].T)]), ('rampes', r), ('talus', np.c_[m, h(*m.T)])): q = np.concatenate([np.array(P)+[0, 0, z] for z in (.3, .8, 1.3, 1.8)]); d, i = k.query(q); w = d < .5; print('chaines', nom, round(float(d.min()), 2), sorted({str(C['n'][j]) for j in i[w]}), np.round(q[w][:2], 1).tolist())
