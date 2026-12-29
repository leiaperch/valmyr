"""Corps de Vorhuna, Ossarium : blender -b -P vorhuna_corps.py -- <corps|tete> <dossier> [pas]
Repere de la scene : x est, y nord, z haut, metres, sol a z = 0. Geante de 365 m sur le dos, tete a l'ouest, visage tourne vers le sud-est."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from forme import bruit, fbm, lisse
from uzhrael_corps import smin
from presence_vorhuna import Volumes, _hash, dehors, feuille, lambeau, normales, plaque, racine, tire, unit

V = lambda *a: np.array(a, float)
Z = V(0, 0, 1)
FOND = -1.6                                    # coupe sous le sol
TRIANGLES = 211000                             # corps seul ; les pieces rapportees prennent le reste
CM = 48/23.                                    # un centimetre de tete humaine, en metres de deesse
CARRIERE = dict(x=(5., 48.), pied=54.5, marche=4.2, haut=3.)   # trois gradins : face basse, giron, hauteur

# --- repere de tete, en centimetres humains : x a sa droite, y devant, z vers le crane, origine entre les yeux
CT = V(-150, 75, 26)
NT = unit(V(.60, -.76, .20)); UT = V(-1, -.42, .46); UT = unit(UT-NT*(UT@NT)); XT = np.cross(NT, UT); RT = np.stack([XT, NT, UT], 1)


def T(x, y, z): return CT+RT@(V(x, y, z)*CM)


def dans_tete(p): return (p-CT)@RT/CM


# --- visage
def crane(E, C, D):
    """Boite cranienne, front, tempes, pommettes, machoire."""
    E((0, -1.0, 3.6), (7.45, 9.4, 7.7), 1.); E((0, 3.0, 4.3), (6.2, 5.9, 5.5), 2.); E((0, 2.2, -2.6), (5.8, 5.6, 6.6), 2.)
    E((0, 6.1, -6.6), (3.1, 3.0, 3.5), 1.8); E((0, 7.05, -9.6), (1.55, 1.65, 1.5), 1.6)
    for s in (-1, 1):
        C((s*5.6, -.6, -1.4), (s*4.95, .1, -6.0), 1.35, 1.2, 1.8); C((s*4.95, .1, -6.0), (s*1.0, 6.4, -9.7), 1.2, 1.35, 1.8)
        E((s*4.5, 4.9, -2.55), (2.4, 1.9, 1.6), 2.4); C((s*6.5, -.2, -1.1), (s*5.2, 4.1, -2.0), .7, .9, 1.8)
        C((s*.9, 8.05, 1.9), (s*3.1, 7.7, 2.35), .72, .70, 1.4); C((s*3.1, 7.7, 2.35), (s*4.9, 6.0, 1.9), .70, .62, 2.0)
        D((s*7.7, 4.0, 3.2), (1.3, 3.2, 3.0), 2.2); D((s*6.7, 4.0, -5.8), (2.2, 3.6, 2.6), 2.8)


def oeil(E, C, D, s):
    """Orbite creusee, globe, paupiere haute dont le bord fait la fente, pli palpebral, cerne."""
    D((s*3.25, 9.3, .35), (2.1, 1.75, 1.35), 1.4); E((s*3.2, 6.42, -.85), (1.95, 1.30, 1.15), .9); E((s*3.2, 6.62, -.15), (1.85, 1.46, 1.20), .35)
    D.trait([(s*(3.2+1.80*a), -.50-.46*(1-a*a)-.06*a) for a in np.linspace(-1.05, 1.08, 17)], .19, .07); D.trait([(s*(3.2+1.6*a), .60+.42*(1-a*a)) for a in np.linspace(-1, 1, 11)], .07, .5)
    D.trait([(s*(1.95+.85*t), -1.75-.70*np.sin(t*1.2)) for t in np.linspace(0, 2.4, 9)], .05, 1.0)


def nez(E, C, D):
    C((0, 7.75, 1.7), (0, 9.0, -1.2), .62, .56, 1.0); C((0, 9.0, -1.2), (0, 10.05, -3.45), .56, .50, .7); E((0, 9.95, -3.72), (.70, .85, .62), .6)
    C((0, 9.8, -4.2), (0, 8.7, -4.7), .34, .42, .4)
    for s in (-1, 1):
        C((s*.95, 7.3, .9), (s*1.25, 8.0, -2.8), .85, 1.0, 1.3); E((s*1.06, 8.62, -3.92), (.52, 1.0, .56), .75); D((s*.62, 9.45, -4.62), (.33, .62, .5), .2); C((s*1.5, 6.9, -.9), (s*2.6, 6.5, -3.5), .8, .85, 2.4)
        D.trait([(s*x, z) for x, z in ((1.75, -3.1), (2.0, -3.7), (1.95, -4.35))], .07, .5)


def bouche(E, C, D):
    """Levres seches entrouvertes, dents, gorge profonde, sillon du menton."""
    haut = [(-2.35, 7.95, -7.15), (-1.5, 8.78, -6.85), (-.58, 9.24, -6.52), (0, 9.20, -6.66), (.58, 9.24, -6.52), (1.5, 8.78, -6.87), (2.4, 7.9, -7.25)]
    bas = [(-2.3, 7.9, -7.25), (-1.3, 8.62, -8.02), (0, 8.94, -8.34), (1.4, 8.56, -8.14), (2.35, 7.85, -7.38)]
    for p, q, a, b in zip(haut, haut[1:], (.18, .42, .52, .48, .52, .42), (.42, .52, .48, .52, .42, .18)): C(p, q, a, b, .55)
    for p, q, a, b in zip(bas, bas[1:], (.18, .56, .68, .56), (.56, .68, .56, .18)): C(p, q, a, b, .55)
    for i in range(7): t = i/6; D((-1.5+3.1*t, 7.4, -7.36-.07*t), (.80, 3.0, .08+.42*np.sin(np.pi*(.06+.88*t))), .16)
    E((.05, 6.5, -6.72), (1.8, 1.75, .46), .05)
    for x in (-1.28, -.86, -.43, 0, .44, .87, 1.3): D.c((x, 8.32-.17*x*x, -6.8), (x, 8.28-.17*x*x, -7.42), .055, .055, .05)
    for s in (-1, 1): D.trait([(s*x, z) for x, z in ((2.1, -4.3), (2.75, -5.4), (3.3, -6.7), (3.4, -7.8))], .06, 1.1)
    D((0, 9.45, -8.95), (1.5, .75, .42), .9); D((0, 9.62, -5.5), (.26, .5, .8), .4)


def oreille(E, C, D, s):
    """Pavillon brule, en partie fondu : ourlet, conque, lobe."""
    a = np.linspace(-.5, 4.6, 12); f = lambda t: (s*(7.25+.45*np.sin(t*.8)), -1.0-1.15*np.cos(t+.35)-.25*np.sin(t), -.75+2.25*np.sin(t)*(1 if np.sin(t) > 0 else 1.15))
    E((s*7.0, -1.0, -1.0), (.75, 1.3, 2.4), .5)
    for p, q in zip(a, a[1:]): C(f(p), f(q), .38, .36, .35)
    D((s*7.95, -.75, -.8), (.62, .62, 1.15), .4); C((s*7.1, -.4, -3.0), (s*6.9, -.3, -3.6), .5, .42, .5)


class Creux:
    """Soustractions en repere de tete."""
    def __init__(s, L): s.L = L
    def __call__(s, o, r, k=.5): s.L.e(T(*o), V(*r)*CM, RT, k*CM, -1)
    def c(s, a, b, ra, rb, k): s.L.c(T(*a), T(*b), ra*CM, rb*CM, k*CM, -1)
    def trait(s, P, r, k):
        """Sillon pose sur la peau deja sculptee : points (x, z), profondeur trouvee par lancer vers l'arriere."""
        y = np.arange(12., 2., -.04); X = []
        for x, z in P: d = valeurs(s.L, CT+(np.stack([0*y+x, y, 0*y+z], 1)*CM)@RT.T); X.append(V(x, y[np.argmax(d < 0)], z))
        for a, b in zip(X, X[1:]): s.L.c(T(*a), T(*b), r*CM, r*CM, k*CM, -1)


