"""Le Levant : galerie sans lumiere sous la colline, puis les Champs Gras a l'aube. Usage : python levant.py dossier_sortie reperes.json"""
import json
import sys
import numpy as np
import auberge
import ballots
import epis
import parvis_cathedrale as C
import route
from forme import Lot, Piece, UP, fbm, lisse, mur, rocher, rot
from maconnerie import assises

V = lambda *a: np.array(a, float)
BOUCHE, MONTEE = 58., 2.4                      # x de la sortie, hauteur gagnee par la galerie
CARREFOUR, BLE, CREUX = 126., .92, .55         # croisee de la piste, hauteur du ble, demi-largeur foulee
LIT, AUTOUR = (131., -4.), 2.3                 # ou Josse se couche, rayon du ble refait en vraie geometrie
SOL_G = lambda x: MONTEE*lisse(30, 57, np.asarray(x, float))


def axe(x):
    """y du chemin : la galerie serpente, la piste aussi, puis elle file vers le soleil."""
    x = np.asarray(x, float); return 1.7*np.sin(x/9.5)*lisse(0, 8, x)*lisse(56, 46, x)+2.6*np.sin((x-BOUCHE)/17.)*lisse(62, 80, x)


def H(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); p = np.stack(np.broadcast_arrays(x, y, 0*x), -1)
    b = 6.2*np.exp(-((x-42)/17)**2-(y/15)**2); b = np.where(x > BOUCHE-.35, b*lisse(1.5, 5.2, np.abs(y)+.0*x), b)
    g = MONTEE+(fbm(p, .025, 3, 4)*1.1+fbm(p, .22, 3, 5)*.1)*lisse(BOUCHE, 74, x)+2.1*lisse(96, 190, x)-3.*lisse(200, 330, x)
    d = np.abs(y-axe(x)); return g+b-.09*lisse(1.1, .2, d)*(x > BOUCHE)


auberge.ballot = ballots.ballot; route.H = H
def galerie(L):
    x = np.arange(-1.2, BOUCHE+.01, .55); t = np.linspace(-.5, np.pi+.5, 17); X, T = np.meshgrid(x, t, indexing='ij'); A = axe(X); Z = SOL_G(X); n = np.stack([X, 2*np.cos(T), 2*np.sin(T)], -1); d = .2*fbm(n, .75, 3, 61)+.07*fbm(n, 2.6, 2, 62)
    P = np.stack([X, A+(1.28+d)*np.cos(T), Z+1.02+(1.38+d)*np.sin(T)], -1); q = 28
    for k in range(4): a, b = k*q, min((k+1)*q+1, len(x)); L(f'Galerie_{k}', 'roche').grille(P[a:b], np.stack([X, T*1.4], -1)[a:b]/2.4)
    L('Galerie_fond', 'roche').bloc((-1.3, 0, 1.2), (.8, 4., 4.), use=.3, s=3); y = np.linspace(-1.75, 1.75, 15); U, W = np.meshgrid(x, y, indexing='ij'); p = np.stack([U, W, 0*U], -1); S = np.stack([U, axe(U)+W, SOL_G(U)+.05*fbm(p, 1.1, 3, 8)+.13*lisse(.9, 1.7, np.abs(W))], -1); v = lisse(1., .3, np.abs(W)); c = np.stack([1+0*v, v*.8, .45+.4*fbm(p, .7, 2, 9)], -1)
    L('Sol_galerie', 'sol').grille(S, S[..., :2]/2.4, np.clip(c, 0, 1))
    g = np.random.default_rng(12)
    for k in range(46): u = g.uniform(1, 56); s = g.choice([-1, 1]); L('Cailloux_galerie', 'roche').plus(rocher(g, g.uniform(.05, .19), 9).pose(None, (u, axe(u)+s*g.uniform(.85, 1.2), float(SOL_G(u))+.05)))
    b = L('Etais', 'bois')
    for k, u in enumerate((9., 21.5, 33., 45.)):
        a, z = float(axe(u)), float(SOL_G(u))
        for s in (-1, 1): b.poutre((u, a+s*1.02, z-.1), (u+g.normal(0, .04), a+s*.92, z+2.02), .15, .15, use=.016, s=k*3+s)
        b.poutre((u, a-1.2, z+2.08), (u, a+1.2, z+2.08+g.normal(0, .03)), .19, .16, use=.018, s=k+50)


