"""L'Ossarium : caverne sous la cite, grand escalier, bureau des Passeurs, Fosse, racines, carriere, abri, galerie du levant. Usage : python ossarium.py dossier_sortie reperes.json"""
import os, ast
import json
import re
import sys
import numpy as np
import abbaye
import abri as refuge
import auberge
import bache
import ballots
import cimetiere
import faubourgs as fb
import route
from forme import Lot, Piece, UP, fbm, lisse, rocher, rot
from maconnerie import assises

V = lambda *a: np.array(a, float)
HAUT, PALIER, PAS, MARCHE, N = 44., 22., .335, 22/126, 126      # cotes de l'escalier ; deux volees de N marches
X1 = 14.; X2 = X1-PAS*N; X3 = X2-3.; X4 = X3-PAS*N              # tete, palier du milieu, pied
YA, YB = -5.2, -.9                                              # bords de l'escalier
FOSSE, RACINES, EST = (-38., 17.), (-8., 34.), 86.
GAL = (23.7, 26.3, 2.5)                                         # galerie du levant : y0, y1, hauteur
BUREAU = (-67., 9.6)
CONTACT = np.loadtxt(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sortie/corps_vorhuna/contact.txt'))   # bord du flanc a hauteur d'homme, releve sur le corps sculpte (hors carriere)
def contact(x): return np.interp(x, CONTACT[:, 0], CONTACT[:, 1])
def marche(x): return HAUT-MARCHE*np.clip((X1-np.asarray(x, float))/PAS, 0, N)-MARCHE*np.clip((X3-np.asarray(x, float))/PAS, 0, N)


CLES = V([-76., -3], [-75.4, 1.4], [-70, 4.2], [-62, 6], [-50, 7.4], [-38, 9.6], [-24, 17], [-14, 26], [-7.4, 29.6], [2, 38], [14, 43.6], [27, 45], [44, 42.6], [58, 39.4], [69, 36.6], [78, 30.4], [84, 25.4], [104, 25])
def lisser(P, pas=1.):
    P = np.asarray(P, float)
    for _ in range(4): P = np.concatenate([P[:1], np.stack([.75*P[:-1]+.25*P[1:], .25*P[:-1]+.75*P[1:]], 1).reshape(-1, P.shape[1]), P[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; t = np.arange(0, s[-1]+.01, pas); return np.stack([np.interp(t, s, P[:, k]) for k in range(P.shape[1])], 1)
SENTE = lisser(CLES)


def sente(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); q = np.stack([x.ravel(), y.ravel()], 1); return np.concatenate([np.sqrt(((q[i:i+4000, None]-SENTE[None])**2).sum(-1)).min(1) for i in range(0, len(q), 4000)]).reshape(x.shape)


TERRES = [(4.5, 40.6, 1.5, 3.1), (36.5, 49.2, 1.9, 3.), (45., 48.4, 1.1, 2.2), (15., 50.2, .9, 2.)]
def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); l = lisse(1.2, 5., sente(x, y)); plat = lisse(-28, -32, x)*lisse(-47, -43, x)*lisse(6.6, 5.2, y)
    z = (.5*fbm(p, .09, 3, 3)+.13*fbm(p, .7, 3, 4))*(.18+.82*l)*(1-plat)*lisse(-2, 3, y)
    z = z+2.5*np.exp(-(((x-FOSSE[0])/4.6)**2+((y-FOSSE[1])/4.)**2)**1.2)
    # deblais verses de plusieurs cotes : lobes inegaux, sommet rond, mottes sur les flancs
    tas = 0*z
    for k, (a, b, h, r) in enumerate(TERRES):
        for j, (e, da, m) in enumerate(((0., 0., .8), (.62, 1.1+k, .52), (.7, 3.3+1.7*k, .42), (.55, 4.9+k, .33))): d = np.hypot((x-a-e*r*np.cos(da))*(1+.25*(j % 2)), y-b-e*r*np.sin(da))/(r*(.55+.6*m))*(1+.4*fbm(p, .55, 3, 9+k)); tas = np.maximum(tas, h*m*lisse(1., .08, d)*(1+.22*fbm(p, 1.7, 3, 19+k)))
    z = z+tas
    return np.where(x > EST-1, z*lisse(EST+3, EST-1, x)*.4, z)


def H(x, y):
    if np.ndim(x) == 0 and np.ndim(y) == 0 and y < -.8: return float(marche(x))
    r = hauteur(x, y); return float(r) if np.ndim(r) == 0 else r


auberge.ballot = ballots.ballot; route.H = H; abbaye.H = H; fb.H = H; fb.hauteur = hauteur; cimetiere.H = H


def plafond(x, y):
    p = np.stack(np.broadcast_arrays(x, y, 0.), -1); bord = np.minimum.reduce([(p[..., 0]+205)/45, (100-p[..., 0])/30, (150-p[..., 1])/30, (p[..., 1]+9)/22]); return 44+42*np.sqrt(np.clip(1-(1-np.clip(bord, 0, 1))**2, 0, 1))+13*fbm(p, .022, 3, 21)+2.8*fbm(p, .07, 2, 22)


def sol(L):
    x = np.r_[np.arange(-206, -84, 4.), np.arange(-84, 88, .62), np.arange(88, 112, 1.)]; y = np.r_[np.arange(-9, 0, 3.), np.arange(0, 52, .62), np.arange(52, 72, 3.), np.arange(72, 160, 11.)]
    X, Y = np.meshgrid(x, y, indexing='ij'); Z = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); v = lisse(2.4, .9, sente(X, Y)+.8*fbm(p, .7, 3, 31)); noir = np.zeros_like(X)
    for a, b, h, r in TERRES: noir = np.maximum(noir, lisse(1.5, .7, np.hypot(X-a, Y-b)/r))
    c = np.stack([np.ones_like(v), v*(1-noir), np.clip(noir+.6*lisse(.15, .5, fbm(p, .25, 3, 35)), 0, 1)], -1); bx = [0, *np.searchsorted(x, (-84, -56, -28, 0, 28, 56, 88)), len(x)-1]
    P = np.stack([X, Y, Z], -1)
    for i, (a, b) in enumerate(zip(bx, bx[1:])): L(f'Terrain_{i}', 'sol pic').grille(P[a:b+1], P[a:b+1, :, :2]/4.1, c[a:b+1])
    g = np.random.default_rng(63)
    for a, b, h, r in TERRES:
        for _ in range(46): d, w = r*1.35*np.sqrt(g.random()), g.uniform(0, 6.28); X, Y = a+d*np.cos(w), b+d*np.sin(w); m = .05+.2*g.random()**3; L('Mottes', 'terre noire').plus(rocher(g, m, 8).pose(None, (X, Y, float(hauteur(X, Y))+m*.15)))
    f = L('Pave_pied', 'dalle'); abbaye.dallage(L, 'Dalles_marelle', -46., -29., -.7, 5.2, .06, 5, .95)


def roche(L):
    """Parois et voute : grilles deplacees par un bruit a cretes."""
    def nu(p, a): return a*(1.6*fbm(p, .05, 4, 41)+.5*(1-np.abs(2*fbm(p, .16, 3, 42)))+.16*fbm(p, .9, 3, 43))
    def pan(nom, u, z, F, n, masque=None, amp=2.6):
        U, Z = np.meshgrid(u, z, indexing='ij'); P = F(U, Z); d = nu(P, amp); P = P+np.asarray(n)*d[..., None]; m = None
        if masque is not None: uc, zc = (U[:-1, :-1]+U[1:, 1:])/2, (Z[:-1, :-1]+Z[1:, 1:])/2; m = ~masque(uc, zc)
        k = max(1, len(u)//4)
        for i in range(0, len(u)-1, k): L(f'Roche_{nom}{i//k}', 'roche').grille(P[i:i+k+1], np.stack([U, Z], -1)[i:i+k+1]/6., None, masque=None if m is None else m[i:i+k], envers=True)
    st = lambda *a: np.stack(np.broadcast_arrays(*a), -1)
    # au sud la paroi se tient derriere l'escalier : le bruit ne fait que la creuser
    def sud(u, z): return st(u, -8.6+0*u, z)
    pan('sud', np.r_[np.arange(-206, -80, 4), np.arange(-80, 24, 1.1), np.arange(24, 92, 2.2)], np.r_[np.arange(-3, 60, 1.5), np.arange(60, 98, 4)], sud, (0, 1, 0), lambda u, z: (np.abs(u-16) < 2.2) & (z > 43) & (z < 49.5), 1.5)
    pan('ouest', np.arange(162, -13, -4.), np.arange(-4, 100, 4.), lambda u, z: st(-203+0*u, u, z), (1, 0, 0))
    pan('nord', np.arange(104, -208, -5.), np.arange(-4, 100, 5.), lambda u, z: st(u, 152+0*u, z), (0, -1, 0))
    ye = np.r_[np.arange(-12, 14, 1.6), np.arange(14, 40, .8), np.arange(40, 160, 4.)]
    pan('est', ye, np.r_[np.arange(-3, 7, .8), np.arange(7, 98, 3.4)], lambda u, z: st(EST+2.6+13*lisse(44, 60, u)+.05*z, u, z), (-1, 0, 0), lambda u, z: (u > GAL[0]-.9) & (u < GAL[1]+.9) & (z < GAL[2]+1.), 1.6)
    x, y = np.r_[np.arange(-210, -90, 4), np.arange(-90, 100, 2.6), 106], np.r_[np.arange(-14, 60, 2.6), np.arange(60, 162, 4)]; X, Y = np.meshgrid(x, y, indexing='ij'); Z = plafond(X, Y); xc, yc = (X[:-1, :-1]+X[1:, 1:])/2, (Y[:-1, :-1]+Y[1:, 1:])/2; m = (np.hypot(xc-FOSSE[0], yc-FOSSE[1]) > 5.) & ~((np.abs(xc-16) < 4.6) & (yc < -6.2))   # fosse, et couloir d'entree qui passe sous la voute
    for i in range(0, len(x)-1, 26): L(f'Voute_{i//26}', 'roche').grille(np.stack([X, Y, Z], -1)[i:i+27], np.stack([X, Y], -1)[i:i+27]/7., masque=m[i:i+26], envers=True)
    # puits de la Fosse
    a = np.linspace(0, 2*np.pi, 27); z = np.linspace(float(plafond(*FOSSE))-5, 112, 12); A, Z = np.meshgrid(a, z, indexing='ij'); r = 5.4+1.1*fbm(np.stack([np.cos(A)*3, np.sin(A)*3, Z*.2], -1), .8, 3, 51)
    L('Fosse_puits', 'roche').grille(np.stack([FOSSE[0]+r*np.cos(A), FOSSE[1]+r*np.sin(A), Z], -1), np.stack([A*5, Z], -1)/5., envers=True)
    # galerie du levant
    xs = np.r_[np.arange(EST-.2, 104, .9)]; t = np.linspace(-.42, np.pi+.42, 15); X, T = np.meshgrid(xs, t, indexing='ij'); d = .22*fbm(np.stack([X, 2*np.cos(T), 2*np.sin(T)], -1), .8, 3, 61); P = np.stack([X, 25+(1.42+d)*np.cos(T), 1.1+(1.55+d)*np.sin(T)], -1); L('Galerie', 'roche').grille(P, np.stack([X, T*1.5], -1)/2.4)
    L('Galerie', 'roche').bloc((104.4, 25, 1.4), (.8, 4., 4.4), use=.3, s=3)
    k = np.linspace(0, 1, 6); T, K = np.meshgrid(np.linspace(-.3, np.pi+.3, 25), k, indexing='ij'); ch = .1*fbm(np.stack([T*3, K*4, T*0], -1), 1.1, 3, 62)   # ecoincons : roche entre l'arc de la galerie et le mur
    L('Galerie_front', 'roche').grille(np.stack([EST+.3+.35*K+ch*K, 25+(1.38+1.9*K)*np.cos(T), 1.1+(1.5+1.7*K)*np.sin(T)], -1), np.stack([T*1.5, K*1.8], -1)/2.4)
    g = np.random.default_rng(8)
    for k in range(46):
        x, y = g.uniform(-120, 80), g.uniform(4, 60); h = g.uniform(3, 11)*g.uniform(.6, 1.2); r = h*g.uniform(.1, .17); z = float(plafond(x, y)); s = np.linspace(0, 1, 9); L('Stalactites', 'roche').tourne((x, y, z+1.2), np.stack([r*(1-s)**1.3+.04, -h*s], 1)[::-1], 9, 3., bosse=lambda P: P+.25*r*fbm(P+k, .6, 2, 70)[..., None]*V(1, 1, 0))
    for k in range(120):
        x = g.uniform(-110, 84); y = g.choice([g.uniform(.6, 3.), g.uniform(8, 44)], p=[.35, .65])
        if sente(x, y) < 2.4 or -47 < x < -28 and y < 6.4 or abs(x-BUREAU[0]) < 6 and y < 13 or np.hypot(x-FOSSE[0], y-FOSSE[1]) < 7 or x > 50 and y > 33: continue
        r = g.uniform(.25, 1.3)*g.uniform(.5, 1.2); q = rocher(g, r, 8); q.pose(rot(UP, g.uniform(0, 6)), (x, y, H(x, y)-.2*r)); L(f'Eboulis_{int(x > -30)}', 'roche').plus(q)


def escalier(L):
    g = np.random.default_rng(3); W, Y = YB-YA, (YA+YB)/2; m = L('Escalier_marches', 'dalle'); q = L('Escalier_bord', 'pierre')
    for x0, z0 in ((X1, HAUT), (X3, PALIER)):
        for k in range(N): m.bloc((x0-PAS*(k+.5)+.02, Y, z0-MARCHE*(k+1)-.14+g.normal(0, .004)), (PAS+.05, W, .28), b=.022, use=.014, s=k, tuile=1.6)
    for a, b, z, n in ((X1, 19., HAUT, 5), (X3-.05, X2, PALIER, 3)):
        for i in range(n):
            for j in range(4): u = (b-a)/n; m.bloc((a+u*(i+.5), YA+W*(j+.5)/4, z-.15), (u-.012, W/4-.012, .3), b=.02, use=.012, s=i*7+j, tuile=1.6)
    # massif sous les marches : parement au nord, contreforts en trois retraits
    F = lambda u, z, d: np.stack(np.broadcast_arrays(19.-np.asarray(u, float), YB+d, z), -1); zs = lambda x: marche(x)-.3
    for i, (a, b) in enumerate(((0, 24), (24, 48), (48, 72), (72, 19.-X4))):
        z1 = float(zs(19.-a)); assises(L(f'Escalier_mur{i}', 'pierre'), F, a, b, -.4, z1, .56, 1.25, lambda u, z: z < zs(19.-np.asarray(u)+.4), s=20+i, tuile=2.2)
        U, Z = np.meshgrid(np.linspace(a, b, 25), np.linspace(0, 1, 9), indexing='ij'); X = 19.-U; L(f'Escalier_fond{i}', 'pierre').grille(np.stack([X, YB-.12+0*X, -.4+Z*(zs(X)+.3)], -1), np.stack([U, Z*30], -1)/2.2)
    for x in (12., 2.6, -6.8, -16.2, -25.6, -35., -47.6, -56.):
        h = float(zs(x-1.))-1.
        for (f0, f1, w, p) in ((0, .42, 2.1, 2.), (.42, .76, 1.8, 1.4), (.76, 1., 1.5, .85)):
            n = max(1, int(h*(f1-f0)/.62))
            for k in range(n): z = h*f0+(k+.5)*h*(f1-f0)/n; [q.bloc((x+s*w/4, YB+p/2, z), (w/2-.015, p, h*(f1-f0)/n-.015), b=.03, use=.03, s=int(z*9)+s, tuile=1.8) for s in (-1, 1)]
            q.poutre(V(x-w/2-.08, YB+p-.1, h*f1), V(x+w/2+.08, YB+p-.1, h*f1), .34, .2, use=.02, s=int(x))
    # parapet : dalles debout, plusieurs ont verse dans le vide
    x = 18.6
    while x > X4+.6:
        l = g.uniform(.95, 1.35); c = x-l/2; z = float(marche(c)); p = np.arctan2(float(marche(c+.6)-marche(c-.6)), 1.2)
        if g.random() > .1: L('Escalier_parapet', 'pierre').bloc((c, YB-.17, z+.27+g.normal(0, .02)), (l-.03, .32, .72+g.uniform(-.1, .12)), rot(V(0, 1, 0), -p)@rot(V(1, 0, 0), g.normal(0, .025)), b=.03, use=.035, s=int(c*31) % 997, tuile=1.4)
        x -= l
    # couloir venu de la cathedrale, et porte gravee
    c = L('Couloir', 'pierre'); st = lambda *a: np.stack(np.broadcast_arrays(*a), -1); y0, y1 = -26., -7.4; lib = lambda u, z: ~((np.abs(u-2.) < 1.35) & (z < HAUT+3.05))
    assises(c, lambda u, z, d: st(14.+d, y0+u, z), 0, y1-y0, HAUT-.1, HAUT+5.6, .5, 1.05, s=31, tuile=2.)
    assises(c, lambda u, z, d: st(18.-d, y1-u, z), 0, y1-y0, HAUT-.1, HAUT+5.6, .5, 1.05, s=32, tuile=2.)
    assises(L('Porte_mur', 'pierre claire'), lambda u, z, d: st(14.+u, y1-.05-d, z), 0, 4, HAUT-.1, HAUT+3.05, .5, .9, lib, s=33, tuile=2.)
    assises(L('Porte_dehors', 'pierre'), lambda u, z, d: st(20.5-u, -6.7+d, z), 0, 9, HAUT-.1, HAUT+8., .55, 1.1, lambda u, z: ~((np.abs(u-4.5) < 1.35) & (z < HAUT+3.05)), s=34, tuile=2.)
    L('Reglement', 'pierre claire').bloc((16., y1+.1, HAUT+4.35), (4., .5, 2.55), b=.03, use=.012, s=5, tuile=2.4); [L('Porte_mur', 'pierre claire').bloc((16+s*1.5, -7.1, HAUT+1.5), (.3, .9, 3.1), b=.03, use=.02, s=s+3) for s in (-1, 1)]; L('Porte_mur', 'pierre claire').bloc((16., -7.1, HAUT+3.2), (3.4, .9, .36), b=.04, use=.02, s=9)
    L('Couloir', 'pierre').bloc((16., -16.8, HAUT+5.8), (4.6, 19.6, .5), use=.05, s=1); L('Couloir', 'pierre').bloc((16., y0-.1, HAUT+2.8), (4.4, .4, 6.), use=.03, s=2)
    for i in range(20):
        for j in range(4): L('Couloir_sol', 'dalle').bloc((14.5+j, y0+.5+i*.98, HAUT-.15+g.normal(0, .006)), (.985, .965, .3), b=.02, use=.012, s=i*5+j, tuile=1.6)
    L('Couloir_sol_lit', 'dalle').bloc((16., -15.3, HAUT-.13), (4., 21.4, .2), b=.02, use=.004, s=77, tuile=1.6)   # mortier sous les joints : le chemin suit celui du milieu


def pelle(L, a, b, s):
    d = (b-a)/np.linalg.norm(b-a); t = np.cross(UP, d); t /= np.linalg.norm(t); L('Pelles', 'bois').poutre(a+d*.26, b, .032, .032, s=s); L('Pelles', 'fer rouille').bloc(a+d*.13, (.21, .012, .29), np.stack([t, np.cross(d, t), d], 1), b=.004, use=.006, s=3)


def bureau(L, R):
    g = np.random.default_rng(12); r = fb.cabane(L, *BUREAU, -np.pi/2, 6.2, 3.2, 2.35, 3.2, (-1.7, 1.7), 61, 'bois', 'bardeau', battant=False, nom='Bureau')
    for u in (2.1, 2.4, 2.75, -2.05, -2.5): pelle(L, r.p(u, -.44-g.uniform(0, .1), 0), r.p(u+g.normal(0, .08), -.03, 1.42), int(u*9)+40)
    x, y = BUREAU[0]+.4, BUREAU[1]+1.; z = H(x, y); auberge.table(L, (x, y, z), 0., 1.9, s=71); auberge.banc(L, (x+.1, y+.9, z), .06, 1.3, s=72); auberge.chandelle(L, (x+.7, y+.1, z+.8), .04, .03, 3)
    R['registre'] = dict(p=[x-.1, y-.06, z+.79], n=[0, -1, 0])
    for a, b, c in ((-59.6, 9.8, 2.7), (-57., 13.4, 2.2), (-73.6, 12.4, .5)): route.charrette(L, a, b, c)
    for k, (a, b) in enumerate(((-63.2, 9.2), (-63.9, 9.9))): auberge.tonneau(L('Tonneaux', 'bois'), L('Tonneaux_cercles', 'fer rouille'), (a, b, H(a, b)), .32, .9, s=80+k)
    # cordes et crochets de levage au-dessus des tombereaux
    for x, y in ((8., 47.6), (30., 49.)): route.charrette(L, x, y, g.uniform(0, 6))


def enlinceule(L, x, y, a, s):
    """Mort cousu dans son drap et lie de corde, pose sur la pente."""
    g = np.random.default_rng(s); l = g.uniform(.8, 1.); k = np.linspace(-1, 1, 24); d = V(np.cos(a), np.sin(a)); lar = np.interp(k, [-1, -.97, -.86, -.74, -.62, -.45, 0, .45, .78, .92, 1], [.02, .09, .13, .125, .09, .235, .2, .15, .1, .12, .03]); c = np.stack([x+d[0]*k*l*.92, y+d[1]*k*l*.92, 0*k], 1)
    c[:, :2] += .07*np.sin(k*2+s)[:, None]*V(-d[1], d[0]); c[:, 2] = H(c[:, 0], c[:, 1]); c[:, 2] = np.convolve(np.r_[[c[0, 2]]*4, c[:, 2], [c[-1, 2]]*4], np.ones(9)/9, 'valid')+.72*lar; t = np.linspace(0, 2*np.pi, 13, endpoint=False)
    pr = np.stack([np.cos(t), .78*np.sin(t)], 1)*(1+.07*np.sin(4*t+s)+.05*np.sin(7*t+2*s))[:, None]; L('Linceuls', 'linge').balaye(c, pr, lar, tuile=.9, tour=.35*np.sin(k*3+s))
    for q in (-.62, -.1, .5, .8): i = int((q+1)/2*23); L('Liens', 'jute').balaye(c[i-1:i+2]*V(1, 1, 1)*.18+c[i]*.82, pr, np.full(3, lar[i]*1.06), tuile=.3)


def fosse(L, R):
    g = np.random.default_rng(5); n = 0
    for k in range(900):
        a, r = g.uniform(0, 2*np.pi), 5.4*g.random()**.7; x, y = FOSSE[0]+r*np.cos(a), FOSSE[1]+.85*r*np.sin(a)
        if sente(x, y) < 1.5 or n >= 96: continue
        enlinceule(L, x, y, g.uniform(0, 6.3), 200+n); n += 1
    # marelle a la craie
    c = L('Marelle', 'craie'); x0, y0, a, z = -40.6, 1.15, .62, .085
    def trait(p, q): p, q = V(*p), V(*q); t = (q-p)/np.linalg.norm(q-p); w = V(-t[1], t[0])*.022; s = np.linspace(0, 1, 9)[:, None]; m = p+(q-p)*s+w*.8*np.sin(s*7+p.sum()*9); c.grille(np.stack([np.c_[m-w, 0*s+z], np.c_[m+w, 0*s+z]], 1))
    def case(i, j, l=1.): X, Y = x0+i*a, y0+j*a; [trait(p, q) for p, q in (((X, Y), (X+a, Y)), ((X+a, Y), (X+a, Y+a*l)), ((X+a, Y+a*l), (X, Y+a*l)), ((X, Y+a*l), (X, Y)))]
    [case(i, j) for i, j in ((0, .5), (1, .5), (2, .5), (3, 0), (3, 1), (4, .5), (5, 0), (5, 1))]; t = np.linspace(-np.pi/2, np.pi/2, 9); E = np.stack([x0+6*a+a*.95*np.cos(t), y0+a+a*np.sin(t)], 1); [trait(p, q) for p, q in zip(E, E[1:])]
    # badigeon a la chaux sous la comptine, use sur les bords
    X, Z = np.meshgrid(np.linspace(-40.6, -38.6, 61), np.linspace(.2, 1.75, 47), indexing='ij'); p = np.stack([X, 0*X, Z], -1); bord = np.minimum.reduce([(X+40.55)/.3, (-38.65-X)/.3, (1.7-Z)/.25, (Z-.22)/.25])+.8*fbm(p, 1.9, 4, 81); bc = (bord[:-1, :-1]+bord[1:, 1:])/2
    L('Mur_chaux', 'enduit').grille(np.stack([X, YB+.02+.1*lisse(-.06, .16, bord)+.01*fbm(p, 1.7, 3, 82), Z], -1), np.stack([X, Z], -1)/1.8, masque=bc > -.12, envers=True)
    R['ventre'] = dict(p=[-39.6, YB+.1, .98], n=[0, 1, 0])


def racines(L, R):
    g = np.random.default_rng(14); cx, cy = RACINES
    pr2 = np.stack([np.cos(np.linspace(0, 5, 5)), np.sin(np.linspace(0, 5, 5))], 1); zh = float(plafond(cx, cy))+3; t = np.linspace(0, 2*np.pi, 13, endpoint=False)
    def corde(P, ray, k, nom, mat='ecorce'):
        d = np.stack([fbm(P*.35+k*5, 1., 3, 90+i) for i in range(3)], 1)*V(1, 1, .25); P = P+d*(1.5*ray+.25)[:, None]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; v = np.linspace(0, u[-1], max(24, int(u[-1]/.7))); P = np.stack([np.interp(v, u, P[:, i]) for i in range(3)], 1); ray = np.interp(v, u, ray)
        for _ in range(3): P[1:-1] = .25*P[:-2]+.5*P[1:-1]+.25*P[2:]
        e = ray*(1+.3*fbm(P*1.3+k, 1., 3, 97)); pr = np.stack([np.cos(t), .82*np.sin(t)], 1)*(1+.13*np.sin(2*t+k)+.07*np.sin(3*t+2*k))[:, None]; L(nom, mat).balaye(P, pr, e, tuile=1.5, tour=np.linspace(0, 3.5, len(P))+k); return P
    for k in range(19):
        tronc = k < 11; a = k*2.399; s = np.linspace(0, 1, 74)[:, None]; r1 = g.uniform(3.2, 7.4) if tronc else g.uniform(5, 9); haut = V(cx+g.uniform(2, 12)*np.cos(a), cy+g.uniform(2, 12)*np.sin(a)); z = zh*(1-s)**1.12
        # s'enroule autour du tronc entre 4 et 40 m, s'evase a la voute et au sol
        ev = lisse(28, zh, z); tour = a+(.9 if k % 2 else -.7)*(1-s)*3.; ray = (.9+.5*g.random() if tronc else 2.6+1.6*g.random())*(1-ev)+ev*g.uniform(5, 13); pied = lisse(5.5, .25, z)**1.6; ray = ray*(1-pied)+pied*r1
        P = np.c_[cx+ray*np.cos(tour), cy+ray*np.sin(tour), z]; n = pied[:, 0] > .3; P[:, 2] = np.where(n, np.maximum(P[:, 2], H(P[:, 0], P[:, 1])-.02), P[:, 2]); bout = P[-1]; P[-1, 2] = H(bout[0], bout[1])-.35
        R0 = g.uniform(.34, .72)*(1 if tronc else .5); q = corde(P, (R0*(.55+.45*lisse(0, .25, s[:, 0]))*(1-.72*lisse(.86, 1., s[:, 0]))), k, f'Racines_{k % 3}')
        for j in range(5):
            i = g.integers(24, 66); b = g.uniform(0, 6.3); l = g.uniform(1.5, 6); u = np.linspace(0, 1, 14); C = np.c_[q[i, 0]+l*.5*np.cos(b)*u, q[i, 1]+l*.5*np.sin(b)*u, np.maximum(q[i, 2]-l*u**1.4, .03)]; C += .5*np.stack([fbm(np.c_[u*4, 0*u+k*9+j, 0*u], 1., 3, i2) for i2 in (3, 4, 5)], 1)*u[:, None]; L('Radicelles', 'ecorce').balaye(C, pr2, R0*.24*(1-.85*u), tuile=1.2)
    R['maelruna'] = dict(p=[cx, cy-1.6, 1.4], n=[0, -1, 0])


def carriere(L, R):
    g = np.random.default_rng(6)
    def echelle(x, y, z, h, a=.2):
        for s in (-.24, .24): L('Echelles', 'bois').poutre((x+s, y-a*h, z-.05), (x+s, y, z+h), .06, .05, s=int(x*9))
        for k in range(1, int(h/.31)): t = k*.31/h; L('Echelles', 'bois').poutre((x-.27, y-a*h*(1-t), z+h*t), (x+.27, y-a*h*(1-t), z+h*t), .035, .03, s=k)
    for x, k in ((13., 0), (30.6, 0), (24., 1), (38.4, 1), (17.6, 2), (33., 2)): echelle(x, 54.3+4.2*k, 3.*k+(H(x, 53.4) if not k else 0), 3.7)
    for x, y, h in ((20.6, 53.4, 0), (27.2, 53.2, 0), (41.2, 53., 0)): pelle(L, V(x, y, H(x, y)-.1), V(x+g.normal(0, .2), y+.6, H(x, y)+1.2), int(x))
    z = H(-1.2, 45.7); dalle_levee(L, (-1.2, 45.9, z+.7)); R['dessous'] = dict(p=[-1.2, 45.64, z+.78], n=[0, -1, 0])
    for x, y, r in ((-3.1, 45.2, .4), (.9, 45.1, .34), (.5, 44.6, .2)): q = rocher(g, r, 8); q.pose(None, (x, y, H(x, y)-.1)); L('Eboulis_1', 'roche').plus(q)


def dalle_levee(L, c):
    """Dalle brute dressee : contour irregulier, face du nom dressee, dos et tranches eclates."""
    a = np.linspace(0, 2*np.pi, 97); r = np.r_[np.linspace(0, .86, 16), .945, .985, 1., .985, .93, np.linspace(.8, 0, 9)]; k = np.r_[np.full(16, -.24), -.225, -.17, -.05, .1, .2, np.full(9, .25)]; K, A = np.meshgrid(np.arange(len(r)), a, indexing='ij'); ca, sa = np.cos(A), np.sin(A)
    e = (np.abs(ca)**4.2+np.abs(sa)**4.2)**(-1/4.2)*(1+.05*np.sin(3*A+1)+.035*np.sin(5*A+.3)+.05*fbm(np.stack([ca*2.2, sa*2.2, 0*A], -1), 1.4, 4, 7)); X = 1.32*r[K]*ca*e; Z = .92*r[K]*sa*e; Z = Z+.13*lisse(-.3, .9, Z)*np.sin(X*1.7+.5); p = np.stack([X, k[K], Z], -1)
    Y = k[K]*(1+.0*X)+np.where(K > 17, .13, .016)*fbm(p, 1.9, 4, 9)+np.where(K > 17, .05, .007)*(1-np.abs(2*fbm(p, 6., 3, 10))); P = np.stack([X, Y, Z], -1); q = Piece(); q.grille(P, np.stack([X+.6*(K > 18), Z+.3*k[K]], -1)/2.); L('Pierre_dessous', 'roche').plus(q.pose(rot(V(1, 0, 0), .07)@rot(V(0, 1, 0), .03), c))


def pieu(L, a, b, r, s, fourche=.16):
    """Perche ecorcee, torse, fourchue en tete, avec sa ligature."""
    g = np.random.default_rng(700+s); a, b = V(*a), V(*b); refuge.branche(L('Abri_bois', 'ecorce'), a, b, r, r*.72, g, .035, fourche, V(0, 1, 0)); refuge.lier(L, b-UP*.03, V(.1, .05, 1), r*.95, g, 4)


def effile(u, v, s, ourlets, bas=.1, trous=True):
    """Champ de dechirure d'une toile en metres : bord bas effrange, lisieres usees, deux ou trois trous."""
    q = np.stack([u, v, 0*u+s], -1); f = np.full(u.shape, -.5)
    f = np.maximum(f, bas*(.7+1.6*fbm(q, 1.7, 4, s+1))-(v.max()-v)); f = np.maximum(f, .035*(1+1.8*fbm(q, 3., 3, s+2))-np.minimum(u, u.max()-u))
    if ourlets: f = np.maximum(f, .03*(1+1.8*fbm(q, 3., 3, s+3))-v)
    return np.maximum(f, .16*(fbm(q, 1.25, 4, s+4)-.52)) if trous else f


def pendre(L, nom, mat, a, b, h, s, plis=.09, use=.12):
    """Drap jete sur une corde entre a et b : plis inegaux qui partent des attaches, lourds vers le bas."""
    a, b = V(*a), V(*b); l = np.linalg.norm(b-a); n = int(l/.045)+2; m = int(h/.05)+2; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing='ij'); t = b-a; w = np.cross(t/l, UP)
    k = 3+int(l*1.1); q = np.stack([u*l, v*.5, 0*u+s], -1); mou = .055*np.abs(np.sin(np.pi*u*k))*(1-.4*v)+.09*np.sin(np.pi*u); P = a+t*u[..., None]-UP*(h*v+mou)[..., None]
    ph = u*l*8.5+2.6*fbm(q, .9, 3, s); d = plis*(.25+.75*v**.7)*(np.sin(ph)+.38*np.sin(2.3*ph+1.7*v))+.045*fbm(np.stack([u*l*1.3, v*h*1.6, 0*u+s], -1), 1., 3, s+1); P = P+w*d[..., None]+t/l*(.02*np.sin(ph*.5+v*3)*v)[..., None]
    P, g = bache.dechirer(P, effile(u*l, v*h, s, False, use, use > .05)); U = np.stack([u*l, v*h], -1)/1.1; N = bache.normales(P); L(nom, mat).grille(P+N*.004, U, masque=g); L(nom, mat).grille(P-N*.004, U, envers=True, masque=g)
    refuge.corde(L, a-t*.1/l*2+UP*.02, b+t*.1/l*2+UP*.02, .09, .011)


def toit(L, x0, x1, s, mat):
    """Toile tendue entre le flanc et deux perches : elle ploie en poche, ses plis tirent sur les quatre coins."""
    y1 = float(contact((x0+x1)/2))-1.7; y0 = y1-3.7; l = x1-x0; u, v = np.meshgrid(np.linspace(0, l, int(l/.07)), np.linspace(0, 3.95, 56), indexing='ij'); a, c = u/l, v/3.95; q = np.stack([u, v, 0*u+s], -1)
    z = 3.05-.95*c**1.15-.34*np.sin(np.pi*a)*np.sin(np.pi*np.clip(c*1.05, 0, 1))**.8-.13*np.sin(np.pi*a)*c**2+.05*fbm(q, .8, 3, s)
    for cu, cv in ((0, 0), (l, 0), (0, 3.95), (l, 3.95)): d = np.hypot(u-cu, v-cv); w = np.arctan2(np.abs(v-cv), np.abs(u-cu)); z += .035*np.sin(w*13+s)*np.exp(-d/1.1)*lisse(0, .25, d)
    P = np.stack([x0+u*(1-.03*np.sin(np.pi*c))+.05*np.sin(np.pi*c), y1-(y1-y0)*c, z+H((x0+x1)/2, y0)], -1); f = effile(u, v, s, True, .07); f -= .5*np.exp(-(np.minimum.reduce([np.hypot(u-i, v-j) for i in (0, l) for j in (0, 3.95)])/.16)**2)
    P, g = bache.dechirer(P, f); N = bache.normales(P); U = np.stack([u, v], -1)*.9
    for e in (0, 1): L('Toiles_toit', mat).grille(P-N*.006*e, U, envers=bool(e), masque=g)
    for i, dx in ((0, -.12), (-1, .12)):
        k = P[i, -1]; pieu(L, (k[0]+dx*2.2, k[1]-.12, H(k[0], k[1])-.25), k+V(dx*.4, -.04, .06), .055, s+i+1); p = V(k[0]+dx*6, k[1]-1.15, 0); p[2] = H(p[0], p[1]); refuge.corde(L, k+V(0, -.03, 0), p+UP*.1, .05); refuge.branche(L('Abri_bois', 'ecorce'), p-UP*.2, p+V(0, -.06, .2), .02, .016, np.random.default_rng(s), 0.)
        k = P[i, 0]; refuge.corde(L, k, k+V(dx*2, 2.6, .75), .05, .012)


def abri(L, R):
    g = np.random.default_rng(9); C = [(59.6, .1), (61.8, -.1), (64., .05), (66.2, 0), (68.5, .12), (70.7, -.06), (72.8, .1), (75., 0), (77.1, -.08)]
    for k, (x, a) in enumerate(C):
        y = float(contact(x))-3.1; abbaye.paillasse(L, x, y, H(x, y)-.02, np.pi/2+a, 60+k); auberge.drap(L, (x, y-.3, H(x, y)+.13), (.78, 1.3), a, 90+k, 'couverture' if k % 3 else 'laine', nom='Couvertures')
    for x, y, h in ((60.6, 42.6, 2.35), (64.2, 42.2, 2.3), (69.6, 42.4, 2.3), (73.2, 42.4, 2.4)): pieu(L, (x, y, H(x, y)-.2), (x+g.normal(0, .05), y, h+.1), .052, int(x))
    toit(L, 58.9, 63.6, 31, 'toile'); toit(L, 63.9, 69.3, 47, 'toile brune'); toit(L, 69.7, 74.6, 59, 'jute')
    pendre(L, 'Drap_conte', 'lin', (64.35, 42.3, 2.26), (66.75, 42.36, 2.26), 1.8, 8, .02, .04); pieu(L, (66.9, 42.36, H(66.9, 42.4)-.2), (66.9, 42.36, 2.4), .05, 4); pendre(L, 'Toiles_abri', 'toile', (60.7, 42.6, 2.28), (64., 42.24, 2.24), 1.7, 5); pendre(L, 'Toiles_abri2', 'toile brune', (69.7, 42.4, 2.24), (73.1, 42.4, 2.3), 1.55, 7)
    R['portee'] = dict(p=[65.55, 42.27, 1.36], n=[0, -1, 0]); [fb.foyer(L, x, y, s) for x, y, s in ((62.4, 38.6, 3), (71.6, 38.8, 4))]
    # les neuf morts de l'hiver, couches avec du ble qui a germe
    for k in range(9):
        x = 50.6+.92*k; y = float(contact(x))-1.5+g.normal(0, .08); enlinceule(L, x, y, np.pi/2+g.normal(0, .05), 400+k)
        for _ in range(26): a = V(x+g.normal(0, .2), y+g.uniform(-.8, .8), 0); a[2] = H(a[0], a[1])+.05; h = g.uniform(.25, .75); b = g.uniform(0, 6.3); q = a+V(.12*np.cos(b), .12*np.sin(b), h); w = V(-np.sin(b), np.cos(b), 0)*.007; L('Ble', 'paille').quads(np.stack([a-w, a+w, q+w*.6, q-w*.6])[None], c=np.tile([1., .62, .3], (1, 4, 1))); L('Ble', 'paille').poutre(q-V(0, 0, .02), q+V(.03*np.cos(b), .03*np.sin(b), .09), .016, .016, n=3)
    # mur de la galerie
    P = lambda u, z, d: np.stack(np.broadcast_arrays(EST-d, 36.-np.asarray(u, float), z), -1); u0, u1 = 36-GAL[1], 36-GAL[0]; lib = lambda u, z: ~((u > u0) & (u < u1) & (z < GAL[2]))
    assises(L('Mur_levant', 'pierre claire'), P, 0, 16, -.4, 4.6, .48, 1., lambda u, z: lib(u, z) & (z < 4.1+.8*np.sin(u*1.3)*np.sin(u*.4+1)), s=44, tuile=2.); L('Mur_levant', 'pierre claire').bloc((EST, 25., GAL[2]+.25), (.7, 3.5, .5), b=.05, use=.04, s=3)
    # enduit de boue sechee, lisse a la main la ou l'on a ecrit, casse sur les bords
    y, z = np.meshgrid(np.linspace(27.9, 32.6, 95), np.linspace(.02, 2.95, 60), indexing='ij'); p = np.stack([0*y, y, z], -1); bord = np.minimum.reduce([(y-27.95)/.4, (32.55-y)/.4, (2.85-z)/.35, (z+.4)/.4])+.9*fbm(p, 1.3, 4, 71); ep = .13*lisse(-.06, .16, bord); X = EST-.045-ep-.014*fbm(p, 1.1, 3, 72)-.004*fbm(np.stack([0*y, y*1.2+z, z*7-y*3], -1), 1., 3, 73); bc = (bord[:-1, :-1]+bord[1:, 1:])/2; L('Mur_enduit', 'enduit').grille(np.stack([X, y, z], -1), np.stack([y, z], -1)/1.8, masque=bc > -.12, envers=True)
    s = np.linspace(0, 1, 12); L('Jarre', 'terre cuite').tourne((EST-.62, 32.9, H(EST-.62, 32.9)-.02), np.stack([np.interp(s, [0, .1, .45, .72, .86, .92, 1], [.16, .22, .37, .33, .2, .19, .23]), s*.98], 1), 22, .9)
    L('Jarre_grain', 'paille').tourne((EST-.62, 32.9, H(EST-.62, 32.9)), np.stack([[.0, .1, .19], [.9, .895, .875]], 1)[::-1], 14, .3)
    R['partis'] = dict(p=[EST-.2, 30.5, 1.95], n=[-1, 0, 0]); R['josse'] = dict(p=[EST-.2, 30.2, .86], n=[-1, 0, 0]); R['jarre'] = [EST-.62, 32.9, .9]


def fondations(L):
    for k, (x, y) in enumerate(((-42, 84), (-42, 110), (-16, 80), (-14, 112), (14, 78), (16, 114), (42, 84), (42, 110))):
        r = 3.2+.4*(k % 3); z1 = float(plafond(x, y))+4; z = np.arange(z1, 24, -.95); q = r*(1+.75*lisse(z1-13, z1-3, z)+.07*(np.abs(z-(z1-13)) < .6)+.09*lisse(46, 30, z)+.012*fbm(np.c_[z*.9, 0*z+k, 0*z], 1., 2, 5)); prof = np.stack([np.stack([q-.07, q, q, q-.07], 1).ravel(), np.stack([z, z-.05, z-.88, z-.93], 1).ravel()], 1)[::-1]
        def bosse(P, c=V(x, y, 0), k=k): a = np.arctan2(P[..., 1], P[..., 0]); f = 1-.055*(np.abs(np.cos(4*a+k)) < .5)-.05*np.clip(fbm(P+k*7, .22, 3, 8), 0, 1); return np.stack([P[..., 0]*f, P[..., 1]*f, P[..., 2]], -1)
        L(f'Fondations_{k % 2}', 'pierre').tourne((x, y, 0), prof, 22, 2.6, bosse=bosse)


if __name__ == '__main__':
    S = sys.argv[1]; L = Lot(); R = {}; sol(L); roche(L); escalier(L); bureau(L, R); fosse(L, R); racines(L, R); carriere(L, R); abri(L, R); fondations(L)
    R['reglement'] = dict(p=[16., -7.56, HAUT+4.35], n=[0, -1, 0]); R['frere'] = [X3+1.4, -3.4, PALIER]
    haut = [(16., float(y), HAUT) for y in np.arange(-20, -4, 1.)]+[(15.4, -3.4, HAUT)]; vol = [(float(x), -3., float(marche(x))) for x in np.arange(14.4, X4-1.5, -.9)]; bas = [(float(x), float(y), H(x, y)) for x, y in SENTE if y > -1.6]; R['axe'] = haut+vol+[(X4-2.2, -1.9, 0.)]+bas
    f = lisser(V([-76, -3], [-77, 6], [-72, 20], [-60, 32], [-46, 41], [-34, 45.6])); R['file'] = haut+vol+[(float(x), float(y), H(x, y)) for x, y in f]; R['escalier'] = [[X1, HAUT], [X2, PALIER], [X3, PALIER], [X4, 0.]]
    L.ecrit(S+'/ossarium.vmsh'); json.dump(R, open(sys.argv[2], 'w')); T = {}
    for k, p in L.o.items(): n = k[0].split('_')[0]; T[n] = T.get(n, 0)+p.tris()
    print(', '.join(f'{k} {v//1000}k' for k, v in sorted(T.items(), key=lambda a: -a[1])))
