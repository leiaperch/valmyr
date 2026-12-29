"""Reporte la lumiere deja cuite sur un decor retouche, au sommet voisin du meme objet : python reprendre.py cuit.vmsh neuf.vmsh sortie.vmsh"""
import json, sys
import numpy as np
from scipy.spatial import cKDTree
def lit(f):
    d = bytearray(open(f, 'rb').read()); n = int(np.frombuffer(d, '<i4', 1)[0]); return d, 4+n, json.loads(d[4:4+n])['objets']
c, pc, oc = lit(sys.argv[1]); d, pd, od = lit(sys.argv[2]); A = {(o['nom'], o['matiere']): o for o in oc}; r = []
for o in od:
    s = o['sommets']; p = pd+o['debut']; v = lambda b, q, n, j: np.frombuffer(b, '<f4', n*3, q+j*n).reshape(-1, 3).copy(); a = A.get((o['nom'], o['matiere'])) or A.get((o['nom'].replace('Planches_edit', 'Poteau').replace('Piquets_graves', 'Piquets'), 'bois')) or A.get((o['nom'].replace('Dormeurs_capuche', 'Dormeurs_robe'), 'etoffe')) or A.get((o['nom'], 'toile'))
    if a is None: r.append(o['nom']); continue
    t = a['sommets']; q = pc+a['debut']; P, N, C = v(d, p, s, 0), v(d, p, s, 12), v(d, p, s, 32); P0, N0, C0 = v(c, q, t, 0), v(c, q, t, 12), v(c, q, t, 32)
    if s == t and np.allclose(P, P0, atol=1e-3): C[:, [0, 2]] = C0[:, [0, 2]]
    else: e, i = cKDTree(np.c_[P0, N0*.3]).query(np.c_[P, N*.3], 3); w = 1/(e+.01)**2; C[:, [0, 2]] = ((C0[i]*w[..., None]).sum(1)/w.sum(1, keepdims=True))[:, [0, 2]]; r.append(o['nom']+f' ~{e[:, 0].max():.2f}')
    d[p+32*s:p+44*s] = C.astype('<f4').tobytes()
open(sys.argv[3], 'wb').write(d); print('repris par voisinage :', *r)
