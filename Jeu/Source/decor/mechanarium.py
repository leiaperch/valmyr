"""Le Mechanarium : nef, croisee, choeur, salles. python mechanarium.py <dossier> <partie> | fusion <reperes.json>
Plan cote : x est, y nord, z haut, metres. Entree au sud (y = 0), abside au nord, incendie au-dessus des voutes."""
import json
import sys
import numpy as np
import abbaye
import auberge
import parvis_cathedrale as C
from colosse import roue_dentee
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot
from suies import nappe, pave

V = lambda *a: np.array(a, float)
C.SOL = 0.
g = np.random.default_rng(909)
XN, XB, EP = 8.5, 16., 1.4                             # axe des piles, nu interieur des bas-cotes, epaisseur
NAIS, CLE, NAISB, CLEB = 22., 34., 8., 13.             # naissance et cle des voutes, nef puis bas-cotes
NEF = [-2., 6., 14., 22., 30., 38., 46., 54., 62., 70.]
CROIX = (70., 87.)
CHOEUR = [87., 96., 105., 114.]
CREVEES = {3, 4, 6, 7}                                 # travees de la nef ouvertes sur le feu
ZC, RA, CA = 1.2, 9.5, 114.                            # sol du choeur, rayon et centre de l'abside
TREMIE = (-1.3, 1.3, 104.5, 111.)
RANGS = ((3.5, .16), (4.75, .5), (6., .84))            # x du chanteur, hauteur du gradin


def profil(t):
    """Arc brise ramene a une naissance de 0 et une cle de 1, pour t entre -1 et 1."""
    return np.sqrt(np.maximum(4-(np.abs(t)+1)**2, 0))/np.sqrt(3)


# ---------------------------------------------------------------- voutes
def travee(L, nom, x0, x1, y0, y1, zn, zc, trou=None, n=16, rn=.2, s=0):
    """Croisee d'ogives : voutains de pierre et nervures ; trou(x, y) > 0 efface les pierres tombees."""
    cx, cy, a, b = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2, (y1-y0)/2; t = np.linspace(-1, 1, n+1); X, Y = np.meshgrid(cx+a*t, cy+b*t, indexing='ij')
    Z = zn+(zc-zn)*np.maximum(profil(t)[:, None], profil(t)[None]); P = np.stack([X, Y, Z], -1); P[..., 2] += .05*fbm(P, .8, 3, s); uv = np.stack([X, Y+Z], -1)/C.TUILE
    M = None
    if trou is not None: M = trou((X[:-1, :-1]+X[1:, 1:])/2, (Y[:-1, :-1]+Y[1:, 1:])/2) <= 0
    v = L(nom, 'pierre'); M = np.ones((n, n), bool) if M is None else M; k = np.arange(n)*2+1-n; D = k[:, None]*k[None] > 0
    for h, e in ((0., False), (.38, True)):            # chaque maille se coupe dans le sens de l'arete du voutain
        v.grille(P+V(0, 0, h), uv, masque=M & D, envers=e); v.grille((P+V(0, 0, h))[:, ::-1], uv[:, ::-1], masque=(M & ~D)[:, ::-1], envers=not e)
    if trou is not None:                               # tranche des pierres au bord du trou
        q = np.pad(M, 1); T = P+V(0, 0, .38)
        for i, j in np.argwhere(q[1:-1, 1:] != q[1:-1, :-1]): v.quads(np.stack([P[i, j], P[i+1, j], T[i+1, j], T[i, j]])[None], tuile=C.TUILE); v.quads(np.stack([T[i, j], T[i+1, j], P[i+1, j], P[i, j]])[None], tuile=C.TUILE)
        for i, j in np.argwhere(q[1:, 1:-1] != q[:-1, 1:-1]): v.quads(np.stack([P[i, j], P[i, j+1], T[i, j+1], T[i, j]])[None], tuile=C.TUILE); v.quads(np.stack([T[i, j], T[i, j+1], P[i, j+1], P[i, j]])[None], tuile=C.TUILE)
    r = L(nom+'_nerfs', 'pierre claire'); k = np.linspace(-1, 1, 25); pr = V((-.5, .2), (-.62, -.35), (-.2, -1.25), (.2, -1.25), (.62, -.35), (.5, .2))*rn
    lignes = [np.stack([cx+a*k, cy+e*b*k, zn+(zc-zn)*profil(k)-.06], 1) for e in (-1, 1)]+[np.stack([cx+a*k, np.full(25, y), zn+(zc-zn)*profil(k)-.1], 1) for y in (y0,)]
    for l in lignes:
        ok = np.ones(25, bool) if trou is None else trou(l[:, 0], l[:, 1]) <= .35
        for m in np.split(np.arange(25), np.flatnonzero(np.diff(ok.astype(int)))+1):
            if ok[m[0]] and len(m) > 1: r.balaye(l[m], pr, tuile=1.4)
    if trou is None: c = L(nom+'_nerfs', 'pierre claire'); c.tourne((cx, cy, zc-.75), [(.05, 0), (.34, .05), (.46, .2), (.42, .5), (.3, .7)], 12)


def socle(q, P, w, h):
    """Banc de pierre qui porte une arcature."""
    C.moulure(q, P, [(-w, h), (w, h)], V((-h, .34), (-.14, .34), (-.1, .42), (.1, .42), (.18, .3), (.2, -.05)))


def breche(cx, cy, rx, ry, s):
    """Ouverture dechiquetee, positive dans le vide."""
    return lambda x, y: 1-np.hypot((x-cx)/rx, (y-cy)/ry)+.34*fbm(np.stack(np.broadcast_arrays(x, y, 0*x+s), -1), .55, 3, s)


# ---------------------------------------------------------------- murs de la nef
def lunette(y0, y1, zn=NAIS, zc=CLE):
    """Tete du mur haut sous le voutain, pour une travee centree."""
    b = (y1-y0)/2; return lambda u: zn+(zc-zn)*profil(np.clip(u/b, -1, 1))+.3


def mur_haut(L, y0, y1, sg, nom, arcade=True, verriere=True, z0=0.):
    """Travee interieure : arcade, galerie aveugle, fenetre haute."""
    b = (y1-y0)/2; cy = (y0+y1)/2; P = C.plan(sg*(XN-.7), cy, (0., -sg)); l = min(2.75, b-1.05); p = L(nom, 'pierre'); q = L(nom+'_traits', 'pierre claire'); B = []
    if arcade: B.append((-l, l, z0, NAISB+z0*.4))
    if verriere: B.append((-2., 2., 20.2, 25.6))
    C.paroi(p, P, -b, b, z0, CLE+.3, B, EP, lunette(y0, y1), dos=True, s=int(cy))
    for k, c in enumerate(B): C.baie(q, P, c, .22, (), int(cy) % 2, casse=[0, .45, 0, .7][int(cy/8+k+sg) % 4], ouvert=k == len(B)-1 and verriere)
    C.cordon(q, P, -b, b, 14.1); C.cordon(q, P, -b, b, 18.7); C.arcature(q, P, -b+.75, b-.75, max(3, int(b*1.3)), 14.4, 17.2)


def pilier(L, x, y, h, nom, r=1.15, sg=None, z0=0.):
    """Pile a colonnettes ; celles du vaisseau central filent jusqu'a la naissance des voutes."""
    p = L(nom, 'pierre'); C.pile(p, x, y, 2*r, 2*r, [(z0, -.28), (z0+.5, -.28), (z0+.62, -.12), (z0+1.1, -.1), (z0+1.25, 0), (h, 0)], c=.36)
    c = L(nom+'_futs', 'pierre claire')
    for k, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))): C.colonnette(c, x+dx*(r+.1), y+dy*(r+.1), z0+1.1, NAIS if sg and dx == -sg else NAISB+.3, .2)
    for e in (-1, 1):
        if sg: C.colonnette(c, x-sg*(r-.05), y+e*.62, z0+1.1, NAIS, .13)


