"""La Brume : lande ou le Roi-Songe est tombe, corde tendue le long du chemin, cabane du gardien, dormeurs et troupeau. Usage : python brume.py dossier_sortie reperes.json"""
import json
import sys
import numpy as np
import terrain
import abbaye
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot
from maconnerie import bardeaux

V = lambda *a: np.array(a, float)
YC, CX, CLX, CLY = -30., -9.2, 2.3, 2.6      # cabane : centre et demi-dimensions
SOL = .16
PIQUETS, TOMBE, ECART = np.arange(-62, 87, 4.), 38., 1.95
GRAVES = (-54., -42., -22., -10.)            # piquets de la chanson, deux vers chacun
YL = 45.                                     # les deux couchettes
# Creux du dieu, couche sur le flanc, la tete au nord : (points, rayon), x compte depuis le chemin.
CORPS = [([(-14.5, 21.5), (-14.8, 21.)], 2.9), ([(-16.5, 16.), (-18.2, 10.5), (-17.5, 5.)], 3.9), ([(-17.5, 5.), (-11., 1.)], 2.3), ([(-11., 1.), (-16.5, -4.5)], 1.6), ([(-15.5, 15.5), (-9.8, 12.5), (-12., 9.)], 1.15)]


def axe(y):
    y = np.asarray(y, float); return (2.6*np.sin(y/19+.6)+1.1*np.sin(y/8.3))*lisse(94, 70, np.abs(y))


CAB = float(axe(YC))+CX


def cabane(x, y, m=0.): return (np.abs(x-CAB) < CLX+m) & (np.abs(y-YC) < CLY+m)


def creux(x, y):
    """1 au fond de l'empreinte, 0 dehors."""
    x = x-axe(10.); r = np.zeros(np.shape(x))
    for P, w in CORPS:
        for a, b in zip(P[:-1], P[1:]):
            a, b = V(*a), V(*b); d = b-a; t = np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/(d@d), 0, 1); e = np.hypot(x-a[0]-t*d[0], y-a[1]-t*d[1]); r = np.maximum(r, lisse(w+.7, w-1.1, e))
    return r


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); al = np.abs(x-axe(y))
    h = .04*np.cos(np.clip(al/2.7, -1, 1)*np.pi/2)-.05*np.exp(-((al-.82)/.2)**2)+.018*fbm(p, 1.7, 3, 4)
    h = h+lisse(2.4, 9, al)*(.1+.16*fbm(p, .42, 4, 5)+.5*fbm(p, .09, 3, 8))+lisse(24, 70, al)*(3.5*fbm(p, .03, 3, 9)+1.6)
    c = creux(x, y); h = h-.85*c+.16*np.exp(-((c-.12)/.13)**2)*(c > 0)
    return np.where(cabane(x, y, .5), .02, h)


H = lambda x, y: float(hauteur(x, y))
terrain.axe, terrain.hauteur = axe, hauteur
import route, auberge
route.H = H; route.axe = axe; abbaye.H = H


def au(y, d): return float(axe(y))+d


LITS = (9.6, 10.95)   # ecart des deux couchettes a l'axe


PASSAGE = np.array([(1.3, 38.2), (4.4, 39.3), (7.2, 41.5), (9.4, 43.1)])   # ecart a l'axe, position


def trace(x, y):
    """Passage de la charrette des deux soeurs, du piquet tombe aux couchettes : 1 au milieu, 0 dans l'herbe intacte."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); d = np.full(x.shape, 9.); P = np.stack([x-axe(y), y], -1)
    for a, b in zip(PASSAGE[:-1], PASSAGE[1:]): v = b-a; t = np.clip((P-a)@v/(v@v), 0, 1); d = np.minimum(d, np.linalg.norm(P-a-t[..., None]*v, axis=-1))
    return lisse(1.1, .6, d)


def relief(L):
    x = np.r_[np.arange(-260, -60, 25), np.arange(-60, -30, 3), np.arange(-30, -4, .5), np.arange(-4, 4, .27), np.arange(4, 30, .55), np.arange(30, 60, 3), np.arange(60, 261, 25)]
    y = np.r_[np.arange(-260, -110, 25), np.arange(-110, -84, 3), np.arange(-84, 92, .6), np.arange(92, 130, 3), np.arange(130, 261, 25)]
    X, Y = np.meshgrid(x, y, indexing='ij'); X = X+axe(Y)*np.exp(-(X/26)**2); Q = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); al = np.abs(X-axe(Y))
    v = np.maximum(lisse(2.3, 1.2, al+fbm(p, .7, 3, 31)*.7), .62*trace(X, Y)); bo = np.clip(np.exp(-((al-.82)/.3)**2)*.8+lisse(.12, .5, fbm(p, .28, 3, 35))*.6+.35*creux(X, Y), 0, 1); c = np.stack([np.ones_like(v), v, bo], -1)
    m = ~cabane((X[:-1, :-1]+X[1:, 1:])/2, (Y[:-1, :-1]+Y[1:, 1:])/2, -.5); bx = [0, *np.searchsorted(x, (-30, 0, 30)), len(x)-1]; by = [0, *np.searchsorted(y, (-50, -15, 20, 55)), len(y)-1]
    for i in range(4):
        for j in range(5): s = (slice(bx[i], bx[i+1]+1), slice(by[j], by[j+1]+1)); L(f'Terrain_{i}{j}', 'sol').grille(np.stack([X, Y, Q], -1)[s], p[s][..., :2]/2.2, c[s], masque=m[bx[i]:bx[i+1], by[j]:by[j+1]])


def toron(L, P, r=.019, nom='Corde', pas=.026):
    """Corde a trois torons le long de P, tordue d'un tour tous les 26 cm."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(4, int(s[-1]/pas)); t = np.linspace(0, s[-1], n); C = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1); a = np.linspace(0, 2*np.pi, 12, endpoint=False)
    L(nom, 'jute').balaye(C, np.stack([np.cos(a), np.sin(a)], 1)*(r*(1+.15*np.cos(3*a)))[:, None], tuile=.25, bouts=False, tour=t/.3*2*np.pi)


def tours(L, c, r, n, z0, d=.019, nom='Corde_noeuds'):
    a = np.linspace(0, 2*np.pi*n, 24*n); toron(L, np.stack([c[0]+(r+.004*np.sin(3*a))*np.cos(a), c[1]+(r+.004*np.sin(3*a))*np.sin(a), z0+a/(2*np.pi)*d*1.9], 1), d*.95, nom, .02)


