"""Calcidor, le Grand Rouage, couche en travers du marche : armure de Cinder Reach, torse, epaules, cuisse et mecanisme modeles ici.
Repere du corps : x vers les pieds, y vers le nord, z = 0 au sol. YC place l'axe du corps dans la scene."""
import numpy as np
from forme import Piece, UP, bruit, fbm, lisse, rot, vers

V = lambda *a: np.array(a, float)
E, YC = .85, -14.                     # echelle des pieces, axe du corps
CUIR = (-21., 3.2)                    # plastron, puis cinq lames
LAMES = [(2.7+3.*k, 2.7+3.*k+3.55, .3*(4-k)*.6) for k in range(5)]
PASSAGE = 3.1                         # demi-largeur libre dans la poitrine


def corps(P):
    """Coordonnees de Cinder Reach vers la scene."""
    P = np.asarray(P, float); return np.stack([(P[..., 0]-229)*E, YC+(P[..., 1]-268.7)*E, (P[..., 2]-25.6)*E], -1)


def section(x):
    x = np.asarray(x, float); W = np.interp(x, [-23, -20, -16, -9, 0, 9, 18, 25], [8.5, 11.6, 13.6, 14.4, 13.9, 13.2, 13., 12.2]); T = np.interp(x, [-23, -20, -16, -9, 0, 9, 18, 25], [9., 11.6, 13.7, 14.9, 14.2, 13.1, 12.7, 11.4]); return W, T


def peau(x, t, r=0.):
    """Point de la cuirasse : t = 0 au sud, pi au nord."""
    W, T = section(x); c, s = np.cos(t), np.sin(t); z0 = -1.6; W = W+r; T = T+r; ar = .85*np.exp(-((t-np.pi/2)/.13)**2)*lisse(5, -3, x)
    return np.stack([x, YC-W*np.sign(c)*np.abs(c)**.72, z0+(T-z0)*np.abs(s)**.86+ar], -1)


def breche(P):
    """Distance signee au bord des trous, negative dans le vide : les deux flancs, puis le haut de la poitrine."""
    x, y, z = P[..., 0], P[..., 1]-YC, P[..., 2]; dent = lambda a, n, s: (np.abs(((a*n/(2*np.pi)+s) % 1)-.5)*4-1)
    def trou(u, v, ru, rv, s): a = np.arctan2(v/rv, u/ru); r = np.hypot(u/ru, v/rv); return (r-1-.1*dent(a+.35*np.sin(3*a+s), 9, s)-.09*np.sin(5*a+s*2)-.05*np.sin(11*a+s))*min(ru, rv)
    f = np.where(np.abs(y) > 8, trou(x+.2*np.sign(y), z-1.2, 4.5, 7.6, np.where(y > 0, 1.3, 2.9)), 9.); h = np.where(z > 9, trou(x+4.2, y+1.2, 6.4, 5.4, .6), 9.); return np.minimum(np.where(np.abs(y) > 8, f, 9), h)


