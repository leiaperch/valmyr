"""Morceaux fermes dont les faces regardent vers l'interieur : python verif_faces.py fichier.vmsh ..."""
import json, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for f in sys.argv[1:]:
    d = open(f, 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0])
    for o in json.loads(d[4:4+n])['objets']:
        if o['matiere'] in ('herbe', 'sol'): continue
        p = 4+n+o['debut']; s, t = o['sommets'], o['triangles']; P = np.frombuffer(d, '<f4', s*3, p).reshape(-1, 3).astype(float); T = np.frombuffer(d, '<i4', t*3, p+44*s).reshape(-1, 3)
        _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True); W = w.ravel()[T]; m = W.max()+1; e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); _, c = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), False); ct = c[W[:, 0]]
        a = np.sort(e, 1); cle, nb = np.unique(a[:, 0]*m+a[:, 1], return_counts=True); bord = np.bincount(c[cle//m], nb % 2, c.max()+1); tot = np.bincount(c[cle//m], minlength=c.max()+1)
        Q = P[T]; k = np.bincount(ct, minlength=c.max()+1); cen = np.stack([np.bincount(ct, Q[:, :, j].mean(1), c.max()+1) for j in range(3)], 1)/np.maximum(k, 1)[:, None]; Q = Q-cen[ct][:, None]; v = np.bincount(ct, np.einsum('ij,ij->i', Q[:, 0], np.cross(Q[:, 1], Q[:, 2]))/6, c.max()+1)
        ferme = bord < .02*tot; g = ferme & (v < -1e-6) & (k > 3)
        if g.any() or (~ferme).any(): print(f.split('/')[-1], o['nom'], o['matiere'], 'fermes', int(ferme.sum()), 'retournes', int(g.sum()), 'ouverts', int((~ferme).sum()), 'dont volume negatif', int(((~ferme) & (v < 0)).sum()))
