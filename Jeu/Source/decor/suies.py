"""Les Suies : porte des morts, ruelle clouee, place derriere la grande porte, fonderie, Hospice, grand-rue en marches, parvis. Usage : python suies.py dossier partie, puis python suies.py dossier fusion reperes.json (voir suies.sh)"""
import json
import sys
import numpy as np
import abbaye
import auberge
import brume
import cimetiere
import colosse
import faubourgs as fb
import route
from bourg import clous, face, fenetre, maison, nappe, pave, planche, voile
from cimetiere import HMUR, MORTS, PORTE, ogive
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot
from maconnerie import assises, bardeaux, claveaux, ecoincon

V = lambda *a: np.array(a, float)
E, O, N, S = 0., np.pi, np.pi/2, -np.pi/2            # directions de facade
YR = 70.                                             # face nord du rempart
NV, NM, HM, GI = 4, 13, 9/52, .55                    # volees, marches par volee, hauteur, giron
DEP = [101.+23*k for k in range(NV)]                 # pied de chaque volee
LR, FACADE, YPAR = 5., 215., 190.                    # demi-largeur de la rue, facade de la cathedrale, debut du parvis
HALL = (18., 42., 88., 108., 14., 18.6)              # fonderie : x0, x1, y0, y1, egout, faite
TETE = (30., 98.)


def haut(y):
    y = np.asarray(y, float); return sum(np.clip(np.ceil((y-d)/GI), 0, NM)*HM for d in DEP)


def H(x, y): return float(haut(y)) if np.ndim(y) == 0 and np.ndim(x) == 0 else haut(y)+0*np.asarray(x, float)
def axe(y): return 44. if y < 82 else 0.


route.H = H; abbaye.H = H; brume.H = H; fb.H = H; fb.hauteur = H; fb.axe = axe


def sols(L):
    """Fond de terre, dallages, volees de marches usees au milieu."""
    s = L('Fond', 'sol'); C = lambda P: np.stack([np.ones(P.shape[:-1]), 0*P[..., 0], .5+0*P[..., 0]], -1)
    for x0, x1, y0, y1, z in ((-60, 60, 60, 101, -.05), (-60, -5, 101, 190, -.05), (5, 60, 101, 190, -.05), (-60, 60, 189, 340, 8.95)):
        X, Y = np.meshgrid(np.linspace(x0, x1, 25), np.linspace(y0, y1, 25), indexing='ij'); P = np.stack([X, Y, 0*X+z], -1); s.grille(P, P[..., :2]/2.4, C(P))
    abbaye.dallage(L, 'Sol_place_s', -16, 16, 61.2, 85, 0, 11, 1.15); abbaye.dallage(L, 'Sol_place_n', -16, 16, 85, DEP[0]+.05, 0, 12, 1.15)
    abbaye.dallage(L, 'Sol_ruelle_a', 42.4, 45.6, 64.5, 85.4, 0, 13, .62); abbaye.dallage(L, 'Sol_ruelle_b', 16, 42.4, 82.6, 85.4, 0, 14, .62); abbaye.dallage(L, 'Sol_fonderie', HALL[0]-1, HALL[1], HALL[2], HALL[3], .0, 15, 1.3)
    ys = sorted({y for d in DEP for y in (d-.02, d+NM*GI)} | {YPAR}); zs = [float(haut(y+.01))-.2 if y > DEP[0] else -.25 for y in ys]; G = np.array([[[x, y, z if z > 0 else z] for y, z in zip(ys, zs)] for x in (-LR-.6, LR+.6)]); s.grille(G, G[..., :2]/2.4, C(G))
    for k, d in enumerate(DEP):
        g = np.random.default_rng(70+k); m = L(f'Sol_marches_{k}', 'dalle')
        for j in range(NM):
            y, z, x = d+j*GI, float(haut(d))+HM*j, -LR-.2
            while x < LR+.2:
                w = min(g.uniform(.8, 1.5), LR+.2-x); w = LR+.2-x if LR+.2-x-w < .4 else w; u = np.linspace(x+.008, x+w-.008, 4); us = .035*np.exp(-((u+.4)/2.2)**2)+g.uniform(0, .012); zt = z+HM-us; dy = g.normal(0, .012); o = np.ones(4)
                P = np.stack([np.stack([u, o*(y+dy), o*(z-.12)], -1), np.stack([u, o*(y+dy), zt-.035], -1), np.stack([u, y+dy+.012+us*.3, zt-.01], -1), np.stack([u, y+dy+.05+us, zt], -1), np.stack([u, o*(y+GI+.05), zt+us*.4], -1)], 1); v = np.array([0, HM+.08, HM+.11, HM+.15, HM+.15+GI])
                nappe(m, P, np.stack(np.broadcast_arrays(u[:, None], v[None]), -1)/1.6+g.random(2), (0, -.4, 1)); x += w
        y1 = DEP[k+1] if k < NV-1 else YPAR; abbaye.dallage(L, f'Sol_palier_{k}', -LR-.2, LR+.2, d+NM*GI-.02, y1+.04, float(haut(y1-.1)), 20+k, 1.0)
    abbaye.dallage(L, 'Sol_parvis_o', -26, 0, YPAR, FACADE+4, 9., 31, 1.6); abbaye.dallage(L, 'Sol_parvis_e', 0, 26, YPAR, FACADE+4, 9., 32, 1.6)


