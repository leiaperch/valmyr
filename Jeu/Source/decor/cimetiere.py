"""Le cimetiere : talus d'arrivee, tombes en petites portes, chapelle, tentes, rempart, porte close et porte des morts. Usage : python cimetiere.py dossier_sortie reperes.json"""
import json
import os
import sys
import numpy as np
import terrain
import abbaye
import auberge
import brume
import route
import lire
import faubourgs as fb
from forme import Lot, Piece, UP, bruit, fbm, lisse, mur, rocher, rot
from maconnerie import arc, assises, bardeaux, claveaux, ecoincon

V = lambda *a: np.array(a, float)
MUR, HMUR, FR = 60., 15., .022                          # face sud du rempart, hauteur, fruit
TOURS, RT, HT = [(-12.6, 60.8), (12.6, 60.8)], 4.6, 27.
PORTE = dict(b=6.4, zn=9., k=.55, y=59.4, fond=60.7)      # demi-largeur, naissance de l'arc, brisure, nu du mur, plan des vantaux
MORTS = dict(x=44., b=1.35, zn=1.75, k=.75)               # porte des morts
CHAP = (-23., -13., 9.5, 16.5)                            # x0, x1, y0, y1
HCH, FCH = 3.7, 6.9
REMISE = (9.4, -30.)
PIERRE = (-13.6, -24.)
TENTES = [(18.6, 5.6, .15), (25.4, 3.6, -.2), (21.6, 13.4, 1.45), (28.6, 11.6, .1), (16.6, 11., -.1)]     # x, y, angle du faite
FOSSES = [(14.6, 29.4), (17.2, 29.0), (14.9, 34.6), (23.4, 28.6)]
RAMPE = (19.8, 31.6, 35.4, 38.0, 1.55, .78)              # x, haut de rampe, bas, bout, profondeur, demi-largeur
YDEBUT, YTOURNE, ZTALUS = -108, 45., 8.5


def axe(y): y = np.asarray(y, float); return .8*np.sin((y+22)/13.)*lisse(24, 4, y)*lisse(-112, -96, y)


def au(y, d): return float(axe(y))+d


def file():
    """La file suit la route, tourne devant la porte close et longe le mur jusqu'a la porte des morts."""
    a = np.arange(YDEBUT, 42, 1.); P = np.stack([axe(a)-.75, a], 1); t = np.linspace(0, np.pi/2, 9)[1:]; r = 8.6
    Q = np.stack([-.75+r-r*np.cos(t), 42+r*np.sin(t)], 1); x = np.arange(Q[-1, 0]+1, 40.6, 1.); S = np.stack([x, 0*x+Q[-1, 1]], 1); r = 3.3; T = np.stack([S[-1, 0]+r*np.sin(t), S[-1, 1]+r-r*np.cos(t)], 1)
    y = np.arange(T[-1, 1]+1, 69.5, 1.); return np.concatenate([P, Q, S, T, np.stack([np.interp(y, [T[-1, 1], 58], [T[-1, 0], MORTS['x']]), y], 1)])


FILE = file()


def boite(x, y, x0, x1, y0, y1, e=.1): return lisse(x0-e, x0+e, x)*lisse(x1+e, x1-e, x)*lisse(y0-e, y0+e, y)*lisse(y1+e, y1-e, y)


def creux(x, y):
    z = 0*x
    for k, (a, b) in enumerate(FOSSES): z = np.maximum(z, (1.25+.1*(k % 2))*boite(x, y, a-.5, a+.5, b-1.05, b+1.05))
    a, h, b, f, p, w = RAMPE; return np.maximum(z, p*np.clip((y-h)/(b-h), 0, 1)*boite(x, y, a-w, a+w, h, f))


def remblai(x, y):
    """Terre rejetee au bord des fosses."""
    z = 0*x
    for a, b in [(p+1.25, q) for p, q in FOSSES[:1]+FOSSES[2:]]+[(RAMPE[0]+1.75, 36.4)]: z = np.maximum(z, .62*np.exp(-(((x-a)/.52)**2+((y-b)/1.05)**2)**1.4))
    return z


def plat(x, y): return np.maximum(boite(x, y, CHAP[0]-.4, CHAP[1]+1.4, CHAP[2]-.4, CHAP[3]+.4, .8), lisse(54, 58, y)*lisse(48, 44, np.abs(x)))


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); al = np.abs(x-axe(y)); nord = y > 46; al = np.where(nord, np.minimum(np.abs(y-50.6), al+99*(y > 58)), al)
    z = .05*fbm(p, .22, 3, 161)+.02*fbm(p, 1.3, 3, 162)-.05*np.exp(-((al-.8)/.25)**2)+lisse(3, 9, al)*(.34*fbm(p, .11, 3, 163)+.12*fbm(p, .45, 2, 165))+lisse(38, 90, np.abs(x))*lisse(58, 34, y)*(3.2+2.2*fbm(p, .03, 3, 164))
    talus = ZTALUS*lisse(-38, -78, y)-3.4*lisse(-82, -106, y); s = lisse(-82, -96, y)*lisse(3., 5.4, al)*(2.4+.5*fbm(p, .3, 3, 166))      # chemin creux, puis la crete
    z = z*(1-plat(x, y))+.02*plat(x, y); return z+talus+s+remblai(x, y)*(1+.3*fbm(p, 1.6, 3, 9))-creux(x, y)


H = lambda x, y: float(hauteur(x, y))
terrain.axe, terrain.hauteur = axe, hauteur
route.H = H; route.axe = axe; abbaye.H = H; brume.H = H; fb.H = H; fb.hauteur = hauteur; fb.axe = axe


def relief(L):
    x = np.r_[np.arange(-260, -60, 25), np.arange(-60, -30, 3), np.arange(-30, -6, .8), np.arange(-6, 13.2, .5), np.arange(13.2, 18.6, .24), np.arange(18.6, 21.1, .13), np.arange(21.1, 24.6, .24), np.arange(24.6, 40, .8), np.arange(40, 48, .6), np.arange(48, 90, 3), np.arange(90, 261, 25)]
    y = np.r_[np.arange(-260, -125, 25), np.arange(-122, -108, 3), np.arange(-108, 27, .75), np.arange(27, 38.8, .24), np.arange(38.8, 61, .7), np.arange(61, 76, 3), np.arange(76, 261, 30)]
    X, Y = np.meshgrid(x, y, indexing='ij'); Q = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); al = np.abs(X-axe(Y)); d = np.abs(np.where((Y > 44) & (X > 0), Y-50.6, 99.)); d = np.where(X > 46, d+(X-46), d)
    v = np.maximum(lisse(2.9, 1.5, al+fbm(p, .7, 3, 31)*.8)*(Y < 58), lisse(3.4, 1.8, d+fbm(p, .6, 3, 32)*.8)); v = np.maximum(v, .8*lisse(.05, .3, creux(X, Y)+remblai(X, Y))); v = np.maximum(v, .6*boite(X, Y, 13, 32, 0, 17, 2.)); bo = np.clip(np.exp(-((np.minimum(al, d)-.8)/.3)**2)*.7+lisse(.1, .5, fbm(p, .28, 3, 35))*.7, 0, 1); c = np.stack([np.ones_like(v), v, bo], -1)
    bx = [0, *np.searchsorted(x, (-28, -8, 13.2, 30)), len(x)-1]; by = [0, *np.searchsorted(y, (-70, -40, -10, 20, 42)), len(y)-1]
    for i in range(5):
        for j in range(6): a, b, e, f = bx[i], bx[i+1]+1, by[j], by[j+1]+1; P = np.stack([X, Y, Q], -1)[a:b, e:f]; L(f'Terrain_{i}{j}', 'sol').grille(P, P[..., :2]/2.4, c[a:b, e:f])