def tole(p, Q, sd, ep=.16, leve=1.3, tuile=2.6, uv=None, cell=.3):
    """Q(u, v) -> points sur une grille parametrique ; sd < 0 dans le vide. Bord suivi, dechirure retroussee vers le dehors, epaisseur fermee."""
    (u, v), f = uv, Q; U, W = np.meshgrid(u, v, indexing='ij'); du, dv = np.median(np.diff(u)), np.median(np.diff(v)); d = sd(f(U, W))
    for _ in range(3):
        gu = (sd(f(U+du*.2, W))-d)/(du*.2); gv = (sd(f(U, W+dv*.2))-d)/(dv*.2); g2 = gu**2*1.+gv**2+1e-9; m = np.abs(d) < cell*1.15; k = np.where(m, -d/g2, 0); U = U+np.clip(k*gu, -du*.75, du*.75); W = W+np.clip(k*gv, -dv*.75, dv*.75); d = sd(f(U, W))
    P = f(U, W); a, b = f(U+du*.1, W)-P, f(U, W+dv*.1)-P; n = np.cross(a, b); n /= np.linalg.norm(n, axis=-1, keepdims=True)+1e-9
    c = P.reshape(-1, 3).mean(0); n *= np.sign(np.einsum('ijk,ijk->', n, P-V(P[..., 0].mean(), YC if abs(c[1]-YC) < 6 else c[1], 0))) if True else 1
    r = leve*np.exp(-np.maximum(d, 0)/1.1)*(.35+.65*(bruit(P, .5, 4)*.5+.5))+.1*fbm(P, .28, 3, 8); O = P+n*(r+ep/2)[..., None]; I = P+n*(r-ep/2)[..., None]
    ok = d > -cell*.3; M = ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:]; lu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, P.shape[1]//2], axis=0), axis=1))]; lv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[P.shape[0]//2], axis=0), axis=1))]
    T = np.stack(np.broadcast_arrays(lu[:, None], lv[None]), -1)/tuile; q = np.cross(O[1, 0]-O[0, 0], O[0, 1]-O[0, 0])@n[0, 0] > 0
    p.grille(O, T, masque=M, envers=not q); p.grille(I, T, masque=M, envers=q)
    F = np.pad(M, 1); i, j = np.nonzero(M); bords = []
    for (di, dj), (a0, a1) in {(-1, 0): ((0, 1), (0, 0)), (1, 0): ((1, 0), (1, 1)), (0, -1): ((0, 0), (1, 0)), (0, 1): ((1, 1), (0, 1))}.items():
        k = ~F[i+1+di, j+1+dj]; A, B = (i[k]+a0[0], j[k]+a0[1]), (i[k]+a1[0], j[k]+a1[1]); bords.append(np.stack([O[A], O[B], I[B], I[A]], 1))
    p.quads(np.concatenate(bords), tuile=tuile); return p


def rivets(p, C, N, r=.13):
    """Tetes de rivets bombees."""
    a = np.linspace(0, 2*np.pi, 7)[:-1]
    for c, n in zip(C, N): R = vers(n); K = np.stack([np.cos(a), np.sin(a), 0*a], 1)@R.T; b, m = c+K*r-n*.02, c+K*r*.6+n*r*.5; k = np.roll(np.arange(6), -1); p.quads(np.stack([b, b[k], m[k], m], 1), tuile=.6); p.quads(np.stack([np.repeat(c[None]+n*r*.62, 6, 0), m, m[k], m[k]], 1), tuile=.6)


def jonc(p, C, r, tuile=1.2, n=7):
    a = np.linspace(0, 2*np.pi, n, endpoint=False); return p.balaye(C, np.stack([r*np.cos(a), r*np.sin(a)], 1), tuile=tuile)