def visage(L):
    E = lambda o, r, k=.5: L.e(T(*o), V(*r)*CM, RT, k*CM); C = lambda a, b, ra, rb, k=.5: L.c(T(*a), T(*b), ra*CM, rb*CM, k*CM); D = Creux(L)
    crane(E, C, D); nez(E, C, D)
    for s in (-1, 1): oeil(E, C, D, s); oreille(E, C, D, s)
    bouche(E, C, D)


# --- maillage par blocs
def boites(L, h):
    B = []
    for K, a, b, ra, rb, k, s in L:
        if K == 'c': r = max(ra, rb); lo, hi = np.minimum(a, b)-r, np.maximum(a, b)+r
        else: g = np.sqrt(((ra*b)**2).sum(1)); lo, hi = a-g, a+g
        B.append((lo-k-3*h, hi+k+3*h))
    return np.array([b[0] for b in B]), np.array([b[1] for b in B])


def evalue(L, x, y, z, loin):
    """Distance signee lissee sur une grille creuse ou une liste de points."""
    D = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), loin, np.float32)
    for K, a, b, ra, rb, k, s in L:
        X, Y, W = x-np.float32(a[0]), y-np.float32(a[1]), z-np.float32(a[2])
        if K == 'c': d = b-a; q = d/(d@d); t = np.clip(X*np.float32(q[0])+Y*np.float32(q[1])+W*np.float32(q[2]), 0, 1); f = np.sqrt((X-t*np.float32(d[0]))**2+(Y-t*np.float32(d[1]))**2+(W-t*np.float32(d[2]))**2)-(np.float32(ra)+np.float32(rb-ra)*t)
        else:
            w = [(X*np.float32(ra[0, i])+Y*np.float32(ra[1, i])+W*np.float32(ra[2, i]))/np.float32(b[i]) for i in range(3)]; k0 = np.sqrt(w[0]**2+w[1]**2+w[2]**2); k1 = np.sqrt((w[0]/np.float32(b[0]))**2+(w[1]/np.float32(b[1]))**2+(w[2]/np.float32(b[2]))**2); f = k0*(k0-1)/np.maximum(k1, 1e-6)
        D = smin(D, f, np.float32(k)) if s > 0 else -smin(-D, f, np.float32(k))
    return D


def valeurs(L, p, loin=60.): p = np.asarray(p, np.float32); return evalue(L, p[:, 0], p[:, 1], p[:, 2], loin)


def surface(L, h, lo, hi, taille=None, cote=28):
    """Champ evalue par blocs pres de la peau seulement ; un seul maillage de quads etanche."""
    import openvdb
    G = openvdb.FloatGrid(3*h); A, B = boites(L, h); n = np.ceil((hi-lo)/h).astype(int); I = np.stack(np.meshgrid(*[np.arange(0, m, cote) for m in n], indexing='ij'), -1).reshape(-1, 3); c = lo+(I+cote/2)*h; R = cote*h*.87
    d = valeurs(L, c, 200.); kmax = max(x[5] for x in L); fait = 0
    for i, o, e in zip(I, c, d):
        m = R*1.25+3*h+(kmax*.3 if e > 0 else 0)
        if e > m: continue
        if e < -m-6 and not (taille and dans_carriere(o, R)): G.fill(tuple(int(x) for x in i), tuple(int(x)+cote-1 for x in i), -3*h, True); continue
        a, b = lo+i*h, lo+(i+cote)*h; S = [L[j] for j in np.flatnonzero(((A <= b) & (B >= a)).all(1))]
        if not S: continue
        x, y, z = (np.float32(a[q]+np.arange(cote)*h).reshape([-1 if r == q else 1 for r in range(3)]) for q in range(3)); D = evalue(S, x, y, z, 9*h+kmax)
        if taille: D = taille(D, x, y, z)
        D = np.maximum(np.maximum(D, np.float32(FOND)-z), np.maximum(x-np.float32(hi[0]), z-np.float32(hi[2]))); G.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h).astype(np.float32)), ijk=tuple(int(q) for q in i)); fait += 1
    v, q = G.convertToQuads(0.); print('blocs', fait, 'sur', len(I), 'quads', len(q)); return v*h+lo, q[:, ::-1].astype(np.int64)

# --- corps couche ; sud = son flanc droit, cote du joueur
CONTACT = V([-184, 82], [-178, 70], [-164, 61], [-146, 60], [-130, 65], [-116, 71], [-104, 71], [-94, 66], [-84, 59], [-74, 53.5], [-62, 50.5], [-45, 49.2], [-20, 48.6], [5, 48.6], [26, 48], [48, 49.2], [62, 50.5], [74, 52], [88, 54], [126, 57])
BRAS = dict(sud=[V(-82, 70, 14), V(-81.5, 65, 45), V(-88, 48, 78), V(-92, 37, 99)], nord=[V(-90, 122, 20), V(-98, 108, 52), V(-104, 84, 80), V(-108, 66, 99)])
GROS_BRAS = (9.6, 6.6, 6.4, 5.4)
TRONC, R_TRONC = V(-55, 95, 19), V(47, 40, 28)
VENTRE, R_VENTRE = V(12, 95, 23), V(45, 43, 39)
FOURCHE = V(-91, 93, 40)                        # fourchette du sternum


def contact(x): return np.interp(x, CONTACT[:, 0], CONTACT[:, 1])


def troncs(L):
    """Cage, ventre gonfle, bassin, cuisses, epaules : grandes masses fondues par la pesanteur."""
    L.e(TRONC, R_TRONC, None, 8); L.e(VENTRE, R_VENTRE, None, 7); L.e(V(14, 75, 15), (41, 25, 21), None, 12); L.e(V(12, 120, 14), (42, 24, 20), None, 12)
    L.e(V(62, 95, 17), (27, 40, 21), None, 9); L.e(V(55, 69, 32), (7.5, 5, 5.5), None, 8); L.e(V(55, 121, 32), (7.5, 5, 5.5), None, 8)
    for y in (75, 116): L.c(V(70, y, 17), V(130, y-2, 21), 19.5, 15.5, 8)
    for s, S in ((1, BRAS['sud'][0]), (-1, BRAS['nord'][0])): L.e(S+V(2, 5*s, -3), (17, 15, 14), None, 7); L.e(S, (12.5, 11, 13), None, 5); L.c(FOURCHE+V(0, -2*s, -.5), S+V(1, 5*s, 13), 2.5, 2.8, 2.2)
    L.c(V(-88, 78, 30), V(-60, 74, 36), 5, 6, 7); L.c(V(-88, 112, 32), V(-60, 116, 36), 5, 6, 7)


