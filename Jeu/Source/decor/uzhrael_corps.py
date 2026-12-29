"""Corps d'Uzhrael par champ de distance (Blender, openvdb). Usage : blender -b -P uzhrael_corps.py -- sortie.npz pas"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forme import bruit

V = lambda *a: np.array(a, float)
B = V(-14., -3., 0.); F, G, Z = V(.5, -.866, 0), V(.866, .5, 0), V(0, 0, 1.)


def M(a, b, z): return B+a*F+b*G+z*Z


# articulations, en metres dans le repere du monde
EG, CG, PG = M(-1, 4.6, 15.6), V(-2.4, 1.6, 11.9), V(4.4, -1.4, 5.4)
ED, CD, PD = M(-1, -4.6, 15.9), V(-26.3, -3.6, 20.), V(-30.5, .7, 27.6)
HG, KG, AG = M(.3, 2.4, 3.2), M(8, 4.2, 9.), M(13.5, 3., 1.2)
HD, KD, AD = M(.3, -2.4, 3.), M(10, -5.6, 4.2), M(19, -7., 1.7)
TETE = M(1.1, .2, 18.9)
MEMBRES = [(EG, CG), (CG, PG), (ED, CD), (CD, PD), (HG, KG), (KG, AG), (HD, KD), (KD, AD), (M(-.8, 0, 6), M(-1.4, 0, 16))]


def base(z, x):
    z = z/np.linalg.norm(z); y = np.cross(z, x); y /= np.linalg.norm(y); return np.stack([np.cross(y, z), y, z], 1)


# repere de tete : x devant, y gauche, z vers le crane ; penchee en avant et vers la route
_f = F*np.cos(.52)-Z*np.sin(.52)+G*.30; _f /= np.linalg.norm(_f); _z = Z*np.cos(.52)+F*np.sin(.52)-G*.10; _y = np.cross(_z, _f); _y /= np.linalg.norm(_y)
RT = np.stack([_f, _y, np.cross(_f, _y)], 1); UT = 5.9


def T(x, y, z): return TETE+RT@(V(x, y, z)*UT)


def corps():
    L = []
    def c(a, b, ra, rb, k=.5): L.append(('c', a, b, ra, rb, k, 1))
    def e(o, r, R=None, k=.5, s=1): L.append(('e', o, V(*r), np.eye(3) if R is None else R, 0, k, s))
    RB = np.stack([F, G, Z], 1)
    # bassin et ventre creux
    e(M(-.2, 0, 3.2), (2.5, 3.7, 2.5), RB); c(M(-.6, 0, 4.5), M(-1.2, 0, 8.5), 2.3, 2.2, 1.)
    for s in (1, -1):
        c(M(1.2, .75*s, 4.6), M(1.1, .8*s, 7.6), .75, .7, .35); c(M(-.2, 2.6*s, 4.6), M(-.8, 2.9*s, 8.4), .8, 1.1, .7)
        c(M(.7, 1.9*s, 4.4), M(.2, 3.2*s, 5.4), .6, .75, .4)
    # cage : coque, creusee plus bas
    e(M(-1.6, 0, 11.9), (3.0, 4.5, 4.9), RB, .8)
    for s in (1, -1):
        c(M(-2.9, 1.5*s, 14.8), M(-1.1, 4.7*s, 15.3), 1.5, 1.7, .9); c(M(.5, .7*s, 16.2), M(-.2, 4.3*s, 16.6), .36, .42, .3)
        c(M(-2.6, 3.0*s, 9.), M(-1.7, 4.6*s, 13.8), .7, 1.3, .8); c(M(.2, 1.5*s, 15.2), M(-.6, 4.2*s, 14.9), .7, 1.2, .5)
        c(M(-3.8, 1.2*s, 5.), M(-3.7, 1.3*s, 14.), .8, .8, .6)
    # cou et tendons
    c(M(-1.5, 0, 15.6), M(.2, .1, 18.9), 1.75, 1.45, .8)
    for s in (1, -1): c(M(.55, .5*s, 16.1), M(.2, 1.35*s, 19.2), .34, .42, .22); c(M(-1.6, 2.6*s, 16.2), M(-.5, .9*s, 19.), 1., .8, .6)
    creux = len(L)
    e(M(-.9, 0, 12.1), (2.75, 3.55, 3.75), RB, .35, -1); e(M(3., .4, 9.2), (2.4, 1.9, 1.9), RB, .5, -1)
    rng = np.random.default_rng(5)
    e(M(1.9, 0, 11.7), (3.3, 3.5, 3.9), RB, .22, -2)
    # colonne vue du dedans, puis cotes forcees vers l'exterieur
    for i in range(9): c(M(-3.6, -.5, 8.6+i*.82), M(-3.6, .5, 8.6+i*.82), .42, .42, .18); c(M(-3.35, 0, 8.6+i*.82), M(-2.75, 0, 8.45+i*.82), .24, .13, .12)
    for s in (1, -1):
        for i in range(9):
            z0 = 15.3-i*.86; h = np.sin(np.pi*(.18+.075*i))**.5; lb, la = 4.2*h, 2.95*h; brise = 1. if (s, i) not in ((1, 4), (-1, 6)) else .72; ouvre = .55+.5*np.sin(np.pi*i/8)+rng.uniform(-.12, .2)
            t = np.linspace(0, brise, 12); P = []
            for u in t:
                an = np.pi-u*2.42; a = -1.4+la*np.cos(an)*1.05; b = lb*np.sin(an); o = max(u-.55, 0)/.45; P.append(M(a+o*(1.7+.9*ouvre), s*(b+o*(.5+1.1*ouvre)-o**3*.5), z0-u*2.1+o**2*.7))
            for j in range(11): c(P[j], P[j+1], .44-.017*j, .44-.017*(j+1), .16)
    # bras : os, muscles, tendons
    def bras(E, C, P, out):
        d = C-E; n = np.cross(d, out); n /= np.linalg.norm(n); m = np.cross(n, d); m /= np.linalg.norm(m)
        c(E-m*.2+d*.0, E+d*.42+m*.75, 1.45, .55, .35); c(E+n*.7, E+d*.44+n*.75, 1.15, .4, .3); c(E-n*.7, E+d*.44-n*.6, 1.15, .4, .3); c(E, C, 1.05, .8, .4); c(E+d*.3+m*.62, E+d*.60+m*.72, .62, .78, .22); c(E+d*.58+m*.7, E+d*.94+m*.2, .72, .26, .22); c(E+d*.2-m*.6, E+d*.62-m*.62, .7, .66, .25); c(E+d*.62-m*.6, E+d*.97-m*.45, .5, .3, .22); c(E+n*.75-m*.1, E+d*.45+n*.65, .85, .4, .35)
        e(C-m*.35, (.8, .8, .8), None, .3); f = P-C; c(C, P, .86, .58, .35); q = np.cross(f, n); q /= np.linalg.norm(q)
        c(C+f*.04+n*.6, C+f*.55+n*.34, .72, .3, .2); c(C+f*.05-n*.58, C+f*.5-n*.3, .74, .3, .2); c(C+f*.05+q*.5, C+f*.6+q*.34, .5, .26, .18); c(C+f*.08-q*.5, C+f*.9-q*.4, .42, .3, .18)
        for k in (-.42, -.14, .16, .4): c(C+f*.5+n*k+q*.32, P+n*k*.95+q*.36, .17, .13, .12)
        e(P+n*.42, (.42, .42, .42), None, .25); e(P-n*.42, (.38, .38, .38), None, .25)
    bras(EG, CG, PG, Z); bras(ED, CD, PD, -F)
    # main gauche ouverte, paume vers le ciel, doigts a l'est
    m = lambda x, y, z: V(7.0, -2.1, 2.45)+V(x, y, z)
    c(PG, m(-1.5, .1, .1), .72, .85, .5)
    R = base(V(0, 0, 1), V(1, -.05, 0)); e(m(0, 0, 0), (2.05, 1.62, .62), R, .4); e(m(-.7, 1.05, .28), (1.25, .62, .55), R, .4); e(m(-.6, -1.2, .16), (1.4, .46, .5), R, .35)
    for i, (y, lg, r, lv) in enumerate(((1.12, 2.5, .37, .62), (.4, 2.8, .38, .5), (-.36, 2.6, .36, .42), (-1.08, 2.05, .32, .5))):
        p = m(1.6, y, .02); an = .10+.1*i
        for k, (x, rr) in enumerate(((.46, 1.), (.31, .9), (.24, .8))):
            q = p+V(np.cos(an)*lg*x, (.09-.06*i)*lg*x*2, np.sin(an)*lg*x); c(p, q, r*rr, r*(rr-.08), .14); e(q, (r*rr*1.02,)*3, None, .22); p = q; an += lv
    p = m(-.9, 1.5, .2)
    for q, r in ((m(.0, 2.55, .75), .46), (m(.85, 3.0, 1.25), .38), (m(1.45, 3.05, 1.75), .32)): c(p, q, r, r*.88, .2); p = q
    # main droite pendante, paume vers la plaine
    ax = V(.42, -.35, -.84); ax /= np.linalg.norm(ax); R = base(ax, F); o = PD+V(.5, -.6, .55); c(PD, o+ax*1.2, .72, .75, .5); e(o+ax*1.9, (.55, 1.5, 1.8), R, .4)
    for i, y in enumerate((-1.05, -.35, .35, 1.0)):
        p = o+ax*3.2+R[:, 1]*y; d = ax.copy(); r = .36-.02*abs(i-1)
        for k, x in enumerate((1.25, .85, .65)): d = d+R[:, 0]*(.18+.22*k); d /= np.linalg.norm(d); q = p+d*x; c(p, q, r*(1-.1*k), r*(.9-.1*k), .14); p = q
    p = o+ax*.9+R[:, 1]*-1.3
    for d, r in ((ax*.9-R[:, 1]*.8+R[:, 0]*.3, .44), (ax*.95-R[:, 1]*.25+R[:, 0]*.4, .36), (ax*.7+R[:, 0]*.35, .3)): c(p, p+d, r, r*.88, .18); p = p+d
    # jambes
    def jambe(H, K, A, haut, s):
        d = K-H; n = np.cross(d, haut); n /= np.linalg.norm(n); m = np.cross(n, d); m /= np.linalg.norm(m)
        c(H, K, 1.75, .95, .6); c(H+d*.12+m*.75, H+d*.72+m*.78, 1.0, .62, .25); c(H+d*.70+m*.75, K+m*.55, .62, .4, .2); c(H+d*.15+n*.95, K-d*.10+n*.72, 1.05, .62, .22); c(H+d*.12-n*.95, K-d*.10-n*.7, 1.0, .5, .22); c(H-m*.8, H+d*.65-m*.8, 1.15, .7, .3); c(H+d*.62-m*.75+n*.3, K-m*.5+n*.55, .6, .32, .2); c(H+d*.62-m*.75-n*.3, K-m*.5-n*.55, .6, .32, .2)
        e(K+m*.35+d/np.linalg.norm(d)*.35, (.86, .86, .86), None, .22); e(K, (1.0, 1.0, 1.0), None, .4); f = A-K; q = np.cross(n, f); q /= np.linalg.norm(q); q = q if q@m > 0 else -q
        c(K, A, .98, .6, .4); c(K+f*.08+q*.45, A+q*.25, .42, .3, .25); c(K+f*.12-q*.65+n*.35, K+f*.52-q*.45+n*.2, 1.0, .5, .4); c(K+f*.12-q*.6-n*.4, K+f*.46-q*.4-n*.2, .95, .45, .4); c(K+f*.5-q*.55, A-q*.75, .35, .32, .25)
        e(A+n*.5, (.55, .55, .55), None, .25); e(A-n*.5, (.5, .5, .5), None, .25)
    jambe(HG, KG, AG, Z, 1); jambe(HD, KD, AD, Z, -1)
    def pied(A, d, haut, s):
        d = d/np.linalg.norm(d); lat = np.cross(haut, d); lat /= np.linalg.norm(lat); h = np.cross(d, lat)
        c(A, A-d*1.1-h*.75, .85, .82, .4); c(A+d*.3, A+d*3.2-h*.95, .85, .5, .5); c(A-d*.6-h*.9-lat*s*-.35, A+d*3.1-h*1.05-lat*s*-.7, .6, .5, .4); c(A-d*.4-h*.85-lat*s*.3, A+d*3.3-h*1.0-lat*s*.6, .6, .55, .4)
        for i in range(5):
            y = (-1.0+(0, .66, 1.16, 1.62, 2.04)[i])*s*-1; r = (.43, .30, .28, .265, .25)[i]; p = A+d*(3.15-.05*i*i)-h*(1.0+.02*i)-lat*y; q = p+d*(1.0, 1.0, .9, .78, .66)[i]+h*(.10, .24, .22, .18, .12)[i]; c(p, q, r*1.12, r*.92, .16); c(q, q+d*.36-h*(.06 if i == 0 else .24), r*.98, r*.92, .06); e(q+d*.34+h*.18, (.17 if i == 0 else .1, .1, .1), None, .04)
        c(A+d*3.0-h*1.15+lat*1.0*-s*-1, A+d*2.75-h*1.15-lat*.95*-s*-1, .5, .4, .4)
        for i in range(4): c(A+d*.7-h*.05, A+d*3.2-h*.72-lat*(-.75+.45*i)*s*-1, .16, .12, .12)
    pied(AG, V(.35, -.92, -.02), Z, 1); pied(AD, F*.28+Z*.93-G*.25, -F*.95+Z*.28, -1)
    return L


def tete(c, e):
    u = UT; r = lambda *a: tuple(x*u for x in a)
    E = lambda o, d, k=.05, s=1, R=RT: e(T(*o), r(*d), R, k*u, s)
    C = lambda a, b, ra, rb, k=.03: c(T(*a), T(*b), ra*u, rb*u, k*u)
    E((-.06, 0, .66), (.40, .305, .32)); E((.12, 0, .60), (.22, .235, .24)); C((.13, 0, .34), (.17, 0, .10), .19, .115, .09)
    for s in (1, -1):
        C((-.08, .235*s, .34), (.20, .085*s, .055), .062, .062, .05); C((-.06, .25*s, .52), (.02, .24*s, .32), .08, .06, .05)
        C((.29, .035*s, .565), (.20, .19*s, .565), .042, .040, .03); C((.235, .155*s, .40), (.05, .255*s, .44), .05, .038, .035)
        C((.20, .10*s, .30), (.17, .13*s, .16), .05, .045, .04)
    for s in (1, -1): E((.285, .105*s, .475), (.075, .072, .052), .03, -1)
    for s in (1, -1): E((.16, .245*s, .24), (.10, .055, .10), .05, -1); E((.02, .315*s, .60), (.13, .035, .10), .05, -1)
    C((.285, 0, .55), (.375, 0, .375), .030, .038, .025); C((.355, 0, .365), (.29, 0, .35), .045, .03, .02)
    for s in (1, -1):
        C((.335, .036*s, .355), (.29, .055*s, .352), .024, .02, .015); E((.236, .103*s, .472), (.056, .056, .056), .004)
        C((.283, .050*s, .487), (.297, .103*s, .512), .013, .014, .01); C((.297, .103*s, .512), (.262, .160*s, .480), .014, .013, .01)
        C((.283, .050*s, .468), (.291, .105*s, .440), .010, .011, .01); C((.291, .105*s, .440), (.258, .160*s, .468), .011, .010, .01)
        E((-.06, .315*s, .47), (.055, .022, .085), .015); E((-.045, .335*s, .47), (.03, .018, .055), .01, -1)
    E((.27, 0, .225), (.10, .10, .030), .018, -1)
    C((.285, -.075, .245), (.315, 0, .262), .018, .020, .015); C((.315, 0, .262), (.285, .075, .245), .020, .018, .015); C((.265, -.07, .195), (.288, 0, .185), .018, .023, .015); C((.288, 0, .185), (.265, .07, .195), .023, .018, .015)
    E((.24, 0, .085), (.07, .085, .055), .04)


def smin(a, b, k):
    h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25


def champ(L, h, lo, hi):
    ax = [np.arange(a, b, h, np.float32) for a, b in zip(lo, hi)]; CL = 3*h
    D = np.full([len(a) for a in ax], CL*3, np.float32); print('grille', D.shape)
    for K, p, q, r, rb, k, s in L:
        if K == 'c': m, M_ = np.minimum(p-r, q-rb), np.maximum(p+r, q+rb)
        else: g = np.sqrt(((r*q)**2).sum(1)); m, M_ = p-g, p+g
        pad = k+CL; S = tuple(slice(*np.searchsorted(a, (x-pad, y+pad))) for a, x, y in zip(ax, m, M_)); X = [a[i] for a, i in zip(ax, S)]
        if min(map(len, X)) == 0: continue
        x, y, z = np.meshgrid(*X, indexing='ij', sparse=True); x, y, z = x-p[0], y-p[1], z-p[2]
        if K == 'c': d = q-p; t = np.clip((x*d[0]+y*d[1]+z*d[2])/(d@d), 0, 1); f = np.sqrt((x-t*d[0])**2+(y-t*d[1])**2+(z-t*d[2])**2)-(r+(rb-r)*t)
        else:
            w = [(x*r[0, i]+y*r[1, i]+z*r[2, i])/q[i] for i in range(3)]; k0 = np.sqrt(sum(a*a for a in w)); k1 = np.sqrt(sum((a/q[i])**2 for i, a in enumerate(w))); f = k0*(k0-1)/np.maximum(k1, 1e-6)
        if s == -2: g = np.stack(np.broadcast_arrays(x, y, z), -1); f = f+bruit(g, .75, 31)*.55+bruit(g, 2., 32)*.2
        f = f.astype(np.float32); D[S] = smin(D[S], f, k) if s > 0 else -smin(-D[S], f, k)
    return D, lo


def maille(L, h, lo, hi):
    import openvdb
    D, lo = champ(L, h, lo, hi); g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = g.convertToQuads(0.); return v*h+lo, q[:, ::-1].astype(np.int64)


def coupe(v, q, garde):
    """Garde les faces du bon cote du plan du cou, sans sommet orphelin."""
    z = ((v-T(0, 0, .02))@RT[:, 2])[q].mean(1); pres = np.linalg.norm(v-T(0, 0, .5), axis=1)[q].mean(1) < 4.9; q = q[((z > 0) & pres) == garde]; u, i = np.unique(q, return_inverse=True); return v[u], i.reshape(-1, 4)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; h, ht = float(a[1]), float(a[2]); C = corps(); H = []
    def c(a, b, ra, rb, k=.5): H.append(('c', a, b, ra, rb, k, 1))
    def e(o, r, R=None, k=.5, s=1): H.append(('e', o, V(*r), np.eye(3) if R is None else R, 0, k, s))
    tete(c, e); A = coupe(*maille(C+H, h, V(-36, -30, -1.5), V(13, 8, 31)), False); o = T(0, 0, .5); E = coupe(*maille(C+H, ht, o-4.6, o+4.6), True)
    np.savez(a[0], v=np.r_[A[0], E[0]], q=np.r_[A[1], E[1]+len(A[0])]); print('quads', len(A[1]), len(E[1]))