def torse(L):
    t = np.linspace(.0, np.pi, 124); g = np.random.default_rng(5)
    tole(L('Colosse_plastron', 'acier'), lambda x, a: peau(x, a), breche, uv=(np.linspace(*CUIR, 70), t))
    for k, (a, b, r) in enumerate(LAMES): tole(L(f'Colosse_lame{k}', 'acier'), lambda x, th, r=r, a=a: peau(x, th, r+.16*(x-a)/3), breche, uv=(np.linspace(a, b, 12), t), leve=1.1)
    j, q = L('Colosse_joncs', 'acier sombre'), L('Colosse_rivets', 'acier')
    def cercle(x, r, ep):
        C = peau(np.full(200, x), np.linspace(.02, np.pi-.02, 200), r); m = breche(C) > .5; i = np.nonzero(m)[0]
        for s in np.split(i, np.nonzero(np.diff(i) > 1)[0]+1):
            if len(s) > 5: jonc(j, C[s[::2]], ep)
    for x, r, ep in [(-20.8, .1, .34), (-14.6, .12, .16), (2.9, .16, .22)]+[(b-.05, r+.3, .15) for _, b, r in LAMES]: cercle(x, r, ep)
    for x in (-19.8, -14., -15.2, 2.1, *[b-.6 for _, b, _ in LAMES]):
        th = np.linspace(.15, np.pi-.15, 40); r = .12+next((q_+.12 for a, b, q_ in LAMES if a < x < b), 0); C = peau(np.full(40, x), th, r); N = peau(np.full(40, x), th, r+1)-C; m = breche(C) > 1.4; rivets(q, C[m], N[m]/np.linalg.norm(N[m], axis=1, keepdims=True))
    # bras de roue graves sur le plastron : couronne dentee en relief autour de la dechirure
    a = np.linspace(0, 2*np.pi, 49)[:-1]
    for th in a:
        x, y = -7.+9.3*np.cos(th), 1.2+8.8*np.sin(th); W, T = section(x); c = np.clip(-y/W, -1, 1); tt = np.arccos(np.sign(c)*np.abs(c)**(1/.72)); C = peau(np.array(x), np.array(tt), .1); N = peau(np.array(x), np.array(tt), 1.)-C; N /= np.linalg.norm(N); d = V(np.cos(th), np.sin(th), 0); d -= N*(d@N); d /= np.linalg.norm(d)
        if breche(C) > .7: q.bloc(C+N*.04, (.62, .5, .3), np.stack([d, np.cross(N, d), N], 1), b=.05, use=.02, tuile=2.)


def cotes(L):
    """Cerclages de fer sous la cuirasse, comme des cotes ; certains rompus."""
    g = np.random.default_rng(9); m = L('Colosse_cotes', 'fer rouille'); pr = np.array([[-.3, -.42], [.3, -.42], [.3, -.3], [.09, -.24], [.09, .24], [.3, .3], [.3, .42], [-.3, .42], [-.3, .3], [-.09, .24], [-.09, -.24], [-.3, -.3]])
    for x, a, b in [(-18.6, .05, 3.1), (-14.8, .05, 3.1), (-11.2, .05, 1.28), (-11.2, 1.9, 3.1), (-7.8, .05, 1.1), (-7.8, 2.1, 3.1), (-4.5, .04, 1.02), (-4.5, 2.2, 3.1), (4.6, .04, 1.42), (4.6, 1.78, 3.1), (7.8, .05, 3.1), (11.2, .05, 3.1), (14.6, .05, 3.1)]:
        t = np.linspace(a, b, max(9, int((b-a)*13))); C = peau(np.full(len(t), x), t, -.95); C[:, 0] += .12*np.sin(t*3+x)
        for e in (0, -1):
            if .3 < t[e] < 2.8: k = np.exp(-np.abs(np.arange(len(t))-(0 if e == 0 else len(t)-1))/1.6); C[:, 2] -= k*1.1; C[:, 0] += k*g.uniform(-.6, .6)
        m.balaye(C, pr, tuile=1.8, haut=(1, 0, 0))
    for y, z, x0, x1 in ((-10.6, 7.6, -19, -4.4), (10.4, 7.4, -19, -4.6), (-9.8, 7.4, 4.6, 16), (9.6, 7.8, 4.6, 16), (0, 12.6, -20, -11.), (.4, 11.6, 5, 17)): X = np.linspace(x0, x1, 12); m.balaye(np.stack([X, YC+y+.1*np.sin(X), z+.06*np.cos(X*1.7)], 1), pr*.8, tuile=1.8)


