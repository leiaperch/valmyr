"""Jambe pliee de Calcidor : harnois articule dont les sections suivent celles de la piece d'origine.
Chaque plaque se construit dans un repere local (x le long du membre, axe a y = YC, z = 0), puis se pose."""
import numpy as np
from forme import Piece, UP, bruit, lisse, vers
from colosse import V, YC, jonc, rivets, roue_dentee, tole

PI = np.pi
HANCHE, GENOU, CHEVILLE = V(20, -19.5, 9), V(55, -19, 28), V(74, -19.4, 4)
ROTULE = V(55.2, -19, 25.6)
UC = [2, 12, 20, 28, 36]; CUISSE = lambda u: (np.interp(u, UC, [8, 7.9, 7.4, 6.4, 5.8]), np.interp(u, UC, [4.2, 4.4, 4.7, 4.8, 4.9]), np.interp(u, UC, [8, 8.2, 7.6, 6., 5.4]))
UT = [-2, 8, 15, 24]; TASSETTE = lambda u: (np.interp(u, UT, [8.8, 9.8, 10.1, 9.2]), np.interp(u, UT, [5.1, 5.3, 5.5, 5.6]), np.interp(u, UT, [11.5, 13.8, 15.4, 12.6]))
UG = [1, 8, 14, 20, 27, 33]; GREVE = lambda u: (np.interp(u, UG, [5.3, 5., 4.5, 3.9, 3.4, 3.4]), np.interp(u, UG, [4.6, 4.4, 3.9, 3.1, 2.3, 2.4]), np.interp(u, UG, [6.4, 7., 6.2, 5.6, 5.2, 5.6]))


def repere(A, B):
    """Matrice (x, y, z locaux en colonnes) d'un membre allant de A vers B."""
    x = (B-A)/np.linalg.norm(B-A); z = np.cross(x, V(0, 1, 0)); z /= np.linalg.norm(z); return np.stack([x, np.cross(z, x), z], 1)


def bosses(P, n, s, lo, hi, prof=.45):
    """Enfoncements laisses par les coups."""
    g = np.random.default_rng(s); d = 0.
    for c, r in zip(g.uniform(lo, hi, (n, 3)), g.uniform(.8, 2.4, n)): d = d-prof*r/2*np.exp(-((P-c)**2).sum(-1)/r**2)
    return d


def coque(sec, u, t, r=0., arete=.45, s=0, n=0, lo=(0, YC-9, -9), hi=(36, YC+9, 6)):
    """Point d'un membre : sec(u) donne demi-largeur, hauteur avant, hauteur arriere ; t = pi au sud, pi/2 devant."""
    w, h, b = sec(u); c, k = np.cos(t), np.sin(t); r = r+arete*np.exp(-((t-PI/2)/.1)**2)
    P = np.stack([u+0*t, YC+(w+r)*np.sign(c)*np.abs(c)**.88, np.where(k > 0, h+r, b+r)*np.sign(k)*np.abs(k)**.92], -1)
    if n: q = P-V(0, YC, 0)*[0, 1, 0]; q[..., 0] = 0; P = P+q/(np.linalg.norm(q, axis=-1, keepdims=True)+1e-6)*bosses(P, n, s, lo, hi)[..., None]
    return P


def lame(p, bords, clous, f, u, t, sd=None, leve=.5, bout=1, r=.2, pas=1.5):
    """Tole au bord roule (bout = 1 en fin de u, 0 au debut) et rivee en retrait."""
    sd = sd or (lambda P: np.full(P.shape[:-1], 9.)); tole(p, f, sd, .3, leve, 3.4, (u, t), min(np.diff(u).mean(), .7))
    ub = u[-1] if bout else u[0]; C = f(np.full(len(t), ub), t); ok = sd(C) > .3
    for a in np.split(np.arange(len(t)), np.nonzero(~ok)[0]):
        a = a[ok[a]]
        if len(a) > 4: jonc(bords, C[a], r, 1.6, 6)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; tr = np.interp(np.arange(.7, l[-1], pas), l, t); e = .02
    for ur in (ub-(1.1 if bout else -1.1),):
        B = f(np.full(len(tr), ur), tr); n = np.cross(f(np.full(len(tr), ur+e), tr)-B, f(np.full(len(tr), ur), tr+e)-B); n /= np.linalg.norm(n, axis=1, keepdims=True); n *= np.sign((n*(B-V(ur, YC, 0))).sum(1))[:, None]; k = sd(B) > .6; rivets(clous, B[k]+n[k]*.12, n[k], .27)


