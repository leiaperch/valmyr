"""Lumieres ajoutees apres la cuisson : part de ciel minimale par piece et lueur des foyers, dans les couleurs de sommet d'un .vmsh."""
import json, numpy as np
SANS = ('brasier', 'jour', 'braise', 'flamme')
vec = lambda p: dict(x=float(p[0]), y=float(p[2]), z=float(p[1]))
dirige = lambda a: dict(x=float(np.cos(a)), y=0., z=float(np.sin(a)))


def eclairer(cuit, sortie, dedans, murs, feux, clos, matieres={}):
    """feux : p (Unity), portee, force, rayon de pleine force ; ciel = le foyer passe par les voutes ouvertes, vu = masque, seulement = prefixes eclaires."""
    b = bytearray(open(cuit, 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0]); h = json.loads(b[4:4+n].decode()); touches = 0
    for o in h['objets']:
        s = o['sommets']; d = 4+n+o['debut']; bas = next((k for q, k in dedans.items() if o['nom'].startswith(q)), murs); P, N = (np.frombuffer(b, '<f4', s*3, d+i*12*s).reshape(-1, 3) for i in (0, 1)); c = np.frombuffer(b, '<f4', s*3, d+32*s).reshape(-1, 3).copy()
        ouvert = np.clip(np.sqrt(np.clip(c[:, 0], 0, 1)*1.6), .06, 1); c[:, 0] = bas+(1-bas)*c[:, 0]
        if o['matiere'] not in SANS:
            lo, hi = P.min(0), P.max(0); ferme = o['nom'].startswith(clos)
            for f in feux:
                p = np.array(f['p'], float); r0 = f['rayon']; portee = f['portee']
                if (np.maximum(lo-p, 0)+np.maximum(p-hi, 0) > portee).any() or (f.get('ciel') and ferme) or ('seulement' in f and not o['nom'].startswith(f['seulement'])): continue
                e = p-P; r = np.linalg.norm(e, axis=1); m = r < portee
                if not m.any(): continue
                g = f['force']*np.clip(np.einsum('ij,ij->i', e[m], N[m])/np.maximum(r[m], .05)*.85+.15, 0, 1)/np.maximum(r[m]/r0, 1)**2*np.clip(1-(r[m]/portee)**2, 0, 1)
                if f.get('ciel'): g = g*ouvert[m]
                if 'vu' in f: g = g*f['vu'](p, P[m].astype(float))
                c[m, 2] += g; touches += int(m.sum())
            c[:, 2] = np.minimum(c[:, 2], 1.)
        b[d+32*s:d+44*s] = c.astype('<f4').tobytes()
        o['matiere'] = next((c for (q, a), c in ((k, v) for k, v in matieres.items() if isinstance(k, tuple)) if o['nom'].startswith(q) and o['matiere'] == a), matieres.get(o['matiere'], o['matiere']))
    t = json.dumps(h, ensure_ascii=False, separators=(',', ':')).encode(); assert len(t) <= n; b[4:4+n] = t.ljust(n)
    open(sortie, 'wb').write(b); print('eclaires', touches)