def roue_dentee(m, c, R, r, n, ep=.5, rais=6, casse=(), larg=.16, moyeu=.2):
    """Roue a dents trapezoidales, jante, rais galbes et moyeu ; casse : dents manquantes."""
    p = Piece(); pas = 2*np.pi/n; h = 2.1*np.pi*r/n*.62; ri = r*(1-larg); O = []
    for k in range(n):
        a = k*pas; f = 0 if k in casse else 1
        O += [(a, r-h*.5), (a+pas*.26, r-h*.5), (a+pas*.38, r-h*.5+h*f), (a+pas*.62, r-h*.5+h*f), (a+pas*.76, r-h*.5)]
    O = np.array(O); X = np.stack([np.cos(O[:, 0]), np.sin(O[:, 0])], 1); o, i = X*O[:, 1:], X*ri; Z = lambda q, z: np.c_[q, np.full(len(q), z)]; b = .06*ep
    G = np.stack([Z(i, -ep/2), Z(o*.985, -ep/2), Z(o, -ep/2+b), Z(o, ep/2-b), Z(o*.985, ep/2), Z(i, ep/2)]); per = np.arange(len(O)+1)*2*np.pi*r/len(O); s = np.array([0, r*larg, r*larg+b, r*larg+ep, r*larg+ep+b, 2*r*larg+ep, 2*r*larg+2*ep]); p.grille(G.transpose(1, 0, 2), np.stack(np.broadcast_arrays(per[:, None], s[None]), -1)/1.6, fu=True, fv=True)
    for k in range(rais):
        a = k*2*np.pi/rais+.2; t = np.linspace(0, 1, 7); q = a+.32*np.sin(t*np.pi); d = r*moyeu*.8+(ri-r*moyeu*.8+.03*r)*t; p.balaye(np.stack([d*np.cos(q), d*np.sin(q), 0*t], 1), np.array([[-.5, -.4], [.5, -.4], [.5, .4], [-.5, .4]])*[r*.11, ep], 1-.32*np.sin(t*np.pi), 1.6, haut=(0, 0, 1))
    p.tourne((0, 0, -ep*.8), [(0, 0), (r*moyeu*.7, 0), (r*moyeu, ep*.25), (r*moyeu, ep*1.35), (r*moyeu*.7, ep*1.6), (0, ep*1.6)], 24, 1.6); m.plus(p.pose(R, c))


