"""installer_ossarium.py <cuit> <sortie> [reperes a ecrire] [flanc.json] : lueur des braises de Vorhuna et de la chandelle du bureau, sans toucher au fichier cuit."""
import json, sys, numpy as np
from installer_outils import eclairer, vec
from forme import fbm
D = 'sortie/ossarium/'; R = json.load(open(D+'reperes.json'))
DEDANS = {'Couloir': .2, 'Porte': .2, 'Reglement': .24, 'Bureau': .1, 'Mobilier': .12, 'Voute': .05, 'Stalactites': .05, 'Vorhuna': .09, 'Fosse_puits': .3, 'Galerie': .015}
FEUX = [dict(p=(-120., 24., 58.), portee=95., force=.6, rayon=15.), dict(p=(-108., 9., 50.), portee=34., force=.34, rayon=7.)]       # visage, epaule
BRAISES = (((26., 5., 52.), 34., .9, 6.), ((10., 9., 60.), 28., .7, 5.), ((41., 11., 62.), 30., .7, 5.), ((25., 26., 66.), 46., .6, 8.))   # carriere
FEUX += [dict(p=p, portee=q, force=f, rayon=r) for p, q, f, r in BRAISES]
S = json.load(open(sys.argv[4]))['contact'] if len(sys.argv) > 4 else []
FEUX += [dict(p=(float(x), 1.6, float(y)-1.), portee=8.5, force=.34, rayon=1.4) for x, y in S[::4] if y < 60]                          # crevasses au ras du sol
FEUX += [dict(p=(R['registre']['p'][0]+.5, 1.35, R['registre']['p'][1]+.15), portee=7., force=.8, rayon=.4)]
def fissures(chemin, nom='Vorhuna_carriere'):
    """Ouvre dans la taille des fissures de braise, serrees autour des foyers BRAISES (uv.y du materiau dieu)."""
    b = bytearray(open(chemin, 'rb').read()); n = int(np.frombuffer(b[:4], '<i4')[0]); h = json.loads(b[4:4+n].decode())
    for o in h['objets']:
        if o['nom'] != nom: continue
        s, d = o['sommets'], 4+n+o['debut']; P = np.frombuffer(b, '<f4', s*3, d).reshape(-1, 3).astype(float); uv = np.frombuffer(b, '<f4', s*2, d+24*s).reshape(-1, 2).copy()
        pres = np.max([np.clip(1.25-np.linalg.norm(P-np.array(p), axis=1)/(r*3.2), 0, 1) for p, _, _, r in BRAISES], 0); crete = 1-np.abs(fbm(P, .13, 3, 91))*15.
        uv[:, 1] = np.clip(np.clip(crete, 0, 1)**1.5*(.04+.42*pres), 0, 1); b[d+24*s:d+32*s] = uv.astype('<f4').tobytes(); print('fissures', (uv[:, 1] > .3).mean().round(3))
    open(chemin, 'wb').write(b)


if __name__ == '__main__':
    eclairer(sys.argv[1], sys.argv[2], DEDANS, .06, FEUX, (), {}); fissures(sys.argv[2])
    if len(sys.argv) > 3:
        q = {}
        for k, w in R.items():
            if k in ('axe', 'file', 'escalier'): q[k] = [vec(p if len(p) == 3 else (p[0], -3., p[1])) for p in w]
            elif isinstance(w, dict): q[k] = dict(p=vec(w['p']), n=vec(w['n']))
            else: q[k] = vec(w)
        json.dump(q, open(sys.argv[3], 'w'))