def face(x0, y=MUR): return lambda u, z, d: np.stack(np.broadcast_arrays(x0+u, y+FR*z-d, z), -1)


def ogive(u, b, zn, k): w = 2*b; a = np.clip(b-np.abs(u), 0, b); return zn+k*np.sqrt(np.maximum(0, w*w-(w-a)**2))


def rempart(L):
    p = lambda u: 0*np.asarray(u, float)+HMUR
    for n, a, b, fin in (('Rempart_o', -61., -15.5, True), ('Rempart_e', 15.5, 40., True), ('Rempart_f', 48., 70., True), ('Rempart_loin_o', -260., -61., False), ('Rempart_loin_e', 70., 260., False)): fb.pan(L, n, face(a), 0, b-a, p, 300+int(a), fin=fin)
    for a, b in ((-90, -16), (16, 90)): fb.creneaux(L, f'Rempart_creneaux_{int(a > 0)}', face(a), 0, b-a, HMUR, s=1+(a > 0))
    for a, b in ((-260, -9), (9, 260)): L('Rempart_dessus', 'pierre').quads([[(a, MUR+.3, HMUR), (b, MUR+.3, HMUR), (b, MUR+4, HMUR), (a, MUR+4, HMUR)]], tuile=2.)
    for a, b in ((-260, -90), (90, 260)):       # creneaux lointains : simples pans
        x = np.arange(a, b, 2.4)[:, None]; q = np.stack([np.concatenate([x, x+1.4, x+1.4, x], 1), np.full((len(x), 4), MUR+.3), np.tile([HMUR, HMUR, HMUR+1.5, HMUR+1.5], (len(x), 1))], -1); L('Rempart_loin_creneaux', 'pierre').quads(q, tuile=2.)
    for k, x in enumerate((-81.5, -59.6, -37.6, 28.6, 39.6, 48.4, 70., 92.)):       # contreforts, sur les raccords du mur
        m = L(f'Contreforts_{k}', 'pierre'); g = np.random.default_rng(60+k); z, j = -.4, 0
        while z < 12.4: h = g.uniform(.5, .72); d = np.interp(z, [0, 4.3, 4.6, 12.4], [1.35, 1.2, .95, .55]); m.bloc((x+g.normal(0, .012), MUR+FR*z-d/2+.1, z+h/2), (1.25+.1*(j % 2), d+.2, h-.03), b=.03, use=.02, s=k*31+j, tuile=2.); z += h; j += 1
        m.bloc((x, MUR+FR*z-.18, z+.1), (1.3, .75, .5), rot([1, 0, 0], .75), b=.03, use=.02, s=k, tuile=2.)
    for k, c in enumerate(TOURS):
        P = fb.ronde(c, RT); u0, u1 = RT*np.radians(165), RT*np.radians(375); fe = [(np.radians(q)*RT, z) for q, z in ((235, 7.), (300, 12.), (262, 18.), (215, 21.), (318, 22.))]
        assises(L(f'Tour_{k}', 'pierre'), P, u0, u1, -.35, HT, .72, 1.4, libre=lambda u, z: np.all([(np.abs(u-a) > .17) | (np.abs(z-b) > .85) for a, b in fe], 0), s=80+k, manque=.015, jeu=.05)
        U = np.linspace(u0, u1, 28); fb.bande(L(f'Tour_fond{k}', 'pierre'), P, U, -1, HT, -.06, -.06, (2.2, 0, 12))
        for a, b in fe: fb.bande(L(f'Tour_fentes{k}', 'charbon'), P, V(a-.17, a+.17), b-.85, b+.85, -.03, -.03, (1, 0, 1))
        for z in (4.5, 9.6, 16.2): fb.litanie(L, f'Tour_priere{k}', P, u0, u1, z, pas=.5)
        fb.creneaux(L, f'Tour_creneaux{k}', P, u0, u1, HT-.4, s=9+k, pas=2.2); L(f'Tour_fond{k}', 'pierre').tourne((*c, 0), [(RT-.9, HT-.2), (0, HT-.2)], 24, 2.)


