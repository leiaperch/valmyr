"""remplacer.py <neuf.vmsh> <installe.vmsh> <debuts de noms...> : remplace des objets dans un decor deja cuit ; chaque sommet prend la lumiere du sommet cuit le plus proche, position et normale."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
import lire
N, B, noms = lire.charge(sys.argv[1]), lire.charge(sys.argv[2]), set(); noms = {o[0] for o in N+B if any(o[0] == b or o[0].startswith(b+'_') for b in sys.argv[3:])}; neuf = [o for o in N if o[0] in noms]; vieux = [o for o in B if o[0] in noms]
va, vb = {o[0] for o in neuf}, {o[0] for o in vieux}
if va != vb: print('NOMS seulement au neuf', sorted(va-vb), 'seulement au vieux', sorted(vb-va))
A = cKDTree(np.concatenate([np.c_[o[2], o[3]*.12] for o in vieux])); C = np.concatenate([o[5] for o in vieux]); sortie = [o for o in B if o[0] not in noms]
for nom, mat, v, n, uv, c, t in neuf:
    d, i = A.query(np.c_[v, n*.12], k=4, workers=2); w = 1/(d+.01)**2; q = (C[i]*(w/w.sum(1, keepdims=True))[..., None]).sum(1); print('REMPLACE', nom, mat, len(t), 'triangles, ecart max', d[:, 0].max().round(2)); sortie.append((nom, mat, v, n, uv, q, t))
tete, corps, pos = [], [], 0
for nom, mat, v, n, uv, c, t in sortie:
    D = [np.asarray(x).astype('<f4').tobytes() for x in (v, n, uv, c)]+[np.asarray(t).astype('<i4').tobytes()]; tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += D; pos += sum(map(len, D))
h = json.dumps(dict(objets=tete)).encode(); h += b' '*(-len(h) % 4); open(sys.argv[2], 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps)); print('triangles', sum(len(o[6]) for o in B), '->', sum(len(o[6]) for o in sortie))
