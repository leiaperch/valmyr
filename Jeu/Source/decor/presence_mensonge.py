"""Demon du mensonge de la Brume : une femme en cape qui fait signe, puis ce qu'elle est.
Usage : blender -b --factory-startup -P presence_mensonge.py -- sortie.fbx [dossier d'apercus ou -]
Repere : x lateral, -y devant, z haut, metres ; z = 0 est le sol. Les os sont poses au repos dans deux etats :
le corps en forme devoilee, la cape, la robe, la capuche et les mains en forme de femme."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from forme import fbm, bruit, lisse, rot
from uzhrael_corps import champ

V = lambda *a: np.array(a, float)
unit = lambda d: d/(np.linalg.norm(d, axis=-1, keepdims=True)+1e-12)
mix = lambda a, b, t: a+(b-a)*t
X, Y, Z = np.eye(3)
IPS, APPEL, DEVOILE, PAS_CLE = 30, 6.6, 15.6, 2
COTES = (('G', 1), ('D', -1))

# --- colonne : tete de chaque os, femme (A) et devoilee (B)
COLONNE = ['bassin', 'rein', 'dos', 'cage', 'cou', 'nuque', 'tete']
LONG_A = V(.09, .10, .12, .14, .05, .05)
LONG_B = V(.34, .38, .42, .36, .27, .27)
BASSIN_A, BASSIN_B = .93, 1.98
COL_B = np.stack([np.zeros(7), np.zeros(7), BASSIN_B+np.r_[0, np.cumsum(LONG_B)]], 1)
COL_A = np.stack([np.zeros(7), np.zeros(7), BASSIN_A+np.r_[0, np.cumsum(LONG_A)]], 1)
# --- membres : longueurs femme et devoilee
EPAULE_A, EPAULE_B = V(.142, .0, .085), V(.330, -.02, .230)   # depuis la tete de l'os cage
BRAS_A, AVANT_A, BRAS_B, AVANT_B = .27, .24, 1.42, 1.58
HANCHE_A, HANCHE_B = V(.075, 0, -.03), V(.125, 0, -.02)
CUISSE_A, JAMBE_A, CUISSE_B, JAMBE_B = .412, .410, 1.00, .96
CHEVILLE = V(.085, .03, .085)
PAUME_A, PAUME_B, DOIGT_B = 1., 2.0, 3.1   # allongement de la paume et des phalanges
# --- cape : colonnes de l'arriere (0) vers le bord avant (9), cinq cotes de rang impair par flanc
RANGS, FLANC = 6, 9
OUVRE_AVANT = .10  # demi-ouverture de la cape au repos, en radians
ROBE_C, ROBE_R = 6, 5
RANGS_TETE = 4


def courbe(t, cles):
    """Hermite monotone : pas de depassement entre deux cles."""
    T, Y_ = np.array([c[0] for c in cles], float), np.array([c[1] for c in cles], float); Y_ = Y_.reshape(len(T), -1); h = np.diff(T)[:, None]; d = np.diff(Y_, axis=0)/h; m = np.zeros_like(Y_)
    a, b = d[:-1], d[1:]; ok = a*b > 0; m[1:-1] = np.where(ok, 2*a*b/np.where(ok, a+b, 1), 0); t = np.clip(t, T[0], T[-1]); i = min(np.searchsorted(T, t, 'right')-1, len(T)-2); u = (t-T[i])/h[i, 0]
    r = (2*u**3-3*u**2+1)*Y_[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*Y_[i+1]+(u**3-u*u)*h[i]*m[i+1]; return r if len(r) > 1 else float(r[0])


def base(d, n):
    d = unit(d); s = unit(np.cross(d, n)); return np.stack([s, d, np.cross(s, d)], 1)


# --- cape et robe : noeuds d'un treillis
RANG_COL = np.arange(-FLANC, FLANC+1)


def angle_cape(o):
    return np.asarray(o, float)/FLANC*(np.pi-OUVRE_AVANT)


def tombe_cape(a, s, long=1., large=1.):
    """Point de la cape neutre : angle a depuis le dos, s de 0 (col) a 1 (ourlet). Longueur d'arc integree."""
    a, s = np.broadcast_arrays(np.asarray(a, float), np.asarray(s, float)); lat = np.abs(np.sin(a))**1.35; N = 48; L = mix(1.13, 1.27, lat)*long
    u = (np.arange(N)+.5)/N; q = s[..., None]*u; bord = mix(.066, .086, lat)[..., None]  # part de l'arc posee sur l'epaule
    haut = mix(np.radians(-60), np.radians(-27), lat)[..., None]; bas = np.radians(-85.6); psi = mix(haut, bas, lisse(bord*.30, bord*2.35, q)); psi = psi+np.radians(3.0)*lisse(.55, 1, q)
    r0 = .078; r = r0+(np.cos(psi).mean(-1)*s*L)*large; z = 1.445+(np.sin(psi).mean(-1)*s*L); av = np.where(np.cos(a) > 0, .86, .80)
    return np.stack([np.sin(a)*r, np.cos(a)*r*mix(1, av, lisse(.05, .3, s))+.015, z], -1)


def noeuds_cape(E):
    """Noeuds de la cape de femme, dans le monde : cage, balancement, ouverture et poussee des bras."""
    s = np.linspace(0, 1, RANGS); o = RANG_COL; ouvre = np.where(o > 0, E['ouvre'][0], E['ouvre'][1]); S = np.broadcast_to(s, (len(o), RANGS))
    a = angle_cape(o)[:, None]*(1-ouvre[:, None]*lisse(.05, .45, S)); P = tombe_cape(a, S, E['long'], E['large']); C0 = V(0, 0, 1.38); d = P-C0
    w = lisse(.05, .75, S)[..., None]; P = E['col']+mix(d@E['Rcage'].T, d, w)+E['traine'][None]*w*S[..., None]; e = np.stack([np.sin(a), np.cos(a), 0*a], -1); e = np.broadcast_to(e, P.shape); push = np.zeros(P.shape[:2])
    for A, B, r in E['bras']:   # chaque segment de bras ecarte l'etoffe
        t = np.linspace(0, 1, 7)[:, None]; Q = A+(B-A)*t; D = Q[None, None]-P[:, :, None]; av = (D*e[:, :, None]).sum(-1); cote = np.sqrt(np.maximum((D[..., :2]**2).sum(-1)-av**2, 0)); f = np.exp(-(cote/.13)**2-(D[..., 2]/.15)**2); push = np.maximum(push, (np.maximum(av+r, 0)*f).max(-1))
    for i in range(1, RANGS): push[:, i] = np.maximum(push[:, i], push[:, i-1]*.80)
    for i in range(RANGS-2, 0, -1): push[:, i] = np.maximum(push[:, i], push[:, i+1]*.55)
    for _ in range(2): push = np.maximum(push*.55, .25*np.pad(push, ((1, 0), (0, 0)))[:-1]+.5*push+.25*np.pad(push, ((0, 1), (0, 0)))[1:])
    return P+e*push[..., None], e


# Cotes devoilees : (hauteur de racine, largeur, profondeur, descente, angle final)
COTES_B = [(3.51, .60, .50, .20, 1.78), (3.23, .78, .60, .30, 1.86), (2.94, .84, .62, .38, 1.88), (2.65, .74, .56, .42, 1.84), (2.37, .55, .46, .42, 1.74)]


def cote_b(q, u, s):
    """Point de la cote q (0 en haut) au parametre u de 0 (echine) a 1 (pointe), corps droit."""
    z, W, D, chute, fin = COTES_B[q]; irr = 1+.06*np.sin(q*2.3+s*1.1); a = u*fin*(1+.03*s*np.cos(q*1.9)); return np.stack([s*(.03+W*irr*np.sin(a)**.92), .07+.05*np.sin(np.minimum(a*2, np.pi))-D*(1-np.cos(a))*.62, z+.05*np.sin(np.minimum(a*2.2, np.pi))-chute*irr*(u**1.35)], -1)