def porte(L):
    """Chatelet et porte de la Litanie : deux vantaux de chene de quatorze metres, un guichet a barreaux."""
    b, zn, k, y, yf = (PORTE[q] for q in ('b', 'zn', 'k', 'y', 'fond')); P = face(0, y); PI = lambda u, z, d: P(u, z, -np.asarray(d, float)); h = 24.; o = lambda u: ogive(u, b, zn, k); n = L('Chatelet', 'pierre'); g = np.random.default_rng(5)
    assises(n, P, -9., 9., -.35, h, .72, 1.4, libre=lambda u, z: (np.abs(u) > b+.95) | (z > o(np.clip(u, -b, b))+1.05), s=70, jeu=.05)
    zt = float(o(0.))+.6; ecoincon(L('Chatelet_fond', 'pierre'), PI, -b, b, zn, zt, yf-y+.3, k, n=32)
    for a, c, z0, z1 in ((-9.2, -b, -1, zt), (b, 9.2, -1, zt), (-9.2, 9.2, zt, h)): L('Chatelet_fond', 'pierre').quads([[P(V(u), V(z), V(-.04))[0] for u, z in ((a, z0), (c, z0), (c, z1), (a, z1))]], np.array([[[a, z0], [c, z0], [c, z1], [a, z1]]])/2.2)
    for s in (-1, 1): q = [PI(V(s*b), V(z), V(d))[0] for z, d in ((-1, 0), (-1, 1.7), (zn, 1.7), (zn, 0))]; L('Chatelet_fond', 'pierre').quads([q if s < 0 else q[::-1]], np.array([[[0, -1], [1.7, -1], [1.7, zn], [0, zn]]])[:, ::1 if s < 0 else -1]/2.2)
    m = L('Chatelet_arcs', 'pierre claire'); claveaux(m, PI, -b, b, zn, -.1, .95, .3, k, s=3); claveaux(m, lambda u, z, d: PI(u, z, np.asarray(d)+.62), -b+.42, b-.42, zn, -.1, .46, .2, k, s=4)
    for z, e in ((17.2, 1.7), (22.2, .95)): fb.litanie(L, 'Chatelet_priere', P, -9., 9., z, e)
    fb.creneaux(L, 'Chatelet_creneaux', P, -9., 9., h, s=4)
    # vantaux
    m, fe = L('Porte_vantaux', 'bois'), L('Porte_ferrures', 'fer rouille'); w = .455; G = (2.3, 3.55, 2.35)       # guichet : u0, u1, haut
    for s in (-1, 1):
        for j in range(14):
            u = s*(.06+w*(j+.5)); t = float(o(abs(u)+w*.5 if abs(u)+w*.5 < b else b))+.1; bas = G[2]+.02 if s > 0 and G[0]-.1 < u < G[1]+.1 else .1
            m.bloc((u, yf+g.normal(0, .012), (t+bas)/2), (w-.014, .16, t-bas), b=.018, use=.012, s=j+40*(s > 0), tuile=1.9, fil=2)
        for i, z in enumerate((1.05 if s < 0 else 2.75, 4.2, 6.6, 9., 11.4)):
            l = min(b-.12, float(np.interp(z, o(np.linspace(b, 0, 80)), np.linspace(b, 0, 80))) if z > zn else b-.12); fe.bloc((s*(l+.12)/2, yf-.115, z), (l-.16, .06, .34), b=.015, use=.012, s=i, tuile=1.2)
            for u in np.arange(.4, l-.1, .455): fe.tourne((0, 0, 0), [(.075, 0), (.06, .04), (0, .07)], 7, .4); fe.q[-1] = fe.q[-1]@rot([1, 0, 0], np.pi/2).T+V(s*u, yf-.145, z)
        fe.poutre((s*.17, yf-.1, .1), (s*.17, yf-.1, float(o(.2))-.1), .2, .1, s=9, haut=(0, 1, 0))
    ga, gb, gh = G; u0 = (ga+gb)/2; f = L('Porte_guichet', 'bois pale')
    for j in range(5):
        u = ga+(gb-ga)*(j+.5)/5
        for z0, z1 in ((.12, 1.28), (1.82, gh-.04)) if 0 < j < 4 else ((.12, gh-.04),): f.bloc((u, yf-.05, (z0+z1)/2), ((gb-ga)/5-.01, .11, z1-z0), b=.012, use=.008, s=j, tuile=1.5, fil=2)
    for u in (ga-.07, gb+.07): fe.poutre((u, yf-.12, .05), (u, yf-.12, gh+.12), .13, .1, s=2, haut=(0, 1, 0))
    fe.poutre((ga-.14, yf-.12, gh+.06), (gb+.14, yf-.12, gh+.06), .13, .1, s=3)
    for u in np.linspace(ga+.31, gb-.31, 6): fe.balaye([(u, yf-.05, 1.24), (u, yf-.06, 1.55), (u, yf-.05, 1.86)], fb.rond(.017, 8), tuile=.3)
    L('Porte_noir', 'charbon').quads([[(ga, yf+.1, 0), (gb, yf+.1, 0), (gb, yf+.1, gh), (ga, yf+.1, gh)], [(-b, yf+.13, -.2), (b, yf+.13, -.2), (b, yf+.13, zt), (-b, yf+.13, zt)]], tuile=2.)
    abbaye.dallage(L, 'Dalles_porte', -6.3, 6.3, 55.4, 60.55, .07, 5, 1.05)
    # cierges et offrandes contre le bois
    for j in range(64): u = g.uniform(-6., 6.); q = 60.45-abs(g.normal(0, .5)); 1.9 < u < 3.9 or auberge.chandelle(L, (u, q, .07), g.uniform(.04, .2), g.uniform(.016, .03), j)
    return dict(arret=dict(p=[-1.55, yf-.1, 1.62], n=[0, -1, 0]), guichet=dict(p=[u0, yf-.08, 1.5], n=[0, -1, 0]), denier=[u0+.2, yf-.1, 1.285], fente=[[0, yf+.04, .1], [0, yf+.04, float(o(0.))]], bas=[[-b+.1, yf+.05, .09], [b-.1, yf+.05, .09]])


def porte_morts(L):
    """Poterne basse, au ras du sol, et son passage voute dans l'epaisseur du mur."""
    x, b, zn, k = (MORTS[q] for q in ('x', 'b', 'zn', 'k')); P = face(x); PI = lambda u, z, d: P(u, z, -np.asarray(d, float)); o = lambda u: ogive(u, b, zn, k); zt = float(o(0.))+.3
    assises(L('Rempart_poterne', 'pierre'), P, -4., 4., -.35, HMUR, .58, 1.2, libre=lambda u, z: (np.abs(u) > b+.4) | (z > o(np.clip(u, -b, b))+.42), s=90, jeu=.05)
    for a, c, z0, z1 in ((-4.1, -b, -1, zt), (b, 4.1, -1, zt), (-4.1, 4.1, zt, HMUR)): L('Rempart_poterne_fond', 'pierre').quads([[P(V(u), V(z), V(-.04))[0] for u, z in ((a, z0), (c, z0), (c, z1), (a, z1))]], np.array([[[a, z0], [c, z0], [c, z1], [a, z1]]])/2.2)
    ecoincon(L('Rempart_poterne_fond', 'pierre'), PI, -b, b, zn, zt, .3, k); claveaux(L('Poterne_arc', 'pierre claire'), PI, -b, b, zn, -.1, .42, .16, k, s=7)
    for z in (4.5, 9.6): fb.litanie(L, 'Rempart_poterne_priere', P, -4., 4., z)
    A = arc(-b, b, zn, k, 16); C = np.r_[[[-b, -.05]], A, [[b, -.05]]]; D = np.linspace(.1, 10., 14); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    Q = np.stack([np.broadcast_to(x+C[:, :1], (len(C), 14)), np.broadcast_to(MUR+D, (len(C), 14)), np.broadcast_to(C[:, 1:], (len(C), 14))], -1); Q = Q+.03*fbm(Q, 1.2, 3, 4)[..., None]*V(1, 0, 1); L('Passage', 'pierre').grille(Q, np.stack(np.broadcast_arrays(s[:, None], D), -1)/2., envers=True)
    L('Passage_noir', 'charbon').quads([[(x-b-.2, MUR+9.9, -.2), (x+b+.2, MUR+9.9, -.2), (x+b+.2, MUR+9.9, zt), (x-b-.2, MUR+9.9, zt)]], tuile=2.); abbaye.dallage(L, 'Dalles_passage', x-b+.02, x+b-.02, 58.6, 69.8, .05, 9, .8)
    return dict(p=[x, MUR, 0.], fond=[x, MUR+8., 1.6])


