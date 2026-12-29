"""installer_paludes.py <cuit> <sortie> : relève la part de ciel des objets trop noirs sous l'auvent et de l'étui, sans toucher au fichier cuit."""
import json, sys, numpy as np
SOUS_AUVENT = {'Porte_chanson': .3, 'Cabane': .16, 'Cabane_murs': .16, 'Bottes': .3}   # part de ciel minimale
b = bytearray(open(sys.argv[1], 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0])
for o in json.loads(b[4:4+n].decode())['objets']:
    bas = 1. if o['nom'] in ('Etui', 'Linge_etui') else SOUS_AUVENT.get(o['nom'])
    if bas is None: continue
    d = 4+n+o['debut']+o['sommets']*32; c = np.frombuffer(b, '<f4', o['sommets']*3, d).reshape(-1, 3).copy(); c[:, 0] = bas+(1-bas)*c[:, 0]; b[d:d+c.nbytes] = c.astype('<f4').tobytes()
open(sys.argv[2], 'wb').write(b)