def flancs(L):
    """Chair affaissee qui touche le sol : bourrelet bas, repli au-dessus, auvent de l'abri."""
    P = CONTACT
    for a, b in zip(P, P[1:]):
        t = a[0] < -100; r = 9. if t else 12.; h, g = [(.5-.22*max(-150-q[0], 0)) if t else 2. for q in (a, b)]; L.c(V(a[0], a[1]+r-.4, h), V(b[0], b[1]+r-.4, g), r, r, 5)
        if a[0] >= -74 and b[0] <= 90: L.c(V(a[0], a[1]+15.5, 14), V(b[0], b[1]+15.5, 14), 13.5, 13.5, 7)
    for a, b in ((V(-152, 85, 2), V(-120, 90, 6)),): L.c(a, b, 15, 15, 8)
    for p, x, y, r in ((T(6.6, 0, 6.5), -169, 73, 1.5), (T(7.2, .3, 3.2), -160, 68, 2.3), (T(7.3, -.6, -.4), -151, 67, 1.6), (T(6.6, .4, -3.4), -143, 67, 2.6), (T(5.0, 2.4, -6.6), -134, 69, 1.9), (T(3.4, 3.6, -9.), -126, 72, 1.5)): q = V(x, y, 11); m = p*.45+q*.55+V(0, 1.2, 0); L.c(p+NT*-1.5, m, r*1.5, r*.62, 3.2); L.c(m, q, r*.62, r*1.35, 3.2)
    L.c(V(-60, 128, 2), V(75, 128, 2), 14, 14, 6); L.c(V(52, 55.5, 8.6), V(71, 57, 8.2), 9, 8.5, 3.5)


def cou(L):
    """Colonne du cou, gorge, larynx, muscles tendus par la tete tournee, menton fondu vers l'epaule."""
    a, b = T(0, -3.2, -5.2), V(-100, 95, 21); L.c(a, b, 10.8, 14, 4); L.c(T(0, 2.6, -8.6), FOURCHE-V(0, 0, 6), 4.6, 5.5, 5); m = T(0, 3.4, -10.4)*.62+FOURCHE*.38; L.e(m+V(0, -.6, 1.6), (4.2, 2.8, 3.0), None, 2.5)
    for s, k in ((1, 2.9), (-1, 2.6)): L.c(T(s*6.0, -1.8, -4.2), FOURCHE+V(-1, -5*s, -2), k, k*.72, 2.2); L.c(T(s*5, -3.6, -4.5), V(-86, 95-24*s, 25), 5., 5.5, 5)
    for i in range(6): t = .30+.09*i; c = T(0, 3.2, -9.6)*(1-t)+(FOURCHE-V(0, 0, 3))*t; L.e(c+V(-.3, -2., 2.2), (.9, 3.4, 3.0), None, 1.2)


def bras(L, P):
    """Bras de famine : os, cordes, tendons, coude ; il monte dans le plafond."""
    for i, (a, b) in enumerate(zip(P, P[1:])):
        r, q = GROS_BRAS[i:i+2]; d = unit(b-a); x = unit(np.cross(d, V(1, .2, 0))); y = np.cross(d, x); m = a+(b-a)*.5; L.c(a, m, r*.82, q*.74, 3); L.c(m, b, q*.74, q*.82, 3)
        for g, e, k in ((.4, .62, .42), (2.3, .58, .36), (3.7, .60, .40), (5.2, .55, .34)): u = x*np.cos(g+i*.5)+y*np.sin(g+i*.5); L.c(a+u*r*e, m+u*q*.70, r*k, q*.34, 1.3); L.c(m+u*q*.70, b+u*q*e, q*.34, q*.38, 1.3)


def cotes(L):
    """Dix cotes sous la peau, de l'aisselle au rebord ; rebord en V renverse vers le sternum."""
    for s in (1, -1):
        for i in range(10):
            x0 = -86+6.6*i; fin = 1. if i < 6 else .86-.09*(i-6); P = []
            for u in np.linspace(0, fin, 11): th = np.radians(-8+92*u); x = x0+13*u-9*max(u-.62, 0)**1.3*(i > 2)*1.6; k = np.sqrt(max(1-((x-TRONC[0])/R_TRONC[0])**2, .06)); P.append(TRONC+V(x-TRONC[0], -s*R_TRONC[1]*k*np.cos(th), R_TRONC[2]*k*np.sin(th))*V(1, 1.012, 1.012))
            for a, b in zip(P, P[1:]): L.c(a, b, 1.75, 1.75, 1.6)
    L.c(FOURCHE+V(2, 2, -.5), V(-42, 95, 46.4), 2.6, 2.4, 2.5)


def endormis(L):
    """Formes enterrees qui poussent sous la peau du ventre : corps recroquevilles, dos vers le dehors."""
    for x, h, g, k in ((-10, 33, .4, 1.), (13, 41, 2.5, 1.15), (36, 30, 5.2, .95), (-22, 17, 1.4, .8), (57, 21, 3.6, .75)):
        o = V(x, 30, h); y = np.arange(30, 95, .25); d = valeurs(L, np.stack([0*y+x, y, 0*y+h], 1)); o = V(x, y[np.argmax(d < 0)], h); e = 1.; G = V(*[valeurs(L, (o+e*q)[None])[0]-valeurs(L, (o-e*q)[None])[0] for q in np.eye(3)]); n = unit(G); a = unit(np.cross(n, V(np.cos(g), 0, np.sin(g)))); b = np.cross(n, a)
        q = lambda u, v, w: o+(a*u+b*v)*k+n*w; D = [q(4.6*np.cos(t), 3.4*np.sin(t), -.75) for t in np.linspace(-.9, 2.3, 7)]
        for p, r in zip(D, D[1:]): L.c(p, r, 1.75*k, 1.75*k, 1.0)
        L.e(q(2.5, -3.9, -.55), (2.3*k,)*3, None, 1.0); L.c(q(-3.0, 2.2, -.7), q(.6, -1.0, -.6), 1.25*k, 1.0*k, .9); L.c(q(.6, -1.0, -.6), q(-2.6, -2.4, -.8), 1.0*k, .8*k, .9); L.c(q(2.4, 1.4, -.5), q(.4, -2.6, -.5), .8*k, .65*k, .8)


# --- carriere
rng_c = np.random.default_rng(31)
BAIES = [np.r_[CARRIERE['x'][0]-3, np.cumsum(rng_c.choice([1.5, 2.1, 2.7, 3.4, 4.6], 22)*rng_c.uniform(.9, 1.1, 22))+CARRIERE['x'][0]-1.5] for _ in range(4)]
RECULS = [rng_c.choice([0, .3, .7, 1.2, 1.9, -.7], 24) for _ in range(4)]
VAISSEAUX = ((13.2, 4.3, .95), (35.6, 7.6, .85), (25.5, 14.2, 1.45), (41.5, 1.9, .6), (17.5, 11.2, .55), (33, 12.4, .6))   # x, z, rayon
PILIER = (34.5, 58.2)
VOUTE = 23.                                    # sommet de l'ouverture dans la peau


def dans_carriere(c, r): return CARRIERE['x'][0]-9-r < c[0] < CARRIERE['x'][1]+9+r and c[1]-r < 80 and c[2]-r < VOUTE+1


def etage(z): return np.clip(np.floor(z/CARRIERE['haut']+1e-4), 0, 3).astype(int)


def front(x, z):
    """Ordonnee du front de taille : trois gradins francs, puis une voute evidee sous le ventre."""
    c = CARRIERE; n = etage(z); y = c['pied']-3+c['marche']*n; r = np.zeros(np.broadcast_shapes(x.shape, z.shape)); g = r.copy()
    for i in range(4): k = np.clip(np.searchsorted(BAIES[i], x)-1, 0, 22); b = np.minimum(np.abs(x-BAIES[i][k]), np.abs(x-BAIES[i][np.minimum(k+1, 22)])); m = n == i; r = np.where(m, RECULS[i][k], r); g = np.where(m, np.exp(-(b/.16)**2)*.38, g)
    pic = .085*np.abs(np.sin((x*.9+z*(.55-.25*(n % 2)))*np.pi/.95+1.3*np.sin(x*.7)))*np.where(n < 3, 1, 1.8); h = np.maximum(z-9, 0); return y+r*np.where(n < 3, 1, .8)+g-pic-7.5*(h/(VOUTE-9))**2


