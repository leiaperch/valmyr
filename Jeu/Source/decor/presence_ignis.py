"""L'Ignis, coeur d'Uzhrael, chambre du Mechanarium : blender -b -P presence_ignis.py -- <dossier> [pas]
Repere du coeur : -y devant (face sternale), +x son cote gauche, z haut, metres, origine au centre ; 8 m, z de -4 a 4.
Ecrit Ignis.fbx (squelette, clip Bat) et coeur.npz (repos et contraction, pour les verifications de la machine).
Couleur genre : r tendon et bord de coupe, g .42 graisse, b lueur interieure, a chair a vif."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from forme import _hash, bruit, fbm, lisse, rot, vers
from uzhrael_corps import champ
from ignis_machine import CROCS, VAISSEAUX

V = lambda *a: np.array(a, float)
unit = lambda d: d/np.linalg.norm(d)
IPS, IMAGES = 30, 78
TRI_CORPS, PAS_BRUT = 47000, .075
SOMMET, POINTE = V(.0, .1, 1.0), V(1.35, -1.0, -3.35)      # grand axe des ventricules
AXE = unit(POINTE-SOMMET); LONG = np.linalg.norm(POINTE-SOMMET)
PAROI = .17                                                # epaisseur des arteres coupees
GRAINE = 31
HORS_VASE = 6.                                             # hauteur de repos ajoutee : sous 1,1 m, Demon.shader depose de la vase


# --- courbes
def catmull(P, n):
    """Courbe lisse par les points P, n points."""
    P = np.asarray(P, float); Q = np.r_[[2*P[0]-P[1]], P, [2*P[-1]-P[-2]]]; t = np.linspace(0, len(P)-1-1e-9, n); i = t.astype(int); u = (t-i)[:, None]
    a, b, c, d = Q[i], Q[i+1], Q[i+2], Q[i+3]
    return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)


class Peau:
    """Surface de reference : projection de points et de courbes."""
    def __init__(self, v, f): self.A = BVHTree.FromPolygons(v.tolist(), f.tolist())
    def pose(self, P):
        R = [self.A.find_nearest(Vector(p))[:2] for p in np.atleast_2d(P)]; return np.array([a for a, _ in R]), np.array([b for _, b in R])
    def trace(self, P, n, onde=0., s=0):
        C = catmull(P, n); C = C+np.stack([bruit(C, 1.6, s+k)+.5*bruit(C, 4., s+5+k) for k in range(3)], 1)*onde; return self.pose(C)


# --- masses en champ de distance
def masses():
    L = []
    def c(a, b, ra, rb, k): L.append(('c', V(*a), V(*b), ra, rb, k, 1))
    def e(o, r, k, R=None): L.append(('e', V(*o), V(*r), np.eye(3) if R is None else R, 0, k, 1))
    B = vers(-AXE)
    # ventricule gauche, puis droit enroule devant lui
    c((.62, .35, .1), (1.32, -.88, -3.25), 1.80, .66, .5); e((1.12, .12, -.95), (1.42, 1.52, 2.05), .4, B)
    c((-.72, -.72, -.15), (.72, -1.12, -2.72), 1.36, .60, .26); e((-.42, -1.02, -.80), (1.42, 1.08, 1.55), .30, B); c((-1.72, -.18, -.45), (.45, -.62, -2.85), .80, .50, .38)
    c((-.35, -1.22, .3), (.34, -1.16, 1.5), .98, .70, .35)
    # oreillettes et leurs auricules
    e((-1.86, .38, 1.02), (1.10, 1.32, 1.46), .20); c((-1.72, -.70, 1.55), (-1.05, -1.30, 1.92), .60, .46, .18); c((-1.05, -1.30, 1.92), (-.58, -1.55, 1.95), .46, .24, .14)
    e((.55, 1.52, 1.18), (1.85, .98, 1.12), .20); c((1.95, .72, 1.50), (1.98, -.20, 1.38), .58, .48, .18); c((1.98, -.20, 1.38), (1.72, -.86, 1.02), .48, .24, .14)
    return L


def vaisseaux():
    """Tubes pleins, levres ourlees, puis percements."""
    P, M = [], []
    for nom, (C, r0, r1, fond) in VAISSEAUX.items():
        C = catmull(C, 14); r = np.linspace(r0, r1, 14)
        for i in range(13): P.append(('c', C[i], C[i+1], r[i], r[i+1], .22 if i < 3 else .05, 1))
        d = unit(C[-1]-C[-2]); R = vers(d); a = np.linspace(0, 2*np.pi, 13); ep = min(PAROI, r1*.36); g = r1-ep*.55; W = C[-1]+(np.cos(a)[:, None]*R[:, 0]+np.sin(a)[:, None]*R[:, 1])*g+d*(r1*.72+.10*np.sin(a*2+len(nom))[:, None]*r1)
        for i in range(12): P.append(('c', W[i], W[i+1], ep*(.72+.16*np.sin(i*2.3)), ep*(.72+.16*np.sin(i*2.3+2.3)), .06, 1))
        k = np.searchsorted(-np.linalg.norm(C-C[-1], axis=1), -fond); Q = np.r_[C[k:], [C[-1]+d*r1*2]]; q = np.r_[r[k:], r1]-ep
        for i in range(len(Q)-1): M.append(('c', Q[i], Q[i+1], q[i]*(.55 if i == 0 else 1), q[i+1], .05, -1))
    return P, M


def tentes():
    """Chair tiree vers le haut autour des crocs de suspension."""
    return [('c', V(*p)-V(0, 0, .55), V(*p)+V(0, 0, .02), .46, .17, .42, 1) for p in CROCS]


CORONAIRES = [  # points voisins de la surface, rayons
    ([(-.55, -1.4, 1.1), (-1.5, -1.2, .48), (-2.35, -.35, .05), (-2.25, .6, -.2), (-1.1, 1.6, -.2)], .165, .10),
    ([(-2.25, -.5, -.2), (-1.55, -1.5, -1.2), (-.3, -1.9, -2.2), (.6, -1.7, -3.)], .105, .05),
    ([(-1.6, -1.3, .3), (-.95, -2., -.5), (-.5, -2.1, -1.3)], .075, .035),
    ([(1.0, -1.3, 1.15), (.92, -1.8, .2), (1.0, -1.85, -1.1), (1.28, -1.65, -2.5), (1.65, -1., -3.7)], .16, .06),
    ([(.95, -1.8, -.1), (1.8, -1.2, -.8), (2.45, -.2, -1.6), (2.2, .5, -2.2)], .10, .04),
    ([(1.05, -1.8, -1.3), (1.75, -1.3, -1.9), (2.15, -.5, -2.7)], .08, .035),
    ([(.95, -1.85, -.7), (.2, -2.1, -1.3), (-.1, -2.0, -2.0)], .07, .03),
    ([(1.05, -1.25, 1.1), (2.0, -.5, .72), (2.45, .6, .5), (1.5, 1.95, .2)], .14, .09),
    ([(2.3, .1, .6), (2.6, 0., -.6), (2.2, -.2, -2.1)], .095, .04),
    ([(0., 1.9, 0.), (.6, 1.6, -1.5), (1.2, .4, -3.1)], .11, .05)]
SILLONS = [CORONAIRES[0][0], CORONAIRES[3][0], CORONAIRES[7][0], CORONAIRES[9][0]]
SUTURES = [  # grandes ouvertures refermees a l'agrafe
    ([(-2.0, -1.2, -.35), (-1.0, -2.0, -.35), (-.1, -2.2, -.95), (.45, -2.0, -1.9)], .36), ([(1.75, -1.4, .15), (1.95, -1.1, -1.1), (1.75, -1.2, -2.35)], .34),
    ([(-2.5, -.6, 1.7), (-2.75, -.1, 1.0), (-2.7, .3, .3)], .34), ([(-.75, -2.0, .95), (.0, -2.1, .75), (.6, -1.9, .95)], .30)]
FOUDRE = [((.35, -2.2, .35), (.25, -.35, -1.), 4.6), ((.35, -2.2, .35), (-1., -.1, -.55), 3.6), ((.35, -2.2, .35), (.9, .1, -.75), 3.8), ((2.4, .2, 1.2), (.1, 0, -1.), 3.2), ((-2.7, .3, 1.5), (0, .2, -1.), 2.6), ((.5, 2.3, 1.0), (.1, 0, -1.), 3.6)]


def principal(q, n):
    """Garde le plus gros morceau ferme : faces reliees par leurs sommets."""
    e = np.arange(n)
    while True:
        m = e[q].min(1); g = e.copy(); np.minimum.at(g, q.ravel(), np.repeat(m, q.shape[1])); g = g[g]
        if (g == e).all(): break
        e = g
    c = np.bincount(e[q[:, 0]]).argmax(); return q[e[q[:, 0]] == c]


def maille(L, h):
    import openvdb
    D, lo = champ(L, h, V(-3.6, -3.0, -4.4), V(3.6, 3.4, 4.6)); g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = g.convertToQuads(0.)
    q = principal(q.astype(np.int64), len(v)); u, q = np.unique(q, return_inverse=True); v = v[u]*h+lo; q = q.reshape(-1, 4); f = np.r_[q[:, :3], q[:, [0, 2, 3]]]; t = v[f]
    return v, q if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else q[:, ::-1]


tri = lambda q: np.r_[q[:, :3], q[:, [0, 2, 3]]]


def normales(v, f):
    g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); n = np.stack([sum(np.bincount(f[:, i], g[:, k], len(v)) for i in range(3)) for k in range(3)], 1); return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


# --- foudre : arbre ramifie qui marche sur la peau
def foudre(S, rng):
    """Echantillons (position, demi-largeur) des sillons laisses par l'eclair."""
    R = []
    def branche(p, d, l, w, rang):
        n = 0
        while n < l:
            q, nm = S.pose(p); nm = nm[0]; d = d+rng.normal(0, .42, 3); d = unit(d-nm*(d@nm)); p2 = q[0]+d*.10; k = 1-n/l; R.extend((q[0]+d*.10*u, w*(.35+.65*k)) for u in (0, .33, .66)); n += .10; p = p2
            if rang < 3 and rng.random() < (.17, .12, .07)[rang]: s = rng.choice([-1, 1]); branche(p, rot(nm, s*rng.uniform(.5, 1.1))@d, (l-n)*rng.uniform(.35, .75), w*.62, rang+1)
    for p, d, l in FOUDRE: branche(V(*p), unit(V(*d)), l, .105, 0)
    return np.array([a for a, _ in R]), np.array([b for _, b in R])