def bouche(L):
    """Parement de pierre seche qui tient la colline, linteau d'un seul bloc."""
    P = lambda u, h, d: np.stack(np.broadcast_arrays(BOUCHE-np.asarray(d, float), u, MONTEE+np.asarray(h, float)), -1); haut = lambda u: np.maximum(.35, H(BOUCHE-.6, u)-MONTEE+.32+.1*np.sin(np.asarray(u)*3))
    p = L('Bouche', 'pierre claire'); mur(p, P, np.linspace(-6.4, 6.4, 27), np.linspace(-.3, 4.6, 13), [(-.98, .98, -.3, 2.02)], .75, haut, 1.7, .07, 4)
    assises(L('Bouche_assises', 'pierre claire'), lambda u, h, d: np.stack(np.broadcast_arrays(BOUCHE+np.asarray(d, float)-.02, u, MONTEE+np.asarray(h, float)), -1), -6.4, 6.4, -.25, 4.7, .3, .62, lambda u, h: ~((np.abs(u) < 1.) & (h < 2.05)) & (h < haut(u)-.04), jeu=.05, manque=.0, tuile=1.7, s=23)
    b = L('Linteau', 'pierre claire'); b.bloc((BOUCHE-.3, 0, MONTEE+2.2), (.95, 2.9, .4), b=.04, use=.05, s=8, tuile=1.7); g = np.random.default_rng(5)
    for s in (-1, 1): b.bloc((BOUCHE-.3, s*1.12, MONTEE+.92), (.85, .36, 2.1), b=.04, use=.04, s=9+s, tuile=1.7)
    for k in range(34): u = g.uniform(1.3, 6)*g.choice([-1, 1]); x = BOUCHE+g.uniform(.1, 1.6); L('Eboulis', 'pierre claire').plus(rocher(g, g.uniform(.07, .26), 10).pose(None, (x, u, float(H(x, u))+.02)))


def relief(L):
    x = np.r_[np.arange(-420, -40, 38), np.arange(-40, 30, 3.5), np.arange(30, BOUCHE-.7, 1.2), BOUCHE-.4, BOUCHE-.2, np.arange(BOUCHE, 135, .7), np.arange(135, 190, 3), np.arange(190, 640, 26)]; y = np.r_[np.arange(-460, -60, 34), np.arange(-60, -14, 3), np.arange(-14, -5, .9), np.arange(-5, 5, .3), np.arange(5, 14, .9), np.arange(14, 60, 3), np.arange(60, 461, 34)]
    X, Y = np.meshgrid(x, y, indexing='ij'); p = np.stack([X, Y, 0*X], -1); d = np.abs(Y-axe(X)); v = lisse(1.05, .45, d+fbm(p, .8, 3, 31)*.4)*(X > 56); v = np.maximum(v, lisse(2.1, 1.2, np.abs(X-CARREFOUR)+fbm(p, .5, 3, 33)*.5)*(np.abs(Y) < 400)); o = np.clip(.35+fbm(p, .3, 3, 35)*.6, 0, 1); c = np.stack([1+0*v, v, o], -1); bx = [0, *np.searchsorted(x, (30, 57.7, 90, 135)), len(x)-1]; by = [0, *np.searchsorted(y, (-14, 14)), len(y)-1]
    for i in range(5):
        for j in range(3): a, b, e, f = bx[i], bx[i+1]+1, by[j], by[j+1]+1; Q = np.stack([X, Y, H(X, Y)], -1)[a:b, e:f]; L(f'Terrain_{i}{j}', 'sol').grille(Q, Q[..., :2]/2.4, c[a:b, e:f])