def pilier(x, y, z):
    """Pilier tourne que les carriers ont laisse sous la voute, pique sur quatre faces, evase en haut."""
    u, w = PILIER; r = 1.25+.0085*np.maximum(z-9, 0)**2+.9*np.exp(-np.maximum(z-6, 0)/1.3)+.09*np.abs(np.sin(z*3.3+x)); a, b = np.abs(x-u-.10*(z-9)), np.abs(y-w); return r-np.maximum(np.maximum(a, b), (a+b)*.78)


def vide(x, y, z):
    """Distance signee approchee du creux, negative dans le vide de la carriere."""
    a, b = CARRIERE['x']; h = np.clip((z-6)/(VOUTE-4), 0, 1); demi = (b-a)/2*np.sqrt(np.maximum(1-h**2.4, 1e-3)); h2 = h*h; cote = np.abs(x-(a+b)/2-6.5*h2+.25*np.sin(z*2.1)+.7*np.sin(z*.55))-demi*(1-.10*h2)-.012*(60-y)
    f = y-front(x, z); n = etage(z); c = CARRIERE; sol = np.where(n < 3, n, 3)*c['haut']; sous = np.where((n > 0) & (y > front(x, sol-.05)-.6), sol-z, -9.); return np.maximum(np.maximum(np.maximum(np.maximum(f, cote), z-VOUTE), sous), pilier(x, y, z))


def taille(D, x, y, z):
    """Coupe la carriere dans la chair, laisse depasser les vaisseaux tranches."""
    if x.max() < 0 or x.min() > 53 or y.min() > 76 or y.max() < 40 or z.min() > VOUTE+2: return D
    X, Y, W = np.broadcast_arrays(x, y, z); D = np.maximum(D, -vide(X, Y, W).astype(np.float32))
    for u, w, r in VAISSEAUX: yf = float(front(V([u]), V([w]))[0]); q = np.hypot(X-u-.08*(Y-yf), W-w+.05*(Y-yf)); D = np.minimum(D, np.maximum(q-r, np.maximum(yf-.55-Y, Y-yf-4))); D = np.maximum(D, -np.maximum(q-r*.66, Y-yf-3.2))
    return D.astype(np.float32)


def volumes():
    L = Volumes(); visage(L); cou(L); troncs(L); flancs(L); cotes(L)
    for P in BRAS.values(): bras(L, P)
    endormis(L); L.e(V(16, 94, 61.6), (3.4, 3.4, 1.9), None, 2.2); return L


# --- peau brulee
FENTES_TETE = [   # (x, z) en centimetres de tete, largeur et profondeur en metres ; le reste des yeux est epargne
    ([(-3.2, 10.6), (-1.9, 8.6), (-2.6, 6.6), (-1.7, 4.9), (-2.5, 3.3), (-3.4, 2.5)], .75, 2.2), ([(-3.9, -2.2), (-4.4, -3.6), (-3.9, -5.0), (-4.6, -6.6), (-3.7, -8.4)], .62, 1.9),
    ([(-1.9, 8.6), (.2, 7.7), (1.9, 8.5), (3.6, 7.4), (5.4, 7.7)], .50, 1.6), ([(-4.4, -3.6), (-5.7, -3.0), (-6.4, -1.4)], .42, 1.3), ([(5.9, 5.2), (4.9, 3.7), (5.7, 1.9), (5.9, .3)], .50, 1.6), ([(1.6, -10.6), (2.0, -9.2), (3.3, -8.4), (4.1, -6.6)], .46, 1.4), ([(-2.6, 6.6), (-4.6, 5.9), (-6.0, 6.6)], .5, 1.6)]
OS_NU = [((-4.4, 6.2), 2.1)]            # plaque de crane : (x, z), rayon en centimetres


def pose_tete(K, x, z):
    """Point de peau du visage au droit de (x, z)."""
    a, *_ = K.ray_cast(Vector(T(x, 14, z)), Vector(-NT), 60); return None if a is None else V(*a)


def proche(v, P):
    """Distance aux segments d'une ligne et abscisse relative."""
    D, S, n = np.full(len(v), 1e3), np.zeros(len(v)), len(P)-1
    for i, (a, b) in enumerate(zip(P, P[1:])): d = b-a; t = np.clip((v-a)@d/(d@d), 0, 1); e = np.linalg.norm(v-a-t[:, None]*d, axis=1); m = e < D; D[m], S[m] = e[m], (i+t[m])/n
    return D, S


def fente(d, l, prof, b, brillant=1.):
    """Crevasse : fond plat, bords releves. Renvoie relief, chair a vif, braise."""
    f = np.exp(-(d/l)**4); return -prof*f+.16*prof*np.exp(-((d-l*1.5)/(l*.55))**2), lisse(1.65, 1.0, d/l)*.95, lisse(.62, .12, d/l)*brillant


def melange(*L):
    """Superpose des crevasses : le plus creux, le plus vif, le plus brillant."""
    return np.min([l[0] for l in L], 0)+np.max([np.maximum(l[0], 0) for l in L], 0), np.max([l[1] for l in L], 0), np.max([l[2] for l in L], 0)


def bords(p, s):
    """Voronoi 3D : distance au plan mediateur des deux germes les plus proches, tirage propre a la cellule."""
    i = np.floor(p).astype(np.int64); d1 = np.full(len(p), 9.); d2 = d1.copy(); g1 = np.zeros((len(p), 3)); g2 = g1.copy()
    for a in np.ndindex(3, 3, 3): j = i+np.array(a)-1; g = j+.15+.7*np.stack([_hash(j[:, 0], j[:, 1], j[:, 2], s+k) for k in range(3)], 1); d = np.linalg.norm(g-p, axis=1); m = d < d1; q = ~m & (d < d2); g2 = np.where(m[:, None], g1, np.where(q[:, None], g, g2)); d2 = np.where(m, d1, np.where(q, d, d2)); g1 = np.where(m[:, None], g, g1); d1 = np.where(m, d, d1)
    return (d2*d2-d1*d1)/(2*np.linalg.norm(g1-g2, axis=1)+1e-9), np.mod(g1[:, 0]*7.3+g1[:, 1]*3.1, 1.)


def ecailles(Q, m, e_, g):
    """Peau des mains : ecailles, fentes fines, bourrelets, rides ; e_ grossit le motif."""
    q = (Q+np.stack([fbm(Q/e_, .35, 3, 40+k) for k in range(3)], 1)*.9*e_)/e_; (e, t), (e2, _) = bords(q/[2.7, 5.2, 2.7], 7+g), bords(q/[1.1, 1.7, 1.1], 19+g); e, e2 = e*1.6, e2*1.6; f = np.exp(-(e/(.05+.07*m))**2); f2 = np.exp(-(e2/.12)**2); ride = np.abs(bruit(q*[1.5, .22, 1.5], 1., 61))
    r = -(.05+.62*m)*f+(.03+.10*m)*np.exp(-((e-.21)/.09)**2)+(t-.5)*(.05+.10*m)-(.03+.07*m)*f2+fbm(q, .55, 3, 2)*.13-.13*np.clip(1-ride*3.2, 0, 1)*(1-.5*m); return r*e_**.7, np.maximum(.95*lisse(.45, .9, f)*m, .4*f2*m*lisse(.4, .8, t))