def proche(v, P):
    """Distance de chaque sommet au nuage P et indice."""
    K = KDTree(len(P)); [K.insert(p, i) for i, p in enumerate(P)]; K.balance(); r = [K.find(x)[1:] for x in v]; return np.array([b for _, b in r]), np.array([a for a, _ in r])


def cellules(p, s):
    """Voronoi 3D : ecart entre les deux germes les plus proches."""
    i = np.floor(p).astype(np.int64); d1 = np.full(len(p), 9.); d2 = d1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                j = i+[a, b, c]; g = np.stack([_hash(j[:, 0], j[:, 1], j[:, 2], s+k) for k in range(3)], 1); d = np.linalg.norm(j+.15+.7*g-p, axis=1); d2 = np.minimum(np.maximum(d1, d), d2); d1 = np.minimum(d1, d)
    return d2-d1


crete = lambda p, f, s: 1-np.abs(bruit(p, f, s))*2


def tordu(v):
    """Espace detordu autour du grand axe : un bruit etire y devient une fibre en helice."""
    d = v-SOMMET; t = d@AXE; r = d-t[:, None]*AXE; a = (.62*t)[:, None]; w = np.cross(AXE, r); return r*np.cos(a)+w*np.sin(a)+(t*.13)[:, None]*AXE, t


