"""Les quatorze chanteurs morts du Mechanarium, sangles debout a leur barre d'appui.
Etapes, dans l'ordre (T = dossier de travail, numeros facultatifs) :
  blender -b --factory-startup -P chanteurs.py -- patron T [1 2 ...]     robe a plat sur le corps droit, tete fine
  python chanteurs.py tissu T [1 2 ...]                                  chute de la robe sur le corps en pose
  blender -b --factory-startup -P chanteurs.py -- assemble T sortie.vmsh allegement, mains, sangles, ecriture
  blender -b --factory-startup -P chanteurs.py -- vues T sortie.vmsh     images de controle
  python chanteurs.py planche T
Repere : x a droite du chanteur, y devant (nord), z haut, metres, pieds a z = 0."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from forme import Lot, Piece, bruit, fbm, lisse, rot

V = lambda *a: np.array(a, float)
unit = lambda d: np.asarray(d, float)/np.linalg.norm(d)
X, Y, Z, I3, DG = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), np.eye(3), np.pi/180
COTES = (('G', -1), ('D', 1))

TAILLE = 1.72                       # stature du corps de reference
BARRE, RAYON_BARRE = V(0, .28, 1.08), .026
ECART_PAIRE = .62
FER = .024                          # rayon de la barre de fer du decor
PLAFOND = 2400                      # triangles par personnage
FACES_TETE = 680
LOUPE = (.070, .50)                  # rayon du visage, resserrement au-dela
MAILLE_ROBE, MAILLE_TETE = .022, .003
LARGE_SANGLE, EPAIS_SANGLE, ENROULE = .040, .005, .120

# Une ligne par chanteur. colonne : tangage et roulis (degres) des trois segments ; tete : tangage, roulis, lacet ;
# bras : ('barre', x), ('libre', bras, avant-bras, paume, plis) ou ('point', poignet, coude, doigts, paume, plis).
def perso(h, bassin, colonne, cou, tete, G, D, pieds, dos, **p):
    r = dict(h=h, bassin=V(*bassin), colonne=colonne, cou=cou, tete=tete, G=G, D=D, pieds=pieds, dos=dos, capuche=0, mach=33, torsion=0., nez=0, oeil=1, large=1., joue=1., matiere='linge', teinte=0., feuillet=None, voisin=None, ample=1.)
    r.update(p); return r


MOU, CROC, SERRE, PLAT = (18, 26, 16), (38, 52, 34), (52, 70, 38), (6, 10, 8)
PEND = lambda s, av=0., ec=.12: ('libre', (s*ec, -.10+av, -1), (s*.03, .10+av, -1), (-s*.85, -.35, 0), MOU)
P4, P4B = ((-.10, .02, -8), (.10, -.03, 10)), ((-.09, -.04, -14), (.11, .03, 6))
CHANTEURS = {
    1: perso(1.74, (0, .100, .865), ((-14, 2), (-22, 3), (-20, 4)), (-46, 6), (-72, 8, 6), PEND(-1, -.16), PEND(1, -.10, .16), P4, 1.13, mach=37, teinte=.1),
    2: perso(1.70, (0, .050, .902), ((14, -2), (44, -3), (84, -4)), (112, -8), (72, -14, 16), PEND(-1, .30, .13), PEND(1, .33, .06), ((-.10, -.02, -4), (.09, -.10, 12)), 1.13, mach=30, nez=1, matiere='lin'),
    3: perso(1.76, (0, .015, .900), ((3, 0), (9, 1), (18, 1)), (34, 3), (24, 7, -4), ('point', (-.105, .150, 1.255), (-.8, -.3, -.6), (.42, .62, .66), (.80, -.10, -.42), SERRE), ('point', (.105, .150, 1.245), (.8, -.3, -.6), (-.42, .62, .66), (-.80, -.10, -.42), SERRE), P4B, 1.10, capuche=1, feuillet='deux', mach=30),
    4: perso(1.68, (0, -.150, .850), ((-6, 0), (2, -2), (8, -3)), (-10, -8), (-30, -16, 14), ('barre', -.215), ('barre', .205), ((-.11, .02, -6), (.10, .05, 8)), 1.14, mach=35, oeil=0, matiere='lin', teinte=-.1),
    5: perso(1.76, (.020, .010, .890), ((2, 7), (4, 13), (8, 17)), (12, 28), (16, 34, -10), ('barre', -.19), PEND(1, .04, .02), ((-.10, .00, -8), (.09, .02, 4)), 1.12, mach=31, voisin=6),
    6: perso(1.66, (-.020, .000, .855), ((-3, -8), (2, -13), (4, -16)), (-4, -22), (-20, -26, 12), PEND(-1, .02, .02), ('point', (.150, .110, 1.045), (.9, -.4, -.3), (-.45, .75, -.30), (-.60, -.55, -.35), CROC), ((-.09, .03, -4), (.10, -.02, 12)), 1.09, mach=35, nez=1, matiere='lin', voisin=5, teinte=.08),
    7: perso(1.70, (.010, -.030, .800), ((6, 13), (14, 23), (22, 28)), (30, 40), (30, 50, -14), ('barre', -.185), ('barre', .20), ((-.12, -.04, -10), (.07, .00, 6)), 1.06, mach=33, oeil=0, voisin=8, teinte=-.12),
    8: perso(1.78, (.010, .060, .905), ((-6, 1), (-10, 2), (-8, 3)), (-26, 6), (-46, 10, 10), ('barre', -.185), PEND(1, -.04, .14), P4, 1.15, mach=36, matiere='lin', voisin=7),
    9: perso(1.30, (0, .070, .600), ((-6, 0), (-12, 2), (-8, 3)), (-34, 5), (-62, 9, 8), ('barre', -.135), ('barre', .13), ((-.07, .05, -6), (.075, -.02, 10)), .77, mach=36, teinte=.12, large=1.03),
    10: perso(1.30, (-.010, .035, .716), ((8, -3), (14, -6), (22, -4)), (42, 30), (20, 76, 4), ('barre', -.20), ('libre', (.15, .10, -1), (.02, .22, -1), (-.8, -.4, 0), MOU), ((-.07, .02, -4), (.07, .00, 6)), .80, mach=24, oeil=0, matiere='lin', large=1.03),
    11: perso(1.72, (0, .050, .880), ((-5, 1), (-3, 3), (8, 4)), (22, 10), (30, 20, 12), ('point', (-.050, .150, 1.225), (-.85, -.1, -.5), (.16, .42, .88), (.97, .05, -.20), PLAT), ('point', (.045, .150, 1.225), (.85, -.1, -.5), (-.14, .42, .88), (-.97, .05, -.20), (4, 16, 14)), P4B, 1.11, capuche=1, mach=29, nez=1, teinte=-.06),
    12: perso(1.70, (0, .050, .875), ((-8, -1), (-12, -3), (-6, -5)), (-22, -7), (-40, -12, -16), ('barre', -.185), ('point', (.075, .066, 1.352), (.9, .1, -.6), (-.55, -.15, .82), (-.45, -.85, -.10), CROC), P4, 1.13, mach=37, matiere='lin', teinte=.05),
    13: perso(1.66, (0, -.070, .870), ((14, 1), (28, 2), (50, 3)), (62, 5), (54, 9, 8), ('point', (.020, .335, 1.158), (-1., .3, .1), (.95, .28, -.16), (0, -.2, -1), MOU), ('point', (.030, .278, 1.160), (1., .3, .1), (-.90, .32, -.20), (0, -.1, -1), MOU), ((-.10, -.08, -12), (.10, -.03, 8)), 1.12, capuche=1, mach=31, oeil=0),
    14: perso(1.80, (0, .065, .905), ((-2, -2), (2, -5), (6, -7)), (6, -24), (4, -48, 8), ('point', (-.150, .430, 1.180), (-.8, -.2, -.6), (.10, .88, -.46), (.35, -.35, -.85), CROC), ('barre', .20), P4B, 1.14, nez=1, mach=34, feuillet='un', teinte=-.1),
}


# --- squelette
PARENT = dict(L1='B', T8='L1', C7='T8', AT='C7', TO='AT', HG='B', HD='B', GG='HG', GD='HD', CG='GG', CD='GD', PG='CG', PD='CD', EG='C7', ED='C7', KG='EG', KD='ED', WG='KG', WD='KD', MG='WG', MD='WD')


def penche(p, r):
    p, r = p*DG, r*DG; return V(np.sin(r), np.sin(p)*np.cos(r), np.cos(p)*np.cos(r))


def plie(a, c, l1, l2, pole):
    """Articulation du milieu d'un membre a deux os, tiree du cote de pole."""
    d = c-a; D = np.clip(np.linalg.norm(d), abs(l1-l2)+.01, (l1+l2)*.998); u = unit(d); x = (l1*l1-l2*l2+D*D)/(2*D)
    n = unit(np.asarray(pole, float)-u*(np.asarray(pole, float)@u)); return a+u*x+n*np.sqrt(max(l1*l1-x*x, 0)), a+u*D


def repere_main(D, N, s):
    """Doigts, paume, cote du pouce."""
    D = unit(D); N = unit(np.asarray(N, float)-D*(np.asarray(N, float)@D)); return D, N, np.cross(D, N)*-s


def poignet_barre(x, s, e): return V(x, BARRE[1]-.083*e, BARRE[2]+.054), V(-s*.10, 1, -.06), V(0, -.06, -1)


def bras(q, E, spec, s, e):
    """Coude, poignet, repere de la main et plis des doigts."""
    l1, l2 = .285*e, .245*e
    if spec[0] == 'libre': K = E+unit(spec[1])*l1; W = K+unit(spec[2])*l2; return K, W, repere_main(spec[2], spec[3], s), spec[4]
    if spec[0] == 'barre': W, D, N = poignet_barre(spec[1], s, e); pole, plis = V(s*.9, -.25, -.7), None
    else: W, pole, D, N, plis = V(*spec[1]), spec[2], spec[3], spec[4], spec[5]
    K, W2 = plie(E, W, l1, l2, pole); q['ecart'] = max(q.get('ecart', 0), np.linalg.norm(W-W2)); return K, W, repere_main(D, N, s), plis


def squelette(p):
    """Articulations de la pose, repere de la tete, mains."""
    e = p['h']/TAILLE; q = dict(e=e, B=p['bassin']); d = [penche(*a) for a in p['colonne']]
    q['L1'] = q['B']+d[0]*.17*e; q['T8'] = q['L1']+d[1]*.17*e; q['C7'] = q['T8']+d[2]*.19*e; q['AT'] = q['C7']+penche(*p['cou'])*.095*e
    t, r, l = np.array(p['tete'])*DG; q['RT'] = rot(Y, r)@rot(X, -t)@rot(Z, -l); q['et'] = .55*e+.45; q['TO'] = q['AT']+q['RT']@V(0, .016, .072)*q['et']
    cote = unit(X-d[2]*(X@d[2])); q['d3'], q['cote'], q['devant'] = d[2], cote, unit(np.cross(d[2], cote))
    for (c, s), (px, py, lacet) in zip(COTES, p['pieds']):
        q['H'+c] = q['B']+V(s*.082*e, 0, -.02*e); a = V(px, py-.02, .072*e); q['G'+c], q['C'+c] = plie(q['H'+c], a, .425*e, .415*e, V(s*.12, 1, .1)); q['P'+c] = q['C'+c]+(rot(Z, -lacet*DG)@Y)*.165*e-Z*.040*e
        q['E'+c] = q['C7']-d[2]*.045*e+cote*s*.160*e; q['K'+c], q['W'+c], q['main'+c], q['plis'+c] = bras(q, q['E'+c], p[c], s, e); q['M'+c] = q['W'+c]+q['main'+c][0]*.095*e
    return q