def nef(L, R):
    trous = {3: breche(-1, 26, 6.6, 5.4, 3), 4: breche(1.2, 34, 7.2, 5.2, 4), 6: breche(1.6, 50, 7., 5.6, 6), 7: breche(-1.8, 58, 6.4, 5., 7)}
    for k, (y0, y1) in enumerate(zip(NEF[:-1], NEF[1:])):
        lot = f'Nef{k//3}'
        near = [trous[q] for q in (k-1, k, k+1) if q in trous]
        t = (lambda x, y, n=near: np.max([f(x, y) for f in n], 0)) if near else None
        travee(L, f'{lot}_voute', -XN, XN, y0, y1, NAIS, CLE, t, s=k)
        for sg in (-1, 1):
            mur_haut(L, y0, y1, sg, f'{lot}_mur'); travee(L, f'{lot}_bas_voute', min(sg*XN, sg*XB), max(sg*XN, sg*XB), y0, y1, NAISB, CLEB, n=10, rn=.15, s=40+k)
            pilier(L, sg*XN, y1, NAIS, f'{lot}_piles', sg=sg)
            cy = (y0+y1)/2; P = C.plan(sg*XB, cy, (0., -sg)); porte = (-.85, .85) if (sg, k) in ((-1, 4), (1, 5), (1, 6)) else None
            dec = {(-1, 4): 36-cy, (1, 5): cy-40.3, (1, 6): cy-52.6}.get((sg, k), 0.); B = [(-1.55, 1.55, 4.6, 8.4)]
            if porte: B.append((porte[0]+dec, porte[1]+dec, 0., 1.7))
            C.paroi(L(f'{lot}_bascote', 'pierre'), P, -(y1-y0)/2, (y1-y0)/2, 0., CLEB+.3, B, 1.2, lunette(y0, y1, NAISB, CLEB), dos=False, s=70+k); q = L(f'{lot}_bascote_traits', 'pierre claire')
            C.baie(q, P, B[0], .2, (), 1, casse=.6 if k % 3 == 1 else 0.); C.cordon(q, P, -(y1-y0)/2, (y1-y0)/2, 3.9)
            if porte: C.baie(q, P, B[1], ouvert=False)
            socle(q, P, (y1-y0)/2-.7, .62) if not porte else None; C.arcature(q, P, -(y1-y0)/2+.9, (y1-y0)/2-.9, 6, .8, 2.6) if not porte else None
            for e in (-1, 1): C.colonnette(q, sg*(XB-.2), y1+e*.24, .3, NAISB+.3, .17)
    mur_sud(L, R); sols(L)


def mur_sud(L, R):
    """Revers de la facade : portail barre, tribune, rose eteinte par la fumee."""
    P = C.plan(0, 0, (-1., 0.)); q = L('Sud_traits', 'pierre claire'); H = lambda u: NAIS+(CLE-NAIS)*profil(np.clip(u/XN, -1, 1))+.3
    C.paroi(L('Sud_mur', 'pierre'), P, -XN-.8, XN+.8, 0, CLE+.3, [(-2.1, 2.1, 0., 3.2), (-3.2, 3.2, 17.4, 22.)], 1.8, H, dos=False, s=2); C.baie(q, P, (-2.1, 2.1, 0, 3.2), ouvert=False); C.baie(q, P, (-3.2, 3.2, 17.4, 22.), .28, (), 0)
    for h in (9.7, 14.1): C.cordon(q, P, -XN, XN, h)
    C.arcature(q, P, -XN+.6, XN-.6, 13, 10.05, 12.6)
    for sg in (-1, 1): C.paroi(L('Sud_mur', 'pierre'), C.plan(sg*(XN+XB)/2, 0, (-1., 0.)), -(XB-XN)/2, (XB-XN)/2, 0, CLEB+.3, [], 1.8, lunette(XN, XB, NAISB, CLEB), s=8)
    b = L('Sud_porte', 'bois'); f = L('Sud_ferrures', 'fer')
    for sg, ouvre in ((-1, 1.22), (1, .98)):      # vantaux forces, ouverts vers la nef
        A = rot(UP, -sg*ouvre); G = np.array([sg*2.06, -.3, 0.]); d = lambda u, v, w: G+A@np.array([-sg*u, v, w])
        for k in range(9): u = 2.04*(k+.5)/9; h = 3.1+3.1*(u/2.04)**.62-(k == 5)*1.3; b.bloc(d(u, 0, .04+h/2), (.218, .11, h), A, b=.008, use=.01, s=k+9*sg, tuile=1.4, fil=2)
        for w in (.55, 2.05, 3.5): f.bloc(d(1., .075, w), (1.96, .03, .12), A, b=.006); b.poutre(d(.04, -.11, w+.3), d(2., -.11, w+.3), .16, .12, use=.01, s=int(w*7)+sg)
    for k, (p, q2, w) in enumerate((((-1.9, 1.6, .13), (-.5, 4.3, .15), .24), ((1.2, 2.2, .13), (2.7, 3.9, .16), .25), ((2.4, 1.2, .14), (4.3, 2.3, .13), .22))): b.poutre(p, q2, w, .2, use=.014, s=60+k)      # barres rompues
    L('Sol_seuil', 'dalle').bloc((0, -7.4, -.16), (34., 13., .3), b=.03, use=.01, s=5, tuile=2.)
    M = C.plan(0, .12, (-1., 0.)); L('Regle_plaque', 'pierre claire').bloc((0, .06, 8.3), (5.4, .2, 2.1), b=.03, use=.01, s=4, tuile=1.6); C.moulure(L('Regle_cadre', 'laiton vieux'), M, [(-2.7, 7.25), (2.7, 7.25), (2.7, 9.35), (-2.7, 9.35)], V((-.02, 0), (.02, .09), (.12, .1), (.16, 0)), True)
    R['regle'] = dict(p=[0., .17, 8.3], a=np.pi/2, l=5.2, h=1.95)


def sols(L):
    for k, (y0, y1) in enumerate(((0, 22), (22, 46), (46, 70))):
        abbaye.dallage(L, f'Sol_nef{k}', -7.6, 7.6, y0, y1, 0., 100+k, 1.1)
        for sg in (-1, 1): abbaye.dallage(L, f'Sol_bas{k}', *(sorted((sg*7.6, sg*XB))), y0, y1, 0., 110+k+3*(sg > 0), 1.25)
    abbaye.dallage(L, 'Sol_croisee', -26., 26., CROIX[0], 88., 0., 120, 1.2)