def foule(x, y):
    """Vrai la ou le ble ne tient pas debout : piste, vieux chemin, colline, charrette, borne."""
    b = .22*fbm(np.stack([x, y, 0*x], -1), .9, 2, 12); t = np.clip((y-float(axe(82.)))/(-6.2-float(axe(82.))), 0, 1); return (np.hypot(x-82-3.4*t, y-float(axe(82.))*(1-t)+6.2*t) < 1.25+1.1*t+b) | (np.abs(y-axe(x)) < CREUX+.22+b) | (np.abs(x-CARREFOUR) < 1.25+b) | (np.hypot(x-86, y+6.6) < 3.1+b) | (np.hypot(x-CARREFOUR+2, y-axe(CARREFOUR-2)-1.9) < .7) | (x < BOUCHE+2.2+np.abs(y)*.15) | (H(x, y) > MONTEE+2.4+2.1*lisse(96, 190, x))


def range_ble(L, nom, mat, x, y, q, uv, c):
    """Le ble autour du lit va dans une piece a part, cachee quand Josse se couche."""
    m = np.hypot(x-LIT[0], y-LIT[1]) < AUTOUR if nom[:8] in ('Ble_pres', 'Ble_touf') else np.zeros(len(x), bool)
    for n, k in ((nom, ~m), ('Ble_lit_'+mat.replace(' ', '_'), m)):
        if k.any(): L(n, mat).quads(q[k], uv[k], c[k])


def tiges(L, nom, x, y, larg, epi, g):
    """Un pied de ble : tige en deux pans, epi lourd qui penche. Loin du chemin, un seul pan."""
    k = len(x); z = H(x, y); h = BLE*g.uniform(.72, 1.12, k)*(1+.12*fbm(np.stack([x, y, 0*x], -1), .12, 2, 21)); a = g.normal(-.35, .8, k); d = np.stack([np.cos(a), np.sin(a), 0*a], 1); t = g.uniform(0, np.pi, k); w = np.stack([np.cos(t), np.sin(t), 0*t], 1); e = g.uniform(.25, 1, k)
    B = np.stack([x, y, z-.03], 1); M = B+d*(h*.07)[:, None]+UP*(h*.55)[:, None]; T = B+d*(h*.2*e)[:, None]+UP*(h*.93)[:, None]; E = T+d*(.05+.07*e)[:, None]*(epi > 0)+UP*(.075-.06*e)[:, None]; s = .5+.5*np.sin(np.arange(k)*78.2)
    if epi:
        pli = lambda v: T+d*((.115*e+.02)*v**1.5)[:, None]+UP*((.085-.02*e)*v-.085*e*v**2.2)[:, None]; M1 = B+d*(h*.02)[:, None]+UP*(h*.32)[:, None]; M2 = B+d*(h*.11*e)[:, None]+UP*(h*.72)[:, None]; r = larg*epi
        Q = [(B, M1, larg, larg*.9, 0, .3), (M1, M2, larg*.9, larg*.7, .3, .62), (M2, T, larg*.7, larg*.5, .62, .8), (T, pli(np.full(k, .22)), larg*.5, r, .8, .86), (pli(np.full(k, .22)), pli(np.full(k, .6)), r, r*.85, .86, .9), (pli(np.full(k, .6)), pli(np.ones(k)), r*.85, r*.12, .9, .94)]
    else: Q = [(B, E, larg, larg*.8, 0, 1.)]
    for P0, P1, l0, l1, c0, c1 in Q: q = np.stack([P0-w*l0, P0+w*l0, P1+w*l1, P1-w*l1], 1); c = np.ones((k, 4, 3)); c[:, :, 1] = s[:, None]; c[:, :2, 2] = c0; c[:, 2:, 2] = c1; range_ble(L, nom, 'ble', x, y, q, np.zeros((k, 4, 2)), c)
    return k