def trou(P, c, ru, rv, s):
    """Distance au bord d'une dechirure dentelee de centre c, dans le plan x, z."""
    u, v = P[..., 0]-c[0], P[..., 2]-c[2]; a = np.arctan2(v/rv, u/ru); d = (np.hypot(u/ru, v/rv)-1-.13*np.sin(5*a+s)-.1*np.abs(((a*8/(2*PI)+s) % 1)*2-1)-.05*np.sin(13*a+s))*min(ru, rv); return np.where(P[..., 1] < YC, d, 9.)


class Pose:
    """Pieces locales rangees par nom et matiere, puis posees d'un coup."""
    def __init__(self, L, R, T): self.L, self.R, self.T, self.o = L, R, T-R@V(0, YC, 0), {}

    def __call__(self, nom, mat): return self.o.setdefault((nom, mat), Piece())

    def fin(self):
        for (n, m), p in self.o.items(): self.L(n, m).plus(p.pose(self.R, self.T))


def cuisse(L):
    q = Pose(L, repere(HANCHE, GENOU), HANCHE); bo, cl = q('Colosse_jambe_joncs', 'acier sombre'), q('Colosse_jambe_rivets', 'acier sombre'); tt = np.linspace(-PI/2, 3*PI/2, 58)
    sd = lambda P: trou(P, V(29.6, 0, .3), 3.5, 2.7, 1.1)
    for k in range(5):
        a = 3+6.2*k; f = lambda u, t, a=a, k=k: coque(CUISSE, u, t, .1+.62*(u-a)/7.4, s=40+k, n=7)
        lame(q(f'Colosse_cuissard{k}', 'acier'), bo, cl, f, np.linspace(a, a+7.4, 11), tt, sd)
    # tassette : quatre lames qui se recouvrent vers le bas, pointe dechiree
    for k, (a, b) in enumerate([(.34, .62), (.58, .86), (.82, 1.1), (1.06, 1.42)]):
        ta, tb = a*PI, b*PI
        f = lambda u, t, ta=ta, tb=tb, k=k: coque(TASSETTE, u, t, .75+.2*k+.75*(t-ta)/(tb-ta), 0., 60+k, 6, (-2, YC-11, -15), (24, YC, 5))
        def sd(P, k=k): t = np.arctan2(P[..., 2], P[..., 1]-YC) % (2*PI)/PI; e = 23.2-1.2*k-P[..., 0]-1.8*((t-a)/(b-a)-.4)**2+.7*np.sin(9*t+k)+.35*np.sin(23*t+k); return np.minimum(e, trou(P, V(15.5, 0, -14.8), 4.4, 3.6, .4)) if k == 3 else e
        t = np.linspace(ta, tb, 20 if k < 3 else 26); u = np.linspace(-2, 24, 40); tole(q(f'Colosse_tassette{k}', 'acier'), f, sd, .34, .7, 3.4, (u, t), .66)
        C = f(u, np.full(40, tb)); ok = sd(C) > .4; C = C[ok]; [jonc(bo, C[s], .26, 1.6, 6) for s in ((slice(0, 18), slice(-8, None)) if k == 3 else (slice(None),)) if len(C[s]) > 4]
        ur = np.arange(0, 22, 2.1); tr = np.full(len(ur), tb-.09*PI); B = f(ur, tr); n = B-V(0, YC, 0)*[0, 1, 0]; n[:, 0] = 0; n /= np.linalg.norm(n, axis=1, keepdims=True); g = sd(B) > .7; rivets(cl, B[g]+n[g]*.15, n[g], .34)
    # mecanisme visible par la dechirure
    fe = q('Colosse_jambe_verins', 'fer rouille'); X = np.linspace(2, 38, 13)
    for y, z, r in ((-2.6, 1.2, 1.15), (2.4, -.8, 1.2), (-1.8, -2.6, .7)): jonc(fe, np.stack([X, 0*X+YC+y, 0*X+z], 1), r, 1.8, 11)
    cu = q('Colosse_jambe_tuyaux', 'cuivre'); [jonc(cu, np.stack([X, 0*X+YC+y+.2*np.sin(X*.5+y), 0*X+z], 1), .32, 1.2, 7) for y, z in ((-4., -.6), (-3.8, .5), (-3.4, 2.6))]
    roue_dentee(q('Colosse_jambe_roue', 'laiton vieux'), V(29.8, YC-3.9, -.2), vers(V(0, -1, 0)), 2.9, 28, .55, 5, (4, 5)); q.fin()