# ---------------------------------------------------------------- croisee, transept
def croisee(L, R):
    y0, y1 = CROIX; cy = (y0+y1)/2; b = (y1-y0)/2
    for sg in (-1, 1):
        pilier(L, sg*XN, y1, NAIS, 'Croix_piles', r=1.45, sg=sg); x0, x1 = sorted((sg*XN, sg*26.)); t = breche(sg*11., cy, 6.5, 7.5, 20+sg)
        travee(L, 'Croix_voute', x0, x1, y0, y1, NAIS, CLE, t, s=30+sg)
        for y, e in ((y0, 1), (y1, -1)):                # murs nord et sud des bras
            cx = (sg*XB+sg*26.)/2 if y == y0 else (sg*(XN+1.4)+sg*26.)/2; w = abs(sg*26.-cx); P = C.plan(cx, y, (-e*1., 0.)); H = lambda u, c=cx, s_=e, x0=x0, x1=x1: NAIS+(CLE-NAIS)*profil(np.clip(((c-s_*u)-(x0+x1)/2)/((x1-x0)/2), -1, 1))+.3
            C.paroi(L('Croix_murs', 'pierre'), P, -w, w, 0, CLE+.3, [(-1.9, 1.9, 18., 24.)], 1.4, H, s=int(y)); q = L('Croix_traits', 'pierre claire'); C.baie(q, P, (-1.9, 1.9, 18., 24.), .22, (), 1, casse=.5 if sg > 0 else 0.); [C.cordon(q, P, -w, w, h) for h in (6.4, 16.2)]; C.assises(L('Croix_assises', 'pierre'), P, -w+.1, w-.1, 0, 6.2, .58, 1.1, C.libre((), 0, .62, 40+int(y)+sg), jeu=.06, s=30+int(y)+sg, tuile=1.7); C.arcature(q, P, -w+.6, w-.6, max(3, int(w)), 6.75, 13.)
        P = C.plan(sg*26., cy, (0., -sg)); H = lunette(y0, y1); B = [(-2.4, 2.4, 19., 25.)]
        if sg < 0: B = [(82-cy-1.9, 82-cy+1.9, 0., 4.2)]
        C.paroi(L('Croix_murs', 'pierre'), P, -b, b, 0, CLE+.3, B, 1.6, H, dos=sg < 0, s=90+sg); q = L('Croix_traits', 'pierre claire')
        for c in B: C.baie(q, P, c, .24, (), 0, ouvert=sg > 0)
        for h in (8.6, 16.2): C.cordon(q, P, -b, b, h)
        # l'arc du bas-cote ouvre sur le bras
        C.paroi(L('Croix_murs', 'pierre'), C.plan(sg*(XN+XB)/2, y0, (1., 0.)), -(XB-XN)/2, (XB-XN)/2, 0, CLE+.3, [(-2.4, 2.4, 0., NAISB)], 1.4, lambda u, sg=sg: NAIS+(CLE-NAIS)*profil(np.clip((np.abs(sg*(XN+XB)/2+u)-17.25)/8.75, -1, 1))+.3, dos=True, s=96)
        Q = C.plan(sg*(XN+XB)/2, y0+1.4, (-1., 0.)); l = (XB-XN)/2; arete = lambda u, sg=sg: NAIS+(CLE-NAIS)*profil(np.clip((np.abs(sg*(XN+XB)/2-u)-17.25)/8.75, -1, 1))-.3
        baie = C.libre([(-2.4, 2.4, -1., NAISB)], .45, .66, 40+sg); m = L('Croix_murs', 'pierre')
        C.assises(m, Q, -l+.1, l-.1, 0, 16., .58, 1.1, baie, jeu=.06, s=60+sg, tuile=1.7); C.assises(m, Q, -l+.1, l-.1, 16.7, CLE, .66, 1.25, lambda u, z, f=C.libre((), 0, .66, 44+sg), t=arete: f(u, z) & (z < t(u)), jeu=.06, s=64+sg, tuile=1.7)
        q = L('Croix_traits', 'pierre claire'); C.baie(q, Q, (-2.4, 2.4, 0., NAISB), .26, (), 0, ouvert=False, cadre=1.4); C.cordon(q, Q, -l, l, 16.2); C.arcature(q, Q, -l+.5, l-.5, 4, 17.2, 21.5)
        W = C.plan(sg*26., cy, (0., -sg)); D = C.libre([(a, c, d-1., f) for a, c, d, f in B], .5, .64, 50+sg); C.assises(m, W, -b+.1, b-.1, 0, 8.2, .58, 1.1, D, jeu=.06, s=70+sg, tuile=1.7); C.assises(m, W, -b+.1, b-.1, 9.1, 15.8, .62, 1.2, D, jeu=.06, s=74+sg, tuile=1.7)
    for y in (y0, y1):                                  # doubleaux de la croisee : il ne reste qu'eux
        k = np.linspace(-1, 1, 33); L('Croix_doubleaux', 'pierre claire').balaye(np.stack([XN*k, np.full(33, y), NAIS+(CLE-NAIS)*profil(k)-.3], 1), V((-.6, .4), (-.7, -.4), (-.25, -.7), (.25, -.7), (.7, -.4), (.6, .4)), tuile=1.6)
    for sg in (-1, 1): k = np.linspace(-1, 1, 33); L('Croix_doubleaux', 'pierre claire').balaye(np.stack([np.full(33, sg*XN), cy+b*k, NAIS+(CLE-NAIS)*profil(k)-.3], 1), V((-.6, .4), (-.7, -.4), (-.25, -.7), (.25, -.7), (.7, -.4), (.6, .4)), tuile=1.6)
    lutrin(L, R); arbres(L)


def lutrin(L, R, y=77.):
    """Grand lutrin de laiton, livre du choeur ouvert, face aux chanteurs."""
    m = L('Lutrin', 'laiton vieux'); m.tourne((0, y, 0), [(.0, 0), (.62, 0), (.62, .08), (.48, .14), (.2, .24), (.12, .5), (.16, .72), (.1, .84), (.09, 1.02), (.2, 1.1), (0, 1.12)], 20)
    for k in range(4): a = k*np.pi/2+.78; d = V(np.cos(a), np.sin(a), 0); m.balaye([V(0, y, .2)+d*.3, V(0, y, .1)+d*.62, V(0, y, .04)+d*.8], [(.05*np.cos(t), .05*np.sin(t)) for t in np.arange(6)*np.pi/3], tuile=.6)
    A = rot(V(1, 0, 0), np.radians(-52)); t = V(0, y, 1.34); m.plus(Piece().bloc((0, 0, 0), (1.3, .05, .86), b=.012).pose(rot(V(1, 0, 0), np.radians(38)), t)); m.plus(Piece().bloc((0, -.06, -.42), (1.3, .12, .04), b=.01).pose(rot(V(1, 0, 0), np.radians(38)), t))
    Rl = rot(V(1, 0, 0), np.radians(38)-np.pi/2); u, v = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(-1, 1, 9), indexing='ij'); N = Rl@V(0, 0, 1)
    if N[2] < 0 or N[1] > 0: Rl = rot(V(1, 0, 0), np.radians(52)); N = Rl@V(0, 0, 1)
    h = .035+.05*(1-np.abs(u))**.5*np.abs(u)**.35*1.6; X = np.stack([u*.52, v*.37, h], -1)@Rl.T+t; nappe(L('Livre', 'papier'), X, np.stack([u*.5+.5, v*.5+.5], -1), N)
    L('Livre_cuir', 'cuir').plus(Piece().bloc((0, 0, .02), (1.1, .78, .03), b=.008, tuile=.6).pose(Rl, t)); T = Piece()
    for e in (-1, 1):
        T.bloc((e*.26, 0, .034), (.5, .73, .03), b=.004, tuile=.4)
    L('Livre_tranche', 'papier').plus(T.pose(Rl, t)); R['livre'] = dict(p=[*map(float, t+N*.1)], n=[*map(float, N)])


def arbres(L):
    """La cathedrale est une machine : arbres de laiton le long de la galerie, grandes roues arretees dans la croisee."""
    m = L('Rouages', 'laiton vieux'); f = L('Rouages_fer', 'fer')
    for sg in (-1, 1):
        f.balaye([V(sg*6.7, y, 13.5) for y in np.linspace(3, 88, 24)], [(.11*np.cos(t), .11*np.sin(t)) for t in np.arange(8)*np.pi/4], tuile=.8)
        for y in NEF[1:]+[87.]:
            f.bloc((sg*7.1, y, 13.45), (1.1, .22, .3), b=.02)
    cad = [((-7.4, 78.5, 24.5), 4.6, 46, (1., 0, 0)), ((7.4, 80.5, 21.5), 3.4, 34, (1., 0, 0)), ((0., 86.2, 29.), 3.1, 32, (0, 1., 0)), ((-6.9, 73.2, 17.4), 2.6, 26, (1., 0, 0))]
    for c, r, n, ax in cad:
        ax = V(*ax); B = np.stack([np.cross(UP, ax), UP, ax], 1); m.plus(roue_dentee(m, V(*c), B, r, n, .42, 6, casse=tuple(g.integers(0, n, 3))) or Piece()); f.balaye([V(*c)-ax*1.6, V(*c)+ax*1.6], [(.2*np.cos(t), .2*np.sin(t)) for t in np.arange(8)*np.pi/4], tuile=.8)
    for x, y, z in ((-4.6, 74.5, 30.), (3.8, 83., 31.), (5.2, 72.5, 29.), (-2.4, 88., 32.)): f.balaye(np.stack([np.linspace(0, .5, 14)**2+x, np.full(14, y), np.linspace(z, z-g.uniform(9, 15), 14)], 1), [(.05*np.cos(t), .05*np.sin(t)) for t in np.arange(6)*np.pi/3], tuile=.4)


