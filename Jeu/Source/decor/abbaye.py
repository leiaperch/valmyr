"""L'Abbaye d'Ilvena : cloitre traverse par la route, eglise a l'est, refectoire et scriptorium a l'ouest. Usage : python abbaye.py dossier_sortie reperes.json"""
import json
import sys
import numpy as np
import terrain
from forme import Lot, Piece, UP, bruit, fbm, lisse, mur, rocher, rot
from maconnerie import arc, assises, bardeaux, claveaux, ecoincon, fleche

V = lambda *a: np.array(a, float)
rng = np.random.default_rng(388)
SOL, CHOEUR = .14, .30
XG, XE, YE, XF = 6., 9.9, 5.6, 33.           # arcade, facade de l'eglise, demi-largeur de la nef, chevet
WX0, WX1, WY = -19.4, -9.9, 16.              # aile ouest
CLOISONS = (-8.6, 4.2, 10.)                  # cuisine | refectoire | ecole | scriptorium
PORTES_O = (-11.6, -2.2, 7., 13.)
YP, HM = 26., 3.1                            # enceinte


def axe(y):
    y = np.asarray(y, float); a = np.abs(y); return (4.6*np.sin((a-30)/17)+.0)*lisse(30, 52, a)*np.sign(-y)


def interieur(x, y, m=0.):
    return ((x > XG-.1-m) & (x < XE+m) & (np.abs(y) < 14.2+m)) | ((x < -XG+.1+m) & (x > WX1-m) & (np.abs(y) < WY+m)) | ((x >= XE-m) & (x < XF+m) & (np.abs(y) < YE+m)) | ((x <= WX1+m) & (x > WX0-m) & (np.abs(y) < WY+m))


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); al = np.abs(x-axe(y))
    route = .05*np.cos(np.clip(al/2.7, -1, 1)*np.pi/2)-.07*np.exp(-((al-.82)/.2)**2)+.018*fbm(p, 1.7, 3, 4)
    hors = np.maximum(np.maximum(-31-x, x-39), np.abs(y)-YP); loin = lisse(1, 26, hors)*lisse(2.8, 15, al)
    h = route+.11*lisse(2.6, 5, al)*fbm(p, .5, 4, 5)+loin*(2.1*fbm(p, .045, 4, 8)+.5*fbm(p, .2, 3, 9)+.8)
    h = h+lisse(-36, -95, x)*(15+7*fbm(p, .02, 3, 11))-lisse(40, 120, x)*(9+3*fbm(p, .02, 3, 12))+lisse(60, 170, np.abs(y))*lisse(4, 40, al)*6*(1+fbm(p, .017, 3, 13))
    return np.where(interieur(x, y, .4), -.05, h)


H = lambda x, y: float(hauteur(x, y))
terrain.axe, terrain.hauteur = axe, hauteur
import route, auberge
route.H = H; route.axe = axe


def relief(L):
    x = np.r_[np.arange(-420, -100, 32), np.arange(-100, -34, 5), np.arange(-34, -4, .75), np.arange(-4, 4, .27), np.arange(4, 44, .8), np.arange(44, 100, 4), np.arange(100, 421, 32)]
    y = np.r_[np.arange(-420, -110, 32), np.arange(-110, -84, 4), np.arange(-84, -30, 1.), np.arange(-30, 30, .6), np.arange(30, 92, 1.), np.arange(92, 130, 4), np.arange(130, 421, 32)]
    X, Y = np.meshgrid(x, y, indexing='ij'); X = X+axe(Y)*np.exp(-(X/30)**2); Q = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); al = np.abs(X-axe(Y))
    v = np.clip(lisse(3.2, 1.9, al+fbm(p, .7, 3, 31)*.8)+.7*lisse(.2, .5, fbm(p, .5, 3, 33))*(np.abs(Y) < 20)*(np.abs(X) < 9), 0, 1); bo = np.clip(np.exp(-((al-.82)/.3)**2)*.9+lisse(.05, .45, fbm(p, .28, 3, 35))*.75, 0, 1); c = np.stack([np.ones_like(v), v, bo], -1)
    m = ~interieur((X[:-1, :-1]+X[1:, 1:])/2, (Y[:-1, :-1]+Y[1:, 1:])/2, -.7); bx = [0, *np.searchsorted(x, (-34, 0, 34)), len(x)-1]; by = [0, *np.searchsorted(y, (-44, -14, 14, 44)), len(y)-1]
    for i in range(4):
        for j in range(5):
            s = (slice(bx[i], bx[i+1]+1), slice(by[j], by[j+1]+1)); L(f'Terrain_{i}{j}', 'sol').grille(np.stack([X, Y, Q], -1)[s], p[s][..., :2]/2.2, c[s], masque=m[bx[i]:bx[i+1], by[j]:by[j+1]])


class Mur:
    """Mur entre deux points ; d = 0 a droite de a vers b, d = ep a gauche. ouvertures : (u0, u1, z0, naissance, k), k = 0 pour un linteau."""
    def __init__(s, L, nom, a, b, z1, ouv=(), ep=.7, haut=None, bas=-.4, mat='pierre', pas=.5, graine=0):
        s.L, s.nom, s.a, s.ouv, s.ep, s.g = L, nom, V(*a, 0), list(ouv), ep, graine; e = V(*b, 0)-s.a; s.l = float(np.linalg.norm(e)); s.t = e/s.l; s.n = V(-s.t[1], s.t[0], 0); s.z1 = z1; s.haut = haut; s.bas = bas; s.marge = .2
        T = [(o[0], o[1], o[2], o[3]+(fleche(o[0], o[1], o[4]) if o[4] else 0)) for o in s.ouv]; m = L(nom, mat); us = np.linspace(0, s.l, max(2, int(s.l/pas)+1)); zs = np.linspace(bas, z1, max(2, int((z1-bas)/pas)+1))
        mur(m, s.P, us, zs, T, ep, haut=haut, rel=.012, s=graine)
        for o, t in zip(s.ouv, T):
            if o[4]: ecoincon(m, s.P, o[0], o[1], o[3], t[3], ep, o[4], n=16)
    def P(s, u, z, d): u, z, d = np.broadcast_arrays(u, z, d); return s.a+s.t*u[..., None]+s.n*(d-s.ep/2)[..., None]+UP*z[..., None]
    def G(s, u, z, d): return s.P(s.l-np.asarray(u), z, s.ep-np.asarray(d))
    def libre(s, u, z):
        m = s.marge
        ok = np.ones(np.shape(u), bool) if s.haut is None else z < s.haut(u)-.02
        for u0, u1, z0, zn, k in s.ouv:
            w = u1-u0; c = np.minimum(u-u0, u1-u); top = zn+(k*np.sqrt(np.maximum(0, w*w-(w-np.clip(c, 0, w/2))**2)) if k else 0); ok = ok & ~((c > -m) & (z > z0-.05) & (z < top+m))
        return ok
    def parer(s, cotes='dg', h=.36, l=.72, z0=0., z1=None, mat='pierre claire', marge=.2, u0=0., u1=None):
        s.marge = marge
        z1 = s.z1 if z1 is None else z1; u1 = s.l if u1 is None else u1
        for c in cotes:
            p = s.L(s.nom+'_parement', mat)
            if c == 'd': assises(p, lambda u, z, d: s.P(u, z, -np.asarray(d)), u0, u1, z0, z1, h, l, s.libre, s=s.g+1)
            else: assises(p, lambda u, z, d: s.G(u, z, -np.asarray(d)), s.l-u1, s.l-u0, z0, z1, h, l, lambda u, z: s.libre(s.l-u, z), s=s.g+2)
        return s
    def encadrer(s, cotes='dg', larg=.3, k=None, mat='dalle'):
        for i, (a, b, z0, zn, kk) in enumerate(s.ouv):
            if not kk: continue
            for c in cotes: claveaux(s.L(s.nom+'_arcs', mat), s.P if c == 'd' else s.G, *((a, b) if c == 'd' else (s.l-b, s.l-a)), zn, max(z0, 0.), larg, k=kk, s=s.g+i)
        return s


