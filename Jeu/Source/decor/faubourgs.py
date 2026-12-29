"""Les Faubourgs : marche sous le colosse, traversee de la cuirasse, ruelles contre la Muraille des Litanies. Usage : python faubourgs.py dossier_sortie reperes.json"""
import json
import sys
import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
import terrain
import abbaye
import brume
import colosse
import lire
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot, vers
from maconnerie import assises, bardeaux
from paludes import pieu, planches, rond

V = lambda *a: np.array(a, float)
MUR, HMUR, YSUD, YNORD = 13., 15., 22., 112.          # face ouest du rempart, hauteur, face sud, bout nord
TOURS, RT, HT = [(15., 21.), (15., 51.), (15., 84.)], 4.2, 21.
CONTREFORTS = (31., 41., 62., 73.)
RUE_O, RUE_E = 3.2, 9.2                               # facades ouest et est
COUR = (-6.2, -.2, 36., 46.)                          # x0, x1, y0, y1
MARELLE = (-2.6, 41.2)
PAS = .5; GX, GY = np.arange(-50, 82, PAS), np.arange(-66, 42, PAS); PIED = None
HDIGUE = 8.2; YDEBUT = -118


def onde(y): y = np.asarray(y, float); return .95*np.sin((y-30)/10.5)*lisse(26, 36, y)      # la ruelle serpente
def biais(y): return -float(np.arctan((onde(y+.5)-onde(y-.5))))


def decale(y): return 18.*lisse(-38, -87, y)      # la crete regarde le colosse de trois quarts


def axe(y):
    y = np.asarray(y, float); return decale(y)+6.2*lisse(4, 26, y)+onde(y)+.5*np.sin(y/9.)*lisse(-34, -46, y)


def file(y): return axe(y)-.75


def au(y, d): return float(axe(y))+d


def pied(L):
    """Distance au metal qui touche le sol, pour y amonceler la terre."""
    global PIED
    M = np.zeros((len(GX), len(GY)), bool)
    for (nom, _), p in L.o.items():
        if not nom.startswith('Colosse'): continue
        for q in p.q:
            c = np.concatenate([q.mean(1), q.reshape(-1, 3)]); c = c[(c[:, 2] > -1.) & (c[:, 2] < .6)]; i = np.round((c[:, 0]-GX[0])/PAS).astype(int); j = np.round((c[:, 1]-GY[0])/PAS).astype(int); k = (i >= 0) & (j >= 0) & (i < len(GX)) & (j < len(GY)); M[i[k], j[k]] = True
    PIED = distance_transform_edt(~M)*PAS


def talus(x, y):
    if PIED is None: return 0*x+9.
    return map_coordinates(PIED, [np.ravel((x-GX[0])/PAS), np.ravel((y-GY[0])/PAS)], order=1, mode='constant', cval=30.).reshape(np.shape(x))


def digue(y):
    u = HDIGUE*(y+117)/25; u = .5*(u+HDIGUE-np.sqrt((u-HDIGUE)**2+.9)); return .5*(u+np.sqrt(u*u+.6))*lisse(-60, -85, y)      # levee qui retient les Paludes ; la crete cache le marche


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); al = np.abs(x-axe(y))
    z = .07*fbm(p, .22, 3, 61)+.025*fbm(p, 1.3, 3, 62)-.05*np.exp(-((al-.85)/.22)**2)+lisse(5, 18, al)*.25*fbm(p, .1, 3, 63)+lisse(30, 90, al)*(2.4*fbm(p, .03, 3, 64)+.4)
    libre = lisse(2.9, 4.5, al)*lisse(-32, -28, y)*lisse(5, 1.5, y)+lisse(-28, -32, y)*lisse(3, 5, al)+lisse(1.5, 5, y)*lisse(3, 5, al)
    z = z+libre*np.exp(-(talus(x, y)/1.25)**2)*(.62+.55*fbm(p, .5, 3, 65))
    cour = lisse(COUR[0]-1, COUR[0], x)*lisse(3.4, 2.6, x)*lisse(COUR[2]-1, COUR[2], y)*lisse(COUR[3]+1, COUR[3], y); z = z*(1-.92*cour)
    creux = lisse(-114, -107, y)*lisse(-87.5, -93, y); return z+digue(y)+creux*lisse(2.75, 4.6, al)*(2.3+.5*fbm(p, .35, 3, 71))


H = lambda x, y: float(hauteur(x, y))
terrain.axe, terrain.hauteur = axe, hauteur
import route, auberge
route.H = H; route.axe = axe; abbaye.H = H


def relief(L):
    x = np.r_[np.arange(-260, -60, 25), np.arange(-60, -26, 2.5), np.arange(-26, -9, .9), np.arange(-9, 14.5, .4), np.arange(14.5, 26, .6), np.arange(26, 30, 1.2), np.arange(30, 80, 2.5), np.arange(80, 261, 25)]
    y = np.r_[np.arange(-260, -125, 25), np.arange(-122, -119, 1.5), np.arange(-119, 100, .62), np.arange(100, 130, 3), np.arange(130, 261, 25)]
    X, Y = np.meshgrid(x, y, indexing='ij'); Q = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); al = np.abs(X-axe(Y)); rue = lisse(26, 30, Y)
    v = np.maximum(lisse(3.1, 1.7, al+fbm(p, .7, 3, 31)*.8), rue*lisse(1.5, 3, X)*lisse(13.5, 12, X)*.85); bo = np.clip(np.exp(-((al-.85)/.3)**2)*.7+lisse(.1, .5, fbm(p, .28, 3, 35))*.7+.25*rue, 0, 1); c = np.stack([np.ones_like(v), v, bo], -1)
    bx = [0, *np.searchsorted(x, (-26, -9, 14.5, 40)), len(x)-1]; by = [0, *np.searchsorted(y, (-56, -28, 3, 30, 60)), len(y)-1]
    for i in range(5):
        for j in range(6): a, b, e, f = bx[i], bx[i+1]+1, by[j], by[j+1]+1; P = np.stack([X, Y, Q], -1)[a:b, e:f]; L(f'Terrain_{i}{j}', 'sol').grille(P, P[..., :2]/2.4, c[a:b, e:f])


# rempart
FR = .022                                              # fruit du parement
def face_o(y0): return lambda u, z, d: np.stack(np.broadcast_arrays(MUR+FR*z-d, y0-u, z), -1)
def face_s(x0): return lambda u, z, d: np.stack(np.broadcast_arrays(x0+u, YSUD+FR*z-d, z), -1)
def ronde(c, r): return lambda u, z, d: np.stack(np.broadcast_arrays(c[0]+(r-.03*z+d)*np.cos(u/r), c[1]+(r-.03*z+d)*np.sin(u/r), z), -1)


def bande(p, P, U, z0, z1, d0, d1, uv, ok=None):
    """Ruban horizontal entre deux hauteurs, face vers l'exterieur."""
    A, B = P(U, 0*U+z0, 0*U+d0), P(U, 0*U+z1, 0*U+d1); a, b = np.stack([U/uv[0], 0*U+uv[1]], -1), np.stack([U/uv[0], 0*U+uv[2]], -1); k = np.ones(len(U)-1, bool) if ok is None else ok; p.quads(np.stack([A[:-1], A[1:], B[1:], B[:-1]], 1)[k], np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1)[k])


RELIEF_PRIERE = (.1, 2)   # saillie des bandeaux graves (m), rangs de sommets en hauteur


