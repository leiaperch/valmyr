"""reporter_tout.py <neuf.vmsh> <cuit.vmsh> <sortie.vmsh> : lumiere provisoire d'un decor modifie, prise au sommet cuit le plus proche et de meme orientation."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
def lit(f):
    d = bytearray(open(f, 'rb').read()); n = int(np.frombuffer(d, '<i4', 1)[0]); return d, 4+n, json.loads(d[4:4+n])['objets']
def champs(d, p, o):
    p += o['debut']; s = o['sommets']; return [np.frombuffer(d, '<f4', s*3, p+k*s).reshape(-1, 3).copy() for k in (0, 12, 32)]
A, pa, OA = lit(sys.argv[1]); B, pb, OB = lit(sys.argv[2]); X = [champs(B, pb, o) for o in OB]
arbre = cKDTree(np.concatenate([np.c_[x[0], x[1]*.35] for x in X])); C = np.concatenate([x[2] for x in X])
VIF = {'herbe', 'ble', 'ble touffe', 'verre', 'eau', 'eau cuve', 'marais', 'anguille', 'jour', 'braise'}   # leurs couleurs disent autre chose que la lumiere
for o in OA:
    if o['matiere'] in VIF: continue
    P, N, c = champs(A, pa, o); _, i = arbre.query(np.c_[P, N*.35], workers=2); c[:, [0, 2]] = C[i][:, [0, 2]]; q = pa+o['debut']+32*o['sommets']; A[q:q+12*o['sommets']] = c.astype('<f4').tobytes()
open(sys.argv[3], 'wb').write(A); print('REPORTE', len(OA), 'objets')