def ruine(h, amp=.7, f=.35, s=0, trous=()):
    def r(u):
        u = np.asarray(u, float); p = np.stack([u, 0*u, 0*u+s*3.7], -1); z = h-amp*(1+fbm(p, f, 4, s))
        for c, w, b in trous: z = np.minimum(z, b+(h+1-b)*lisse(w*.5, w, np.abs(u-c)+.35*fbm(p, 1.3, 2, s+1)))
        return z
    return r


def enceinte(L):
    porte = lambda c, w=3.5: (c-w/2, c+w/2, -.5, 2.35, .8)
    a = Mur(L, 'Mur_porte', (-5.2, -YP), (5.2, -YP), 6.4, [porte(5.2)], ep=.95, haut=lambda u: 6.3-.42*np.abs(np.asarray(u, float)-5.2)-.12*np.sin(np.asarray(u, float)*3), graine=11).parer(h=.38, l=.8, marge=0.37).encadrer(larg=.42)
    b = Mur(L, 'Mur_nord', (-5.2, YP), (5.2, YP), 5.6, [porte(5.2)], ep=.95, haut=ruine(5.9, .35, .5, 5, [(9.6, 2.2, 2.4)]), graine=13).parer(h=.38, l=.8, marge=0.37).encadrer(larg=.42)
    for k, (p, q, tr) in enumerate([((-30, -YP), (-5.2, -YP), [(7, 3, .5)]), ((5.2, -YP), (38, -YP), [(16, 4, .4)]), ((-30, YP), (-5.2, YP), [(15, 3.4, .5)]), ((5.2, YP), (38, YP), [(9, 3, .9), (26, 4, .3)]), ((-30, YP), (-30, -YP), [(30, 5, .4)]), ((38, -YP), (38, YP), [(26, 19, .25)])]):
        Mur(L, f'Mur_enceinte_{k}', p, q, HM+.6, ep=.7, haut=ruine(HM+.6, .45, .3, 20+k, tr), pas=.7, graine=20+k).parer('g' if k in (0, 1, 4) else 'd', h=.42, l=.95)
    # vantail ouvert ou l'edit est cloue
    for s in (-1, 1):
        v = Piece(); w = 1.72
        for k in range(6): v.bloc((s*-(k+.5)*w/6, 0, 1.36+.03*(k % 2)), (w/6-.01, .07, 2.7), b=.01, use=.004, s=k+9*s, tuile=1.5, fil=2)
        for z in (.4, 1.45, 2.4): v.bloc((s*-w/2, .055, z), (w-.05, .045, .17), b=.01, use=.004, s=int(z*9), tuile=1.5, fil=0)
        g = Piece()
        for z in (.4, 2.4): g.bloc((s*-.62, -.042, z), (1.2, .014, .07), b=.004, use=.002, s=int(z*7))
        R = rot(UP, s*-1.92 if s < 0 else -1.66); T = (s*1.72, -YP+.42, .04); L('Portail', 'bois').plus(v.pose(R, T)); L('Portail_fer', 'fer rouille').plus(g.pose(R, T))
        if s < 0: edit = dict(c=(R@V(.86, -.04, 1.62)+T).tolist(), n=(R@V(0, -1, 0)).tolist(), u=[0, 0, 1])
    return edit


def colonne(L, x, y, z0, z1, r=.085):
    p = L('Colonnes', 'pierre claire'); p.bloc((x, y, z0+.05), (.27, .27, .1), b=.012, use=.006, s=int(y*7), tuile=1.4)
    p.tourne((x, y, z0+.1), [(r*1.5, 0), (r*1.5, .03), (r*1.05, .08), (r*.95, z1-z0-.42), (r*1.15, z1-z0-.40), (r*1.05, z1-z0-.36), (r*1.55, z1-z0-.2)], 9, tuile=1.2)
    p.bloc((x, y, z1-.05), (.29, .29, .1), b=.012, use=.006, s=int(y*5), tuile=1.4)


def cloitre(L):
    zn, zt, ym = 1.86, 3.35, 14.
    for s in (-1, 1):
        ouvs = []; ys = np.arange(-ym+.3, ym-.2, 1.95); pas = [k for k, y in enumerate(ys[:-1]) if (abs(y+.97) < 1. if s > 0 else abs(y+.97+2.2) < 1. or abs(y+.97-10.) < 1. or abs(y+.97+11.6) < 1.)]
        haut = ruine(zt+.05, .02, .4, 41) if s < 0 else ruine(zt+.05, .02, .4, 42)
        for k, y in enumerate(ys[:-1]): ouvs.append((y+ym+.15, y+ym+1.8, -.5 if k in pas else .52, zn, .8))
        ouvs.append((ys[0]+ym+.15, ys[-1]+ym-.15, .52, zn, 0))
        a, b = ((XG, -ym), (XG, ym)) if s > 0 else ((-XG, ym), (-XG, -ym))
        if s < 0: ouvs = [(2*ym-o[1], 2*ym-o[0], *o[2:]) for o in ouvs]
        m = Mur(L, f'Arcade_{"oe"[s > 0]}', a, b, zt, ouvs, ep=.44, haut=haut, bas=-.3, pas=.4, graine=43+s); arcs = m.ouv; m.ouv = arcs[:-1]; m.parer(h=.3, l=.6, z0=zn+.1, mat='pierre claire', marge=0.15); m.ouv = arcs[:-1]; m.encadrer(larg=.2, mat='pierre claire')
        for y in ys:
            for d in (-.12, .12): colonne(L, s*XG+d, y, .52, zn+.02)
        for y0, y1 in zip(ys[:-1], ys[1:]):
            if [k for k in pas if ys[k] == y0]: continue
            L('Bahut', 'dalle').bloc((s*XG, (y0+y1)/2, .47), (.6, y1-y0-.015, .13), b=.03, use=.012, s=int(y0*9), tuile=1.4)
        # galerie : dallage, chevrons, voliges et bardeaux
        X0, X1 = sorted((s*(XG+.2), s*9.6)); dallage(L, 'Sol_galerie', X0-.45, X1+.1, -ym-.1, ym+.1, SOL, 50+s, .72)
        E0 = V(s*(XG-.55), 0, 3.18); E1 = V(s*9.65, 0, 4.55); N = 27; trou = (lambda f: (lambda u, v: f(u, v)))(lambda u, v, s=s: fbm(np.stack([np.asarray(u)*28., np.asarray(v)*4.+9*s, 0*np.asarray(u)+0*np.asarray(v)], -1), .32, 3, 61+s) > .13 if s < 0 else (np.asarray(u) > .78+.06*np.sin(np.asarray(v)*9)) | (fbm(np.stack([np.asarray(u)*28., np.asarray(v)*4., 0*np.asarray(u)+0*np.asarray(v)], -1), .32, 3, 62) > .2))
        for k in range(N+1):
            y = -ym+k*2*ym/N
            if s > 0 and y > 9.2 and k % 3: continue
            L('Chevrons', 'bois').poutre(E0+V(0, y, -.05), E1+V(0, y, -.05), .1, .12, use=.008, s=k)
        u, v = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 9), indexing='ij'); Q = E0+(E1-E0)*v[..., None]+V(0, 1, 0)*(-ym+2*ym*u)[..., None]+UP*.03; mk = ~trou((u[:-1, :-1]+u[1:, 1:])/2, (v[:-1, :-1]+v[1:, 1:])/2); w = np.stack([v*3.9, u*28], -1)/1.5
        for e in (False, True): L('Voliges', 'bois').grille(Q+UP*.012*(e == (s > 0)), w, masque=mk, envers=e)
        a, b, c, d = E0+V(0, -ym, .05), E0+V(0, ym, .05), E1+V(0, ym, .05), E1+V(0, -ym, .05)
        if s > 0: bardeaux(L('Toit_galerie', 'bardeau'), a, b, c, d, .3, .24, 63, trou)
        else: bardeaux(L('Toit_galerie', 'bardeau'), b, a, d, c, .3, .24, 64, lambda u, v: trou(1-u, v))