def litanie(L, nom, P, u0, u1, z, h=.95, pas=1., haut=None):
    """Bandeau de prieres gravees, entre deux moulures."""
    U = np.linspace(u0, u1, max(2, int((u1-u0)/pas)+1)); ok = None if haut is None else np.minimum(haut(U[:-1]), haut(U[1:])) > z+h+.5; s_, n_ = RELIEF_PRIERE; T_ = np.linspace(0, 1, n_); [bande(L(nom, 'litanie'), P, U, z+h*a_, z+h*b_, s_, s_, (h*8, a_, b_), ok) for a_, b_ in zip(T_[:-1], T_[1:])]; m = L(nom+'_moulure', 'pierre claire')
    for a, b, d0, d1 in ((z-.16, z-.1, -.05, .2), (z-.1, z, .2, .17), (z, z+.004, .17, .1), (z+h-.004, z+h, .1, .17), (z+h, z+h+.1, .17, .2), (z+h+.1, z+h+.17, .2, -.05)): bande(m, P, U, a, b, d0, d1, (1.6, a/1.6, (b+abs(d1-d0))/1.6), ok)


def pan(L, nom, P, u0, u1, haut, s, fin=True, bandes=(4.5, 9.6)):
    """Parement d'assises devant un fond ; haut(u) : sommet, abattu la ou le mur est breche."""
    for k, a in enumerate(np.arange(u0, u1-.5, 22.)):
        b = min(a+22., u1); U = np.linspace(a, b, max(2, int((b-a)/.8)+1)); t = haut(U); f = P(U, 0*U-1., 0*U-.05); g = P(U, t-.2, 0*U-.05); uv = np.stack([np.stack([U, 0*U-1], -1), np.stack([U, t-.2], -1)], 1)/2.2
        L(f'{nom}_fond{k}', 'pierre').quads(np.stack([f[:-1], f[1:], g[1:], g[:-1]], 1), np.stack([uv[:-1, 0], uv[1:, 0], uv[1:, 1], uv[:-1, 1]], 1))
        if fin: assises(L(f'{nom}_{k}', 'pierre'), P, a, b, -.35, HMUR, .58, 1.2, libre=lambda u, z: z < haut(u)+.02, s=s+k, manque=.02, jeu=.05)
        for z in bandes: litanie(L, f'{nom}_priere{k}', P, a, b, z, haut=haut)


def creneaux(L, nom, P, u0, u1, z, haut=None, s=0, pas=2.5):
    """Corbeaux, parapet et merlons."""
    g = np.random.default_rng(s)
    def bl(u, zz, d, l, e, h, k):
        A, B = P(V(u-.05), V(zz), V(0.)), P(V(u+.05), V(zz), V(0.)); t = (B-A).ravel()[:3]; t = V(t[0], t[1], 0); t /= np.linalg.norm(t); n = V(t[1], -t[0], 0); c = P(V(u), V(zz), V(d)).ravel(); L(nom, 'pierre').bloc(c, (l, e, h), np.stack([t, n, UP], 1)@rot(UP, g.normal(0, .006)), b=.035, use=.02, s=k, tuile=1.6)
    for k, u in enumerate(np.arange(u0+.6, u1, pas/2)):
        if haut is not None and haut(u) < z-.3: continue
        bl(u, z-.45, .2, .36, .75, .5, k); bl(u, z+.3, .3, pas/2-.02, .5, .95, k+100)
        if k % 2: bl(u, z+1.32, .3, 1.45*pas/2.5+g.normal(0, .04), .5, 1.1, k+300)


def breche(x):
    """Sommet du mur sud, enfonce la ou le dieu l'a enjambe."""
    x = np.asarray(x, float); p = np.stack([x, 0*x, 0*x], -1); return HMUR-(6.8+1.6*fbm(p, .5, 3, 5))*lisse(25, 30, x)*lisse(47, 41, x)*(1+.18*bruit(p, .9, 6))


def rempart(L):
    plat = lambda u: 0*np.asarray(u, float)+HMUR
    for k, (a, b) in enumerate([(YNORD-84-3.9, YNORD-24.3), (0, YNORD-84-3.9)]): pan(L, f'Rempart_o{k}', face_o(YNORD), *sorted((min(a, b), max(a, b))), plat, 10+7*k)
    creneaux(L, 'Rempart_creneaux_o', face_o(YNORD), 0, YNORD-25, HMUR, s=1)
    hs = lambda u: breche(19.+np.asarray(u, float)); pan(L, 'Rempart_s', face_s(19.), 0, 44, hs, 40); pan(L, 'Rempart_loin', face_s(63.), 0, 90, plat, 60, fin=False); creneaux(L, 'Rempart_creneaux_s', face_s(19.), 0, 74, HMUR, lambda u: breche(19.+u), 2)
    L('Rempart_dessus', 'pierre').quads([[(MUR+.3, 25, HMUR), (MUR+4, 25, HMUR), (MUR+4, YNORD, HMUR), (MUR+.3, YNORD, HMUR)]], tuile=2.)
    g = np.random.default_rng(8)      # pierres tombees au pied de la breche
    for k in range(34): x, y = g.uniform(26, 47), YSUD-abs(g.normal(0, 2.4))-.3; r = g.uniform(.25, .8); L('Eboulis', 'pierre').bloc((x, y, H(x, y)+r*.25), (r*1.6, r, r*.8), rot(g.normal(size=3), g.uniform(0, 1.2)), b=.05, use=.04, s=k, tuile=1.6)
    for k, c in enumerate(TOURS):
        P = ronde(c, RT); u0, u1 = RT*np.radians(95 if k else 105), RT*np.radians(268 if k else 352); fe = [(np.radians(q)*RT, z) for q, z in ((205, 7.), (182, 12.5), (228, 12.5), (300, 8.))]
        libre = lambda u, z: np.all([(np.abs(u-a) > .16) | (np.abs(z-b) > .75) for a, b in fe], 0)
        assises(L(f'Tour_{k}', 'pierre'), P, u0, u1, -.35, HT, .58, 1.1, libre=libre, s=80+k, manque=.015, jeu=.05); U = np.linspace(u0, u1, 24); bande(L(f'Tour_fond{k}', 'pierre'), P, U, -1, HT, -.06, -.06, (2.2, 0, 10))
        for a, b in fe: bande(L(f'Tour_fentes{k}', 'charbon'), P, np.array([a-.16, a+.16]), b-.75, b+.75, -.03, -.03, (1, 0, 1))
        litanie(L, f'Tour_priere{k}', P, u0, u1, 4.5, pas=.5); litanie(L, f'Tour_priere{k}', P, u0, u1, 9.6, pas=.5); Q = ronde(c, RT); creneaux(L, f'Tour_creneaux{k}', Q, u0, u1, HT-.4, s=9+k, pas=2.2)
    for k, y in enumerate(CONTREFORTS):
        s, w, h = 1.6, .9, 11.; e = lambda z: s*(1-.35*np.asarray(z)/h)
        PF = lambda u, z, d, y=y: np.stack(np.broadcast_arrays(MUR-e(z)-d, y+w-u, z), -1); PS = lambda u, z, d, y=y: np.stack(np.broadcast_arrays(MUR-s+u, y-w-d, z), -1); PN = lambda u, z, d, y=y: np.stack(np.broadcast_arrays(MUR+.2-u, y+w+d, z), -1); n = f'Contrefort_{k}'
        assises(L(n, 'pierre'), PF, 0, 2*w, -.35, h, .58, .95, s=120+k); assises(L(n, 'pierre'), PS, 0, s+.2, -.35, h, .58, .9, libre=lambda u, z: u > s-e(z)-.05, s=130+k); assises(L(n, 'pierre'), PN, 0, s+.2, -.35, h, .58, .9, libre=lambda u, z: u < .2+e(z)+.05, s=140+k)
        L(n+'_fond', 'pierre').bloc((MUR-.38, y, h/2-.5), (1.15, 2*w-.12, h), b=.02, tuile=2.2); L(n, 'pierre claire').bloc((MUR-.45, y, h+.18), (1.5, 2*w+.3, .3), rot([0, 1, 0], -.5), b=.04, use=.02, s=k, tuile=1.6)