def genouillere(L, base, axe):
    """Coupole percee par la lame, lamelles et ailerons canneles."""
    a, b = repere(HANCHE, GENOU)[:, 0], repere(GENOU, CHEVILLE)[:, 0]; R = repere(V(0, 0, 0), a+b); q = Pose(L, R, ROTULE); bo, cl = q('Colosse_jambe_joncs', 'acier sombre'), q('Colosse_jambe_rivets', 'acier sombre'); tt = np.linspace(-.3, PI+.3, 46); S = vers(axe/np.linalg.norm(axe), V(0, 1, 0))
    def perce(P):
        w = (P-V(0, YC, 0))@R.T+ROTULE-base; w = w@S; t = np.arctan2(w[..., 1], w[..., 0]); d = (np.hypot(w[..., 0]/2.35, w[..., 1]/.95)-1-.22*np.abs(((t*7/(2*PI)) % 1)*2-1)-.12*np.sin(3*t+1))*.95; return np.where(P[..., 2] > 2, d, 9.)
    for sg in (-1, 1):
        for k, (x0, x1, h) in enumerate(((6.9, 10.6, .84), (4.9, 8.6, .93))):
            sec = lambda u, h=h, sg=sg: (7.*h-.16*(np.abs(u)-5), 6.3*h-.32*(np.abs(u)-5), 5.+0*u); u = np.sort(sg*np.linspace(x0, x1, 7)); lame(q(f'Colosse_genou_lame{k}{"ab"[sg > 0]}', 'acier'), bo, cl, lambda u, t, sec=sec: coque(sec, u, t, .1, .35, 80+k, 3, (-11, YC-7, 0), (11, YC+7, 7)), u, tt, bout=int(sg > 0), pas=1.3)
    def dome(u, t):
        s = np.clip(1-np.abs(u/8.6)**2.5, .02, 1)**.55; can = .26*np.abs(np.sin(6*(t-PI/2)))*lisse(.6, 3.2, np.abs(u)); return coque(lambda u: (7.5*s, 7.*s, 5.5*s), u, t, .25-can, .7, 90, 9, (-7, YC-8, 0), (7, YC+8, 8))
    tole(q('Colosse_genou', 'acier'), dome, perce, .36, 1.5, 3.4, (np.linspace(-7, 7, 40), np.linspace(-.3, PI+.3, 66)), .4)
    for x in (-7, 7): jonc(bo, dome(np.full(46, x), tt), .3, 1.6, 7)
    al, rh = np.linspace(0, 2*PI, 81), np.linspace(.16, 1, 12)
    for sg in (-1, 1):
        def aile(r, t): e = 1+.09*np.cos(9*t); return np.stack([6.5*r*e*np.cos(t), YC+4+1.7*(1-r**2)+.34*np.cos(9*t)*r**1.5-.5*r**6, 5.5*r*e*np.sin(t)-.6], -1)
        p = Piece(); tole(p, aile, lambda P: P[..., 0]+P[..., 2]*.6+7.6+.5*np.sin(P[..., 0]*2) if sg < 0 else np.full(P.shape[:-1], 9.), .3, .6, 3.4, (rh, al), .5)
        c = Piece(); jonc(c, aile(np.full(81, 1.), al)[8:70] if sg < 0 else aile(np.full(81, 1.), al), .24, 1.6, 6); o = Piece().tourne((0, 0, 0), [(2., -.2), (1.9, .25), (1.3, .35), (1.15, .9), (.7, 1.35), (0, 1.5)], 22, 1.6).pose(vers(V(0, 1, 0)), V(0, YC+5.6, -.6))
        M = np.diag([1., sg, 1.]); D = V(0, YC-sg*YC+sg*3.6, 0)
        if sg < 0: M = np.diag([-1., -1., 1.])
        q('Colosse_ailerons', 'acier').plus(p.pose(M, D)); bo.plus(c.pose(M, D)); q('Colosse_genou_boutons', 'laiton vieux').plus(o.pose(M, D))
    q.fin()