# ---------------------------------------------------------------- choeur
def choeur(L, R):
    for k, (y0, y1) in enumerate(zip(CHOEUR[:-1], CHOEUR[1:])):
        travee(L, 'Choeur_voute', -XN, XN, y0, y1, NAIS, CLE, None, s=60+k)
        for sg in (-1, 1):
            mur_haut(L, y0, y1, sg, 'Choeur_mur', arcade=False); pilier(L, sg*XN, y1, NAIS, 'Choeur_piles', sg=sg, z0=ZC); P = C.plan(sg*(XN-.7), (y0+y1)/2, (0., -sg)); socle(L('Choeur_mur_traits', 'pierre claire'), P, 3.6, ZC+1.); C.arcature(L('Choeur_mur_traits', 'pierre claire'), P, -3.4, 3.4, 5, ZC+1.15, ZC+7.4, w=.3)
    a = np.linspace(0, np.pi, 6); Q = np.stack([RA*np.cos(a), CA+RA*np.sin(a)], 1)
    for i, (p0, p1) in enumerate(zip(Q[:-1], Q[1:])):   # cinq pans ; les trois du fond sont des verrieres
        m = (p0+p1)/2; d = p1-p0; l = np.hypot(*d); P = C.plan(*m, tuple(-d/l)); n_ = V(*P(0, 0, 1.))-V(*P(0, 0, 0.)); P = P if n_[:2]@(V(0, CA)-m) > 0 else C.plan(*m, tuple(d/l)); B = [(-l*.35, l*.35, 5.5, 18.3)] if 0 < i < 4 else [(-l*.33, l*.33, 11., 18.5)]
        C.paroi(L('Abside_mur', 'pierre'), P, -l/2-.1, l/2+.1, 0, 31., B, 1.3, s=130+i); C.baie(L('Abside_traits', 'pierre claire'), P, B[0], .24, (10., 14.6) if 0 < i < 4 else (), 0, casse=.55 if i == 3 else 0.); C.cordon(L('Abside_traits', 'pierre claire'), P, -l/2, l/2, 4.3); C.colonnette(L('Abside_traits', 'pierre claire'), *(p1*.985+V(0, CA)*.015), ZC, NAIS, .24)
        ax = np.linspace(0, 1, 11); T = np.stack([np.concatenate([(p0+(p1-p0)*t)[None]*(1-w)+V(0, CA)[None]*w for w in ax]) for t in (0, .5, 1)]); Z = NAIS+(CLE-NAIS)*profil(1-ax)[None]+np.array([0, 1.4, 0])[:, None]*(1-ax)[None]; X = np.concatenate([T, Z[..., None]], -1); nappe(L('Abside_voute', 'pierre'), X, X[..., :2]/C.TUILE, -UP); L('Abside_voute_nerfs', 'pierre claire').balaye(X[2][:, :3]-V(0, 0, .1), V((-.2, .1), (-.22, -.12), (0, -.34), (.22, -.12), (.2, .1)), tuile=1.4)
    sol_choeur(L, R)


def sol_choeur(L, R):
    x0, x1, y0, y1 = TREMIE; Z = ZC
    for k in range(6): m = L('Sol_marches', 'dalle'); z = Z*(k+1)/6; [pave(m, (x, 88+k/3+.25, z-.1), (1.24, .56, .2), s=k*20+int(x+9)) for x in np.arange(-7.5, 7.6, 1.25)]
    for n, (a, b, c, d) in enumerate(((-8.4, 8.4, 90., 101.), (-8.4, 8.4, 101., y0), (-8.4, x0, y0, y1), (x1, 8.4, y0, y1), (-9., 9., y1, 123.4))): abbaye.dallage(L, f'Sol_choeur{n}', a, b, c, d, Z, 140+n, 1.)
    p = L('Tremie_mur', 'pierre'); bas = -7.4                          # l'escalier descend vers le nord
    for x, e in ((x0, 1), (x1, -1)): C.assises(p, C.plan(x, (y0+y1)/2+3, (0., e*1.)), -7, 7, bas, Z-.02, .42, .8, s=int(abs(x)*9)+e, jeu=.02); nappe(p, V([[x-e*.05, y0-.1, bas], [x-e*.05, y0-.1, Z]], [[x-e*.05, 120, bas], [x-e*.05, 120, Z]]).reshape(2, 2, 3), V([[0, 0], [0, 4]], [[7, 0], [7, 4]]).reshape(2, 2, 2), (e, 0, 0))
    nappe(p, V([[x0, y0, bas], [x0, y0, Z]], [[x1, y0, bas], [x1, y0, Z]]).reshape(2, 2, 3), V([[0, 0], [0, 4]], [[1, 0], [1, 4]]).reshape(2, 2, 2), (0, 1, 0))
    nappe(p, V([[x0, y1, -.35], [x0, 120, -3.4]], [[x1, y1, -.35], [x1, 120, -3.4]]).reshape(2, 2, 3), V([[0, 0], [0, 5]], [[1, 0], [1, 5]]).reshape(2, 2, 2), (0, 0, -1)); nappe(p, V([[x0, y1, -.35], [x0, y1, Z]], [[x1, y1, -.35], [x1, y1, Z]]).reshape(2, 2, 3), V([[0, 0], [0, 1]], [[1, 0], [1, 1]]).reshape(2, 2, 2), (0, -1, 0))
    n = int((120-y0)/.3)
    for k in range(n): y = y0+.3*k; z = Z-.18*(k+1); pave(L('Tremie_marches', 'dalle'), (0, y+.17, z-.12), (2.56, .36, .24), s=k)
    R['escalier'] = dict(haut=[0., y0+.2, Z], bas=[0., 116., Z-.18*(116-y0)/.3]); R['pierre'] = dict(p=[0., y1-.21, .42], a=-np.pi/2); L('Tremie_pierre', 'pierre claire').bloc((0, y1-.08, .42), (2.44, .26, 1.24), b=.05, use=.05, s=77, tuile=2.)   # remploi, face a qui descend


# ---------------------------------------------------------------- feu dans les hauteurs
def feu(L, R):
    """Charpente en flammes au-dessus des voutes ; rien ne descend sous les cles."""
    F = []
    for k in range(14):
        y = 4+k*6.2
        if abs(y-78) < 5: continue
        b = L(f'Comble_{k//5}', 'bois brule'); z = CLE+2
        for sg in (-1, 1): b.poutre((sg*9.4, y, z), (sg*g.uniform(.2, 3.4), y+g.normal(0, .5), z+g.uniform(7, 11)), .4, .46, use=.05, s=k)
        if g.random() < .7: b.poutre((-9.4, y, z+.2), (g.uniform(0, 9), y+g.normal(0, .4), z+g.uniform(-1.4, .6)), .42, .46, use=.05, s=k+30)
    for x in (-6, 6): L('Comble_pannes', 'bois brule').poutre((x, 2, CLE+5.6), (x, 66, CLE+5.2), .34, .36, use=.05, s=int(x))
    for cx, cy, w in ((-1, 26, 11), (1.2, 34, 13), (1.6, 50, 12), (-1.8, 58, 11), (0, 78.5, 15), (-15, 78.5, 9), (15, 78.5, 9)):
        
        for k in range(int(w*2.6)): axe = k % 3 == 2; C.ruban(L, (cx+g.uniform(-.5, .5)*w, cy+g.uniform(-3.9, 3.9), CLE+g.uniform(-.4, 3.6)), g.uniform(4.5, 10.5), g.normal(0, 1.1), g.uniform(1.2, 2.5), g.uniform(.7, 1.6), g.uniform(.55, 1.), nom='Feu_haut', axe=int(axe))
        F.append([cx, cy, CLE+2., 1., 34.])
    for k in range(26): a = g.uniform(0, 2*np.pi); cx, cy, r = [(-1, 26, 6), (1.2, 34, 6.4), (1.6, 50, 6.4), (-1.8, 58, 6)][k % 4]; p = V(cx+r*np.cos(a), cy+r*.8*np.sin(a)); z = NAIS+(CLE-NAIS)*max(profil(p[0]/XN), .55); C.ruban(L, (p[0], p[1], z+.3), g.uniform(1.4, 3.), g.normal(0, .4), g.uniform(.5, 1.), .3, .9, nom='Feu_levres')
    for x, y in ((0, 128.), (-7.5, 126.), (7.5, 126.)): C.brasier(L, x-5, x+5, y, 6., 19., .8, l=4.2, rangs=3, dy=2.4, nom='Feu_abside'); F.append([x, y, 14., 1., 26.])
    for x, y in ((-21, 10), (21, 12), (-21, 60), (38, 34), (-38, 40)): C.brasier(L, x-2, x+2, y, 6, 13, .5, l=3.6, rangs=2, nom='Feu_dehors')
    R['foyers'] = F