# cabanes
class Repere:
    """Repere d'une cabane : facade centree en c, normale n vers la rue, t le long de la facade (vers la gauche de qui la regarde)."""
    def __init__(s, x, y, a): s.n = V(np.cos(a), np.sin(a)); s.t = V(-s.n[1], s.n[0]); s.c = V(x, y); s.R = np.stack([V(*s.t, 0), V(*-s.n, 0), UP], 1); s.z = H(x, y)
    def p(s, u, r, z=0.): q = s.c+s.t*u-s.n*r; return V(q[0], q[1], s.z+z)


def paroi(L, nom, a, b, z0, haut, trous=(), mat='bois', s=0, manque=0.):
    """Mur lointain, d'un seul tenant."""
    l = float(np.hypot(b[0]-a[0], b[1]-a[1])); L(nom, mat).quads([[(*a, z0), (*b, z0), (*b, haut(l)), (*a, haut(0.))]], np.array([[[0, 0], [l, 0], [l, haut(l)-z0], [0, haut(0.)-z0]]])/1.5+s*.37)


def cabane(L, x, y, a, w, p, hf, hb, porte=(-.5, .5), s=0, mat='bois', toit='bardeau', battant=True, dos=True, fenetre=None, detail=True, nom='Cabane', etage=0.):
    """Abri en appentis : facade w, profondeur p, hauteurs avant et arriere ; porte en u sur la facade."""
    r = Repere(x, y, a); r.z += etage; g = np.random.default_rng(s); h = w/2; hz = lambda q: hf+(hb-hf)*q/p; z0 = r.z-.15; hp = min(1.95, hf-.12); xy = lambda u, q: r.p(u, q)[:2]; T = [(porte[0]+h, porte[1]+h, -9, r.z+hp)] if porte else []
    if fenetre: T.append((fenetre[0]+h, fenetre[1]+h, r.z+.95, r.z+1.55))
    q = .045 if detail else 0; pose = planches if detail else paroi; pose(L, f'{nom}_murs', xy(-h, 0), xy(h, 0), z0, lambda u: r.z+hf, T, mat, s, manque=q*.4); pose(L, f'{nom}_murs', xy(h, 0), xy(h, p), z0, lambda u: r.z+hz(u), (), mat, s+1, manque=q); pose(L, f'{nom}_murs', xy(-h, p), xy(-h, 0), z0, lambda u: r.z+hz(p-u), (), mat, s+2, manque=q)
    if dos: pose(L, f'{nom}_murs', xy(h, p), xy(-h, p), z0, lambda u: r.z+hb, (), mat, s+3)
    b = L(f'{nom}_ossature', 'bois')
    if detail:
        for u in (-h+.06, h-.06):
            for q in (.07, p-.07): b.poutre(r.p(u, q, -.2), r.p(u, q, hz(q)-.03), .11, .11, s=int(g.integers(99)), haut=(*r.n, 0))
        for q in (.07, p-.07): b.poutre(r.p(-h-.1, q, hz(q)-.02), r.p(h+.1, q, hz(q)-.02), .11, .12, arc=.03, s=int(g.integers(99)))
        for u in np.linspace(-h+.25, h-.25, 4): b.poutre(r.p(u, -.42, hz(-.42)+.03), r.p(u, p+.05, hz(p)+.06), .075, .085, arc=.03, s=int(g.integers(99)))
    o, og, od = .5, .22, .12 if not dos else .3; A, B, C, D = r.p(-h-og, -o, hz(-o)+.09), r.p(h+og, -o, hz(-o)+.09), r.p(h+og, p+od, hz(p+od)+.09), r.p(-h-og, p+od, hz(p+od)+.09)
    if hb < hf: A, B, C, D = C, D, A, B
    if toit == 'bardeau': bardeaux(L(f'{nom}_toit', 'bardeau'), A, B, C, D, s=s, pas=.27 if detail else .4, large=.2 if detail else .34)
    elif toit == 'planches':
        n = int(np.linalg.norm(B-A)/.21); m = L(f'{nom}_toit', 'bois pale')
        for k in range(n):
            f = (k+.5)/n+g.normal(0, .004); i, j = A+(B-A)*f-(D-A)*g.uniform(0, .05)+UP*(.02+.025*(k % 2)), D+(C-D)*f+UP*(.02+.025*(k % 2)); m.poutre(i, j, .235, .024, arc=g.uniform(-.02, .05), use=.004, s=k, n=5)
    else:
        i, j = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 22), indexing='ij'); P = A+(B-A)*i[..., None]+(D-A)*j[..., None]; q = P*1.; P[..., 2] += .02-.09*np.abs(np.sin(i*np.pi*3))*np.sin(j*np.pi)**.5+.035*fbm(q, 1.3, 3, s); P[..., 2] -= .16*np.maximum(0, .06-j)/.06+.12*np.maximum(0, np.abs(i-.5)-.46)/.04; L(f'{nom}_toile', 'toile brune').grille(P, np.stack([i*w, j*p], -1)/1.1)
        for k in range(5): f, e = g.uniform(.1, .9), g.choice([.06, .5, .93]); L('Lest', 'gravats').plus(rocher(g, g.uniform(.09, .15), 5).pose(T=A+(B-A)*f+(D-A)*e+UP*.05))
    L(f'{nom}_dessous', 'bois').quads([[A, D, C, B]]-UP*.02, tuile=1.5)
    if porte:
        a0, a1 = porte; l = a1-a0
        for u in (a0-.05, a1+.05): b.poutre(r.p(u, -.01, -.15), r.p(u, -.01, hp+.06), .1, .13, s=int(g.integers(99)), haut=(*r.n, 0))
        b.poutre(r.p(a0-.16, -.015, hp+.06), r.p(a1+.16, -.015, hp+.06), .12, .14, s=3)
        if battant:
            n = max(3, int(l/.19)); m = L(f'{nom}_porte', 'bois pale')
            for k in range(n): m.bloc(r.p(a0+l*(k+.5)/n, .02, hp/2), (l/n-.008, .032, hp-.03), r.R, b=.006, use=.004, s=s+k, tuile=1.5, fil=2)
            for z in (.35, hp-.35): m.bloc(r.p((a0+a1)/2, .05, z), (l-.06, .03, .13), r.R, b=.006, use=.004, s=s+9, tuile=1.5, fil=0)
            L('Ferrures', 'fer rouille').tourne(r.p(a1-.12, -.012, .98), [(0, 0), (.02, .006), (.024, .02), (.02, .034), (0, .04)], 8)
        L(f'{nom}_seuil', 'dalle').bloc(r.p((a0+a1)/2, -.17, .03), (l+.3, .42, .12), r.R, b=.03, use=.02, s=s, tuile=1.4)
    if fenetre:
        u0, u1 = fenetre
        for k in range(3): L(f'{nom}_porte', 'bois pale').bloc(r.p(u0+(u1-u0)*(k+.5)/3, -.02, 1.25), ((u1-u0)/3-.006, .028, .66), r.R, b=.006, use=.004, s=s+20+k, tuile=1.5, fil=2)
        L(f'{nom}_noir', 'charbon').quads([[r.p(u0, .05, .9), r.p(u1, .05, .9), r.p(u1, .05, 1.6), r.p(u0, .05, 1.6)]], tuile=1.5)
    if detail and s % 3 == 0: q = r.p(h*.55, p*.6, hz(p*.6)); L(f'{nom}_conduit', 'terre cuite').tourne(q-UP*.1, [(.11, 0), (.115, .55), (.14, .56), (.14, .63), (.1, .64), (.09, .3)], 12, .6)
    return r