def revers(L):
    """Rempart vu du dedans, porche de la grande porte et ses vantaux barres, porte des morts."""
    def F(x0, y=YR): return lambda u, z, d: np.stack(np.broadcast_arrays(x0-np.asarray(u, float), y-.012*np.asarray(z, float)+d, z), -1)       # d vers le nord
    p = lambda u: 0*np.asarray(u, float)+HMUR
    for n, a, l, fin in (('Rempart_o', -9.2, 9., True), ('Rempart_oo', -18.2, 40., False), ('Rempart_e', 17.2, 8., True), ('Rempart_ee', 42.2, 25., False), ('Rempart_f', 60., 14.2, False)): fb.pan(L, n, F(a), 0, l, p, 900+int(abs(a)), fin=fin, bandes=(4.5, 9.6) if fin else ())
    b, zn, k = PORTE['b'], PORTE['zn'], PORTE['k']; o = lambda u: ogive(u, b, zn, k); P = F(0, YR+.4); PI = lambda u, z, d: P(u, z, -np.asarray(d, float)); h = 24.; zt = float(o(0.))+.6; f = L('Porche_fond', 'pierre')
    assises(L('Porche', 'pierre'), P, -9.2, 9.2, -.35, h, .72, 1.4, libre=lambda u, z: (np.abs(u) > b+.95) | (z > o(np.clip(u, -b, b))+1.05), s=71, jeu=.05); ecoincon(f, PI, -b, b, zn, zt, .5, k, n=32)
    for a, c, z0, z1 in ((-9.2, -b, -1, zt), (b, 9.2, -1, zt), (-9.2, 9.2, zt, h)): nappe(f, np.stack([P(V(q, q), V(z0, z1), V(-.05, -.05)) for q in (a, c)]), np.array([[[a, z0], [a, z1]], [[c, z0], [c, z1]]])/2.2, (0, 1, 0))
    m = L('Porche_arcs', 'pierre claire'); claveaux(m, PI, -b, b, zn, -.1, .95, .3, k, s=3)
    u = np.linspace(-b, b, 33); prof = np.r_[[[-b, -.3], [-b, 3.], [-b, 6.]], np.c_[u, o(u)], [[b, 6.], [b, 3.], [b, -.3]]]; Y = np.linspace(60.9, YR+.4, 9); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    G = np.stack([np.stack([prof[:, 0], 0*l+y, prof[:, 1]], -1) for y in Y], 1); G = G+(.05*fbm(G, .9, 3, 5))[..., None]*[1, 0, 1]; L('Porche_voute', 'pierre').grille(G, np.stack(np.broadcast_arrays(l[:, None], Y[None]), -1)/2.2, envers=bool(np.cross(G[1, 0]-G[0, 0], G[0, 1]-G[0, 0])[0] < 0))
    for y in (62.4, 65.2, 68.): claveaux(m, lambda u, z, d, y=y: np.stack(np.broadcast_arrays(-np.asarray(u, float), y-np.asarray(d, float), z), -1), -b+.2, b-.2, zn-.12, -.1, .5, .34, k, s=int(y)); [m.bloc((s*(b-.02), y+.05, zn/2), (.5, .55, zn+.2), b=.05, use=.03, s=int(y)+(s > 0), tuile=1.8) for s in (-1, 1)]
    va, fe = L('Porte_vantaux', 'bois'), L('Porte_ferrures', 'fer rouille'); g = np.random.default_rng(6); w = .455; yf = 60.98
    for s in (-1, 1):
        for j in range(14):
            q = s*(.075+w*(j+.5)); t = float(o(min(abs(q)+w*.5, b)))+.1; bas = .36+abs(g.normal(0, .03)); va.bloc((q, yf+g.normal(0, .012), (t+bas)/2), (w-.016, .2, t-bas), b=.02, use=.014, s=j+40*(s > 0), tuile=1.9, fil=2)
        for i, z in enumerate((1.25, 5.1, 8.2, 11.6)):      # traverses et echarpe
            l = float(np.interp(z, o(np.linspace(b, 0, 80)), np.linspace(b, 0, 80))) if z > zn else b; va.bloc((s*(l+.1)/2, yf+.2, z), (l-.25, .2, .5), b=.03, use=.02, s=i, tuile=1.8, fil=0)
            for q in np.arange(.4, l-.2, .455): fe.tourne((0, 0, 0), [(.07, 0), (.055, .04), (0, .06)][::-1], 7, .4); fe.q[-1] = fe.q[-1]@rot([1, 0, 0], -np.pi/2).T+V(s*q, yf+.3, z)
        va.poutre((s*(b-.5), yf+.2, 1.6), (s*.6, yf+.2, 4.8), .4, .16, s=5, haut=(0, 1, 0)); va.poutre((s*(b-.5), yf+.2, 5.5), (s*.6, yf+.2, 7.9), .4, .16, s=6, haut=(0, 1, 0))
    for i, z in enumerate((2.15, 6.55, 9.9)): L('Porte_barres', 'bois').poutre((-b+.02, yf+.62, z), (b-.02, yf+.62, z), .62, .56, arc=-.02, use=.03, s=50+i, n=12, haut=UP); [fe.bloc((s*q, yf+.62, z), (.16, .66, .72), b=.02, use=.01, s=i, tuile=1.) for s in (-1, 1) for q in (1.5, 4.6)]
    j = L('Porte_jour', 'jour'); nappe(j, np.array([[[-b, 60.72, -.1], [-b, 60.72, .7]], [[b, 60.72, -.1], [b, 60.72, .7]]]), np.zeros((2, 2, 2)), (0, 1, 0)); nappe(j, np.array([[[-.3, 60.7, .3], [-.3, 60.7, float(o(.3))]], [[.3, 60.7, .3], [.3, 60.7, float(o(.3))]]]), np.zeros((2, 2, 2)), (0, 1, 0))
    # porte des morts
    x, bm, zm, km = MORTS['x'], MORTS['b'], MORTS['zn'], MORTS['k']; om = lambda u: ogive(u, bm, zm, km); Q = F(x); QI = lambda u, z, d: Q(u, z, -np.asarray(d, float)); assises(L('Morts_mur', 'pierre'), Q, -1.9, 1.9, -.3, HMUR, .5, .9, libre=lambda u, z: (np.abs(u) > bm+.3) | (z > om(np.clip(u, -bm, bm))+.4), s=77, jeu=.04); claveaux(L('Morts_arc', 'pierre claire'), QI, -bm, bm, zm, -.1, .4, .2, km, s=8)
    zt = float(om(0.))+.3; mf = L('Morts_fond', 'pierre'); ecoincon(mf, QI, -bm, bm, zm, zt, .4, km, n=16); nappe(mf, np.stack([Q(V(q, q), V(zt, HMUR), V(-.04, -.04)) for q in (-1.9, 1.9)]), np.array([[[0, 0], [0, 6]], [[2, 0], [2, 6]]], float), (0, 1, 0))
    for s in (-1, 1): nappe(mf, np.stack([Q(V(q, q), V(-1, zt), V(-.04, -.04)) for q in (s*bm, s*1.9)]), np.array([[[0, 0], [0, 2]], [[.3, 0], [.3, 2]]], float), (0, 1, 0))
    u = np.linspace(-bm, bm, 17); prof = np.r_[[[-bm, -.2], [-bm, .9]], np.c_[u, om(u)], [[bm, .9], [bm, -.2]]]; Y = np.linspace(62.2, YR, 7); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; G = np.stack([np.stack([x+prof[:, 0], 0*l+y, prof[:, 1]], -1) for y in Y], 1); G += (.04*fbm(G, 1.3, 3, 9))[..., None]*[1, 0, 1]
    mv = L('Morts_voute', 'pierre'); uv = np.stack(np.broadcast_arrays(l[:, None], Y[None]), -1)/1.8; mv.grille(G, uv, envers=bool(np.cross(G[1, 0]-G[0, 0], G[0, 1]-G[0, 0])[0] < 0))
    v = Piece(); n = 5; lg = 2*bm-.06; OUV = 1.4      # grande ouverte : la file passe, le sabot cale le bout du vantail
    for i in range(n): c = -lg*(i+.5)/n; v.bloc((c, 0, 1.55), (lg/n-.012, .09, 3.0), b=.01, use=.01, s=i, tuile=1.5, fil=2)
    for z in (.5, 1.6, 2.5): v.bloc((-lg/2, .06, z), (lg-.1, .05, .2), b=.01, use=.006, s=int(z*3), tuile=1.5, fil=0)
    L('Morts_vantail', 'bois').plus(v.pose(rot(UP, -OUV), (x+bm-.02, 65.6, .04)))
    L('Morts_sabot', 'bois pale').plus(petit_sabot(.2).pose(rot(UP, .15), (x+bm-.02-lg*np.cos(OUV)-.09, 65.6+lg*np.sin(OUV)-.06, .035)))