# ---------------------------------------------------------------- choeur debout
def rangs(L, R):
    """Gradins et barres d'appui ; la place de chaque chanteur est notee pour l'assemblage."""
    b = L('Gradins', 'bois'); f = L('Barres', 'fer'); P = []
    for sg in (-1, 1):
        for bl, (y0, y1) in enumerate(((14, 27.6), (29.4, 44), (46, 68))):
            for r, (x, z) in enumerate(RANGS):
                n = int((y1-y0)/1.9)
                for k in range(n):
                    for q in range(3): pave(b, (sg*(x-.34+.42*q), y0+(k+.5)*(y1-y0)/n, z-.03), (.4, (y1-y0)/n-.01, .06), fil=1, s=k*9+q+r*40)
                nappe(b, V([[sg*(x-.56), y0, 0], [sg*(x-.56), y0, z]], [[sg*(x-.56), y1, 0], [sg*(x-.56), y1, z]]).reshape(2, 2, 3), V([[0, 0], [0, z]], [[y1-y0, 0], [y1-y0, z]]).reshape(2, 2, 2)/1.4, (-sg, 0, 0))
                for y in (y0, y1): nappe(b, V([[sg*(x-.56), y, 0], [sg*(x-.56), y, z]], [[sg*(x+.7), y, 0], [sg*(x+.7), y, z]]).reshape(2, 2, 3), V([[0, 0], [0, z]], [[1.2, 0], [1.2, z]]).reshape(2, 2, 2)/1.4, (0, -1 if y == y0 else 1, 0))
                f.balaye([V(sg*(x-.28), y, z+1.08+.006*np.sin(y*3)) for y in np.linspace(y0, y1, 12)], [(.024*np.cos(t), .024*np.sin(t)) for t in np.arange(6)*np.pi/3], tuile=.5)
                for y in np.linspace(y0+.1, y1-.1, max(2, int((y1-y0)/2.4)+1)): f.balaye([V(sg*(x-.28), y, z), V(sg*(x-.28), y, z+1.08)], [(.02*np.cos(t), .02*np.sin(t)) for t in np.arange(6)*np.pi/3], tuile=.5)
                pas = (1.02, 1.9, 2.7)[r]; y = y0+.5+.35*r
                while y < y1-.4:
                    if g.random() > (.07, .2, .3)[r]: P.append([float(sg*x), float(y), float(z), int(sg)])
                    y += pas*g.uniform(.92, 1.1)
    R['chanteurs'] = P; print('chanteurs', len(P))


# ---------------------------------------------------------------- salles
def chambre(L, nom, x0, x1, y0, y1, z, h, trous, mat='pierre'):
    """Piece de pierre a plafond de solives. trous[cote] = (u0, u1, bas, haut), u compte depuis le milieu du mur."""
    e = .5
    for cote, (cx, cy, t, w) in dict(s=((x0+x1)/2, y0, (-1., 0.), x1-x0), n=((x0+x1)/2, y1, (1., 0.), x1-x0), o=(x0, (y0+y1)/2, (0., 1.), y1-y0), e=(x1, (y0+y1)/2, (0., -1.), y1-y0)).items():
        C.SOL = z; P = C.plan(cx, cy, t); q = L(nom+'_murs', mat); C.mur(q, C.dedans(P), np.linspace(-w/2-.12, w/2+.12, int(w/1.2)+2), np.r_[-.14, np.linspace(0, h, 5)[:-1], h+.12], trous.get(cote, []), e, None, C.TUILE, .025, len(nom)); C.SOL = 0.
    X = V([[x0, y0, z+h], [x0, y1, z+h]], [[x1, y0, z+h], [x1, y1, z+h]]).reshape(2, 2, 3); nappe(L(nom+'_plafond', 'bois'), X, X[..., :2]/1.5, -UP)
    for y in np.arange(y0+.6, y1, 1.3): L(nom+'_solives', 'bois').poutre((x0, y, z+h-.14), (x1, y, z+h-.14), .22, .26, use=.014, n=4, s=int(y*7))
    abbaye.dallage(L, 'Sol_'+nom, x0, x1, y0, y1, z, len(nom)*7, .9)


def passage(L, x0, x1, y, w, h, z=0.):
    """Epaisseur de mur entre deux salles : tableau, linteau, seuil."""
    p = L('Passages', 'pierre')
    for e in (-1, 1): nappe(p, V([[x0, y+e*w/2, z], [x0, y+e*w/2, z+h]], [[x1, y+e*w/2, z], [x1, y+e*w/2, z+h]]).reshape(2, 2, 3), V([[0, 0], [0, h]], [[x1-x0, 0], [x1-x0, h]]).reshape(2, 2, 2)/2, (0, -e, 0))
    for zz, d in ((z+h, -UP), (z+.005, UP)): X = V([[x0, y-w/2, zz], [x0, y+w/2, zz]], [[x1, y-w/2, zz], [x1, y+w/2, zz]]).reshape(2, 2, 3); nappe(p, X, X[..., :2]/2, d)


def dortoir(L, R):
    chambre(L, 'Dortoir', -31., -17.4, 26., 46., 0., 4.4, dict(e=[(-.85, .85, 0., 2.9)], o=[(-6, -4.8, 1.5, 3.2), (-.6, .6, 1.5, 3.2), (4.8, 6, 1.5, 3.2)])); passage(L, -17.5, -16., 36., 1.7, 2.9); k = 0
    for x, a in ((-29.8, np.pi), (-18.7, 0.)):
        for y in np.arange(27.6, 45, 2.25):
            if x > -20 and abs(y-36) < 1.6: continue
            c = L('Dortoir_lits', 'bois')
            for e in (-1, 1): c.poutre((x-1., y+e*.42, .3), (x+1., y+e*.42, .3), .09, .16, use=.008, s=k); [c.poutre((x+q, y+e*.42, 0), (x+q, y+e*.42, .62 if q*(-1 if x < -25 else 1) > 0 else .4), .09, .09, use=.006, s=k) for q in (-1., 1.)]
            for q in np.linspace(-.9, .9, 7): c.poutre((x+q, y-.42, .33), (x+q, y+.42, .33), .11, .03, use=.004, n=2, s=k)
            abbaye.paillasse(L, x, y, .34, a, 60+k)
            if k == 5: R['oreiller'] = dict(p=[float(x+(.72 if a == 0 else -.72)), float(y), .5], a=float(a))
            k += 1
    m = L('Dortoir_mobilier', 'bois')
    for y in (30, 41): auberge.banc(L, (-24.3, y, 0), np.pi/2, 2.2, s=int(y))
    garnir(L)