def dallage(L, nom, x0, x1, y0, y1, z, s, t=.8):
    """Dalles irregulieres par rangs, jointes, sur un fond de mortier."""
    g = np.random.default_rng(s); p = L(nom, 'dalle'); x = x0
    while x < x1-.05:
        w = min(t*g.uniform(.75, 1.25), x1-x); w = x1-x if x1-x-w < .3 else w; y = y0-g.uniform(0, t*.5)
        while y < y1:
            h = t*g.uniform(.7, 1.5); a, b = max(y, y0), min(y+h, y1); y += h
            if b-a < .08: continue
            e = g.normal(0, .007, 4)-(g.random() < .06)*.03; j, k = .012, .035; U = np.array([[x+j, a+j], [x+w-j, a+j], [x+w-j, b-j], [x+j, b-j]]); I = U+np.array([[k, k], [-k, k], [-k, -k], [k, -k]]); D = g.random(2)*6
            T = np.c_[I, z+e]; B = np.c_[U, np.full(4, z-.045)]; p.quads(T[None], (I/1.4+D)[None])
            for i in range(4): m = (i+1) % 4; p.quads(np.stack([B[i], B[m], T[m], T[i]])[None], (np.stack([U[i], U[m], I[m], I[i]])/1.4+D)[None])
        x += w
    p.grille(np.array([[[x0, y0, z-.05], [x0, y1, z-.05]], [[x1, y0, z-.05], [x1, y1, z-.05]]], float), np.array([[[x0, y0], [x0, y1]], [[x1, y0], [x1, y1]]])/1.4)


def pan(L, nom, a, b, c, d, trou, s, pas=.32, large=.25):
    """Pan de toiture : bardeaux dessus, voliges dessous. a-b egout, d-c faite."""
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); l, h = np.linalg.norm(b-a), np.linalg.norm(d-a); n = np.cross(b-a, d-a); n /= np.linalg.norm(n)
    bardeaux(L(nom, 'bardeau'), a+n*.05, b+n*.05, c+n*.05, d+n*.05, pas, large, s, trou); u, v = np.meshgrid(np.linspace(0, 1, int(l/.45)+2), np.linspace(0, 1, int(h/.45)+2), indexing='ij')
    Q = a+(b-a)*u[..., None]+(d-a)*v[..., None]; m = ~trou((u[:-1, :-1]+u[1:, 1:])/2, (v[:-1, :-1]+v[1:, 1:])/2)
    L(nom+'_voliges', 'bois').grille(Q, np.stack([v*h, u*l], -1)/1.5, masque=m, envers=True); L(nom+'_voliges', 'bois').grille(Q+n*.03, np.stack([v*h, u*l], -1)/1.5, masque=m)


def ferme(L, nom, A, B, zf, s, entrait=True, poincon=True):
    """Ferme de charpente entre deux appuis A et B."""
    p = L(nom, 'bois'); A, B = V(*A), V(*B); M = (A+B)/2; M[2] = zf
    if entrait: p.poutre(A, B, .24, .28, arc=.04, use=.014, s=s)
    p.poutre(A+UP*.06, M, .18, .2, use=.012, s=s+1); p.poutre(B+UP*.06, M, .18, .2, use=.012, s=s+2)
    if poincon: p.poutre((A+B)/2+UP*.1, M, .16, .16, use=.01, s=s+3); K = (A+B)/2+UP*(.25*(zf-A[2])); p.poutre(K, A+(M-A)*.55, .11, .12, s=s+4); p.poutre(K, B+(M-B)*.55, .11, .12, s=s+5)


