"""creuser.py <installe.vmsh> <force> <rayon> <debuts de noms...> : assombrit le creux des plis et eclaircit leur crete dans la lumiere cuite. A passer une seule fois, juste apres remplacer.py."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
import lire
F, k, r, noms = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), tuple(sys.argv[4:]); O = lire.charge(F); tete, corps, pos = [], [], 0
for nom, mat, v, n, uv, c, t in O:
    if nom.startswith(noms):
        c = c.copy(); A = cKDTree(v); creux = np.zeros(len(v)); i = A.query(v, k=60, workers=2, distance_upper_bound=r)[1]; ok = i < len(v); w = ok*1.; p = np.where(ok[..., None], v[np.minimum(i, len(v)-1)], 0); creux = np.einsum('ij,ij->i', (p*w[..., None]).sum(1)/w.sum(1, keepdims=True)-v, n); f = np.clip(np.exp(-k*creux), .42, 1.5); c[:, 0] *= f; c[:, 2] *= f; print('CREUX', nom, 'de', f.min().round(2), 'a', f.max().round(2), 'ecart type', f.std().round(3))
    D = [np.asarray(x).astype('<f4').tobytes() for x in (v, n, uv, c)]+[np.asarray(t).astype('<i4').tobytes()]; tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += D; pos += sum(map(len, D))
h = json.dumps(dict(objets=tete)).encode(); h += b' '*(-len(h) % 4); open(F, 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps))