def grandes(v, n_):
    """Reseau de crevasses a braises sur le corps, vergetures du ventre."""
    M = V(19, 19, 25); w = v+np.stack([fbm(v, .10, 3, 70+k) for k in range(3)], 1)*5.; e = bords(w/M, 83)[0]; biais = np.sqrt(1-np.clip((bords((w+n_*.4)/M, 83)[0]-e)*20/.4, -.97, .97)**2); g = lisse(-.04, .36, fbm(v, .035, 2, 90))*(1-.55*lisse(44, 52, v[:, 2])*(v[:, 0] < -68)); d = e*20/biais; g = g*lisse(.25, .55, biais); A = fente(d, .28+.80*g, .5+1.7*g, 0, g); A = A[0]*g, A[1]*g, A[2]*lisse(.35, .8, g)
    o = v-V(16, 94, 60); a = np.arctan2(o[:, 0], -o[:, 1])+.05*fbm(v, .12, 2, 5); s = np.linalg.norm(o, axis=1); n = 34; u = a*n/(2*np.pi); i = np.floor(u); hz = lambda q: np.mod(np.sin(i*q+1.7)*4375.5, 1.); c = i+.5+.22*(hz(12.9)*2-1); b = np.clip(.5+.5*np.sin(s*(.10+.12*hz(4.1))+6.28*hz(7.7)), 0, 1)**1.5*(.25+.75*hz(3.3)); vent = lisse(9, 16, s)*lisse(58, 44, s)*lisse(-38, -26, v[:, 0])*lisse(60, 48, v[:, 0]); l = .16+.52*b; larg = np.abs(u-c)*2*np.pi/n*np.maximum(np.hypot(o[:, 0], o[:, 1]), 4)
    F = fente(larg, l, 1.1*b, 0, b); F = F[0]*vent, F[1]*vent*lisse(.25, .6, b), F[2]*vent*lisse(.62, .9, b); return melange(A, F)


def replis(v, c):
    """Plis de peau vide : flanc, gorge, aisselle."""
    b, b2 = fbm(v, .045, 2, 14), fbm(v, .09, 2, 15); f = lisse(66, 56, v[:, 1])*lisse(32, 14, v[:, 2])*lisse(-76, -64, v[:, 0])*lisse(100, 84, v[:, 0])*(1-c)*lisse(-.32, .18, b2); s = (np.maximum(v[:, 2]+1, .01)**.86*1.28+8.5*b+1.5*np.sin(v[:, 0]*.085+1))/6.1; r = f*1.15*(np.abs(np.sin(np.pi*s))**.55-.62)
    f = lisse(-108, -118, v[:, 0])*lisse(19, 12, v[:, 2])*lisse(90, 78, v[:, 1]); s = (v[:, 2]+7*b+2.2*np.sin(v[:, 0]*.11))/4.1; r = r+f*.9*(np.abs(np.sin(np.pi*s))**.6-.6)
    a, z = T(0, 0, -9), V(-96, 92, 30); d = unit(z-a); t = (v-a)@d; l = np.linalg.norm(z-a); g = lisse(4, 13, t)*lisse(l+4, l-6, t)*lisse(23, 15, np.linalg.norm(v-a-t[:, None]*d, axis=1)); return r+g*.55*(np.abs(np.sin(np.pi*(t+2.2*b)/3.7))**.6-.6)


def cils(h):
    """Lueur au ras des paupieres closes."""
    g = np.zeros(len(h))
    for s in (-1, 1): a = (h[:, 0]*s-3.2)/1.8; g = np.maximum(g, lisse(.30, .10, np.abs(h[:, 2]+.50+.46*(1-a*a)+.06*a))*lisse(1., .75, np.abs(a))*(h[:, 1] > 5))
    return g


def croute(v, n, K):
    """Relief et genre de toute la peau."""
    h = dans_tete(v); tete = lisse(17.5, 14.5, np.linalg.norm(h-V(0, 0, 0), axis=1)); face = tete*lisse(0, 4, h[:, 1])*lisse(6.5, 3, h[:, 2]); coupe = lisse(.42, .10, np.abs(vide(*v.T)))*(v[:, 2] > -.1)*(n[:, 1] < .9); coupe = np.where((v[:, 0] > 3) & (v[:, 0] < 50) & (v[:, 1] < 72) & (v[:, 2] < VOUTE+1), coupe, 0)
    m = lisse(-.02, .34, fbm(v, .11, 2, 3)); fin = lisse(56, 52, v[:, 1])*lisse(11, 7, v[:, 2])*(v[:, 0] > -75); r1, a1 = ecailles(v, m, 1., 0); r2, a2 = ecailles(v, m, 2.1, 5); haut = lisse(44, 54, v[:, 2])*lisse(-66, -74, v[:, 0]); tendu = lisse(1.15, .85, np.linalg.norm((v-VENTRE-V(0, 0, 4))/R_VENTRE, axis=1))*lisse(24, 40, v[:, 2]); w = np.maximum(np.maximum(fin, tete*.75), haut); r, vif = r1*w+r2*(1-w), a1*w+a2*(1-w); r *= (1-.55*lisse(98, 108, v[:, 1]))*(1-.80*face)*(1-.50*tendu)*(1-.35*haut); vif *= (1-.75*face)*(1-.35*tendu); W2 = v+np.stack([fbm(v, .16, 3, 30+k) for k in range(3)], 1)*3; r += tendu*(1-coupe)*.42*np.exp(-(bords(W2/[12, 12, 12], 29)[0]*12/.42)**2)*lisse(-.25, .1, fbm(v, .05, 2, 9))
    front_ = face*lisse(2.8, 4., h[:, 2])*lisse(8.6, 7., h[:, 2])*lisse(5.2, 3.4, np.abs(h[:, 0])); r -= front_*.17*np.exp(-((np.mod(h[:, 2]+.22*np.sin(h[:, 0]*1.1+1)+.10*h[:, 0]*np.abs(h[:, 0])*.3, 1.35)-.67)/.17)**2)
    G = grandes(v, n); cal = 1-lisse(18.5, 15.5, np.linalg.norm(h, axis=1))*lisse(-1.5, 3, h[:, 1]); L = [tuple(q*cal for q in G)]; W = v+np.stack([fbm(v, .35, 3, 50+k) for k in range(3)], 1)*1.1
    for P, l, prof in FENTES_TETE:
        X = [p for p in (pose_tete(K, *q) for q in P) if p is not None]; d, s = proche(W, X); e = l*np.clip(1.25*np.sin(np.pi*np.clip(s*.92+.06, 0, 1))**.6, .18, 1); L.append(tuple(q*(d < 6) for q in fente(d, e, prof, 0, lisse(.25, .6, e/l))))
    g, av, br = melange(*L); nu = np.zeros(len(v))
    for (x, z), q in OS_NU: e = (h-dans_tete(pose_tete(K, x, z)))@V([1, 0, .35], [0, 1, 0], [-.35, 0, 1]).T; d = np.linalg.norm(e*[1, 1, 1.5], axis=1)/q+.55*fbm(v, .30, 3, 33); nu = np.maximum(nu, lisse(1.02, .92, d)); r -= .55*lisse(1.06, .98, d); vif = np.maximum(vif, lisse(1.35, 1.12, d)*.95)
    gorge = lisse(8.1, 7.3, h[:, 1])*lisse(2.6, 2.0, np.abs(h[:, 0]))*lisse(-8.1, -7.7, h[:, 2])*lisse(-6.3, -6.7, h[:, 2])*(h[:, 1] > 3.); dents = tete*lisse(-8.05, -7.75, h[:, 2])*lisse(-6.6, -6.8, h[:, 2])*(h[:, 1] > 7.55)*(h[:, 1] < 8.62)*(np.abs(h[:, 0]) < 1.95)*(np.abs(n@NT) > .1)
    r = (r*(1-nu)*(1-gorge)+g+replis(v, coupe)); r = r*(1-coupe)+coupe*fbm(v, .9, 3, 8)*.07; vif = np.maximum(vif, av); br = br*(1-coupe); vif, br = strates(v, n, coupe, vif, br); br = np.maximum(br, gorge*(1-dents)*lisse(8.4, 6.2, h[:, 1])*.75); br = np.maximum(br, cils(h)*.75); nu = np.maximum(nu, dents)
    return r*lisse(FOND, FOND+1.2, v[:, 2]), np.stack([nu, 0*nu, br, vif*(1-nu)], 1)