def eglise(L):
    zm, zf, xo = 8., 11.7, XE; clair = lambda c, w, z0, zn, k=1.: (c-w/2, c+w/2, z0, zn, k)
    pig = lambda u: np.maximum(zm, zf+.25-np.abs(np.asarray(u, float)-(YE+.4))*(zf-zm)/(YE+.2))
    f = lambda u: np.maximum(pig(u), np.where(np.abs(np.asarray(u, float)-(YE+.4)) < 2.15, 14.6-.5*np.abs(np.asarray(u, float)-(YE+.4)), 0.)-.0)
    # facade et clocher-mur ; u croit vers le nord
    F = Mur(L, 'Eglise_facade', (xo, -YE-.4), (xo, YE+.4), 14.6, [clair(YE+.4, 2.1, -.4, 2.2, .9), clair(YE+.4-1., 1.15, 11., 12.3, .8), clair(YE+.4+1., 1.15, 11., 12.3, .8)], ep=.9, haut=f, graine=71)
    F.parer('d', h=.4, l=.85, marge=0.29).parer('g', h=.44, l=1., u0=.8, u1=2*YE, z1=11., marge=0.29).encadrer(larg=.34)
    for s in (-1, 1): L('Jougs', 'bois').poutre((xo, s*1.-.7, 12.25), (xo, s*1.+.7, 12.25), .16, .2, s=s+3); L('Jougs_fer', 'fer rouille').bloc((xo, s*1., 12.11), (.05, .3, .09), b=.01)
    c = np.stack([np.full(24, xo-.25)+.05*np.sin(np.linspace(0, 7, 24)), 1+.05*np.sin(np.linspace(0, 5, 24)), np.linspace(12.1, 5.9, 24)], 1); w = np.linspace(0, 2*np.pi, 7)[:-1]; L('Cordes', 'toile').balaye(c+V(.9, 0, 0), np.stack([np.cos(w), np.sin(w)], 1)*.014, tuile=.4)
    xs = (14.4, 19.8, 25.2, 30.2)
    for s in (-1, 1):
        ab = ((xo, -YE), (XF, -YE)) if s < 0 else ((XF, YE), (xo, YE)); ou = [clair(x-xo if s < 0 else XF-x, 1.15, 2.7, 5.2, 1.) for x in xs]; hh = ruine(zm+.1, .1, .3, 74) if s < 0 else ruine(zm+.1, .1, .3, 75, [(XF-20.4, 3.4, 5.9)])
        W = Mur(L, f'Eglise_{"sn"[s > 0]}', *ab, zm, ou, ep=.8, haut=hh, graine=72+s).parer(h=.44, l=1., marge=0.23).encadrer(larg=.28)
        for x in (12., 17.1, 22.5, 27.7, 32.6):   # contreforts et colonnes engagees
            for z0, z1, e in ((-.3, 3., .95), (3., 5.6, .62)): L('Contreforts', 'pierre claire').bloc((x, s*(YE+.4+e/2-.04), (z0+z1)/2), (.8, e, z1-z0), b=.05, use=.02, s=int(x*7+z0), tuile=1.6)
            L('Colonnes_nef', 'pierre claire').tourne((x, s*(YE-.42), 0), [(.36, 0), (.36, .2), (.28, .3), (.23, .42), (.215, 3.), (.21, 6.05), (.27, 6.12), (.24, 6.2), (.36, 6.62), (.36, 6.8)], 14, tuile=1.4)
    # chevet : trois baies vers l'est, volets ouverts
    E = Mur(L, 'Eglise_chevet', (XF, -YE-.4), (XF, YE+.4), 12., [clair(YE+.4, 1.9, 1.42, 4.9, 1.05), clair(YE+.4-2.65, 1.2, 2., 4.6, 1.), clair(YE+.4+2.65, 1.2, 2., 4.6, 1.)], ep=.8, haut=pig, graine=77).parer(h=.42, l=.95, marge=0.27).encadrer(larg=.32)
    L('Eglise_appui', 'dalle').bloc((XF-.06, 0, 1.36), (1.04, 2.2, .13), b=.03, use=.01, s=5, tuile=1.4)
    for s in (-1, 1):
        v = Piece()
        for k in range(4): v.bloc((0, s*(k+.5)*.235, 1.7+.02*(k % 2)), (.045, .225, 3.3), b=.008, use=.004, s=k, tuile=1.5, fil=2)
        for z in (.4, 1.7, 3.): v.bloc((-.04, s*.47, z), (.035, .9, .12), b=.008, use=.003, s=int(z*5), tuile=1.5, fil=1)
        L('Volets', 'bois').plus(v.pose(rot(UP, s*(1.35 if s > 0 else 1.12)), (XF-.42, s*.97, 1.48)))
    pl = Piece().bloc((0, 0, 0), (.09, 1.5, .5), b=.02, use=.008, s=8, tuile=1.2); L('Pierre_volets', 'pierre claire').plus(pl.pose(None, (XF-.45, 0, 1.0)))
    # sol, marche du choeur
    dallage(L, 'Sol_nef', xo-.45, 24., -YE+.2, YE-.2, SOL, 81, .95); dallage(L, 'Sol_choeur', 24., XF-.3, -YE+.2, YE-.2, CHOEUR, 82, .85)
    for y in np.arange(-YE+.9, YE-.5, 1.18): L('Sol_marche', 'dalle').bloc((24., y, .2), (.34, 1.16, .2), b=.02, use=.008, s=int(y*9), tuile=1.4)
    # charpente : le milieu s'est effondre
    for k, x in enumerate((10.9, 13.6, 16.2, 26.4, 29., 31.6)): ferme(L, 'Charpente_eglise', (x, -YE, zm), (x, YE, zm), zf-.1, 90+7*k)
    t0 = lambda f, a: (lambda u, v: fbm(np.stack([np.asarray(u)*7, np.asarray(v)*5, 0*np.asarray(u)+0*np.asarray(v)], -1), .4, 3, a) > f(np.asarray(u)))
    for s in (-1, 1):
        for i, (x0, x1) in enumerate(((10.4, 17.6), (25.2, 32.7))):
            bord = (lambda u: .42-1.1*lisse(.55, 1, u)) if (i == 0) == (s < 0) else (lambda u: .42-1.1*lisse(.45, 0, u)); q = [(x0, s*(YE+.75), zm-.35), (x1, s*(YE+.75), zm-.35), (x1, 0, zf), (x0, 0, zf)]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]
            pan(L, f'Toit_eglise_{i}', *q, t0(bord, 95+i+s), 97+i+2*s)
    g = np.random.default_rng(5)   # decombres sous la breche, le passage du milieu reste libre
    for k in range(11): x = g.uniform(17.2, 23.4); s = g.choice([-1, 1]); y = s*g.uniform(2.6, 4.6); a = g.uniform(-.5, .5)+(np.pi/2 if g.random() < .3 else 0); l = g.uniform(1.2, 2.4); d = V(np.cos(a), np.sin(a)*.5, 0)*l; c = V(x, y, SOL+.14+.07*k % .5); L('Poutres_tombees', 'bois brule' if k % 4 == 0 else 'bois').poutre(c-d-UP*.05, c+d+UP*g.uniform(.1, .7), .2, .22, use=.016, s=k)
    L('Poutres_tombees', 'bois').poutre((18.2, -4.7, .3), (21.6, -5.0, 6.4), .2, .22, use=.014, s=44)
    for k in range(46): s = g.choice([-1, 1]); r = g.uniform(.1, .34); L('Gravats', 'pierre').plus(rocher(g, r, 7).pose(rot(UP, g.uniform(0, 6)), (g.normal(20.3, 1.7), s*(2.5+abs(g.normal(0, 1.1))), SOL+r*.25)))
    for k in range(90): x, y = g.normal(20.3, 2.2), g.choice([-1, 1])*(1.9+abs(g.normal(0, 1.4))); a = g.uniform(0, 6); L('Bardeaux_tombes', 'bardeau').bloc((x, y, SOL+.02+.01*(k % 5)), (.24, .36, .018), rot(UP, a)@rot([1, 0, 0], g.normal(0, .12)), b=.003, use=.004, s=k)
    # paillasses, tete vers l'est
    n = 0; lits = [(x, y) for x in (26.1, 28.35, 30.6) for y in (-4.3, -3.15, -2., 2., 3.15, 4.3)]+[(22.9, 3.6), (15.4, -3.3), (15.2, 3.4), (13., -3.4), (13.1, 3.5), (15.5, 2.2)]
    for x, y in lits: paillasse(L, x+g.normal(0, .05), y+g.normal(0, .05), CHOEUR if x > 24.2 else SOL, g.normal(0, .05), n); n += 1
    # lutrin
    p = L('Lutrin', 'bois'); z = CHOEUR; x = 24.95; p.bloc((x, -.95, z+.05), (.5, .5, .1), b=.02, use=.006, s=1); p.poutre((x, -.95, z+.08), (x, -.95, z+1.08), .1, .1, use=.006); R = rot([0, 1, 0], .52); p.bloc((x, -.95, z+1.16), (.52, .66, .035), R, b=.008, use=.004, s=3, fil=1); p.bloc(V(x, -.95, z+1.16)+R@V(.245, 0, .035), (.03, .66, .06), R, b=.006, s=4, fil=1)
    lut = dict(c=(V(x, -.95, z+1.16)+R@V(0, 0, .02)).tolist(), n=(R@V(0, 0, 1)).tolist(), u=(R@V(-1, 0, 0)).tolist())
    # chaudron renverse sur l'appui
    ch = [(0, .33), (.1, .325), (.19, .28), (.235, .2), (.24, .1), (.225, .02), (.245, 0), (.235, 0), (.212, .02), (.225, .1), (.22, .19), (.17, .27), (0, .31)]; cab = lambda P: P*(1+.07*bruit(P*6, 1., 3)[..., None]*V(1, 1, .5))
    L('Chaudron', 'fer').plus(Piece().tourne((0, 0, 0), ch[::-1], 24, tuile=.8, bosse=cab).pose(rot([0, 1, 0], .16), (XF-.1, .38, 1.44))); L('Chaudron', 'fer').balaye([(XF-.1+.27*np.sin(a), .38-.27*np.cos(a), 1.46+.05*abs(np.sin(a))) for a in np.linspace(-.3, 3.4, 14)], np.stack([np.cos(w), np.sin(w)], 1)*.008); L('Maillet', 'bois').poutre((XF-.36, .0, 1.455), (XF-.3, -.34, 1.455), .035, .035)
    return dict(registre=lut, ilvena=dict(c=[XF-.36, -.2, 1.432], n=[0, 0, 1], u=[1, 0, 0]), volets=dict(c=[XF-.5, 0, 1.0], n=[-1, 0, 0], u=[0, 0, 1]))


