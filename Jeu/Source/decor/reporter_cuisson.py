"""reporter_cuisson.py <cuit> <neuf> <sortie> : reprend la lumière cuite des objets dont le compte de sommets n'a pas changé."""
import json, sys, numpy as np

def ouvre(p):
    b = bytearray(open(p, 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0]); return b, 4+n, {(o['nom'], o['matiere']): o for o in json.loads(b[4:4+n].decode())['objets']}

def bloc(o, base): s = o['sommets']; d = base+o['debut']+s*8*4; return d, d+s*12

a, ba, A = ouvre(sys.argv[1]); b, bb, B = ouvre(sys.argv[2]); manque = []
A.update({(o["nom"], m): o for (n, _), o in list(A.items()) for m in [k[1] for k in B if k[0] == n and k not in A]})   # matière changée, même forme
for k, o in B.items():
    if k not in A or A[k]['sommets'] != o['sommets']: manque.append(k[0]); continue
    if k[1] in ('herbe', 'verre', 'eau', 'eau cuve', 'marais', 'anguille'): continue
    i, j = bloc(A[k], ba); u, v = bloc(o, bb); b[u:v] = a[i:j]
open(sys.argv[3], 'wb').write(b); print('reportés', len(B)-len(manque), 'à recuire', manque)