def strates(v, n, c, vif, br):
    """Chair de la carriere : lard sous la peau, muscle en lits, veines de braise au fond de la voute."""
    b = fbm(v, .22, 3, 21); lit = .5+.5*np.sin(2*np.pi*(v[:, 2]+.10*v[:, 0]+1.5*b)/1.9); x, y, z = v.T; peau = lisse(4.0, 1.2, y-contact(x)-.16*np.maximum(z-6, 0)**1.25+1.2*b); a = np.where(lit > .82, .62, .92)*(1-peau)+peau*.44; a = np.where(n[:, 2] > .7, np.maximum(a*.72+.14*b, .54), a)
    e, _ = bords((v+b[:, None]*1.4)/[4.2, 4.2, 3.0], 57); f = .8*np.exp(-(e/.10)**2)*lisse(-.02, .25, fbm(v, .10, 2, 66))*lisse(7, 12, z+2*b); tube = np.zeros(len(v))
    for u, w, r in VAISSEAUX:
        tube = np.maximum(tube, lisse(r*.72, r*.55, np.hypot(x-u, z-w))*(c > 0)*(y > front(V([u]), V([w]))[0]-.2)*(y < 76))
        yf = front(V([u]), V([w]))[0]; o = (np.abs(np.hypot(x-u, z-w)-r*.85) < r*.4) & (y > yf-1.) & (y < yf+4); a = np.where(o, .60, a); vif = np.where(o, .60, vif)
    return np.where(c > 0, vif*(1-c)+c*np.clip(a, 0, 1), vif), np.maximum(br, np.maximum(c*f*.9, tube*.7))


# --- allegement : longueur d'arete voulue, en metres
def maillon(v):
    x, y, z = v.T; h = dans_tete(v); d = np.linalg.norm(h, axis=1); e = np.full(len(v), 1.0); e = np.where(y > 98, 3.4, e); e = np.where((z > 45) & (x < -70), np.where(y < 62, 1.2, 1.7), e); e = np.where(x > 80, 1.7, e); e = np.where(z < -.3, 2.5, e)
    e = np.where((y < 56) & (z < 9) & (z > -.3) & (x > -78) & (x < 80), .37, e); e = np.where((x > 2) & (x < 51) & (y < 71) & (z < VOUTE+1), np.where(z < 10, .40, .52), e); e = np.where((d < 15.5) & (h[:, 1] > -1), .46, e); e = np.where((d < 11.5) & (h[:, 1] > 4), .36, e); e = np.where((np.abs(np.abs(h[:, 0])-3.2) < 2.4) & (np.abs(h[:, 2]+.3) < 1.6) & (h[:, 1] > 4), .26, e); e = np.where((np.abs(h[:, 0]) < 2.9) & (np.abs(h[:, 2]+7.5) < 1.7) & (h[:, 1] > 5), .28, e); 
    for u, w, r in VAISSEAUX: e = np.where((np.hypot(x-u, z-w) < r*1.5) & (np.abs(y-front(V([u]), V([w]))[0]) < 2.5), .28, e)
    return np.where((d < 15.5) & (h[:, 1] <= -1), 1.4, e)


def reduit(v, q, n, poids_):
    """Quads -> n triangles, plus serres la ou le poids est faible."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name='g'); c = np.round(poids_, 3)
    for x in np.unique(c): g.add(np.flatnonzero(c == x).tolist(), float(x), 'REPLACE')
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); m.vertex_group = 'g'; m.vertex_group_factor = 40.; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    w = np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co', w); f = np.zeros(len(e.loop_triangles)*3, 'i4'); e.loop_triangles.foreach_get('vertices', f); w, f = w.reshape(-1, 3), f.reshape(-1, 3); bpy.data.objects.remove(o); return w, dehors(w, f)


def corps(h, zone=None):
    """Sommets, triangles et genre de la peau."""
    t = time.time(); L = volumes(); lo, hi = zone or (V(-188, 40, FOND-2*h), V(125, 150, 97)); v, q = surface(L, h, lo, hi, taille); print('volumes', len(L), 'surface %.0f s' % (time.time()-t))
    f = dehors(v, np.r_[q[:, :3], q[:, [0, 2, 3]]]); n = normales(v, f); K = BVHTree.FromPolygons(v[::1].tolist(), q.tolist()); r, C = croute(v, n, K); p = v+n*r[:, None]; print('peau %.0f s' % (time.time()-t))
    l = maillon(p); w, f = reduit(p, q, TRIANGLES if zone is None else 90000, 1-.24/np.maximum(l, .245)); A = KDTree(len(p))
    for i, x in enumerate(p): A.insert(x, i)
    A.balance(); i = np.array([A.find(x)[1] for x in w]); print('allege %.0f s' % (time.time()-t)); return w, f, C[i]



# --- pieces rapportees
class Colle:
    """Pieces posees sur la peau : cuir decolle, lambeaux, racines, blocs, linceuls (second emplacement)."""
    def __init__(k, v, f): k.A = BVHTree.FromPolygons(v.tolist(), f.tolist()); k.v, k.f, k.c, k.uv, k.m, k.n, k.peaux, k.compte = [], [], [], [], [], 0, [], {}
    def poids(k, p): return None
    def touche(k, p, n, recul=4.): a, b, *_ = k.A.ray_cast(Vector(p+n*recul), Vector(-n), recul*2); return (None, None) if a is None else (np.array(a), np.array(b))
    def ajoute(k, v, f, c, w=None, noir=None, uv=None): k.v.append(v); k.f.append(f+k.n); k.c.append(np.broadcast_to(c, (len(v), 4))); k.uv.append(uv); k.m.append(np.full(len(f), int(uv is not None))); k.n += len(v)
    def note(k, nom): k.compte[nom] = sum(map(len, k.f))-sum(k.compte.values())


def semis(K, v, f, n, taille_, choix, rng, grille, libre=1.25):
    """Plaques de cuir carbonise decollees par le bas, tirees au sort selon l'aire et `choix`."""
    t = v[f]; g = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = np.linalg.norm(g, axis=1)+1e-9; c = t.mean(1); k = a*choix(c, g/a[:, None]); pris, m = [], 0
    for i in rng.choice(len(f), min(n*12, int((k > 0).sum())), p=k/k.sum(), replace=False):
        if m >= n: break
        l = rng.uniform(*taille_); nn = g[i]/a[i]; bas = unit(-Z+rng.normal(0, .45, 3))
        if any(np.linalg.norm(c[i]-q) < (l+r)*.5 for q, r in pris): continue
        r = plaque(K, c[i], nn, bas, (l*rng.uniform(.6, .95), l), rng, *grille)
        if r is not None and np.linalg.norm(r[0]-c[i], axis=1).max() < l*1.35: K.ajoute(*r); pris.append((c[i], l)); m += 1
    return m