def stele(m, g, x, y, fin):
    """Pierre dressee en forme de porte : piedroits, arc, battant en retrait et seuil."""
    w, h, e = g.uniform(.52, .72), g.uniform(.85, 1.5), g.uniform(.15, .22); n = 8 if fin else 4; k = g.uniform(.3, .62); p = Piece(); t = g.uniform(.09, .12)
    def tour(b, zn, bas, y): A = arc(-b, b, zn, k, n); C = np.r_[[[-b, bas]], A, [[b, bas]]]; return np.stack([C[:, 0], 0*C[:, 0]+y, C[:, 1]], 1)
    b, zn = w/2, h-.8661*k*w; E, I, J, D = tour(b, zn, -.25, -e/2), tour(b-t, zn, .06, -e/2), tour(b-t, zn, .06, -e/2+.06), tour(b, zn, -.25, e/2); s = np.linspace(0, 2*h+w, len(E))
    if fin: E, I, J, D = (q+.012*np.stack([bruit(q+i*7+x, 5., i) for i in range(3)], 1) for q in (E, I, J, D))
    def ruban(A, B, ep): p.grille(np.stack([A, B], 1), np.stack([np.stack([s, 0*s], 1), np.stack([s, 0*s+ep], 1)], 1)/1.4+g.random(2))
    ruban(E, I, t); ruban(I, J, .06); ruban(D, E, e); c = V(0, -e/2+.06, h*.5); d = V(0, e/2, h*.5); u = lambda A: np.stack([A[..., 0], A[..., 2]], -1)/1.4
    for A, q in ((np.r_[J, J[:1]], c), (np.r_[D[::-1], D[-1:]], d)): T = np.stack([np.broadcast_to(q, (len(A)-1, 3)), A[1:], A[:-1], A[:-1]], 1)[:, ::-1]; p.quads(T, u(T))
    B = np.array([[I[0], I[-1], E[-1], E[0]]])[:, ::-1]; p.quads(B, u(B))
    if fin: p.bloc((g.uniform(-.004, .004), -e/2+.055, (zn+.06)/2), (.02, .02, zn-.1), b=.004); p.bloc((0, -e/2-.12, -.02), (w*.9, .3, .14), b=.02, use=.01, s=int(x*7) % 99, tuile=1.4)
    R = rot(UP, g.normal(0, .12))@rot([1, 0, 0], g.normal(-.02, .1))@rot([0, 1, 0], g.normal(0, .07)); m.plus(p.pose(R, (x, y, H(x, y)-.03)))


def occupe(x, y):
    """Vrai la ou aucune tombe ne doit se dresser."""
    d = abs(x-au(y, 0)); return d < 2.9 or y > 46.5 or -36 < x < -14.5 and 22 < y < 43 or CHAP[0]-1.4 < x < CHAP[1]+3 and CHAP[2]-1.4 < y < CHAP[3]+1.4 or 12.5 < x < 34 and -10 < y < 18.5 or 8 < x < 14 and 10 < y < 22 or 23.5 < x < 42 and 30 < y < 47 or 13 < x < 25 and 26.5 < y < 40 or 2 < x < 15.5 and -35 < y < -25 or np.hypot(x-PIERRE[0], (y-PIERRE[1])*1.2) < 2.8


def tombes(L):
    g = np.random.default_rng(17); n = 0; T = []
    for j, y0 in enumerate(np.arange(-66, 46, 2.7)):
        for i in range(-24, 25):
            x, y = 2.05*i+(j % 2)*.7+g.normal(0, .22), y0+g.normal(0, .3); r = abs(x)
            if g.random() > np.interp(r, [3, 14, 30, 48], [.86, .74, .5, .16])*np.interp(y, [-66, -46], [.25, 1]) or occupe(x, y): continue
            fin = r < 13 and y > -52; stele(L(f"Steles_{'p' if fin else 'l'}{int((x+60)//30)}{int((y+70)//24)}", 'pierre claire' if g.random() < .8 else 'roche'), g, x, y, fin); T.append((x, y)); n += 1
            if fin and g.random() < .5:      # tertre, le corps au nord de sa porte
                u, v = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 6), indexing='ij'); X, Y = x+u*.48, y+1.15+v*.95; Z = hauteur(X, Y)-.05+.24*np.clip(1-u**2, 0, 1)**.7*np.clip(1-v**4, 0, 1)**.6*(1+.4*bruit(np.stack([X, Y, 0*X], -1), 2.4)); P = np.stack([X, Y, Z], -1); L(f'Tertres_{int((y+70)//24)}', 'sol').grille(P, P[..., :2]/2.4, np.stack([0*X+1, 0*X+.75, 0*X+.25], -1))
    print('steles', n); return T