def mecanisme(L):
    """Le train arrete, de part et d'autre du passage."""
    la, fe, cu = L('Colosse_roues', 'laiton vieux'), L('Colosse_axes', 'fer rouille'), L('Colosse_tuyaux', 'cuivre'); fx = rot([0, 1, 0], np.pi/2); y = YC
    def arbre(yy, z, x0, x1, r=.26): fe.plus(Piece().tourne((0, 0, 0), [(0, 0), (r, 0), (r, abs(x1-x0)), (0, abs(x1-x0))], 14, 1.4).pose(fx, (min(x0, x1), yy, z)))
    # cote de la tete : la grande roue, son pignon, la roue moyenne
    roue_dentee(la, (-4.7, y+1.2, 4.3), fx, 4.6, 58, .5, 7, (3, 4, 31)); arbre(y+1.2, 4.3, -13, -3.7, .42)
    roue_dentee(fe, (-4.7, y+7., 6.4), fx@rot([0, 0, 1], .06), 1.55, 19, .62, 0, (), .55); roue_dentee(la, (-5.75, y+7., 6.4), fx, 3.3, 46, .36, 6, (12,)); arbre(y+7., 6.4, -13, -4., .24)
    roue_dentee(la, (-4.9, y-5.75, 3.2), fx@rot([0, 0, 1], .03), 2.5, 32, .44, 5, (20, 21, 22)); arbre(y-5.75, 3.2, -11, -4.2, .22); roue_dentee(la, (-8.8, y-3.2, 6.), fx, 3.9, 50, .4, 6); roue_dentee(la, (-9.6, y+4.4, 4.6), fx, 3.6, 44, .4, 6)
    # cote du ventre : le barillet et son ressort, la fusee a chaine
    a = np.linspace(0, 2*np.pi*4.3, 210); r = 3.05-1.95*(a/a[-1])**.8; R = lambda q: np.stack([q[:, 2]+4.5, y-1.6+q[:, 0], 3.9+q[:, 1]], 1)
    C = np.stack([r*np.cos(a), r*np.sin(a), 0*a+.1], 1); L('Colosse_ressort', 'acier sombre').balaye(R(C), [(-.42, -.045), (.42, -.045), (.42, .045), (-.42, .045)], tuile=1.4, haut=(1, 0, 0))
    la.plus(Piece().tourne((0, 0, 0), [(0, .55), (3.4, .55), (3.55, .3), (3.55, -.42), (3.75, -.42), (3.75, 1.7), (3.55, 1.7), (3.55, .8), (0, .8)][::-1], 60, 1.6).pose(fx, (4.7, y-1.6, 3.9))); roue_dentee(la, (6.6, y-1.6, 3.9), fx, 4.3, 60, .4, 0, (8, 9), .14); arbre(y-1.6, 3.9, 3.9, 13, .4)
    z = np.linspace(0, 3.4, 60); ra = 2.2-1.3*z/3.4+.07*np.sin(z*2*np.pi/.34); la.plus(Piece().tourne((0, 0, 0), np.c_[np.r_[0, ra, 0], np.r_[0, z, 3.4]], 30, 1.6).pose(fx, (4.1, y+5.9, 3.7))); arbre(y+5.9, 3.7, 3.5, 12, .25)
    roue_dentee(la, (8., y+5.9, 3.7), fx, 3., 42, .36, 6)
    tour = np.linspace(0, 2*np.pi, 10)
    def maillon(c, d, h): L('Colosse_chaine', 'fer rouille').balaye(c+.24*np.cos(tour)[:, None]*d+.12*np.sin(tour)[:, None]*h, [(-.035, -.035), (.035, -.035), (.035, .035), (-.035, .035)], bouts=False, tuile=.8)
    def chaine(A, B, fl):
        n = int(np.linalg.norm(B-A)/.34)+1; t = np.linspace(0, 1, n); C = A+(B-A)*t[:, None]; C[:, 2] -= fl*4*t*(1-t); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True)
        for k in range(n): h = np.cross(D[k], [1., .13, 0]); h /= np.linalg.norm(h)+1e-9; maillon(C[k], D[k], h if k % 2 else np.cross(D[k], h))
    chaine(V(4.7, y+4.6, 5.2), V(4.7, y+1.5, 5.7), .5)
    for x, yy, z0, z1 in ((-3.3, y-8.2, 9.8, 5.2), (3.5, y+9., 9.4, 3.4), (-2.4, y+3.4, 13.4, 9.6)): chaine(V(x, yy, z0), V(x+.1, yy, z1), 0); fe.plus(Piece().tourne((0, 0, 0), [(0, -1.5), (.42, -1.5), (.46, -1.42), (.46, -.25), (.2, -.05), (0, 0)], 16, 1.2).pose(None, (x+.1, yy, z1-.1)))
    # tuyaux le long des cotes
    for k, (x, s, r) in enumerate([(-6.1, -1, .2), (-6.6, -1, .13), (6., -1, .18), (6.4, 1, .2), (-6.2, 1, .17), (7., 1, .12), (9.6, -1, .26), (-10., 1, .26)]):
        t = np.linspace(.03, 1.35, 22); t = t if s < 0 else np.pi-t; C = peau(np.full(22, x), t, -1.75-.2*(k % 3)); C[:, 0] += .5*np.sin(np.linspace(0, 5, 22)+k); jonc(cu, C, r, 1.4, 9)
    for k, z in enumerate((9.3, 8.7)): X = np.linspace(-19, -5, 14); jonc(cu, np.stack([X, y-7.5-k+.3*np.sin(X*.6), z+.25*np.sin(X*.9+k)], 1), .22, 1.4, 9)
    return [(-4.7, y+1.2, 4.3)]