def paillasse(L, x, y, z, a, s):
    """Sac de jute bourre de paille, creuse par le corps ; couverture qui l'epouse, oreiller de balle, ecuelle."""
    g = np.random.default_rng(900+s); R = rot(UP, a); T = V(x, y, z); W = lambda u, v, w: R@V(u, v, w)+T; u, v = np.meshgrid(np.linspace(-1, 1, 44), np.linspace(-1, 1, 20), indexing='ij'); p = np.stack([u*.95, v*.37, 0*u+s], -1)
    def corps(X, Y):
        U, Q = np.clip(np.asarray(X)/.95, -1.4, 1.4), np.clip(np.asarray(Y)/.37, -1.8, 1.8); b = np.clip(1-np.maximum(np.abs(U)**8, np.abs(Q)**5), 0, 1)**.5; q = np.stack([U*.95, Q*.37, 0*U+s], -1)
        return b*(.128-.042*np.exp(-(Q/.5)**2-((U+.05)/.75)**2)+.018*fbm(q, 4, 3, s)+.012*(1-np.abs(bruit(q, 7., s))))
    X, Y = u*(.95+.03*bruit(p, 3.1, s)), v*(.37+.025*bruit(p, 2.7, s+1)); b = np.clip(1-np.maximum(np.abs(u)**8, np.abs(v)**5), 0, 1)**.5; m = L(f'Paillasses_{int(x > 24)}', 'jute')
    uv = np.stack([X, Y], -1)/.8+s*.31; m.grille(np.stack([X*(1+.0*b), Y, .045+(corps(u*.95, v*.37)-.045*b)], -1)@R.T+T, uv); m.grille(np.stack([X*(.94+.06*(1-b)), Y*(.88+.12*(1-b)), .045*(1-b)], -1)@R.T+T, uv, envers=True)
    for e in (-1, 1):
        for _ in range(16): w = g.uniform(-.28, .28); c = W(e*.92, w, g.uniform(.03, .07)); L('Paille', 'paille').poutre(c, c+R@V(e*g.uniform(.05, .15), g.normal(0, .06), g.uniform(-.05, .02)), .006, .004, use=.002, n=2)
    for _ in range(26): w = g.uniform(0, 6.3); q = W(g.uniform(-1.1, 1.1), g.choice([-1, 1])*g.uniform(.34, .58), .009); d = V(np.cos(w), np.sin(w), 0)*g.uniform(.04, .12); L('Paille', 'paille').poutre(q-d, q+d, .006, .004, use=.002, n=2)
    ox, oy, oa = g.uniform(-.6, -.2), g.uniform(-.12, .2), g.uniform(-.5, .5); Ro = rot(UP, oa)[:2, :2]; mat = ('couverture', 'couverture brune', 'couverture brune', 'jute')[s % 4]
    def dessous(X, Y): q = np.stack([X, Y], -1)@Ro.T; return corps(q[..., 0]+ox, q[..., 1]+oy)
    auberge.drap(L, tuple(W(ox, oy, .008)), (g.uniform(1., 1.35), g.uniform(.8, 1.)), a+oa, 300+s, mat, .06, dessous=dessous)
    auberge.oreiller(L, R@rot(UP, g.normal(0, .16))@rot([0, 1, 0], -.05), W(.70, g.normal(0, .03), .088), (.31, .5, .125), s)
    if g.random() < .7: auberge.vaisselle(L, tuple(W(.66, .52*g.choice([-1, 1]), .004)), ['bol', 'cruche', 'bol'][s % 3], s)