def chapelle(L):
    """Chapelle des Umbrava : porte a l'est, pan nord du toit creve ; les gisants se sont leves."""
    x0, x1, y0, y1 = CHAP; R = {}; ym = (y0+y1)/2; l, w = x1-x0, y1-y0; ep = .55; pb = .85; ga = lambda u: HCH+(FCH-HCH)*(1-np.abs(np.asarray(u, float)-w/2)/(w/2)); pl = lambda u: 0*np.asarray(u, float)+HCH
    F = dict(e=lambda u, z, d: np.stack(np.broadcast_arrays(x1+d, y0+u, z), -1), o=lambda u, z, d: np.stack(np.broadcast_arrays(x0-d, y1-u, z), -1), s=lambda u, z, d: np.stack(np.broadcast_arrays(x0+u, y0-d, z), -1), n=lambda u, z, d: np.stack(np.broadcast_arrays(x1-u, y1+d, z), -1))
    baies = [(q-.24, q+.24, 1.15, 2.75) for q in (2.6, 5.2, 7.7)]; po = (w/2-pb, w/2+pb, -.6, 3.)
    for c, (lg, tr, h) in dict(e=(w, [po], ga), o=(w, [], ga), s=(l, baies, pl), n=(l, baies, pl)).items():
        P = F[c]; PI = lambda u, z, d, P=P: P(u, z, -np.asarray(d, float)); zs = np.r_[-.6, np.arange(.4, FCH, .55), FCH] if c in 'eo' else np.r_[-.6, .4, 1.15, 2.75, HCH]; mur(L('Chapelle_murs', 'pierre'), PI, np.linspace(0, lg, 15), zs, tr, ep, h if c in 'eo' else None, 2., .02, 3)
        lib = lambda u, z, tr=tr, h=h: np.all([(u < a-.12) | (u > b+.12) | (z < d) | (z > e+(.12 if c != 'e' else .02)) for a, b, d, e in tr] or [np.ones_like(u, bool)], 0) & (z < h(u)+.02); assises(L('Chapelle_assises', 'pierre'), P, 0, lg, -.3, FCH if c in 'eo' else HCH, .34, .68, libre=lib, s=31+ord(c))
        for a, b, d, e in tr: claveaux(L('Chapelle_arcs', 'pierre claire'), PI, a, b, e-.8661*(b-a)*.95, d, .16 if c != 'e' else .3, .1, .95, s=5); ecoincon(L('Chapelle_murs', 'pierre'), PI, a, b, e-.8661*(b-a)*.95, e, ep, .95)
    ey, px = .42, .35; za = HCH-ey*(FCH-HCH)/(w/2); trou = lambda u, v: False; perdu = lambda u, v: ((u-.5)/.27)**2+((v-.62)/.5)**2+.35*np.sin(u*23)*np.cos(v*9) < 1
    for s, tr in ((1, trou), (-1, perdu)):
        A, B, C, D = ((x0-px, y0-ey, za), (x1+px, y0-ey, za), (x1+px, ym, FCH), (x0-px, ym, FCH)) if s > 0 else ((x1+px, y1+ey, za), (x0-px, y1+ey, za), (x0-px, ym, FCH), (x1+px, ym, FCH)); A, B, C, D = (V(*q)+UP*.16 for q in (A, B, C, D)); bardeaux(L('Chapelle_toit', 'bardeau'), A, B, C, D, s=11+s, trou=tr)
        N = 30; u, v = np.meshgrid(np.linspace(0, 1, N+1), np.linspace(0, 1, 13), indexing='ij'); P = (A+(B-A)*u[..., None])*(1-v[..., None])+(D+(C-D)*u[..., None])*v[..., None]-UP*.03; um, vm = (u[:-1, :-1]+u[1:, 1:])/2, (v[:-1, :-1]+v[1:, 1:])/2; L('Chapelle_voliges', 'bois').grille(P, np.stack([u*l, v*4.5], -1)/1.5, masque=np.ones_like(um, bool) if s > 0 else ~perdu(um, vm), envers=True)
        for q in np.linspace(.03, .97, 12): a, b = A+(B-A)*q, D+(C-D)*q; casse = s < 0 and perdu(q, .55); L('Chapelle_chevrons', 'bois').poutre(a-UP*.12, a+(b-a)*(.24 if casse else 1.)-UP*.12, .09, .11, s=int(q*50))
    for x in (x0+2.6, ym*0+(x0+x1)/2, x1-2.4): m = L('Chapelle_fermes', 'bois'); m.poutre((x, y0-.1, HCH-.02), (x, y1+.1, HCH-.02), .22, .26, arc=.05, s=int(x)); m.poutre((x, ym, HCH), (x, ym, FCH-.1), .17, .17, haut=(1, 0, 0), s=int(x)+1); [m.poutre((x, ym+e*(w/2-.2), HCH+.05), (x, ym+e*.05, FCH-.12), .16, .18, s=int(x)+2) for e in (-1, 1)]
    g = np.random.default_rng(4); abbaye.dallage(L, 'Dalles_chapelle', x0+.05, x1+1.1, y0+.05, y1-.05, .06, 8, .75)
    for k in range(26): x, y = g.uniform(-20.6, -15.6), g.uniform(13.4, 16.2); L('Chapelle_debris', 'bardeau').bloc((x, y, .1+.05*g.random()), (g.uniform(.2, .5), .16, .025), rot(UP, g.uniform(0, 6))@rot([1, 0, 0], g.normal(0, .2)), b=.005, use=.004, s=k, tuile=1.)
    L('Chapelle_debris', 'bois').poutre((-19.6, 15.9, .1), (-16.3, 12.9, 1.25), .1, .12, s=3); L('Chapelle_debris', 'bois').poutre((-17.6, 16.2, .1), (-17., 13.6, .16), .1, .12, s=4)
    # tombeaux ouverts le long des murs, couvercles glisses
    S = {o[0]: o for o in lire.charge('sortie/cimetiere/statues.vmsh')}
    def gisant(nom, x, y, a, e=1., z=.06, mat=None):
        o = S[nom]; v = np.asarray(o[2], float)[:, [0, 2, 1]]*e@rot(UP, a).T+V(x, y, z); q = np.asarray(o[6]).reshape(-1, 3)[:, [0, 2, 1]][:, [0, 1, 2, 2]]; L(f'Statue_{nom}_{int(abs(x*10))}_{int(y)}', mat or o[1]).quads(v[q], np.asarray(o[4])[q])
    noms = list(S); m = L('Tombeaux', 'pierre claire'); n = 0
    for x, y, s in ((-20.6, y0+1.2, 1), (-17.4, y0+1.2, 1), (-20.6, y1-1.2, -1)):
        for dx, dy, lx, ly in ((0, -.42, 2.2, .14), (0, .42, 2.2, .14), (-1.03, 0, .14, .72), (1.03, 0, .14, .72)): m.bloc((x+dx, y+dy, .42), (lx, ly, .78), b=.025, use=.012, s=n, tuile=1.4); n += 1
        m.bloc((x, y, .1), (2.4, 1.16, .1), b=.02, use=.01, s=n, tuile=1.4); L('Tombeaux_noir', 'charbon').quads([[(x-1, y-.36, .16), (x+1, y-.36, .16), (x+1, y+.36, .16), (x-1, y+.36, .16)]], tuile=1.4); m.bloc((x+.1, y+s*.62, .5), (2.26, .98, .13), rot([1, 0, 0], s*-1.05)@rot(UP, g.normal(0, .05)), b=.03, use=.014, s=n+50, tuile=1.4)
    # bancs, autel, livre et tronc
    for k, x in enumerate((-18.9, -17.2, -15.6)):
        for s in (-1, 1): (k, s) != (1, 1) and auberge.banc(L, (x, ym+s*1.25, .06), np.pi/2+g.normal(0, .05), 1.7, s=20+3*k+s)
    m = L('Autel', 'pierre claire'); m.bloc((-22., ym, .5), (.7, 1.9, .9), b=.03, use=.015, s=2, tuile=1.4); m.bloc((-22., ym, 1.), (.95, 2.2, .14), b=.03, use=.012, s=3, tuile=1.4)
    for k in range(17): auberge.chandelle(L, (-22.+g.uniform(-.35, .35), ym+g.uniform(-.95, .95), 1.07), g.uniform(.04, .16), g.uniform(.015, .024), 200+k)
    for nom, x, y, a in ((0, -21.1, ym-1.5, -np.pi/2), (1, -21.2, ym+1.35, -np.pi/2), (2, -18.2, ym-2.05, -.4), (0, -16.3, ym+2.2, -2.4), (1, -11.4, y1+.4, 2.6), (2, -11.2, y0-.5, 1.9)): gisant(noms[nom % len(noms)], x, y, a, 1.06, .06 if x < x1 else H(x, y)-.02)
    c = V(-15.6, ym-1.35, .06+.455); L('Livre', 'cuir').bloc(c+UP*.012, (.3, .22, .02), rot(UP, .25), b=.004, tuile=.5); R['conte'] = dict(p=(c+UP*.026).tolist(), n=[1, 0, 0])
    # tronc des offrandes : coffre creux, couvercle a part pour qu'il se leve, l'aveu au fond sous les deniers
    t = V(x1-1.25, y0+1.05, .06); m = L('Tronc', 'bois'); l, w, fond, h = .62, .5, .82, 1.; m.bloc(t+UP*fond/2, (l, w, fond), b=.02, use=.01, s=7, tuile=1.5, fil=2)
    for e in (-1, 1): m.bloc(t+V(e*(l/2-.025), 0, (fond+h)/2), (.05, w, h-fond+.01), b=.008, use=.006, s=9+e, tuile=1.5, fil=1); m.bloc(t+V(0, e*(w/2-.025), (fond+h)/2), (l, .05, h-fond+.01), b=.008, use=.006, s=12+e, tuile=1.5, fil=0)
    L('Couvercle', 'bois').bloc(t+UP*(h+.045), (l+.06, w+.06, .08), b=.015, use=.008, s=8, tuile=1.5, fil=0); L('Couvercle_noir', 'charbon').bloc(t+UP*(h+.0865), (.12, .02, .006), b=.001)
    for e in (-1, 1): L('Couvercle_fer', 'fer rouille').bloc(t+V(e*.2, 0, h+.05), (.05, w+.075, .094), b=.004)
    for z in (.3, .74): L('Tronc_fer', 'fer rouille').bloc(t+UP*z, (l+.02, w+.02, .05), b=.005)
    R['aveu'] = dict(p=(t+UP*(fond+.004)).tolist(), n=[0, 1, 0]); R['charniere'] = (t+V(0, -w/2, h)).tolist()
    for k in range(16): L('Deniers', 'laiton').tourne(t+V(g.choice([-1, 1])*g.uniform(.2, .255), g.uniform(-.18, .18), fond+.002*(k % 3)), [(0, 0), (.0115, 0), (.012, .0008), (.0115, .0018), (0, .0016)], 14, tuile=.1)
    R['lampe'] = [(x0+x1)/2, ym, 2.55]
    return R, gisant