def petit_sabot(l=.17):
    """Sabot d'enfant en bois, pointe vers +x : coque pleine a l'avant, creusee du talon au cou-de-pied."""
    p = Piece(); u = np.linspace(0, 1, 19); w = np.linspace(0, 2*np.pi, 25); la = .031*np.sin(np.pi*np.clip(u*.93+.05, 0, 1))**.42*(1-.12*np.sin(np.pi*u*2)); ht = .052+.022*lisse(.25, .55, u)-.052*lisse(.62, 1, u); bas = .012*lisse(.72, 1, u)+.009*np.sin(np.pi*np.clip(u/.6, 0, 1)); G = np.zeros((19, 25, 3))
    for i in range(19):
        c, s = np.cos(w), np.sin(w); z = bas[i]+(ht[i]-bas[i])*(.5+.5*np.sign(s)*np.abs(s)**.7); creux = lisse(.62, .92, s)*lisse(.02, .1, u[i])*(1-lisse(.5, .6, u[i])); G[i] = np.stack([np.full(25, l*(u[i]-.5)), la[i]*np.sign(c)*np.abs(c)**.8, z*(1-creux)+(bas[i]+.014)*creux], -1)
    uv = np.stack(np.broadcast_arrays(u[:, None]*.17, w[None]*.03), -1); p.grille(G, uv, envers=bool(np.cross(G[10, 0]-G[9, 0], G[9, 1]-G[9, 0])[1] < 0)); return p


def interieur(M, w, p, h, g, ouv, sol=0.):
    """Piece au rez-de-chaussee : faces tournees vers le dedans, plancher, solives."""
    t = M('dedans', 'torchis'); e = .3; D = face(rot(UP, np.pi), (0, e, 0))
    voile(t, lambda u, z, d: D(u, z, d), -w/2+e, w/2-e, sol-.1, h, 0., [(-b, -a, c, d) for a, b, c, d in ouv], .7, 2.1, .02, 3); Rv = face(np.eye(3), (0, p-e, 0)); voile(t, lambda u, z, d: Rv(u, z, d), -w/2+e, w/2-e, sol-.1, h, 0., (), .7, 2.1, .03, 4)
    for sg in (-1, 1): Fs = face(rot(UP, -sg*np.pi/2), (sg*(w/2-e), p/2, 0)); voile(t, Fs, -p/2+e, p/2-e, sol-.1, h, 0., (), .7, 2.1, .03, 5+sg)
    for a, b, c, d in ouv:
        for q in (a, b): nappe(t, np.array([[[q, -.02, c], [q, -.02, d]], [[q, e+.02, c], [q, e+.02, d]]]), np.array([[[0, 0], [0, 1]], [[.2, 0], [.2, 1]]]), ((1 if q == a else -1), 0, 0))
        nappe(t, np.array([[[a, -.02, d], [a, e+.02, d]], [[b, -.02, d], [b, e+.02, d]]]), np.zeros((2, 2, 2)), (0, 0, -1))
    pl = M('Plancher', 'bois'); n = int((w-2*e)/.24)
    for k in range(n): pave(pl, (-w/2+e+(w-2*e)*(k+.5)/n, p/2, sol+.0), ((w-2*e)/n-.012, p-.3, .06+g.uniform(0, .008)), fil=1, s=k)
    nappe(M('dessous', 'bois'), np.array([[[-w/2, 0, h], [-w/2, p, h]], [[w/2, 0, h], [w/2, p, h]]]), np.array([[[0, 0], [0, p]], [[w, 0], [w, p]]])/1.5, -UP)
    for y in np.arange(.7, p-.3, .75): M('solives', 'bois').poutre((-w/2+e, y, h-.1), (w/2-e, y, h-.1), .17, .2, use=.01, n=4, s=int(y*9))


def ouverte(ouv, h=2.93, mur='pierre'):
    """Rez-de-chaussee ou l'on entre : facade percee et piece."""
    def f(M, w, p, T, Tf, g):
        T = ouv or T; P0 = face(np.eye(3), (0, 0, 0)); Q = lambda u, z, d: P0(u, z, -np.asarray(d, float)); tr = T+Tf; libre = lambda u, z: np.all([(u < a-.1) | (u > b+.1) | (z < c-.1) | (z > d+.1) for a, b, c, d in tr], 0); assises(M('pierre', mur), Q, -w/2, w/2, -1.2, 2.85, .4, .72, libre=libre, s=9, jeu=.03, tuile=1.7); voile(M('fond', 'pierre'), P0, -w/2, w/2, -1.2, 2.95, .04, tr, .9, 2., 0., 4); interieur(M, w, p, h, g, T)
    return f