def relief(v, n, C):
    """Deplacement le long de la normale, couleur genre et noirci ; C : nuages de points des lignes."""
    q, t = tordu(v); bas = lisse(.0, .9, t); haut = 1-bas
    d_vx, _ = proche(v, C['vaisseaux']); vx = lisse(.95, .60, d_vx)*haut; muscle = bas*(1-.9*vx)
    f = crete(q, 1.5, 3)*.060+crete(q, 3.3, 4)*.036+crete(q, 7., 5)*.017
    ride = crete(v+fbm(v, .9, 2, 8)[:, None]*.35, 1.7, 6)*.055+crete(v, 3.9, 7)*.028; anneau = .012*np.sin(C['long'](v)*23)
    d_s, _ = proche(v, C['sillons']); d_c, _ = proche(v, C['coronaires']); gras = np.maximum(lisse(.52, .16, d_s+.22*fbm(v, 1.7, 3, 14)), lisse(.40, .20, d_c+.20*fbm(v, 2.3, 3, 15)))*(1-vx); art = lisse(.19, .13, d_c); bosse = cellules(v*4.2, 11)
    d_e, i_e = proche(v, C['foudre']); w = C['largeur'][i_e]*(1+.45*bruit(v, 3.1, 19)); fente = np.exp(-(d_e/np.maximum(w, .02))**2); ourle = np.exp(-((d_e-w*2.1)/(w*.9+.01))**2)
    d_p, _ = proche(v, C['sutures']); couture = np.exp(-(d_p/.075)**2); levre = np.exp(-((d_p-.17)/.085)**2)
    brule = lisse(.50, .08, d_e+.30*fbm(v, 1.5, 3, 23)); craq = np.exp(-(cellules((v+fbm(v, 1.2, 2, 31)[:, None]*.2)*3.4, 17)/.075)**2)*brule
    calme = 1-.75*np.maximum(fente, couture); h = (f*muscle+ride*haut*(1-vx)+anneau*vx+fbm(v, 1.2, 3, 9)*.05+gras*(1-art)*(.045+.075*np.sqrt(np.clip(bosse, 0, 1))))*calme
    h += -.20*fente+.055*ourle-.15*couture+.075*levre-.055*craq
    lum = np.clip(np.maximum.reduce([fente*1.25*lisse(.022, .06, w), craq*.42*lisse(.45, .1, d_e), couture*.55]), 0, 1); dans = C['dedans'](v); lum = np.maximum(lum, dans*np.clip(.55+.8*fbm(v, 1.9, 3, 27), .15, 1))
    vif = np.clip(.62+.38*fbm(v, .8, 3, 41)+.35*levre+.3*ourle, 0, 1)*(1-.65*brule)*(1-.55*vx); vif = np.maximum(vif*(1-.42*art), dans)
    G = np.stack([np.clip(C['levres'](v)*.55+couture*0, 0, 1), .42*(gras*(1-brule)*(1-art) > .5), lum, vif], 1); return h*(1-.8*dans), np.clip(G, 0, 1), 1-.80*brule*(1-lum)