def droit(p):
    """Corps droit sur lequel la robe est taillee : bras ouverts a mi-hauteur."""
    e = p['h']/TAILLE; A = lambda s: ('libre', (s*.74, 0, -.67), (s*.74, 0, -.67), (0, -1, 0), MOU)
    return squelette(dict(p, bassin=V(0, 0, .92*e), colonne=((0, 0),)*3, cou=(0, 0), tete=(0, 0, 0), G=A(-1), D=A(1), pieds=((-.09, 0, 0), (.09, 0, 0))))


def entre(a, b, t):
    """Pose intermediaire : chaque os tourne et garde sa longueur."""
    q = dict(e=a['e'], et=a['et'], B=a['B']+(b['B']-a['B'])*t); M = a['RT']+(b['RT']-a['RT'])*t; z = unit(M[:, 2]); y = unit(M[:, 1]-z*(M[:, 1]@z)); q['RT'] = np.stack([np.cross(y, z), y, z], 1)
    for n, m in PARENT.items(): u, v = a[n]-a[m], b[n]-b[m]; w = u+(v-u)*t; q[n] = q[m]+unit(w)*(np.linalg.norm(u)*(1-t)+np.linalg.norm(v)*t)
    return q


def capsules(q):
    """Volumes qui portent la robe : bouts, rayons, et 1 pour le tronc."""
    e, L = q['e'], []; co = q['cote'] if 'cote' in q else unit(q['ED']-q['EG']); T = lambda *a: q['TO']+q['RT']@(V(*a)*q['et'])
    def c(a, b, ra, rb, t=0): L.append((a, b, ra, rb, t))
    for s in (-1, 1):
        x = co*s*e; c(q['B']+x*.055-Z*.02*e, q['L1']+x*.045, .080*e, .070*e, 1); c(q['L1']+x*.045, q['T8']+x*.055, .070*e, .082*e, 1); c(q['T8']+x*.055, q['C7']+x*.050-(q['C7']-q['T8'])*.30, .082*e, .066*e, 1)
    for k, _ in COTES:
        c(q['C7'], q['E'+k], .036*e, .042*e, 1); c(q['E'+k], q['K'+k], .040*e, .029*e); c(q['K'+k], q['W'+k], .029*e, .021*e); c(q['W'+k], q['M'+k], .021*e, .026*e); c(q['M'+k], q['M'+k]+(q['M'+k]-q['W'+k])*.35, .024*e, .020*e)
        c(q['H'+k], q['G'+k], .066*e, .046*e); c(q['G'+k], q['C'+k], .044*e, .030*e); c(q['C'+k]-Z*.03*e, q['P'+k], .036*e, .026*e)
    c(q['C7'], q['AT'], .044*e, .044*e); c(T(0, .010, .035), T(0, -.030, .035), .080*q['et'], .080*q['et']); c(T(0, .045, .0), T(0, .030, -.105), .055*q['et'], .034*q['et']); return L


# --- tete dessechee, en champ de distance
CHARNIERE = V(0, .004, -.034)


def ouvre(p, a, torsion=0.):
    """Point de la machoire fermee -> ouverte de a degres, repere de la tete."""
    q = V(*p)-CHARNIERE; t = -a*DG; k = a/33; return CHARNIERE+V(q[0]+torsion*k*.010, q[1]*np.cos(t)-q[2]*np.sin(t)+.010*k, q[1]*np.sin(t)+q[2]*np.cos(t)-.003*k)


def prims_tete(q, p):
    """Volumes de la tete et du cou en coordonnees de la scene."""
    L = []; R, O, e, w = q['RT'], q['TO'], q['et'], p['large']; T = lambda a: O+R@(V(a[0]*w, a[1], a[2])*e)
    def C(a, b, ra, rb=None, k=.008, s=1): L.append(('c', T(a), T(b), ra*e, (ra if rb is None else rb)*e, k*e, s))
    def E(a, r, k=.010, s=1, M=I3): L.append(('e', T(a), V(*r)*[w, 1, 1]*e, R@M, 0, k*e, s))
    crane(C, E, p); machoire(C, E, p); cou(L, T, q); creux(C, E, p); return L


def crane(C, E, p):
    j = p['joue']; E((0, -.014, .038), (.069, .093, .082)); E((0, .040, .034), (.055, .049, .047), .020); E((0, -.058, .0), (.048, .042, .046), .022); E((0, .036, -.034), (.040, .040, .040), .022)
    for s in (1, -1):
        C((s*.012, .086, .021), (s*.040, .078, .024), .0085, .0085, .012); C((s*.040, .078, .024), (s*.060, .054, .012), .0085, .0070, .012)      # arcade
        C((s*.020, .082, -.026), (s*.041, .074, -.020), .0075, .0100, .009); C((s*.041, .074, -.020), (s*.062, .046, -.013), .0100, .0085, .008); C((s*.062, .046, -.013), (s*.066, .000, -.006), .0085, .0055, .012)   # pommette et arcade zygomatique
    if p['nez']: C((0, .086, .016), (0, .096, .001), .0065, .0055, .009)
    else: C((0, .085, .016), (.001, .108, -.018), .0062, .0062, .011); E((.001, .107, -.0235), (.0105, .0085, .0065), .007)
    A = np.linspace(-72, 72, 7)*DG; P = [(.034*np.sin(a), .050+.040*np.cos(a), -.058) for a in A]
    for a, b in zip(P, P[1:]): C(a, b, .0085, .0085, .012)
    if not p['capuche']:
        for s in (1, -1): E((s*.0735, -.010, -.004), (.0065, .0150, .0270), .006, 1, rot(X, .25))


def creux(C, E, p):
    """Orbites, tempes, joues et bouche, creusees en dernier."""
    j, a, t = p['joue'], p['mach'], p['torsion']
    for s in (1, -1):
        E((s*.083, .038, .036), (.017, .036, .030), .016, -1); E((s*.031, .098, -.001), (.0190, .0360, .0165), .007, -1); E((s*.066, .054, -.052), (.0185*j, .030, .024), .014, -1)
        if p['oeil'] == 0: E((s*.031, .066, -.001), (.0170, .0150, .0150), .003); C((s*.017, .079, -.004), (s*.045, .072, -.006), .0030, .0030, .003)
    if p['nez']: E((0, .100, -.018), (.0100, .0240, .0150), .004, -1)
    else:
        for s in (1, -1): E((s*.0052, .108, -.0305), (.0036, .0080, .0050), .002, -1)
    h, b = V(0, .074, -.064), ouvre((0, .074, -.094), a, t); m = (h+b)/2-V(0, .008, 0); u = unit(h-b); f = np.cross(X, u); M = np.stack([X, -f if f[1] < 0 else f, u], 1)
    E(tuple(m), (.0265, .052, np.linalg.norm(h-b)/2+.001), .005, -1, M); E((0, .002, -.092), (.018, .030, .026), .008, -1)


def machoire(C, E, p):
    o = lambda a: tuple(ouvre(a, p['mach'], p['torsion'])); J = [(.056, .004, -.036), (.049, .012, -.084), (.036, .050, -.106), (.015, .079, -.114), (0, .084, -.114)]; r = (.0080, .0105, .0090, .0098, .0110)
    for s in (1, -1):
        P = [o((s*x, y, z)) for x, y, z in J]
        for i in range(4): C(P[i], P[i+1], r[i], r[i+1], .007)
        G = [o((s*x, y, z+.013)) for x, y, z in J[2:]]
        for i in range(2): C(G[i], G[i+1], .0062, .0066, .006)                                              # gencive du bas
        C((s*.058, .034, -.020), P[1], .0075, .0085, .012)
        for y, g in ((.020, .0085), (.034, .0070), (.046, .0050)): a, b = V(s*(.046-.10*(y-.02)), y, -.050), ouvre((s*(.046-.08*(y-.02)), y, -.100), p['mach'], p['torsion']); m = (a+b)/2-V(s*.007*p['joue'], .003, 0); C(tuple(a), tuple(m), g, g*.75, .010); C(tuple(m), tuple(b), g*.75, g, .010)   # joue tendue
    E(o((0, .040, -.104)), (.028, .040, .008), .008)


def cou(L, T, q):
    """Colonne du cou, larynx, tendons qui montent derriere l'oreille, haut de la poitrine."""
    e, C7, AT, d, f, co = q['e'], q['C7'], q['AT'], q['d3'], q['devant'], q['cote']; c = lambda a, b, ra, rb, k=.012: L.append(('c', a, b, ra*e, rb*e, k*e, 1)); n = C7-d*.050*e+f*.055*e; m = T((0, .018, -.088))
    c(C7-d*.03*e, AT, .037, .034, .018); c(n, (n+m)/2+f*.004*e, .015, .016, .014); c((n+m)/2+f*.004*e, m, .0185, .016, .014)
    for s in (1, -1):
        b = T((s*.052, -.014, -.040)); c(n+co*s*.016*e, (n+co*s*.016*e+b)/2+co*s*.010*e, .0090, .0085, .008); c((n+co*s*.016*e+b)/2+co*s*.010*e, b, .0085, .0100, .008); c(C7+co*s*.05*e, T((s*.040, -.050, -.040)), .014, .014, .016)
        c(n+co*s*.012*e, q['E'+('D' if s > 0 else 'G')], .0105, .010, .010); c(C7-d*.01*e, q['E'+('D' if s > 0 else 'G')], .024, .026, .020)
    L.append(('e', C7-d*.090*e+f*.012*e, V(.125, .070, .075)*e, np.stack([co, f, d], 1), 0, .025*e, 1))


def rides(v, n, q):
    """Peau tendue et crevassee, en metres."""
    u = (v-q['TO'])@q['RT']; r = fbm(u+3.1*q['e'], 22, 3, 4)*.0016+np.clip(1-np.abs(fbm(u*[1, 1, 2.2], 34, 2, 8))*7, 0, 1)*-.0014; return v+n*r[:, None]