def cape_b():
    """Noeuds de la peau tendue, corps droit : (colonnes, rangs, 3)."""
    u = np.linspace(0, 1, RANGS); P = np.zeros((2*FLANC+1, RANGS, 3))
    for s in (1, -1):
        for o in range(1, FLANC+1):
            if o % 2: P[FLANC+s*o] = cote_b((9-o)//2, u, s)
            else:
                q = (9-o-1)//2; k = u*(.13+.05*np.sin(o*1.7+s)); M = (cote_b(q, k, s)+cote_b(q+1, k, s))/2; M[:, 2] -= .05*u**1.5; M[:, :2] *= 1-.05*u[:, None]; P[FLANC+s*o] = M
    P[FLANC] = np.stack([.03*np.sin(u*5), .10+.04*np.sin(u*3), 2.38-.36*u], -1); return P


def reperes_nappe(P, haut=None):
    """Reperes des noeuds : colonne 1 le long du rang, colonne 2 vers l'exterieur."""
    t = unit(np.gradient(P, axis=1)); c = np.gradient(P, axis=0); c[0] = P[1]-P[0]; c[-1] = P[-1]-P[-2]; n = unit(np.cross(c, t)); return t, n


def monte(t, n):
    """Repere orthonorme a partir de la tangente et de la normale."""
    s = unit(np.cross(t, n)); return np.stack([s, t, np.cross(s, t)], -1)


ANGLE_ROBE = np.arange(ROBE_C)*2*np.pi/ROBE_C
ROBE_A = [(1.345, .105, .085), (1.11, .122, .098), (.93, .178, .140), (.50, .225, .195), (.045, .275, .245)]   # z, demi-axes
ROBE_B = [(2.34, .080, .080), (2.18, .085, .080), (1.98, .150, .110), (1.60, .175, .125), (1.18, .150, .110)]


def noeuds_robe(table, jeu=0.):
    a = ANGLE_ROBE; P = np.zeros((ROBE_C, ROBE_R, 3))
    for i, (z, rx, ry) in enumerate(table): P[:, i] = np.stack([np.sin(a)*rx, np.cos(a)*ry, z+jeu*(i/4)**2*np.sin(a*2.+.7)*.5+jeu*(i/4)**2*np.cos(a*3+1)*.5], -1)
    return P


# --- os au repos
def main_locale(s):
    """Repere de la main pendante : doigts vers le bas, paume vers la cuisse, pouce devant."""
    f, p, l = V(0, -.05, -1), V(-s, 0, 0), V(0, -1, .05); return unit(f), p, unit(l)


DOIGTS = [(.030, .088, (.034, .021, .017)), (.010, .092, (.038, .025, .018)), (-.011, .088, (.035, .023, .017)), (-.030, .080, (.027, .018, .015))]  # lateral, racine, phalanges
POUCE = [(.018, .022), (.045, .050), (.058, .078), (.062, .102)]  # lateral, avant


def points_doigts(s):
    """Cinq doigts de quatre points, depuis le poignet."""
    f, p, l = main_locale(s); R = []
    for lat, b, ph in DOIGTS:
        q = f*b+l*lat; d = unit(f+l*lat*1.6); P = [q]
        for k, x in enumerate(ph): d = unit(d+p*(.10+.10*k)); P.append(P[-1]+d*x)
        R.append(P)
    R.append([f*a+l*b+p*(.010+.006*i) for i, (b, a) in enumerate(POUCE)]); return R


def bras_repos(s):
    m = V(s, 1, 1); S = (COL_B[3]+EPAULE_B)*m; E = S+unit(V(s*.13, .10, -1))*BRAS_B; W = E+unit(V(s*.02, -.14, -1))*AVANT_B; return S, E, W


def jambe_repos(s):
    m = V(s, 1, 1); H = (COL_B[0]+HANCHE_B)*m; A = CHEVILLE*m; d = A-H; D = np.linalg.norm(d); u = d/D; x = (CUISSE_B**2-JAMBE_B**2+D*D)/(2*D); v = unit(V(s*.25, -1, 0)-u*(V(s*.25, -1, 0)@u)); return H, H+u*x+v*np.sqrt(max(CUISSE_B**2-x*x, 0)), A


CHAINE_BRAS = [('bras', 0.), ('bras1', .94), ('avant', 1.05), ('avant1', 1.25), ('avant2', 1.95), ('main', 2.)]
CHAINE_JAMBE = [('cuisse', 0.), ('cuisse1', .94), ('jambe', 1.05), ('jambe1', 1.95), ('pied', 2.)]
suite = lambda P, u: P[0]+(P[1]-P[0])*u if u <= 1 else P[1]+(P[2]-P[1])*(u-1)
TETE_A = [(.050, .005, 1.395), (.062, .0, 1.495), (.062, .0, 1.600), (.050, .015, 1.700)]  # noeuds d'une moitie de capuche


def os_repos():
    """nom -> (parent, tete, direction)."""
    B = {'racine': (None, V(0, 0, 0), Y)}; p = 'racine'
    for i, n in enumerate(COLONNE): B[n] = (p, COL_B[i], Z); p = n
    for i, n in enumerate(COLONNE): B['chair_'+n] = (n, COL_B[i], Z)
    for c, s in COTES:
        S, E, W = bras_repos(s); B['omo'+c] = ('cage', S, Z); B['clavicule'+c] = ('cage', S, X*s); p = 'clavicule'+c
        for n, u in CHAINE_BRAS: B[n+c] = (p, suite((S, E, W), u), W-S); p = n+c
        for i, P in enumerate(points_doigts(s)):
            for j in range(4): B[f'd{i}{j}{c}'] = ('main'+c if j == 0 else f'd{i}{j-1}{c}', W+P[j], P[min(j+1, 3)]-P[min(j, 2)])
        p = 'bassin'
        for n, u in CHAINE_JAMBE: B[n+c] = (p, suite(jambe_repos(s), u), -Z); p = n+c
        for i, q in enumerate(TETE_A): B[f'gueule{i}{c}'] = ('tete', V(*q)*[s, 1, 1], Z); B[f'croc{i}{c}'] = ('tete', V(*q)*[s, 1, 1], Z)
    for j in range(2*FLANC+1):
        for i in range(RANGS): B[f'cape{j:02d}_{i}'] = ('cage', CAPE_0[j, i], CAPE_T0[j, i])
    for j in range(2*FLANC+1):
        if (j-FLANC) % 2: B[f'pointe{j:02d}'] = ('cage', CAPE_0[j, -1], CAPE_T0[j, -1])
    for j in range(ROBE_C):
        for i in range(ROBE_R): B[f'robe{j}_{i}'] = ('bassin', ROBE_0[j, i], -Z)
    return B


REPOS_CAPE = dict(ouvre=(0, 0), long=1., large=1., col=V(0, 0, 1.38), Rcage=np.eye(3), traine=np.zeros((RANGS, 3)), bras=[])
CAPE_0, _ = noeuds_cape(REPOS_CAPE); CAPE_T0, CAPE_N0 = reperes_nappe(CAPE_0); CAPE_F0 = monte(CAPE_T0, CAPE_N0); CAPE_B = cape_b()
ROBE_0 = noeuds_robe(ROBE_A); B = os_repos()


# --- etats animes
VOUTE = (0, 2, 5, 9, 12, 4)


def neutre():
    """Etat de la femme immobile ; chaque mouvement part de lui."""
    return dict(sol=0., bassin=V(.045, .0, 0), roulis=4.0, tangages=list(VOUTE), lacet=0., tete=V(13, 0, -8), jambes=0., tronc=0., cou=0., bras=0., doigts=0., fend=0., cotes=np.zeros(5), robe=0., crocs=0., penche=0., ferme=0.,
                mainG=V(.175, -.075, .845), poleG=V(.5, .9, 0), dirG=V(.05, -.10, -1), paumeG=V(-1, 0, 0), flexG=14., mainD=V(-.030, -.150, 1.215), poleD=V(-.42, .30, -1), dirD=V(.75, -.45, .45), paumeD=V(.35, .85, -.2), flexD=62., ouvre=(.0, .0), traine=np.zeros((RANGS, 3)), souffle=0., horsG=0., horsD=.12)


def cligne(t, a, b, c, d):
    """1 entre b et c, montee depuis a, descente jusqu'a d."""
    return lisse(a, b, t)*(1-lisse(c, d, t))


def appel(t):
    """Boucle : le poids sur une jambe, la main se leve, fait signe deux fois, retombe."""
    P = neutre(); w = 2*np.pi*t/APPEL; sw = lambda d: np.sin(w-d); leve = cligne(t, .7, 2.0, 4.5, 5.9)
    P['souffle'] = .5-.5*np.cos(2*w); P['horsG'] = cligne(t, .8, 1.7, 5.0, 6.0); P['bassin'] = V(.045+.007*(1-np.cos(w))-.010*leve, .004*(1-np.cos(w)), 0); P['roulis'] = 4.0-1.8*leve
    dehors, pres = V(.505, -.250, 1.215), V(.330, -.235, 1.455); G = neutre()['mainG']
    P['mainG'] = courbe(t, ((0, G), (.65, G), (1.35, V(.300, -.215, 1.035)), (2.05, dehors), (2.20, dehors), (2.85, pres), (3.45, dehors+[-.02, .01, .015]), (3.55, dehors+[-.02, .01, .015]), (4.10, pres+[.02, -.01, -.05]), (4.55, V(.375, -.23, 1.32)), (5.3, V(.265, -.17, 1.0)), (6.05, G), (APPEL, G)))
    P['dirG'] = courbe(t, ((0, V(.05, -.10, -1)), (.65, V(.05, -.10, -1)), (1.4, V(.55, -.45, -.62)), (2.05, V(.90, -.35, .15)), (2.2, V(.90, -.35, .15)), (2.85, V(.18, -.10, .98)), (3.45, V(.88, -.36, .20)), (3.55, V(.88, -.36, .20)), (4.1, V(.28, -.14, .92)), (4.6, V(.62, -.32, .30)), (5.3, V(.25, -.25, -.90)), (6.05, V(.05, -.10, -1)), (APPEL, V(.05, -.10, -1))))
    P['paumeG'] = courbe(t, ((0, V(-1, 0, 0)), (.65, V(-1, 0, 0)), (2.0, V(-.15, .25, 1)), (2.85, V(-.95, .15, .2)), (3.5, V(-.15, .25, 1)), (4.1, V(-.95, .15, .25)), (5.0, V(-.7, .3, .5)), (6.05, V(-1, 0, 0)), (APPEL, V(-1, 0, 0))))
    P['flexG'] = courbe(t, ((0, 14), (.7, 14), (2.05, 5), (2.2, 5), (2.8, 48), (3.4, 6), (3.6, 6), (4.1, 42), (4.7, 24), (6.0, 14), (APPEL, 14)))
    P['poleG'] = mix(V(.5, .9, 0), V(.45, .55, -.85), leve); P['ouvre'] = (.30*cligne(t-.12, .7, 1.9, 4.7, 6.0), 0.); P['tete'] = V(13-5*leve+1.2*P['souffle'], 5*cligne(t, 1.0, 2.2, 3.8, 5.6), -8-3*cligne(t, 1.8, 3.2, 3.9, 5.8)); P['lacet'] = 5*cligne(t, .9, 2.2, 4.2, 6.0)
    q = np.linspace(0, 1, RANGS); P['traine'] = np.stack([-.016*np.sin(w-1.6*q)+.016*np.sin(-1.6*q)*0, .012*np.sin(w*2-2.*q), 0*q], 1)*lisse(.1, 1, q)[:, None]
    return P


def devoile(t):
    """Immobilite, croissance, ouverture, arret penche, affaissement jusque sous le sol."""
    P = appel(0.); k = lambda *c: courbe(t, c); trem = lisse(8.6, 9.6, t)*(1-lisse(12.2, 12.6, t))
    P['traine'] = P['traine']*(1-lisse(0, .8, t)); P['ferme'] = c = k((12.35, 0), (13.3, .34), (14.6, .86), (DEVOILE, 1)); P['sol'] = k((0, 0), (12.9, 0), (14.0, -.45), (15.45, -2.35), (DEVOILE, -2.40))
    P['jambes'] = k((3.3, 0), (4.6, .22), (7.4, 1), (12.4, 1), (15.0, .42), (DEVOILE, .40)); P['tronc'] = k((3.6, 0), (5.0, .25), (7.8, 1), (12.6, 1), (15.2, .50), (DEVOILE, .5)); P['cou'] = k((4.4, 0), (5.6, .25), (8.2, 1), (13, 1), (DEVOILE, .6))
    P['bras'] = k((3.0, 0), (4.4, .22), (7.5, 1), (12.6, 1), (DEVOILE, .62)); P['doigts'] = k((3.4, 0), (4.6, .4), (6.6, 1), (DEVOILE, 1)); P['robe'] = k((3.6, 0), (7.8, 1), (DEVOILE, 1))
    P['fend'] = k((6.3, 0), (7.0, .14), (7.5, .20), (8.9, .90), (10.4, 1.), (12.3, 1.10), (13.4, .55), (DEVOILE, .3)); P['crocs'] = k((6.6, 0), (8.2, 1), (DEVOILE, 1))
    P['cotes'] = np.array([courbe(t, ((5.9+.30*q, 0), (6.7+.30*q, .18), (8.6+.26*q, 1.04), (9.3+.26*q, 1), (12.45+.08*q, 1), (14.2+.06*q, .34), (DEVOILE, .22))) for q in range(5)])
    P['bassin'] = V(k((0, .045), (3.4, .045), (6, 0), (9.5, -.03), (DEVOILE, 0)), k((0, 0), (4, 0), (8, .12), (10.4, .42), (12.4, .44), (15, .25), (DEVOILE, .25)), k((0, 0), (8, 0), (10.4, -.10), (12.35, -.11), (13.5, -.75), (14.8, -1.02), (DEVOILE, -1.02))); P['roulis'] = k((0, 4.0), (3.2, 4.0), (6, -3), (9.6, 1.5), (DEVOILE, 5))
    a = lambda *v: k(*zip((0, 3.6, 7.6, 10.5, 12.3, 13.7, DEVOILE), v)); P['tangages'] = [a(0, 0, 1, 9, 9, 26, 34), a(2, 2, 3, 14, 14, 40, 52), a(5, 5, 5, 21, 22, 58, 74), a(9, 9, 7, 30, 31, 74, 96), a(12, 12, 8, 34, 34, 84, 112), a(4, 4, 2, 24, 23, 80, 116)]
    P['tete'] = V(k((0, 13), (1.3, 13), (3.2, 15), (5.4, 7), (7.6, 2), (10.5, 14), (12.3, 13), (13.6, 105), (DEVOILE, 150)), k((0, 0), (4, 0), (6, -6), (9, 4), (DEVOILE, 6)), k((0, -8), (1.35, -8), (2.0, -17), (3.3, -34), (4.6, -31), (6.4, -9), (8.6, 5), (10.6, 9), (12.4, 9), (13.8, 24), (DEVOILE, 30)))
    P['tete'] = P['tete']+trem*V(.5*np.sin(t*23), .4*np.sin(t*19+1), .6*np.sin(t*27+2))
    G = P['mainG']; D = P['mainD']; pose = V(1.14, -1.02, .385)
    P['mainG'] = courbe(t, ((0, G), (2.9, G), (4.3, V(.20, -.07, .58)), (5.8, V(.24, -.10, .52)), (6.6, V(.32, -.18, .50)), (8.6, V(1.02, -.62, .60)), (9.7, pose), (12.7, pose), (14.4, V(1.05, -.80, .20)), (DEVOILE, V(.95, -.70, .10))))
    P['mainD'] = courbe(t, ((0, D), (1.9, D), (3.3, V(-.18, -.10, .86)), (4.5, V(-.20, -.07, .58)), (5.9, V(-.24, -.10, .52)), (6.8, V(-.34, -.18, .50)), (8.9, V(-1.06, -.56, .60)), (9.9, pose*[-1.04, .88, 1]), (12.6, pose*[-1.04, .88, 1]), (14.3, V(-1.1, -.70, .18)), (DEVOILE, V(-.95, -.65, .10))))
    q = lisse(5.5, 9.5, t); bas = V(.05, -.10, -1); P['dirG'] = mix(bas, V(.10, -.42, -.90), q); P['dirD'] = mix(mix(P['dirD'], bas*[-1, 1, 1], lisse(1.9, 3.3, t)), V(-.12, -.40, -.90), q); P['paumeD'] = mix(P['paumeD'], V(1, 0, 0), lisse(1.9, 3.3, t)); P['paumeG'] = mix(V(-1, 0, 0), V(-.55, .80, -.2), q); P['paumeD'] = mix(P['paumeD'], V(.55, .80, -.2), q)
    P['flexG'] = k((0, 14), (3, 14), (5, 4), (7.4, 9), (9.7, 26), (12.6, 27), (14, 44), (DEVOILE, 50)); P['flexD'] = k((0, 62), (1.9, 62), (3.2, 18), (5, 5), (7.4, 8), (9.9, 24), (12.6, 25), (14, 40), (DEVOILE, 50))
    c3 = lisse(6.2, 8.8, t); P['poleG'] = mix(V(.5, .9, 0), V(.9, -.35, .30), c3); P['poleD'] = mix(mix(V(-.42, .30, -1), V(-.5, .9, 0), lisse(1.9, 3.3, t)), V(-.9, -.25, .35), c3)
    return P


# --- pose -> os
def colonne(P):
    """Colonne deroulee depuis le bassin : (rotations, positions)."""
    R, T = {}, {}; g = np.r_[[P['tronc']]*4, [P['cou']]*2]; L = mix(LONG_A, LONG_B, g); dg = np.pi/180; a = 0.; z = mix(BASSIN_A, BASSIN_B, P['jambes'])+P['bassin'][2]+P['sol']; T['bassin'] = V(P['bassin'][0], P['bassin'][1], z)
    for i, n in enumerate(COLONNE[:-1]):
        a += P['tangages'][i]*(.4 if i == 0 else .72); R[n] = rot(Z, P['lacet']*dg*i/5)@rot(Y, P['roulis']*(1-.55*i)*dg)@rot(X, a*dg); T[COLONNE[i+1]] = T[n]+R[n]@(Z*L[i])
    p, l, r = P['tete']*dg; R['tete'] = rot(Z, l+P['lacet']*dg)@rot(Y, r)@rot(X, p); return R, T


def deux_os(R, T, noms, H, cible, la, lb, pole, repos):
    """Chaine de deux segments vers une cible ; les os intermediaires se repartissent sur la longueur."""
    d = cible-H; D = min(np.linalg.norm(d), (la+lb)*.995); D = max(D, abs(la-lb)*1.02+1e-3); u = unit(d); x = (la*la-lb*lb+D*D)/(2*D); v = unit(pole-(pole@u)*u); K = H+u*x+v*np.sqrt(max(la*la-x*x, 0)); F = H+u*D; n1 = np.cross(K-H, F-K); n1 = n1 if np.linalg.norm(n1) > 1e-7 else np.cross(u, v)
    S0, E0, W0 = repos; n0 = np.cross(E0-S0, W0-E0); Ra, Rb = base(K-H, n1)@base(E0-S0, n0).T, base(F-K, n1)@base(W0-E0, n0).T
    for n, q in noms: T[n] = suite((H, K, F), q); R[n] = Ra if q < .99 else Rb
    return F, K


def pose_main(R, T, P, c, s):
    f, p, l = main_locale(s); m = 'main'+c; R[m] = base(P['dir'+c], P['paume'+c])@base(f, p).T; ep, ed = mix(PAUME_A, PAUME_B, P['doigts']), mix(1., DOIGT_B, P['doigts'])
    for i, pts in enumerate(points_doigts(s)):
        axe = unit(np.cross(unit(pts[1]-pts[0]), p)); f_ = P['flex'+c]*np.pi/180*(1+.16*np.sin(i*2.1+s)) if i < 4 else P['flex'+c]*np.pi/180*.35; Rk = R[m]; T[f'd{i}0{c}'] = T[m]+Rk@(pts[0]*ep)
        for j in range(4):
            Rk = Rk@rot(axe, f_*(.55, 1.05, .75, .1)[j]); n = f'd{i}{j}{c}'; R[n] = Rk
            if j < 3: T[f'd{i}{j+1}{c}'] = T[n]+Rk@((pts[j+1]-pts[j])*(ed*(1+.10*np.sin(i*1.7+j)) if ed > 1.01 else ed))


def peau_colonne(p, z, R, T):
    """Points donnes sur le corps droit, portes par la colonne a la hauteur z."""
    zs = COL_B[:, 2]; i = int(np.clip(np.searchsorted(zs, z)-1, 0, 5)); u = np.clip((z-zs[i])/(zs[i+1]-zs[i]), 0, 1); a, b = COLONNE[i], COLONNE[i+1]
    return (1-u)*((p-COL_B[i])@R[a].T+T[a])+u*((p-COL_B[i+1])@R[b].T+T[b])


def pose_cape(R, T, P, bras):
    k = P['tronc']; E = dict(ouvre=P['ouvre'], long=mix(1., 1.50, k), large=mix(1., 1.18, k)*(1+.012*P['souffle']), col=T['cou'].copy(), Rcage=R['cage'], traine=P['traine'], bras=bras); PA, _ = noeuds_cape(E); PB = np.zeros_like(PA); g = P['cotes']; J = np.zeros(len(PA))
    for j in range(len(PA)):
        o = abs(j-FLANC); q = (9-o)/2; z = np.interp(q, range(5), [c[0] for c in COTES_B]) if o else 2.37; PB[j] = peau_colonne(CAPE_B[j], z, R, T); J[j] = np.interp(min(q, 4), range(5), g)
    dA, dB = np.diff(PA, axis=1), np.diff(PB, axis=1); lA, lB = np.linalg.norm(dA, axis=2), np.linalg.norm(dB, axis=2); r = np.arange(RANGS-1)/(RANGS-1); w = lisse(0, 1, np.clip(J[:, None]*1.45-.45*r, 0, 1.03)); w = w+np.maximum(J[:, None]-1, 0); d = unit(mix(unit(dA), unit(dB), w[..., None]))
    racine = mix(PA[:, 0], PB[:, 0], np.clip(J*1.3, 0, 1)[:, None]); Q = np.concatenate([racine[:, None], racine[:, None]+np.cumsum(d*mix(lA, lB, w)[..., None], axis=1)], 1); t, n = reperes_nappe(Q)
    F = monte(t, n); gros = 1+.75*lisse(.1, .9, J)
    for j in range(len(Q)):
        for i in range(RANGS): nom = f'cape{j:02d}_{i}'; R[nom] = F[j, i]@CAPE_F0[j, i].T; T[nom] = Q[j, i]
    for j in range(len(Q)):
        if (j-FLANC) % 2: nom = f'pointe{j:02d}'; R[nom] = R[f'cape{j:02d}_{RANGS-1}']; T[nom] = Q[j, -1]+(t[j, -1]*(.38+.09*np.sin(j*2.3))+V(0, 0, -.09))*lisse(.35, 1., J[j])
    return {f'pointe{j:02d}': gros[j]*1.25 for j in range(len(Q)) if (j-FLANC) % 2} | {f'cape{j:02d}_{i}': gros[j] for j in range(len(Q)) if (j-FLANC) % 2 for i in range(RANGS)}


def pose_robe(R, T, P, pieds):
    """Robe de femme pendue aux hanches jusqu'au sol ; devoilee, une peau serree sur la taille et les cuisses."""
    k = P['robe']; att = (('cage', .105), ('dos', -.01), ('bassin', .0)); PA = ROBE_0.copy(); PB = noeuds_robe(ROBE_B, .95); sol = pieds.mean(0)*[1, 1, 0]
    for i, (o, dz) in enumerate(att): PA[:, i] = (ROBE_0[:, i]*[1, 1, 0]+V(0, 0, dz)*mix(1., 2., P['tronc']))@R[o].T+T[o]
    PA[:, 4] = ROBE_0[:, 4]+sol+V(T['bassin'][0]*.35, 0, P['sol']); PA[:, 3] = ROBE_0[:, 3]*[1, 1, 0]+sol*.5+T['bassin']*[.5, .5, 0]+V(0, 0, mix(PA[:, 2, 2].mean(), PA[:, 4, 2].mean(), .49))
    for i in range(ROBE_R): PB[:, i] = peau_colonne(PB[:, i], ROBE_B[i][0], R, T) if i < 3 else (PB[:, i]-COL_B[0])*V(1, 1, 1-.55*P['ferme'])+T['bassin']
    Q = mix(PA, PB, k); t = unit(np.gradient(Q, axis=1)); e = np.stack([np.sin(ANGLE_ROBE), np.cos(ANGLE_ROBE), 0*ANGLE_ROBE], -1)[:, None]; F = monte(t, np.broadcast_to(e, t.shape)); t0 = unit(np.gradient(ROBE_0, axis=1)); F0 = monte(t0, np.broadcast_to(e, t.shape))
    for j in range(ROBE_C):
        for i in range(ROBE_R): R[f'robe{j}_{i}'] = F[j, i]@F0[j, i].T; T[f'robe{j}_{i}'] = Q[j, i]


GUEULE_B = [(.066, .02, -.12), (.190, -.030, .130), (.225, -.055, .470), (.064, -.080, .800)]  # noeuds devoiles, depuis la tete de l'os tete
OUVRE_B = [(4, 4), (20, 12), (-3, 16), (-36, 12)]  # roulis et lacet de chaque noeud, en degres


def pose_gueule(R, T, P):
    k = P['fend']; long = lisse(0, 1, P['cou']); S = {}; h = lisse(0, 1, min(k, 1)); h = h+max(k-1, 0)
    for c, s in COTES:
        for i, q in enumerate(TETE_A):
            a = V(q[0]-.0045, q[1], q[2])*[s, 1, 1]-V(0, 0, COL_A[6][2]); e = V(*GUEULE_B[i])*[s, 1, 1]; e = e+V(0, .01*s, .035*s)*(i/3); m = mix(a, e, h); m[2] = mix(a[2]*(1+.45*long), e[2], min(k, 1)); dg = np.pi/180; r = rot(Z, s*OUVRE_B[i][1]*h*dg)@rot(Y, s*OUVRE_B[i][0]*h*dg)
            for n in (f'gueule{i}{c}', f'croc{i}{c}'): T[n] = T['tete']+R['tete']@m; R[n] = R['tete']@r
            S[f'gueule{i}{c}'] = 1+.18*long+.12*h; S[f'croc{i}{c}'] = mix(.04, 1.5, P['crocs'])
    return S


def resout(P):
    """Etat -> nom -> rotation globale, position, echelle."""
    R, T = colonne(P); S = {}; R['racine'] = np.eye(3); T['racine'] = V(0, 0, 0); segments = []; pieds = []
    for c, s in COTES:
        m = V(s, 1, 1); H = T['bassin']+R['bassin']@(mix(HANCHE_A, HANCHE_B, P['jambes'])*m); A = CHEVILLE*m+V(0, -.075 if s < 0 else 0, P['sol']); pieds.append(A); ec = P['ferme']
        deux_os(R, T, [(n+c, u) for n, u in CHAINE_JAMBE], H, A, mix(CUISSE_A, CUISSE_B, P['jambes']), mix(JAMBE_A, JAMBE_B, P['jambes']), V(s*(.12+.9*ec), -1, .1), jambe_repos(s)); R['pied'+c] = rot(Z, s*.16)
        E = T['cage']+R['cage']@(mix(EPAULE_A, EPAULE_B, P['tronc'])*m+V(0, 0, .006*P['souffle'])); R['clavicule'+c] = R['cage']; T['clavicule'+c] = E; R['omo'+c], T['omo'+c], S['omo'+c] = R['cage'], E, mix(.60, 1., P['tronc'])
        W, K = deux_os(R, T, [(n+c, u) for n, u in CHAINE_BRAS], E, P['main'+c]+V(0, 0, P['sol'])+V(P['bassin'][0]-.045, 0, 0)*(1-P['jambes']), mix(BRAS_A, BRAS_B, P['bras']), mix(AVANT_A, AVANT_B, P['bras']), P['pole'+c], bras_repos(s)); pose_main(R, T, P, c, s)
        segments += [(E, K, .105 if s < 0 else .066), (K, mix(K, W, 1-.72*P['hors'+c]), .100 if s < 0 else .078)]
    for n in COLONNE: R['chair_'+n], T['chair_'+n], S['chair_'+n] = R[n], T[n], mix(.52, 1., P['tronc'])
    S.update(pose_cape(R, T, P, segments)); pose_robe(R, T, P, np.array(pieds)); S.update(pose_gueule(R, T, P)); return R, T, S


# --- maillage
def allege(v, q, n, bouge=None):
    """Quads -> triangles, n au plus ; bouge(v, normales) deplace les sommets avant la reduction."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update()
    if bouge: a = np.zeros(len(v)*3); me.vertices.foreach_get('normal', a); me.vertices.foreach_set('co', bouge(v, a.reshape(-1, 3)).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, dehors(v, f)


def dehors(v, f):
    t = v[f]; return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return unit(n)


def volume(L, h, marge=.05):
    """Champ de distance -> quads."""
    import openvdb
    lo = np.min([np.minimum(p-r, q-rb) if K == 'c' else p-q for K, p, q, r, rb, k, s in L if s > 0], 0)-marge; hi = np.max([np.maximum(p+r, q+rb) if K == 'c' else p+q for K, p, q, r, rb, k, s in L if s > 0], 0)+marge
    D, lo = champ(L, h, lo, hi); g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = g.convertToQuads(0.); return v*h+lo, q.astype(np.int64)


def cap(a, b, ra, rb=None, k=.03, s=1): return ('c', V(*a), V(*b), ra, ra if rb is None else rb, k, s)
def ell(p, r, k=.03, s=1, R=None): return ('e', V(*p), V(*r), np.eye(3) if R is None else R, 0, k, s)


def melange(v, noeuds, noms, serre=0.):
    """Poids lineaires le long d'une chaine de noeuds : (indices d'os, poids) sur quatre colonnes."""
    N = np.array(noeuds); best = np.full(len(v), 1e9); u = np.zeros(len(v))
    for i in range(len(N)-1): d = N[i+1]-N[i]; t = np.clip((v-N[i])@d/(d@d), 0, 1); e = np.linalg.norm(v-N[i]-t[:, None]*d, axis=1); m = e < best-1e-9; best[m] = e[m]; u[m] = i+t[m]
    i = np.minimum(u.astype(int), len(N)-2); f = u-i; f = mix(f, lisse(0, 1, f), serre); I = np.zeros((len(v), 4), int); W = np.zeros((len(v), 4)); id_ = np.array([ORDRE[n] for n in noms]); I[:, 0], I[:, 1] = id_[i], id_[i+1]; W[:, 0], W[:, 1] = 1-f, f; return I, W, best


ORDRE = {n: i for i, n in enumerate(B)}


class Corps:
    """Pieces accumulees : sommets, triangles, poids, genre, premier jeu d'UV, matiere."""

    def __init__(s): s.v, s.f, s.i, s.w, s.g, s.uv, s.m, s.lot, s.n = [], [], [], [], [], [], [], [], 0

    def ajoute(s, nom, v, f, I, W, genre=(0, 0, 0, 0), uv=None, etoffe=False):
        g = np.broadcast_to(np.asarray(genre, float), (len(v), 4)); s.v.append(v); s.f.append(np.asarray(f)+s.n); s.i.append(I); s.w.append(W); s.g.append(g); s.uv.append(v[:, :2] if uv is None else uv); s.m.append(np.full(len(f), int(etoffe))); s.lot.append((nom, len(f))); s.n += len(v)

    def fini(s): return [np.concatenate(x) for x in (s.v, s.f, s.i, s.w, s.g, s.uv, s.m)]


