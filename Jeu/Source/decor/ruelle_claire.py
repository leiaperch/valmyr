"""ruelle_claire.py <installe.vmsh> [ciel] [rebond] : releve la lumiere de la ruelle des Suies, trop etroite pour la cuisson a un rebond. S'applique une fois, sur un decor fraichement installe."""
import json, sys, numpy as np
from forme import lisse
ZONES = [(40.5, 47.5, 66., 88.5), (24., 41.5, 81., 88.5)]     # est, nord : ruelle de la poterne, puis son coude jusqu'a la place
CIEL, REBOND = (float(a) for a in (sys.argv[2:4] or (.13, .045)))
b = bytearray(open(sys.argv[1], 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0]); k = 0
for o in json.loads(b[4:4+n].decode())['objets']:
    s = o['sommets']; d = 4+n+o['debut']; P = np.frombuffer(b, '<f4', s*3, d).reshape(-1, 3); w = np.zeros(s)
    for x0, x1, z0, z1 in ZONES: w = np.maximum(w, lisse(-2., .5, np.minimum(np.minimum(P[:, 0]-x0, x1-P[:, 0]), np.minimum(P[:, 2]-z0, z1-P[:, 2]))))
    w = w*lisse(11., 5., P[:, 1])
    if o['matiere'] in ('brasier', 'jour', 'braise') or not (w > 0).any(): continue
    c = np.frombuffer(b, '<f4', s*3, d+32*s).reshape(-1, 3).copy(); c[:, 0] += CIEL*w*(1-c[:, 0]); c[:, 2] = np.minimum(c[:, 2]+REBOND*w*lisse(7., 1., P[:, 1]), 1.); b[d+32*s:d+44*s] = c.astype('<f4').tobytes(); k += int((w > 0).sum())
open(sys.argv[1], 'wb').write(b); print('RUELLE', k, 'sommets')