def ruelle(L, R):
    """Deux coudes de maisons condamnees ; une seule reste ouverte, celle du voisin."""
    Q = R.setdefault('portes', []); K = dict(fen=(0, 1, 2, 3), etats=('clouee', 'close', 'clouee', 'nue')); C, D, X = ('clouee', None), ('declouee', None), ('close', None)
    def m(*a, **k): r = maison(L, *a, **{**K, **k}); r['etat'] in ('clouee', 'declouee') and Q.append(r); return r
    m('Ra1', 42.4, 72.7, 0, E, 4.9, 6, 2, 301, prt=C, pain=True); m('Ra1', 42.4, 77.9, 0, E, 5.2, 6, 2, 302, prt=C, jet=.4); m('Ra2', 45.6, 72.9, 0, O, 5.2, 6, 2, 303, prt=C, rdc='pierre'); m('Ra2', 45.6, 78.2, 0, O, 5., 6, 3, 304, prt=D, jet=.28); m('Ra2', 45.6, 83.4, 0, O, 5.2, 5, 2, 305, prt=X)
    R['coude'] = m('Rb1', 43.4, 85.4, 0, S, 5.4, 5, 2, 306, prt=('clouee', -1.4), rdc='pierre', fen=())
    m('Rb1', 38.2, 85.4, 0, S, 4.9, 2.55, 2, 307, prt=C, pain=True, sens='goutte'); m('Rb2', 33.2, 85.4, 0, S, 5., 2.55, 2, 308, prt=D, sens='goutte', pain=True); m('Rb2', 28.1, 85.4, 0, S, 5.1, 2.55, 1, 309, prt=C, sens='goutte'); m('Rb3', 23., 85.4, 0, S, 5., 2.55, 2, 310, prt=C, sens='goutte', pain=True); m('Rb3', 18.3, 85.4, 0, S, 4.3, 2.55, 2, 311, prt=X, sens='goutte', flancs=(1, 0))
    m('Rc1', 36.9, 82.6, 0, N, 5.6, 7, 2, 312, prt=C, rdc='pierre'); R['chambre'] = m('Rc2', 26.2, 82.6, 0, N, 5.2, 7, 2, 314, prt=C, rdc='pierre')
    R['voisin'] = m('Rc2', 31.5, 82.6, 0, N, 5.2, 7, 2, 313, prt=('creuse', .9), fen=(0,), etats=('close',), creuse=ouverte(None)); m('Rc3', 20.8, 82.6, 0, N, 5.4, 7, 2, 315, prt=D, flancs=(1, 0))
    # brique descellee dans le mur mitoyen, cote chambre clouee
    r = R['voisin']; W = r['monde']; b = L('Voisin_mur', 'pierre'); g = np.random.default_rng(4); Rm = r['R']; sg = 1.; u = 5.2/2-.3
    for i in range(5):
        for j in range(7):
            y, z = 2.1+(j+.5*(i % 2))*.34, .8+i*.2
            if i == 2 and j == 3: R['brique'] = [*map(float, W(sg*(u-.05), y, z))]; nappe(L('Voisin_noir', 'charbon'), np.array([[W(u-.02, y-.16, z-.09), W(u-.02, y-.16, z+.09)], [W(u-.02, y+.16, z-.09), W(u-.02, y+.16, z+.09)]]), np.zeros((2, 2, 2)), -Rm[:, 0]); b.bloc(W(u-.5, y+.2, .1), (.32, .17, .14), Rm@rot(UP, .5), b=.02, use=.02, s=3, tuile=1.); continue
            fond = .075*np.clip((np.hypot(y-2.1-3*.34, (z-1.2)*1.6)-.45)/.6, 0, 1)      # la maconnerie s'enfonce sous l'enduit vers les bords
            b.bloc(W(u-.045+fond, y, z), (.12, .32+g.normal(0, .006), .18), Rm, b=.015, use=.014, s=i*9+j, tuile=1.)
    auberge.table(L, tuple(W(-.9, 4.6, .03)), r['a']+.4, 1.6, s=3); auberge.banc(L, tuple(W(-.6, 3.7, .03)), r['a']+.5, 1.2, s=4); abbaye.paillasse(L, *W(-1.5, 6., .06), r['a']+np.pi/2, 5); auberge.vaisselle(L, tuple(W(-.7, 4.7, .82)), 'cruche', 3)
    return Q


def place(L, R):
    C, D, X = ('clouee', None), ('declouee', None), ('close', None); Q = R.setdefault('portes', [])
    def m(*a, **k): r = maison(L, *a, **k); r['etat'] in ('clouee', 'declouee') and Q.append(r); return r
    m('Pe', 16., 77., 0, O, 5.6, 7, 3, 401, prt=C, rdc='pierre', flancs=(0, 1), fen=(0, 3)); m('Pe', 12.9, 70.6, 0, N, 5.6, .5, 2, 402, prt=('aucune', None), detail=False, chem=False, sens='goutte')
    m('Po1', -16., 74.6, 0, E, 5.6, 7, 2, 403, prt=D, fen=(0, 3)); m('Po1', -16., 80., 0, E, 5., 7, 3, 404, prt=C, rdc='pierre', jet=.42)
    R['hospice'] = m('Hosp', -16., 87.6, 0, E, 9.4, 8, 2, 405, prt=('creuse', 0.), fen=(0, 6), etats=('close', 'nue'), jet=.3, creuse=ouverte([(-.95, .95, -.1, 2.5)]), rdc='pierre'); m('Po2', -16., 95.6, 0, E, 6., 7, 2, 406, prt=C, fen=(0, 3))
    m('Pn', -13., 100.6, 0, S, 5.8, 7, 2, 407, prt=C, fen=(0, 3), rdc='pierre'); m('Pn', 13., 100.6, 0, S, 5., 7, 2, 408, prt=D, fen=(0, 3))
    fontaine(L, R); lucerne(L, R); hospice(L, R)


