"""installer_cimetiere.py <cuit> <sortie> <reperes.json> : releve la part de ciel des interieurs, ajoute la lueur des lampes et des cierges, sans toucher au fichier cuit."""
import json, sys, numpy as np
DEDANS = {'Chapelle': .16, 'Dalles_chapelle': .2, 'Statue': .22, 'Tombeaux': .2, 'Mobilier': .24, 'Autel': .24, 'Livre': .3, 'Tronc': .26, 'Couvercle': .28, 'Tentes_toile': .24, 'Tentes_bois': .24, 'Paillasses': .24, 'Couvertures': .24, 'Vaisselle': .26, 'Passage': .12, 'Dalles_passage': .14, 'Racines': .3, 'Porte': .36, 'Dalles_porte': .3, 'Remise': .34, 'Pelles': .34, 'Fosse': .3, 'Tour_': .12, 'Chatelet': .12, 'Rempart': .12, 'Stele': .14}   # prefixe : part de ciel minimale
ECLAIRES = ('Terrain', 'Tertres', 'Herbe')      # canal bleu deja pris par la boue ou le brin
R = json.load(open(sys.argv[3], encoding='utf-8')); v = lambda p: np.array([p['x'], p['y'], p['z']])
# position Unity, portee en metres, force
FEUX = [(v(p), 3.4, 1.5) for p in R['tentes']['lampes']]+[(np.array([-22., 1.35, 13.]), 4.5, 1.3), *((np.array([x, .5, 58.2]), 7., 1.7) for x in (-4.5, 0., 4.5)), (v(R['chant']['p'])+.5*v(R['chant']['n'])-[0, 1.05, 0], 2.8, 1.2), (v(R['guichet']['p'])+[0, .2, -.5], 2.2, .8), (v(R['vorhuna']['p'])+[0, .7, -.5], 2., .5)]
b = bytearray(open(sys.argv[1], 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0]); touches = 0
for o in json.loads(b[4:4+n].decode())['objets']:
    s = o['sommets']; d = 4+n+o['debut']; bas = next((k for q, k in DEDANS.items() if o['nom'].startswith(q)), 0.); P, N = (np.frombuffer(b, '<f4', s*3, d+i*12*s).reshape(-1, 3) for i in (0, 1)); c = np.frombuffer(b, '<f4', s*3, d+32*s).reshape(-1, 3).copy(); c[:, 0] = bas+(1-bas)*c[:, 0]
    if not o['nom'].startswith(ECLAIRES):
        toile = o['nom'].startswith('Tentes_toile')
        for f, portee, force in FEUX:
            e = f-P; r = np.linalg.norm(e, axis=1); m = r < portee
            if not m.any(): continue
            face = np.einsum('ij,ij->i', e[m], N[m])/np.maximum(r[m], .05); face = np.maximum(face, .55*np.abs(face)) if toile else np.maximum(face, 0)   # la toile laisse passer la lampe
            c[m, 2] += force*face*np.clip(1-(r[m]/portee)**2, 0, 1)**2/(1+1.6*r[m]**2); touches += int(m.sum())
        c[:, 2] = np.minimum(c[:, 2], 1.)
    b[d+32*s:d+44*s] = c.astype('<f4').tobytes()
open(sys.argv[2], 'wb').write(b); print('eclaires', touches)