def corde(L):
    """Piquets a droite du chemin et corde qui pend de l'un a l'autre ; un piquet est tombe et la corde traine."""
    g = np.random.default_rng(14); T, G, R = [], [], []
    for k, y in enumerate(PIQUETS):
        x = au(y, ECART); z = H(x, y); h = 1.08+g.uniform(-.05, .07); large = .15 if y in GRAVES else .1; p = Piece()
        if y == TOMBE:
            b, c = V(x+.1, y-.1, z+.06), V(x+1.2, y-.55, H(x+1.2, y-.55)+.07); L('Piquets', 'bois').poutre(b, c, .1, .1, s=k); T.append((b+c)/2+UP*.06); R.append(True); continue
        d = V(g.normal(0, .035), g.normal(0, .035), 1.)
        if y in GRAVES:   # face equarrie vers le chemin
            L('Piquets_graves', 'bois pale').bloc((x, y, z+.45), (large, .24, 1.72), b=.012, use=.006, s=k, tuile=1.5, fil=2); G.append(dict(c=[x-large/2-.001, y, z+.6], n=[-1, 0, 0], u=[0, 0, 1]))
        else: L('Piquets', 'bois').poutre((x, y, z-.4), V(x, y, z)+d*h, large, large, use=.01, s=k)
        q = V(x, y, z)+d*(h-.14); T.append(q); R.append(False); tours(L, q-UP*.03, large*.74 if y not in GRAVES else .155, 3, q[2]-.05)
    for k in range(len(T)-1):
        a, b = T[k], T[k+1]; t = np.linspace(0, 1, 40); P = a+(b-a)*t[:, None]; P[:, 2] -= (.17+.13*g.random())*4*t*(1-t)
        if R[k] or R[k+1]:   # la corde descend et suit le sol
            P = a+(b-a)*t[:, None]; w = t if R[k] else 1-t; so = np.array([H(*q[:2]) for q in P])+.03; P[:, 2] = so+(max(a[2], b[2])-so)*np.clip((w-.45)/.55, 0, 1)**2.2; P[:, 0] += .22*np.sin(t*8)*(1-w)
        toron(L, P)
    d = T[-1]; toron(L, np.array([d, d+V(-.12, .03, -.2), d+V(-.14, .05, -.55), d+V(-.1, .02, -.72)])); return T, G


def poteau(L):
    """Poteau de l'ordonnance, ou commence la corde."""
    y = -65.; x = au(y, 2.15); z = H(x, y); b = L('Poteau', 'bois'); b.poutre((x, y, z-.5), (x+.03, y, z+2.35), .15, .15, s=3); R = rot(UP, -.75); f = Piece(); e = Piece()
    for k in range(4): e.bloc((0, -.1, 1.27+.19*k), (.86, .035, .187), rot([0, 1, 0], (.004, -.004, .003, -.005)[k]), b=.006, use=.006, s=k, tuile=1.5, fil=0)
    f.poutre((-.3, -.06, 1.15), (-.3, -.06, 1.98), .05, .04); f.poutre((.3, -.06, 1.15), (.3, -.06, 1.98), .05, .04)
    for s in (-1, 1): f.bloc((s*.27, -.1, 2.17), (.62, .42, .03), rot([0, 1, 0], s*.42), b=.006, use=.008, s=9+s, tuile=1.5, fil=0)
    L('Planches_edit', 'bois pale').plus(e.pose(R, (x, y, z))); b.plus(f.pose(R, (x, y, z))); toron(L, np.array([(x, y, z+.95), (x+.02, -63.5, z+.62), (au(-62., ECART), -62., H(au(-62., ECART), -62.)+.95)])); tours(L, (x, y), .115, 4, z+.9)
    return dict(c=(R@V(0, -.121, 1.56)+[x, y, z]).tolist(), n=(R@V(0, -1, 0)).tolist(), u=[0, 0, 1])