def fontaine(L, R, c=(-4.6, 81.6)):
    x, y = c; m = L('Fontaine', 'pierre'); a = np.linspace(0, 2*np.pi, 9)[:-1]+np.pi/8
    for k in range(8):
        for j, (h, z) in enumerate(((.42, .0), (.36, .42))): t = a[k]+np.pi/8; m.bloc((x+1.62*np.cos(t), y+1.62*np.sin(t), z+h/2), (.36, 1.36, h-.012), rot(UP, t), b=.03, use=.025, s=k*3+j, tuile=1.4)
    m.tourne((x, y, 0), [(1.55, .05), (0, .07)], 16, 1.4); m.tourne((x, y, 0), [(.42, 0), (.44, .3), (.3, .42), (.24, .5), (.22, 1.5), (.32, 1.62), (.34, 1.78), (.2, 1.86), (0, 1.86)], 12, 1.4)
    for k in range(4):          # quatre portes sculptees, un tuyau sec sous chacune
        t = k*np.pi/2; Rt = rot(UP, t); L('Fontaine_portes', 'pierre claire').plus(Piece().bloc((.27, 0, 2.3), (.3, .5, .86), b=.05, use=.015, s=k, tuile=1.2).bloc((.41, 0, 2.27), (.06, .3, .62), b=.02, s=k+4, tuile=1.2).pose(Rt, (x, y, 0))); L('Fontaine_fer', 'fer rouille').balaye(np.array([[.2, 0, 1.3], [.45, 0, 1.32], [.6, 0, 1.22]])@Rt.T+V(x, y, 0), fb.rond(.035, 7), tuile=.5)
    m.bloc((x, y, 2.86), (.72, .72, .2), b=.05, use=.02, s=9, tuile=1.3); L('Fontaine_pierre', 'pierre claire').bloc((x+.65, y-.36, .24), (.62, .86, .09), rot(UP, -.5)@rot([0, 1, 0], .5), b=.02, use=.01, s=4, tuile=1.2); R['fontaine'] = [x+.67, y-.37, .28]
    g = np.random.default_rng(7)
    for k in range(26): t = g.uniform(0, 6.28); r = g.uniform(.55, 1.4); q = rocher(g, g.uniform(.03, .09), 4); L('Fontaine_debris', 'charbon').plus(q.pose(T=(x+r*np.cos(t), y+r*np.sin(t), .1)))