class Quart:
    """Piece tournee d'un quart de tour autour de z : ce qui s'etale selon x s'etale selon y, le devant regarde vers +x (sens = 1) ou -x."""
    def __init__(self, p, c, sens): self.p, self.c, self.r = p, np.asarray(c, float), rot(UP, -sens*np.pi/2)
    def grille(self, P, *a, **k): self.p.grille(P@self.r.T+self.c, *a, **k)
    def balaye(self, c, *a, **k): self.p.balaye(np.asarray(c)@self.r.T+self.c, *a, **k)


def coffre(L, x, y, a, s):
    """Petit coffre d'enfant : planches, couvercle a peine de travers, deux pentures."""
    g = np.random.default_rng(s); b, f = Piece(), Piece(); l, w, h = .74, .36, .30
    for e in (-1, 1): b.bloc((0, e*(w/2-.015), h/2+.03), (l, .03, h), b=.006, use=.005, s=s+e, tuile=1.2, fil=0); b.bloc((e*(l/2-.02), 0, h/2+.03), (.03, w-.05, h-.01), b=.005, use=.004, s=s+3+e, tuile=1.2, fil=1); b.bloc((e*(l/2-.07), 0, .02), (.07, w, .05), b=.006, use=.006, s=s+8+e, tuile=1.2)
    b.bloc((0, 0, .07), (l-.05, w-.04, .02), b=.003, s=s+5, tuile=1.2, fil=0); t = rot(UP, g.normal(0, .035)); c = Piece()
    for e in (-1, 1): c.bloc((0, e*.098, 0), (l+.04, .19, .032), b=.008, use=.006, s=s+11+e, tuile=1.2, fil=0)
    b.plus(c.pose(t, (0, g.normal(0, .008), h+.048)))
    for e in (-.24, .24): f.bloc((e, 0, h+.068), (.035, w+.03, .006), b=.002, use=.002, s=s+20); f.bloc((e, -w/2-.004, h-.03), (.035, .006, .12), b=.002, use=.002, s=s+21)
    R = rot(UP, a+g.normal(0, .05)); L('Dortoir_coffres', 'bois').plus(b.pose(R, (x, y, 0))); L('Dortoir_pentures', 'fer rouille').plus(f.pose(R, (x, y, 0)))


def garnir(L):
    """Ce que les enfants ont laisse en montant chanter : coffres et sabots au pied des lits, robes de semaine aux pateres, deux tablees de bols."""
    from suies import petit_sabot
    g = np.random.default_rng(4411); Y = np.arange(27.6, 45, 2.25); OUEST, EST = (-29.8, 1), (-18.7, -1)
    for k, (x, e) in ((0, OUEST), (1, OUEST), (3, OUEST), (7, OUEST), (0, EST), (2, EST), (6, EST)): coffre(L, x+e*1.32, Y[k]+g.normal(0, .06), np.pi/2 if e > 0 else -np.pi/2, 40+k*7+e)
    for k, (x, e) in ((2, OUEST), (4, OUEST), (6, OUEST), (1, EST), (5, EST), (7, EST)):
        for q in (-1, 1): L('Dortoir_sabots', 'bois pale').plus(petit_sabot(.185).pose(rot(UP, (0 if e > 0 else np.pi)+g.normal(0, .45)), (x+e*(1.18+g.uniform(0, .1)), Y[k]+q*.06+g.normal(0, .012), .004)))
    for k, (x, e) in ((0, OUEST), (2, OUEST), (3, OUEST), (6, OUEST), (7, OUEST), (1, EST), (2, EST), (6, EST)):
        d = g.uniform(.05, .35); auberge.drap(L, (x+e*d, Y[k]+g.normal(0, .05), .47), (1.15, .92), g.normal(0, .12), 300+k*5+e, 'couverture' if (k+e) % 3 else 'couverture brune', .06, nom='Couvertures_dortoir')
    t, b = L('Dortoir_robes', 'lin'), L('Dortoir_pateres', 'bois')
    for x, e, ya, yb, H in ((-30.94, 1, 31.55, 34.95, (31.8, 32.35, 33.3, 34.5)), (-30.94, 1, 37.05, 40.4, (37.4, 38.6, 39.15)), (-17.46, -1, 28.2, 31.9, (28.6, 29.9, 30.5)), (-17.46, -1, 39.2, 43.4, (39.6, 41.2, 42.9))):
        b.poutre((x, ya, 2.06), (x, yb, 2.06), .035, .13, use=.006, s=int(ya))
        for y in np.arange(ya+.25, yb, .55): b.poutre((x, y, 2.05), (x+e*.11, y, 2.09), .025, .025, use=.002, n=2, s=int(y*9))
        for i, y in enumerate(H): robe(Quart(t, (x+e*.13, y, 0), e), 0., 0., 2.05, .92+.1*(i % 3), 50+i+int(y))
    for y in (30, 41):
        auberge.table(L, (-25.02, y, 0), np.pi/2, 2.5, s=80+y); auberge.banc(L, (-25.78, y+.1, 0), np.pi/2+.04, 2.1, s=90+y)
        for i in range(6): auberge.vaisselle(L, (-25.02+(.2 if i % 2 else -.2)+g.normal(0, .02), y-.95+.38*i+g.normal(0, .04), .786), 'bol', 20+i+y)
        auberge.vaisselle(L, (-25.0, y+.62, .786), 'cruche', 7+y); auberge.chandelle(L, (-24.98, y-.1, .786), .055, .021, 60+y)


def sacristie(L, R):
    chambre(L, 'Sacristie', 17.4, 27., 34., 44., 0., 4.4, dict(o=[(.45, 2.15, 0., 2.9)], e=[(-.6, .6, 1.6, 3.2)])); passage(L, 16., 17.5, 40.3, 1.7, 2.9); b = L('Sacristie_bois', 'bois'); t = L('Sacristie_robes', 'lin')
    for y in (35., 43.2): b.poutre((18.4, y, 1.95), (26., y, 1.95), .07, .1, use=.006, s=int(y))
    for k in range(17): robe(t, 18.8+.43*(k % 9)*1.8 if k < 9 else 19.+.86*(k-9), 35.03 if k < 9 else 43.17, 1.86, 1.42 if k % 4 else 1.05, k)
    auberge.table(L, (22.4, 39., 0), 0., 2.6, s=77); robe_posee(L, R, 22.4, 39., .8); auberge.chandelle(L, (23.4, 39.3, .8), .09, .025, 5); auberge.banc(L, (22.4, 37.8, 0), 0., 2.2, s=78)


def robe(p, x, y, z, h, s):
    """Robe de choeur pendue a sa patere : epaules, manches vides, plis qui s'ouvrent vers le bas."""
    t = np.linspace(0, 1, 13); a = np.linspace(0, 2*np.pi, 25); T, A = np.meshgrid(t, a, indexing='ij'); r = .05+.17*lisse(0, .16, T)+.09*T; w = 1+.24*T*np.sin(A*7+s)+.1*T*np.sin(A*3+2*s); P = np.stack([x+r*w*np.cos(A), y+.34*r*w*np.sin(A), z-h*T-.1*np.abs(np.cos(A))*lisse(0, .16, T)*(1-T)], -1)
    p.grille(P, np.stack([A/3, T*h], -1), envers=True); p.grille(P, np.stack([A/3, T*h], -1))
    for e in (-1, 1): k = np.linspace(0, 1, 7); c = np.stack([x+e*(.17+.1*k), np.full(7, y+.02), z-.13-.62*k], 1); p.balaye(c, [(.07*np.cos(q)*(1+.3*np.sin(3*q)), .035*np.sin(q)) for q in np.arange(10)*np.pi/5], ech=.8+.7*k, tuile=1., bouts=False)