# --- patron de la robe
def volumes_robe(q, p):
    e, a, L = q['e'], p['ample'], []; c = lambda u, v, ra, rb, k=.03: L.append(('c', u, v, ra*e, rb*e, k*e, 1)); z = lambda h, x=0., y=0.: V(x*e, y*e, h*e)
    for s in (-1, 1): c(z(1.36, s*.050), z(1.12, s*.040), .105, .140); c(z(1.12, s*.030), z(-.12), .150*a, .365*a)
    for k, s in COTES: d = unit(q['W'+k]-q['E'+k]); c(q['C7']-Z*.05*e, q['E'+k], .080, .078); c(q['E'+k], q['W'+k]+d*.12*e, .078, .150, .025)
    t = q['et']; O = q['TO']
    if p['capuche']: L.append(('e', O+V(0, -.012, .022)*t, V(.108, .142, .135)*t, I3, 0, .03, 1)); c(q['C7']-Z*.02*e, O+V(0, .0, -.05), .115, .110, .04); c(O+V(0, -.06, .07), O+V(0, -.13, .12), .060, .030, .04)
    else: c(q['C7']-Z*.02*e, q['C7']+V(0, -.030, .26)*e, .088, .170, .03)
    return L


def ourlet(p):
    """Hauteur de coupe du bas : le bassin affaisse fait descendre la robe d'autant."""
    e = p['h']/TAILLE; return max(.92*e-p['bassin'][2], 0)+.115*e


def garde_robe(m, q, p, g):
    """Faces conservees : ourlet effrange, poignets, col ou ouverture de la capuche, trous d'usure."""
    e, t = q['e'], q['et']; k = m[:, 2] > ourlet(p)+(np.clip(bruit(m*[1, 1, 0]+g, 5., 3), 0, 1)*.085+np.clip(bruit(m*[1, 1, 0]+g, 15., 4), 0, 1)*.035)*e
    for c, s in COTES: d = unit(q['W'+c]-q['E'+c]); u = (m-q['E'+c])@d; r = np.linalg.norm(m-q['E'+c]-u[:, None]*d, axis=1); k &= ~((u > (.545+.045*bruit(m+g, 11., 6))*e) & (r < .20*e))
    o = (m-q['TO'])/t
    if p['capuche']: k &= ~((o[:, 1] > .0) & ((o[:, 0]/.080)**2+((o[:, 2]+.050)/.138)**2 < 1))
    else: k &= m[:, 2] < q['C7'][2]+(.135-.45*(m[:, 1]))*e
    return k & ((bruit(m+g*3, 7., 11) < .72) | (m[:, 2] > .40*e))


def maille(L, h, marge):
    """Maille de quads d'une liste de volumes ; dehors a l'exterieur."""
    import openvdb
    from uzhrael_corps import champ
    lo = np.min([np.minimum(x[1], x[2]) if x[0] == 'c' else x[1]-x[2].max() for x in L if x[6] > 0], 0)-marge; hi = np.max([np.maximum(x[1], x[2]) if x[0] == 'c' else x[1]+x[2].max() for x in L if x[6] > 0], 0)+marge
    D, lo = champ(L, h, lo, hi); g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, f = g.convertToQuads(0.); v = v*h+lo; f = f[:, ::-1].astype(np.int64)
    n = np.cross(v[f[:, 2]]-v[f[:, 0]], v[f[:, 3]]-v[f[:, 1]]); return v, (f if np.einsum('ij,ij->', v[f].mean(1)-v.mean(0), n) > 0 else f[:, ::-1])


def compacte(v, f):
    u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(f.shape)


def grand_morceau(f, n):
    """Ne garde que la nappe principale."""
    r = np.arange(n)
    while True:
        m = r[f].min(1); s = r.copy(); np.minimum.at(s, f.ravel(), np.repeat(m, f.shape[1])); s = s[s]
        if (s == r).all(): break
        r = s
    g = r[f[:, 0]]; return f[g == np.bincount(g).argmax()]


def adoucit(v, f, tours, k=.5):
    a = np.concatenate([f, np.roll(f, 1, 1)]).ravel(); b = np.concatenate([np.roll(f, -1, 1), f]).ravel()
    nb = np.bincount(a, minlength=len(v))[:, None]
    for i in range(tours): m = np.stack([np.bincount(a, v[b, j], len(v)) for j in range(3)], 1)/np.maximum(nb, 1); v = v+(m-v)*(k if i % 2 == 0 else -k*1.03)
    return v


def lisse_bord(v, f, haut, tours=14):
    """Regularise la lisiere de l'encolure et de la capuche, au-dessus de haut."""
    a, b = f.ravel(), np.roll(f, -1, 1).ravel(); n = len(v); c, i, m = np.unique(np.minimum(a, b)*n+np.maximum(a, b), return_index=True, return_counts=True); a, b = a[i[m == 1]], b[i[m == 1]]; ok = (v[a, 2] > haut) & (v[b, 2] > haut); a, b = np.r_[a[ok], b[ok]], np.r_[b[ok], a[ok]]; d = np.bincount(a, minlength=n)[:, None]; s = d[:, 0] == 2
    for _ in range(tours): g = np.stack([np.bincount(a, v[b, j], n) for j in range(3)], 1); v[s] += (g[s]/2-v[s])*.5
    return v


def normales(v, f):
    g = np.cross(v[f[:, 2]]-v[f[:, 0]], v[f[:, -1]]-v[f[:, 1]]); n = np.zeros_like(v)
    for i in range(f.shape[1]): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def patron(T, k):
    """Robe a plat sur le corps droit et tete fine en pose."""
    p = CHANTEURS[k]; q0, q = droit(p), squelette(p); t0 = time.time(); g = V(1.7, 3.1, .9)*k
    v, f = maille(volumes_robe(q0, p), MAILLE_ROBE, .08); f = f[garde_robe(v[f].mean(1), q0, p, g)]; v, f = compacte(v, grand_morceau(f, len(v))); v = adoucit(lisse_bord(adoucit(v, f, 4), f, .74*p['h']), f, 2)
    a, b = maille(prims_tete(q, p), MAILLE_TETE*q['et'], .02); a = rides(adoucit(a, b, 2), normales(a, b), q); a, b = compacte(a, grand_morceau(b, len(a)))
    np.savez(f'{T}/patron_{k:02d}.npz', v=v, f=f, tv=a, tf=b); print('PATRON', k, len(v), 'sommets de robe', len(a), 'de tete', f"bras trop court de {q.get('ecart', 0)*1000:.0f} mm", f'{time.time()-t0:.1f} s')


# --- noyau compile de la simulation ; sans compilateur, les memes operations tournent en numpy
NOYAU_C = r"""
#include <math.h>
__declspec(dllexport) void tend(float *x, const int *c, const float *l, const float *k, const unsigned char *o, int m) {
  for (int i = 0; i < m; i++) { float *a = x+3*c[2*i], *b = x+3*c[2*i+1], d[3] = {a[0]-b[0], a[1]-b[1], a[2]-b[2]}; float n = sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9f;
    if (o[i] && n > l[i]) continue; float g = (n-l[i])/n*.5f*k[i]; for (int j = 0; j < 3; j++) { a[j] -= d[j]*g; b[j] += d[j]*g; } } }
__declspec(dllexport) void heurte(float *x, const float *xp, int n, const float *A, const float *B, const float *A0, const float *B0, const float *ra, const float *rb, const float *tr, int m, const unsigned char *man, float peau, float sur, float mu) {
  for (int i = 0; i < n; i++) { float *p = x+3*i, e = 0, t = 0, N[3] = {0, 0, 0}; int q = -1;
    for (int k = 0; k < m; k++) { float d[3], w[3], dd = 1e-9f, wd = 0, l = 0; for (int j = 0; j < 3; j++) { d[j] = B[3*k+j]-A[3*k+j]; w[j] = p[j]-A[3*k+j]; dd += d[j]*d[j]; wd += w[j]*d[j]; }
      float u = wd/dd; u = u < 0 ? 0 : u > 1 ? 1 : u; for (int j = 0; j < 3; j++) { w[j] -= u*d[j]; l += w[j]*w[j]; } float r = ra[k]+(rb[k]-ra[k])*u+peau+(man[i] ? tr[k]*sur : 0); if (l > r*r) continue; l = sqrtf(l)+1e-9f; if (l-r < e) { e = l-r; q = k; t = u; for (int j = 0; j < 3; j++) N[j] = w[j]/l; } }
    if (q < 0) continue; float g[3], s = 0; for (int j = 0; j < 3; j++) { p[j] -= N[j]*e; int a = 3*q+j; g[j] = p[j]-xp[3*i+j]-((1-t)*(A[a]-A0[a])+t*(B[a]-B0[a])); s += g[j]*N[j]; } for (int j = 0; j < 3; j++) p[j] -= mu*(g[j]-s*N[j]); } }
"""


def noyau(T):
    """Compile le noyau avec MSVC dans le dossier de travail ; None si le compilateur manque."""
    import ctypes, glob, hashlib, subprocess
    dll = f"{T}/noyau_{hashlib.md5(NOYAU_C.encode()).hexdigest()[:8]}.dll"
    if not os.path.exists(dll):
        cl = sorted(glob.glob('C:/Program Files/Microsoft Visual Studio/*/*/VC/Auxiliary/Build/vcvars64.bat'))
        if not cl: return None
        open(f'{T}/noyau.c', 'w').write(NOYAU_C); open(f'{T}/noyau.bat', 'w').write(f'@call "{cl[0]}" >nul\ncd /d "{T}"\ncl /nologo /O2 /fp:fast /LD noyau.c /Fe:"{os.path.basename(dll)}"\n'); subprocess.run(['cmd', '/c', os.path.normpath(f'{T}/noyau.bat')], capture_output=True)
    return ctypes.CDLL(dll) if os.path.exists(dll) else None


def ptr(a):
    import ctypes
    return a.ctypes.data_as(ctypes.c_void_p)


class Moteur:
    """Liens et chocs, en C si possible."""

    def __init__(self, T, P, manche, n):
        self.dll = noyau(T); self.P, self.manche = P, manche; self.A = [c for c in P if c[3] == np.float32(RAIDE['arete'])]; self.m = np.zeros(n, np.uint8); self.m[manche] = 1; self.t = [self.serre(self.P), self.serre(self.A)]

    @staticmethod
    def serre(P): return np.concatenate([np.c_[a, b] for a, b, *_ in P]).astype(np.int32), np.concatenate([l for _, _, l, *_ in P]).astype(np.float32), np.concatenate([np.full(len(l), k, np.float32) for _, _, l, k, _ in P]), np.concatenate([np.full(len(l), o, np.uint8) for _, _, l, _, o in P])

    def tend(self, x):
        if not self.dll: return tend(tend(x, self.P), self.A)
        for c, l, k, o in (self.t[0], self.t[1], self.t[1]): self.dll.tend(ptr(x), ptr(c), ptr(l), ptr(k), ptr(o), len(c))
        return x

    def heurte(self, x, xp, C, C0):
        from ctypes import c_float as r
        if not self.dll: return heurte(x, xp, C, C0, self.manche, 0)
        self.dll.heurte(ptr(x), ptr(xp), len(x), *[ptr(a) for a in (C[0], C[1], C0[0], C0[1], C[2], C[3], C[4])], len(C[0]), ptr(self.m), r(PEAU), r(SUR_TRONC), r(FROTTE)); return x


# --- chute de la robe
PAS, T_POSE, T_FIN = 1/400, 1.4, 2.9
PEAU, SUR_TRONC, EPAIS_PLI = .007, .010, .015
RAIDE = dict(arete=.95, biais=.20, pli=.045)
FROTTE = .55
FRONCE = 1.45                       # ampleur froncee sous l'empiecement
COUTURE = .06                       # tenue de l'encolure sur les epaules