def miroir(v, f): return v*[-1, 1, 1], f[:, ::-1]


def peau(amp, f1=9., graine=2):
    return lambda v, n: v+n*(fbm(v, f1, 3, graine)*amp+np.clip(1-np.abs(fbm(v*[1, 1, .35], f1*1.7, 2, graine+5))*7, 0, 1)*amp*.7)[:, None]


def tronc(C):
    """Echine, bassin et ceinture d'epaules decharnes : corps droit, forme devoilee."""
    rng = np.random.default_rng(11); L = []; Zs = np.linspace(1.98, 4.0, 21)
    for i in range(20):
        a, b = V(0, .02+.03*np.sin(i*.5), Zs[i]), V(0, .02+.03*np.sin((i+1)*.5), Zs[i+1]); cou = Zs[i] > 3.5; r = .058 if cou else .066; L.append(cap(a, b, r, r, .03)); L.append(cap(a+V(0, .03, 0), a+V(0, (.095 if cou else .125)+.02*np.sin(i*2.1), -.035), .030, .015, .025))
        for s in (1, -1): L.append(cap(a, a+V(s*(.075 if cou else .10), .02, -.02), .030, .020, .025))
    for s in (1, -1):
        L += [cap((s*.03, .0, 1.97), (s*.118, -.02, 2.10), .050, .030, .05), cap((s*.118, -.02, 2.10), (s*.108, -.06, 1.95), .028, .038, .04), ell((s*.100, 0, 1.96), (.056, .060, .07), .05), cap((s*.045, .02, 2.12), (s*.060, .02, 2.62), .035, .040, .05)]
        L += [cap((s*.04, -.02, 3.36), (s*.32, -.03, 3.385), .026, .034, .03), cap((s*.05, .09, 3.42), (s*.30, .05, 3.37), .045, .050, .05), cap((s*.10, .10, 3.36), (s*.17, .105, 3.02), .040, .016, .05), cap((s*.25, .08, 3.36), (s*.17, .105, 3.02), .030, .016, .05), cap((s*.10, .10, 3.36), (s*.25, .08, 3.36), .030, .034, .05), ell((s*.33, -.02, 3.38), (.062, .060, .062), .04)]
        L += [cap((s*(.05+.05*q), .06, 3.40), (s*.045, .03, 3.62+.10*q), .022, .016, .02) for q in range(3)]; L += [cap((s*.06, -.03, 3.38), (s*.045, -.035, 4.0), .018, .018, .015)]
    L += [cap((0, -.05, 3.40), (0, -.045, 4.02), .032, .036, .02)]; chairs = []
    for q in range(16): # chair restee aux racines des cotes
        z = rng.uniform(2.5, 3.45); s = rng.choice((-1, 1)); p = V(s*rng.uniform(.05, .10), rng.uniform(-.05, .05), z); m = p+V(s*rng.uniform(.02, .06), rng.uniform(-.05, .02), -rng.uniform(.05, .13)); chairs += [cap(p, m, rng.uniform(.026, .038), rng.uniform(.014, .024), .012)]
    v, f = allege(*volume(L+chairs, .0135), 3000, peau(.007, 8.)); I = np.zeros((len(v), 4), int); W = np.zeros((len(v), 4)); a, w, _ = melange(v*[0, 0, 1], COL_B, ['chair_'+n for n in COLONNE]); I[:, :2], W[:, :2] = a[:, :2], w[:, :2]
    ep = lisse(.09, .30, np.abs(v[:, 0]))*(v[:, 2] > 2.9); I[:, 2] = np.where(v[:, 0] > 0, ORDRE['omoG'], ORDRE['omoD']); W[:, :2] *= (1-ep)[:, None]; W[:, 2] = ep; d = np.min([np.linalg.norm(v-(K[1]+K[2])/2, axis=1) for K in chairs], 0); g = np.zeros((len(v), 4)); g[:, 3] = np.clip(1.5-d/.05, 0, 1); C.ajoute('tronc', v, f, I, W, g)