def couvrir(d, grain, fin=1):
    """Couverture jetee sur le dormeur : hauteurs du corps, elargies puis adoucies, et plis."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    X, Y = np.meshgrid(np.linspace(-.72, .7, 40), np.linspace(-1.18, .42, 44), indexing='ij'); P = np.concatenate([d['etoffe_p'].reshape(-1, 3), d['corps_EchoRodeur_p'].reshape(-1, 3)]); Z = np.zeros(X.shape); i = np.clip(((P[:, 0]+.72)/1.42*39).round().astype(int), 0, 39); j = ((P[:, 1]+1.18)/1.6*43).round().astype(int); k = (j >= 0) & (j < 44) & (np.abs(P[:, 0]) < .5)
    np.maximum.at(Z, (i[k], j[k]), P[k, 2]); Z = gaussian_filter(maximum_filter(Z, 5), 1.35); Z = np.maximum(Z, .0); p = np.stack([X, Y, 0*X+grain*2.3], -1); bord = np.minimum(np.minimum(X+.72, .7-X), Y+1.18); pli = np.abs(bruit(np.stack([X*1.4+.5*bruit(p, 2.5), Y*3.2, 0*X+grain], -1), 2.4))
    Q = np.stack([X+.05*bruit(p, 2.1, 1), Y+.05*bruit(p, 2.1, 2), Z+.022+.05*(.45-pli)*lisse(0, .12, Z+.03)+.03*lisse(.3, 0, bord)*(1+bruit(p, 6))-.05*lisse(.05, 0, bord)+.035*np.exp(-((Y-.36)/.045)**2)], -1); Q[..., 1] += .07*bruit(np.stack([X*2.2, 0*X+grain, 0*X], -1), 1.3)*lisse(.1, .42, Y)
    if fin > 1:   # reechantillonnage lisse, puis plis casses
        from scipy.ndimage import zoom
        Q = np.stack([zoom(Q[..., k], fin, order=3) for k in range(3)], -1); X, Y = Q[..., 0], Q[..., 1]
    q = np.stack([X*2.2+.35*bruit(np.stack([X, Y, 0*X+grain], -1), 3.), Y*5.5, 0*X+grain*1.7], -1); a = 1-np.abs(bruit(q, 1.6)); q2 = np.stack([X*6+Y*3, Y*5-X*2, 0*X+grain], -1); b2 = 1-np.abs(bruit(q2, 1.9)); Q[..., 2] += (.02 if fin > 1 else .012)*(a**3-.35)+(.011*(b2**3-.35) if fin > 1 else 0); return Q, np.stack([X, Y], -1)/1.6


def capuche(d, grain, fin=1):
    """Capuche redrapee depuis l'arriere du crane : les anneaux s'arretent net au bord du visage, ourlet compris."""
    P = np.unique(np.round(d['etoffe_p'].reshape(-1, 3), 4), axis=0); P = P[P[:, 1] > .5]; c = P[P[:, 1] > .6].mean(0); D = P-c; l = np.linalg.norm(D, axis=1); D = D/l[:, None]
    A, B = np.meshgrid(np.linspace(0, 2*np.pi, 40), np.linspace(.1, 1.7, 20), indexing='ij'); E = np.stack([np.sin(B)*np.cos(A), np.cos(B), np.sin(B)*np.sin(A)], -1).reshape(-1, 3); vide = 1/(1+np.exp((E@D.T-1)/.02).sum(-1)); F = (E*(vide**3)[:, None]).sum(0); F /= np.linalg.norm(F)   # direction la moins couverte : le visage
    X = np.cross([0, 1, 0], F); X /= np.linalg.norm(X); Y = np.cross(F, X); n, m = (48, 30) if fin == 1 else (96, 60); A, B = np.meshgrid(np.linspace(0, 2*np.pi, n+1), np.linspace(.02, 1, m), indexing='ij'); b = B*(np.pi-.72); E = -F*np.cos(b)[..., None]+(X*np.cos(A)[..., None]+Y*np.sin(A)[..., None])*np.sin(b)[..., None]
    w = np.exp((E@D.T-1)/.05); r = np.clip((w*l).sum(-1)/w.sum(-1), .09, .19); q = np.stack([np.cos(A)*1.6+grain, np.sin(A)*1.6, b*1.3], -1); g = (1-np.abs(bruit(q, 1.3)))**3; h = (1-np.abs(bruit(q*[1, 1, 2.6], 2.1, 3)))**3; k = np.sin(b)**.5
    r = r+.014+(.013*(g-.3)+(.005*(h-.3) if fin > 1 else 0))*k+.008*np.exp(-((B-.985)/.02)**2); print('visage', F.round(2)) if fin > 1 else None; return c+E*r[..., None], np.stack([A*.13, b*.16], -1)/.8, None


def epaules(d, grain, fin=1):
    """Epaules et col de la capuche : enveloppe tendue sur les hauteurs du corps, retombant sur la paillasse, avec des plis."""
    from scipy.ndimage import gaussian_filter
    P = np.concatenate([d['etoffe_p'].reshape(-1, 3), d['corps_EchoRodeur_p'].reshape(-1, 3)]); P = P[(P[:, 1] > .1) & (P[:, 1] < .64) & (np.abs(P[:, 0]) < .34)]; P = P[::3]
    n, m = (34, 26) if fin == 1 else (68, 52); X, Y = np.meshgrid(np.linspace(-.44, .42, n), np.linspace(.12, .7, m), indexing='ij'); Z = np.full(X.shape, -.12)
    for i in range(n): Z[i] = np.maximum(Z[i], (P[:, 2]-((X[i][:, None]-P[:, 0])**2+(Y[i][:, None]-P[:, 1])**2)/.07).max(1))
    Z = gaussian_filter(np.maximum(Z, -.12), 1.2*fin); q = np.stack([X*7+grain, Y*3+X*2, 0*X], -1); g = (1-np.abs(bruit(q, 1.2)))**3; h = (1-np.abs(bruit(q*[2.3, 2.6, 1], 1.7, 3)))**3
    return np.stack([X, Y, Z+.012+.017*(g-.35)+(.006*(h-.35) if fin > 1 else 0)], -1), np.stack([X, Y], -1)/.8, None


def dormeur(L, d, x, y, a, s, couvert=True, e=1., z=None, mat='couverture', bord=False, fin=1):
    """Corps couche ; sous une couverture, seuls la tete et les bras restent."""
    m = -1. if s % 2 else 1.; T = (x, y, (H(x, y) if z is None else z)-.02); R = rot(UP, a)
    for cle, nom, ma in (('corps_EchoRodeur', 'Dormeurs', 'corps EchoRodeur'), ('etoffe', 'Dormeurs_capuche' if couvert else 'Dormeurs_robe', 'capuche' if couvert else 'etoffe')):
        p, u = d[cle+'_p'], d[cle+'_u']; k = p[..., 1].max(1) > .34 if couvert else np.ones(len(p), bool)
        if e < 1: k = k & (p[..., 0].max(1) < .5)
        p, u = p[k]*[m, 1, 1], u[k]
        if m < 0: p, u = p[:, ::-1], u[:, ::-1]
        if cle == 'etoffe' and couvert:
            K, Ku, _ = epaules(d, s*.9, fin); L(nom+f'_{int((y+90)//45)}', ma).plus(Piece().grille(K*[m, 1, 1], Ku+s*.21, envers=m < 0).pose(R, T, e)); K, Ku, _ = capuche(d, s*.7, fin); L(nom+f'_{int((y+90)//45)}', ma).plus(Piece().grille(K*[m, 1, 1], Ku+s*.13, envers=m < 0).pose(R, T, e)); continue
        q = Piece().quads(p[:, [0, 1, 2, 2]], u[:, [0, 1, 2, 2]]); L(nom+f'_{int((y+90)//45)}', ma).plus(q.pose(R, T, e))
    if couvert:
        Q, U = couvrir(d, s*1.7, fin); q = Piece().grille(Q*[m, 1, 1], U+s*.37, envers=m < 0); W = np.concatenate(q.q); q.pose(R, T, e)
        if z is None or bord:   # le bord suit la terre
            for w, b in zip(q.q, [W]): bas = np.clip(1-b[..., 2]/.12, 0, 1); w[..., 2] += bas*(hauteur(w[..., 0], w[..., 1])-(T[2]+.02))
            if bord:   # la couverture passe par-dessus la paillasse et les branchages
                for w, b in zip(q.q, [W]): k = np.abs(b[..., 0])*e, np.abs(b[..., 1]*e+.02); w[..., 2] = np.maximum(w[..., 2], z-.475+.36+.05*lisse(.8, .66, k[0])*lisse(1.2, 1.06, k[1])+.145*lisse(.5, .4, k[0])*lisse(1.12, 1., k[1]))
        L('Couche', mat).plus(q)


def mouton(L, x, y, a, s):
    """Bete endormie, laine de plusieurs annees : masse affaissee, meches enroulees jusqu'au sol."""
    g = np.random.default_rng(900+s); e = g.uniform(.88, 1.1); R = rot(UP, a); T = V(x, y, H(x, y)); o = s*3.7
    def forme(u, v):
        """u tour, v du sol (0) au dos (1)."""
        c = np.cos(v*np.pi/2)**.62; P = np.stack([.86*np.cos(u)*c, .56*np.sin(u)*c, .74*np.sin(v*np.pi/2)**.8], -1); P[..., 2] *= 1-.16*np.cos(u)*c+.07*np.sin(2*u+o); q = P*2.2+o; N = P/np.array([.86, .56, .74])**2; N /= np.linalg.norm(N, axis=-1, keepdims=True)+1e-6
        gros = np.abs(bruit(q, 2.4, 3)); fin = np.abs(bruit(q, 7., 4)); return P*(1+.1*bruit(q, .8, 2))[..., None]+N*(.055*(.5-gros)+.03*(.5-fin))[..., None], N
    u, v = np.meshgrid(np.linspace(0, 2*np.pi, 97), np.linspace(-.04, 1, 34), indexing='ij'); P, _ = forme(u, np.maximum(v, 0)); P[..., 2] += np.minimum(v, 0)*2.5; P[-1] = P[0]; m = L('Moutons', 'laine'); m.plus(Piece().grille(P, np.stack([u*.9, v*1.3], -1)*1.4).pose(R, T, e))
    n = 900; u = g.uniform(0, 6.283, n); v = g.beta(1.1, 1.5, n)*.97; B, N = forme(u, v); l = g.uniform(.06, .13, n)*(1.3-.6*v); tg = np.stack([-np.sin(u), np.cos(u), 0*u], -1); tb = -UP+N*.35; w = tg*g.uniform(.006, .013, n)[:, None]; C = [B-N*.03]; o1 = g.uniform(-1, 1, n)
    for k in range(1, 4): C.append(C[-1]+(N*(.45-.33*k)+tb*.62*k/1.6+tg*(o1*np.cos(k*1.7))[:, None]*.4)*(l/3)[:, None]); C[-1][:, 2] = np.maximum(C[-1][:, 2], .012)
    lr = (1, 1.25, .95, .12); q = Piece()
    for k in range(3): A, D = C[k], C[k+1]; q.quads(np.stack([A-w*lr[k], D-w*lr[k+1], D+w*lr[k+1], A+w*lr[k]], 1), np.stack(np.broadcast_arrays(np.array([[0, k], [0, k+1], [.4, k+1], [.4, k]])[None]*.25+g.random((n, 1, 2)), np.zeros((n, 4, 2))))[0])
    L('Meches_laine', 'laine').plus(q.pose(R, T, e))
    f = Piece(); t = np.linspace(0, 1, 9); ch = np.stack([.66+.13*np.sin(t*np.pi/2)+.27*t**1.5, .12*t*np.sin(s), .36+.3*np.sin(t*np.pi*.62)-.16*t**2.2], 1); pr = np.linspace(0, 2*np.pi, 10, endpoint=False); f.balaye(ch, np.stack([.105*np.cos(pr), .12*np.sin(pr)], 1), np.interp(t, [0, .3, .55, .8, .94, 1], [1, 1.02, .8, .62, .52, .3]), tuile=.5)
    for c in (-1, 1): h = np.linspace(0, 1, 5); f.balaye(np.stack([.87-.04*h, c*(.07+.17*h), .62-.08*h**2], 1), [(.034, 0), (0, .011), (-.034, 0), (0, -.011)], np.array([.7, 1, 1, .75, .15]), tuile=.5)
    L('Tetes', 'cuir').plus(f.pose(R, T, e))