# --- squelette et poids : les segments portent la matiere, 'racine' tient les arteres raccordees
def P_(t, *d): return SOMMET+AXE*LONG*t+V(*(d or (0, 0, 0)))


OS = {'racine': (None, V(0, .3, 2.2), V(0, .3, 3.2)), 'aorte': ('racine', V(-.35, -.25, 1.6), V(-.5, -.3, 2.7)), 'conus': ('racine', V(-.1, -1.2, .6), V(.45, -1.15, 1.8)), 'oreilletteD': ('racine', V(-1.5, .35, .2), V(-2.0, .4, 1.9)), 'oreilletteG': ('racine', V(.9, 1.0, .5), V(.6, 1.8, 1.9)),
      'haut': ('racine', P_(.12), P_(.40)), 'milieu': ('racine', P_(.40), P_(.70)), 'pointe': ('racine', P_(.70), P_(1.))}


def segments():
    """Os -> liste de (a, b, rayon) ; plusieurs segments par os."""
    S = {o: [] for o in OS}; fin = {k: catmull(C, 14) for k, (C, *_) in VAISSEAUX.items()}
    for k, C in fin.items(): S['racine'].append((C[-3 if k == 'pulmonaire' else -7], C[-1], .55))
    for p in CROCS: S['racine'].append((V(*p)-V(0, 0, .2), V(*p)+V(0, 0, .2), .3))
    A = fin['aorte']; S['aorte'] += [(A[1], A[4], .62), (A[4], A[6], .6)]; S['conus'] += [(V(-.1, -1.2, .7), fin['pulmonaire'][5], .75)]
    S['oreilletteD'] += [(V(-1.8, .35, .4), V(-1.9, .4, 1.6), 1.05), (V(-1.7, -.7, 1.55), V(-.7, -1.5, 1.95), .5)]; S['oreilletteG'] += [(V(-.5, 1.5, 1.1), V(1.6, 1.5, 1.2), 1.0), (V(1.95, .6, 1.5), V(1.75, -.8, 1.1), .48)]
    S['haut'] += [(P_(.10, .3), P_(.34, .1), 1.75), (V(-.9, -.8, -.1), V(-.6, -.95, -.8), 1.35)]; S['milieu'] += [(P_(.42), P_(.66), 1.55), (V(-.2, -1., -1.4), V(.2, -1.1, -2.), 1.0)]; S['pointe'] += [(P_(.76), P_(1.), .85)]
    return S


def poids(v, S, flou=.42):
    W = []
    for o in OS:
        d = np.full(len(v), 9.)
        for a, b, r in S[o]: e = b-a; t = np.clip((v-a)@e/(e@e), 0, 1); d = np.minimum(d, np.maximum(np.linalg.norm(v-a-t[:, None]*e, axis=1)-r, 0))
        W.append(np.exp(-(d/flou)**2)*(1.6 if o == 'racine' else 1)+1e-7/(1+d))
    W = np.array(W).T; k = np.sort(W, 1)[:, -4][:, None]; W = np.where(W >= k, W, 0); W /= W.sum(1)[:, None]; W[W < .02] = 0; return W/W.sum(1)[:, None]