def robe_posee(L, R, x, y, z):
    """Robe d'enfant trop grande etalee sur la table, une manche qui depasse : la lettre est dedans."""
    u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(-1, 1, 18), indexing='ij'); l = .2+.2*u; X = np.stack([x-.62+1.2*u, y+v*l, z+.022+.028*np.abs(fbm(np.stack([u*3, v*1.5, 0*u], -1), 1.6, 3, 4))+.02*(1-np.abs(v)**4)], -1); nappe(L('Robe_enfant', 'lin'), X, X[..., :2], UP)
    for e in (-1, 1):
        k, w = np.meshgrid(np.linspace(0, 1, 12), np.linspace(-1, 1, 8), indexing='ij'); X = np.stack([x-.5+.18*k+w*(.08+.05*k), y+e*(.16+.48*k), z+.03+.03*(1-w**2)+.012*fbm(np.stack([k*4, w, 0*k+e], -1), 2, 2, 6)], -1); nappe(L('Robe_enfant', 'lin'), X, X[..., :2], UP)
    R['manche'] = dict(p=[x-.32, y-.6, z+.075], a=-np.pi/2)


def lambris(L, z, x=30.93, h=1.02):
    """Bas de mur en planches debout le long du mur de l'image, plinthe et main courante, trois planches arrachees."""
    g = np.random.default_rng(97); p = L('Primas_lambris', 'bois'); y = 56.35; k = 0
    while y < 69.6:
        w = g.uniform(.2, .31); k += 1
        if k not in (9, 10, 31): p.bloc((x-.022+g.uniform(-.006, .006), y+w/2, z+.1+h/2+g.uniform(-.008, .004)), (.034, w-.012, h), rot((1, 0, 0), g.normal(0, .004)), b=.006, use=.005, s=k, tuile=1.5, fil=2)
        y += w
    p.poutre((x-.05, 56.3, z+.07), (x-.05, 69.7, z+.07), .09, .15, use=.005, s=61); p.poutre((x-.055, 56.3, z+1.13), (x-.055, 63.8, z+1.13), .1, .055, use=.004, s=62); p.poutre((x-.055, 65., z+1.13), (x-.055, 69.7, z+1.13), .1, .055, use=.004, s=63)


def tenture(L, x, y0, y1, z, h, s):
    """Tenture de laine a gros plis sur sa tringle, bas dechire ; elle pend a une main du mur."""
    u, v = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 26), indexing='ij'); q = np.stack([u*3, v*.5, 0*u+s], -1); l = y1-y0
    d = .02+.085*(.45+.55*v)*(1+np.sin(u*l*13+2.4*fbm(q, 1., 2, s)))/2+.02*fbm(np.stack([u*7, v*4, 0*u+s], -1), 1., 2, s+1); b = h*(1-.05*np.abs(fbm(np.stack([u*9, 0*u, 0*u+s], -1), 1.4, 3, s+2)))
    P = np.stack([x-d, y0+l*u+.03*np.sin(v*3+s)*v, z-b*v-.03*np.abs(np.sin(u*np.pi*9))*(1-v)**3], -1); U = np.stack([u*l*1.35, v*h], -1)/1.1; p = L('Primas_tentures', 'couverture brune')
    p.grille(P, U); p.grille(P-(.012, 0, 0), U, envers=True); f = L('Primas_tringles', 'fer'); f.poutre((x-.06, y0-.16, z+.03), (x-.06, y1+.16, z+.03), .028, .028, use=.001, s=s)
    for y in (y0-.08, (y0+y1)/2, y1+.08): f.poutre((x-.06, y, z+.03), (x+.12, y, z+.03), .03, .03, use=.001, s=s)


def primas(L, R):
    z = 5.; chambre(L, 'Primas', 17.4, 31., 56., 70., z, 4.6, dict(s=[(1.3, 3.1, 0., 2.7), (-5.4, -2.6, .75, 3.4)]))
    # escalier droit : palier a la porte du bas-cote, puis vingt-huit marches vers l'est et le nord
    p = L('Primas_marches', 'dalle'); m = L('Primas_cage', 'pierre'); n = 28
    passage(L, 16., 17.4, 52.6, 1.7, 2.9)
    for k in range(n): t = k/(n-1); y = 45.+.31*k+.4; pave(p, (22.1, y+.2, z*(k+1)/n-.1), (2., .44, .2), s=k)
    # mur d'echiffre : il ferme le vide sous les marches
    Y = np.linspace(45.42, 54.0, 45); hy = np.clip(z*(np.floor((Y-45.38)/.31)+1)/n-.08, .04, z-.08); T = np.linspace(0, 1, 12)
    X = np.stack([np.full((45, 12), 21.16), np.repeat(Y[:, None], 12, 1), hy[:, None]*T[None]], -1); X[..., 0] += .018*fbm(X, .5, 3, 14); nappe(m, X, X[..., 1:]/C.TUILE, (-1, 0, 0))
    X = V([[21.12, 54.02, 0.], [21.12, 54.02, z-.1]], [[23.3, 54.02, 0.], [23.3, 54.02, z-.1]]).reshape(2, 2, 3); nappe(m, X, X[..., [0, 2]]/C.TUILE, (0, 1, 0))
    abbaye.dallage(L, 'Sol_primas_bas', 17.4, 23.2, 44.4, 54., 0., 31, .9)
    abbaye.dallage(L, 'Sol_primas_haut', 20.9, 23.2, 53.9, 56., z, 32, .8)
    for (x, y, tt, w, h) in ((17.4, 49.8, (0., 1.), 5.8, 0), (23.3, 50.2, (0., -1.), 5.8, 0), (20.3, 44.4, (-1., 0.), 3., 0)):
        P = C.plan(x, y, tt); C.mur(m, C.dedans(P), np.linspace(-w, w, 9), np.linspace(0, 9.4, 7), [(52.6-49.8-.85, 52.6-49.8+.85, 0., 2.9)] if x == 17.4 else [], .5, None, C.TUILE, .025, 5)
    X = V([[17.4, 44.4, 9.4], [17.4, 56., 9.4]], [[23.3, 44.4, 9.4], [23.3, 56., 9.4]]).reshape(2, 2, 3); nappe(m, X, X[..., :2]/2, -UP)
    P = C.plan(19.1, 55.95, (1., 0.)); C.mur(m, C.dedans(P), np.linspace(-1.75, 1.75, 4), np.linspace(0, 9.4, 6), [], .3, None, C.TUILE, .02, 9)
    P = C.plan(22.1, 55.95, (1., 0.)); C.mur(m, C.dedans(P), np.linspace(-1.25, 1.25, 3), np.linspace(0, z, 5), [], .3, None, C.TUILE, .02, 10); C.mur(m, C.dedans(P), np.linspace(-1.25, 1.25, 3), np.linspace(z+2.7, 9.4, 3), [], .3, None, C.TUILE, .02, 11)
    b = L('Primas_bois', 'bois'); auberge.table(L, (24.4, 66.6, z), 0., 2.2, s=91); auberge.chandelle(L, (25.1, 66.7, z+.8), .05, .03, 8); auberge.banc(L, (24.4, 67.7, z), 0., 1.6, s=92)
    for e in (-1, 1): b.poutre((19.+e*.75, 63.2, z), (19.+e*.75, 63.2, z+2.3), .13, .13, use=.006, s=3); b.poutre((19.+e*.75, 65.5, z), (19.+e*.75, 65.5, z+2.3), .13, .13, use=.006, s=4); b.poutre((19.+e*.75, 63.2, z+.42), (19.+e*.75, 65.5, z+.42), .1, .22, s=5)
    abbaye.paillasse(L, 19., 64.3, z+.46, -np.pi/2, 88); f = L('Primas_image', 'laiton vieux'); M = C.plan(30.96, 64.4, (0., -1.)); C.SOL = z; C.moulure(f, M, [(-.55, 1.15), (.55, 1.15), (.55, 2.65), (-.55, 2.65)], V((0, -.01), (.02, .07), (.08, .09), (.13, .02)), True); C.SOL = 0.
    q = 30.9; X = V([[q, 64.95, z+1.15], [q, 64.95, z+2.65]], [[q, 63.85, z+1.15], [q, 63.85, z+2.65]]).reshape(2, 2, 3); nappe(L('Primas_toile', 'panneau couronne'), X, V([[0, 0], [0, 1]], [[1, 0], [1, 1]]).reshape(2, 2, 2), (-1, 0, 0))
    lambris(L, z); auberge.banc(L, (30.55, 62.75, z), np.pi/2, 1.5, s=94)
    for k, (y0, y1) in enumerate(((57.3, 59.9), (66.6, 69.3))): tenture(L, 30.86, y0, y1, z+4.05, 2.9, 40+k)
    R['image'] = dict(p=[30.88, 64.4, z+1.9], a=np.pi, l=1.1, h=1.5); R['corps'] = dict(p=[30.1, 64.2, z], a=np.pi); R['fenetre'] = dict(p=[28.2, 56., z+2.], a=-np.pi/2)