def gardien(L):
    """Cabane du gardien : murs de pierre seche, toit de bardeaux, porte ouverte sur le chemin."""
    x0, x1, y0, y1 = CAB-CLX, CAB+CLX, YC-CLY, YC+CLY; ep = .46; e = ep/2; b = L('Cabane_bois', 'bois'); pente = .82; zm = 2.46; zf = zm+pente*(CLX)
    pignon = lambda u: zm-.05+pente*(CLX-np.abs(np.asarray(u)-CLX+e))
    abbaye.Mur(L, 'Cabane', (x1-e, y0), (x1-e, y1), zm, [(1.72, 2.78, SOL-.1, 2.0, 0)], ep, graine=1, pas=.22)
    abbaye.Mur(L, 'Cabane', (x0+e, y1), (x0+e, y0), zm, [], ep, graine=2, pas=.22)
    abbaye.Mur(L, 'Cabane', (x0+e, y0+e), (x1-e, y0+e), zf, [(1.65, 2.2, 1.1, 1.62, 0)], ep, haut=pignon, graine=3, pas=.22)
    abbaye.Mur(L, 'Cabane', (x1-e, y1-e), (x0+e, y1-e), zf, [], ep, haut=pignon, graine=4, pas=.22)
    for k in range(9): L('Plancher', 'bois').bloc((x0+ep+.21+.43*k, YC, SOL-.03), (.42, 2*CLY-.8, .06), b=.006, use=.006, s=k, tuile=1.5, fil=1)
    yp = y0+1.75+.5
    for s in (-1, 1): b.bloc((x1-e, yp+s*.57, 1.03), (ep+.04, .13, 1.98), b=.012, use=.01, s=s+4, tuile=1.5, fil=2)
    b.poutre((x1-e, yp-.8, 2.07), (x1-e, yp+.8, 2.07), ep+.04, .13, s=7); b.bloc((x1-e, yp, .07), (ep+.14, 1.06, .13), b=.02, use=.02, s=3, tuile=1.5, fil=1); b.poutre((x0+e+1.35, y0+e, 1.66), (x0+e+2.5, y0+e, 1.66), ep+.03, .1, s=8)
    po = Piece()
    for k in range(5): po.bloc((0, .1+.19*k, 1.02), (.035, .185, 1.82), b=.006, use=.005, s=k, tuile=1.5, fil=2)
    for z in (.45, 1.6): po.bloc((.035, .48, z), (.035, .92, .12), b=.006, use=.004, s=int(z*9), tuile=1.5, fil=1)
    L('Porte', 'bois').plus(po.pose(rot(UP, -1.1), (x1+.08, yp+.56, .05)))
    for y in np.linspace(y0+.25, y1-.25, 5):
        for s in (-1, 1): b.poutre((CAB+s*(CLX+.32), y, zm-.3), (CAB, y, zf+.02), .1, .13, s=int(y*7)+s)
        if y0+.4 < y < y1-.4: b.poutre((x0+.1, y, zm+.02), (x1-.1, y, zm+.02), .13, .15, s=int(y*5))
    b.poutre((CAB, y0-.25, zf+.06), (CAB, y1+.25, zf+.06), .13, .15, s=31); ya, yb = y0-.3, y1+.3; zb, zh = zm-.24, zf+.14; xo = CLX+.38
    for s in (-1, 1):
        a, c = (CAB+s*xo, (yb, ya)[s < 0], zb), (CAB+s*xo, (ya, yb)[s < 0], zb); A, C = ((CAB+s*xo, ya, zb), (CAB+s*xo, yb, zb)) if s > 0 else ((CAB+s*xo, yb, zb), (CAB+s*xo, ya, zb)); fa, fc = (CAB, A[1], zh), (CAB, C[1], zh)
        bardeaux(L('Toit', 'bardeau'), A, C, fc, fa, s=40+s); q = np.array([[A, fa, fc, C]])-UP*.03; L('Toit_dessous', 'bois').quads(q, tuile=1.5)
    # interieur
    z = SOL; auberge.table(L, (CAB-.2, y1-ep-.42, z), 0., 1.7, s=11); L('Tabouret', 'bois').plus(Piece().tourne((0, 0, .42), [(0, 0), (.17, 0), (.18, .02), (.17, .045), (0, .045)], 14, tuile=1.5)).pose(None, (CAB-.1, y1-ep-1.12, z))
    for k in range(3): w = k*2.094; L('Tabouret', 'bois').poutre((CAB-.1+.1*np.cos(w), y1-ep-1.12+.1*np.sin(w), z+.43), (CAB-.1+.17*np.cos(w), y1-ep-1.12+.17*np.sin(w), z), .04, .04, use=.002)
    zt = z+.786; auberge.vaisselle(L, (CAB+.42, y1-ep-.5, zt), 'chope', 3); auberge.vaisselle(L, (CAB-.82, y1-ep-.25, zt), 'cruche', 5); auberge.chandelle(L, (CAB+.3, y1-ep-.26, zt), .07, s=2)
    bx, by = x0+ep+.34, YC+.25; auberge.banc(L, (bx, by, z), 1.571, 1.5, s=12); g = np.random.default_rng(9)
    for k in range(9): L('Couvertures_pile', ('toile', 'toile brune', 'lin')[k % 3]).plus(Piece().bloc((0, 0, 0), (.4, .62, .06), b=.025, use=.014, s=k, tuile=.6).pose(rot(UP, g.normal(0, .07)), (bx, by-.3, z+.505+.056*k)))
    abbaye.paillasse(L, CAB-.75, y0+ep+.5, z, 1.571, 5)
    for k, (cx, cy, cz) in enumerate([(x0+ep+.05, YC+1.3, 1.35), (x0+ep+.05, YC-1.05, 1.42)]):   # rouleaux de corde pendus
        b.poutre((cx-.08, cy, cz+.02), (cx+.12, cy, cz+.05), .035, .035)
        for j in range(6): a = np.linspace(0, 2*np.pi, 34); toron(L, np.stack([cx+.02+.018*j+0*a, cy+(.17+.012*np.sin(j*2))*np.sin(a), cz-.23+(.26+.015*np.cos(j*3))*np.cos(a)], 1), .015, 'Corde_rouleaux')
    a = np.linspace(0, 2*np.pi*7, 200); toron(L, np.stack([CAB+1.25+(.24+.012*np.sin(a*2.3))*np.cos(a), y1-ep-.45+(.24+.012*np.cos(a*1.7))*np.sin(a), z+.03+a/(2*np.pi)*.042], 1), .02, 'Corde_rouleaux')
    for k in range(7): q = V(x1+.22+.07*(k % 3), y0+.35+.1*k, .02); L('Piquets_reserve', 'bois').poutre(q, (x1+.03, q[1]+g.normal(0, .06), 1.45+.1*(k % 2)), .085, .085, s=k)
    for k in range(5): L('Buches', 'bois').poutre((x0-.25-.16*(k % 3), y0+.5, .1+.15*(k//3)), (x0-.25-.16*(k % 3), y0+1.5, .1+.15*(k//3)), .14, .14, s=k)
    return dict(gardien=dict(c=[CAB-.25, y1-ep-.5, zt+.004], n=[0, 0, 1], u=[0, 1, 0]), berger=dict(c=[x0+ep+.012, YC+.72, 1.62], n=[1, 0, 0], u=[0, 0, 1]), lampe=[CAB-.55, y1-ep-.75, zm-.06], cabane=[[x0+.2, y0+.2, -.1], [x1-.2, y1-.2, zf]])


def robe(L, T):
    """Robe blanche du confesseur : manches nouees a la corde, corps qui pend et traine dans l'herbe."""
    k = int(np.searchsorted(PIQUETS, 22.)); a, b = T[k], T[k+1]; m = (a+b)/2; m[2] -= .24; t = (b-a)/np.linalg.norm(b-a); n = np.cross(UP, t); so = H(m[0]-.05, m[1])
    A, W = np.meshgrid(np.linspace(0, 2*np.pi, 97), np.linspace(0, 1, 26), indexing='ij'); lon = m[2]-so-.02; larg = .17+.1*W**.6+.05*W**3; prof = .04+.07*W; pl = W**.7*(.034*np.sin(7*A+1.2*W)+.02*np.sin(13*A-2.5*W)+.018*np.sin(4*A+2*W)); u, v = np.cos(A)*(larg+pl), np.sin(A)*(prof+pl)
    P = m-UP*.03+t*u[..., None]+n*(v+.05*W**2)[..., None]-UP*(W*lon)[..., None]; P[..., 2] += .07*np.cos(A*2)*(1-W)**2+W**4*(.05*np.sin(3*A+1)+.03*np.sin(8*A)); P += (t*.05+n*.03)*np.sin(W*2.6)[..., None]*W[..., None]; P[-1] = P[0]
    for e in (0, 1): L('Robe', 'lin').grille(P-(P-P.mean(0, keepdims=True))*[1, 1, 0]*.012*e, np.stack([A*.33, W*lon], -1)/.5, envers=not e)
    for s in (-1, 1):   # manches : un tour sur la corde puis un pan qui tombe
        c = m+t*s*.16; q = np.linspace(0, 1, 40); an = q[:26]/q[25]*2*np.pi*1.4-1.2; h = np.stack([c+t*s*(.02+.05*i/26)+n*.036*np.cos(w)+UP*(.036*np.sin(w)) for i, w in enumerate(an)]); f = np.array([h[-1]+t*s*.03*z+n*(-.02-.04*z)-UP*.36*z for z in np.linspace(.05, 1, 14)]); C = np.r_[h, f]; w = np.linspace(0, 2*np.pi, 14, endpoint=False)
        L('Robe', 'lin').balaye(C, np.stack([.055*np.cos(w)*(1+.15*np.cos(4*w)), .014*np.sin(w)+.006*np.sin(3*w)], 1), np.r_[np.linspace(.8, .55, 26), np.linspace(.6, 1.3, 14)], tuile=.5)
    return dict(c=(m-n*.16-UP*.4).tolist(), n=(-n).tolist(), u=[0, 0, 1])


def paillasse(L, x, y, z, a, s):
    """Sac de jute bourre de paille : dessus creuse par le corps, dessous plat, flancs arrondis, couture et poignees de paille aux bouts."""
    g = np.random.default_rng(930+s); R = rot(UP, a); T = V(x, y, z); u, v = np.meshgrid(np.linspace(-1, 1, 64), np.linspace(-1, 1, 26), indexing='ij'); p = np.stack([u*.99, v*.39, 0*u+s], -1)
    b = np.clip(1-np.maximum(np.abs(u)**10, np.abs(v)**6), 0, 1)**.5; X, Y = u*(.99+.025*bruit(p, 3.1, s)), v*(.39+.02*bruit(p, 2.7, s+1)); gros = 1-np.abs(bruit(p, 7., s))
    H1 = .072+(.078-.045*np.exp(-(v/.5)**2)*np.exp(-(u/.8)**2)+.02*fbm(p, 4, 3, s)+.014*(gros**2-.4))*b; H0 = .072-.07*b; uv = np.stack([X, Y], -1)/.8+s*.31; m = L('Paillasses', 'jute')
    m.grille(np.stack([X, Y, H1], -1)@R.T+T, uv); m.grille(np.stack([X, Y, H0], -1)@R.T+T, uv, envers=True)
    for e in (-1, 1):   # paille qui sort des bouts
        for _ in range(46): w = g.uniform(-.3, .3); c = R@V(e*.96, w, .07+g.uniform(-.03, .035))+T; q = R@V(e*g.uniform(.05, .17), g.normal(0, .06), g.uniform(-.075, .02)); L('Paille', 'paille').poutre(c, c+q, .006, .004, use=.002, n=2)
    for _ in range(70): c = R@V(g.uniform(-1.1, 1.1), g.choice([-1, 1])*g.uniform(.36, .62), 0)+T; c[2] = H(c[0], c[1])+.012; b2 = g.uniform(0, 6.3); q = V(np.cos(b2), np.sin(b2), g.uniform(-.05, .1))*g.uniform(.04, .11); L('Paille', 'paille').poutre(c-q, c+q, .006, .004, use=.002, n=2)


def couchettes(L, d):
    """Deux couchettes de fortune cote a cote : branchages, paillasse, ballot de linge sous la tete ; tete au nord."""
    R = {}; g = np.random.default_rng(71)
    for k, dx in enumerate(LITS):
        x, y = au(YL, dx), YL+.3*k; a = (.06, -.09)[k]; Q = rot(UP, a); z = max(H(x+u, y+v) for u in (-.35, 0, .35) for v in (-.9, -.45, 0, .45, .9))-.36
        for v in np.linspace(-1.02, 1.08, 26):   # branchages en travers, un peu de biais
            l = g.uniform(.42, .68, 2); b = g.uniform(-.13, .13); t = np.linspace(-1, 1, 7); w = np.linspace(0, 2*np.pi, 6, endpoint=False); ry = g.uniform(.008, .017); P = np.stack([np.where(t < 0, t*l[0], t*l[1]), v+b*t, .345+.012*np.sin(t*3+v*9)+g.uniform(0, .025)], 1)@Q.T+V(x, y, z)
            L('Litiere', 'bois').balaye(P, np.stack([ry*np.cos(w), ry*np.sin(w)], 1), 1-.3*(t+1)/2, tuile=.5)
        paillasse(L, x, y, z+.385, a+np.pi/2, 3+k)
        X, Y = np.meshgrid(np.linspace(-1, 1, 20), np.linspace(-1, 1, 14), indexing='ij'); b = np.clip(1-np.abs(X)**4, 0, 1)**.5*np.clip(1-np.abs(Y)**4, 0, 1)**.5; p = np.stack([X, Y, 0*X+k], -1); creuse = .05*np.exp(-((X+.1)/.35)**2-(Y/.6)**2)
        for s in (-1, 1): L('Oreillers', 'jute').plus(Piece().grille(np.stack([X*.34, .8+Y*.17, .575+s*.075*b+.022*bruit(p*1.3, 3)*b-(s > 0)*creuse], -1), np.stack([X, Y], -1)*.6, envers=s < 0).pose(Q, (x, y, z)))
        for u in (-.2, .19): w = np.linspace(0, 2*np.pi, 22); toron(L, np.stack([0*w+u, .8+.178*np.cos(w), .572+.082*np.sin(w)-.03*(np.sin(w) > 0)*np.exp(-((u+.03)/.12)**2)], 1)@Q.T+V(x, y, z), r=.007, nom='Corde_ballot')
        q = Q@V(-.02, .02, 0); dormeur(L, d, x+q[0], y+q[1], a, 40+2*k, True, .98, z+.475, ('couverture', 'couverture brune')[k], bord=True, fin=2)
        if k == 0:
            v = Q@V(-.24, .74, 0); R['sannoth'] = dict(c=[x+v[0], y+v[1], z+.522], n=[0, 0, 1], u=(Q@V(1, 0, 0)).tolist())
            Qc, _ = couvrir(d, 40*1.7, 2); from scipy.interpolate import LinearNDInterpolator; haut = LinearNDInterpolator(Qc[..., :2].reshape(-1, 2), Qc[..., 2].ravel(), 0.)
            def pose_sur(X, Y): return np.maximum(.455+.98*haut((X+.02)/.98, (Y-.02)/.98), .36+.05*lisse(.8, .66, np.abs(X+.02))*lisse(1.2, 1.06, np.abs(Y))+.145*lisse(.5, .4, np.abs(X+.02))*lisse(1.12, 1., np.abs(Y)))+.006
            def etale(X, Y, ep, uv): L('Robe_enfant', 'lin').plus(Piece().grille(np.stack([X, Y, pose_sur(X, Y)+ep], -1), uv, envers=True).pose(Q, (x, y, z)))
            A, W = np.meshgrid(np.linspace(-1, 1, 44), np.linspace(0, 1, 44), indexing='ij'); lg = .095+.12*lisse(.25, 1, W); p = np.stack([A, W*2, 0*A], -1); X = .02+A*lg; Y = -.33-.5*W+.012*np.cos(A*9)*W; etale(X, Y, .012+.007*(1+np.sin(A*13+W*2))*W+.005*fbm(p, 5, 3)-.006*np.abs(A)**8, np.stack([A*lg, W*.5], -1)/.4)
            for s in (-1, 1): A, W = np.meshgrid(np.linspace(-1, 1, 14), np.linspace(0, 1, 18), indexing='ij'); X = .02+s*(.075+.17*W); Y = -.37-.09*W+A*(.042+.008*W); etale(X if s < 0 else X, Y if s < 0 else Y[::-1], .017+.004*np.sin(A*5+W*8), np.stack([W*.2, A*.05], -1)/.4)
    route.charrette(L, au(40.9, 7.6), 40.9, -.65); return R


def pierre_nuit(L):
    """Pierre basse au fond du creux, a la place du coeur."""
    x, y = au(10., 0)-15.6, 12.2; z = H(x, y); a = np.linspace(0, 2*np.pi, 40, endpoint=False); zs = np.array([-.25, 0, .3, .62, .8, .87, .9]); r = np.array([1.08, 1.05, 1., .95, .82, .55, 0.]); e = (np.abs(np.cos(a))**3.2+np.abs(np.sin(a))**3.2)**(-1/3.2)
    P = np.stack([.72*r[:, None]*np.cos(a)*e, .3*r[:, None]*np.sin(a)*e, np.broadcast_to(zs[:, None], (7, 40))], -1); P = P*(1+.05*fbm(P, 2.4, 3))[..., None]; k = P[..., 1] < -.24; P[..., 1] = np.where(k, -.275+.004*fbm(P, 9, 2), P[..., 1]); R = rot(UP, 1.25)@rot([1, 0, 0], -.16)
    L('Pierre_nuit', 'pierre claire').plus(Piece().grille(P, np.stack(np.broadcast_arrays(np.linspace(0, 1.9, 41)[None], zs[:, None]), -1), fv=True, envers=True).pose(R, (x, y, z)))
    return dict(c=(R@V(0, -.281, .47)+[x, y, z]).tolist(), n=(R@V(0, -1, 0)).tolist(), u=(R@UP).tolist())


def foulard(L, T):
    """Foulard noue au dernier piquet, deux pans vers le chemin."""
    c = T[-1]-UP*.2; w = np.linspace(0, 2*np.pi, 14, endpoint=False); a = np.linspace(0, 2*np.pi, 30); m = L('Foulard', 'toile brune')
    m.balaye(np.stack([c[0]+.082*np.cos(a), c[1]+.082*np.sin(a), c[2]+.015*np.sin(a*2)], 1), np.stack([.014*np.cos(w), .045*np.sin(w)*(1+.12*np.cos(5*w))], 1), tuile=.4, bouts=False); no = c+V(-.105, -.02, 0); m.plus(Piece().tourne((0, 0, -.045), [(0, 0), (.032, .008), (.046, .035), (.044, .06), (.028, .084), (0, .09)], 12, tuile=.3, bosse=lambda P: P*(1+.18*bruit(P*22, 1.)[..., None])).pose(None, no))
    for s in (-1, 1):
        U, W = np.meshgrid(np.linspace(-1, 1, 14), np.linspace(0, 1, 18), indexing='ij'); l = .4+.09*s; la = .02+.1*W**.8*(1-.55*W**6); P = np.stack([no[0]-.015-.05*W+.016*np.sin(U*6+s)*W, no[1]+s*(.02+.1*W)+U*la, no[2]-W*l+.04*np.abs(U)*W], -1)
        for e in (0, 1): m.grille(P+V(.004*e, 0, 0), np.stack([U*la, W*l], -1)/.4, envers=not e)
    return dict(c=(no+V(-.02, -.02, -.14)).tolist(), n=[-1, -.25, 0], u=[0, 0, 1])


def champ(L, d):
    """Dormeurs par groupes a une dizaine de pas, troupeau, affaires laissees."""
    g = np.random.default_rng(430); n = 0; o = float(axe(10.)); lieux = []
    G = [(-13, -8.2, 4), (31, -8.6, 5), (60, -8.4, 5), (74, -7.6, 3), (-46, 8.2, 3), (-4, 8.6, 4), (19, 8.4, 3), (64, 8.6, 4)]
    for y, dx, k in G:
        a0 = g.uniform(0, 6.28)
        for i in range(k): a = a0+i*(.62+.5*g.random()); r = .95+.35*g.random(); x, yy = au(y, dx)+r*1.25*np.cos(a), y+r*1.25*np.sin(a); lieux.append((x, yy, a+np.pi/2+g.normal(0, .25), i != k-1 or k < 4, .66 if i == 1 and k > 3 else 1.))
    for x, y, a in ((-17.2, 14.8, .5), (-18.4, 13.6, .9), (-14.2, 14.5, -.7), (-17.9, 9.6, 2.), (-16., 8.4, 2.7), (-13.6, 20.8, -.4), (-15.9, 20.6, .7), (-12.6, 2.4, -1.4)): lieux.append((o+x, y, a, n % 4 != 3, 1.)); n += 1
    for k, (x, y, a, c, e) in enumerate(lieux): dormeur(L, d, x, y, a, k, c, e, mat=('couverture', 'couverture brune', 'couverture claire', 'couverture')[k % 4])
    for y, dx, k in ((-20, 8., 4), (9, 10.5, 4), (30, 9., 2), (-58, -8., 3), (-7.5, -21, 2)):
        for i in range(k): a = i*2.2+g.random(); mouton(L, au(y, dx)+1.35*np.cos(a)*(1+.3*g.random()), y+1.5*np.sin(a), g.uniform(0, 6.28), n); n += 1
    for k, (y, dx) in enumerate([(-15, -6.2), (33.4, -6.6), (57.5, -6.4), (72.6, -5.9), (62, 6.4)]): auberge.ballot(L, (au(y, dx), y, H(au(y, dx), y)), .2+.03*(k % 3), 20+k, ('toile brune', 'toile')[k % 2])
    for k, (y, dx) in enumerate([(-33.5, -2.6), (-6, -3.2), (16, -3.), (41, -2.9), (66.5, -3.1)]):   # capelines laissees au bord
        x = au(y, dx); Q = Piece(); n0 = 24; u = np.linspace(-.5, .5, n0); X, Y = np.meshgrid(u*1.05, u*.8, indexing='ij'); p = np.stack([X, Y, 0*X+k*3.1], -1); z = (.05+.075*np.abs(fbm(p, 2.6, 3, k))+.02*np.sin(X*13+4*bruit(p, 2, k)))*np.clip(1-(2*np.hypot(X/1.05, Y/.8))**5, 0, 1); a = k*1.3; xx, yy = x+X*np.cos(a)-Y*np.sin(a), y+X*np.sin(a)+Y*np.cos(a)
        L('Capelines', ('toile brune', 'etoffe')[k % 2] if k % 2 == 0 else 'toile').grille(np.stack([xx, yy, hauteur(xx, yy)+z+.004], -1), np.stack([X, Y], -1)/.6, masque=(np.hypot(X/1.05, Y/.8)[:-1, :-1] < .5+.06*bruit(p, 3)[:-1, :-1]))
    for k, (y, dx) in enumerate([(-70, 7.5), (-50, -11), (-19, -13.5), (-1, 14), (27, 15), (52, -10.5), (70, 11), (84, -8)]): x = au(y, dx); L('Arbres', 'ecorce').plus(route.arbre(np.random.default_rng(70+k), 4.6+k % 3, .15).pose(None, (x, y, H(x, y))))
    for k in range(46): y = g.uniform(-78, 90); dx = g.choice([-1, 1])*(3.4+g.exponential(6)); r = g.uniform(.1, .34); x = au(y, dx); cabane(x, y, .5) or L('Rochers', 'pierre').plus(rocher(g, r, 8).pose(rot(UP, g.uniform(0, 6)), (x, y, H(x, y)+r*.2)))
    return lieux


def herbe(L, lieux):
    """Herbe haute de part et d'autre du chemin, courte et couchee dans l'empreinte, ecartee autour des dormeurs."""
    g = np.random.default_rng(66); m = 27000; y = g.uniform(-82, 94, m); al = g.choice([-1, 1], m)*(1.75+g.gamma(1.15, 6.6, m)); x = axe(y)+al; ok = (np.abs(al) < 29) & ~cabane(x, y, .25) & ((al < 0) | (np.abs(al-ECART) > .1)) & (fbm(np.stack([x, y, 0*x], -1), .23, 2, 77) > -.6)
    x, y, al = x[ok], y[ok], al[ok]; pris = np.full(len(x), 9.); lx = [(q[0], q[1]) for q in lieux]+[(au(YL, u), YL+.3*k) for k, u in enumerate(LITS)]
    for a, b in lx: pris = np.minimum(pris, np.hypot(x-a, y-b))
    ok = (pris > .95) & (creux(x, y) < g.uniform(.25, 1.6, len(x))); x, y, al, pris = x[ok], y[ok], al[ok], pris[ok]; z = hauteur(x, y); c = creux(x, y); t = np.stack([x, y, 0*x], -1); haut = (1-.8*trace(x, y))*(.5+.36*np.clip(.5+fbm(t, .16, 3, 21), 0, 1.2))*(.45+.55*lisse(1.8, 4.2, np.abs(al)))*(1-.6*c)*(.6+.4*lisse(.9, 2., pris)); teinte = np.clip(.5+.55*fbm(t, .3, 3, 5)+.12*g.normal(size=len(x))+.2*c, 0, 1)
    for loin in (0, 1):
        for bande in range(5):
            i = np.flatnonzero(((np.abs(al) > 6) == loin) & (np.clip(((y+82)//36).astype(int), 0, 4) == bande)); i = np.repeat(i, (g.integers(5, 9, len(i)) if loin else g.integers(8, 13, len(i)))); k = len(i)
            if not k: continue
            a = g.uniform(0, 6.28, k); l = g.uniform(.5, 1.1, k)*haut[i]; o = g.normal(0, .13, (k, 2)); d = np.stack([np.cos(a), np.sin(a)], 1)*(1+.9*c[i])[:, None]; w = np.stack([-d[:, 1], d[:, 0]], 1)*(.018 if loin else .0085); W = np.c_[w, np.zeros(k)]; b = 1-.45*c[i]
            B = np.c_[x[i]+o[:, 0], y[i]+o[:, 1], z[i]-.03]; M = B+np.c_[d*l[:, None]*.16, l*.62*b]; T = B+np.c_[d*l[:, None]*.52, l*.92*b]; t0 = teinte[i]
            if loin: q = np.stack([B-W, B+W, T+W*.15, T-W*.15], 1); co = np.ones((k, 4, 3)); co[:, :, 2] = [0, 0, 1, 1]; co[:, :, 1] = t0[:, None]
            else: q = np.concatenate([np.stack([B-W, B+W, M+W*.8, M-W*.8], 1), np.stack([M-W*.8, M+W*.8, T, T], 1)]); co = np.zeros((2*k, 4, 3)); co[..., 0] = 1; co[..., 1] = np.r_[t0, t0][:, None]; co[:k, 2:, 2] = .62; co[k:, :2, 2] = .62; co[k:, 2:, 2] = 1
            L(f'Herbe_{bande}', 'herbe').quads(q, np.zeros((len(q), 4, 2)), co)
    print('touffes', len(x))


def trancher(L, pas=20.):
    """Coupe les objets etales le long du chemin en tranches de 20 m, pour que la camera n'en dessine que les proches."""
    for (nom, mat), p in list(L.o.items()):
        if not nom.startswith(('Herbe', 'Corde', 'Piquets', 'Couche', 'Dormeurs', 'Moutons', 'Meches_laine', 'Tetes', 'Arbres', 'Rochers', 'Capelines', 'Plancher_ponton', 'Pieux', 'Longerons', 'Flacons')) or not p.tris(): continue
        del L.o[nom, mat]
        for q, u, c in zip(p.q, p.uv, p.c):
            k = ((q[..., 1].mean(1)+90)//pas).astype(int)
            for b in np.unique(k): m = L(f"{nom.split('_', 1)[0] if nom.startswith(('Herbe', 'Dormeurs_')) and 'robe' not in nom else nom}_t{b}", mat); m.q.append(q[k == b]); m.uv.append(u[k == b]); m.c.append(c[k == b])


if __name__ == '__main__':
    S = sys.argv[1]; L = Lot(); d = np.load(S+'/dormeur.npz'); relief(L); T, G = corde(L); R = dict(edit=poteau(L), chanson=G, corde=[t.tolist() for t in T], tombe=int(np.searchsorted(PIQUETS, TOMBE)))
    R.update(gardien(L)); R['robe'] = robe(L, T); R.update(couchettes(L, d)); R['nuit'] = pierre_nuit(L); R['foulard'] = foulard(L, T); lieux = champ(L, d); herbe(L, lieux)
    R['bornes'] = [route.borne(L, y, s, k) for k, (y, s) in enumerate([(-73, -1), (91, 1)])]; R['axe'] = [(float(axe(y)), float(y), H(axe(y), y)) for y in np.arange(-84, 100, 1.)]; R['lucernes'] = [(*route.au_bord(y, s)[:2], H(*route.au_bord(y, s)[:2]), route.au_bord(y, s)[2]) for y, s in ((-69, 1), (89, -1))]
    trancher(L); L.ecrit(S+'/brume.vmsh'); json.dump(R, open(sys.argv[2], 'w')); t = {k: p.tris() for k, p in L.o.items()}; print('triangles', sum(t.values())); print(', '.join(f'{k[0]} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:18]))
