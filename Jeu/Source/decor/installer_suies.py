"""installer_suies.py <cuit> <sortie> [reperes.json] : releve la part de ciel des interieurs, ajoute la lueur de l'incendie, du four et des cierges, sans toucher au fichier cuit."""
import json, sys, numpy as np
DEDANS = {'Hosp_dedans': .2, 'Rc2_dedans': .16, 'Mobilier': .24, 'Paillasses': .24, 'Paille': .24, 'Couvertures': .24, 'Oreillers': .24, 'Vaisselle': .26, 'Halle_': .12, 'Machine_': .16, 'Lingotieres': .14, 'Pont': .14, 'Crochets': .16, 'Tabliers': .18, 'Tete_': .12, 'Loge': .2, 'Voisin': .2, 'Porte_': .1, 'Porche': .1, 'Morts_': .14, 'Doigts': .16, 'Ruelle': .14, 'Fontaine': .16, 'Lucerne': .16}   # prefixe : part de ciel minimale
MURS = .1    # part de ciel minimale partout ailleurs : la suie garde un dessin dans l'ombre
D = 'sortie/suies/'; R = json.load(open(D+'reperes.json')); C = json.load(open(D+'cathedrale.json')); T = json.load(open(D+'tete.json'))
u = lambda p, h=0.: np.array([p[0], p[2]+h, p[1]], float)
# position Unity, portee en metres, force, rayon de la source : pleine force jusqu'a ce rayon, puis en carre inverse
FEUX = [(np.array([x, y, z], float), p, f, r) for x, y, z, p, f, r in (
    (0, 72, 226, 260, 2.2, 62), (0, 47, 212, 220, 1.5, 36), (0, 14, 211, 90, .9, 12), (-49, 60, 262, 150, .3, 40), (50, 60, 262, 150, .3, 40),   # nef, rose, portail, quartiers en feu
    (0, .25, 61.2, 11, .9, 1.6), (-4, .25, 61.2, 9, .7, 1.4), (4, .25, 61.2, 9, .7, 1.4), (0, 7, 61.2, 16, .25, 4), (44, 1.3, 62.4, 10, .8, 1.5),                             # jour sous la grande porte, entre les vantaux et par la porte des morts
    (30, 1., 98, 30, 1.5, 4.2), (26.6, 6.4, 97.8, 28, 1.3, 3.8))]                                                                                    # fosse, bouche et yeux de la tete
FEUX += [(u(R['registre'], .35), 5., .8, .35), (u(R['loge'], .5), 3.4, .7, .3)]
FEUX += [(u(f[:3]), 9*max(.4, f[3])+f[4], .8*f[3], .5*f[4]) for f in C['foyers'] if f[4] < 15]
b = bytearray(open(sys.argv[1], 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0]); touches = 0
for o in json.loads(b[4:4+n].decode())['objets']:
    s = o['sommets']; d = 4+n+o['debut']; bas = next((k for q, k in DEDANS.items() if o['nom'].startswith(q)), MURS); P, N = (np.frombuffer(b, '<f4', s*3, d+i*12*s).reshape(-1, 3) for i in (0, 1)); c = np.frombuffer(b, '<f4', s*3, d+32*s).reshape(-1, 3).copy(); c[:, 0] = bas+(1-bas)*c[:, 0]
    if o['matiere'] not in ('brasier', 'jour', 'braise'):
        lo, hi = P.min(0), P.max(0); clos = o['nom'].startswith(('Hosp_dedans', 'Rc2_dedans', 'Halle_', 'Machine_', 'Lingotieres', 'Mobilier', 'Paillasses')); ciel = np.clip(np.sqrt(np.clip(c[:, 0]-bas, 0, 1)*1.6), .06, 1)
        for i, (f, portee, force, r0) in enumerate(FEUX):
            if (np.maximum(lo-f, 0)+np.maximum(f-hi, 0) > portee).any(): continue
            if i < 5 and clos: continue                                     # l'incendie du dehors n'entre pas dans les pieces
            e = f-P; r = np.linalg.norm(e, axis=1); m = r < portee
            if not m.any(): continue
            face = np.clip(np.einsum('ij,ij->i', e[m], N[m])/np.maximum(r[m], .05)*.85+.15, 0, 1); g = force*face/(np.maximum(r[m]/r0, 1)**2)*np.clip(1-(r[m]/portee)**2, 0, 1)
            c[m, 2] += g*(ciel[m] if i < 5 else 1.); touches += int(m.sum())
        c[:, 2] = np.minimum(c[:, 2], 1.)
    b[d+32*s:d+44*s] = c.astype('<f4').tobytes()
h = json.loads(b[4:4+n].decode())
for o in h['objets']: o['matiere'] = {'dalle': 'pave'}.get(o['matiere'], o['matiere'])     # un bloc par dalle, sans joints dessines
t = json.dumps(h, ensure_ascii=False, separators=(',', ':')).encode(); assert len(t) <= n; b[4:4+n] = t.ljust(n)
open(sys.argv[2], 'wb').write(b); print('eclaires', touches)
if len(sys.argv) > 3:
    v = lambda p: dict(x=float(p[0]), y=float(p[2]), z=float(p[1])); n = lambda a: dict(x=float(np.cos(a)), y=0., z=float(np.sin(a))); q = {}
    for k, w in R.items():
        if k in ('axe', 'file'): q[k] = [v(p) for p in w]
        elif k == 'tabliers': q[k] = [v(p) for p in w]
        elif k == 'murs': q[k] = [dict(a=v(m['a']), b=v(m['b']), h=m['h']) for m in w]
        elif k == 'portes': q[k] = [dict(p=v(m['p']), n=n(m['a']), etat=m['etat']) for m in w]
        elif k == 'rue': q[k] = [dict(nez=v(m['nez']), cote=m['cote'], brule=m['brule']) for m in w]
        elif isinstance(w, dict): q[k] = dict(p=v(w['p']), n=n(w['a']))
        else: q[k] = v(w)
    q['foyers'] = [v(f[:3]) for f in C['foyers'] if f[4] >= 15]; q['fumees'] = [v(p) for p in C['fumees']]; q['tete'] = v(T['centre']); q['bouche'] = v(T['bouche']); q['fosse'] = v(T['fosse']); json.dump(q, open(sys.argv[3], 'w'))