def lucerne(L, R, c=(-9.4, 95.2)):
    """Lampadaire de la cite, eteint, cage a serrure, et la loge de l'allumeur a son pied."""
    x, y = c; m, f = L('Lucerne', 'pierre'), L('Lucerne_fer', 'fer rouille'); m.tourne((x, y, 0), [(.85, 0), (.85, .3), (.66, .36), (.6, .8), (.38, 1.), (.3, 1.3), (.25, 4.6), (.36, 4.8), (.52, 5.), (.52, 5.12), (0, 5.12)], 8, 1.6)
    for k in range(8): t = k*np.pi/4; u = np.linspace(0, 1, 7); rr = .46+.16*np.sin(u*np.pi)-.34*u**4; f.balaye(np.stack([x+rr*np.cos(t), y+rr*np.sin(t), 5.12+1.75*u], 1), fb.rond(.022, 5), tuile=.5)
    for z, r in ((5.2, .5), (5.95, .64), (6.6, .5)): t = np.linspace(0, 2*np.pi, 17); f.balaye(np.stack([x+r*np.cos(t), y+r*np.sin(t), 0*t+z], 1), [(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], bouts=False, tuile=.5)
    f.tourne((x, y, 6.8), [(.44, 0), (.4, .08), (.16, .3), (.06, .75), (0, .9)], 8, .8); f.bloc((x+.6, y-.2, 5.7), (.1, .2, .26), rot(UP, -.3), b=.02, tuile=.5); L('Lucerne_verre', 'charbon').tourne((x, y, 5.14), [(.18, 0), (.26, .25), (.2, .55), (.05, .7), (0, .7)], 9, .6)
    b, w, p, h = L('Loge', 'bois'), 2.2, 2., 2.25; X, Y = x-1.6, y-1.1; P = lambda u, z, d: np.stack(np.broadcast_arrays(X+u, Y+d, z), -1)          # loge ouverte au sud
    for u in (-w/2, w/2):
        for q in (0, p): b.poutre((X+u, Y+q, -.05), (X+u, Y+q, h+(.35 if q else 0)), .13, .13, use=.01, s=int(q*5))
    g = np.random.default_rng(3)
    for k in range(9): u = -w/2+w*(k+.5)/9; pave(b, (X+u, Y+p, h/2+.1), (w/9-.014, .035, h+.3+g.normal(0, .02)), s=k)
    for sg in (-1, 1):
        for k in range(8): q = p*(k+.5)/8; pave(b, (X+sg*w/2, Y+q, h/2+.05), (.035, p/8-.014, h+.1+g.normal(0, .02)), s=k+20)
    q = np.array([(-w/2-.2, -.35, h-.02), (w/2+.2, -.35, h-.02), (w/2+.2, p+.2, h+.42), (-w/2-.2, p+.2, h+.42)])+V(X, Y, 0); bardeaux(L('Loge_toit', 'bardeau'), *q, pas=.3, large=.24, s=5); no = V(0, -.17, 1); nappe(b, np.stack([[q[0], q[3]], [q[1], q[2]]])-no*.03, np.array([[[0, 0], [0, 2]], [[2, 0], [2, 2]]], float), -no)
    pave(b, (X+.45, Y+p-.3, .82), (1.1, .5, .05), fil=0); b.poutre((X-.05, Y+p-.12, 0), (X-.05, Y+p-.12, .8), .08, .08, n=2); b.poutre((X+.95, Y+p-.12, 0), (X+.95, Y+p-.12, .8), .08, .08, n=2); auberge.banc(L, (X-.55, Y+1.15, 0), np.pi/2, 1.2, s=6); R['loge'] = [X+.4, Y+p-.3, .85]
    for k in range(3): b.poutre((X+w/2+.1+.07*k, Y+.5+.2*k, 0), (X+w/2+.02, Y+.75+.2*k, 3.1), .05, .05, n=3, s=k)


def hospice(L, R):
    r = R['hospice']; W = lambda *q: V(*r['monde'](*q)); a = r['a']; auberge.table(L, tuple(W(-1.9, 2.2, .03)), a+np.pi/2, 2.2, s=11); R['registre'] = [*map(float, W(-1.9, 2.2, .82))]; auberge.chandelle(L, tuple(W(-1.65, 1.5, .82)), .07, .022, 3); auberge.banc(L, tuple(W(-2.9, 2.2, .03)), a+np.pi/2, 1.8, s=12)
    for k in range(5): abbaye.paillasse(L, *W(-3.4+1.55*k, 6.3, .06), a+np.pi, 20+k)
    for k in range(3): abbaye.paillasse(L, *W(3.6, 1.6+1.5*k, .06), a+np.pi/2, 30+k)
    v = Piece()
    for s in (-1, 1):
        u = Piece()
        for k in range(4): u.bloc(((k+.5)*.235, 0, 1.25), (.225, .055, 2.45), b=.008, use=.006, s=k, tuile=1.4, fil=2)
        for z in (.4, 1.3, 2.1): u.bloc((.47, .04, z), (.9, .03, .14), b=.006, s=9, tuile=1.4, fil=0)
        L('Hospice_vantaux', 'bois').plus(u.pose(rot(UP, 1.75) if s < 0 else rot(UP, np.pi-1.75)).pose(r['R'], W(s*.95, .3, .03)))
    f = L('Hospice_pince', 'fer rouille'); f.balaye([W(1.55, .38, .04), W(1.5, .36, .6), W(1.42, .34, 1.15), W(1.36, .42, 1.24)], fb.rond(.016, 6), tuile=.4); R['pince'] = [*map(float, W(1.5, .36, .7))]


def fonderie(L, R):
    """Halle a trois travees, pont roulant, fosse de coulee, machine ouverte."""
    x0, x1, y0, y1, h, f = HALL; w = y1-y0; yc = (y0+y1)/2; D = (95.9-2.2, 95.9+2.2)       # porte sur la place, a l'ouest
    Pq = lambda u, z, d: np.stack(np.broadcast_arrays(x0-1+np.asarray(d, float), yc-np.asarray(u, float), z), -1); lim = lambda u: h+(f-h)*(1-np.abs(u)/(w/2)); dt = (yc-D[1], yc-D[0], -.1, 6.4); ve = [(yc-104.6, yc-102.6, 5., 9.5), (yc-91.4, yc-89.4, 5., 9.5), (-1.6, 1.6, 10.6, 14.2)]; tr = [dt]+ve
    libre = lambda u, z: np.all([(u < a-.15) | (u > b+.15) | (z < c-.1) | (z > d+.3) for a, b, c, d in tr], 0) & (z < lim(u)-.2); m = L('Halle_facade', 'pierre'); assises(m, lambda u, z, d: Pq(u, z, -np.asarray(d, float)), -w/2, w/2, -.4, f, .56, 1.05, libre=libre, s=21, jeu=.05, tuile=2.); voile(L('Halle_fond', 'pierre'), Pq, -w/2, w/2, -.5, f, .05, tr, .9, 2.2, .0, 5, lim)
    I = lambda u, z, d: np.stack(np.broadcast_arrays(x0-.25-np.asarray(d, float), yc+np.asarray(u, float), z), -1); voile(L('Halle_dedans_o', 'pierre'), I, -w/2, w/2, -.2, f, 0., [(-b, -a, c, d) for a, b, c, d in tr], .8, 2.2, .05, 6, lim)
    jb = L('Halle_jambages', 'pierre claire')
    for a, b, c, d in tr:
        for q in (a, b): nappe(jb, np.stack([Pq(V(q, q), V(c, d), V(e, e)) for e in (-.06, .8)]), np.array([[[0, c], [0, d]], [[.8, c], [.8, d]]])/1.8, (0, 1 if q == b else -1, 0)); [jb.bloc(Pq(V(q+(.16 if q == b else -.16)), V(z), V(-.02))[0], (.4, .42, .78), b=.04, use=.03, s=int(z*7+q), tuile=1.6) for z in np.arange(max(c, 0)+.4, d, .8)]
        nappe(jb, np.stack([Pq(V(a, b), V(d, d), V(e, e)) for e in (-.06, .8)]), np.zeros((2, 2, 2)), -UP); jb.bloc(Pq(V((a+b)/2), V(d+.3), V(.0))[0], (.46, b-a+1.3, .62), b=.05, use=.03, s=5, tuile=1.8)
        if c > 1: [L('Halle_grilles', 'fer rouille').balaye([Pq(V(q), V(c), V(.3))[0], Pq(V(q), V(d), V(.3))[0]], fb.rond(.035, 5), tuile=.6) for q in np.linspace(a+.25, b-.25, 6)]
    # murs interieurs, piles et arcs aveugles
    for k, (P, l) in enumerate(((lambda u, z, d: np.stack(np.broadcast_arrays(x0+np.asarray(u, float), y0+.2-np.asarray(d, float), z), -1)*V(1, 1, 1), x1-x0), (lambda u, z, d: np.stack(np.broadcast_arrays(x1-np.asarray(u, float), y1-.2+np.asarray(d, float), z), -1), x1-x0))):
        PP = (lambda u, z, d, P=P: P(x1-x0-np.asarray(u, float), z, d)); voile(L(f'Halle_dedans_{"sn"[k]}', 'pierre'), PP, 0, l, -.2, h+.3, 0., (), 1.2, 2.2, .06, 8+k)
    voile(L('Halle_dedans_e', 'pierre'), lambda u, z, d: np.stack(np.broadcast_arrays(x1-.2+np.asarray(d, float), yc-np.asarray(u, float), z), -1), -w/2, w/2, -.2, f, 0., (), 1.2, 2.2, .06, 12, lim)
    for x in (x0+.4, 24., 30., 36., x1-.5):
        for s, y in ((1, y0+.55), (-1, y1-.55)):
            z = 0.
            while z < h-.3: L('Halle_piles', 'pierre').bloc((x+.01*np.sin(z*9), y, z+.35), (.95, .8, .68), b=.05, use=.03, s=int(x*3+z*5), tuile=1.8); z += .7
        abbaye.ferme(L, 'Halle_fermes', (x, y0+.2, h), (x, y1-.2, h), f-.2, int(x))
    for s in (-1, 1):
        e = yc+s*(w/2+.5); q = [(x0-1.4, e, h-.25), (x1+.4, e, h-.25), (x1+.4, yc, f), (x0-1.4, yc, f)]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]; tq = lambda u, v, s=s: fbm(V(u*4+s*3, v*2.2, 1.)[None], 1., 3, 8)[0] > .3
        bardeaux(L('Halle_toit', 'bardeau'), *q, pas=.62, large=.6, s=30+s, trou=tq); A = [V(*c) for c in q]; no = np.cross(A[1]-A[0], A[3]-A[0]); no /= np.linalg.norm(no); U, W = np.linspace(0, 1, 25), np.linspace(0, 1, 11); uu, vv = np.meshgrid(U, W, indexing='ij'); G = (A[0]+(A[1]-A[0])*uu[..., None])*(1-vv[..., None])+(A[3]+(A[2]-A[3])*uu[..., None])*vv[..., None]; mk = np.array([[not tq((U[i]+U[i+1])/2, (W[j]+W[j+1])/2) for j in range(10)] for i in range(24)]); nappe(L('Halle_voliges', 'bois'), G-no*.05, np.stack([uu*16, vv*7], -1), -no, mk)
    for x, y, r, hh in ((38., 104.5, 1.7, 32.), (24., 105.4, 1.25, 27.)): L('Halle_cheminees', 'pierre').tourne((x, y, 0), [(r*1.35, 8), (r*1.3, h+2), (r*1.05, h+3), (r*.82, hh-1.6), (r*.95, hh-1.2), (r, hh-.4), (r*.8, hh), (r*.6, hh), (r*.5, hh-3)], 16, 2.4)
    # pont roulant
    fe = L('Pont', 'fer rouille')
    for y in (y0+1.15, y1-1.15): fe.bloc((30., y, 13.1), (x1-x0-.6, .34, .5), b=.03, use=.01, s=3, tuile=2.); [fe.poutre((x, y, 13.), (x, y+(-.5 if y < yc else .5), 12.), .2, .2, n=2) for x in (24., 30., 36.)]
    for dx in (-.55, .55): fe.bloc((30.+dx, yc, 13.5), (.3, w-2.1, .62), b=.03, use=.01, s=4, tuile=2.)
    # fosse de coulee
    x, y = TETE; g = np.random.default_rng(12); a = np.linspace(0, 2*np.pi, 19)[:-1]
    for t in a: L('Fosse', 'pierre').bloc((x+2.95*np.cos(t), y+2.95*np.sin(t), .26), (.62, 1.0, .62), rot(UP, t), b=.05, use=.035, s=int(t*9), tuile=1.5)
    L('Fosse_parois', 'pierre').tourne((x, y, 0), [(2.7, .5), (2.62, -.4)], 26, 1.6); L('Fosse_coulee', 'braise').tourne((x, y, 0), [(2.7, .1), (1.4, .13), (0, .12)], 26, 1.)
    # rigole seche, lingotieres, enclumes, chariot
    for k in range(6): L('Lingotieres', 'fer rouille').bloc((23.4+.95*k, 104.4+.1*np.sin(k*3), .22), (.7, 1.5, .44), rot(UP, .04*np.sin(k*7)), b=.05, use=.02, s=k, tuile=1.2)
    machine(L, R); g = np.random.default_rng(9)
    for k in range(4): xx = 20.6+.85*k; L('Crochets', 'fer rouille').balaye([(xx, y0+.22, 1.86), (xx, y0+.42, 1.84), (xx, y0+.46, 1.93)], fb.rond(.014, 5), tuile=.3)
    R['chanson'] = [21.9, y0+.21, 2.45]; R['tabliers'] = [[20.6+.85*k, y0+.34, 1.84] for k in range(4)]
    for k in range(3): t = np.linspace(-1, 1, 6); G = np.stack([np.stack([20.6+.85*k+u*(.3+.05*np.cos(v*2)), y0+.33+.05*np.sin(u*5+k)*(1-v/1.2)+.03*g.normal(), 1.84-v], -1) for u in np.linspace(-1, 1, 7) for v in np.linspace(0, 1.15, 7)]).reshape(7, 7, 3); nappe(L('Tabliers', 'cuir'), G, G[..., [0, 2]]/.8, (0, 1, 0)); nappe(L('Tabliers', 'cuir'), G-V(0, .012, 0), G[..., [0, 2]]/.8, (0, -1, 0))