def touffes(L, nom, x, y, larg, g):
    """Cartes de ble plantees de biais, pliees une fois en hauteur ; loin du chemin elles font face a la piste."""
    k = len(x); z = H(x, y); h = BLE*1.18*g.uniform(.84, 1.12, k)*(1+.14*fbm(np.stack([x, y, 0*x], -1), .12, 2, 21)); t = g.uniform(0, np.pi, k) if larg < 2 else np.pi/2+g.normal(0, .5, k); w = np.stack([np.cos(t), np.sin(t), 0*t], 1)*(larg*g.uniform(.85, 1.15, k)/2)[:, None]; p = np.stack([-np.sin(t), np.cos(t), 0*t], 1)*(g.normal(-.03, .13, k)*h)[:, None]
    u0 = g.integers(0, 2, k)*.5; miroir = g.random(k) < .5; ua, ub = np.where(miroir, u0+.5, u0), np.where(miroir, u0, u0+.5); s = np.clip(.5+.42*fbm(np.stack([x, y, 0*x], -1), .22, 3, 42)+g.uniform(-.2, .2, k), 0, 1); B = np.stack([x, y, z-.05], 1)
    zg, zd = H(x-w[:, 0], y-w[:, 1])-z, H(x+w[:, 0], y+w[:, 1])-z
    for a, b in ((0., .5), (.5, 1.)):
        P = [B+e*w+UP*(d+h*v)[:, None]+p*v**1.6 for e, d, v in ((-1, zg, a), (1, zd, a), (1, zd, b), (-1, zg, b))]; c = np.ones((k, 4, 3)); c[..., 1] = s[:, None]; c[:, :2, 2] = a; c[:, 2:, 2] = b
        range_ble(L, nom, 'ble touffe', x, y, np.stack(P, 1), np.stack([np.stack([U, np.full(k, v)], -1) for U, v in ((ua, a), (ub, a), (ub, b), (ua, b))], 1), c)
    return k


def lit(L):
    """Le creux ou Josse se couche : tiges ecrasees dessous, epis en volume tout autour, plus fins devant ses yeux."""
    g = np.random.default_rng(431); m = 950; r = AUTOUR*np.sqrt(g.random(m)); a = g.uniform(-np.pi, np.pi, m); x, y = LIT[0]+r*np.cos(a), LIT[1]+r*np.sin(a); ok = (r > .5+.1*np.sin(a*3)) & (np.abs(y-axe(x)) > CREUX+.3); n = 0; oeil = V(*LIT, float(H(*LIT))+.67); P = L('Ble_lit_epis', 'ble epi')
    for X, Y, R_, A in zip(x[ok], y[ok], r[ok], a[ok]):
        q, c = epis.pied(g, V(X, Y, float(H(X, Y))-.03), BLE*g.uniform(.74, 1.08), R_ < 1.5 and abs(A) < 1.2, oeil); P.quads(q, np.zeros((len(q), 4, 2)), c); n += len(q)*2
    print('lit', ok.sum(), 'pieds', n, 'triangles')


def ble(L):
    g = np.random.default_rng(31); n = {}
    def semis(m, x0, x1, l0, l1): x = g.uniform(x0, x1, m); s = g.choice([-1, 1], m); y = axe(x)+s*g.uniform(l0, l1, m); ok = ~foule(x, y); return x[ok], y[ok]
    for b, (x0, x1) in enumerate(((58, 82), (82, 106), (106, 142))): A = (x1-x0)*2; n[b] = tiges(L, f'Ble_pres_{b}', *semis(int(A*3.4*26), x0, x1, .5, 3.9), .0036, 2.2, g)
    # Touffes dessinees : (bande, pieds au m2, largeur, tranches d'est en ouest)
    for nom, (l0, l1), (x0, x1), dens, larg, parts in (('a', (.75, 5.), (59, 146), 5.2, 1., 3), ('b', (5, 15), (57, 156), 3.2, 1.25, 3), ('c', (15, 46), (56, 176), 1.25, 2.1, 2), ('d', (46, 150), (60, 300), .13, 5.5, 1), ('e', (.95, 46), (146, 250), .55, 2.6, 1)):
        for k in range(parts): a, c = x0+(x1-x0)*k/parts, x0+(x1-x0)*(k+1)/parts; n[nom+str(k)] = touffes(L, f'Ble_touffe_{nom}{k}', *semis(int((c-a)*2*(l1-l0)*dens), a, c, l0, l1), larg, g)
    # La butte : touffes plus rares vers le sommet, rien au bord du parement.
    m = 3400; x, y = g.uniform(12, 57, m), g.uniform(-24, 24, m); ok = (g.random(m) < 1.15-.13*(H(x, y)-MONTEE)) & ((x < 55.6) | (np.abs(y) > 7.5)); n['butte'] = touffes(L, 'Ble_touffe_butte', x[ok], y[ok], 1.3, g)
    # Au-dela, une nappe a hauteur d'epis : elle cache le sol et porte les vagues du vent.
    x = np.r_[np.arange(60, 150, 1.6), np.arange(150, 210, 3.5), np.arange(210, 520, 14)]
    for s in (-1, 1):
        y = np.r_[np.arange(17, 50, 1.6), np.arange(50, 120, 5), np.arange(120, 420, 22)]; X, Y = np.meshgrid(x, y, indexing='ij'); Y = axe(np.minimum(X, 150))+s*Y; nappe(L, X, Y, f'Ble_nappe_{s > 0:d}', s < 0)
    x = np.r_[np.arange(142, 210, 2.5), np.arange(210, 520, 14)]; X, Y = np.meshgrid(x, V(-9, -6.5, -4.5, -3, -2, -1.3, -.8, -.4, 0, .4, .8, 1.3, 2, 3, 4.5, 6.5, 9), indexing='ij'); nappe(L, X, Y+axe(np.minimum(X, 150)), 'Ble_nappe_fond', False)
    # Tiges couchees par ceux qui sont passes.
    m = 5200; x = g.uniform(61, 134, m); y = axe(x)+g.normal(0, .5, m); a = g.normal(0, .4, m); l = g.uniform(.3, .8, m); z = H(x, y)+g.uniform(.01, .05, m); d = np.stack([np.cos(a), np.sin(a), 0*a], 1); w = np.stack([-d[:, 1], d[:, 0], 0*a], 1)*.006; B = np.stack([x, y, z], 1); T = B+d*l[:, None]; T[:, 2] = H(T[:, 0], T[:, 1])+g.uniform(.01, .07, m); c = np.ones((m, 4, 3)); c[..., 2] = .45; c[..., 1] = g.random(m)[:, None]; L('Ble_couche', 'ble').quads(np.stack([B-w, B+w, T+w, T-w], 1), np.zeros((m, 4, 2)), c); print('ble', n)