def liens(v, f):
    """Aretes, diagonales et liens de flexion d'une maille de quads."""
    ar = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]]), 1), axis=0); di = np.concatenate([f[:, [0, 2]], f[:, [1, 3]]]); vois = [set() for _ in v]; meme = [set() for _ in v]
    for a, b in ar: vois[a].add(int(b)); vois[b].add(int(a))
    for q in f:
        for a in q: meme[a].update(int(x) for x in q)
    pl = [(a, c) for b in range(len(v)) if len(vois[b]) == 4 for a in vois[b] for c in vois[b] if a < c and c not in meme[a]]; return ar, di, np.array(pl)


def couleurs(c, n):
    """Paquets de liens sans sommet commun."""
    pris = [0]*n; r = np.zeros(len(c), int)
    for i, (a, b) in enumerate(c.tolist()):
        m = pris[a] | pris[b]; k = 0
        while m >> k & 1: k += 1
        r[i] = k; pris[a] |= 1 << k; pris[b] |= 1 << k
    return [c[r == k] for k in range(r.max()+1)]


def tableau(L):
    return [np.array([x[i] for x in L], np.float32) for i in range(5)]


def heurte(x, xp, C, C0, manche, extra):
    """Repousse hors des volumes, avec frottement relatif au corps qui bouge."""
    A, B, ra, rb, tr = C; d = B-A; dd = (d*d).sum(1)+1e-9; wd = x@d.T-(A*d).sum(1); t = np.clip(wd/dd, 0, 1); l2 = (x*x).sum(1)[:, None]-2*(x@A.T)+(A*A).sum(1)-2*t*wd+t*t*dd
    e = np.sqrt(np.maximum(l2, 1e-9))-(ra+(rb-ra)*t+PEAU+extra); e[manche] -= tr*SUR_TRONC; k = e.argmin(1); i = np.nonzero(e[np.arange(len(x)), k] < 0)[0]; k = k[i]; n = x[i]-A[k]-t[i, k][:, None]*d[k]; n /= np.linalg.norm(n, axis=1)[:, None]+1e-9; x[i] -= n*e[i, k][:, None]
    s = t[i, k][:, None]; dq = (A[k]+s*d[k])-(C0[0][k]+s*(C0[1][k]-C0[0][k])); g = x[i]-xp[i]-dq; g -= n*(g*n).sum(1)[:, None]; x[i] -= g*FROTTE
    return x


def boucle_sangle(q, dos):
    """Tour de sangle : contour convexe du tronc et de la barre dans le plan qui passe par la barre et le dos."""
    from scipy.spatial import ConvexHull
    yd = min(q['T8'][1], q['L1'][1])-.09*q['e']; o = V(0, yd, dos); u = unit(BARRE-o); L = [c for c in capsules(q) if c[4] == 1]; A, B, ra, rb, _ = tableau(L)
    gx, gy = np.meshgrid(np.arange(-.34, .40, .006), np.arange(-.20, np.linalg.norm(BARRE-o)-.02, .006)); P = o+gx.reshape(-1, 1)*X+gy.reshape(-1, 1)*u; d = B-A; w = P[:, None]-A; t = np.clip((w*d).sum(2)/(d*d).sum(1), 0, 1); s = (np.linalg.norm(w-t[..., None]*d, axis=2)-ra-(rb-ra)*t).min(1)
    H = np.c_[gx.ravel(), gy.ravel()][s < PEAU+.007]; m = np.linalg.norm(BARRE-o); b = np.array([[c+x, m+y] for c in (-ENROULE*q['e']**2, ENROULE*q['e']**2) for x in (-.02, .02) for y in (-.03, RAYON_BARRE+.004)]); H = np.r_[H, b]; h = ConvexHull(H)
    return dict(o=o, u=u, n=np.cross(X, u), poly=H[h.vertices], eq=h.equations)


def sangle_serre(x, S, k, tronc):
    """Ramene l'etoffe a l'interieur du tour de sangle, sur la largeur du cuir."""
    w = x-S['o']; i = np.nonzero(tronc & (np.abs(w@S['n']) < LARGE_SANGLE*.62))[0]; a = np.c_[w[i]@X, w[i]@S['u']]; e = a@S['eq'][:, :2].T+S['eq'][:, 2]; j = e.argmax(1); d = e[np.arange(len(i)), j]; m = (d > 0) & (d < .16)
    n = S['eq'][j[m], :2]; x[i[m]] -= (n[:, :1]*X+n[:, 1:]*S['u'])*np.minimum(d[m]*k, .004)[:, None]; return x


def proches(x, x0):
    """Paires de plis qui se touchent sans etre voisines dans le patron."""
    from scipy.spatial import cKDTree
    c = cKDTree(x).query_pairs(EPAIS_PLI, output_type='ndarray'); return c[((x0[c[:, 0]]-x0[c[:, 1]])**2).sum(1) > (2.4*EPAIS_PLI)**2] if len(c) else c


def ecarte(x, c):
    if not len(c): return x
    d = x[c[:, 0]]-x[c[:, 1]]; l = np.linalg.norm(d, axis=1)+1e-9; g = (np.clip(EPAIS_PLI-l, 0, None)/l*.25)[:, None]*d; n = np.bincount(c.ravel(), minlength=len(x)).astype(np.float32); n = np.maximum(n, 1)[:, None]*.6
    for j in range(3): x[:, j] += (np.bincount(c[:, 0], g[:, j], len(x))-np.bincount(c[:, 1], g[:, j], len(x)))/n[:, 0]
    return x


def tend(x, paquets):
    for a, b, l, k, ouvre_ in paquets:
        d = x.take(a, 0)-x.take(b, 0); m = np.sqrt((d*d).sum(1))+1e-9; g = (m-l)/m*.5*k
        if ouvre_: g = np.where(m < l, g, 0)
        d *= g[:, None]; x[a] -= d; x[b] += d
    return x


def longueur(x0, c, q):
    """Longueur au repos, l'horizontale allongee par les fronces sous la poitrine."""
    d = x0[c[:, 0]]-x0[c[:, 1]]; z = x0[c].mean(1)[:, 2]/q['e']; k = 1+(FRONCE-1)*lisse(1.34, 1.20, z); return np.sqrt(((d[:, :2]**2).sum(1))*k*k+d[:, 2]**2).astype(np.float32)


def buste(q):
    """Repere du haut du dos, qui porte l'encolure."""
    d = unit(q['C7']-q['T8']); c = q['ED']-q['EG']; c = unit(c-d*(c@d)); return np.stack([c, np.cross(d, c), d], 1)


def barre_vient(k, s):
    """Barre pendant la chute : elle arrive de face ; sous le corps plie (2) elle pousse du milieu vers les bouts, sous le voute (13) elle est deja la."""
    l = .9 if k != 2 else .06+.84*float(lisse(.75, 1.25, s)); d = Y*(0 if k in (2, 13) else .50*(1-float(lisse(.10, .98, s)))); return [(BARRE+d-X*l, BARRE+d+X*l, RAYON_BARRE+.004, RAYON_BARRE+.004, 0)]


def tissu(T, k):
    """Le corps passe de la pose droite a sa pose de mort ; la robe suit, tombe, et la sangle la serre."""
    p = CHANTEURS[k]; t0 = time.time(); N = np.load(f'{T}/patron_{k:02d}.npz'); x0 = N['v'].astype(np.float32); f = N['f']; q0, q1 = droit(p), squelette(p); S = boucle_sangle(q1, p['dos']); ar, di, pl = liens(x0, f); P = []
    for c, n, o in ((ar, 'arete', 0), (di, 'biais', 0), (pl, 'pli', 1)):
        for u in couleurs(c, len(x0)): P.append((u[:, 0], u[:, 1], longueur(x0, u, q0), np.float32(RAIDE[n]), o))
    manche = np.nonzero(region(x0, q0) > 0)[0]; tronc = region(x0, q0) == 0; autre = voisinage(p, k); x = x0.copy()+np.float32(.002)*np.random.default_rng(k).standard_normal(x0.shape).astype(np.float32); v = np.zeros_like(x); C0 = None; paires = np.zeros((0, 2), int)
    col = np.nonzero((np.abs(x0[:, 0]) < .115*q0['e']) & (np.abs(x0[:, 2]-q0['C7'][2]+.015) < .035*q0['e']))[0]; mot = Moteur(T, P, manche, len(x0)); prise = ((x0[col]-q0['C7'])@buste(q0)).astype(np.float32)
    for i in range(int(T_FIN/PAS)):
        t = i*PAS; s = float(lisse(0, T_POSE, t)); qt = entre(q0, q1, s) if s < 1 else q1; C = tableau(capsules(qt)+barre_vient(k, t/T_POSE)+autre*(t > T_POSE*.8)); C = [np.ascontiguousarray(a) for a in C]; C0 = C if C0 is None or len(C0[0]) != len(C[0]) else C0
        v[:, 2] -= 9.81*PAS; v *= .9935 if t < T_FIN-.5 else .975; m = np.linalg.norm(v, axis=1); v *= np.minimum(1, 3.5/(m+1e-6))[:, None]; xp = x.copy(); x = np.ascontiguousarray(x+v*np.float32(PAS), np.float32)
        x = mot.tend(x)
        x[col] += ((prise@buste(qt).T+qt['C7']).astype(np.float32)-x[col])*COUTURE
        if t > T_POSE*.9: x = sangle_serre(x, S, .5*float(lisse(T_POSE*.9, T_POSE+.5, t)), tronc)
        if t > T_POSE*.6 and i % 6 == 0: paires = proches(x, x0)
        x = ecarte(x, paires); x = mot.heurte(x, xp, C, C0); x[:, 2] = np.maximum(x[:, 2], .006); v = (x-xp)/np.float32(PAS); C0 = C
    e = np.linalg.norm(x[ar[:, 0]]-x[ar[:, 1]], axis=1)/longueur(x0, ar, q0)
    np.savez(f'{T}/tissu_{k:02d}.npz', x=x, x0=x0, f=f, **{'s_'+n: a for n, a in S.items()}); print('TISSU', k, f'{time.time()-t0:.0f} s', 'etirement moyen', e.mean().round(3), '99 %', np.percentile(e, 99).round(2), 'vitesse', np.linalg.norm(v, axis=1).mean().round(3), 'etendue', x.min(0).round(2), x.max(0).round(2), flush=True)


def voisinage(p, k):
    """Corps du voisin de paire, epaissi de sa robe."""
    if not p['voisin']: return []
    d = X*ECART_PAIRE*(1 if p['voisin'] > k else -1); return [(a+d, b+d, ra+.010, rb+.010, 0) for a, b, ra, rb, _ in capsules(squelette(CHANTEURS[p['voisin']]))]