def greve(L):
    q = Pose(L, repere(GENOU, CHEVILLE), GENOU); bo, cl = q('Colosse_jambe_joncs', 'acier sombre'), q('Colosse_jambe_rivets', 'acier sombre')
    f = lambda u, t: coque(GREVE, u, t, .3-.16*np.exp(-((np.abs(t-PI/2)-.62)/.07)**2)*2+.5*lisse(29, 32.5, u), .75, 100, 12, (2, YC-6, -4), (32, YC+6, 5))
    def sd(P): t = np.arctan2(P[..., 2], P[..., 1]-YC) % (2*PI); return np.minimum(P[..., 0]-3.6+2.4*np.exp(-((t-PI/2)/.5)**2)-.25*np.sin(11*t), trou(P, V(16.5, 0, .9), 4.2, 1.7, 2.3))
    lame(q('Colosse_greve', 'acier'), bo, cl, f, np.linspace(1, 32.5, 58), np.linspace(-.06*PI, 1.06*PI, 44), sd, 1.)
    g = lambda u, t: coque(GREVE, u, t, -.05+.4*lisse(29, 32, u), 0., 110, 9, (2, YC-6, -7), (32, YC+6, 0)); lame(q('Colosse_mollet', 'acier'), bo, cl, g, np.linspace(3, 32, 42), np.linspace(.98*PI, 2.02*PI, 34), lambda P: P[..., 0]-4+.8*np.sin(P[..., 1]*1.3), .8)
    for u0 in (9., 24.5):      # colliers rives qui tiennent les deux coques
        h = lambda u, t: coque(GREVE, u, t, .62, .5); tole(q('Colosse_colliers', 'acier sombre'), h, lambda P: np.full(P.shape[:-1], 9.), .2, 0, 2.4, (np.linspace(u0, u0+1.7, 4), np.linspace(-PI/2, 3*PI/2, 60)), .6)
        t = np.linspace(-PI/2, 3*PI/2, 27)[:-1]; B = h(np.full(26, u0+.85), t); n = B-V(0, YC, 0); n[:, 0] = 0; n /= np.linalg.norm(n, axis=1, keepdims=True); rivets(cl, B+n*.1, n, .3)
    fe = q('Colosse_jambe_verins', 'fer rouille'); X = np.linspace(-1, 33, 12); [jonc(fe, np.stack([X, 0*X+YC+y, 0*X+z], 1), r, 1.8, 11) for y, z, r in ((-1.6, .4, 1.), (1.6, -.6, 1.))]; cu = q('Colosse_jambe_tuyaux', 'cuivre'); jonc(cu, np.stack([X, 0*X+YC-2.9, 1.5+.2*np.sin(X)], 1), .3, 1.2, 7); q.fin()


def harnois(L, base, axe): cuisse(L); genouillere(L, base, axe); greve(L)