def nappe(L, X, Y, nom, envers):
    p = np.stack([X, Y, 0*X], -1); g = np.random.default_rng(3); Z = H(X, Y)+BLE*(.62+.2*lisse(18, 40, np.abs(Y-axe(np.minimum(X, 150))))+.16*fbm(p, .5, 3, 41)+.12*g.uniform(-1, 1, X.shape)); f = foule(X, Y) | (np.abs(X-CARREFOUR) < 3); Z = np.where(f, H(X, Y)-.2, Z); c = np.stack([1+0*X, np.clip(.5+.5*fbm(p, .18, 3, 42)+g.uniform(-.25, .25, X.shape), 0, 1), .86+.14*g.random(X.shape)], -1); L(nom, 'ble').grille(np.stack([X, Y, Z], -1), np.zeros((*X.shape, 2)), c, envers=envers)


def lointain(L):
    """Haies nues, bosquet de la Souche sous le soleil, arbres isoles."""
    g = np.random.default_rng(44); m = [route.arbre(np.random.default_rng(70+k), h, r) for k, (h, r) in enumerate(((6.4, .2), (7.4, .24), (5.4, .17)))]
    def plante(x, y, e, nom='Arbres_loin'): L(nom, 'ecorce').plus(Piece().plus(m[g.integers(3)]).pose(rot(UP, g.uniform(0, 6.28))*e, (x, y, float(H(x, y))-.3)))
    for x, y, e in ((99, 24, 1.15), (147, -31, 1.3), (118, 52, 1.), (70, -38, 1.2)): plante(x, y, e, 'Arbres')
    for k in range(13): plante(235+g.normal(0, 14), 26+g.normal(0, 9), g.uniform(1.3, 2.1), 'Bosquet')
    for k in range(9): plante(180+g.normal(0, 3), -150+k*23+g.normal(0, 3), g.uniform(.6, 1.1))
    for k in range(5): plante(110+k*24, 118+g.normal(0, 4), g.uniform(.7, 1.1))


