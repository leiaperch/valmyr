"""Remet vers l'exterieur les faces des pieces posees en miroir, et rentre le corps de collision de 6 cm. python retourne.py dossier ; sans effet sur un fichier deja corrige."""
import json, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
D = sys.argv[1]; PIECES = {'dieu': None, 'choc': None, 'pic': ('Stele', 'Stele_cuivre', 'Pierre_sommet', 'Epee', 'Cendre')}
for f, noms in PIECES.items():
    d = bytearray(open(f'{D}/{f}.vmsh', 'rb').read()); n = int(np.frombuffer(d, '<i4', 1)[0]); k = 0
    for o in json.loads(d[4:4+n])['objets']:
        if o['nom'] not in (noms or ('Dieu',)): continue
        p = 4+n+o['debut']; s, t = o['sommets'], o['triangles']; g = lambda j: np.frombuffer(d, '<f4', s*3, p+j).reshape(-1, 3).copy(); P, N = g(0), g(12*s); T = np.frombuffer(d, '<i4', t*3, p+44*s).reshape(-1, 3).copy()
        if o['nom'] == 'Cendre': r = np.full(t, N[:, 1].mean() < 0)
        else:
            _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True); W = w.ravel()[T]; m = W.max()+1; e = np.concatenate([W[:, :2], W[:, 1:]]); _, c = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (m, m)), False); c = c[W[:, 0]]
            if noms is None: c[:] = 0
            Q = P[T].astype(float); nb = np.maximum(np.bincount(c), 1); Q -= np.stack([np.bincount(c, Q[:, :, j].mean(1))/nb for j in range(3)], 1)[c][:, None]; r = np.bincount(c, np.einsum('ij,ij->i', Q[:, 0], np.cross(Q[:, 1], Q[:, 2])))[c] < 0
        if not r.any(): continue
        T[r] = T[r][:, ::-1]; v = np.zeros(s, bool); v[T[r].ravel()] = True; N[v] *= -1; k += int(r.sum())
        if f == 'choc': _, u = np.unique(np.round(P, 3), axis=0, return_inverse=True); u = u.ravel(); M = np.stack([np.bincount(u, N[:, i]) for i in range(3)], 1); P = (P-(M/(np.linalg.norm(M, axis=1, keepdims=True)+1e-9))[u]*.06).astype('<f4')
        d[p:p+12*s] = P.tobytes(); d[p+12*s:p+24*s] = N.tobytes(); d[p+44*s:p+44*s+12*t] = T.astype('<i4').tobytes()
    open(f'{D}/{f}.vmsh', 'wb').write(d); print(f, 'triangles retournes', k)