def epauliere(L, cx, s):
    """Quatre lames bombees emboitees, au sud (s = -1) ou au nord (s = 1)."""
    for k in range(4):
        r = 1.-.085*k; c = V(cx, YC+s*(11.6+1.75*k), 3.4-.35*k); R = V(6.4*r, 3.4, 7.6*r)
        f = lambda a, b, c=c, R=R: c+np.stack([R[0]*np.cos(a)*np.cos(b)**.6, s*R[1]*np.sin(b)*np.ones_like(a), R[2]*np.sin(a)*np.cos(b)**.6], -1)
        def sd(P, c=c, k=k): x = P[..., 0]-c[0]; return 9-0*x if k != 1 else np.hypot((x-2.6)/1.5, (P[..., 2]-c[2]-5.4)/1.1)*1.3-1.3-.25*np.sin(6*np.arctan2(P[..., 2]-c[2]-5.4, x-2.6))
        tole(L(f'Colosse_epauliere_{"sn"[s > 0]}', 'acier'), f, sd, uv=(np.linspace(-.35, np.pi+.35, 44), np.linspace(-.05, 1.12, 12)), leve=.5); a = np.linspace(-.35, np.pi+.35, 40); jonc(L('Colosse_joncs', 'acier sombre'), f(a, 0*a-.05), .2)


def cuisse(L):
    """Bassin, tassettes, et cuisse gauche rompue au genou : tringles et pignon a nu."""
    for k in range(3): a = 17.3+2.2*k; tole(L('Colosse_tassettes', 'acier'), lambda x, t, k=k, a=a: peau(x, t, .55-.35*k+.1*(x-a)), lambda P, k=k: np.where(P[..., 2] > 5, np.abs(P[..., 1]-YC-.6)-(.3+.9*k)-.4*np.abs(np.sin(P[..., 0]*2.1)), 9.), uv=(np.linspace(a, a+2.7, 9), np.linspace(0, np.pi, 90)), leve=.5)
    c = lambda x: np.stack([x, YC+6.6+.02*(x-20), 3.1-.012*(x-20)], -1)
    f = lambda x, t: c(x)+np.stack([0*x, np.cos(t)*np.interp(x, [20, 30, 44], [5.2, 4.7, 3.8]), np.sin(t)*np.interp(x, [20, 30, 44], [5.6, 4.9, 4.])], -1)
    def sd(P): t = np.arctan2(P[..., 2]-3, P[..., 1]-YC-6.8); return 41.4-P[..., 0]+1.5*np.sin(3*t+1)+.8*np.sin(8*t)+.4*np.sin(17*t)
    tole(L('Colosse_cuisse', 'acier'), f, sd, uv=(np.linspace(21, 44.5, 64), np.linspace(-.5, np.pi+.5, 40)), leve=1.)
    for x in (24.5, 31., 37.): t = np.linspace(-.4, np.pi+.4, 34); jonc(L('Colosse_joncs', 'acier sombre'), f(np.full(34, x), t)*[1, 1, 1]+V(0, 0, .12), .24)
    fe = L('Colosse_axes', 'fer rouille')
    for dy, dz, l, r in ((-1.6, 1.4, 44.8, .42), (1.4, 1.8, 46.4, .36), (0, -.4, 47.6, .55), (2.2, -.6, 43.6, .3)): X = np.linspace(30, l, 9); C = c(X)+V(0, dy, dz); C[:, 2] -= .9*lisse(41, 49, X); jonc(fe, C, r, 1.6, 10)
    roue_dentee(L('Colosse_roues', 'laiton vieux'), c(np.array(42.6))+V(0, 0, .2), rot([0, 1, 0], np.pi/2+.12), 2.6, 30, .5, 5, (4, 5))


def jambe(P):
    """Jambe pliee, agrandie depuis la hanche et basculee pour que le talon touche terre."""
    H = V(18., -19.5, 1.); R = rot([0, 1, 0], np.radians(7.)); return (corps(P)+V(0, 0, 1.2)-H)@R.T*1.6+H