def linge(L, a, b, s, pieces):
    """Corde tendue et draps qui pendent, plis serres sous la corde."""
    a, b = V(*a), V(*b); t = np.linspace(0, 1, 30); C = a+(b-a)*t[:, None]; C[:, 2] -= .28*np.sin(np.pi*t); L('Linge_corde', 'jute').balaye(C, rond(.009, 6), tuile=.25); d = np.linalg.norm(b-a); n = np.cross((b-a)/d, UP); n /= np.linalg.norm(n)
    for k, (f, l, h, mat) in enumerate(pieces):
        u, v = np.meshgrid(np.linspace(0, 1, 34), np.linspace(0, 1, 16), indexing='ij'); q = f+(u-.5)*l/d; P = a+(b-a)*q[..., None]; P[..., 2] -= .28*np.sin(np.pi*q)+h*v*(1+.05*np.sin(u*5+s)); ph = fbm(np.stack([u*3, 0*u+s+k, 0*u], -1), 1., 3, s); P += n*((.05+.045*v)*np.sin(u*l*13+ph*6)+.12*v**2*np.sin(s+k+u*2))[..., None]
        for e in (False, True): L('Linge', mat).grille(P+n*(.002 if e else 0), np.stack([u*l, v*h], -1)/.9, envers=e)


def marche(L, ch):
    """Etals abandonnes de part et d'autre de la route, sous le bras du dieu."""
    d = np.load(ch); g = np.random.default_rng(21); S = {}
    def pose(cle, mat, x, y, a, nom, R0=None, z=0., e=1.):
        A = d[cle].astype(float); P = A[..., :3]*e; P = P if R0 is None else P@np.asarray(R0).T; P = P@rot(UP, a).T+V(x, y, H(x, y)+z); L(nom, mat).quads(P[:, [0, 1, 2, 2]], A[..., 3:][:, [0, 1, 2, 2]])
    pose0 = pose
    def pose(cle, mat, x, y, *a, **k): return pose0(cle, mat, x+float(decale(y)), y, *a, **k)
    est, ouest = -np.pi/2, np.pi/2      # facade (+y local) tournee vers la route
    for k, (x, y, a, b) in enumerate([(4.7, -58.5, ouest, 0), (-4.6, -56., est, 0), (4.9, -52.4, ouest, 0), (4.6, -45.6, ouest, 0), (-4.7, -47.6, est, 0), (5., -39.4, ouest, 0), (-4.5, -36.2, est, 0), (-8.6, -52.8, est, 1), (-7.4, -42., est, 1), (9.6, -49., ouest+.3, 0), (10.2, -38., ouest-.2, 0)]):
        if k == 3: pose('StallMerchant_Stall', 'cinder Stall', x, y, a, f'Etal_{k}'); pose('StallMerchant_Merchant', 'cinder Merchant', x, y, a, 'Marchand'); continue
        if b: pose('PropStallEmpty', 'cinder PropStallEmpty', x, y, a+g.normal(0, .2), f'Etal_{k}', rot([1, 0, 0], .16)@np.diag([1., 1.1, .42]), -.1); continue
        pose('PropStallEmpty', 'cinder PropStallEmpty', x, y, a+g.normal(0, .06), f'Etal_{k}', rot(g.normal(size=3), g.uniform(0, .03)))
    for k, (x, y) in enumerate([(6.6, -55.4), (-6.5, -51.), (6.8, -42.4), (-3.9, -32.6), (4.2, -33.8), (8., 9.), (12.6, 45.)]): pose('PropBarrels', 'cinder PropBarrels', x, y, g.uniform(0, 6), f'Tonneaux_{k}')
    for k, (x, y) in enumerate([(-3.3, -52.), (3.4, -48.6), (-3.4, -41.4), (3.6, -30.9), (-4.2, 7.)]): pose('PropBrazier', 'cinder PropBrazier', x, y, g.uniform(0, 6), f'Brasero_{k}')
    for k, (x, y, a) in enumerate([(-3.4, -61.5, est), (3.5, -61.8, ouest), (-3.6, -39., est), (3.9, -36.4, ouest)]): pose('PropBanner', 'cinder PropBanner', x, y, a+g.normal(0, .15), f'Banniere_{k}')
    pose('PropKnight', 'cinder PropKnight', -5.6, -31.4, 1.1, 'Chevalier')
    for k in range(26):
        y = g.uniform(-62, -30); x = au(y, g.choice([-1, 1])*g.uniform(2.6, 9)); c = V(x, y, H(x, y)+.02); m = L('Planches_eparses', 'bois'); l = g.uniform(.5, 1.7); m.bloc(c, (l, g.uniform(.12, .2), .028), rot(UP, g.uniform(0, 6))@rot([1, 0, 0], g.normal(0, .08)), b=.006, use=.005, s=k, tuile=1.5, fil=0)
    for k, (x, y) in enumerate([(3.1, -56.4), (-3.2, -45.1), (3.2, -42.2), (-3., -34.6), (6., -47.8)]): x += float(decale(y)); auberge.ballot(L, (x, y, H(x, y)), g.uniform(.17, .26), k, 'jute')


JARRE = [(0, .02), (.1, 0), (.13, .015), (.21, .16), (.25, .33), (.235, .47), (.16, .6), (.105, .66), (.1, .71), (.135, .75), (.13, .775), (.1, .77), (.08, .7), (.09, .64), (.0, .62)]
BAIE = (-11.8, -8.3)                                    # passage laisse libre devant les rouages


def huile(L):
    """Jarres et lampes portees au dieu couche, le long du passage."""
    g = np.random.default_rng(31); n = 0; P = []
    for k in range(90):
        y = g.uniform(-24.5, -4.5); s = g.choice([-1, 1]); x = au(y, s*(2.05+abs(g.normal(0, .55)))); e = g.uniform(.45, 1.)
        if any(np.hypot(x-a, y-b) < .27*(e+f) for a, b, f in P) or abs(x-axe(y)) > 3.4 or (s < 0 and BAIE[0] < y < BAIE[1]): continue
        P.append((x, y, e)); R = rot(UP, g.uniform(0, 6)); z = H(x, y)-.01
        if g.random() < .16: R = R@rot([1, 0, 0], np.pi/2-.1); z += .22*e
        L('Jarres', 'terre cuite').plus(Piece().tourne((0, 0, 0), np.array(JARRE)*(1, g.uniform(.85, 1.2)), 16, .7).pose(R, (x, y, z), e))
    for k in range(40): y = g.uniform(-23, -5); x = au(y, g.choice([-1, 1])*g.uniform(1.75, 2.7)); L('Lampes_huile', 'terre cuite').tourne((x, y, H(x, y)), [(0, .004), (.045, 0), (.06, .02), (.052, .034), (.03, .03), (0, .018)], 12, .3)
    return dict(jarres=len(P), rouage=dict(c=[-4.44, -10.02, 1.], n=[1, 0, 0], u=[0, 0, 1]))