def membre(P, r, bosses, cordes, tour=.8):
    """Volumes d'un membre decharne : fut noueux, tetes d'os, tendons vrilles."""
    L = []; N = len(r)-1; q = [suite(P, 2*i/N) for i in range(N+1)]
    for i in range(N): L.append(cap(q[i], q[i+1], r[i], r[i+1], .03))
    for u, x in bosses: L.append(ell(suite(P, u), (x,)*3, .03))
    for a, b, ec, g in cordes:
        t = np.linspace(a, b, 9); d = unit(P[2]-P[0]); e = unit(np.cross(d, V(0, 1, 0))); h = np.cross(d, e); R = [suite(P, x)+(np.cos(g+tour*(x-a))*e+np.sin(g+tour*(x-a))*h)*(np.interp(x, np.linspace(0, 2, N+1), r)+ec*np.sin(np.pi*(x-a)/(b-a))) for x in t]
        L += [cap(R[i], R[i+1], .011+.008*np.sin(np.pi*i/8), .011+.008*np.sin(np.pi*(i+1)/8), .012) for i in range(8)]
    return L


def bras(C):
    P = bras_repos(1); L = membre(P, (.046, .040, .036, .034, .040, .044, .034, .028, .025), ((0, .060), (.985, .052), (1.03, .048), (1.985, .036)), [(.05, .92, .020, g) for g in (.3, 2.2, 4.1)]+[(1.06, 1.93, .018, g) for g in (.1, 1.5, 3.1, 4.6)])
    L += [cap(P[1]+V(0, .035, .03), P[1]+V(.01, .095, .06), .034, .016, .03)]; v0, q0 = volume(L, .0115)
    for c, s in COTES:
        v, q = (v0, q0) if s > 0 else (v0*[-1, 1, 1], q0[:, ::-1]); v, f = allege(v, q, 1450, peau(.0055, 11., 3+s)); S = bras_repos(s); I, W, _ = melange(v, [suite(S, u) for _, u in CHAINE_BRAS], [n+c for n, _ in CHAINE_BRAS]); C.ajoute('bras', v, f, I, W, (0, 0, 0, .15))


