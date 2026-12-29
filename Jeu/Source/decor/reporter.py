"""reporter.py <neuf.vmsh> <cuit.vmsh> <objets...> : reporte des objets retouches dans un fichier deja cuit ; chaque sommet garde la lumiere du sommet cuit le plus proche."""
import json, sys, numpy as np
import lire
neuf = {o[0]: o for o in lire.charge(sys.argv[1])}; cuit = lire.charge(sys.argv[2]); tete, corps, pos = [], [], 0
for nom, mat, v, n, uv, c, t in cuit:
    if nom in sys.argv[3:]:
        a, m = c, np.c_[v, n]; _, mat, v, n, uv, c, t = neuf[nom]; q = np.c_[v, n]
        c = np.concatenate([a[((q[i:i+500, None]-m[None])**2).sum(-1).argmin(1)] for i in range(0, len(q), 500)]); print('REPORTE', nom, len(m), '->', len(v))
    D = [x.astype('<f4').tobytes() for x in (v, n, uv, c)]+[t.astype('<i4').tobytes()]; tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += D; pos += sum(map(len, D))
h = json.dumps(dict(objets=tete)).encode(); open(sys.argv[2], 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps))