def machine(L, R, x=37.4, y=92.6):
    """Banc d'assemblage : bati de fer, train de roues, une piece manquante."""
    la, fe = L('Machine_roues', 'laiton vieux'), L('Machine_bati', 'fer rouille'); fx = rot([1, 0, 0], np.pi/2)
    for dx in (-2.4, 2.4): fe.bloc((x+dx, y, 1.5), (.34, 1.5, 3.), b=.04, use=.015, s=3, tuile=1.4); fe.bloc((x+dx, y, .12), (.9, 2., .24), b=.03, use=.015, s=4, tuile=1.4)
    for z in (.5, 2.95): fe.bloc((x, y-.45, z), (5.1, .24, .3), b=.03, use=.01, s=5, tuile=1.4); fe.bloc((x, y+.45, z), (5.1, .24, .3), b=.03, use=.01, s=6, tuile=1.4)
    colosse.roue_dentee(la, (x-1.1, y+.16, 1.75), fx, 1.3, 40, .2, 6, (3, 4)); colosse.roue_dentee(la, (x+.98, y+.16, 1.4), fx@rot(UP, .06), .8, 24, .22, 5); colosse.roue_dentee(fe, (x+.6, y-.12, 2.5), fx, .52, 16, .2, 0, (), .5); colosse.roue_dentee(la, (x-1.9, y-.18, .95), fx, .62, 20, .18, 4)
    for dx, z in ((-1.1, 1.75), (.98, 1.4), (.6, 2.5), (-1.9, .95)): fe.balaye([(x+dx, y-.7, z), (x+dx, y+.75, z)], fb.rond(.09, 9), tuile=.6)
    R['calcidor'] = [x+.03, y+.3, 1.32]