def jambes(C):
    P = jambe_repos(1); L = membre(P, (.070, .060, .050, .042, .046, .048, .036, .029, .030), ((0, .075), (.99, .060), (1.05, .050), (1.98, .036)), [(.08, .92, .016, g) for g in (.5, 2.6, 4.5)]+[(1.08, 1.92, .016, g) for g in (.9, 2.9, 4.6)]); A = P[2]
    L += [cap(A+V(0, .035, -.045), A+V(.006, -.130, -.055), .036, .030, .03), cap(A+V(0, 0, 0), A+V(.004, -.09, -.035), .036, .030, .03), cap(A+V(.0, .0, .11), A, .043, .038, .03)]; v0, q0 = volume(L, .0125); v0[:, 2] = np.maximum(v0[:, 2], .004)
    for c, s in COTES:
        v, q = (v0, q0) if s > 0 else (v0*[-1, 1, 1], q0[:, ::-1]); v, f = allege(v, q, 1050, peau(.005, 10., 6+s)); J = jambe_repos(s); I, W, _ = melange(v, [suite(J, u) for _, u in CHAINE_JAMBE], [n+c for n, _ in CHAINE_JAMBE]); bas = v[:, 2] < CHEVILLE[2]+.01; I[bas, 0] = ORDRE['pied'+c]; W[bas] = (1, 0, 0, 0); C.ajoute('jambe', v, f, I, W)


