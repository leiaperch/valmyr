"""semer.py <neuf.vmsh> <installe.vmsh> : remplace tout le ble d'un decor deja cuit. Ses couleurs portent la clarte et la hauteur dans le vent, sans lumiere cuite."""
import json, sys, numpy as np
import lire
ble = lambda o: o[0].startswith('Ble_'); O = [o for o in lire.charge(sys.argv[2]) if not ble(o)]+[o for o in lire.charge(sys.argv[1]) if ble(o)]; tete, corps, pos = [], [], 0
for nom, mat, v, n, uv, c, t in O:
    D = [np.asarray(x).astype('<f4').tobytes() for x in (v, n, uv, c)]+[np.asarray(t).astype('<i4').tobytes()]; tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += D; pos += sum(map(len, D))
h = json.dumps(dict(objets=tete)).encode(); h += b' '*(-len(h) % 4); open(sys.argv[2], 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps)); print('triangles', sum(len(o[6]) for o in O), 'dont ble', sum(len(o[6]) for o in O if ble(o)))