def region(x, q):
    """0 corps de robe, 1 manche gauche, 2 manche droite, lu sur le patron."""
    r = np.zeros(len(x), int)
    for i, (c, s) in enumerate(COTES): d = unit(q['W'+c]-q['E'+c]); u = (x-q['E'+c])@d; w = np.linalg.norm(x-q['E'+c]-u[:, None]*d, axis=1); r[(u > .05*q['e']) & (w < .19*q['e']) & (x[:, 0]*s > .19*q['e'])] = i+1
    return r



# --- assemblage
def maillage_bpy(v, f):
    import bpy
    me = bpy.data.meshes.new('t'); me.from_pydata(np.asarray(v, float).tolist(), [], f.tolist()); me.update(); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); return o


def allege(v, f, n):
    """Reduction par quadriques a n triangles au plus."""
    import bpy
    o = maillage_bpy(v, f); r = n/(len(f)*(f.shape[1]-2))
    for _ in range(6):
        o.modifiers.clear(); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(r, 1); m.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); d = e.to_mesh(); d.calc_loop_triangles(); w = np.array([x.co[:] for x in d.vertices]); t = np.array([x.vertices[:] for x in d.loop_triangles]).reshape(-1, 3); e.to_mesh_clear()
        if len(t) <= n: break
        r *= n/len(t)*.985
    bpy.data.objects.remove(o); return w, t


def loupe(u, sens):
    """Resserre la tete loin du visage avant l'allegement, qui garde ainsi ses triangles pour les traits ; sens -1 : retour."""
    d = u-V(0, .062, -.040); r = np.linalg.norm(d, axis=1)[:, None]; k = LOUPE[1]**sens; return V(0, .062, -.040)+d*np.where(r > LOUPE[0], (LOUPE[0]+(r-LOUPE[0])*k)/(r+1e-9), 1)


def arbre(v, f):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(np.asarray(v, float).tolist(), f.tolist())


def rayons(n):
    """Directions regulieres sur la sphere, angle d'or."""
    i = np.arange(n)+.5; z = 1-2*i/n; a = np.pi*(1+5**.5)*i; r = np.sqrt(1-z*z); return np.stack([r*np.cos(a), r*np.sin(a), z], 1)


def vus(v, f, murs):
    """Faces d'ou l'on voit l'exterieur : le reste est cache sous la robe ou dans la chair."""
    from mathutils import Vector
    R = rayons(64); c = v[f].mean(1); n = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12; ok = np.zeros(len(f), bool)
    for i in range(len(f)):
        o = Vector(c[i]+n[i]*.002)
        for r in R[R@n[i] > .10]:
            if all(m.ray_cast(o, Vector(r), 3.)[0] is None for m in murs): ok[i] = True; break
    for _ in range(2): s = np.zeros(len(v), bool); s[f[ok].ravel()] = True; ok = s[f].any(1)
    return ok


class Reference:
    """Surface fine d'ou l'on relit normales et positions du patron."""

    def __init__(self, v, f, x0=None): self.v, self.f, self.x0 = v, f, x0; self.t = f if f.shape[1] == 3 else np.concatenate([f[:, :3], f[:, [0, 2, 3]]]); self.n = normales(v, f); self.a = arbre(v, self.t)

    def lit(self, p):
        """Triangle le plus proche et poids barycentriques."""
        P, _, i, d = self.a.find_nearest(p.tolist()); t = self.t[i]; a, b, c = self.v[t]; u, w, r = b-a, c-a, np.array(P)-a; A, B, C, D, E = u@u, u@w, w@w, r@u, r@w; g = A*C-B*B+1e-18; y = (C*D-B*E)/g; z = (A*E-B*D)/g; return t, np.array([1-y-z, y, z]), d

    def normale(self, p): t, w, d = self.lit(p); return unit(w@self.n[t]+1e-9), d

    def patron(self, p): t, w, _ = self.lit(p); return w@self.x0[t]


# --- pieces dures : mains, chaussons, sangle, feuillet, dents
def anneau(c, a, b, ra, rb, k, dec=0.):
    t = np.arange(k)*2*np.pi/k+dec; return c+np.cos(t)[:, None]*a*ra+np.sin(t)[:, None]*b*rb


def tube(P, A, uv=1.):
    """Coud des anneaux de meme nombre de points."""
    P.grille(np.array(A), fv=True, envers=True); return P


def doigts_libres(W, M, plis, e):
    """Quatre doigts puis le pouce, quatre points chacun."""
    D, N, T = M; R = []
    for i, (l, b, L) in enumerate(((.027, .090, .076), (.009, .096, .086), (-.010, .092, .080), (-.027, .083, .063))):
        p = W+(D*b+T*l)*e; d = unit(D+T*l*3.5); P = [p]; g = 1+.22*np.sin(i*2.1+W[0]*40)
        for x, a in zip((.46, .30, .24), plis): ax = np.cross(d, N); d = unit(rot(ax, a*g*DG)@d) if np.linalg.norm(ax) > 1e-3 else d; P.append(P[-1]+d*L*x*e)
        R.append(P)
    p = W+(D*.026+T*.026)*e; d = unit(D*.72+T*.62+N*.28); P = [p]
    for x in (.040, .031, .024): P.append(P[-1]+d*x*e); d = unit(d+D*.35+N*plis[1]*.008-T*.15)
    return R+[P]


def doigts_barre(W, M, e):
    """Doigts referme sur la barre, enroules a son rayon."""
    D, N, T = M; r = RAYON_BARRE+.0088*e; R = []; sur = lambda x, a, k=1.: V(x, BARRE[1]+r*k*np.cos(a*DG), BARRE[2]+r*k*np.sin(a*DG))
    for i, (l, L) in enumerate(((.027, .076), (.009, .086), (-.010, .080), (-.027, .063))):
        a = 112-3*i; P = [sur(W[0]+T[0]*l*e, a)]; g = 1+.06*np.sin(i*3+W[0]*30)
        for x in (.46, .30, .24): a -= L*x*e*g/r/DG*1.02; P.append(sur(W[0]+T[0]*l*e*1.06, a))
        R.append(P)
    p = W+(D*.028+T*.026)*e; x = p[0]+T[0]*.012*e; return R+[[p, sur(x, 168, 1.10), sur(x+T[0]*.006, 208, 1.03), sur(x+T[0]*.008, 240)]]


def main(P, W, K, E, M, F, e):
    """Bras decharne depuis le coude, paume et cinq doigts a section carree, noeuds des phalanges marques."""
    D, N, T = M; a = unit(W-K); b = unit(T-a*(T@a)); n = np.cross(a, b); n = n if n@N > 0 else -n; pos = 1 if np.cross(T, N)@D > 0 else -1
    sg = pos*(1 if np.cross(a, b)@n > 0 else -1); h = unit(K-E); S = []
    for c, d, x, y in ((K+(E-K)*.92, h, .036, .034), (K+(E-K)*.40, h, .027, .025), (K-h*.03*e, h, .024, .024), (K, unit(h+a), .033, .029), (K+(W-K)*.22, a, .027, .024), (K+(W-K)*.62, a, .021, .017), (W-a*.012*e, a, .0195, .0145)): t = unit(b-d*(b@d)); S.append(anneau(c, t, np.cross(d, t)*sg, x*e, y*e, 6))
    J = [(F[i][0]) for i in range(4)]; c = (J[1]+J[2])/2; t2 = unit(J[0]-J[3]); d2 = unit(c-W); n2 = np.cross(d2, t2); n2 = n2 if n2@N > 0 else -n2
    S += [anneau(W+(c-W)*.42+T*.003*e, t2, n2*pos, .0315*e, .0150*e, 6), anneau(c-d2*.002, t2, n2*pos, .0385*e, .0105*e, 6)]; tube(P, S); q = S[-1]; P.quads([[q[5], q[0], q[1], q[1]], [q[5], q[1], q[2], q[4]], [q[4], q[2], q[3], q[3]]][::1])
    for i, f in enumerate(F):
        r = (.0078, .0082, .0078, .0068, .0096)[i]*e*1.22; f = np.array(f); A = []; g = np.gradient(f, axis=0)
        s0 = np.cross(T if i < 4 else D, unit(f[1]-f[0])); s0 = unit(s0)
        for j in range(4):
            d = unit(g[j]); x = unit(np.cross(d, s0)); y = np.cross(d, x); k = (1.05, 1.04, .86, .42)[j]; A.append(anneau(f[j]-(d*.010*e if j == 0 else 0), x, y, r*k, r*k*(.92 if j < 3 else .7), 4, np.pi/4))
        tube(P, A); z = f[3]+unit(f[3]-f[2])*r*.55; q = A[-1]; P.quads([[q[j], q[(j+1) % 4], z, z] for j in range(4)])
    return P


def chausson(P, q, c, s, e):
    """Chausson de cuir souple, bout pointu, semelle au sol."""
    A, d = q['C'+c], q['P'+c]-q['C'+c]; d = unit(d*[1, 1, 0]); t = np.cross(d, Z); R = []
    for y, l, h in ((-.062, .020, .048), (-.045, .030, .085), (.010, .034, .088), (.075, .041, .058), (.125, .036, .036), (.172, .010, .016)):
        o = V(A[0], A[1], .002)+d*y*e; R.append(o+np.array([-t*l*.85, t*l*.85, t*l+Z*h*.45, Z*h, -t*l+Z*h*.45])*e)
    P.grille(np.array(R), fv=True)
    for r, i in ((R[0], 1), (R[-1], -1)): P.quads([[r[0], r[1], r[2], r[4]][::-i], [r[4], r[2], r[3], r[3]][::-i]])


def tour_sangle(S):
    """Points de la sangle, resserres dans les virages, du devant de la barre au dos et retour."""
    p = S['poly']; p = np.r_[p, p[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.linspace(0, l[-1], 400, endpoint=False); f = np.stack([np.interp(t, l, p[:, i]) for i in (0, 1)], 1)
    for _ in range(9): f = (np.roll(f, 1, 0)+f*2+np.roll(f, -1, 0))/4
    d = np.roll(f, -1, 0)-f; a = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); w = np.abs(np.gradient(a))+.012; c = np.cumsum(w)/w.sum(); i = np.searchsorted(c, (np.arange(19)+.5)/19); return f[i]


def sangle(P, S, e, k):
    """Ceinture de cuir qui prend le corps et la barre, et deux ligatures qui la tiennent a la barre."""
    f = tour_sangle(S); n = len(f); d = np.roll(f, -1, 0)-np.roll(f, 1, 0); h = np.stack([d[:, 1], -d[:, 0]], 1)/np.linalg.norm(d, axis=1)[:, None]; L = LARGE_SANGLE/2; R = []
    for i in range(n):
        o = S['o']+f[i, 0]*X+f[i, 1]*S['u']; m = h[i, 0]*X+h[i, 1]*S['u']; z = S['n']; b = L*(1+.06*np.sin(i*2.3+k)); j = m*.002+z*.003*np.sin(i*1.1+k)
        R.append([o+j-z*b, o+j+m*EPAIS_SANGLE-z*b*.96, o+j+m*EPAIS_SANGLE+z*b*.96, o+j+z*b])
    R = np.array(R); sens = np.cross(R[1, 1]-R[0, 1], R[0, 2]-R[0, 1])@(h[0, 0]*X+h[0, 1]*S['u']) < 0
    fond = np.linalg.norm(BARRE-S['o'])-FER*.6; k0 = int(np.argmax(f[:, 1])); I = np.roll(np.arange(n), -k0); garde = np.nonzero(f[I, 1] < fond)[0]; I = I[garde[0]:garde[-1]+1]; bouts = []
    for a, b in ((I[0], I[0]-1), (I[-1], (I[-1]+1) % n)): z = (fond-f[a, 1])/(f[b, 1]-f[a, 1]+1e-9); bouts.append(R[a]+(R[b]-R[a])*np.clip(z, 0, 1))
    A = np.concatenate([bouts[0][None], R[I], bouts[1][None]]); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A[:, 0], axis=0), axis=1))]; U = np.stack(np.broadcast_arrays(L_[:, None], np.array([0, .01, .05, .06])[None]), -1); P.grille(A, U, envers=bool(sens)); Q = np.stack([A[:-1, 3], A[:-1, 0], A[1:, 0], A[1:, 3]], 1); libre = Q[:, :, 1].mean(1) > BARRE[1]-.22; P.quads(Q[libre] if not sens else Q[libre][:, ::-1])
    for s, b in zip((np.sign(bouts[0][0, 0]), np.sign(bouts[1][0, 0])), bouts): ligature(P, b.mean(0)[0], s, e, k)