def hors_carriere(c): return ~((c[:, 0] > 2) & (c[:, 0] < 51) & (c[:, 1] < 74) & (c[:, 2] < VOUTE+2))


def cuirs(K, v, f, rng):
    h = lambda c: dans_tete(c); tete = lambda c, n: (np.linalg.norm(h(c), axis=1) < 14)*np.where((h(c)[:, 1] > 3) & (h(c)[:, 2] < 3.5) & (np.abs(h(c)[:, 0]) < 5.2), 0, 1.)*(n@NT > -.3)
    corps_ = lambda c, n: hors_carriere(c)*(c[:, 1] < 92)*(c[:, 0] > -120)*(c[:, 0] < 92)*(c[:, 2] > 5)*(np.linalg.norm(h(c), axis=1) > 14); pied = lambda c, n: hors_carriere(c)*(c[:, 1] < 54)*(c[:, 2] > .4)*(c[:, 2] < 6)*(c[:, 0] > -74)*(c[:, 0] < 80)
    print('cuirs', semis(K, v, f, 26, (2.0, 4.2), tete, rng, (6, 7)), semis(K, v, f, 60, (2.6, 6.0), corps_, rng, (5, 6)), semis(K, v, f, 48, (.7, 1.7), pied, rng, (4, 5)))


def pendants(K, rng):
    """Lambeaux epais : machoire, oreille, bras, levre de la carriere, replis du flanc."""
    a, b = CARRIERE['x']; L = [(T(-6.6, .5, -5.4), -Z+NT, 7, 3.4), (T(5.6, 2.5, -6.6), -Z+NT*.6, 5, 3.0), (T(7.4, -.6, -3.2), NT-Z*.4, 5.5, 2.8), (T(6.9, 3.2, 1.2), NT, 4, 2.4)]
    L += [(V(x, 46, z), V(0, -1, -.15), l, w) for x, z, l, w in ((8.5, 17.5, 4.2, 2.6), (14, 22.4, 5.6, 3.2), (21, 24.2, 4.4, 2.8), (29, 24.4, 6.2, 3.4), (36.5, 23.4, 4.0, 2.4), (43.5, 19.6, 5.2, 3.0), (-14, 17, 4.5, 2.6), (-31, 21, 5.2, 3.0), (-52, 25, 4.2, 2.4), (59, 13, 3.0, 2.2), (68, 15, 3.6, 2.4))]
    for P, ts in ((BRAS['sud'], (.25, .7)), (BRAS['nord'], (.3, .8))):
        for i in (0, 1): L += [(P[i]+(P[i+1]-P[i])*t, V(.4, -1, -.2), 5.5+2*(t > .5), 2.8) for t in ts]
    n = 0
    for p, d, l, w in L:
        d = unit(d); q, m = K.touche(p, d, 14.)
        if q is None: continue
        x = unit(np.cross(d, Z)); K.H = dict(P=[[q-d*2-x, q-d*2+x]], R=[[np.stack([np.cross(x, d), x, d], 1)]]); lambeau(K, 0, 0, .5, 0., l, w, rng, False); n += 1
    print('lambeaux', n)


def racines(K, rng):
    """Racines blanches des champs d'au-dessus, qui remontent dans les plis du flanc et du cou."""
    n = 0
    for x in np.r_[rng.uniform(-74, 4, 20), rng.uniform(49, 80, 9), rng.uniform(-172, -84, 12)]:
        q, m = K.touche(V(x, contact(x)-2, rng.uniform(.1, .8)), V(0, -1, 0), 14.)
        if q is not None: racine(K, q, unit(m), rng.uniform(5, 11), rng.uniform(.13, .34), rng, 1.); n += 1
    print('racines', n)


def bloc(K, c, d, a, rng):
    """Bloc de chair debite, aretes abattues et tranches a la main."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); bmesh.ops.scale(bm, vec=d, verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.09*min(d), segments=1, affect='EDGES'); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .5], cuts=2, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=bm.faces)
    v = np.array([x.co[:] for x in bm.verts]); f = np.array([[x.index for x in y.verts] for y in bm.faces]); bm.free(); g = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); w = v@g.T+c; w += np.stack([bruit(w, 1.4, s) for s in (1, 2, 3)], 1)*.07; K.ajoute(w, dehors(w, f), np.c_[np.zeros((len(w), 3)), np.where(v[:, 2] > .3*d[2], .5, .9)])


def debites(K, rng):
    """Blocs poses sur les girons et au pied de la carriere."""
    for x, n, e in ((9.5, 0, 1.3), (30.5, 0, 1.6), (45, 0, .9), (19.5, 1, 1.5), (40, 1, 1.2), (12, 2, 1.4), (28, 2, 1.7), (22, 3, 2.2), (37, 3, 1.8)):
        d = V(rng.uniform(1.5, 2.5), rng.uniform(1.0, 1.4), rng.uniform(.8, 1.15)); y = float(front(V([x]), V([n*3-.1 if n else .1]))[0]); bloc(K, V(x, (y+e) if n else y-e-.6, n*3+d[2]*.5-.03), d, rng.uniform(-.35, .35), rng)


PROFIL = V([0, .02, .03], [.05, .085, .11], [.12, .10, .125], [.165, .07, .085], [.20, .12, .10], [.25, .225, .125], [.36, .215, .125], [.46, .175, .11], [.54, .185, .12], [.68, .135, .10], [.76, .115, .085], [.90, .075, .065], [.955, .072, .11], [1, .03, .06])   # abscisse, demi-largeur, demi-epaisseur


def linceul(K, o, d, haut, l, rng, m=10):
    """Mort cousu dans son drap : profil de corps, liens serres au cou, aux coudes et aux chevilles, plis obliques."""
    d = unit(d); x = unit(np.cross(d, haut)); y = np.cross(x, d); s = np.linspace(0, 1, 22); w, e = np.interp(s, PROFIL[:, 0], PROFIL[:, 1]), np.interp(s, PROFIL[:, 0], PROFIL[:, 2]); a = np.arange(m)*2*np.pi/m; ph = rng.uniform(0, 6)
    lien = sum(np.exp(-((s-q)/.018)**2) for q in (.165, .90)); G = o+d*(s[:, None, None]*l); r = 1+.10*np.abs(np.sin(1.5*a[None]+s[:, None]*9+ph))*(1-.6*lien[:, None])-.07*lien[:, None]+rng.normal(0, .015, (22, m)); flex = .05*np.sin(s*np.pi*1.3+ph)
    v = G+(x*(np.cos(a)*r)[..., None]*w[:, None, None]+y*(np.sin(a)*r)[..., None]*e[:, None, None])*l/1.7*1.25+x*flex[:, None, None]; v = v.reshape(-1, 3); f = np.array([t for i in range(21) for j in range(m) for b in [(j+1) % m] for t in ((i*m+j, i*m+b, (i+1)*m+b), (i*m+j, (i+1)*m+b, (i+1)*m+j))]+[(0, j+1, j) for j in range(1, m-1)]+[(21*m, 21*m+j, 21*m+j+1) for j in range(1, m-1)])
    tour = np.cumsum(np.r_[0, np.hypot(np.diff(np.cos(a))*.2, np.diff(np.sin(a))*.11)])*l/1.7; uv = np.stack([np.tile(tour, 22), np.repeat(s*l, m)], 1)+rng.uniform(0, 3, 2); K.ajoute(v, dehors(v, f), np.zeros(4), uv=uv)


def linceuls(K, rng):
    """Rangs de morts repris par la chair au ras du sol, tasses sous la Fosse."""
    X = np.r_[rng.uniform(-58, 3, 20), rng.normal(-38, 6, 9), rng.uniform(50, 56, 3), rng.uniform(69, 80, 5)]; n = 0
    for x in X:
        z = rng.choice([.12, .14, .5, .95, 1.6, 2.3], p=[.3, .2, .2, .15, .1, .05]); q, m = K.touche(V(x, contact(x)-3, z), V(0, -1, 0), 12.)
        if q is None: continue
        m = unit(m*V(1, 1, .3)); long_ = rng.random() < .85; t = unit(np.cross(m, Z)); d = t*rng.choice([-1, 1])+Z*rng.normal(0, .10)*(z > .3) if long_ else unit(m*rng.choice([-1, 1])+t*rng.normal(0, .5)+Z*(rng.normal(-.1, .15) if z > .3 else 0)); l = rng.uniform(1.45, 1.8)*(1 if rng.random() > .15 else .62)
        o = q+m*(.13 if long_ else 0)-d*l*(.5 if long_ else rng.uniform(.2, .45)); linceul(K, o, d, Z if long_ else m*.2+Z, l, rng); n += 1
    print('linceuls', n)


def pieces(v, f):
    K = Colle(v, f); rng = np.random.default_rng(12)
    for nom, g in (('cuirs', lambda: cuirs(K, v, f, rng)), ('lambeaux', lambda: pendants(K, rng)), ('racines', lambda: racines(K, rng)), ('blocs', lambda: debites(K, rng)), ('linceuls', lambda: linceuls(K, rng))): g(); K.note(nom)
    print('PIECES triangles', K.compte); return K


def ciel(v, n, A, portee=26., rayons=20):
    """Part de ciel libre, rayons repartis sur l'hemisphere de la normale."""
    D = np.random.default_rng(1).normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; T_ = [(Vector(d), Vector(-d)) for d in D]; S = n@D.T > 0; R = np.zeros(len(v)); P = v+n*.12
    for i, p in enumerate(P.tolist()): R[i] = sum(A.ray_cast(p, a if s else b, portee)[0] is None for (a, b), s in zip(T_, S[i]))
    return R/rayons