def mains(C):
    """Main de femme, paume etroite : les phalanges s'allongent par leurs os."""
    f, p, l = main_locale(1); D = points_doigts(1); o = V(0, 0, 0); L = [cap(o-f*.045, o+f*.01, .0195, .021, .015), cap(o+f*.02, f*.075, .020, .024, .02)]
    for i, F in enumerate(D[:4]): L += [cap(f*.014+l*F[0]@l*.45, F[0], .0115, .0110, .012)]
    for i, F in enumerate(D): r = (.0082, .0086, .0083, .0073, .0098)[i]; L += [cap(F[j], F[j+1], r*(1-.12*j), r*(.88-.12*j), .004) for j in range(3)]+[ell(F[j], (r*(1.10-.10*j),)*3, .004) for j in range(1, 3)]
    L += [cap(f*.012, D[4][0], .017, .0155, .015), cap(D[4][0], D[4][1], .0150, .0115, .010)]; v0, q0 = volume(L, .0036, .02)
    for c, s in COTES:
        v, q = (v0, q0) if s > 0 else (v0*[-1, 1, 1], q0[:, ::-1]); v, f_ = allege(v, q, 1450); T = [melange(v, [V(0, 0, 0)]+list(F), ['main'+c]+[f'd{i}{j}{c}' for j in range(4)], .35) for i, F in enumerate(points_doigts(s))]; k = np.argmin([t[2] for t in T], 0); I = np.stack([t[0] for t in T])[k, np.arange(len(v))]; W = np.stack([t[1] for t in T])[k, np.arange(len(v))]
        C.ajoute('main', v+B['main'+c][1], f_, I, W, (0, 0, 0, .1))


def nappe(P, u, v, ferme=False):
    """Triangles d'une grille (nu, nv)."""
    nu, nv = P.shape[:2]; i, j = np.meshgrid(np.arange(nu if ferme else nu-1), np.arange(nv-1), indexing='ij'); i, j = i.ravel(), j.ravel(); k = lambda a, b: (a % nu)*nv+b; q = np.stack([k(i, j), k(i+1, j), k(i+1, j+1), k(i, j+1)], 1); return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])


def poids_treillis(cu, cv, nom, ferme=0):
    """Poids bilineaires sur le treillis : cu, cv coordonnees reelles de colonne et de rang."""
    j = np.floor(cu+1e-9).astype(int); i = np.floor(cv+1e-9).astype(int); fu, fv = cu-j, cv-i; I = np.stack([[ORDRE[nom(b % ferme if ferme else b, min(a, MAXI[nom]))] for b, a in zip(j+dj, i+di)] for dj, di in ((0, 0), (1, 0), (0, 1), (1, 1))], 1); W = np.stack([(1-fu)*(1-fv), fu*(1-fv), (1-fu)*fv, fu*fv], 1); return I, W


nom_cape = lambda j, i: f'cape{min(j, 2*FLANC):02d}_{i}'
nom_robe = lambda j, i: f'robe{j}_{i}'
MAXI = {nom_cape: RANGS-1, nom_robe: ROBE_R-1}


def cape(C, nu=127, nv=31):
    """Cape : plis nes du col, un par cote, plus serres au bord ; ourlet use."""
    co = np.linspace(-FLANC, FLANC, nu); s = np.linspace(0, 1, nv)**1.35; O, S = np.meshgrid(co, s, indexing='ij'); a = angle_cape(O); us = 1+.018*fbm(np.stack([O*1.3, O*0, O*0+4], -1), 1.1, 3, 4)*lisse(.8, 1, S); P = tombe_cape(a, S*us); t = np.gradient(P, axis=1); c = np.gradient(P, axis=0); n = unit(np.cross(c, t)); irr = 1+.35*bruit(np.stack([O*.7, O*0, O*0], -1), 1., 3)
    pli = np.cos((np.abs(O)-1)*np.pi+.5*np.sin(O*1.1)); d = (.002+.024*lisse(.10, .85, S))*pli*irr+(.001+.007*lisse(.15, .9, S))*np.cos(O*np.pi*2.63+1.2+S*1.5)+.006*fbm(np.stack([a*1.2, S*1.6, 0*S], -1), 3., 3, 8)*lisse(0, .2, S); P = P+n*d[..., None]
    f = nappe(P, nu, nv); f = f if np.einsum('ij,ij->', np.cross(P.reshape(-1, 3)[f[:, 1]]-P.reshape(-1, 3)[f[:, 0]], P.reshape(-1, 3)[f[:, 2]]-P.reshape(-1, 3)[f[:, 0]]), n.reshape(-1, 3)[f[:, 0]]) > 0 else f[:, ::-1]
    I, W = poids_treillis((O+FLANC).ravel(), (S*(RANGS-1)).ravel(), nom_cape); bord = np.maximum(lisse(.90, 1, S), lisse(FLANC-.35, FLANC, np.abs(O))); g = np.zeros((nu*nv, 4)); g[:, 3] = (.35*bord*(1+fbm(np.stack([O, S*6, O*0], -1), 1.2, 3, 7))).ravel(); C.ajoute('cape', P.reshape(-1, 3), f, I, W, g, np.stack([(a*.27).ravel(), (S*1.2).ravel()], 1), True)


def cotes(C, tours=6):
    """Cotes : fut courbe cache sous un pli, renfle au milieu, effile en pointe."""
    for j in range(2*FLANC+1):
        o = j-FLANC
        if not o % 2: continue
        s = np.r_[np.linspace(.02, .84, 13), np.linspace(.865, .985, 6)]; u = np.clip((s-.84)/.145, 0, 1); P = tombe_cape(np.full(19, angle_cape(o)), s); t = unit(np.gradient(P, axis=0)); n = CAPE_N0[j][np.clip(np.round(s*(RANGS-1)).astype(int), 0, RANGS-1)]; b = unit(np.cross(t, n)); r = (.0085+.0065*np.sin(np.pi*np.minimum(s*1.05, 1))**.7)*np.where(u > 0, np.clip(1.02-u, .02, 1)**.62*1.15, 1)*(1+.12*bruit(np.stack([s*9, s*0+j, s*0], 1), 1., 5)); A = np.linspace(0, 2*np.pi, tours, endpoint=False)
        G = P[:, None]-n[:, None]*.017+r[:, None, None]*(np.cos(A)[None, :, None]*b[:, None]*.85+np.sin(A)[None, :, None]*n[:, None]*1.15); f = nappe(G.transpose(1, 0, 2), tours, 19, True); v = G.transpose(1, 0, 2).reshape(-1, 3); f = dehors(v, f)
        I, W = poids_treillis(np.full(len(v), float(j)), np.tile(np.minimum(s, 1)*(RANGS-1), tours), nom_cape); U = np.tile(u, tours); W = W*(1-U)[:, None]; I[:, 1] = ORDRE[f'pointe{j:02d}']; W[:, 1] = U; g = np.zeros((len(v), 4)); g[:, 0] = np.tile(lisse(.72, .90, s), tours); g[:, 3] = 1-g[:, 0]; C.ajoute('cotes', v, f, I, W, g)