def ligature(P, x, s, e, k):
    """Deux tours de cuir autour de la barre, et le bout qui pend."""
    a = np.arange(13)*2*np.pi/8+1.2+np.pi; r = RAYON_BARRE+.004; c = BARRE*[0, 1, 1]+X*(x-s*.020*e); av = np.linspace(-.006, .034*e, 13); L = .017*e
    o = c+(s*av)[:, None]*X+np.stack([0*a, np.cos(a)*r, np.sin(a)*r], 1); n = np.stack([0*a, np.cos(a), np.sin(a)], 1); A = np.stack([o-X*L, o+n*EPAIS_SANGLE-X*L*.9, o+n*EPAIS_SANGLE+X*L*.9, o+X*L], 1); P.grille(A, np.stack(np.broadcast_arrays(np.arange(13)[:, None]*.024, np.array([0, .01, .04, .05])[None]), -1), envers=False)
    g = np.random.default_rng(k*2+int(s > 0)); h = g.uniform(.10, .19)*e; d = o[-1]*[1, 0, 1]+V(0, BARRE[1]+RAYON_BARRE+.007, 0); d[2] = BARRE[2]+.012; t = np.linspace(0, 1, 5)[:, None]; m = d-Z*h*t+Y*(.018*np.sin(t*3+k)-.004)+X*(s*.03*t*t); l = L*(.85-.25*t**3); B = np.stack([m-X*l, m+X*l], 1); U = np.stack(np.broadcast_arrays(t*h, np.array([0, .035])[None]), -1); P.grille(B, U); P.grille(B, U, envers=True)


def feuillet(P, p, q, F):
    """Feuille de musique : froissee en eventail entre deux poings, ou pendue au bout des doigts."""
    M = [np.mean([f[2] for f in F[c][:4]]+[F[c][4][3]]*2, 0) for c in 'GD']; deux = p['feuillet'] == 'deux'
    if deux: c = (M[0]+M[1])/2; x = unit(M[1]-M[0]); h = unit(V(0, .30, .95)); L, H, o, serre = .205, .27, c-h*.035, np.linalg.norm(M[1]-M[0])+.012
    else: c = M[0]; x = unit(V(1, -.25, 0)); h = unit(V(.06, .05, 1)); L, H, o, serre = .19, .26, c-h*.112+V(.02, .012, 0), .15
    u, v = np.meshgrid(np.linspace(-.5, .5, 6), np.linspace(-.5, .5, 5), indexing='ij'); n = unit(np.cross(x, h)); pli = np.exp(-((v-(.13 if deux else .46))/.17)**2); w = L+(serre-L)*pli; bord = (np.abs(u) > .49) | (np.abs(v) > .49)
    G = o+(u*w)[..., None]*x+(v*H)[..., None]*h+n*((.018+.012*pli)*np.sin(u*13+v*2)+.030*v*v*np.cos(u*3)*(1 if deux else 2.2))[..., None]+np.stack([bruit(np.stack([u*9, v*9, 0*u+k], -1), 1.1, 3+k) for k in range(3)], -1)*(.004+.007*bord)[..., None]; G[0, 0] += h*.055+x*.022+n*.045; G[-1, 0] += h*.018+n*.02
    U = np.stack([(u+.5)*L, (v+.5)*H], -1); P.grille(G, U); P.grille(G+n*.0006, U, envers=True)


def dents(P, q, p, k):
    """Dents dechaussees, une facette chacune, quelques-unes tombees."""
    g = np.random.default_rng(100+k); T = lambda a: q['TO']+q['RT']@(V(a[0]*p['large'], a[1], a[2])*q['et']); Q = []
    for haut, n, ouv in ((1, 8, 58), (0, 6, 46)):
        for a in np.linspace(-ouv, ouv, n)*DG:
            if g.random() < .17: continue
            l = g.uniform(.011, .016); w = .0040+.0008*abs(np.sin(a)); c, t = V(.0335*np.sin(a), .050+.0465*np.cos(a), 0), V(np.cos(a), -np.sin(a), 0)*w; r = V(.6*np.sin(a), -.5, 0)*.004
            if haut: B = [c-t+Z*-.060, c+t+Z*-.060, c+t*.8-r+Z*(-.063-l), c-t*.8-r+Z*(-.063-l)]
            else: c = c*[.92, 1, 1]-V(0, .006, 0); B = [ouvre(x, p['mach'], p['torsion']) for x in (c+t-Z*.102, c-t-Z*.102, c-t*.8-r+Z*(-.098+l*.9), c+t*.8-r+Z*(-.098+l*.9))]
            B = np.array([T(b) for b in B]); m = np.cross(B[1]-B[0], B[2]-B[0]); Q.append(B if m@(q['RT']@V(np.sin(a), np.cos(a), 0)) > 0 else B[::-1])
    P.quads(Q, c=np.broadcast_to([1., 1., 0.], (len(Q), 4, 3)))


# --- couture des morceaux
def uv_robe(m, q):
    """Deplie du patron : jupe en cone developpe, manches et capuche en cylindre."""
    e = q['e']; r = region(m.mean(0)[None], q)[0]
    if r:
        c, _ = COTES[r-1]; d = unit(q['W'+c]-q['E'+c]); b = unit(np.cross(d, Y)); n = np.cross(d, b); w = m-q['E'+c]; a = np.arctan2(w@b, w@n); return np.stack([a, w@d], 1), .11*e, 0
    a = np.arctan2(m[:, 0], m[:, 1]); return np.stack([a, m[:, 2]], 1), .13*e, (1 if m[:, 2].mean() < 1.36*e else 0)


def deroule(m, q):
    U, r, cone = uv_robe(m, q); a = U[:, 0].copy(); a[1:] = a[0]+(a[1:]-a[0]+np.pi) % (2*np.pi)-np.pi
    if not cone: return np.stack([a*r, U[:, 1]], 1)
    pente, z0 = .173, 1.987*q['e']; al = np.arctan(pente); R = (z0-U[:, 1])/np.cos(al); f = a*np.sin(al)*FRONCE; return np.stack([R*np.sin(f), R*np.cos(f)], 1)


def degage(v, t):
    """Ecarte de la barre les faces de la robe que l'allegement y a fait entrer."""
    g = [(a/5, b/5) for a in range(6) for b in range(6-a)]; B = np.array([[1-a-b, a, b] for a, b in g])
    for _ in range(30):
        p = np.einsum('kj,njd->nkd', B, v[t]); w = p-BARRE; w[..., 0] = 0; d = np.linalg.norm(w, axis=2); k = d.argmin(1); i = np.nonzero(d.min(1) < FER+.003)[0]
        if not len(i): break
        k = k[i]; n = w[i, k]/(d[i, k][:, None]+1e-9); pas = (FER+.005-d[i, k])[:, None]*n; b = B[k]
        for j in range(3): np.add.at(v, t[i, j], pas*(b[:, j]/(b*b).sum(1))[:, None]*.6)
    return v


def robe(P, N, p, k, n):
    """Robe allegee ; le patron donne le depliage, la nappe fine donnera les normales."""
    x = adoucit(N['x'].astype(float), N['f'], 2); q0 = droit(p); ref = Reference(x, N['f'], N['x0'].astype(float)); v, t = allege(x, N['f'], n); m = np.array([ref.patron(a) for a in v]); v = degage(v, t); uv = np.array([deroule(m[a], q0) for a in t]); e = q0['e']
    sale = -.30*lisse(.42, .06, m[:, 2]/e)-.10*lisse(1.30, 1.42, m[:, 2]/e)+.14*bruit(m+k*5.3, 4.5, 2); g = np.clip(.5+p['teinte']+sale, 0, 1); c = np.stack([np.ones(len(v)), g, 0*g], 1)
    P.quads(v[np.c_[t, t[:, 2]]], uv[:, [0, 1, 2, 2]], c[np.c_[t, t[:, 2]]]); return ref


def rentre(v, u, etoffe, capuche):
    """Garde la peau du cou et du buste a un centimetre sous l'etoffe."""
    from mathutils import Vector
    v, pousse, bas = v.copy(), np.zeros(len(v), bool), u[:, 2] < -.135
    for i in np.nonzero(bas | capuche)[0]:
        P, n, _, d = etoffe.find_nearest(Vector(v[i]), .05)
        if P is None: continue
        w = (v[i]-np.array(P))@np.array(n)
        if not bas[i]:
            if -.004 < w and w > .85*d: v[i] = np.array(P)-np.array(n)*.005
        elif w > -.010 and (abs(w) > .85*d or d < .004): v[i] = np.array(P)-np.array(n)*.010; pousse[i] = True
    return v, pousse


def montre(P, murs):
    """Retire d'une piece les faces que la robe cache."""
    q = np.concatenate(P.q); v, f = np.unique(q.reshape(-1, 3).round(6), axis=0, return_inverse=True); k = vus(v, f.reshape(-1, 4), murs); return Piece().quads(q[k])


def tete(P, N, p, q, murs, n):
    """Tete et cou : d'abord les faces visibles, puis l'allegement, plus dense sur le visage."""
    v, f = N['tv'], N['tf']; v, cache = rentre(v, (v-q['TO'])@q['RT']/q['et'], murs[0], bool(p['capuche'])); f = f[cache[f].sum(1) < 2]; v, f = compacte(v, grand_morceau(f, len(v))); ref = Reference(v, f); a, t = allege(v, f, 9000); t = t[vus(a, t, [*murs, arbre(a, t)])]; a, t = compacte(a, grand_morceau(t, len(a))); u = (a-q['TO'])@q['RT']/q['et']
    a, t = allege(loupe(u, 1), t, n); u = loupe(a, -1); a = u*q['et']@q['RT'].T+q['TO']
    creux_ = np.maximum(np.exp(-(((np.abs(u[:, 0])-.031)/.016)**2+((u[:, 1]-.075)/.02)**2+(u[:, 2]/.014)**2)), lisse(.030, .012, np.abs(u[:, 0]))*lisse(-.062, -.075, u[:, 2])*lisse(-.135, -.11, u[:, 2])*lisse(-.02, .0, u[:, 1])); g = np.clip(.80+.8*p['teinte']-.6*creux_+.12*bruit(a*1., 30, 5), 0, 1); c = np.stack([np.ones(len(a)), g, 0*g], 1); i = np.c_[t, t[:, 2]]; P.quads(a[i], c=c[i]); return ref


