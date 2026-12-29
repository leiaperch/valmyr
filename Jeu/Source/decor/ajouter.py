"""ajouter.py <piece.vmsh> <installe.vmsh> <prefixe> <x0 x1 y0 y1> : pose des objets neufs dans un decor deja cuit ; la lumiere vient des surfaces cuites voisines dans le rectangle (x est, y nord). Rejouable : les objets de ce prefixe sont remplaces."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
import lire
N, B, pre = lire.charge(sys.argv[1]), [o for o in lire.charge(sys.argv[2]) if not o[0].startswith(sys.argv[3])], sys.argv[3]; x0, x1, y0, y1 = map(float, sys.argv[4:8])
V, Nn, C = (np.concatenate([o[i] for o in B]) for i in (2, 3, 5)); m = (V[:, 0] > x0) & (V[:, 0] < x1) & (V[:, 2] > y0) & (V[:, 2] < y1) & (V[:, 1] < 4.6); V, Nn, C = V[m], Nn[m], C[m]; A = cKDTree(np.c_[V, Nn*.9]); sortie = list(B)
for nom, mat, v, n, uv, c, t in N:
    d, i = A.query(np.c_[v, n*.9], k=12, workers=2); w = 1/(d+.15)**2; q = (C[i]*(w/w.sum(1, keepdims=True))[..., None]).sum(1); f = np.clip(.72+.28*n[:, 1], .4, 1)*np.clip(.6+v[:, 1]*.8, .6, 1); q[:, 0] *= f; q[:, 2] *= f
    sortie.append((pre+nom, mat, v, n, uv, q, t)); print('POSE', pre+nom, mat, len(t), 'triangles, ciel', q[:, 0].mean().round(3), 'rebond', q[:, 2].mean().round(3))
tete, corps, pos = [], [], 0
for nom, mat, v, n, uv, c, t in sortie:
    D = [np.asarray(x).astype('<f4').tobytes() for x in (v, n, uv, c)]+[np.asarray(t).astype('<i4').tobytes()]; tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += D; pos += sum(map(len, D))
h = json.dumps(dict(objets=tete)).encode(); h += b' '*(-len(h) % 4); open(sys.argv[2], 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps)); print('triangles', sum(len(o[6]) for o in B), '->', sum(len(o[6]) for o in sortie))
