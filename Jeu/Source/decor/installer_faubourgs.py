"""installer_faubourgs.py <cuit> <sortie> : relève la part de ciel dans la cuirasse et les cabanes ouvertes, dégage deux passages, sans toucher au fichier cuit."""
import json, sys, numpy as np
DEDANS = {'Colosse_roues': .2, 'Colosse_cotes': .16, 'Colosse_tuyaux': .18, 'Colosse_joncs': .14, 'Colosse_ressort': .18, 'Colosse_plastron': .1, 'Colosse_lame': .1, 'Colosse_verins': .14, 'Jarres': .26, 'Lampes_huile': .26, 'Cabane_nerissa': .2, 'Porte_nerissa': .3, 'Cabane_macons': .2, 'Mort_attable': .3, 'Couchages': .26, 'Tables': .24, 'Outils': .26}   # prefixe : part de ciel minimale
b = bytearray(open(sys.argv[1], 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0])
for o in json.loads(b[4:4+n].decode())['objets']:
    bas = next((v for k, v in DEDANS.items() if o['nom'].startswith(k)), None)
    if bas is None: continue
    d = 4+n+o['debut']+o['sommets']*32; c = np.frombuffer(b, '<f4', o['sommets']*3, d).reshape(-1, 3).copy(); c[:, 0] = bas+(1-bas)*c[:, 0]; b[d:d+c.nbytes] = c.astype('<f4').tobytes()
for o in json.loads(b[4:4+n].decode())['objets']:
    if not o['nom'].startswith(('Cabane_e5_toile', 'Jarres_t2', 'Jarres_t3')): continue
    d = 4+n+o['debut']; P = np.frombuffer(b, '<f4', o['sommets']*3, d).reshape(-1, 3).copy()
    if o['nom'].startswith('Cabane'): m = P[:, 1] < 2.34; P[m, 1] = 2.24+(P[m, 1]-1.98)*.10/.36  # auvent au-dessus de la tete, marge de marche comprise
    elif o['nom'].startswith('Jarres_t3') and ((P[:, 0] > -2.49) & (P[:, 0] < -2.07) & (P[:, 2] > -20.0) & (P[:, 2] < -19.58)).sum() > 300: m = (P[:, 0] > -2.49) & (P[:, 0] < -2.07) & (P[:, 2] > -20.0) & (P[:, 2] < -19.58); P[m, 0] -= .45; m2 = (P[:, 0] > -2.55) & (P[:, 0] < -1.85) & (P[:, 2] > -24.5) & (P[:, 2] < -23.75); P[m2, 0] += .75
    else: m = (P[:, 0] > -2.55) & (P[:, 0] < -1.85) & (P[:, 2] > -24.5) & (P[:, 2] < -23.75); P[m, 0] += .75  # jarre couchee hors du passage
    print(o['nom'], int(m.sum()), P[m].min(0).round(2) if m.any() else ''); b[d:d+P.nbytes] = P.astype('<f4').tobytes()
open(sys.argv[2], 'wb').write(b)
