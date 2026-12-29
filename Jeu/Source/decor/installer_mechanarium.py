"""installer_mechanarium.py <cuit> <sortie> [reperes.json] : releve la part de ciel, ajoute la lueur des combles en feu, du coeur d'Uzhrael et des chandelles, sans toucher au fichier cuit."""
import json, sys, numpy as np
from installer_outils import eclairer, vec, dirige
DEDANS = {'Dortoir': .2, 'Sol_Dortoir': .2, 'Passages': .16, 'Paillasses': .22, 'Paille': .22, 'Couvertures': .22, 'Oreillers': .24, 'Vaisselle': .24, 'Mobilier': .22, 'Sacristie': .2, 'Sol_Sacristie': .2, 'Robe_enfant': .26, 'Primas': .2, 'Sol_Primas': .2, 'Sol_primas': .18, 'Coeur': .07, 'Sol_coeur': .07, 'Ignis': .09, 'Tremie': .05, 'Serapha': .16, 'Autel': .16, 'Chanteurs': .14, 'Sud_porte': .2, 'Sol_seuil': .5}
MURS = .1
D = 'sortie/mechanarium/'; R = json.load(open(D+'reperes.json'))
PORTE = (-26.3, 80.1, 83.9, 5.2)      # passage du coeur : x du mur, y de l'embrasure, hauteur


def par_la_porte(f, P):
    """Le coeur n'eclaire le transept que par son passage."""
    x, y0, y1, h = PORTE; t = (x-f[0])/np.where(np.abs(P[:, 0]-f[0]) < 1e-3, 1e-3, P[:, 0]-f[0]); q = f+(P-f)*t[:, None]
    return np.where(P[:, 0] < x, 1., np.clip(np.minimum(np.minimum(q[:, 2]-y0, y1-q[:, 2]), h-q[:, 1])/.5+.5, 0, 1)*(t > 0)*(t < 1))


FEUX = [dict(p=(x, z, y), portee=p, force=f, rayon=9., ciel=True) for x, y, z, f, p in R['foyers']]
FEUX += [dict(p=(-39, 10, 82), portee=46., force=1.15, rayon=5., vu=par_la_porte), dict(p=(-39, 10, 82), portee=70., force=.5, rayon=9., vu=par_la_porte, seulement=('Croix', 'Sol_croisee', 'Lutrin', 'Livre', 'Rouages', 'Gravats', 'Eboulis'))]
FEUX += [dict(p=(23.3, 1., 39.2), portee=6., force=.7, rayon=.4, seulement=('Sac', 'Sol_Sac', 'Robe', 'Mobilier')), dict(p=(25.1, 5.95, 66.7), portee=8., force=.75, rayon=.45, seulement=('Primas', 'Sol_Primas', 'Mobilier', 'Paillasses', 'Paille', 'Couvertures', 'Vaisselle', 'Oreillers'))]
FEUX += [dict(p=(-7, 13, 97), portee=44., force=.62, rayon=11., seulement=('Serapha',))]     # reflet de la nef en feu sur la statue
STATUE = {(q, a): c for q in ('Serapha_corps', 'Serapha_visage', 'Serapha_main', 'Serapha_bracelets', 'Serapha_penitents') for a, c in (('pierre claire', 'statue'), ('pave', 'statue suie'), ('roche', 'statue suie'))}
STATUE['Serapha_glaive', 'acier sombre'] = 'acier'
CLOS = ('Dortoir', 'Sol_Dortoir', 'Sacristie', 'Sol_Sacristie', 'Primas', 'Sol_Primas', 'Sol_primas', 'Coeur', 'Sol_coeur', 'Ignis', 'Mobilier', 'Paillasses', 'Robe')
if __name__ == '__main__':
    eclairer(sys.argv[1], sys.argv[2], DEDANS, MURS, FEUX, CLOS, {'dalle': 'pave', **STATUE})
    if len(sys.argv) > 3:
        q = {}
        for k, w in R.items():
            if k in ('axe', 'file'): q[k] = [vec(p) for p in w]
            elif k in ('foyers', 'chanteurs'): q[k] = [vec(p) for p in w]
            elif k == 'escalier': q['haut'], q['bas'] = vec(w['haut']), vec(w['bas'])
            elif k == 'livre': q[k] = dict(p=vec(w['p']), n=vec(w['n']))
            else: q[k] = dict(p=vec(w['p']), n=dirige(w['a']) if 'a' in w else vec((0, 0, 1)))
        json.dump(q, open(sys.argv[3], 'w'))
