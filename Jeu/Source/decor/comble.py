"""Sommets enfouis : la lumiere cuite du sommet visible le plus proche et de meme orientation. python comble.py fichier.cuit.vmsh ..."""
import json, sys
import numpy as np
from scipy.spatial import cKDTree
for f in sys.argv[1:]:
    d = bytearray(open(f, 'rb').read()); n = int(np.frombuffer(d, '<i4', 1)[0]); k = 0
    for o in json.loads(d[4:4+n])['objets']:
        p = 4+n+o['debut']; s = o['sommets']; g = lambda j: np.frombuffer(d, '<f4', s*3, p+j).reshape(-1, 3).copy(); P, N, C = g(0), g(12*s), g(32*s); m = C[:, 0] < .004
        if not m.any() or m.all(): continue
        Q = np.c_[P, N*.35]; e, i = cKDTree(Q[~m]).query(Q[m], list(range(1, min(4, int((~m).sum()))+1))); w = 1/(e+.02)**2; w /= w.sum(1, keepdims=True); proche = e[:, 0] < 1.2; v = C[~m]
        for c in (0, 2): x = C[m, c]; x[proche] = (v[i][..., c]*w).sum(1)[proche]; C[m, c] = x
        k += proche.sum(); d[p+32*s:p+44*s] = C.astype('<f4').tobytes()
    open(f, 'wb').write(d); print(f, 'sommets combles', k)