def passage(L, R):
    """Tombereau verse avec sa terre noire, et la borne ou la famille laissait un denier."""
    x, y = 86., -6.6; route.charrette(L, x, y, 2.5); p = L('Terre_noire', 'terre noire'); t = np.linspace(0, 1, 31); a = np.linspace(0, 2*np.pi, 73); T, A = np.meshgrid(t, a, indexing='ij'); lob = 1+.34*np.sin(2*A+.7)+.17*np.sin(3*A+2.1)+.1*np.sin(7*A+.4); r = 1.6*T*lob; X = x-1.5+r*np.cos(A)*1.25; Y = y+1.2+r*np.sin(A); q = np.stack([X, Y, 0*X], -1); Z = H(X, Y)-.07+(.5*(1-lisse(.05, .95, T))+.2*np.exp(-((X-x+1.1)**2+(Y-y-.7)**2)/.35)+.13*np.exp(-((X-x+2.4)**2+(Y-y-1.9)**2)/.3))+(.17*fbm(q, 1.5, 3, 51)+.09*(1-np.abs(2*fbm(q, 4.5, 3, 52))))*(1-T**5); p.grille(np.stack([X, Y, Z], -1), np.stack([X, Y], -1)/1.6)
    g = np.random.default_rng(77)
    for _ in range(150): d, w = 2.5*np.sqrt(g.random()), g.uniform(0, 6.28); X, Y = x-1.5+d*np.cos(w)*1.2, y+1.2+d*np.sin(w); m = .035+.13*g.random()**3; L('Mottes', 'terre noire').plus(rocher(g, m, 8).pose(None, (X, Y, float(H(X, Y))+.5*max(0, 1-d/1.7)**1.1+m*.1)))
    g = np.random.default_rng(9); k = 150; u = np.sqrt(g.random(k))*1.45; v = g.uniform(0, 6.28, k); bx, by = x-1.5+u*np.cos(v)*1.15, y+1.2+u*np.sin(v); H0 = globals()['H']; tz = lambda X_, Y_: H0(X_, Y_)-.05+.5*(1-lisse(.05, .95, np.hypot((X_-x+1.5)/1.25, Y_-y-1.2)/1.6)); globals()['H'] = tz; B0 = BLE; globals()['BLE'] = .42; tiges(L, 'Ble_tas', bx, by, .0036, 2.2, g); globals()['BLE'] = B0; globals()['H'] = H0
    b = CARREFOUR-2; c = float(axe(b))+1.9; z = float(H(b, c)); P = Piece(); zs = V(-.3, 0, .14, .5, .86, .95, 1.); r = V(.27, .27, .235, .22, .205, .17, 0.); t = np.linspace(0, 2*np.pi, 28, endpoint=False); e = (np.abs(np.cos(t))**5+np.abs(np.sin(t))**5)**(-1/5); Q = np.stack([r[:, None]*np.cos(t)*e, r[:, None]*np.sin(t)*e*.82, np.broadcast_to(zs[:, None], (7, 28))], -1); Q[..., :2] *= (1+.09*fbm(Q, 3, 3, 6))[..., None]
    L('Borne', 'pierre claire').plus(P.grille(Q, np.stack(np.broadcast_arrays(np.linspace(0, 1.2, 29)[None], zs[:, None]), -1), fv=True, envers=True).pose(rot((1, .4, 0), .06), (b, c, z))); d = L('Dalle_borne', 'pierre claire'); d.bloc((b-.05, c-.5, z+.05), (.46, .34, .09), b=.02, use=.02, s=4, tuile=1.7); R['denier'] = [b-.05, c-.52, z+.115]


def fait(D, sortie):
    L = Lot(); R = {}; galerie(L); bouche(L); relief(L); passage(L, R); ble(L); lit(L); lointain(L); x = np.arange(0, 137.)
    R['axe'] = [[float(u), float(axe(u)), float(SOL_G(u) if u < BOUCHE else H(u, axe(u)))] for u in x]
    R['mains'] = [dict(p=[float(u), float(axe(u))-1.28, float(SOL_G(u))+h], n=[0, 1, 0]) for u, h in ((5.5, 1.22), (13.5, .8), (27, 1.18), (31.9, 1.24), (32.7, .78), (34, 1.3), (34.9, .82), (36.3, 1.22), (49.5, 1.2))]
    L.ecrit(f'{D}/levant.vmsh'); json.dump(R, open(sortie, 'w'))


if __name__ == '__main__': fait(sys.argv[1], sys.argv[2])