def remise(L):
    r = fb.cabane(L, *REMISE, np.pi, 4.4, 3.2, 2.2, 3., (-.5, .5), 61, 'bois', 'bardeau', nom='Remise'); g = np.random.default_rng(12)
    def pelle(a, b): d = (b-a)/np.linalg.norm(b-a); L('Pelles', 'bois').poutre(a+d*.26, b, .032, .032, s=int(abs(a[1])*9)); L('Pelles', 'fer rouille').bloc(a+d*.13, (.21, .012, .29), np.stack([np.cross(UP, d)/np.linalg.norm(np.cross(UP, d)), np.cross(d, np.cross(UP, d)/np.linalg.norm(np.cross(UP, d))), d], 1), b=.004, use=.006, s=3)
    for u in (.85, 1.15, 1.5, -1.05, -1.6): pelle(r.p(u, -.42-g.uniform(0, .1), .0), r.p(u+g.normal(0, .08), -.03, 1.42))
    route.charrette(L, 10.4, -25.6, 2.7); x, y = 5.6, -33.6; [fb.linceul(L, x+.95*k, y+g.normal(0, .1), np.pi/2+g.normal(0, .06), 30+k) for k in range(4)]
    pelle(V(16.1, 28.3, H(16.1, 28.3)-.1), V(16.0, 28.6, H(16., 28.6)+1.2)); pelle(V(21.6, 35.4, H(21.6, 35.4)-.15), V(21.9, 35.2, H(21.9, 35.2)+1.05))
    q = r.p(.1, 0, 0)+.42*V(*r.n, 0); [auberge.chandelle(L, (q[0]+a, q[1]+b, H(q[0]+a, q[1]+b)), h, .02, 300+k) for k, (a, b, h) in enumerate(((0, 0, .13), (.11, .03, .07), (-.08, .05, .05)))]   # cierges au pied du texte
    return dict(p=r.p(0, .0, 1.32).tolist(), n=[*r.n, 0])


def toile_double(p, P, uv, dehors, ep=.012):
    """Toile a deux faces ecartees de ep : la face interieure recule du cote oppose a `dehors`."""
    n = np.cross(P[1, 0]-P[0, 0], P[0, 1]-P[0, 0])@dehors > 0; p.grille(P, uv, envers=not n); p.grille(P-dehors*ep, uv, envers=bool(n))


def pan(u, v, k, s, l, w, h, leve):
    """Un pan de tente, repere du faite : u du faite a l'ourlet, v le long. Plis tires depuis les piquets et les bouts du faite, ventre entre deux, ourlet qui remonte entre les piquets."""
    y, pente = v*l/2, np.hypot(h, w); f = 0*u; g = np.random.default_rng(900+k*2+(s > 0))
    for v0, u0, a, n, r0 in ((-1, 1, .040, 9, .85), (0, 1, .046, 11, .95), (1, 1, .040, 9, .85), (-1, 0, .024, 8, 1.0), (1, 0, .024, 8, 1.0)):
        a, n = a*g.uniform(1., 1.6), n*g.uniform(.85, 1.15); dx, dy = y-v0*l/2, np.abs(u-u0)*pente; r = np.hypot(dx, dy); f = f+a*np.cos(np.arctan2(dx, dy+.03)*n+g.uniform(0, 6.28))*np.exp(-(r/r0)**2)*np.minimum(r/.55, 1)**1.2
    for v0, v1 in ((-1, 0), (1, 0)):      # corde de tension du bout du faite au piquet du milieu
        A, B = V(v0*l/2, 0), V(v1*l/2, pente); d = B-A; e = ((y-A[0])*d[1]-(u*pente-A[1])*d[0])/np.linalg.norm(d); f = f+.036*np.cos(e*17)*np.exp(-(e/.24)**2)*np.sin(np.pi*np.clip(u, 0, 1))
    f = f+.016*fbm(np.stack([u*2.4, y, 0*u+k*3+s], -1), 2.1, 3, k)*np.sin(np.pi*np.clip(u, 0, 1))**.5
    if (k, s) == (3, 1): f = f*(1-.88*np.exp(-((u-.42)/.17)**2-((y-.35)/.38)**2))      # la lettre est epinglee ici
    f = f-.12*np.sin(np.pi*np.clip(u, 0, 1))*(1-.55*np.abs(v)**3)+leve; bas = np.sin(np.pi*v)**2*u**5
    return np.stack([s*(u*w+f*h/pente-.05*bas), y*(1+.03*np.sin(u*5+k)), h+.045-u*(h-.02)+f*w/pente-.07*np.cos(v*np.pi/2)*(1-u)+.15*bas], -1)