def chanteur(T, lot, k):
    """Un personnage complet, dans le plafond de triangles."""
    p, nom = CHANTEURS[k], f'Chanteur_{k:02d}'; q = squelette(p); e = q['e']; N, M = np.load(f'{T}/tissu_{k:02d}.npz'), np.load(f'{T}/patron_{k:02d}.npz'); S = {n: M_ for n, M_ in ((n[2:], N[n]) for n in N.files if n[:2] == 's_')}; chair, cuir = lot(nom+'_chair', 'chair morte'), lot(nom+'_sangle', 'cuir'); murs = [arbre(N['x'].astype(float), N['f'])]; F = {}
    for c, s in COTES: h = q['main'+c]; F[c] = doigts_barre(q['W'+c], h, e) if p[c][0] == 'barre' else doigts_libres(q['W'+c], h, q['plis'+c], e); bras_ = Piece(); main(bras_, q['W'+c], q['K'+c], q['E'+c], h, F[c], e); chair.plus(montre(bras_, murs)); pied = Piece(); chausson(pied, q, c, s, e); cuir.plus(montre(pied, murs)); tibia = Piece(); tube(tibia, [anneau(q['C'+c]+(q['G'+c]-q['C'+c])*t, X, Y, r*e, r*e, 4) for t, r in ((-.06, .026), (.45, .036))]); chair.plus(montre(tibia, murs))
    sangle(cuir, S, e, k); dents(chair, q, p, k)
    if p['feuillet']: feuillet(lot(nom+'_feuillet', 'papier'), p, q, F)
    R = {nom+'_chair': tete(chair, M, p, q, murs, FACES_TETE-(110 if p['capuche'] else 0))}; deja = sum(P.tris()-doubles(P) for (n, _), P in lot.o.items() if n.startswith(nom)); R[nom+'_robe'] = robe(lot(nom+'_robe', p['matiere']), N, p, k, PLAFOND-10-deja); return R


def doubles(P):
    """Triangles nuls des quads dont deux sommets se confondent."""
    return sum(int((np.linalg.norm(q[:, 2]-q[:, 3], axis=1) < 1e-9).sum()+(np.linalg.norm(q[:, 0]-q[:, 1], axis=1) < 1e-9).sum()) for q in P.q)


def remet_normales(chemin, R):
    """Relit les normales de la surface fine et les ecrit dans le fichier."""
    import json
    d = bytearray(open(chemin, 'rb').read()); n = int(np.frombuffer(d, '<i4', 1)[0]); tete_ = json.loads(d[4:4+n])['objets']
    for o in tete_:
        if o['nom'] not in R: continue
        s, a = o['sommets'], 4+n+o['debut']; v = np.frombuffer(d, '<f4', s*3, a).reshape(-1, 3)[:, [0, 2, 1]].astype(float); m = np.frombuffer(d, '<f4', s*3, a+s*12).reshape(-1, 3)[:, [0, 2, 1]].astype(float).copy(); robe_ = o['nom'].endswith('robe'); lim, bas = (.06, -.5) if robe_ else (.007, .1)
        for i in range(s):
            x, e = R[o['nom']].normale(v[i])
            if e < lim and x@m[i] > bas: m[i] = x
        d[a+s*12:a+s*24] = m[:, [0, 2, 1]].astype('<f4').tobytes()
    open(chemin, 'wb').write(d); return tete_


def assemble(T, sortie, *choix):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(os.path.dirname(sortie), exist_ok=True); lot, R = Lot(), {}; t0 = time.time()
    for k in [int(x) for x in choix] or CHANTEURS: R.update(chanteur(T, lot, k)); print('ASSEMBLE', k, f'{time.time()-t0:.0f} s', flush=True)
    o = remet_normales(sortie, R) if lot.ecrit(sortie, 75) else []; bilan(sortie); ombre(sortie, f'{T}/chanteurs.cuit.vmsh')


def bilan(sortie):
    """Table mesuree sur le fichier ecrit."""
    import lire
    B = {}
    for nom, _, v, _, _, _, t in lire.charge(sortie): b = B.setdefault(nom[:11], [[], 0]); b[0].append(v[:, [0, 2, 1]]); b[1] += len(t)
    for n, (v, t) in B.items(): v = np.concatenate(v); a, b = v.min(0), v.max(0); print('BILAN', n, 'triangles', t, 'largeur', f'{b[0]-a[0]:.2f}', 'x', a[0].round(2), b[0].round(2), 'y', a[1].round(2), b[1].round(2), 'z', a[2].round(3), b[2].round(2))



def seme(v, t, n=30000):
    """Points repartis sur les faces, au prorata de l'aire."""
    g = np.random.default_rng(1); a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; w = np.linalg.norm(np.cross(b-a, c-a), axis=1); i = g.choice(len(t), n, p=w/w.sum()); r, q = np.sqrt(g.random((n, 1))), g.random((n, 1)); return a[i]*(1-r)+b[i]*r*(1-q)+c[i]*r*q


def mesure(T, chemin):
    """Appuis relus dans le fichier : sol, barre de fer, chair a travers la robe, contact des paires."""
    import lire
    from scipy.spatial import cKDTree
    O = {n: (v[:, [0, 2, 1]].astype(float), t) for n, _, v, _, _, _, t in lire.charge(chemin)}; P = {n: seme(*o) for n, o in O.items()}
    for k in CHANTEURS:
        N = f'Chanteur_{k:02d}'; L = [f'{N} sol {min(o[0][:, 2].min() for n, o in O.items() if n.startswith(N))*1000:.0f} mm']
        for m in ('robe', 'chair', 'sangle'): p = P[f'{N}_{m}']; d = np.hypot(p[:, 1]-BARRE[1], p[:, 2]-BARRE[2]); L.append(f'{m} a {(d.min()-FER)*1000:.0f} mm de la barre, {100*(d < FER).mean():.2f} % dedans')
        j = CHANTEURS[k]['voisin']
        if j and j > k: A, B = (np.concatenate([P[f'Chanteur_{a:02d}_{m}']+X*d for m in ('robe', 'chair')]) for a, d in ((k, 0), (j, ECART_PAIRE))); e, i = cKDTree(B).query(A); L.append(f'paire {k}+{j} : ecart {e.min()*1000:.0f} mm, contact sous 15 mm sur {int((e < .015).sum())} points, vers z {A[e.argmin(), 2]:.2f}')
        print('MESURE', ' ; '.join(L))


def ombre(entree, sortie, n=48):
    """Copie dont le rouge des sommets porte le ciel visible, chaque chanteur seul avec sa barre et deux voisins."""
    import json, lire
    from mathutils import Vector
    O = lire.charge(entree); d = bytearray(open(entree, 'rb').read()); h = int(np.frombuffer(d, '<i4', 1)[0]); J = json.loads(d[4:4+h])['objets']; R = rayons(n); G = {}
    for i, o in enumerate(O): G.setdefault(o[0][:11], []).append(i)
    for nom, I in G.items():
        V_, F_, b = [], [], 0
        for i in I:
            v = O[i][2][:, [0, 2, 1]].astype(float); t = O[i][6]
            for dx in (0, -.68, .68): V_.append(v+[dx, 0, 0]); F_.append(t+b); b += len(v)
        a = arbre(np.concatenate(V_), np.concatenate(F_))
        for i in I:
            v, m, c = O[i][2][:, [0, 2, 1]].astype(float), O[i][3][:, [0, 2, 1]].astype(float), O[i][5].copy()
            for j in range(len(v)):
                w = R@m[j]; ok = np.nonzero(w > .05)[0]; q = Vector(v[j]+m[j]*.006); c[j, 0] = sum(w[r] for r in ok if R[r, 2] > -.35 and a.ray_cast(q, Vector(R[r]), 2.)[0] is None)/w[ok].sum()
            s = J[i]['sommets']; p = 4+h+J[i]['debut']+s*32; d[p:p+s*12] = c.astype('<f4').tobytes()
    open(sortie, 'wb').write(d)



# --- images de controle
RECETTES = {'linge': ('jute', (1.75, 1.75, 1.8), .8, .45), 'lin': ('poly_wool_herringbone', (2.5, 2.35, 2.05), .9, .6), 'chair morte': ('brown_mud_02', (2.1, 1.95, 1.85), .55, .8), 'cuir': ('brown_mud_02', (.9, .65, .5), 0, .4), 'papier': ('poly_wool_herringbone', (3.4, 3.05, 2.4), .95, .12)}
RANG = [(4, 0), (1, .68), (5, .68), (6, .62), (13, .70), (9, .66), (12, .66), (7, .66), (8, .62), (3, .68)]   # chanteur, pas depuis le precedent


MAINS = ((4, 'G', (-.3, 1, .5)), (3, 'D', (.3, 1, .15)), (9, 'D', (.4, 1, .1)), (14, 'G', (-.5, 1, .3)), (12, 'D', (.6, 1, 0)), (11, 'D', (.7, 1, .3)), (13, 'D', (.3, 1, .7)))   # chanteur, cote, direction de vue


def matiere(nom):
    """Approche de Decor.shader : texture, desaturation, teinte, relief et occlusion des sommets."""
    import bpy
    t, teinte, gris, relief = RECETTES[nom]; m = bpy.data.materials.new(nom); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .85; b.inputs['Specular IOR Level'].default_value = .25
    art = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Assets/_Project/Art/Textures', t, t); im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(art+'_diff_2k.jpg'); no = N.new('ShaderNodeTexImage'); no.image = bpy.data.images.load(art+'_nor_gl_2k.jpg'); no.image.colorspace_settings.name = 'Non-Color'
    h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = 1-gris; L.new(im.outputs[0], h.inputs['Color']); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'c'; x = N.new('ShaderNodeSeparateColor'); L.new(a.outputs[0], x.inputs[0])
    g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY_ADD'; g.inputs[1].default_value = .32; g.inputs[2].default_value = .84; L.new(x.outputs[1], g.inputs[0]); o = N.new('ShaderNodeMath'); o.operation = 'MULTIPLY'; L.new(g.outputs[0], o.inputs[0]); L.new(x.outputs[0], o.inputs[1])
    v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; v.inputs[1].default_value = teinte; L.new(h.outputs[0], v.inputs[0]); w = N.new('ShaderNodeVectorMath'); w.operation = 'SCALE'; L.new(v.outputs[0], w.inputs[0]); L.new(o.outputs[0], w.inputs['Scale']); L.new(w.outputs[0], b.inputs['Base Color'])
    r = N.new('ShaderNodeNormalMap'); r.inputs['Strength'].default_value = relief; L.new(no.outputs[0], r.inputs['Color']); L.new(r.outputs[0], b.inputs['Normal']); m.use_backface_culling = nom not in ('linge', 'lin'); return m