# --- mouvement
def courbe(t, cles):
    """Hermite monotone periodique sur 2,6 s."""
    T, Y = np.array(cles, float).T; D = IMAGES/IPS; T, Y = np.r_[T[-1]-D, T, T[0]+D], np.r_[Y[-1], Y, Y[0]]; h = np.diff(T); d = np.diff(Y)/h; m = np.zeros(len(Y)); a, b = d[:-1], d[1:]; ok = a*b > 0; m[1:-1] = np.where(ok, 2*a*b/np.where(ok, a+b, 1), 0)
    t = t % D; i = min(np.searchsorted(T, t, 'right')-1, len(T)-2); u = (t-T[i])/h[i]; return (2*u**3-3*u*u+1)*Y[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*Y[i+1]+(u**3-u*u)*h[i]*m[i+1]


def bat(t):
    """Os -> (torsion en degres autour de son axe, echelle radiale, echelle en long, glissement)."""
    A = courbe(t, ((.10, 0), (.40, 1), (.55, .85), (1.15, 0)))                       # oreillettes
    R = courbe(t, ((.10, 0), (.42, -.22), (.80, 1), (.98, .94), (1.55, .30), (2.35, 0)))  # ventricules : ils s'emplissent, serrent, se relachent
    T = courbe(t, ((.42, 0), (.88, 1), (1.05, .92), (1.50, .18), (1.75, -.06), (2.30, 0))); E = courbe(t, ((.50, 0), (.90, 1), (1.30, .45), (2.10, 0)))
    m = -AXE; return dict(racine=(0, 1, 1, 0*m), aorte=(0, 1+.055*E, 1+.01*E, 0*m), conus=(0, 1+.05*E-.03*A, 1, m*0), oreilletteD=(-2*A, 1-.085*A+.02*R, 1-.07*A, V(.10, 0, -.10)*A), oreilletteG=(2*A, 1-.08*A+.02*R, 1-.05*A, V(0, -.08, -.10)*A),
                          haut=(-3.5*T, 1-.078*R, 1-.03*R, m*0), milieu=(4*T, 1-.108*R, 1-.05*R, m*.12*R), pointe=(12*T, 1-.09*R, 1-.06*R, m*.30*R))


def pose(o, k):
    """Matrice de deformation de l'os o dans le repere de l'armature."""
    a, r, l, g = k; _, p, q = OS[o]; d = unit(q-p); S = np.eye(3)*r+(l-r)*np.outer(d, d); M = np.eye(4); M[:3, :3] = rot(d, np.radians(a))@S; M[:3, 3] = p-M[:3, :3]@p+g; return M


def deforme(v, W, t):
    B = bat(t); H = np.c_[v, np.ones(len(v))]; return sum(W[:, [i]]*(H@pose(o, B[o]).T)[:, :3] for i, o in enumerate(OS))


# --- pieces rapportees
class Pieces:
    def __init__(self): self.v, self.f, self.g, self.p, self.m, self.uv, self.n = [], [], [], [], [], [], 0
    def ajoute(self, v, f, g, ancre, fer=False, uv=None):
        """ancre : point de la peau dont la piece prend les poids."""
        self.v.append(v); self.f.append(np.asarray(f)+self.n); self.g.append(np.broadcast_to(np.asarray(g, float), (len(v), 4))); self.p.append(np.broadcast_to(ancre, v.shape)); self.m.append(np.full(len(f), fer)); self.uv.append(v[:, :2] if uv is None else uv); self.n += len(v)


def tube(C, r, k, haut=None):
    """Barre ronde balayee par transport parallele, bouts fermes ; sommets, triangles, uv."""
    n = len(C); t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; x = np.cross(t[0], haut if haut is not None else (V(1, 0, 0) if abs(t[0][0]) < .9 else V(0, 1, 0))); r = np.broadcast_to(r, n); O = []; a = np.linspace(0, 2*np.pi, k, endpoint=False)
    for i in range(n): x = unit(x-t[i]*(x@t[i])); y = np.cross(t[i], x); O.append(C[i]+r[i]*(np.cos(a)[:, None]*x+np.sin(a)[:, None]*y))
    v = np.r_[np.concatenate(O), [C[0]], [C[-1]]]; f = []
    for i in range(n-1):
        for j in range(k): a_, b, c, d = i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j; f += [(a_, b, c), (a_, c, d)]
    for j in range(k): f += [(n*k, (j+1) % k, j), (n*k+1, (n-1)*k+j, (n-1)*k+(j+1) % k)]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; uv = np.r_[np.stack([np.tile(np.arange(k)*2*np.pi*r.mean()/k, n), np.repeat(l, k)], 1), [[0, 0]], [[0, l[-1]]]]; return v, np.array(f), uv


FER = (1, .5, 0, 1)


def agrafes(K, S, rng):
    """Barres de fer pliees en travers des sutures, pattes plantees dans la chair, l'une sur huit arrachee d'un cote."""
    for k, (P, pas) in enumerate(SUTURES):
        L = np.linalg.norm(np.diff(catmull(P, 40), axis=0), axis=1).sum(); C, N = S.trace(P, int(L/pas)+1)
        for i in range(len(C)):
            t = unit(C[min(i+1, len(C)-1)]-C[max(i-1, 0)]); n = N[i]; x = rot(n, rng.normal(0, .16))@unit(np.cross(n, t)); w = rng.uniform(.25, .34); leve = .55 if rng.random() < .13 else 0; B = []
            for s in (-1, 1): q, m = S.pose(C[i]+x*s*w); up = leve*(s > 0); B.append((q[0]-m[0]*(.16-up*.5)+x*s*.02, q[0]+m[0]*(.055+up*.6)+x*s*up*.3, q[0]+m[0]*(.12+up*.7)-x*s*.06))
            c = C[i]+n*(.17+leve*.15); D = catmull([B[0][0], B[0][1], B[0][2], c, B[1][2], B[1][1], B[1][0]], 15); v, f, uv = tube(D, .045*rng.uniform(.9, 1.15), 6, n); K.ajoute(v, f, FER, C[i], True, uv)


def crocs(K):
    """Crocs de boucher qui percent la chair tiree ; l'oeil recoit la chaine de la machine."""
    for p in CROCS:
        p = V(*p); s = unit(V(p[0], p[1], 0)); a = np.linspace(-.35, 1.42*np.pi, 20); C = p+V(0, 0, -.02)+s*(np.cos(a)*.34-.06)[:, None]-np.outer(np.sin(a)*.34+.05, V(0, 0, 1)); C = C[::-1]; C = np.r_[catmull([p+V(0, 0, .74), p+V(0, 0, .50)+s*.02, C[-1]+V(0, 0, .12)], 7)[:-1], C[::-1]]
        r = np.interp(np.arange(len(C)), [0, len(C)-7, len(C)-1], [.075, .085, .02]); v, f, uv = tube(C, r, 8, np.cross(s, V(0, 0, 1))); K.ajoute(v, f, FER, p, True, uv); b = np.linspace(0, 2*np.pi, 15); y = np.cross(s, V(0, 0, 1)); E = p+V(0, 0, .90)+.17*(np.cos(b)[:, None]*y+np.sin(b)[:, None]*V(0, 0, 1)); v, f, uv = tube(E, .06, 7, s); K.ajoute(v, f, FER, p, True, uv)


def lambeau(K, S, p, n, l, w, rng):
    """Pan de pericarde decolle : racine cousue a la peau, chaque colonne dechiree a sa longueur, bords roules."""
    bas = V(0, 0, -1); d = unit(bas-n*(bas@n)+1e-6); x = np.cross(n, d); nu, nv = 9, 8; t = np.linspace(0, 1, nu); c = p.copy(); dirn = unit(d+n*.35); Q = [c-n*.03]
    for i in range(1, nu):
        dirn = unit(dirn+bas*.42*t[i]+n*(.10-.34*(t[i] > .75))); c = c+dirn*l/(nu-1); q, m = S.pose(c); e = (c-q[0])@m[0]
        if e < .05: c = c+m[0]*(.05-e)
        Q.append(c)
    Q = np.array(Q); s = np.linspace(-1, 1, nv); k = rng.uniform(0, 90); u = s*w*1.5+k; L = np.clip(.74+.48*bruit(np.stack([u, 0*u, 0*u], 1), 1., 3)+.10*bruit(np.stack([u, 0*u, 0*u], 1), 3.1, 4)-.25*np.abs(s)**3, .30, 1.); P = np.zeros((nu, nv, 3))
    for j in range(nv):
        tj = t*L[j]; bord = 1+.30*bruit(np.stack([t*3+k, 0*t+9*np.sign(s[j]), 0*t], 1), 1., 6)*abs(s[j])**2; pli = .11*np.sin(s[j]*3.4+k)*tj+.16*abs(s[j])**3*tj+.05*np.sin(tj*9+k+s[j]*2)*tj
        P[:, j] = np.stack([np.interp(tj, t, Q[:, i]) for i in range(3)], 1)+x*(s[j]*w*.5*(1-.22*tj)*bord)[:, None]+n*(pli*w)[:, None]
    for i, enfonce in ((0, -.035), (1, .03)): q, m = S.pose(P[i]); e = ((P[i]-q)*m).sum(1); P[i] = q+m*(np.maximum(e, enfonce) if i else 0*e+enfonce)[:, None]
    T = np.gradient(P, axis=0); U = np.gradient(P, axis=1); N = np.cross(U, T); N /= np.linalg.norm(N, axis=2)[..., None]+1e-9; ep = .036*(1-.65*t)[:, None, None]; A, B = P+N*ep, P-N*ep; v = np.r_[A.reshape(-1, 3), B.reshape(-1, 3)]; m = nu*nv; f = []
    for i in range(nu-1):
        for j in range(nv-1): a = i*nv+j; f += [(a, a+nv+1, a+nv), (a, a+1, a+nv+1), (m+a, m+a+nv, m+a+nv+1), (m+a, m+a+nv+1, m+a+1)]
    bord = [(i, 0) for i in range(nu)]+[(nu-1, j) for j in range(1, nv)]+[(i, nv-1) for i in range(nu-2, -1, -1)]+[(0, j) for j in range(nv-2, 0, -1)]; bord = [i*nv+j for i, j in bord]
    for a, b in zip(bord, bord[1:]+bord[:1]): f += [(a, a+m, b+m), (a, b+m, b)]
    f = np.array(f); fn = np.cross(v[f[0, 1]]-v[f[0, 0]], v[f[0, 2]]-v[f[0, 0]]); f = f if fn@N[0, 0] > 0 else f[:, ::-1]; g = np.zeros((2*m, 4)); g[:m, 3] = np.repeat(.10+.55*t, nv); g[m:, 3] = 1; K.ajoute(v, f, g, p)


def lambeaux(K, S, v, n, C, rng):
    """Pans poses au bord des brulures et des sutures, espaces d'au moins 1,15 m."""
    d, _ = proche(v[::7], np.r_[C['foudre'][::3], C['sutures']]); i = np.arange(len(v))[::7][(d > .10) & (d < .42)]; i = i[(v[i, 2] < 2.2) & (n[i, 2] < .45)]; pris = []
    for j in rng.permutation(i):
        if len(pris) >= 15: break
        if all(np.linalg.norm(v[j]-p) > 1.15 for p in pris): pris.append(v[j]); lambeau(K, S, v[j], n[j], rng.uniform(.65, 1.45), rng.uniform(.65, 1.15), rng)


# --- assemblage
EFFILE = lisse(-.02, .16, np.linspace(0, 1, 46))*lisse(1.04, .35, np.linspace(0, 1, 46))*(1+.13*np.sin(np.arange(46)*1.7))   # une artere sort du muscle et y rentre


def lignes(S, rng):
    """Nuages de points des coronaires, sillons, sutures, foudre et vaisseaux."""
    C = {}; cor = [(S.trace(P, 46, .10, 3*k), np.linspace(a, b, 46)*1.15*EFFILE) for k, (P, a, b) in enumerate(CORONAIRES)]; C['caps'] = [('c', q[i]+n[i]*r[i]*.45, q[i+1]+n[i+1]*r[i+1]*.45, r[i], r[i+1], .07, 1) for (q, n), r in cor for i in range(45)]; C['coronaires'] = np.concatenate([q+n*r[:, None]*.6 for (q, n), r in cor])
    C['sillons'] = np.concatenate([S.trace(P, 60)[0] for P in SILLONS]); C['sutures'] = np.concatenate([S.trace(P, 130, .04, 50)[0] for P, _ in SUTURES]); C['foudre'], C['largeur'] = foudre(S, rng)
    T = [catmull(P, 40) for P, *_ in VAISSEAUX.values()]; C['vaisseaux'] = np.concatenate(T); lg = np.concatenate([np.r_[0, np.cumsum(np.linalg.norm(np.diff(t, axis=0), axis=1))] for t in T]); C['long'] = lambda v: lg[proche(v, C['vaisseaux'])[1]]
    M = vaisseaux()[1]; B = [(a, b, r, rb) for _, a, b, r, rb, _, _ in M]
    def dedans(v):
        """1 au fond des arteres ouvertes, fondu vers la levre."""
        x = np.zeros(len(v))
        for nom, (P, r0, r1, fond) in VAISSEAUX.items():
            c = catmull(P, 14); e = c[-1]; d = unit(c[-1]-c[-2]); lon = (v-e)@d
            for a, b, r, rb in B:
                if np.linalg.norm(b-e) > fond+r1*2.5: continue
                s = b-a; t = np.clip((v-a)@s/(s@s), 0, 1); k = np.linalg.norm(v-a-t[:, None]*s, axis=1)-(r+(rb-r)*t); x = np.maximum(x, (k < .05)*lisse(r1*.65, -r1*.6, lon))
        return x
    def levres(v):
        x = np.zeros(len(v))
        for P, r0, r1, _ in VAISSEAUX.values(): c = catmull(P, 14); d = unit(c[-1]-c[-2]); x = np.maximum(x, lisse(.10, .0, np.abs((v-c[-1])@d-r1*.85))*(np.linalg.norm(v-c[-1]-d*r1*.7, axis=1) < r1*1.35))
        return x
    C['dedans'], C['levres'] = dedans, levres; return C


def allege(v, q, n):
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    w = np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co', w); f = np.zeros(len(e.loop_triangles)*3, 'i4'); e.loop_triangles.foreach_get('vertices', f); bpy.data.objects.remove(o); return w.reshape(-1, 3), f.reshape(-1, 3)


def occlusion(v, n, A, portee=1.8, rayons=20):
    D = np.random.default_rng(1).normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; T = [(Vector(d), Vector(-d)) for d in D]; S = n@D.T > 0
    return np.array([sum(A.ray_cast(Vector(p+m*.02), a if s else b, portee)[0] is None for (a, b), s in zip(T, k))/rayons for p, m, k in zip(v, n, S)])


def construit(h):
    rng = np.random.default_rng(GRAINE); P, M = vaisseaux(); base = masses()+tentes(); v, q = maille(base+P, PAS_BRUT); S0 = Peau(v, tri(q)); C = lignes(S0, rng)
    v, q = maille(base+C['caps']+P+M, h); n = normales(v, tri(q)); r, G, noir = relief(v, n, C); p = v+n*r[:, None]; w, f = allege(p, q, TRI_CORPS); _, i = proche(w, p); G, noir = G[i], noir[i]; S = Peau(w, f); nw = normales(w, f); K = Pieces(); agrafes(K, S, rng); crocs(K); nb = len(f), sum(map(len, K.f)); lambeaux(K, S, w, nw, C, rng)
    W = poids(np.concatenate([w]+K.p), segments()); v = np.concatenate([w]+K.v); f = np.concatenate([f]+[x+len(w) for x in K.f]); G = np.concatenate([G]+K.g); fer = np.concatenate([np.zeros(nb[0], bool)]+K.m); uv = np.concatenate([w[:, :2]]+K.uv); n = normales(v, f); ao = occlusion(v, n, BVHTree.FromPolygons(v.tolist(), f.tolist())); ao[:len(w)] *= noir
    print('TRIANGLES total', len(f), 'corps', nb[0], 'fer', nb[1], 'lambeaux', len(f)-sum(nb), 'sommets', len(v), 'boite', v.min(0).round(2), v.max(0).round(2), 'occlusion', np.percentile(ao, [5, 50, 95]).round(2)); return v, f, W, np.clip(G, 0, 1), ao, fer, uv


# --- Blender
def objet(v, f, W, G, ao, fer, uv):
    me = bpy.data.meshes.new('Ignis'); me.from_pydata(v.tolist(), [], f.tolist()); [me.materials.append(bpy.data.materials.new(n)) for n in ('demon', 'fer')]; me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.polygons.foreach_set('material_index', fer.astype(np.int32)); me.update()
    n = normales(v, f); k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = f.reshape(-1); assert len(me.loops) == len(li); G = G.copy(); m = np.unique(f[fer]); G[m, 0] = np.clip(ao[m], 0, 1)
    for nom, U in (('repos', uv), ('hauteur', np.stack([v[:, 2]+HORS_VASE, ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=nom).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', G[li].astype(np.float32).ravel()); ob = bpy.data.objects.new('Ignis', me); bpy.context.scene.collection.objects.link(ob)
    for j, o in enumerate(OS):
        g = ob.vertex_groups.new(name=o)
        for i in np.flatnonzero(W[:, j]): g.add([int(i)], float(W[i, j]), 'REPLACE')
    return ob


def squelette():
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); bpy.context.scene.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, b) in OS.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); ar.animation_data_create().action = bpy.data.actions.new('Bat')
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    return ar


def anime(ar):
    """Une cle par image ; racine immobile, donc chaque os se cle dans son repere de repos."""
    M0 = {b.name: np.array(b.matrix_local) for b in ar.data.bones}
    for j in range(IMAGES+1):
        B = bat(j/IPS)
        for o in OS:
            m = Matrix((np.linalg.inv(M0[o])@pose(o, B[o])@M0[o]).tolist()); l, q, s = m.decompose(); pb = ar.pose.bones[o]; pb.location, pb.rotation_quaternion, pb.scale = l, q, s
            for c in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(c, frame=1+j)
    print('CLIP Bat', 1, 1+IMAGES)


def mesure(v, W):
    """Amplitude du battement et immobilite des raccords."""
    X = [deforme(v, W, j/IPS) for j in range(IMAGES+1)]; t = (v-SOMMET)@AXE; b = (t > .9) & (t < 2.6); r = lambda x: np.linalg.norm((d := x[b]-SOMMET)-np.outer(d@AXE, AXE), axis=1).mean(); R = [r(x) for x in X]; H = [np.ptp((x-SOMMET)@AXE) for x in X]
    print('BAT rayon des ventricules %.1f %%' % (100*(max(R)-min(R))/max(R)), 'longueur %.1f %%' % (100*(max(H)-min(H))/max(H)), 'boucle', float(np.abs(X[0]-X[-1]).max()), 'pas maximal par image %.3f m' % max(np.linalg.norm(b_-a_, axis=1).max() for a_, b_ in zip(X, X[1:])))
    for k, (P, _, r1, _) in VAISSEAUX.items(): e = V(*P[-1]); m = np.linalg.norm(v-e, axis=1) < r1*1.2; print('RACCORD', k, m.sum(), 'glisse %.3f m' % max(np.linalg.norm(x[m]-v[m], axis=1).max() for x in X))
    return X


def main():
    d, *r = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = IPS; v, f, W, G, ao, fer, uv = construit(float(r[0]) if r else .034); X = mesure(v, W)
    np.savez(f'{d}/coeur.npz', v=v, f=f, g=G, ao=ao, fer=fer, contracte=X[25], oreillettes=X[12]); ob, ar = objet(v, f, W, G, ao, fer, uv), squelette(); ob.parent = ar; ob.modifiers.new('a', 'ARMATURE').object = ar; anime(ar); S.frame_start, S.frame_end = 1, 1+IMAGES; S.frame_set(26)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); w = np.zeros(len(v)*3); e.vertices.foreach_get('co', w); print('ECART squelette / calcul %.4f m' % np.abs(w.reshape(-1, 3)-X[25]).max()); S.frame_set(1); bpy.ops.object.select_all(action='DESELECT'); ar.select_set(True); ob.select_set(True)
    bpy.ops.export_scene.fbx(filepath=f'{d}/Ignis.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


if __name__ == '__main__': main()
