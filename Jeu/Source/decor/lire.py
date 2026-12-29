"""Lecture d'un .vmsh : charge(chemin) -> liste (nom, matiere, sommets, normales, uv, couleurs, triangles)."""
import json, numpy as np
def charge(p):
    b = open(p, 'rb').read(); n = int(np.frombuffer(b[:4], '<i4')[0]); H = json.loads(b[4:4+n]); D = b[4+n:]; R = []
    for o in H['objets']:
        s, q = o['sommets'], o['debut']; A = []
        for k in (3, 3, 2, 3): A.append(np.frombuffer(D, '<f4', s*k, q).reshape(s, k)); q += s*k*4
        R.append((o['nom'], o['matiere'], *A, np.frombuffer(D, '<i4', o['triangles']*3, q).reshape(-1, 3)))
    return R