def modeles(chemin):
    """Maillages Blender du fichier cuit, ranges par chanteur."""
    import bpy, lire
    G, A = {}, {n: matiere(n) for n in RECETTES}
    for nom, mat, v, n, uv, c, t in lire.charge(chemin):
        me = bpy.data.meshes.new(nom); i = t[:, [0, 2, 1]]; me.from_pydata(v[:, [0, 2, 1]].tolist(), [], i.tolist()); me.uv_layers.new().data.foreach_set('uv', uv[i.ravel()].ravel()); me.polygons.foreach_set('use_smooth', [True]*len(i)); me.normals_split_custom_set_from_vertices(n[:, [0, 2, 1]].tolist()); me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[c, np.ones(len(c))].astype(np.float32).ravel()); me.materials.append(A[mat]); G.setdefault(int(nom[9:11]), []).append(me)
    return G


def pose(G, k, x, y=0., tourne=0.):
    import bpy
    for me in G[k]: o = bpy.data.objects.new(me.name, me); o.location = (x, y, 0); o.rotation_euler = (0, 0, tourne); bpy.context.scene.collection.objects.link(o)


def uni(nom, c, force=0.):
    import bpy
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .9; b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = force; return m


def barre_vue(x0, x1, y, m, tourne=None):
    import bpy
    bpy.ops.mesh.primitive_cylinder_add(radius=RAYON_BARRE, depth=x1-x0, vertices=16, location=((x0+x1)/2, y+BARRE[1], BARRE[2]), rotation=(0, np.pi/2, 0)); o = bpy.context.object; o.data.materials.append(m); o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons)); return o


def camera(o, c, champ_=None, largeur=None):
    import bpy
    from mathutils import Vector
    d = bpy.data.cameras.new('c'); q = bpy.data.objects.new('c', d); bpy.context.scene.collection.objects.link(q); q.location = o; q.rotation_euler = (Vector(c)-Vector(o)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = q
    if largeur: d.type = 'ORTHO'; d.ortho_scale = largeur
    else: d.angle = champ_*DG


def lampe(genre, o, c, force, couleur, taille=1.):
    import bpy
    from mathutils import Vector
    l = bpy.data.lights.new('l', genre); l.energy = force; l.color = couleur
    if genre == 'AREA': l.size = taille
    q = bpy.data.objects.new('l', l); q.location = o; q.rotation_euler = (Vector(c)-Vector(o)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(q)


def photo(sortie, l, h, monde, force=1.):
    import bpy
    S = bpy.context.scene; w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*monde, 1); w.node_tree.nodes['Background'].inputs[1].default_value = force; S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 24; S.render.resolution_x, S.render.resolution_y = l, h; S.view_settings.view_transform = 'AgX'; S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 92; S.render.filepath = sortie; bpy.ops.render.render(write_still=True)


def neuf(chemin):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); return modeles(chemin)


def vue_galerie(T, f, nom, tourne, noirs=False):
    """Les quatorze sur deux lignes, meme angle ; noirs : silhouettes sur fond clair."""
    G = neuf(f); n = uni('n', (0, 0, 0)); b = n if noirs else uni('b', (.09, .06, .04)); K = sorted(G)
    if noirs:
        for M in G.values():
            for me in M: me.materials[0] = n
    for i, k in enumerate(K):
        x, z = (i % 7)*1.12, -(i//7)*2.05; av = set(__import__('bpy').data.objects); pose(G, k, x, 0, tourne); o = barre_vue(-.30, .30, 0, b); o.rotation_euler = (0, np.pi/2, tourne); o.location = tuple(rot(Z, tourne)@V(0, BARRE[1], 0)+V(x, 0, BARRE[2]))
        for q in set(__import__('bpy').data.objects)-av: q.location.z += z
    camera((3.36, -12, -.12), (3.36, 0, -.12), largeur=7.9)
    if not noirs: lampe('SUN', (2, -5, 6), (0, 0, 0), 3.2, (1, .93, .85)); lampe('SUN', (-6, 4, 3), (0, 0, 0), 2.2, (1, .55, .3))
    photo(f'{T}/v_{nom}.jpg', 2000, 1060, (.8, .8, .8) if noirs else (.30, .31, .34), 1. if noirs else .55)


def vue_bustes(T, f, nom, n, tourne):
    """Sept bustes de trois quarts, bras et sangles lisibles."""
    G = neuf(f); K = sorted(G)[7*n:7*n+7]; b = uni('b', (.09, .06, .04))
    for i, k in enumerate(K): pose(G, k, i*.86, 0, tourne); o = barre_vue(-.30, .30, 0, b); o.rotation_euler = (0, np.pi/2, tourne); o.location = tuple(rot(Z, tourne)@V(0, BARRE[1], 0)+V(i*.86, 0, BARRE[2]))
    camera((2.58, -12, 1.95), (2.58, 0, 1.30), largeur=6.0); lampe('SUN', (3, -4, 5), (0, 0, 0), 3.4, (1, .93, .85)); lampe('SUN', (-6, 4, 3), (0, 0, 0), 2.4, (1, .55, .3)); photo(f'{T}/v_{nom}.jpg', 2000, 420, (.30, .31, .34), .55)


def vue_dessus(T, f, nom):
    """Les quatorze vus du dessus, sur deux lignes."""
    G = neuf(f); b = uni('b', (.09, .06, .04))
    for i, k in enumerate(sorted(G)): pose(G, k, (i % 7)*.95, -(i//7)*1.05)
    for j in (0, 1): barre_vue(-.45, 6.15, -j*1.05, b)
    camera((2.85, -.45, 8), (2.85, -.449, 0), largeur=6.9); lampe('SUN', (2, 3, 6), (0, 0, 0), 3, (1, .93, .85)); photo(f'{T}/v_{nom}.jpg', 2000, 640, (.30, .31, .34), .7)


def dresse_rang(G, y, dec, m):
    x = -3.0+dec
    for i, (k, d) in enumerate(RANG): x += d; pose(G, k, x, y)
    barre_vue(-3.6+dec, 3.7+dec, y, m); return x


def vue_rang(T, f, nom, cote):
    """Rang de dix a contre-jour de l'incendie ; cote 1 : de face, -1 : de dos."""
    import bpy
    G = neuf(f); b = uni('b', (.07, .045, .03)); dresse_rang(G, 0, .25, b)
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(uni('sol', (.05, .035, .028)))
    for z, c, e in ((9, (.5, .10, .03), .20), (2.6, (1., .19, .04), .42)): bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -cote*9, z), rotation=(np.pi/2, 0, 0)); o = bpy.context.object; o.scale = (40, 9, 1); o.data.materials.append(uni(f'feu{z}', c, e)); o.location.y -= cote*(.3 if z > 5 else 0)
    lampe('AREA', (1.5, -cote*4.5, 6.5), (0, 0, 1.2), 1700, (1, .36, .12), 5); lampe('AREA', (-5, cote*3, 3.0), (0, 0, 1.2), 13, (1, .52, .32), 4); lampe('AREA', (4, cote*4, 2.4), (0, 0, 1.2), 9, (.6, .62, .8), 4)
    camera((1.9, cote*5.4, 1.35), (.30, 0, 1.08), 66); photo(f'{T}/v_{nom}.jpg', 2000, 860, (.10, .035, .02), .8)


def vue_visages(T, f):
    """Chaque visage a deux metres, cadre serre, un chanteur a la fois."""
    import bpy
    for k in CHANTEURS:
        G = neuf(f)
        if k not in G: continue
        q = squelette(CHANTEURS[k]); pose(G, k, 0); barre_vue(-.5, .5, 0, uni('b', (.09, .06, .04))); r = q['RT']; a = unit(r[:, 1]*.8+V(.35, .75, 0)); a[2] = np.clip(a[2], -.30, .30); a = unit(a); c = q['TO']-r[:, 2]*.03
        camera(tuple(c+a*2.), tuple(c), 13); lampe('AREA', tuple(c+V(1.2, 1.2, 1.4)), tuple(c), 42, (1, .86, .7), .8); lampe('AREA', tuple(c+V(-1.5, -.8, .9)), tuple(c), 60, (1, .42, .18), .8); photo(f'{T}/f_{k:02d}.jpg', 420, 420, (.16, .16, .19), .5)


def vue_mains(T, f):
    """Mains et sangles de pres."""
    for k, c, d in MAINS:
        G = neuf(f); q = squelette(CHANTEURS[k]); pose(G, k, 0); barre_vue(-.5, .5, 0, uni('b', (.09, .06, .04))); c = q['W'+c]*.7+V(0, .28, 1.08)*.3
        camera(tuple(c+unit(V(*d))*1.3), tuple(c), 22); lampe('AREA', tuple(c+V(1.0, 1.2, 1.4)), tuple(c), 40, (1, .88, .75), .8); lampe('AREA', tuple(c+V(-1.2, .3, .6)), tuple(c), 22, (1, .5, .25), .8); photo(f'{T}/m_{k:02d}.jpg', 500, 400, (.16, .16, .19), .6)


def vues(T, f, *quoi):
    c = f'{T}/chanteurs.cuit.vmsh'; q = quoi or ('face', 'trois', 'dos', 'profil', 'noir', 'noirp', 'bustes0', 'bustes1', 'rang', 'rangdos', 'dessus', 'visages', 'mains')
    A = dict(face=(np.pi, 0), trois=(np.pi+.85, 0), dos=(.35, 0), profil=(np.pi/2, 0), noir=(np.pi, 1), noirp=(np.pi/2, 1))
    for n in q:
        if n in A: vue_galerie(T, c, n, *A[n])
        elif n[:6] == 'bustes': vue_bustes(T, c, n, int(n[6]), np.pi+(-.7 if len(n) > 7 else .7))
        elif n == 'dessus': vue_dessus(T, c, n)
        elif n[:4] == 'rang': vue_rang(T, c, n, -1 if n.endswith('dos') else 1)
        elif n == 'mains': vue_mains(T, c)
        else: vue_visages(T, c)


def planche(T):
    from PIL import Image
    L = 2000; I = [Image.open(f'{T}/v_{n}.jpg') for n in ('rang', 'rangdos', 'face', 'trois', 'dos', 'noir')]; v = Image.new('RGB', (420*7, 840)); [v.paste(Image.open(f'{T}/f_{k:02d}.jpg'), (420*((k-1) % 7), 420*((k-1)//7))) for k in CHANTEURS]; I.insert(2, v.resize((L, 840*L//2940))); W = Image.new('RGB', (L, sum(i.height for i in I))); y = 0
    for i in I: W.paste(i, (0, y)); y += i.height
    W.save(f'{T}/planche.jpg', quality=88); print('PLANCHE', W.size)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]; etape, T = a[0], a[1]; reste = a[2:]
    if etape in ('patron', 'tissu'):
        for k in [int(x) for x in reste] or CHANTEURS: globals()[etape](T, k)
    else: globals()[etape](T, *reste)