def soleret(L, x, y):
    """Pied en lames articulees, du talon a la pointe."""
    p = L('Colosse_pied', 'acier'); t = np.linspace(-.25, np.pi+.25, 26)
    for k in range(8):
        a, b = x-4.5+2.7*k, x-4.5+2.7*k+3.3; u = np.linspace(0, 1, 5); X = a+(b-a)*u; h = np.interp(X, [x-5, x-1, x+4, x+12, x+19], [6.4, 8.2, 6.2, 3.6, 1.1])+.28*(1-u); w = np.interp(X, [x-5, x, x+10, x+19], [3.7, 4.5, 4.6, 1.5])+.22*(1-u)
        P = np.stack([np.broadcast_to(X[:, None], (5, 26)), y+w[:, None]*np.cos(t), -.3+h[:, None]*np.abs(np.sin(t))**.8*np.sign(np.sin(t))], -1); p.grille(P, np.stack(np.broadcast_arrays(X[:, None]/2.6, t[None]*1.6), -1), envers=True)
        jonc(L('Colosse_joncs', 'acier sombre'), P[0], .16)


def epee(L, x, y, z0=0., e=1., ax=(.09, .06, 1.)):
    """Lame plantee, z0 hauteur de l'origine, e echelle."""
    ax = V(*ax); R = vers(ax, V(0, 1, 0)); la = Piece(); z = np.linspace(-1.5, 21.5, 34); w = np.interp(z, [-1.5, 3, 21.5], [.75, 1.0, 1.22]); br = 1-.22*np.clip(fbm(np.c_[z*0, z*0, z], .9, 2, 3)-.15, 0, 1)*2
    pr = lambda w, e: np.array([[-w, 0], [-w*.62, -e], [-w*.2, -e], [-w*.12, -e*.45], [w*.12, -e*.45], [w*.2, -e], [w*.62, -e], [w, 0], [w*.62, e], [w*.2, e], [w*.12, e*.45], [-w*.12, e*.45], [-w*.2, e], [-w*.62, e]])
    P = np.stack([np.c_[pr(a*b, .2), np.full(14, h)] for a, b, h in zip(w, br, z)]); la.grille(P, np.stack(np.broadcast_arrays(np.linspace(0, 2, 15)[None], z[:, None]/2.4), -1), fv=True, envers=True); L('Colosse_epee', 'acier').plus(la.pose(R, (x, y, z0), e))
    g = Piece(); t = np.linspace(-1, 1, 21); g.balaye(np.stack([t*4.1, 0*t, 21.9+.75*np.abs(t)**2.4], 1), [(-.3, -.32), (.3, -.32), (.38, 0), (.3, .32), (-.3, .32), (-.38, 0)], 1-.35*np.abs(t)+.5*np.exp(-((np.abs(t)-1)/.06)**2), 1.6, haut=(0, 0, 1)); g.tourne((0, 0, 21.4), [(0, 0), (1.35, 0), (1.45, .4), (1.2, .95), (.6, 1.2)], 20, 1.6)
    zs = np.linspace(22.4, 27.8, 40); g.tourne((0, 0, 0), np.c_[.42+.05*np.sin(zs*9)+.08*np.exp(-((zs-25)/.8)**2), zs], 14, 1.2); g.tourne((0, 0, 28.9), [(1.3*np.sin(a)*(1+.05*np.cos(6*a)), -1.3*np.cos(a)) for a in np.linspace(0, np.pi, 14)], 20, 1.6); L('Colosse_garde', 'acier sombre').plus(g.pose(R, (x, y, z0), e))