def grandrue(L, R, cotes=(-1, 1)):
    """Deux rangs de facades sur les volees ; les toits s'ouvrent par endroits sur le feu."""
    Q = R.setdefault('portes', []); R['rue'] = []
    for sg, a in ((-1, E), (1, O)):
        g = np.random.default_rng(77+sg)
        if sg not in cotes: continue
        y, k = 100.4, 0
        while y < YPAR-2.5:
            w = float(g.uniform(4.6, 5.9)); w = YPAR-y if YPAR-y-w < 3. else w; yc = y+w/2; z = float(haut(yc)); et = int(g.choice([2, 2, 3, 3])); et = (1, 2)[k] if k < 2 else et; pr = str(g.choice(['clouee', 'clouee', 'close', 'declouee', 'vide'])); br = float(g.choice([0, 0, .35, .6])) if k > 3 else 0.
            fl = ((1, 0) if sg < 0 else (0, 1)) if k == 0 else (0, 0); r = maison(L, f'G{"oe"[sg > 0]}{k//3}', sg*(LR+.05+.25*g.random()), yc, z, a, w-.06, 6.2, et, 500+k+(40 if sg > 0 else 0), jet=float(g.uniform(.24, .42)), sens='pignon' if g.random() < .72 else 'goutte', rdc=str(g.choice(['pierre', 'bois', 'bois'])), prt=(pr, None), fen=(0, 1, 2, 3), flancs=fl, brule=br, base=-3., pente=float(g.uniform(1.15, 1.6)), pain=g.random() < .3); R['rue'].append(dict(nez=[*map(float, r['nez'])], cote=sg, y=yc, zf=float(z+r['zf']), brule=br)); r['etat'] in ('clouee', 'declouee') and Q.append(r)
            if sg > 0 and yc > 152 and 'sabot' not in R and r['fen']: R['sabot'] = [*map(float, r['fen'][0])]; R['sabot_n'] = [float(np.cos(a)), float(np.sin(a)), 0.]
            y += w; k += 1


def parvis(L, R):
    for k, (x, y, a, w) in enumerate(((-26, 196, E, 7), (-26, 203.5, E, 7.5), (26, 196.5, O, 7.5), (26, 204, O, 7))): maison(L, f'V{k//2}', x, y, 9., a, w, 7, 3, 700+k, prt=('vide', None), brule=.5, detail=False)
    for k, (x, a) in enumerate(((-13.5, S), (13.5, S), (-20., S), (20., S))): maison(L, 'V2', x, 190.4, 9., N, 6.4, 6., 2+k % 2, 720+k, prt=('close', None), brule=.45, detail=False, base=-6)


def encombre(L):
    """Ce que les gens ont laisse : charrette a morts, planches, tonneaux, gravats au pied des murs."""
    g = np.random.default_rng(33); m, f = L('Tonneaux', 'bois'), L('Tonneaux_fer', 'fer rouille')
    for x, y, r in ((14.6, 80.6, 0), (14.9, 81.4, 0), (-14.6, 77.4, 0), (41.6, 85., 0), (-4.2, 118., 0), (4.3, 141., 0), (4.1, 142., 0), (-4.3, 165., 0)): auberge.tonneau(m, f, (x, y, H(x, y)), s=int(x*3))
    n = 0
    while n < 130:
        k = g.integers(4); x, y = [(g.choice([-1, 1])*g.uniform(3.9, 4.9), g.uniform(101, 214)), (g.uniform(-15.5, 15.5), g.choice([71., 99.6])+g.normal(0, .5)), (g.uniform(17, 45), g.choice([82.9, 85.1])+g.normal(0, .1)), (g.uniform(-24, 24), g.uniform(192, 213))][k]
        if k == 3 and abs(x) < 4: continue
        L(f'Gravats_{min(int(y//40), 5)}', 'gravats').plus(rocher(g, g.uniform(.04, .2), 4).pose(T=(x, y, H(x, y)+.03))); n += 1
    for k in range(22): x, y = g.choice([-1, 1])*g.uniform(3.2, 4.6), g.uniform(104, 186); t = g.uniform(0, 3); d = V(np.cos(t), np.sin(t), 0)*g.uniform(.5, 1.1); z = max(H(x, y-abs(d[1])), H(x, y+abs(d[1]))); L('Planches_sol', 'bois brule').poutre(V(x, y, z+.05)-d, V(x, y, z+.12)+d, .18, .05, use=.01, n=3, s=k)


PARTIES = dict(sols=lambda L, R: (sols(L), revers(L), encombre(L)), ruelle=ruelle, place=place, fonderie=fonderie, rue_o=lambda L, R: grandrue(L, R, (-1,)), rue_e=lambda L, R: grandrue(L, R, (1,)), parvis=parvis)


def fusion(D, sortie):
    """Reunit les reperes des parties."""
    R = dict(portes=[], rue=[])
    for n in PARTIES:
        for k, v in json.load(open(f'{D}/r_{n}.json')).items(): R[k] = R[k]+v if k in ('portes', 'rue') else v
    pts = [(44, 66.6), (44, 84), (15, 84), (0, 92), (0, 214)]; A = []
    for (a, b), (c, d) in zip(pts, pts[1:]): n = int(np.hypot(c-a, d-b)); A += [(a+(c-a)*i/n, b+(d-b)*i/n) for i in range(n)]
    R['file'] = [(44., 62.6+i, 0.) for i in range(4)]+[(float(x), float(y), H(x, y)) for x, y in A]
    R['axe'] = [(float(x), float(y), H(x, y)) for x, y in A]; R['murs'] = [dict(a=[*map(float, a), H(*a)], b=[*map(float, b), H(*b)], h=2.2) for a, b in (((42.6, 65.7), (45.4, 65.7)), ((-26, 190), (-26, 214)), ((26, 190), (26, 214)))]; json.dump(R, open(sortie, 'w'))


if __name__ == '__main__':
    D, n = sys.argv[1:3]
    if n == 'fusion': fusion(D, sys.argv[3]); sys.exit()
    L = Lot(); R = {}; PARTIES[n](L, R); R['portes'] = [dict(p=[*map(float, r['porte'])], a=float(r['a']), etat=r['etat']) for r in R.get('portes', [])]
    for k in ('hospice', 'voisin', 'chambre', 'coude'):
        if k in R: r = R[k]; R[k] = dict(p=[*map(float, r['porte'])], a=float(r['a']))
    L.ecrit(f'{D}/s_{n}.vmsh'); json.dump(R, open(f'{D}/r_{n}.json', 'w')); t = {}
    for (q, m), p in L.o.items(): t[q.split('_')[0]] = t.get(q.split('_')[0], 0)+p.tris()
    print(n, 'triangles', sum(t.values()), 'objets', len(L.o), ', '.join(f'{k} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:12]))