def aile(L):
    zm, zf = 4.1, 8.; xc = (WX0+WX1)/2; ouv = [(WY-y-.62, WY-y+.62, -.4, 1.75, .8) for y in PORTES_O]
    pig = lambda u: np.maximum(zm, zf-.05-np.abs(np.asarray(u, float)-(WX1-WX0)/2)*(zf-zm)/((WX1-WX0)/2))
    Mur(L, 'Aile_est', (WX1, WY), (WX1, -WY), zm, ouv, ep=.7, graine=101).parer('g', h=.36, l=.8, marge=0.21).parer('d', h=.4, l=.9, z0=.1, marge=0.21).encadrer(larg=.26)
    fen = [(y+WY-.5, y+WY+.5, 1.35, 2.2, .85) for y in (-12.4, -6., -2.2, 1.6, 7.1, 11.7, 14.)]; Mur(L, 'Aile_ouest', (WX0, -WY), (WX0, WY), zm, fen, ep=.7, graine=103).parer('g', h=.36, l=.8, marge=0.19).parer('d', h=.4, l=.9, marge=0.19).encadrer(larg=.24)
    for k, y in enumerate((-WY, WY)): Mur(L, f'Aile_pignon_{k}', (WX0, y), (WX1, y), zf, [((WX1-WX0)/2-.5, (WX1-WX0)/2+.5, 1.5, 2.5, .9)] if y > 0 else [], ep=.7, haut=pig, graine=105+k).parer('d' if y < 0 else 'g', h=.4, l=.9, marge=0.19).parer('g' if y < 0 else 'd', h=.4, l=.9, z1=4.4, marge=0.19).encadrer(larg=.24)
    for k, y in enumerate(CLOISONS): Mur(L, f'Aile_cloison_{k}', (WX0+.3, y), (WX1-.3, y), zf, [], ep=.4, haut=lambda u: pig(np.asarray(u)+.3), graine=108+k, mat='torchis')
    for i, (y0, y1) in enumerate(zip((-WY, *CLOISONS), (*CLOISONS, WY))): dallage(L, f'Sol_aile_{i}', WX0+.3, WX1+.45, y0+.15, y1-.15, SOL, 111+i, .75)
    for k, y in enumerate((-14., -11.4, -6., -3.2, -.4, 2.2, 7.1, 12., 14.6)): ferme(L, 'Charpente_aile', (WX0, y, zm), (WX1, y, zm), zf-.15, 120+7*k, poincon=k % 2 == 0)
    for s in (-1, 1):
        for i, (y0, y1) in enumerate(((-WY-.4, 0), (0, WY+.4))):
            x = xc+s*((WX1-WX0)/2+.55); q = [(x, y0, zm-.42), (x, y1, zm-.42), (xc, y1, zf), (xc, y0, zf)]; q = q if s > 0 else [q[1], q[0], q[3], q[2]]
            pan(L, f'Toit_aile_{i}', *q, lambda u, v, a=130+i+3*s: fbm(np.stack([np.asarray(u)*16, np.asarray(v)*5, 0*np.asarray(u)+0*np.asarray(v)], -1), .27, 3, a) > .27, 140+i+2*s)
    R = {}
    # cuisine : four maconne au fond, bouche en arc, hotte enduite
    y, x = -WY+.35, -15.6; f = Mur(L, 'Four', (x-1.5, y+1.55), (x+1.5, y+1.55), 1.55, [(1.02, 1.98, .78, 1.0, .62)], ep=.5, bas=0, pas=.3, graine=151).parer('g', h=.26, l=.5, z0=.1, marge=0.15).encadrer('g', larg=.2)
    for s in (-1, 1): Mur(L, 'Four_joue', (x+s*1.3, y), (x+s*1.3, y+1.5), 1.55, [], ep=.4, bas=0, graine=153+s).parer('d' if s > 0 else 'g', h=.26, l=.5, z0=.1)
    u, v = np.meshgrid(np.linspace(0, np.pi, 14), np.linspace(0, np.pi, 12), indexing='ij'); L('Four_voute', 'pierre').grille(np.stack([x+1.05*np.cos(u), y+.72+.62*np.cos(v)*1., .76+.62*np.sin(u)*np.sin(v)**.5], -1), np.stack([u, v], -1)); L('Four_sole', 'dalle').bloc((x, y+.85, .74), (2.4, 1.5, .08), b=.01); L('Four_tablette', 'dalle').bloc((x, y+1.95, .73), (1.5, .42, .1), b=.02, use=.008, tuile=1.2)
    z = np.array([1.5, 1.62, 2.75, 4.3]); w = np.array([1.62, 1.6, 1.5, .8]); d = np.array([1.95, 1.93, 1.72, .8]); E = L('Hotte', 'torchis')
    E.grille(np.stack([np.stack([x+np.linspace(-1, 1, 14)*a, np.full(14, y+b), np.full(14, c)], -1) for a, b, c in zip(np.interp(np.linspace(0, 3, 12), range(4), w), np.interp(np.linspace(0, 3, 12), range(4), d), np.interp(np.linspace(0, 3, 12), range(4), z))], 1)[::-1])
    for s in (-1, 1): E.quads(np.array([[(x+s*w[i], y-.1, z[i]), (x+s*w[i], y+d[i], z[i]), (x+s*w[i+1], y+d[i+1], z[i+1]), (x+s*w[i+1], y-.1, z[i+1])][::s] for i in range(3)]))
    L('Four_linteau', 'bois').poutre((x-1.7, y+1.88, 1.5), (x+1.7, y+1.88, 1.5), .2, .2, s=3); R['four'] = dict(c=[x, y+1.83, 2.2], n=[0, .98, .15], u=[0, -.15, .98])
    auberge.table(L, (-12.3, -11.4, SOL), 1.57, 2.4, s=5); auberge.vaisselle(L, (-12.35, -12.1, SOL+.79), 'cruche', 3); auberge.vaisselle(L, (-12.2, -11., SOL+.79), 'bol', 4)
    for k, (a, b) in enumerate(((-18.5, -9.5), (-17.8, -9.3), (-18.4, -10.3))): auberge.tonneau(L('Tonneaux', 'bois'), L('Cerclages', 'fer rouille'), (a, b, SOL), s=k)
    g = np.random.default_rng(8)
    for k in range(34): a, b = divmod(k, 7); L('Buches', 'ecorce').tourne((0, 0, 0), [(0, 0), (.07, 0), (.07, .5), (0, .5)], 7) if False else L('Buches', 'ecorce').balaye([(-18.9, -14.9+.155*b+.07*(a % 2), SOL+.08+.135*a), (-18.35+g.normal(0, .03), -14.9+.155*b+.07*(a % 2), SOL+.08+.135*a)], np.stack([np.cos(np.linspace(0, 6.28, 8)[:-1]), np.sin(np.linspace(0, 6.28, 8)[:-1])], 1)*g.uniform(.055, .075), tuile=.5)
    # refectoire : deux longues tables, la part gardee au bout de la premiere, pres de la porte
    for k, (a, b) in enumerate(((-12.7, -3.6), (-12.7, -.9), (-16.6, -4.6), (-16.6, -1.9), (-16.6, .8))):
        auberge.table(L, (a, b, SOL), 1.571, 2.6, s=20+k)
        for s in (-1, 1): (k == 4 and s > 0) or auberge.banc(L, (a+s*.72, b+g.normal(0, .05), SOL), 1.571+g.normal(0, .03), 2.4, s=30+k)
    for k in range(17): a = -12.7 if k < 5 else -16.6; auberge.vaisselle(L, (a+g.choice([-1, 1])*.24, g.uniform(-4.6, .1) if k < 5 else g.uniform(-5.6, 1.9), SOL+.79), ['bol', 'assiette', 'bol', 'chope'][k % 4], k)
    t = SOL+.785; Y = -2.62
    L('Bol_garde', 'terre cuite').plus(Piece().tourne((0, 0, 0), [(.0, .058), (.036, .066), (.05, .06), (.082, .03), (.098, 0), (.092, 0), (.074, .03), (0, .052)][::-1], 20, tuile=.5).pose(None, (-12.44, Y+.36, t)))
    for k in range(5): q = Piece().bloc((0, 0, 0), (.36-.006*k, .46-.008*k, .034), b=.015, use=.008, s=k, tuile=.6); L('Couverture_pliee', 'toile brune').plus(q.pose(rot(UP, .06+.02*k), (-12.74, Y+.42, t+.018+.031*k)))
    R['part'] = dict(c=[-12.45, Y, t+.003], n=[0, 0, 1], u=[-1, 0, 0]); R['lampe'] = [-12.7, -2.2, 0]
    for k in range(3): auberge.chandelle(L, (-16.6, -5.2+3.*k, t), .05+.03*k, s=k)
    # ecole : petits bancs, tablettes d'ardoise, une etagere basse
    for k, (a, b) in enumerate(((-12.6, 6.4), (-14.2, 6.4), (-15.8, 6.4), (-12.6, 8.4), (-14.2, 8.4), (-15.8, 8.4))):
        p = L('Mobilier', 'bois'); p.bloc((a, b, SOL+.30), (.3, 1.35, .04), b=.01, use=.005, s=k, fil=1); p.bloc((a-.42, b, SOL+.52), (.34, 1.4, .035), rot([0, 1, 0], -.14), b=.01, use=.005, s=k+7, fil=1)
        for s in (-1, 1): p.poutre((a, b+s*.5, SOL), (a, b+s*.5, SOL+.29), .06, .2); p.poutre((a-.42, b+s*.55, SOL), (a-.42, b+s*.55, SOL+.51), .06, .22)
        for s in (-1, 1):
            if g.random() < .75: c = V(a-.42, b+s*.33+g.normal(0, .03), SOL+.548); Q = rot([0, 1, 0], -.14)@rot(UP, g.normal(0, .15)); L('Ardoises', 'fer').bloc(c, (.17, .24, .008), Q, b=.002); [L('Ardoises_cadre', 'bois').bloc(c+Q@V(*o, .002), (*e, .016), Q, b=.003) for o, e in (((.09, 0), (.02, .28)), ((-.09, 0), (.02, .28)), ((0, .13), (.17, .02)), ((0, -.13), (.17, .02)))]
    R['tardive'] = dict(c=[-15.8-.42, 8.4+.02, SOL+.5455], n=[-.1395, 0, .99], u=[-.99, 0, -.1395]); L('Chaire', 'bois').bloc((-18.2, 7.3, SOL+.09), (1.4, 2.6, .18), b=.02, use=.008, fil=1); auberge.banc(L, (-18.4, 7.3, SOL+.18), 1.571, 1.1, s=60)
    for z in (.5, 1., 1.5): L('Etageres', 'bois').bloc((-13.6, 9.62, SOL+z), (2.6, .28, .04), b=.006, use=.004, s=int(z*9), fil=0)
    for a in (-14.86, -12.34): L('Etageres', 'bois').bloc((a, 9.62, SOL+.85), (.05, .3, 1.7), b=.006, use=.004, fil=2)
    # scriptorium : pupitres inclines contre les fenetres, armoires a livres videes
    for k, (a, b, r) in enumerate(((-17.7, 11.7, 0), (-17.7, 14., 0), (-14.6, 14.6, -np.pi/2), (-13., 11.6, .12))):
        q = Piece(); q.bloc((0, 0, .98), (.62, .92, .035), rot([0, 1, 0], .42), b=.008, use=.004, s=k, fil=1); q.bloc((.27, 0, .885), (.03, .92, .05), rot([0, 1, 0], .42), b=.005, fil=1)
        for s in (-1, 1): q.poutre((-.24, s*.4, 0), (-.24, s*.4, 1.05), .06, .06); q.poutre((.22, s*.4, 0), (.22, s*.4, .85), .06, .06); q.poutre((-.24, s*.4, .2), (.22, s*.4, .2), .04, .05)
        q.poutre((-.24, -.4, .2), (-.24, .4, .2), .04, .05); T = rot(UP, r); L('Pupitres', 'bois').plus(q.pose(T, (a, b, SOL))); W = lambda *o: T@V(*o)+V(a, b, SOL)
        s0 = Piece().tourne((0, 0, .46), [(0, 0), (.17, 0), (.175, .035), (0, .04)], 12); [s0.poutre((.12*np.cos(o), .12*np.sin(o), .47), (.17*np.cos(o), .17*np.sin(o), 0), .035, .035) for o in (.5, 2.6, 4.7)]; L('Tabourets', 'bois').plus(s0.pose(rot([1, 0, 0], 0) if k != 3 else rot(UP, .4)@rot([1, 0, 0], 1.5), W(.72, 0, 0 if k != 3 else .18)))
        if k == 3: N = T@rot([0, 1, 0], .42)@V(0, 0, -1); R['copiste'] = dict(c=(W(0, 0, .98)+N*.021).tolist(), n=N.tolist(), u=(T@rot([0, 1, 0], .42)@V(1, 0, 0)).tolist())
        auberge.vaisselle(L, tuple(W(-.24, .3, 1.115)), 'chope', k) if k % 2 else None
    for z in (.1, .55, 1., 1.45, 1.9): L('Etageres', 'bois').bloc((-11.9+.0, 15.42, SOL+z), (2.6, .34, .04), b=.006, use=.004, s=int(z*9), fil=0)
    for a in (-13.18, -11.9, -10.62): L('Etageres', 'bois').bloc((a, 15.42, SOL+1.), (.05, .36, 1.95), b=.006, use=.004, fil=2)
    for k in range(5): a = V(-12.8+.3*k, 15.4, SOL+.12+.45*(k % 2)); L('Livres', 'cuir').bloc(a+UP*.13, (.06, .2, .26), rot([0, 1, 0], .12*k), b=.008, use=.003, s=k)
    return R