def tentes(L):
    """Abris des fievreux : toile jetee sur un faite, pans tendus par des piquets, lampe dedans."""
    R = dict(lampes=[]); g = np.random.default_rng(23)
    for k, (x, y, a) in enumerate(TENTES):
        l, w, h = 3.7, 1.5, 2.; Q = rot(UP, a); z = H(x, y); W = lambda p: np.asarray(p, float)@Q.T+V(x, y, z); m = L('Tentes_bois', 'bois')
        for v in (-l/2+.05, l/2-.05):
            for s in (-1, 1): m.poutre(W([s*.62, v, -.15]), W([-s*.09, v, h+.2]), .06, .06, s=k*4+s, haut=(1, 0, 0))
        m.poutre(W([0, -l/2-.2, h]), W([0, l/2+.2, h-.03]), .07, .07, arc=.06, s=k)
        for s in (-1, 1):
            t = L(f'Tentes_toile{k}', 'toile'); dehors = Q@V(s*h, 0, w)/np.hypot(h, w)
            for j in range(3):          # trois laizes cousues, chacune recouvre un peu la suivante
                u, v = np.meshgrid(np.linspace(0, 1, 38), np.linspace(-1+j*2/3, -1/3+j*2/3+(.022 if j < 2 else 0), 19), indexing='ij'); lap = .009*lisse(.05, .0, v+1-j*2/3)*(j > 0)
                toile_double(t, W(pan(u, v, k, s, l, w, h, lap)), np.stack([v*l/2+j*.37+k*.21, u*2.45+s+j*.53], -1)/.9, dehors)
            v = np.linspace(-1, 1, 64); t.balaye(W(pan(np.ones(64), v, k, s, l, w, h, 0)), fb.rond(.013, 6), tuile=.3)
            for v0 in (-l/2, 0, l/2): b = W([s*(w+.62), v0*1.12, 0]); b[2] = H(b[0], b[1]); p0 = W([s*(w-.03), v0, .1]); L('Tentes_cordes', 'jute').balaye([p0, (p0+b)/2-UP*.02, b+UP*.12], fb.rond(.009, 5), tuile=.2); m.poutre(b-UP*.15, b+V(0, 0, .22), .035, .035, s=k)
        # rabat du fond
        u, v = np.meshgrid(np.linspace(-1, 1, 52), np.linspace(0, 1, 18), indexing='ij'); X = u*w*.93*(1-v*.97); Z = .06+v*(h-.08)+.05*np.sin(u*8+k)**2*(1-v)**4; Y = l/2-.06+(.055*np.sin(u*15+k+1.3*np.sin(u*4))+.05*np.sin(u*6.3+2*k))*(1-v)**.8+.04*fbm(np.stack([u*2, v*2, 0*u+k], -1), 1.3, 3, k); P = W(np.stack([X, Y, Z], -1))
        toile_double(L(f'Tentes_toile{k}', 'toile'), P, np.stack([X, Z], -1)/.9, Q@V(0, 1, 0))
        for s in ((-1, 1) if k == 3 else (1 if k % 2 else -1,)): q = W([s*.72, .25, 0]); brume.paillasse(L, q[0], q[1], H(q[0], q[1])+.03, a+np.pi/2+g.normal(0, .06), 60+2*k+s); auberge.drap(L, tuple(q+UP*.17), (1.3, .75), a+np.pi/2+g.normal(0, .1), 70+2*k+s, 'couverture brune' if s > 0 else 'couverture', .06)
        c = W([0, 1.3, .02]); auberge.vaisselle(L, tuple(c+Q@V(.05, -.4, 0)), 'cruche', k); auberge.vaisselle(L, tuple(c+Q@V(-.12, -.6, 0)), 'bol', k); auberge.chandelle(L, tuple(c), .09, .022, 90+k); R['lampes'].append((c+UP*.55).tolist())
    x, y, a = TENTES[3]; Q = rot(UP, a); u = .42; w, h = 1.5, 2.; f = lambda a, b: Q@pan(V(a), V(b), 3, 1, 3.7, w, h, 0)[0]+V(x, y, H(x, y)); c = f(u, .19); n = np.cross(f(u+.06, .19)-f(u-.06, .19), f(u, .25)-f(u, .13)); n *= np.sign(n[2])/np.linalg.norm(n); R['ilvena'] = dict(c=(c+n*.0).tolist(), n=n.tolist(), u=(np.cross(n, Q@V(0, 1, 0))*-1).tolist())
    for k in range(9): fb.linceul(L, 31.6+.05*k, 5.4+.92*k, .1+g.normal(0, .07), 50+k)
    for k, (x, y) in enumerate([(22.4, 8.6), (24.2, 15.6)]): fb.foyer(L, x, y, k)
    return R


def fosses(L):
    """Planches d'etai, echelle de fortune et racines blanches qui percent la terre."""
    a, h, b, f, p, w = RAMPE; g = np.random.default_rng(29); m = L('Fosse_planches', 'bois')
    for s in (-1, 1):
        for j in range(3): z = H(a, b+1)+.22+.42*j; m.bloc((a+s*(w-.03), (b+f)/2, z), (.035, f-b-.1, .26), rot([1, 0, 0], g.normal(0, .02)), b=.006, use=.006, s=j+5*(s > 0), tuile=1.5, fil=1)
        for y in (b+.25, f-.3): m.poutre((a+s*(w-.1), y, H(a, b+1)-.1), (a+s*(w-.1), y, .28), .08, .08, s=int(y*3))
    base = V(a-.05, f-.12, H(a, b+1)); r = L('Racines', 'linge')
    for k in range(15):
        t = np.linspace(0, 1, 16)[:, None]; s0 = V(a+g.uniform(-.62, .62), f+.12, base[2]+g.uniform(.35, 1.5)); e = V(a+g.uniform(-.55, .55), f-g.uniform(.25, .95), base[2]+.03); P = s0+(e-s0)*t; P[:, 2] = s0[2]+(e[2]-s0[2])*t[:, 0]**1.7; P += np.stack([bruit(P+7*i+k, 2.6, i) for i in range(3)], 1)*.12*np.sin(np.pi*np.clip(t, 0, .9)); P[:, 2] = np.maximum(P[:, 2], base[2]+.012); r.balaye(P, fb.rond(1., 7), g.uniform(.014, .032)*(1.15-t[:, 0]), tuile=.4)
    for (x, y), k in zip(FOSSES, range(9)): z = H(x, y); k % 2 == 0 and m.bloc((x+.1, y+.2, .14), (1.7, .24, .035), rot(UP, .1*k), b=.006, use=.006, s=k, tuile=1.5, fil=0); k == 1 and L('Linceuls', 'linge')
    return dict(p=(base+V(.05, -.55, .025)).tolist(), n=[0, -1, 0], entree=[a, h-.6, H(a, h-.6)])


def pierre(L):
    """Grande dalle brute couchee dans l'herbe, bien plus vieille que les tombes."""
    x, y = PIERRE; R = rot(UP, .22)@rot([1, 0, 0], .09)@rot([0, 1, 0], -.035); u, v = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(-1, 1, 22), indexing='ij'); n = (np.abs(u)**5+np.abs(v)**5)**.2; bo = np.clip(1-n**9, 0, 1)**.35; p = np.stack([u*1.3, v*.8, 0*u], -1); X, Y = u*1.32*(1+.05*bruit(p, 1.7, 3)), v*.82*(1+.06*bruit(p, 1.9, 5)); Z = .3*bo+.018*fbm(p, 2.2, 3, 6)*bo-.06; z = H(x, y); P = np.stack([X, Y, Z], -1)@R.T+V(x, y, z)
    L('Pierre_champ', 'pierre claire').grille(P, np.stack([X, Y], -1)/1.6); return dict(c=(R@V(0, 0, .245)+V(x, y, z)).tolist(), n=(R@UP).tolist(), u=(R@V(0, 1, 0)).tolist())


def pres(x, y):
    """Vrai la ou l'herbe ne pousse pas : route, dalles, abris, fosses, bras de la deesse."""
    h = (np.abs(x-axe(y)) < 2.7) | (y > 46.5) | (np.hypot(x-PIERRE[0], (y-PIERRE[1])*1.2) < 1.5)
    for x0, x1, y0, y1 in ((CHAP[0]-.6, CHAP[1]+2.2, CHAP[2]-.6, CHAP[3]+.6), (5, 15, -35, -25.2), (13, 25, 26.5, 40), (31, 33, 4.6, 13.6)): h |= (x > x0) & (x < x1) & (y > y0) & (y < y1)
    for a, b, r in [(t[0], t[1], 2.3) for t in TENTES]+[(22.4, 8.6, 1.), (24.2, 15.6, 1.), (-25, 33, 3.6), (33, 38, 3.6)]: h |= np.hypot(x-a, y-b) < r
    return h