def dehors(L):
    """Place, ruelles et cour. Rend les reperes des textes et les murs invisibles."""
    R = {}; g = np.random.default_rng(41); O, E, S, N = np.pi, 0., -np.pi/2, np.pi/2; cab = lambda *a, **k: cabane(L, *a, **k)
    # rangee adossee au rempart, facades vers l'ouest
    for k, (y0, y1, pf, hf, mat, toit, po, fe) in enumerate([(32.1, 36., 0, 2.25, 'bois', 'bardeau', (-.9, 0), (.6, 1.3)), (36.2, 39.9, .3, 2.05, 'bois pale', 'planches', (.4, 1.3), None), (42.1, 46.5, -.2, 2.3, 'bois', 'toile', (-.4, .5), (1., 1.7)), (56., 60.9, 0, 2.2, 'bois', 'planches', (.7, 1.6), (-1.6, -.8)), (67.4, 71.9, .2, 2.1, 'bois pale', 'bardeau', (-1.5, -.6), (.3, 1.)), (74.1, 78.4, -.1, 2.3, 'bois', 'toile', (-.3, .6), None), (89.2, 93., 0, 2.2, 'bois', 'bardeau', (-.5, .4), None), (93.3, 98., .3, 2.1, 'bois pale', 'planches', (.5, 1.4), (-1.5, -.8))]):
        ym = (y0+y1)/2; x = RUE_E+pf+float(onde(ym)); cab(x, ym, O+biais(ym)+g.normal(0, .025), y1-y0, MUR-x+.25, hf, hf+1.5, po, 100+k, mat, toit, fenetre=fe, dos=False, nom=f'Cabane_e{k}')
    # maisons des macons, ouverte contre le troisieme contrefort
    m = cab(RUE_E+float(onde(65.05)), 65.05, O+biais(65.), 4.2, MUR-RUE_E-float(onde(65.05))+.25, 2.3, 3.9, (-.55, .45), 120, 'bois', 'bardeau', battant=False, dos=False, nom='Cabane_macons')
    # rangee ouest, facades vers l'est
    for k, (y0, y1, pf, p, hf, hb, mat, toit, po, fe) in enumerate([(27.2, 30.9, 0, 3.2, 2.2, 3., 'bois', 'planches', (-.4, .5), (.9, 1.5)), (31.2, 36.2, -.2, 3.6, 2.4, 3.3, 'bois pale', 'bardeau', (.6, 1.5), (-1.7, -1.)), (39.5, 43.4, 0, 3.1, 2.2, 3.1, 'bois', 'bardeau', (-1.2, -.3), None), (43.7, 47.8, -.2, 3., 2.3, 1.9, 'bois', 'toile', (.2, 1.1), (-1.4, -.7)), (48.1, 52.4, .1, 3.4, 2.2, 3., 'bois pale', 'planches', (-.5, .4), None), (58.8, 62.9, 0, 3.2, 2.3, 3.2, 'bois', 'bardeau', (.5, 1.4), (-1.4, -.6)), (63.2, 67.2, .1, 3.3, 2.1, 1.8, 'bois pale', 'planches', (-1.3, -.4), None), (75.4, 79.4, 0, 3.4, 2.3, 3.2, 'bois', 'toile', (-.4, .5), (1., 1.6)), (79.7, 84., -.1, 3.2, 2.2, 3., 'bois pale', 'bardeau', (.7, 1.6), (-1.6, -.9)), (91.6, 95.4, .1, 3.3, 2.2, 3.1, 'bois', 'planches', (-.4, .5), None), (95.7, 99.8, 0, 3.4, 2.3, 3., 'bois', 'bardeau', (.4, 1.3), None)]):
        ym = (y0+y1)/2; cab(RUE_O+pf+float(onde(ym)), ym, E+biais(ym)+g.normal(0, .025), y1-y0, p, hf, hb, po, 140+k, mat, toit, fenetre=fe, nom=f'Cabane_o{k}')
    # A Nerissa : ouverte, deux planches en guise de porte
    n = cab(RUE_O+float(onde(71.4)), 71.4, E+biais(71.4), 5., 3.9, 2.3, 3.3, (-.6, .45), 160, 'bois', 'bardeau', battant=False, nom='Cabane_nerissa')
    for k, u in enumerate((-.42, -.17)): L('Porte_nerissa', 'bois pale').bloc(n.p(u+.02*k, -.08-.05*k, .96), (.225, .03, 1.86), n.R@rot([1, 0, 0], .05+.03*k)@rot([0, 1, 0], .03-.05*k), b=.006, use=.006, s=k, tuile=1.5, fil=2)
    c = n.p(-.2, 2.5); auberge.table(L, c, np.pi/2+biais(71.4), 1.7, s=5); auberge.banc(L, n.p(-.2, 3.2), np.pi/2+biais(71.4), 1.5, s=6); auberge.banc(L, n.p(-.2, 1.85), np.pi/2+biais(71.4), 1.5, s=7); t = c[2]+.786
    auberge.vaisselle(L, (*n.p(-.2, 2.74)[:2], t), 'bol', 1); auberge.vaisselle(L, (*n.p(.45, 2.45)[:2], t), 'cruche', 2); auberge.chandelle(L, (*n.p(-.72, 2.5)[:2], t), .05, s=3)
    for o in lire.charge('sortie/morts/poses.vmsh'):      # le pere, assis a sa place
        if o[0] != 'Assis2': continue
        v = np.asarray(o[2], float)[:, [0, 2, 1]]; q = np.asarray(o[6]).reshape(-1, 3)[:, [0, 2, 1]][:, [0, 1, 2, 2]]; L('Mort_attable', o[1]).quads((v@(n.R@rot(UP, np.pi)).T+n.p(-.2, 3.26))[q], np.asarray(o[4])[q])
    for k in range(5): auberge.drap(L, n.p(1.55, .8+.62*k, .02), (1.5, .6), np.pi/2+g.normal(0, .1), k, 'couverture' if k % 2 else 'couverture brune', .085, 'Couchages')
    R['nerissa'] = dict(p=n.p(.62, -.32, .105).tolist(), n=[*n.n, 0], attable=n.p(-.2, 3.2).tolist(), interieur=n.p(.1, 1.2).tolist())
    # le petit : grand J sur la porte, denier sur le seuil
    e = cab(RUE_O+float(onde(87.9)), 87.9, E+biais(87.9), 5., 3.6, 2.35, 3.3, (-.55, .55), 170, 'bois', 'bardeau', fenetre=(1.1, 1.75), nom='Cabane_petit'); R['petit'] = dict(porte=e.p(0, 0, 1.05).tolist(), n=[*e.n, 0], seuil=e.p(.3, -.2, .092).tolist(), lettre=e.p(-.1, -.2, .092).tolist())
    L('Denier', 'laiton').tourne(R['petit']['seuil'], [(0, 0), (.012, 0), (.0125, .0008), (.012, .0017), (0, .0017)], 16)
    # four commun
    y = 55.6; q = Repere(RUE_O-.6+float(onde(y)), y, E)
    PF = lambda u, z, d: np.stack(np.broadcast_arrays(q.c[0]+d, q.c[1]+u, z), -1); PC = lambda w: (lambda u, z, d: np.stack(np.broadcast_arrays(q.c[0]-u if w > 0 else q.c[0]-2.6+u, q.c[1]+w*(1.5+d), z), -1)); trou = lambda u, z: (np.abs(u) > .5) | (z < .82) | (z > 1.62)
    assises(L('Four', 'pierre'), PF, -1.5, 1.5, -.3, 1.95, .27, .5, libre=trou, s=61); L('Four_fond', 'charbon').quads([PF(V(-1.5, 1.5, 1.5, -1.5), V(-.3, -.3, 1.9, 1.9), V(-.06, -.06, -.06, -.06))], tuile=2.)
    for w in (1, -1): assises(L('Four', 'pierre'), PC(w), 0, 2.6, -.3, 1.95, .27, .5, s=62+w)
    a = np.linspace(0, np.pi/2, 9); L('Four', 'torchis').tourne((q.c[0]-1.35, y, q.z+1.75), np.c_[1.45*np.cos(a), 1.05*np.sin(a)], 28, 1.4)
    L('Four_conduit', 'terre cuite').tourne((q.c[0]-1.9, y, q.z+2.5), [(.2, 0), (.19, 1.3), (.24, 1.32), (.24, 1.42), (.16, 1.42), (.15, .8)], 14, .8); L('Four', 'pierre claire').bloc((q.c[0]+.16, y, q.z+.76), (.5, 1.5, .12), b=.03, use=.02, s=3, tuile=1.4); L('Four', 'pierre claire').bloc((q.c[0]+.02, y, q.z+1.74), (.3, 1.5, .24), b=.03, use=.02, s=4, tuile=1.4)
    for k in range(6): L('Four_porte', 'bois pale').bloc((q.c[0]+.1, y-.475+.19*k, q.z+1.22), (.045, .184, .84), b=.006, use=.004, s=k, tuile=1.5, fil=2)
    for z in (.95, 1.5): L('Ferrures', 'fer rouille').bloc((q.c[0]+.127, y, q.z+z), (.012, 1.1, .05), b=.003)
    for w in (-1, 1):
        for x in (.9, -2.9): L('Four_auvent', 'bois').poutre((q.c[0]+x, y+w*2.1, -.2), (q.c[0]+x, y+w*2.1, q.z+(2.55 if x > 0 else 3.6)), .14, .14, s=int(9*x+w), haut=(1, 0, 0))
        L('Four_auvent', 'bois').poutre((q.c[0]+1.1, y+w*2.1, q.z+2.52), (q.c[0]-3.1, y+w*2.1, q.z+3.64), .13, .14, s=w+5)
    A, B = V(q.c[0]+1.3, y-2.4, q.z+2.6), V(q.c[0]+1.3, y+2.4, q.z+2.6); C, D = V(q.c[0]-3.2, y+2.4, q.z+3.8), V(q.c[0]-3.2, y-2.4, q.z+3.8); bardeaux(L('Four_toit', 'bardeau'), A, B, C, D, s=7); L('Four_dessous', 'bois').quads([[A, D, C, B]]-UP*.02, tuile=1.5)
    for k, (dx, dy) in enumerate([(.55, 1.9), (.35, 2.25), (.75, -1.95)]): auberge.ballot(L, (q.c[0]+dx, y+dy, q.z), .27, 50+k, 'jute')
    for k in range(9): L('Fagots', 'bois').poutre((q.c[0]+.3+.05*k, y-1.95-.06*(k % 4), q.z+.05+.07*(k//4)), (q.c[0]+.6-.03*k, y-2.6+.04*(k % 3), q.z+.06+.07*(k//4)), .06, .06, s=k)
    R['four'] = dict(c=[q.c[0]+.124, y, q.z+1.225], n=[1, 0, 0])
    # cour a la marelle
    x0, x1, y0, y1 = COUR
    for k, (x, y, a, w, p, hf, hb, po) in enumerate([(x0, 38.4, E, 4.4, 3.2, 2.2, 3., (-.4, .5)), (x0, 43.2, E, 4.6, 3.2, 2.3, 1.9, (.5, 1.4)), (-3.3, y0-.1, N, 5.4, 3.2, 2.2, 3.1, (-1.8, -.9)), (-3.4, y1+.1, S, 5., 3.2, 2.3, 3., (.6, 1.5))]): cab(x, y, a, w, p, hf, hb, po, 190+k, 'bois' if k % 2 else 'bois pale', ('bardeau', 'toile', 'planches', 'bardeau')[k], fenetre=None, nom=f'Cabane_c{k}')
    abbaye.dallage(L, 'Dalles_cour', -4.5, -.7, 38.9, 43.5, .055, 5, .85); R['marelle'] = dict(c=[*MARELLE, .09], n=[0, 0, 1], u=[-1, 0, 0])
    xp = RUE_O-.35+float(onde(37.9)); P = V(xp, 37.9, H(xp, 37.9)); L('Pierre_marche', 'pierre claire').bloc(P+UP*.07, (.78, 1.75, .2), b=.03, use=.012, s=4, tuile=1.4); R['pierre'] = dict(c=(P+UP*.172).tolist(), n=[0, 0, 1], u=[-1, 0, 0])
    # tables mises dans la rue
    for k, (x, y, a) in enumerate([(10.4, 29.2, np.pi/2), (9.7, 48.2, np.pi/2-.1), (8.9, 87.2, np.pi/2+.05)]):
        c = V(x, y, H(x, y)); auberge.table(L, c, a, 2.2, s=70+k); auberge.banc(L, c+V(-.72, 0, 0), a+g.normal(0, .06), 2., s=80+k); auberge.banc(L, c+V(.72, 0, 0), a, 2., s=90+k)
        for j in range(6): auberge.vaisselle(L, (x+(-.24 if j % 2 else .24)+g.normal(0, .02), y-.8+.8*(j//2)+g.normal(0, .06), c[2]+.786), ('bol', 'assiette', 'bol', 'chope', 'bol', 'assiette')[j], j)
        auberge.vaisselle(L, (x, y+.35, c[2]+.786), 'cruche', 3); auberge.chandelle(L, (x+.03, y-.3, c[2]+.786), .06, s=k)
    # linge tendu devant les prieres
    for k, (y, h, q) in enumerate([(34.4, 3.3, [(.3, 1.1, 1.2, 'linge'), (.62, .8, .8, 'toile')]), (44.8, 3.4, [(.35, .7, .9, 'toile'), (.66, 1.3, 1.1, 'linge')]), (59.2, 3.2, [(.4, 1.2, 1.3, 'linge')]), (76.6, 3.4, [(.3, .6, .7, 'linge'), (.58, .9, 1., 'toile'), (.8, .5, .6, 'linge')]), (92.4, 3.3, [(.5, 1.3, 1.1, 'linge')])]): linge(L, (RUE_O-.1+float(onde(y)), y, h-.3), (RUE_E+.4+float(onde(y)), y+.5, h), k*3+1, q)
    # guetteur : pain, papier et ficelle au pied de la troisieme tour
    x, y = 11., 81.1; z = H(x, y); auberge.miche(L('Pain', 'pain'), (x, y, z), .1, .105, 7); t = np.linspace(0, 1, 90); q = np.stack([x+.05+.55*t+.05*np.sin(t*19), y+.02+.35*t+.06*np.cos(t*14), 0*t], 1); q[:, 2] = hauteur(q[:, 0], q[:, 1])+.008; q[:6, 2] += np.linspace(.09, 0, 6); L('Ficelle', 'jute').balaye(q, rond(.004, 6), tuile=.2); R['guetteur'] = dict(p=[x-.17, y-.05, z+.012])
    # macons : image pieuse clouee sur les planches adossees au contrefort
    R['macons'] = dict(p=[11.9, 63.24, 1.42], n=[0, 1, 0]); auberge.table(L, m.p(1.2, 2.1), np.pi/2, 1.5, s=99); auberge.banc(L, m.p(.5, 2.1), np.pi/2, 1.3, s=98); m_ = L('Outils', 'fer rouille'); c = m.p(1.2, 1.8, .8); m_.bloc(c, (.26, .1, .012), rot(UP, .4), b=.002); L('Outils', 'bois').poutre(c+V(.12, .05, .03), c+V(.26, .11, .05), .03, .03, s=1)
    for k in range(3): auberge.drap(L, m.p(-1.4, .9+.7*k, .02), (1.6, .62), np.pi/2+g.normal(0, .1), 40+k, 'couverture' if k % 2 else 'couverture brune', .085, 'Couchages')
    # cabanes lointaines, ecrasees autour du poing
    for k in range(34):
        x, y = g.uniform(-34, -10.5), g.uniform(8, 99)
        if x > -13 and 31 < y < 51 or (-24 < x < -9 and 12 < y < 32): continue
        cab(x, y, g.choice([E, N, S])+g.normal(0, .12), g.uniform(3.4, 5), g.uniform(2.8, 3.8), 2.2, g.uniform(2.8, 3.3), (-.4, .5), 300+k, g.choice(['bois', 'bois pale']), g.choice(['bardeau', 'planches', 'toile']), detail=False, nom=f'Loin_{int(y//25)}')
    for k in range(5): x, y = g.uniform(-22, -9), g.uniform(15, 31); [L('Planches_eparses', 'bois').bloc((x+g.normal(0, 1.4), y+g.normal(0, 1.4), H(x, y)+.12+.09*j), (g.uniform(1, 2.6), .2, .03), rot(UP, g.uniform(0, 6))@rot([0, 1, 0], g.normal(0, .3)), b=.006, use=.006, s=j, tuile=1.5, fil=0) for j in range(9)]
    for x, y, a in ((-9.6, 6., E), (-9.8, 11.5, E)): cab(x, y, a, 4.6, 3.2, 2.3, 3.2, (-.4, .5), 400+int(y), 'bois', 'planches', nom='Cabane_place')
    for k, (y, c, w) in enumerate([(58.6, 1, 3.), (45.8, -1, 2.6), (81.9, -1, 3.), (95.6, 1, 3.2)]):      # pieces ajoutees par-dessus
        x = (RUE_E+.7 if c > 0 else RUE_O-.6)+float(onde(y)); cab(x, y, (O if c > 0 else E)+biais(y)+.03, w, 2.5, 1.7, 2.2, None, 230+k, 'bois pale' if k % 2 else 'bois', ('planches', 'toile', 'bardeau', 'bardeau')[k], fenetre=(-.4, .4), nom=f'Etage_{k}', etage=2.45+.25*(c > 0))
    # enduit a la chaux sous l'avis : la ville peint ses ordonnances sur un mur lisse
    yy, zz = np.meshgrid(np.linspace(26.1, 29.1, 40), np.linspace(1.15, 3.55, 32), indexing='ij'); P = np.stack([0*yy, yy, zz], -1); r = np.maximum(np.abs(yy-27.6)/1.42, np.abs(zz-2.35)/1.12)+.05*fbm(P, 1.6, 3, 33); P[..., 0] = MUR-.115+.012*fbm(P, .9, 3, 34)+.22*lisse(.93, 1.03, r)
    L('Avis_enduit', 'enduit').grille(P, np.stack([yy, zz], -1)/1.6, envers=True); R['avis'] = dict(c=[MUR-.12, 27.6, 2.35], n=[-1, 0, 0], u=[0, 0, 1])
    # murs invisibles
    ro = [(-6.4, 3.4), (-6.4, 14), (3., 26.6), (3.5, 36.4)]; bord = lambda a, b: [((RUE_O-.2+float(onde(u)), u), (RUE_O-.2+float(onde(v)), v)) for u, v in zip(np.linspace(a, b, max(2, int((b-a)/3)+1))[:-1], np.linspace(a, b, max(2, int((b-a)/3)+1))[1:])]; W = list(zip(ro[:-1], ro[1:]))+bord(39.4, 70.7)+bord(72.1, 101)+[ ((-.3, 36.3), (3.6, 36.3)), ((-.3, 39.5), (3.8, 39.5)), ((-.2, 39.5), (-.2, 46)), ((-.2, 46), (-6.1, 46)), ((-6.1, 46), (-6.1, 36)), ((-6.1, 36), (-.2, 36)), ((12.6, 1.5), (18.5, 8)), ((18.5, 8), (18.5, 18)), ((-6.4, 3.4), (-4.4, 1.2)), ((-4.4, 1.2), (-3., 1.2)), ((3., 1.2), (4.4, 1.2)), ((4.4, 1.2), (12.6, 1.5)), ((-8.4, -62), (-6.6, -30.5)), ((-6.6, -30.5), (-3.5, -29)), ((12, -62), (11, -31)), ((11, -31), (3.5, -29)), ((-3.05, -29), (-3.05, BAIE[0])), ((-3.05, BAIE[0]), (-4.1, BAIE[0]+.3)), ((-4.1, BAIE[0]+.3), (-4.1, BAIE[1]-.3)), ((-4.1, BAIE[1]-.3), (-3.05, BAIE[1])), ((-3.05, BAIE[1]), (-3.05, 1.2)), ((3.05, -29), (3.05, 1.2)), ((-8.4, -62), (au(-68, -7.), -68)), ((12, -62), (au(-68, 7.), -68))]+[((au(a, s*da), a), (au(b, s*db), b)) for s in (-1, 1) for a, da, b, db in ((-116, 2.6, -110, 2.6), (-110, 2.6, -101, 2.6), (-101, 2.6, -92, 2.6), (-92, 2.6, -87, 6.5), (-87, 6.5, -68, 7.))]
    R['murs'] = [dict(a=[*map(float, a), H(*a)], b=[*map(float, b), H(*b)], h=1.6) for a, b in W]; return R


def linceul(L, x, y, a, s):
    """Corps couvert d'un drap noue aux chevilles."""
    u, v = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(-1, 1, 22), indexing='ij'); X, Y = u*.98, v*.42; w = np.interp(u, [-1, -.9, -.72, -.6, -.45, 0, .5, .8, .92, 1], [.02, .1, .11, .08, .21, .19, .13, .09, .1, .02]); h = np.interp(u, [-1, -.92, -.8, -.62, -.4, 0, .45, .8, .9, 1], [.02, .16, .2, .13, .23, .2, .15, .12, .2, .02])
    Z = h*np.sqrt(np.clip(1-(Y/(w+.03))**2, 0, 1)); p = np.stack([X, Y, 0*X+s*3.7], -1); Z = np.maximum(Z, .012)+.022*fbm(p, 5., 3, s)*lisse(0, .1, Z+.03)+.008; R = rot(UP, a); Q = np.stack([X, Y, 0*X], -1)@R.T+V(x, y, 0); Q[..., 2] = hauteur(Q[..., 0], Q[..., 1])+Z; L('Linceuls', 'linge').grille(Q, np.stack([X, Y], -1)/.9)


def foyer(L, x, y, s):
    g = np.random.default_rng(s); z = H(x, y)
    for k in range(9): a = k*.7+g.normal(0, .08); L('Foyers', 'pierre').plus(rocher(g, g.uniform(.1, .15), 4).pose(T=(x+.42*np.cos(a), y+.42*np.sin(a), z+.04)))
    for k in range(6): a = g.uniform(0, 6); d = V(np.cos(a), np.sin(a), 0); L('Foyers', 'charbon').poutre(V(x, y, z+.05)-d*.28, V(x, y, z+.09)+d*.3, .06, .05, s=k)


def encombre(L):
    """Ce que quatre cents habitants et leurs hotes ont laisse dehors."""
    g = np.random.default_rng(71)
    for y, c in ((31.7, 1), (40.6, 1), (47.2, -1), (49.4, -1), (60.3, 1), (61.7, -1), (66.6, -1), (74.6, -1), (78.9, 1), (80.6, -1), (84.4, -1), (90.8, -1), (94., 1), (97.4, -1), (33.2, -1), (43.3, 1), (68.1, 1)):
        x = (RUE_E-.42 if c > 0 else RUE_O+.42)+float(onde(y)); z = H(x, y); k = g.integers(5)
        if k == 0: auberge.tonneau(L('Futs', 'bois'), L('Futs', 'fer rouille'), (x, y, z), g.uniform(.24, .3), g.uniform(.5, .8), rot(UP, g.uniform(0, 6)), int(y))
        elif k == 1: [L('Fagots', 'bois').poutre((x+c*.12+.06*(j % 3), y-.6+g.normal(0, .06), z+.05+.07*(j//3)), (x+c*.1+.06*(j % 3), y+.6+g.normal(0, .06), z+.06+.07*(j//3)), .062, .06, s=j) for j in range(10)]
        elif k == 2: pied = .15 if y == 78.9 else -.1; [L('Planches_eparses', 'bois').poutre((x+c*pied, y-.3+.22*j, z), (x+c*.4, y-.32+.24*j, z+g.uniform(1.5, 2.1)), .19, .028, s=j, haut=(-c, 0, .2), use=.005) for j in range(3)]
        elif k == 3: [L('Jarres_rue', 'terre cuite').plus(Piece().tourne((0, 0, 0), np.array(JARRE)*(1, g.uniform(.9, 1.2)), 16, .7).pose(None, (x+g.normal(0, .12), y+.45*j, z-.01), g.uniform(.6, .95))) for j in range(2)]
        else: auberge.ballot(L, (x, y, z), .25, int(y), 'jute'); auberge.ballot(L, (x+.1, y+.5, z), .2, int(y)+1, 'jute')
    for y, l in ((45.6, 2.6), (77.2, 2.8), (52.9, 2.4)):      # auvents de toile tendus sur la rue
        c = -1 if y > 50 and y < 60 else 1; x = (RUE_E if c > 0 else RUE_O)+float(onde(y)); A, B = V(x, y-l/2, 2.45), V(x-c*1.5, y-l/2, 2.1); u, v = np.meshgrid(np.linspace(0, 1, 20), np.linspace(0, 1, 26), indexing='ij'); P = A+(B-A)*u[..., None]+V(0, l, 0)*v[..., None]; P[..., 2] -= .16*np.sin(np.pi*u)*np.sin(np.pi*v)-.03*fbm(P, 2., 3, 3)+.14*np.maximum(0, u-.93)/.07
        for e in (False, True): L('Auvents', 'toile').grille(P-UP*(.003 if e else 0), np.stack([u*1.5, v*l], -1)/1.1, envers=e)
        for w in (.03, .97): L('Auvents_mats', 'bois').poutre((B[0], y-l/2+w*l, H(B[0], y)-.1), (B[0], y-l/2+w*l, 2.16), .06, .06, s=int(y), haut=(1, 0, 0))
    # campement de ceux de la plaine, au pied de la tour
    for k, (x, y, a) in enumerate([(-2.6, 17.4, .5), (11.2, 5.6, 2.3)]): route.charrette(L, x, y, a)
    for k, (x, y) in enumerate([(-3.2, 9.4), (9.6, 9.6), (.6, 22.6)]): foyer(L, x, y, k)
    for k in range(14): x, y = [(-3.2, 9.4), (9.6, 9.6), (.6, 22.6)][k % 3]; a = g.uniform(0, 6); d = g.uniform(1.1, 1.9); x, y = x+d*np.cos(a), y+d*np.sin(a); abs(x-axe(y)) > 1.9 and auberge.ballot(L, (x, y, H(x, y)), g.uniform(.18, .27), k+20, g.choice(['jute', 'toile brune']))
    for k in range(9): linceul(L, 16.9-.85*k+g.normal(0, .06), 14.2-.32*k if k < 6 else 12.6-.1*k, np.pi/2+.1+g.normal(0, .07), k)
    for k in range(22): x, y = g.uniform(-6, 17), g.uniform(3, 20); r = g.uniform(.2, .55); abs(x-axe(y)) > 2.4 and L('Eboulis', 'pierre').bloc((x, y, H(x, y)+r*.2), (r*1.5, r, r*.8), rot(g.normal(size=3), g.uniform(0, .9)), b=.05, use=.04, s=k, tuile=1.6)


def gravats(L):
    g = np.random.default_rng(51); n = 0
    while n < 150:
        x, y = g.uniform(-24, 30), g.uniform(-32, 5); d = float(talus(V(x), V(y))[0])
        if d > 1.7 or abs(x-axe(y)) < 3.: continue
        r = g.uniform(.07, .3)*(1.4-d*.4); L('Rochers', 'gravats').plus(rocher(g, r, 2).pose(rot(UP, g.uniform(0, 6)), (x, y, H(x, y)+r*.1))); n += 1


def trancher(L):
    brume.trancher(L)
    for (nom, mat), p in list(L.o.items()):
        if not nom.startswith(('Planches_eparses', 'Eboulis', 'Rempart_creneaux', 'Jarres', 'Lampes_huile')): continue
        del L.o[nom, mat]
        for q, u, c in zip(p.q, p.uv, p.c):
            k = ((q[..., 1].mean(1)+90)//22).astype(int)
            for b in np.unique(k): m = L(f'{nom}_t{b}', mat); m.q.append(q[k == b]); m.uv.append(u[k == b]); m.c.append(c[k == b])


def levee(L):
    """Chemin creux monte dans la digue : pieux et planches qui retiennent la terre, herbe sur les talus."""
    g = np.random.default_rng(72); Y = np.arange(-111., -91.5, 1.9)
    for s in (-1, 1):
        for k, (a, b) in enumerate(zip(Y[:-1], Y[1:])):
            d = 2.78; A, B = (au(a, s*d), a), (au(b, s*d), b); pieu(L, 'Digue_pieux', *A, H(au(a, 0), a)-.4, H(au(a, 0), a)+g.uniform(.9, 1.45), .07, k, .07)
            if g.random() < .2: continue
            z = H(au(a, 0), a)-.15; e = H(au(b, 0), b)-H(au(a, 0), a); h = g.uniform(.75, 1.05)
            planches(L, 'Digue_planches', *((A, B) if s < 0 else (B, A)), z, (lambda u, z=z, e=e, h=h, s=s: z+h+e*(u if s < 0 else 1.9-u)/1.9), s=k+40*(s > 0), manque=.14)
    n = 0
    for k in range(2600):
        y = g.uniform(-116, -64); al = g.choice([-1, 1])*(3.1+g.exponential(6.)); x = au(y, al)
        if abs(al) > 30 or (y > -70 and abs(al) < 9) or fbm(V(x, y, 0.)[None], .2, 2, 77)[0] < -.05: continue
        abbaye.touffe(L, g, (x, y, H(x, y)), int(g.integers(5, 8)), g.uniform(.3, .62), 'Herbe_digue'); n += 1
    print('touffes digue', n)


if __name__ == '__main__':
    S = sys.argv[1]; L = Lot(); ch = S+'/cinder.npz'; R = dict(bras=colosse.fait(L, ch)); pied(L); relief(L); rempart(L); marche(L, ch); R.update(huile(L)); R.update(dehors(L)); encombre(L); gravats(L); levee(L)
    R['bornes'] = [route.borne(L, y, s, k) for k, (y, s) in enumerate([(-87, -1)])]; Y = np.arange(YDEBUT, 100, 1.); R['axe'] = [(float(axe(y)), float(y), H(axe(y), y)) for y in Y]; R['file'] = [(float(file(y)), float(y), H(file(y), y)) for y in Y]
    trancher(L); L.ecrit(S+'/faubourgs.vmsh'); json.dump(R, open(sys.argv[2], 'w')); t = {k: p.tris() for k, p in L.o.items()}; print('triangles', sum(t.values()), 'objets', len(t)); print(', '.join(f'{k[0]} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:30]))