def cour(L):
    g = np.random.default_rng(12); c = V(3.7, 6.2, 0); p = L('Puits', 'pierre claire')   # puits
    for r in range(3):
        for k in range(11): a = (k+.5*(r % 2))*2*np.pi/11; p.bloc(c+V(np.cos(a)*.72, np.sin(a)*.72, .13+.27*r), (.3, .405, .26), rot(UP, a), b=.03, use=.014, s=k+11*r, tuile=1.3)
    L('Puits_fond', 'charbon').tourne(tuple(c), [(0, .3), (.62, .3)][::-1], 20)
    for s in (-1, 1): L('Puits_bois', 'bois').poutre(c+V(0, s*.98, -.1), c+V(0, s*.98, 2.05), .12, .12, use=.01, s=s)
    L('Puits_bois', 'bois').poutre(c+V(0, -1.12, 1.98), c+V(0, 1.12, 1.98), .13, .13, use=.01, s=5); w = np.linspace(0, 2*np.pi, 7)[:-1]; L('Cordes', 'toile').balaye([c+V(.02*np.sin(z*5), .1, 2.-z) for z in np.linspace(0, 1.05, 12)], np.stack([np.cos(w), np.sin(w)], 1)*.012, tuile=.4)
    for x, y, a in ((-3.7, -8., 1.1), (3.9, -9.5, 2.6), (-3.8, 9.4, 4.)): L('Arbres', 'ecorce').plus(route.arbre(np.random.default_rng(int(x*9+y+60)), 4.2, .13).pose(rot(UP, a), (x, y, H(x, y)-.05)))
    for x, y, a in ((-14, -21, .5), (13, -19, 2.), (24, -17, 5.), (15, 17, .3), (29, 15, 2.8), (-9, -48, .7), (10, -58, 2.), (-9.5, 47, 4.4), (9, 61, 1.)): L('Arbres', 'ecorce').plus(route.arbre(np.random.default_rng(int(x*7+y+200)), g.uniform(4.4, 6.2), g.uniform(.13, .19)).pose(rot(UP, a), (x, y, H(x, y)-.05)))
    for k, (x, y) in enumerate(((-3.8, -3.4), (-3.8, 3.8), (3.8, -4.6), (3.8, 1.4))):   # carres d'herbes medicinales
        for s in (-1, 1): L('Carres', 'bois').poutre((x-.95, y+s*.8, .1), (x+.95, y+s*.8, .1), .07, .2, s=k); L('Carres', 'bois').poutre((x+s*.95, y-.8, .1), (x+s*.95, y+.8, .1), .07, .2, s=k+4)
        for _ in range(26): a = g.uniform(0, 6.3); q = V(x+g.uniform(-.8, .8), y+g.uniform(-.65, .65), .05); touffe(L, g, q, 6, .5)
    for x0, y0, x1, y1 in ((11.2, -9.2, 17.4, -10.6), (11.4, -12.6, 17.2, -13.4)):   # linge des malades
        for x, y in ((x0, y0), (x1, y1)): L('Clotures', 'bois').poutre((x, y, -.2), (x+.05, y, 2.05), .08, .08, s=int(x*3))
        a, b = V(x0, y0, 2.), V(x1, y1, 2.); t = np.linspace(0, 1, 26); ch = a+(b-a)*t[:, None]-UP*(.22*np.sin(np.pi*t))[:, None]; L('Cordes', 'toile').balaye(ch, np.stack([np.cos(w), np.sin(w)], 1)*.007, tuile=.4, bouts=False)
        for k in range(3):
            t0 = .1+.29*k; n = 22; u, v = np.meshgrid(np.linspace(0, .22, n), np.linspace(0, 1, 16), indexing='ij'); B = a+(b-a)*(t0+u)[..., None]-UP*(.22*np.sin(np.pi*(t0+u)))[..., None]; N = np.cross((b-a)/np.linalg.norm(b-a), UP); hq = g.uniform(1.1, 1.5); Q = B-UP*(v*hq)[..., None]+N*(.05*np.sin(u*55+k*2)*v+.12*v*np.sin(k+u*9))[..., None]; m = fbm(np.stack([u*6, v*2, 0*u+k+y0], -1)[:-1, :-1], 1.6, 3, 8) < .55-.35*v[:-1, :-1]**4
            for e in (0, 1): L('Linge', ('lin', 'toile', 'toile brune')[k]).grille(Q+N*.004*(1-2*e), np.stack([u*6.3, v*hq], -1)/.7, masque=m, envers=bool(e))
    # a portee de ceux qui entreront : eau, pain, couvertures
    auberge.table(L, (8.75, -4.2, SOL), 1.571, 1.9, s=77); z = SOL+.785
    for k, y in enumerate((-4.9, -4.68, -3.5)): auberge.vaisselle(L, (8.72, y, z), 'cruche' if k < 2 else 'bol', 3*k)
    for k in range(4): P = Piece().tourne((0, 0, 0), [(0, 0), (.12, .0), (.145, .035), (.12, .085), (.05, .11), (0, .112)], 16, tuile=.5, bosse=lambda P, k=k: P*(1+.09*bruit(P*5+k, 1.)[..., None])); L('Pains', 'terre cuite').plus(P.pose(None, (8.7+.02*k, -4.38+.27*k, z)))
    for k in range(6): L('Couverture_pile', ('toile brune', 'toile', 'lin')[k % 3]).plus(Piece().bloc((0, 0, 0), (.5, .62, .06), b=.025, use=.012, s=k, tuile=.6).pose(rot(UP, g.normal(0, .06)), (9.05, -6.3, SOL+.035+.057*k)))
    for y in (-7.4, -8.3): auberge.ballot(L, (9.0, y, SOL), .24, int(-y*3), 'toile brune')
    auberge.banc(L, (-9.05, 1.4, SOL), 1.571, 1.8, s=78); auberge.banc(L, (9.05, 3.2, SOL), 1.571, 1.8, s=79)
    for k in range(60):   # pierres tombees au pied des murs ruines
        i = g.integers(4); x, y = [(g.normal(6.3, .8), g.normal(11., 1.6)), (g.normal(21, 2.4), -YP+g.normal(0, 1.4)), (g.normal(14.4, 1.8), YP+g.normal(0, 1.2)), (g.normal(-23, 2), -YP+g.normal(0, 1.2))][i]; r = g.uniform(.1, .32); L('Rochers', 'pierre').plus(rocher(g, r, 8).pose(rot(UP, g.uniform(0, 6)), (x, y, max(H(x, y), SOL if i == 0 and x > 5.8 else -9)+r*.3)))