def robe(C, nu=64, nv=20):
    a = np.linspace(0, 2*np.pi, nu, endpoint=False); s = np.linspace(0, 1, nv); A, S = np.meshgrid(a, s, indexing='ij'); T = np.array(ROBE_A); r = [np.interp(S*4, range(5), T[:, k]) for k in range(3)]; pli = (.001+.017*lisse(.35, 1, S))*(np.cos(A*9+.7*np.sin(A*2))+.4*np.cos(A*17+1))*(1+.3*bruit(np.stack([A*2, 0*A, 0*A], -1), 1., 2)); P = np.stack([np.sin(A)*(r[1]+pli), np.cos(A)*(r[2]+pli), r[0]+.012*lisse(.9, 1, S)*np.sin(A*5)], -1)
    f = nappe(P, nu, nv, True); v = P.reshape(-1, 3); m = v[f].mean(1); n = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); f = f if (n[:, :2]*m[:, :2]).sum() > 0 else f[:, ::-1]; I, W = poids_treillis((A*ROBE_C/(2*np.pi)).ravel(), (S*(ROBE_R-1)).ravel(), nom_robe, ROBE_C); g = np.zeros((len(v), 4)); g[:, 3] = (.4*lisse(.88, 1, S)).ravel(); C.ajoute('robe', v, f, I, W, g, np.stack([(A*.25).ravel(), (S*1.3).ravel()], 1), True)


def manches(C, nu=18, nv=9):
    """Manche large portee par le haut de l'avant-bras ; devoilee, un fourreau de peau au coude."""
    for c, s in COTES:
        S, E, W_ = bras_repos(s); d = unit(W_-E); x = unit(np.cross(d, Y)); y = np.cross(d, x); q = np.linspace(-.045, .200, nv); a = np.linspace(0, 2*np.pi, nu, endpoint=False); r = np.interp(q, (-.045, .02, .200), (.044, .050, .068)); P = np.zeros((nu, nv, 3))
        for i, t in enumerate(a): P[i] = E+d*(q*1.0)[:, None]+(np.cos(t)*x+np.sin(t)*y)*(r*(1+.09*np.cos(3*t+q*9+s)+.05*np.cos(7*t)))[:, None]
        f = nappe(P, nu, nv, True); v = P.reshape(-1, 3); m = v-np.repeat(E[None], len(v), 0); m = m-(m@d)[:, None]*d; n = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); f = f if (n*m[f[:, 0]]).sum() > 0 else f[:, ::-1]; I = np.zeros((len(v), 4), int); I[:, 0] = ORDRE['avant'+c]; I[:, 1] = ORDRE['avant1'+c]; W = np.zeros((len(v), 4)); W[:, 1] = .55*lisse(.02, .20, np.tile(q, nu))*np.repeat((.5+.5*np.cos(2*a+s))**2, nv); W[:, 0] = 1-W[:, 1]; C.ajoute('manche', v, f, I, W, (0, 0, 0, .1), np.stack([np.repeat(a*.055, nv), np.tile(q, nu)], 1), True)


def capuche():
    """Tete de femme au creux d'une capuche tombante, volumes entiers avant la fente."""
    H = V(0, -.012, 1.548); L = [ell((0, .022, 1.572), (.118, .142, .140), .03), ell((0, .098, 1.585), (.078, .085, .098), .07), ell((0, .13, 1.50), (.070, .060, .090), .06), cap((0, .02, 1.50), (0, .015, 1.425), .112, .128, .05), ell((0, .012, 1.395), (.172, .128, .050), .05)]
    ouv = [(.090*np.cos(t), -.088-.024*np.sin(t), 1.548+.112*np.sin(t)) for t in np.linspace(-.9, np.pi+.9, 15)]; L += [cap(ouv[i], ouv[i+1], .0165, k=.028) for i in range(14)]; L += [cap((s*.052, -.085, 1.452), (s*.030, -.112, 1.375), .018, .013, .03) for s in (1, -1)]
    for k, (x, z) in enumerate(((.075, 1.44), (-.062, 1.43), (.092, 1.445), (-.088, 1.440), (.02, 1.415), (.055, 1.62), (-.07, 1.60))): L.append(cap((x, .11-.3*abs(x), z+.05), (x*1.45, .10-.45*abs(x), z-.05), .011, .009, .022))
    L += [ell((0, -.060, 1.545), (.083, .135, .108), .022, -1), ell((0, -.02, 1.44), (.060, .115, .06), .03, -1)]
    q = lambda x, y, z: H+V(x, -y, z); L += [ell(q(0, -.012, .022), (.066, .080, .082), .02), ell(q(0, .018, -.030), (.052, .052, .066), .025), ell(q(0, .044, -.072), (.024, .022, .020), .022), cap(q(-.030, .058, .024), q(.030, .058, .024), .010, k=.016), cap(q(0, .066, .018), q(0, .083, -.018), .0065, .0095, .010), cap(q(-.015, .068, -.043), q(.015, .068, -.043), .0070, k=.010), cap(q(-.012, .066, -.053), q(.012, .066, -.053), .0075, k=.010), cap(q(0, -.02, -.05), (0, .01, 1.36), .043, .052, .03)]
    for s in (1, -1): L += [ell(q(s*.034, .044, -.022), (.020, .018, .020), .018), ell(q(s*.026, .070, .006), (.014, .012, .009), .012, -1)]
    return L


def fente(C):
    """Capuche et visage coupes en deux moities, chacune fermee par une paroi de gorge."""
    import bmesh
    v, q = volume(capuche(), .0068); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); bruit_ = peau(.0035, 13., 9); v = bruit_(v, normales(v, dehors(v, f))); noms = [f'gueule{i}' for i in range(4)]
    for c, s in COTES:
        me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], q.tolist()); bm = bmesh.new(); bm.from_mesh(me); g = bm.verts[:]+bm.edges[:]+bm.faces[:]; r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=(s*.0015, 0, 0), plane_no=(-s, 0, 0), clear_outer=True)
        bords = [e for e in bm.edges if e.is_boundary]; bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bords); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.ensure_lookup_table(); a = np.array([x.co[:] for x in bm.verts]); t = np.array([[x.index for x in y.verts] for y in bm.faces]); bm.free()
        a, t = reduit(a, t, 2250); m = (np.abs(a[t, 0]) < .003).all(1); u, k = np.unique(t[m], return_inverse=True); t[m] = k.reshape(-1, 3)+len(a); a = np.concatenate([a, a[u]]); paroi = np.arange(len(a)) >= len(a)-len(u); sens = dehors(a, t); I, W, _ = melange(a*[0, 0, 1], [V(0, 0, p[2]) for p in TETE_A], [n+c for n in noms]); g = np.zeros((len(a), 4)); g[:, 2] = paroi; g[:, 3] = .7*lisse(.035, .012, np.abs(a[:, 0])); C.ajoute('capuche', a, sens, I, W, g)