def herbes(L, T):
    """Ble revenu a l'etat sauvage entre les tombes, herbe rase autour des tentes, touffes au pied des pierres."""
    g = np.random.default_rng(31); A = np.array([t for t in T if abs(t[0]) < 30]); A = np.repeat(A, 4, 0); A = A+g.normal(0, (.35, .3), A.shape); m = 26000; y = g.uniform(-100, 46, m); x = axe(y)+g.choice([-1, 1], m)*(2.7+g.exponential(9., m))
    b = fbm(np.stack([x, y, 0*x], -1), .16, 2, 77); ras = (b < .02) | ((x > 13) & (x < 34) & (y > -10) & (y < 19)); garde = (np.abs(x) < 36) & ~pres(x, y) & (~ras | (g.random(m) < .55)); x, y, ras = x[garde], y[garde], ras[garde]
    for nom, X, Y, bas, haut in (('Herbe_pieds', A[:, 0], A[:, 1], .22, .5), ('Herbe_ble', x[~ras], y[~ras], .6, 1.02), ('Herbe_rase', x[ras], y[ras], .12, .3)):
        Z = hauteur(X, Y); al = np.abs(X-axe(Y)); h0 = g.uniform(bas, haut, len(X)); ok = creux(X, Y) < .02
        for loin in (0, 1):
            i = np.flatnonzero(ok & ((al > 9) == loin)); i = np.repeat(i, 6); k = len(i)
            if not k: continue
            a = g.uniform(0, 6.28, k); l = g.uniform(.4, 1., k)*h0[i]; o = g.normal(0, .07, (k, 2)); d = np.stack([np.cos(a), np.sin(a)], 1); W = np.c_[np.stack([-d[:, 1], d[:, 0]], 1)*(.013 if loin else .009), np.zeros(k)]; B = np.c_[X[i]+o[:, 0], Y[i]+o[:, 1], Z[i]-.02]; M = B+np.c_[d*l[:, None]*.18, l*.62]; F = B+np.c_[d*l[:, None]*.55, l*.9]; t = .5+.5*np.sin(i*78.2)
            if loin: q = np.stack([B-W, B+W, F+W*.15, F-W*.15], 1); c = np.ones((k, 4, 3)); c[:, :, 2] = [0, 0, 1, 1]; c[:, :, 1] = t[:, None]
            else: q = np.concatenate([np.stack([B-W, B+W, M+W*.8, M-W*.8], 1), np.stack([M-W*.8, M+W*.8, F, F], 1)]); c = np.zeros((2*k, 4, 3)); c[..., 0] = 1; c[..., 1] = np.r_[t, t][:, None]; c[:k, 2:, 2] = .62; c[k:, :2, 2] = .62; c[k:, 2:, 2] = 1
            L(nom, 'herbe').quads(q, np.zeros((len(q), 4, 2)), c); print(nom, 'loin' if loin else 'pres', k//6)


def murs(L):
    c = [(-5.2, -106), (-5.2, -82), (-13, -70), (-25, -46), (-25, 20.6), (-14.4, 24.), (-14.4, 42.5), (-22, 46.5), (-22, 60.4)]; e = [(5.2, -106), (5.2, -82), (13, -70), (30, -46), (38, -20), (38, 30), (24.4, 32.4), (24.4, 45.6), (47.6, 46.4), (47.6, 60.4)]; W = list(zip(c[:-1], c[1:]))+list(zip(e[:-1], e[1:]))+[((-5.2, -105.5), (5.2, -105.5))]
    for x, y in FOSSES: a, b = .72, 1.28; q = [(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)]; W += list(zip(q, q[1:]+q[:1]))
    return [dict(a=[*map(float, a), H(*a)], b=[*map(float, b), H(*b)], h=1.6) for a, b in W]


def trancher(L):
    for (nom, mat), p in list(L.o.items()):
        if not nom.startswith(('Herbe', 'Paille', 'Linceuls', 'Cire', 'Chandelle')): continue
        del L.o[nom, mat]
        for q, u, c in zip(p.q, p.uv, p.c):
            k = ((q[..., 1].mean(1)+110)//22).astype(int)
            for b in np.unique(k): m = L(f'{nom}_t{b}', mat); m.q.append(q[k == b]); m.uv.append(u[k == b]); m.c.append(c[k == b])


def soulevee(L, chemin):
    """Terre soulevee au pied des mains de Vorhuna, produite par mains_decor.py."""
    if not os.path.exists(chemin): print('SANS TERRE', chemin); return
    d = np.load(chemin); q = d['v'][d['t']]; c = np.tile([1., .7, .5], (len(q), 4, 1))
    for k, m in enumerate((q[..., 0].mean(1) < 0, q[..., 0].mean(1) >= 0)): r = np.concatenate([q[m], q[m][:, 2:]], 1); L(f'Terrain_mains{k}', 'sol').quads(r, r[..., :2]/2.4, c[m])


def ebreche(L):
    """Creneaux casses par endroits : la ligne du mur se decoupe sur la ville en feu."""
    for (nom, mat), p in L.o.items():
        if 'creneaux' not in nom: continue
        base = min(q[..., 2].min() for q in p.q)+.05
        for i, q in enumerate(p.q):
            P = np.stack([q[..., 0], q[..., 1], 0*q[..., 0]], -1); k = 1-.92*lisse(.04, .2, fbm(P, .14, 2, 53))-.3*np.clip(fbm(P, 1.1, 2, 54), 0, 1); q = q.copy(); q[..., 2] = np.where(q[..., 2] > base, base+(q[..., 2]-base)*np.clip(k, .05, 1), q[..., 2]); p.q[i] = q


fb.RELIEF_PRIERE = (.15, 5)

if __name__ == '__main__':
    S = sys.argv[1]; L = Lot(); relief(L); rempart(L); R = dict(porte=porte(L), poterne=porte_morts(L)); T = tombes(L); C, gisant = chapelle(L); R.update(C); R['chant'] = remise(L); R['tentes'] = tentes(L); R['vorhuna'] = fosses(L); R['champ'] = pierre(L); soulevee(L, S+'/terre.npz'); herbes(L, T)
    gisant('Prie' if any(o == 'Prie' for o, _ in L.o) else 'Prie', 0., PORTE['y']-.75, 0., 2.5, 19.15); L('Chatelet_console', 'pierre claire').bloc((0, PORTE['y']-.6, 18.98), (2.1, 1.7, .32), b=.05, use=.03, s=4, tuile=1.4)
    R['bornes'] = [route.borne(L, y, s, k) for k, (y, s) in enumerate([(-62, 1)])]; Y = np.arange(YDEBUT, 58, 1.); R['axe'] = [(float(axe(y)), float(y), H(axe(y), y)) for y in Y]; R['file'] = [(float(x), float(y), H(x, y)) for x, y in FILE]; R['murs'] = murs(L)
    ebreche(L); trancher(L); L.ecrit(S+'/cimetiere.vmsh'); R.update({k: R['porte'][k] for k in ('arret', 'guichet', 'denier')}); json.dump(R, open(sys.argv[2], 'w')); t = {k: p.tris() for k, p in L.o.items()}; print('triangles', sum(t.values()), 'objets', len(t)); print(', '.join(f'{k[0]} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:24]))