def ignis_salle(L, R, x=-39., y=82., r=12.6, bas=-8.):
    """Chambre ronde du coeur : le mur de l'est est l'envers du bras du transept, la voute s'ouvre sur l'incendie."""
    a0 = np.arcsin(4.9/r); a = np.linspace(a0, 2*np.pi-a0, 73); p = L('Coeur_mur', 'pierre'); q = L('Coeur_nerfs', 'pierre claire'); K = np.stack([x+r*np.cos(a), y+r*np.sin(a)], 1)
    z = np.linspace(bas, 20., 21); P = np.stack([np.repeat(K[:, None, 0], 21, 1), np.repeat(K[:, None, 1], 21, 1), np.repeat(z[None], 73, 0)], -1); P[..., :2] += (P[..., :2]-V(x, y))/r*(.05*fbm(P, .7, 3, 6))[..., None]
    nappe(p, P, np.stack([np.repeat((a*r)[:, None], 21, 1), np.repeat(z[None], 73, 0)], -1)/C.TUILE, -(P[36, 10]-V(x, y, P[36, 10, 2])))
    A = np.linspace(0, 2*np.pi, 97); t = np.linspace(0, 1, 13); rr = r-(r-2.8)*t; zz = 20+7.5*np.sqrt(np.maximum(1-(1-t)**2, 0)); D = np.stack([x+rr[None]*np.cos(A)[:, None], y+rr[None]*np.sin(A)[:, None], np.repeat(zz[None], 97, 0)], -1); D[..., 2] += .05*fbm(D, .7, 3, 9)
    p.grille(D, np.stack([A[:, None]*(rr[None]+r)/2, np.repeat((t*12)[None], 97, 0)], -1)/C.TUILE, envers=True); p.grille(D+V(0, 0, .5), D[..., :2]/C.TUILE)  # anneau ferme : nappe() ne sait pas l'orienter
    for k in range(12):
        w = 2*np.pi*(k+.5)/12; u = V(np.cos(w), np.sin(w), 0)
        if np.cos(w) < .9: C.colonnette(q, x+(r-.2)*u[0], y+(r-.2)*u[1], .1, 20., .26)
        q.balaye(np.stack([x+(rr-.15)*u[0], y+(rr-.15)*u[1], zz-.1], 1), V((-.24, .15), (-.26, -.15), (0, -.42), (.26, -.15), (.24, .15)), tuile=1.4)
    for h in (5.6, 13.2): q.balaye(np.c_[K[::2], np.full(37, h)], V((0, -.1), (.12, -.1), (.2, .05), (.2, .16), (0, .2)), tuile=1.4)
    q.balaye(np.stack([x+2.8*np.cos(A[::4]), y+2.8*np.sin(A[::4]), np.full(25, 27.6)], 1), V((-.3, -.2), (.3, -.2), (.3, .35), (-.3, .35)), tuile=1.4)
    abbaye.dallage(L, 'Sol_coeur', x-r, x+r, y-r, y+r, bas, 71, 1.4); abbaye.dallage(L, 'Sol_coeur_seuil', -27.7, -25.9, 80., 84., 0., 72, .9)
    m = L('Coeur_seuil', 'pierre'); nappe(m, V([[-27.7, 80, bas], [-27.7, 80, 0]], [[-27.7, 84, bas], [-27.7, 84, 0]]).reshape(2, 2, 3), V([[0, 0], [0, 3]], [[1, 0], [1, 3]]).reshape(2, 2, 2), (-1, 0, 0))


def encombre(L, R):
    """Pierres tombees des voutes, planches noircies, cierges : tout est contre les murs, l'allee reste libre."""
    n = 0
    while n < 210:
        k = g.integers(3); x, y = [(g.choice([-1, 1])*g.uniform(9.9, 15.4), g.uniform(4, 69)), (g.choice([-1, 1])*g.uniform(4, 25), g.uniform(71.5, 87)), (g.choice([-1, 1])*g.uniform(7.1, 7.7), g.uniform(20, 62))][k]
        if x < -20 and abs(y-82) < 3: continue
        L(f'Gravats_{int(y//30)}', 'gravats').plus(rocher(g, abs(g.normal(0, .22))+.06, 5).pose(rot(UP, g.uniform(0, 6)), (x, y, .04))); n += 1
    for cx, cy in ((-12.6, 27.), (12.2, 34.), (12.8, 51.), (-12.2, 58.), (15., 84.)):
        for _ in range(26): d = g.normal(0, 1.1, 2); r = g.uniform(.15, .55)*np.exp(-.12*(d@d)); L(f'Eboulis_{int(cy//30)}', 'gravats').plus(rocher(g, r, 5).pose(rot(UP, g.uniform(0, 6)), (cx+d[0]*1.2, cy+d[1]*1.3, .7*np.exp(-.5*(d@d))*g.uniform(.2, 1))))
        for _ in range(3): a = g.uniform(0, 3.1); q = V(np.cos(a), np.sin(a), 0)*g.uniform(1, 2); L('Poutres_chute', 'bois brule').poutre(V(cx, cy, .35)-q, V(cx, cy, 1.3)+q, .32, .34, use=.05, s=int(a*99))


PARTIES = dict(coeur=ignis_salle, nef=nef, croisee=croisee, choeur=choeur, feu=feu, rangs=rangs, salles=lambda L, R: (dortoir(L, R), sacristie(L, R), primas(L, R), encombre(L, R)))


def fusion(D, sortie):
    R = {}
    for n in PARTIES: R.update(json.load(open(f'{D}/r_{n}.json')))
    R['axe'] = [(0., float(y), 0. if y < 88 else ZC) for y in np.arange(4, 99, 1.)]+[(.9, 98.6, ZC), (1.8, 99.2, ZC), (2.7, 99.8, ZC)]+[(3.4, float(y), ZC) for y in np.arange(100.5, 105.6, 1.)]+[(2.5, 105.2, ZC)]+[(1.6, 105., ZC)]; h, b = R['escalier']['haut'], R['escalier']['bas']; R['axe'] += [tuple(h[i]+(b[i]-h[i])*t for i in range(3)) for t in np.linspace(0, 1, 15)]; R['file'] = [(-13+k, -4., 0.) for k in range(10)]+[(-3+1.*k, -4+.45*k, 0.) for k in range(4)]+[(0., float(y), 0.) for y in range(-2, 4)]+R['axe']
    json.dump(R, open(sortie, 'w'))


if __name__ == '__main__':
    D, n = sys.argv[1:3]
    if n == 'fusion': fusion(D, sys.argv[3]); sys.exit()
    g = np.random.default_rng(909+len(n)); C.g = np.random.default_rng(31+len(n)); L = Lot(); R = {}; PARTIES[n](L, R); L.ecrit(f'{D}/m_{n}.vmsh'); json.dump(R, open(f'{D}/r_{n}.json', 'w')); t = {}
    for (q, m), p in L.o.items(): t[q.split('_')[0]] = t.get(q.split('_')[0], 0)+p.tris()
    print(n, 'triangles', sum(t.values()), 'objets', len(L.o), ', '.join(f'{k} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:12]))