def pieces(L, chemin):
    """Pieces d'armure existantes, posees dans la scene, et le bras droit etendu sur le marche."""
    from colosse_jambe import harnois      # ce module importe les outils definis plus haut
    d = np.load(chemin); g = {}
    def pose(n, f, miroir=False, suffixe=''):
        A = d[n].astype(float); P = f(A[..., :3].reshape(-1, 3)).reshape(-1, 3, 3); U = A[..., 3:]; k = [0, 2, 1, 1] if miroir else [0, 1, 2, 2]; L(f'Colosse_{n}{suffixe}', 'cinder '+n).quads(P[:, k], U[:, k]); return P.reshape(-1, 3)
    for n in ('Helm', 'Gorget', 'Belt'): pose(n, lambda P, n=n: corps(P)*(1, 1, 1)+V(0, 0, {'Helm': 2.2, 'Belt': -.6, 'Gorget': 0}[n]))
    J = jambe(d['LegRight'][..., :3].astype(float).reshape(-1, 3)); k = J[np.argmax(J[:, 2])]; i = J[:, 0] > J[:, 0].max()-6; soleret(L, J[i, 0].mean(), J[i, 1].mean()); b, ax = V(k[0]+3.2, k[1]*.5+J[:, 1].mean()*.5, k[2]-16.), V(-.2, -.05, 1.); epee(L, *b, 1.5, ax); harnois(L, b, ax); print('genou', k.round(1), 'talon', J[i].mean(0).round(1), J[i, 2].min().round(1)); pose('Leg', lambda P: corps(P)+V(3., -2., 0)); pose('Mail', lambda P: corps(P)+V(10.6, .3, .8))
    e = V(-13.5, YC+15.5, 0); R = rot(UP, 1.72)      # bras gauche jete vers le nord, au-dessus des toits
    def gauche(P): Q = corps(P)-V(-12., YC+14.2, 0); return Q@R.T+e
    B = [pose('Arm', gauche), pose('Fist', gauche)]
    pose('Rerebrace', lambda P: corps(P)+V(0, -.6, -.6)); m = lambda P: (corps(P)-V(3.4, YC+15.5, 0))*(1, -1, 1)
    r = rot(UP, -np.pi/2+.12); B.append(pose('Fist', lambda P: m(P)@r.T+V(-12.2, YC-32.6, .1), True, '_droit'))
    t = np.linspace(0, 1, 16)      # humerus : verins et tuyaux dans la coque ouverte
    for k, (a, b, q, mat) in enumerate([((-13., -14.5, 3.6), (-12.4, -34.6, 2.7), 1.5, 'fer rouille'), ((-10.8, -15, 5.2), (-10.6, -33.4, 4.2), .55, 'cuivre'), ((-15., -15, 4.8), (-14.2, -33.6, 4.1), .6, 'acier sombre'), ((-12.8, -14.6, 6.4), (-12.4, -33, 5.2), .42, 'cuivre')]):
        A, C = V(*a)+V(0, YC, 0), V(*b)+V(0, YC, 0); D = A+(C-A)*t[:, None]; D[:, 2] += .25*np.sin(t*9+k); p = L('Colosse_verins', mat); jonc(p, D, q, 1.8, 12 if q > 1 else 9)
        if q > 1: [p.plus(Piece().tourne((0, 0, 0), [(q, 0), (q*1.22, .1), (q*1.22, .7), (q, .8)], 20, 1.6).pose(vers(C-A), D[i])) for i in (2, 6, 10, 13)]
    return dict(gauche=[np.min(np.concatenate(B[:2]), 0).tolist(), np.max(np.concatenate(B[:2]), 0).tolist()], droite=[B[2].min(0).tolist(), B[2].max(0).tolist()])


def fait(L, chemin):
    torse(L); cotes(L); mecanisme(L); epauliere(L, -15.6, -1); epauliere(L, -15.6, 1); cuisse(L); return pieces(L, chemin)


if __name__ == '__main__':
    from forme import Lot
    L = Lot(); print(fait(L, 'sortie/faubourgs/cinder.npz')); L.ecrit('sortie/faubourgs/colosse.vmsh'); print({k[0]: p.tris() for k, p in L.o.items()})