def touffe(L, g, p, k, h, nom='Herbe_cour'):
    a = g.uniform(0, 6.28, k); l = g.uniform(.4, 1., k)*h; o = g.normal(0, .07, (k, 2)); d = np.stack([np.cos(a), np.sin(a)], 1); w = np.stack([-d[:, 1], d[:, 0]], 1)*.009; B = np.c_[p[0]+o[:, 0], p[1]+o[:, 1], np.full(k, p[2]-.02)]; M = B+np.c_[d*l[:, None]*.18, l*.62]; T = B+np.c_[d*l[:, None]*.55, l*.9]; W = np.c_[w, np.zeros(k)]
    q = np.concatenate([np.stack([B-W, B+W, M+W*.8, M-W*.8], 1), np.stack([M-W*.8, M+W*.8, T, T], 1)]); c = np.zeros((2*k, 4, 3)); c[..., 0] = 1; c[..., 1] = g.random(); c[:k, 2:, 2] = .62; c[k:, :2, 2] = .62; c[k:, 2:, 2] = 1; L(nom, 'herbe').quads(q, np.zeros((2*k, 4, 2)), c)


def herbe(L):
    """Touffes au bord du chemin, tirees d'un bloc ; au-dela de 9 m un brin n'a plus qu'un quadrilatere."""
    g = np.random.default_rng(66); m = 5600; y = g.uniform(-78, 90, m); al = g.choice([-1, 1], m)*(2.9+g.exponential(5.5, m)); x = axe(y)+al
    ok = (np.abs(al) < 34) & ~interieur(x, y, .55) & (np.abs(np.abs(y)-YP) > .7) & (fbm(np.stack([x, y, 0*x], -1), .2, 2, 77) > -.08); x, y, al = x[ok], y[ok], al[ok]; z = hauteur(x, y); ok = z < 3; x, y, z, al = x[ok], y[ok], z[ok], al[ok]
    for loin in (0, 1):
        for bande in range(5):
            i = np.flatnonzero(((np.abs(al) > 9) == loin) & (((y+78)//34).astype(int) == bande)); i = np.repeat(i, g.integers(5, 9, len(i))); k = len(i)
            if not k: continue
            h = .25+.3*np.abs(np.sin(i*12.99)); a = g.uniform(0, 6.28, k); l = g.uniform(.4, 1., k)*h; o = g.normal(0, .07, (k, 2)); d = np.stack([np.cos(a), np.sin(a)], 1); w = np.stack([-d[:, 1], d[:, 0]], 1)*(.013 if loin else .009); W = np.c_[w, np.zeros(k)]
            B = np.c_[x[i]+o[:, 0], y[i]+o[:, 1], z[i]-.02]; M = B+np.c_[d*l[:, None]*.18, l*.62]; T = B+np.c_[d*l[:, None]*.55, l*.9]; t = .5+.5*np.sin(i*78.2)
            if loin: q = np.stack([B-W, B+W, T+W*.15, T-W*.15], 1); c = np.ones((k, 4, 3)); c[:, :, 2] = [0, 0, 1, 1]; c[:, :, 1] = t[:, None]
            else: q = np.concatenate([np.stack([B-W, B+W, M+W*.8, M-W*.8], 1), np.stack([M-W*.8, M+W*.8, T, T], 1)]); c = np.zeros((2*k, 4, 3)); c[..., 0] = 1; c[..., 1] = np.r_[t, t][:, None]; c[:k, 2:, 2] = .62; c[k:, :2, 2] = .62; c[k:, 2:, 2] = 1
            L(f'Herbe_{bande}', 'herbe').quads(q, np.zeros((len(q), 4, 2)), c)
    print('touffes', len(x))


if __name__ == '__main__':
    S = sys.argv[1]; L = Lot(); relief(L); R = {'edit': enceinte(L)}; cloitre(L); R.update(eglise(L)); R.update(aile(L)); cour(L); herbe(L)
    route.charrette(L, float(axe(-38.))+5.2, -38., 1.75); R['bornes'] = [route.borne(L, y, s, k) for k, (y, s) in enumerate([(-60, 1), (-34, -1), (36, 1), (62, -1)])]
    R['axe'] = [(float(axe(y)), float(y), H(axe(y), y)) for y in np.arange(-84, 100, 1.)]; R['lucernes'] = [(*route.au_bord(y, s)[:2], H(*route.au_bord(y, s)[:2]), route.au_bord(y, s)[2]) for y, s in ((-66, 1), (-47, -1), (-29.5, 1), (30, -1), (47, 1), (68, -1))]
    L.ecrit(S+'/abbaye.vmsh'); json.dump(R, open(sys.argv[2], 'w')); t = {k: p.tris() for k, p in L.o.items()}; print('triangles', sum(t.values())); print(', '.join(f'{k[0]} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:16]))