def reduit(v, f, n):
    """Reduction de triangles, n au plus."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], f.tolist()); me.update(); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/len(f), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, f


def crocs(C):
    """Dents en aiguille au bord de chaque moitie, longueurs inegales, tournees vers la fente."""
    rng = np.random.default_rng(4); noms = [f'croc{i}' for i in range(4)]
    for c, s in COTES:
        for rang, (y0, n) in enumerate(((-.085, 10), (-.045, 8))):
            for z in np.linspace(1.432, 1.672, n)+rng.uniform(-.007, .007, n):
                if rng.random() < .10: continue
                m = np.sin(np.pi*np.clip((z-1.41)/.29, 0, 1)); long = (.06+.10*rng.random()**1.4)*(.45+.55*m)*(1-.3*rang); b = V(s*.010, y0+.05*(1-m), z); d = unit(V(-s, -.45+.3*rng.random(), rng.normal(0, .14)-.35*(z-1.55)/.12)); x = unit(np.cross(d, Z)); y = np.cross(d, x); r = .011+.055*long; A = []
                for u, e in ((-.15, 1.), (.45, .72)): A += [b+d*long*u+r*e*(np.cos(t)*x*2.0*.5+np.sin(t)*y*.55) for t in np.linspace(0, 2*np.pi, 6)[:-1]]
                A.append(b+d*long); A = np.array(A); F = [t for j in range(5) for t in ((j, (j+1) % 5, 5+(j+1) % 5), (j, 5+(j+1) % 5, 5+j), (5+j, 5+(j+1) % 5, 10))]; I, W, _ = melange(np.tile([0, 0, z], (11, 1)), [V(0, 0, p[2]) for p in TETE_A], [q+c for q in noms]); C.ajoute('crocs', A, dehors(A, np.array(F)), I, W, (1, 0, 0, 0))


def construit():
    C = Corps()
    for f in (tronc, bras, jambes, mains, cape, cotes, robe, manches, fente, crocs): f(C)
    d = {}
    for n, k in C.lot: d[n] = d.get(n, 0)+k
    print('PIECES', d); return C.fini()


# --- deformation numerique, pour l'occlusion et les controles
def deforme(v, I, W, P):
    R, T, S = resout(P); N = list(B); A = np.stack([R[n]*S.get(n, 1.) for n in N]); b = np.stack([T[n] for n in N])-np.einsum('nij,nj->ni', A, np.stack([B[n][1] for n in N])); return np.einsum('vk,vkij,vj->vi', W, A[I], v)+np.einsum('vk,vki->vi', W, b[I])


def occlusion(v, n, A, portee=.7, rayons=14):
    rng = np.random.default_rng(1); D = unit(rng.normal(size=(rayons, 3))); R = np.zeros(len(v))
    for i in range(len(v)):
        p = Vector(v[i]+n[i]*.008); k = 0
        for d in D: d = d if d@n[i] > 0 else -d; k += A.ray_cast(p, Vector(d), portee)[0] is None
        R[i] = k/rayons
    return R


def controle(v, I, W):
    """Mesures imprimees : hauteurs, pieds, main au sol, fin sous terre, raccord des clips."""
    h = lambda P: deforme(v, I, W, P)
    a0, a1, d0 = h(appel(0.)), h(appel(APPEL)), h(devoile(0.)); print('MESURE boucle', np.abs(a0-a1).max().round(5), 'raccord', np.abs(a0-d0).max().round(5), 'femme', a0.max(0).round(2), a0.min(0).round(2))
    for t in (3., 5., 6., 7., 8., 9., 10.5, 12.3, 13.2, 14., 15., DEVOILE): x = h(devoile(t)); m = np.isin(I[:, 0], [ORDRE[f'd{i}{j}G'] for i in range(5) for j in range(4)]); print('mainG', x[m, 2].min().round(3), end=' '); print('MESURE t', t, 'haut', x[:, 2].max().round(2), 'bas', x[:, 2].min().round(2), 'x', x[:, 0].min().round(2), x[:, 0].max().round(2), 'y', x[:, 1].min().round(2), x[:, 1].max().round(2))


# --- Blender
def os_blender(S):
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); S.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, d) in B.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, t+unit(d)*.05; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); return ar, {b.name: np.array(b.matrix_local) for b in ad.bones}


def cles(ar, M0):
    """Pose chaque clip bout a bout et ecrit les courbes d'un bloc."""
    N = list(B); images, Q, L, E = [], {n: [] for n in N}, {n: [] for n in N}, {n: [] for n in N}; fin = 1; L0 = {o: np.linalg.inv(np.linalg.inv(M0[p])@M0[o] if p else M0[o]) for o, (p, *_) in B.items()}
    for nom, f_, duree in (('Appel', appel, APPEL), ('Devoile', devoile, DEVOILE)):
        n = int(round(duree*IPS)); avant = {}
        for j in list(range(0, n, PAS_CLE))+[n]:
            R, T, S = resout(f_(j/IPS)); M = {}; images.append(fin+j)
            for o in N: m = np.eye(4); m[:3, :3] = R[o]@M0[o][:3, :3]*S.get(o, 1.); m[:3, 3] = T[o]; M[o] = m
            for o, (p, *_) in B.items():
                l, q, e = Matrix((L0[o]@(np.linalg.inv(M[p])@M[o] if p else M[o])).tolist()).decompose()
                if o in avant and avant[o].dot(q) < 0: q.negate()
                avant[o] = q; Q[o].append(q[:]); L[o].append(l[:]); E[o].append(e[:])
        print('CLIP', nom, fin, fin+n); fin += n+10
    ac = bpy.data.actions.new('Mensonge'); an = ar.animation_data_create(); an.action = ac; fente_ = ac.slots.new('OBJECT', 'Squelette'); an.action_slot = fente_; sac = ac.layers.new('c').strips.new(type='KEYFRAME').channelbag(fente_, ensure=True); im = np.array(images, float)
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    for chemin, D in (('rotation_quaternion', Q), ('location', L), ('scale', E)):
        for o in N:
            A = np.array(D[o])
            for k in range(A.shape[1]): fc = sac.fcurves.new(f'pose.bones["{o}"].{chemin}', index=k); fc.keyframe_points.add(len(im)); fc.keyframe_points.foreach_set('co', np.stack([im, A[:, k]], 1).ravel()); fc.keyframe_points.foreach_set('interpolation', np.ones(len(im), int)); fc.update()
    return fin-10


def objet(S, v, f, I, W, g, uv, mat, ao, ar):
    me = bpy.data.meshes.new('Mensonge'); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.update(); n = normales(v, f); k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    for nom, U in (('repos', uv), ('hauteur', np.stack([v[:, 2], ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=nom).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', np.clip(g, 0, 1)[li].astype(np.float32).ravel())
    for m in ('peau', 'etoffe'): me.materials.append(bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index', mat.astype(np.int32)); ob = bpy.data.objects.new('Mensonge', me); S.collection.objects.link(ob); ob.parent = ar; ob.modifiers.new('a', 'ARMATURE').object = ar; N = list(B); G = [ob.vertex_groups.new(name=o) for o in N]
    for c in range(4):
        for i in np.where(W[:, c] > 0)[0]: G[I[i, c]].add([int(i)], float(W[i, c]), 'ADD')
    return ob


def scene():
    a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = IPS; v, f, I, W, g, uv, mat = construit(); W = np.where(W > .004, W, 0); W = W/W.sum(1)[:, None]; print('triangles', len(f), 'sommets', len(v), 'os', len(B)); controle(v, I, W)
    x = deforme(v, I, W, devoile(11.)); n = normales(x, f); ao = .2+.8*occlusion(x, n, BVHTree.FromPolygons(x.tolist(), f.tolist())); ar, M0 = os_blender(S); ob = objet(S, v, f, I, W, g, uv, mat, ao, ar); fin = cles(ar, M0); S.frame_start, S.frame_end = 1, fin
    if len(a) > 1 and a[1] != '-': apercus(S, a[1], ob)
    bpy.ops.object.select_all(action='DESELECT'); ar.select_set(True); ob.select_set(True); S.frame_set(1)
    if a[0] != '-': bpy.ops.export_scene.fbx(filepath=a[0], use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=2, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


DEBUT = int(APPEL*IPS)+11
VUES = [(f'a{t:04.1f}', 1+int(t*IPS), 'face') for t in (0, 1.4, 2.1, 2.85, 3.5, 5.0)]+[('ap', 64, 'profil'), ('aq', 86, 'quart')]+[(f'd{t:04.1f}', DEBUT+int(t*IPS), 'face') for t in (3.2, 4.6, 5.6, 6.6, 7.6, 8.6, 9.6, 11.5, 13.2, 14.0, 14.8, 15.5)]+[('dp', DEBUT+345, 'profil'), ('dq', DEBUT+345, 'quart'), ('dr', DEBUT+225, 'quart'), ('dd', DEBUT+345, 'dessus'), ('ag', 1, 'tete'), ('ah', 86, 'tete'), ('dg', DEBUT+258, 'gueule'), ('dh', DEBUT+345, 'gueule2')]

PRES = {'tete': ((.05, 0, 1.35), 480), 'gueule': ((0, 0, 3.9), 260), 'gueule2': ((0, -.6, 3.4), 220)}


def apercus(S, d, ob):
    """Deux passes par vue : volume eclaire, puis silhouette noire."""
    S.render.engine = 'BLENDER_WORKBENCH'; sh = S.display.shading; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.color_type = 'OBJECT'; S.render.resolution_x, S.render.resolution_y = 520, 620; S.world = bpy.data.worlds.new('m'); S.world.color = (.62, .64, .66); sh.background_type = 'WORLD'; S.display.render_aa = '8'
    sol = bpy.data.meshes.new('sol'); sol.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); so = bpy.data.objects.new('sol', sol); S.collection.objects.link(so); cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
    for nom, im, vue in VUES:
        S.frame_set(im); w = nom[0] == 'a'; z = .88 if w else 2.2; p = {'face': V(0, -14, 1.62), 'profil': V(14, -.4, 1.62), 'quart': V(8.5, -11, 1.62), 'dessus': V(0, -5, 13), 'tete': V(-2.5, -13.5, 1.62), 'gueule': V(2, -14, 1.62), 'gueule2': V(2, -14, 1.62)}[vue]; cible = Vector((0, 0, z)) if vue != 'dessus' else Vector((0, -.5, 0)); co.location = p; co.rotation_euler = (cible-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = 200 if w else 88
        if vue in PRES: cible = Vector(PRES[vue][0]); co.rotation_euler = (cible-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = PRES[vue][1]
        cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 30
        for passe in ('v', 's'):
            sh.light = 'STUDIO' if passe == 'v' else 'FLAT'; sh.show_cavity = passe == 'v'; ob.color = (.42, .39, .37, 1) if passe == 'v' else (.02, .02, .025, 1); so.color = (.30, .30, .27, 1) if passe == 'v' else (.50, .52, .54, 1); S.render.filepath = f'{d}/{nom}_{passe}.png'; bpy.ops.render.render(write_still=True)
    for o in (so, co): bpy.data.objects.remove(o)


if __name__ == '__main__': scene()