# --- sorties
HOMME = 1.9                                    # le contact tient compte de ce qui depasse jusqu'a cette hauteur


def ligne_sol(v, f):
    """Point le plus au sud de la chair entre le sol et la tete d'un homme, tous les 2 m."""
    t = v[f]; k = (t[..., 2].max(1) > .05) & (t[..., 2].min(1) < HOMME) & (t[..., 1].min(1) < 90); t = t[k]; b = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [.5, 0, .5], [0, .5, .5], [1/3]*3]); p = np.einsum('kj,ijd->kid', b, t).reshape(-1, 3); p = p[(p[:, 2] > 0) & (p[:, 2] < HOMME)]; R = []
    for x in range(-184, 126, 2):
        m = np.abs(p[:, 0]-x) < 1.0
        if m.any(): R.append([x, round(float(p[m, 1].min()), 2)])
    return R


def exporte(v, f, c, ao, uv, m, chemin):
    """Un maillage, deux emplacements : chair puis etoffe."""
    me = bpy.data.meshes.new('Corps'); me.from_pydata(v.tolist(), [], f.tolist()); [me.materials.append(bpy.data.materials.new(x)) for x in ('chair', 'etoffe')]; me.polygons.foreach_set('material_index', m.astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.update(); x = np.zeros(len(v)*3); me.vertices.foreach_get('normal', x)
    k = np.abs(x.reshape(-1, 3))**4+1e-6; k /= k.sum(1)[:, None]; li = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li)
    for u, U in (('repos', uv), ('hauteur', np.stack([v[:, 2], ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=u).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', np.clip(c, 0, 1)[li].astype(np.float32).ravel()); ob = bpy.data.objects.new('Corps', me); bpy.context.scene.collection.objects.link(ob); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True, object_types={'MESH'}, bake_anim=False, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


def controle(v, f, C):
    """Longueurs d'arete mesurees et cotes de la fiche."""
    t = v[f]; a = np.sqrt(np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2*4/np.sqrt(3)); c = t.mean(1); h = dans_tete(c); ZONES = dict(visage=(np.linalg.norm(h, axis=1) < 12) & (h[:, 1] > 4), flanc=(c[:, 1] > 44) & (c[:, 1] < 52) & (c[:, 2] < 8) & (c[:, 2] > 0) & (c[:, 0] > -62) & (c[:, 0] < 70), carriere=~hors_carriere(c) & (c[:, 2] > 0), ventre=(c[:, 0] > -30) & (c[:, 0] < 60) & (c[:, 1] < 95) & (c[:, 2] > 12) & hors_carriere(c), nord=c[:, 1] > 100)
    for n, m in ZONES.items(): print('CONTROLE', n, m.sum(), 'triangles, arete moyenne %.2f m' % np.sqrt((a[m]**2).mean()))
    m = v[(v[:, 0] > -30) & (v[:, 0] < 58)]; print('CONTROLE sommet du ventre', m[m[:, 2].argmax()].round(1), 'menton', T(0, 8, -11).round(1), 'crane', T(0, 0, 11).round(1), 'part a vif %.2f braise %.3f os %.3f' % tuple((C[:, i] > q).mean() for i, q in ((3, .45), (2, .3), (0, .5))))


def assemble(v, f, C, dossier):
    t = time.time(); K = pieces(v, f); n0, f0 = len(v), len(f); w, g, c = np.concatenate([v]+K.v), np.concatenate([f]+[x+n0 for x in K.f]), np.concatenate([C]+K.c); uv = np.concatenate([v[:, :2]]+[x if u is None else u for x, u in zip([y[:, :2] for y in K.v], K.uv)]); m = np.concatenate([np.zeros(f0, int)]+K.m)
    q = 300.; A = BVHTree.FromPolygons(w.tolist()+[(-q, -q, -.02), (q, -q, -.02), (q, q, -.02), (-q, q, -.02)], g.tolist()+[(len(w), len(w)+1, len(w)+2), (len(w), len(w)+2, len(w)+3)]); ao = ciel(w, normales(w, g), A); print('assemble %.0f s' % (time.time()-t))
    controle(v, f, C); S = ligne_sol(v, f); json.dump(dict(contact=S, carriere=dict(x=CARRIERE['x'], gradins=[dict(z=3*i, y=round(CARRIERE['pied']-3+CARRIERE['marche']*i, 2)) for i in range(4)])), open(f'{dossier}/flanc.json', 'w')); print('SOL', [p for p in S if -62 <= p[0] <= 72][::4])
    exporte(w, g, c, ao, uv, m, f'{dossier}/Corps.fbx'); return w, g, c, ao, uv, m


def main():
    quoi, dossier, *r = sys.argv[sys.argv.index('--')+1:]; h = float(r[0]) if r else .25; bpy.ops.wm.read_factory_settings(use_empty=True)
    zone = (CT-V(34, 32, 27), CT+V(40, 32, 30)) if quoi == 'tete' else None; v, f, C = corps(h, zone); print('PEAU triangles', len(f), 'boite', v.min(0).round(1), v.max(0).round(1)); ao, uv, m = np.ones(len(v)), v[:, :2], np.zeros(len(f), int)
    if quoi == 'corps' and len(r) < 2: v, f, C, ao, uv, m = assemble(v, f, C, dossier); print('BILAN triangles', len(f), 'sommets', len(v))
    np.savez(f'{dossier}/{quoi}.npz', v=v, t=f, c=C, ao=ao, uv=uv, m=m)


if __name__ == '__main__': main()
