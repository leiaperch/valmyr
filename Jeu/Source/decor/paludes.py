"""Les Paludes : marais noye, ponton, cabane de pecheurs, reserve de l'apothicaire, bac des Passeurs. Eau a z = 0. Usage : python paludes.py dossier_sortie reperes.json"""
import json
import sys
import numpy as np
import terrain
import abbaye
import brume
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot, vers
from maconnerie import bardeaux

V = lambda *a: np.array(a, float)
PONT, LARG = .55, 1.72                        # dessus du tablier, largeur
BANC, RB = (6.9, -32.6), (6.3, 6.4)           # banc de vase des pecheurs : centre (ecart, y), rayons
CAB, CLX, CLY = (8.1, -34.4), 1.75, 2.1       # cabane des pecheurs
RES, RLX, RLY = (4.85, 2.4), 1.95, 2.3        # reserve de l'apothicaire
BACY = (25.6, 33.4); BACX = 7.1               # ponton des Passeurs : y, ecart du bord est
GUE = (-1.95, 68.6)                           # pierre du gue
MOULIN = (-23.5, -4.)


def axe(y):
    """Ponton suivi par le joueur."""
    y = np.asarray(y, float); return (1.7*np.sin(y/17.+.4)+.7*np.sin(y/7.6))*lisse(94, 72, np.abs(y))


def file(y):
    """Ancienne route, noyee, suivie par les morts."""
    y = np.asarray(y, float); return axe(y)-4.3*lisse(-64, -50, y)*lisse(80, 67, y)


def au(y, d): return float(axe(y))+d
def tablier_z(y): y = np.asarray(y, float); return .33+(PONT-.33)*lisse(-60.5, -56, y)*lisse(70, 64, y)


def rives(x, y):
    """Bord de l'eau au sud et au nord, en y."""
    d = x-axe(y); p = np.stack([d, 0*d, 0*d], -1); b = 2.6*fbm(p, .11, 3, 41)
    return -60.2+b*lisse(1, 6, np.abs(d)), 69.2+3.4*lisse(-.7, -2.3, d)+b*lisse(2.5, 8, np.abs(d))


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); d = x-axe(y); al = np.abs(d); f = np.abs(x-file(y))
    m = -.98+.5*fbm(p, .16, 3, 42)+.16*fbm(p, .6, 3, 43); m = m+1.05*lisse(.12, .42, fbm(p, .065, 3, 44))*lisse(7, 13, al)*lisse(4, 9, f)
    m = m+(np.minimum(m, -.62)-m)*lisse(3.2, 1.6, al); m = m+(-.86+.05*fbm(p, .9, 3, 45)-m)*lisse(3.4, 1.7, f)
    r = np.hypot((x-au(BANC[1], BANC[0]))/RB[0], (y-BANC[1])/RB[1])+.05*fbm(p, .5, 3, 46); m = m+(np.maximum(m, .25+.05*fbm(p, .8, 3, 47))-m)*lisse(1.14, .84, r)
    t = .33+.02*fbm(p, 1.7, 3, 4)+lisse(2.4, 9, al)*(.1+.14*fbm(p, .42, 4, 5)+.4*fbm(p, .09, 3, 8))+lisse(24, 80, al)*(2.*fbm(p, .03, 3, 9)+.5)-.05*np.exp(-((al-.82)/.2)**2)
    s, n = rives(x, y); k = np.maximum(lisse(s+5.5, s-1.6, y), lisse(n-5.5, n+1.6, y)); return m+(t-m)*k


H = lambda x, y: float(hauteur(x, y))
terrain.axe, terrain.hauteur = axe, hauteur
import route, auberge
route.H = H; route.axe = axe; abbaye.H = H


def relief(L):
    x = np.r_[np.arange(-260, -60, 25), np.arange(-60, -30, 3), np.arange(-30, -8, .75), np.arange(-8, 14, .36), np.arange(14, 30, .75), np.arange(30, 60, 3), np.arange(60, 261, 25)]
    y = np.r_[np.arange(-260, -110, 25), np.arange(-110, -84, 3), np.arange(-84, 98, .6), np.arange(98, 130, 3), np.arange(130, 261, 25)]
    X, Y = np.meshgrid(x, y, indexing='ij'); X = X+axe(Y)*np.exp(-(X/26)**2); Q = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); al = np.minimum(np.abs(X-axe(Y))+3*(np.abs(Y-4) < 60), np.abs(X-file(Y)))
    v = lisse(2.3, 1.2, al+fbm(p, .7, 3, 31)*.7); bo = np.clip(np.exp(-((al-.82)/.3)**2)*.6+lisse(.12, .5, fbm(p, .28, 3, 35))*.6+lisse(.42, .05, Q), 0, 1); c = np.stack([np.ones_like(v), v, bo], -1)
    bx = [0, *np.searchsorted(x, (-30, -2, 14, 30)), len(x)-1]; by = [0, *np.searchsorted(y, (-50, -15, 20, 55)), len(y)-1]
    for i in range(5):
        for j in range(5): a, b, e, f = bx[i], bx[i+1]+1, by[j], by[j+1]+1; P = np.stack([X, Y, Q], -1)[a:b, e:f]; L(f'Terrain_{i}{j}', 'sol').grille(P, P[..., :2]/2.4, c[a:b, e:f])


def rond(r, n=9): a = np.linspace(0, 2*np.pi, n, endpoint=False); return np.stack([r*np.cos(a), r*np.sin(a)], 1)


def pieu(L, nom, x, y, z0, z1, r=.075, s=0, pench=.05):
    """Rondin plante, tete usee en biseau, gonfle et noirci pres de l'eau."""
    g = np.random.default_rng(s+int(abs(x*31+y*17))); t = np.linspace(0, 1, 9); d = g.normal(0, pench, 2); C = np.stack([x+d[0]*(t*(z1-z0)+z0), y+d[1]*(t*(z1-z0)+z0), z0+t*(z1-z0)], 1); C[:, :2] += .02*np.stack([bruit(C, 1.4, s), bruit(C, 1.4, s+3)], 1)
    e = 1+.12*bruit(C, 3., s)-.22*lisse(.94, 1, t)+.1*np.exp(-(C[:, 2]/.2)**2); L(nom, 'bois').balaye(C, rond(r), e, 1.5)


def planches(L, nom, a, b, z0, haut, trous=(), mat='bois', s=0, ep=.026, manque=0.):
    """Paroi de planches verticales de a vers b, l'exterieur a droite ; trous : (u0, u1, z0, z1)."""
    g = np.random.default_rng(s); a, b = V(*a), V(*b); l = np.linalg.norm(b-a); t = (b-a)/l; n = V(t[1], -t[0]); m = L(nom, mat); u = 0.
    while u < l-.02:
        w = min(g.uniform(.15, .24), l-u); c = u+w/2; u += w
        if g.random() < manque: continue
        dedans = [q for q in trous if q[0]-.02 < c < q[1]+.02]; bouts = [(z0+g.uniform(-.06, .02), haut(c)-g.uniform(0, .02))]
        for q in dedans: bouts = [(bouts[0][0], q[2]), (q[3], bouts[0][1])]
        o = g.normal(0, .006); v = g.normal(0, .012)
        for z, h in bouts:
            if h-z < .05: continue
            Z = np.linspace(z, h, 4); C = np.stack([a[0]+t[0]*c+n[0]*(o+v*(Z-z)/2), a[1]+t[1]*c+n[1]*(o+v*(Z-z)/2), Z], 1); k = w/2-g.uniform(.003, .008); m.balaye(C, [(-k, -ep/2), (k, -ep/2), (k, ep/2), (-k, ep/2)], tuile=1.5, haut=(*n, 0))


def ponton(L):
    """Tablier de planches sur pieux, garde-corps de corde par endroits. Rend les murs invisibles des bords."""
    g = np.random.default_rng(50); y = -60.6; k = 0
    while y < 70.4:
        w = g.uniform(.17, .25); t = float((axe(y+.3)-axe(y-.3))/.6); usure = 46 < y < 60; perdu = g.random() < (.13 if usure else .035)
        if not perdu:
            l = LARG*g.uniform(.94, 1.05); casse = usure and g.random() < .16; o = g.normal(0, .03)
            if casse: l *= .62; o += g.choice([-1, 1])*.32
            R = rot(UP, np.arctan(t)+g.normal(0, .012))@rot([0, 1, 0], g.normal(0, .009))@rot([1, 0, 0], g.normal(0, .02)); L('Plancher_ponton', 'bois').bloc((au(y, o), y, float(tablier_z(y))-.025+g.normal(0, .004)), (l, w-.012, .045), R, b=.007, use=.006, s=k, tuile=1.5, fil=0)
        y += w; k += 1
    Y = np.arange(-60.4, 70.3, .8)
    for s in (-1, 1):
        for i in range(0, len(Y)-1, 4): q = Y[i:i+5]; L('Longerons', 'bois').balaye(np.stack([axe(q)+s*.56, q, tablier_z(q)-.13], 1), [(-.05, -.07), (.05, -.07), (.05, .07), (-.05, .07)], tuile=1.5)
    T = []; hauts = {}
    for i, y in enumerate(np.arange(-57.5, 69, 3.1)):
        for s in (-1, 1):
            x = au(y, s*.86); garde = (i//5+(s > 0)) % 3 != 0 and not (s > 0 and any(a-.4 < y < b+.4 for a, b in OUVERT)); z1 = float(tablier_z(y))+(g.uniform(.82, 1.) if garde else g.uniform(.05, .3)); pieu(L, 'Pieux', x, y, H(x, y)-.5, z1, g.uniform(.062, .085), i, .025)
            if garde: hauts[i, s] = V(x, y, z1-.12)
        z = float(tablier_z(y))-.24; L('Longerons', 'bois').poutre((au(y, -.95), y, z), (au(y, .95), y, z), .1, .12, s=i)
    for (i, s), a in hauts.items():
        b = hauts.get((i+1, s))
        if b is None: continue
        t = np.linspace(0, 1, 12)[:, None]; P = a+(b-a)*t-UP*(.12+.1*g.random())*4*t*(1-t); brume.toron(L, P, .014, pas=.05); brume.tours(L, (a[0], a[1]), .082, 3, a[2]-.03)
    y = np.arange(-57, 68.1, 1.5); mu = []
    for s in (-1, 1):
        for a, b in zip(y[:-1], y[1:]):
            if s > 0 and any(c < b and a < d for c, d in OUVERT):   # rogne aux ouvertures
                for c, d in OUVERT:
                    if c < b and a < d:
                        if a < c: mu.append((V(au(a, .84), a, tablier_z(a)), V(au(c, .84), c, tablier_z(c))))
                        if d < b: mu.append((V(au(d, .84), d, tablier_z(d)), V(au(b, .84), b, tablier_z(b))))
                continue
            mu.append((V(au(a, s*.84), a, tablier_z(a)), V(au(b, s*.84), b, tablier_z(b))))
    return mu


OUVERT = [(-33.2, -31.5), (1.7, 3.1), (BACY[0]+.2, BACY[1]-.2)]


def rivages():
    """Murs invisibles le long des deux rives, ouverts au ponton."""
    mu = []
    for nord in (0, 1):
        for s in (-1, 1):
            P = [V(au(68. if nord else -57., s*.84), 68. if nord else -57., .3)]
            for d in np.r_[1.3, 2, 3, 4.5, 6, 8, np.arange(10.5, 31, 3)]:
                y = np.arange(62, 84, .1) if nord else np.arange(-50, -76, -.1); h = hauteur(axe(y)+s*d, y); i = int(np.argmax(h > -.13)); P.append(V(float(axe(y[i]))+s*d, y[i], h[i]))
            mu += list(zip(P[:-1], P[1:]))
    return mu


def panneau(L):
    """Tarif du passage : planches peintes sous un petit toit."""
    y = -62.2; x = au(y, 2.35); z = H(x, y); R = rot(UP, -.6); T = (x, y, z); b = Piece(); f = Piece()
    for s in (-1, 1): b.poutre((s*.78, .02, -.5), (s*.78, .02, 2.42), .13, .13, s=4+s); b.poutre((s*.78, .02, 2.0), (s*.42, .02, 2.36), .07, .07, s=9+s)
    for k in range(7): f.bloc((0, -.07, .78+.2*k), (1.8, .034, .197), rot([0, 1, 0], (.003, -.004, .002, .005, -.003, .001, -.002)[k]), b=.006, use=.006, s=20+k, tuile=1.5, fil=0)
    for s in (-1, 1): b.poutre((s*.6, -.035, .66), (s*.6, -.035, 2.1), .05, .035)
    p = Piece()
    for s in (-1, 1): e = [V(s*1.15, -s*.34-.02, 2.28), V(-s*1.15, -s*.34-.02, 2.28), V(-s*1.15, -.02, 2.56), V(s*1.15, -.02, 2.56)]; bardeaux(p, *e, s=60+s, pas=.17)
    L('Panneau', 'bois').plus(b.pose(R, T)); L('Panneau_tarif', 'bois pale').plus(f.pose(R, T)); L('Panneau_toit', 'bardeau').plus(p.pose(R, T))
    return dict(c=(R@V(0, -.0895, 1.38)+T).tolist(), n=(R@V(0, -1, 0)).tolist(), u=[0, 0, 1])


def botte(L, c, a, couche=0., s=0):
    C = np.array([(0, 0, .37), (0, 0, .29), (0, -.004, .2), (0, .002, .125), (0, .03, .075), (0, .085, .058), (0, .15, .045), (0, .205, .036), (0, .245, .028)], float)
    t0 = np.linspace(0, 1, len(C)); t = np.linspace(0, 1, 22); C = np.stack([np.interp(t, t0, C[:, k]) for k in range(3)], 1); C[1:-1] = (C[:-2]+2*C[1:-1]+C[2:])/4
    lx = np.interp(t, t0, [.064, .06, .054, .046, .044, .046, .049, .041, .012]); ly = np.interp(t, t0, [.074, .07, .064, .062, .066, .055, .042, .033, .014]); d = np.gradient(C, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); N = np.cross(d, V(1, 0, 0)); w = np.linspace(0, 2*np.pi, 16, endpoint=False)
    P = C[:, None]+np.cos(w)[None, :, None]*lx[:, None, None]*V(1, 0, 0)+np.sin(w)[None, :, None]*ly[:, None, None]*N[:, None]; pli = .007*np.sin(P[..., 2]*85+3*np.cos(w))*lisse(.08, .16, P[..., 2])*lisse(.33, .24, P[..., 2]); P[..., :2] += (pli[..., None]+.006*bruit(P, 14, s)[..., None])*np.stack([np.cos(w), np.sin(w)], -1); P[..., 2] = np.maximum(P[..., 2], .014)
    m = Piece().grille(P, fv=True, tuile=.5); i = P[:7]*V(.93, .93, 1)+V(0, 0, .0); n = Piece().grille(i, fv=True, tuile=.5, envers=True); q = np.stack([P[0], i[0]]); m.grille(q, fv=True, tuile=.5, envers=True)
    m.bloc((0, .095, .008), (.088, .3, .016), b=.006, tuile=.5); m.bloc((0, -.03, .012), (.08, .07, .026), b=.006, tuile=.5)
    R = rot(UP, a)@rot([0, 1, 0], couche); c = V(*c)+(UP*.062 if couche else 0); L('Bottes', 'cuir').plus(m.pose(R, c)); L('Bottes_dedans', 'charbon').plus(n.pose(R, c))


def berceau(L, c, a):
    m = Piece(); u = np.linspace(-.36, .36, 6); w = np.linspace(np.pi*1.02, np.pi*1.98, 11); R = rot(UP, a)
    for k in range(10):   # douves
        q = np.array([w[k]+.012, w[k+1]-.012]); r = np.array([[.2, .19], [.184, .174]]); P = np.stack([np.stack([np.broadcast_to(u[:, None], (6, 2)), np.broadcast_to(r[e, 0]*np.cos(q)*(1+.12*u[:, None]), (6, 2)), np.broadcast_to(.27+r[e, 1]*np.sin(q), (6, 2))], -1) for e in (0, 1)])
        m.grille(P[0], np.stack([np.broadcast_to(q*.2, (6, 2)), np.broadcast_to(u[:, None], (6, 2))], -1)/1.5+k*.31, envers=True); m.grille(P[1], np.stack([np.broadcast_to(q*.2, (6, 2)), np.broadcast_to(u[:, None], (6, 2))], -1)/1.5+k*.31)
        for j in (0, 1): m.grille(np.stack([P[0][:, j], P[1][:, j]]), tuile=1.5, envers=j == 0)
    for s, h in ((-1, .46), (1, .36)):   # chevets
        for k in range(4): y = (k-1.5)*.1; b = .27-np.sqrt(max(0, .2**2-(abs(y)-.03)**2)); m.bloc((s*.365, y, (b+h-.06*abs(k-1.5)**2*.5)/2), (.02, .098, h-.06*abs(k-1.5)**2*.5-b), b=.005, use=.003, s=k, tuile=1.5, fil=2)
        t = np.linspace(-1, 1, 9); m.balaye(np.stack([s*.3+0*t, t*.27, .02+.085*t**2], 1), [(-.018, -.022), (.018, -.022), (.018, .022), (-.018, .022)], tuile=1.5); [m.poutre((s*.3, e*.13, .03), (s*.33, e*.15, .2), .025, .025, use=.001) for e in (-1, 1)]
    L('Berceau', 'bois pale').plus(m.pose(R, c)); n = 22; X, Y = np.meshgrid(np.linspace(-.33, .2, n), np.linspace(-1, 1, n), indexing='ij'); p = np.stack([X*4, Y, 0*X], -1); f = .27-.165*np.sqrt(np.clip(1-(Y*.95)**2, .05, 1))+.022+.03*fbm(p, 1.7, 3, 3)+.05*np.exp(-((X-.13)/.05)**2); L('Berceau_lange', 'lin').grille(np.stack([X, Y*.165, f], -1)@R.T+V(*c), np.stack([X, Y*.2], -1)/.5)


def coque(m, W, l=4.2, b=.62, h=.42, ep=.02):
    """Barque a clins : 5 virures par bord, exterieur et interieur."""
    u = np.linspace(-1, 1, 25); lg = np.sqrt(np.clip(1-np.abs(u)**2.6, 0, 1)); q = h*(1+.35*np.abs(u)**2.5)
    for s in (-1, 1):
        for k in range(5):
            for e, inv in ((0, s > 0), (ep, s < 0)):
                g = []
                for t in (k/5, (k+1)/5+.02): a = t*1.35; g.append(np.stack([u*l/2, s*np.maximum((b-e)*lg*np.sin(a)/np.sin(1.35)+.012*(1-(t*5-k))*(e == 0)*(k > 0)*lg, .015), q*(1-np.cos(a))/(1-np.cos(1.35))+.25*h*np.abs(u)**3*(1-t)+e], -1))
                P = np.stack(g, 1); m.grille(W(P), np.stack([np.broadcast_to(np.array([0, .17]), (25, 2)), np.broadcast_to(u[:, None]*l/2, (25, 2))], -1)/1.5+k*.23, envers=inv)
        a = 1.35; P = np.stack([u*l/2, s*np.maximum(b*lg, .02), q+.005], -1); m.balaye(W(P), [(-.022, -.018), (.022, -.018), (.022, .018), (-.022, .018)], tuile=1.5)
    P = np.stack([u*l/2, 0*u, .25*h*np.abs(u)**3-.015], -1); m.balaye(W(P), [(-.025, -.03), (.025, -.03), (.025, .03), (-.025, .03)], tuile=1.5)


def nasse(L, c, a, l=.8, r=.17):
    m = L('Nasses', 'jute'); R = rot(UP, a); W = lambda P: np.asarray(P)@R.T+V(*c)
    f = lambda t: r*(.55+.45*np.sin(np.pi*np.clip(t*1.1, 0, 1)))*(1-.55*lisse(.75, 1, t))
    for k in range(15): w = k/15*2*np.pi; t = np.linspace(0, 1, 9); m.balaye(W(np.stack([(t-.5)*l, f(t)*np.cos(w), r+f(t)*np.sin(w)], 1)), rond(.0045, 4), tuile=.3, bouts=False)
    for t in np.linspace(0, 1, 13): w = np.linspace(0, 2*np.pi, 17); m.balaye(W(np.stack([(t-.5)*l+0*w, f(t)*1.02*np.cos(w), r+f(t)*1.02*np.sin(w)], 1)), rond(.005, 4), tuile=.3, bouts=False, haut=(1, 0, 0))


def filet(L, a, b, chute=1.25, s=0):
    a, b = V(*a), V(*b); m = L('Filets', 'toile brune'); l = np.linalg.norm(b-a); n = np.cross(b-a, UP); n /= np.linalg.norm(n)
    def S(u, v): u, v = np.asarray(u, float), np.asarray(v, float); p = np.stack([u*l, v, 0*u+s], -1); return a+(b-a)*u[..., None]-UP*(v*chute*(1-.25*np.abs(np.sin(u*7+s)))+.22*4*u*(1-u))[..., None]+n*(.09*np.sin(u*l*5+s)*(.3+v)+.05*bruit(p, 2, s))[..., None]
    for sg in (-1, 1):
        for k in np.arange(-chute, l, .085):
            t = np.linspace(0, 1, 11); u = (k+t*chute)/l; u = u if sg > 0 else 1-u; ok = (u >= 0) & (u <= 1)
            if ok.sum() < 2: continue
            P = S(u[ok], t[ok]); d = np.gradient(P, axis=0); w = np.cross(d, n); w /= np.linalg.norm(w, axis=1, keepdims=True)+1e-9; m.grille(np.stack([P-w*.0024, P+w*.0024], 1), tuile=.2)
    brume.toron(L, S(np.linspace(0, 1, 20), np.zeros(20)), .011, pas=.05)


def pecheurs(L):
    """Cabane de planches sur le banc de vase, porte fermee ; bottes et berceau sur le perron, barque, nasses, filets."""
    cx, cy = au(CAB[1], CAB[0]), CAB[1]; x0, x1, y0, y1 = cx-CLX, cx+CLX, cy-CLY, cy+CLY; z = .5; zm = 2.35; zf = zm+CLX*.8; b = L('Cabane', 'bois'); pig = lambda u: zm+.8*(CLX-np.abs(u-CLX)); por = (1.72, 2.62)   # porte cote ouest, u compte depuis y1
    planches(L, 'Cabane_murs', (x0, y1), (x0, y0), z-.12, lambda u: zm, [(*por, z-.2, 2.12)], s=1); planches(L, 'Cabane_murs', (x1, y0), (x1, y1), z-.12, lambda u: zm, s=2)
    planches(L, 'Cabane_murs', (x0, y0), (x1, y0), z-.12, pig, s=3); planches(L, 'Cabane_murs', (x1, y1), (x0, y1), z-.12, pig, [(1.35, 2.1, 1.35, 1.95)], s=4)
    for x in (x0, x1):
        for y in (y0, cy, y1): pieu(L, 'Cabane_pieux', x, y, -.5, z+.02, .1, 7, .01); b.poutre((x+.03*np.sign(cx-x), y, z), (x+.03*np.sign(cx-x), y, zm), .1, .1, s=int(y*3))
    for w in (0, 1): b.bloc((cx-.38+.27*w, y1+.03, 1.65+.05*w), (1.05, .03, .16), rot([0, 1, 0], .3-.55*w), b=.006, use=.005, s=w, tuile=1.5, fil=0)   # fenetre barree
    q = np.array([[(x0+.05, y0+.05, zm+.05), (x0+.05, y1-.05, zm+.05), (x0+.05, y1-.05, z), (x0+.05, y0+.05, z)]]); L('Cabane_noir', 'charbon').quads(q, tuile=1.5); L('Cabane_noir', 'charbon').quads(np.array([[(x1, y1-.06, z), (x1, y1-.06, zm+.6), (x0, y1-.06, zm+.6), (x0, y1-.06, z)]]), tuile=1.5)
    yp = y1-(por[0]+por[1])/2; po = L('Porte_chanson', 'bois pale')
    for k in range(5): po.bloc((x0-.004, yp-.36+.18*k, 1.31), (.032, .177, 1.6), b=.006, use=.004, s=30+k, tuile=1.5, fil=2)
    for w in (-1, 1): b.poutre((x0-.02, yp+w*.51, z), (x0-.02, yp+w*.51, 2.2), .11, .1, s=w+3)
    b.poutre((x0-.02, yp-.62, 2.18), (x0-.02, yp+.62, 2.18), .1, .12, s=6); L('Ferrures', 'fer rouille').bloc((x0-.027, yp-.3, 1.3), (.012, .05, .16), b=.004); L('Ferrures', 'fer rouille').tourne((x0-.05, yp-.3, 1.27), [(0, 0), (.02, .006), (.024, .02), (.02, .034), (0, .04)], 10)
    for k in range(5): L('Plancher_perron', 'bois').bloc((x0-.17-.24*k, cy, z-.03), (.225, 2*CLY+.1, .05), b=.007, use=.006, s=60+k, tuile=1.5, fil=1)
    for y in (y0+.1, cy, y1-.1): pieu(L, 'Cabane_pieux', x0-1.2, y, -.3, z-.06, .08, 8, .01)
    for k in range(2): L('Plancher_marche', 'bois').bloc((x0-1.42-.26*k, yp, .43-.1*k), (.27, 1.1, .05), b=.007, use=.006, s=70+k, tuile=1.5, fil=1)
    for k in range(4): L('Plancher_marche', 'bois').bloc((au(-32.35, 1.0+.25*k), -32.35, .395-.02*k), (.235, 1.5, .05), b=.007, use=.007, s=75+k, tuile=1.5, fil=1)   # passage du ponton au banc
    for w in (-1, 1): L('Cabane_pieux', 'bois').poutre((au(-32.35, .8), -32.35+w*.6, .36), (au(-32.35, 1.95), -32.35+w*.6, .27), .09, .08, s=w+9)
    xo = CLX+.42; ya, yb = y0-.3, y1+.3; zb = zm+.02-.8*.42; zh = zf+.1
    for y in np.linspace(y0+.1, y1-.1, 5):
        for s in (-1, 1): b.poutre((cx+s*xo*.98, y, zb-.07), (cx, y, zh-.07), .08, .1, s=int(y*7)+s)
    for s in (-1, 1): A, C = ((cx+s*xo, ya, zb), (cx+s*xo, yb, zb)) if s > 0 else ((cx+s*xo, yb, zb), (cx+s*xo, ya, zb)); fa, fc = (cx, A[1], zh), (cx, C[1], zh); bardeaux(L('Cabane_toit', 'bardeau'), A, C, fc, fa, s=80+s); L('Cabane_toit_dessous', 'bois').quads(np.array([[A, fa, fc, C]])-UP*.03, tuile=1.5)
    botte(L, (x0-.3, yp-.86, z), 1.72, 0., 1); botte(L, (x0-.34, yp-1.06, z), 1.4, 0., 2)
    berceau(L, (x0-.62, y0+.62, z), 1.45)
    # barque retournee sur deux billots
    W = lambda P: np.asarray(P)@(rot(UP, .5)@rot([1, 0, 0], np.pi)).T+V(au(-28.6, 9.9), -28.4, .72); coque(L('Barque', 'bois'), W)
    for s in (-1, 1): q = W([s*1.1, 0, .4]); L('Barque_billots', 'bois').poutre(q+V(-.35, .55, -.18), q+V(.35, -.55, -.18), .16, .16, s=s+4)
    for k, (d, y, a) in enumerate([(4.6, -36.9, .4), (5.2, -37.4, 1.2), (4.9, -36.3, -.5)]): nasse(L, (au(y, d), y, H(au(y, d), y)-.01), a)
    P = [(au(-29.6, 5.), -29.6), (au(-27.6, 7.4), -27.6)]
    for x, y in P: pieu(L, 'Perches', x, y, -.4, 2.05, .045, 3, .02)
    filet(L, (*P[0], 1.92), (*P[1], 1.95))
    # pieu de l'etui
    x, y = au(-30.1, 2.45), -30.1; pieu(L, 'Pieu_etui', x, y, -.6, 1.15, .085, 5, .03); h = H(x-.17, y-.12); d = V(-.3, .12, .95); d /= np.linalg.norm(d); e = V(x-.17, y-.12, h); L('Etui', 'cire').plus(Piece().tourne((0, 0, -.08), np.array([(0, 0), (.011, 0), (.012, .05), (.012, .083), (.0135, .084), (.0135, .1), (.011, .112), (0, .114)])*[1.9, 2.3], 12, tuile=.3).pose(vers(d), e))
    # linge noue au pieu, qui signale l'etui depuis le ponton
    a = np.linspace(0, 2*np.pi, 25); nz = h+.62+.02*np.sin(a*2); bx, by = x+.004, y+.002
    for k in range(3): L('Linge_etui', 'papier').balaye(np.stack([bx+(.094+.006*k)*np.cos(a), by+(.094+.006*k)*np.sin(a), nz+.022*k-.02], 1), rond(.014), 1+.25*bruit(np.stack([np.cos(a), np.sin(a), a*0+k], 1), 2., 7), .3)
    for k, (dx, lo) in enumerate([(-.02, .24), (.03, .31)]):
        t = np.linspace(0, 1, 14); u = np.linspace(-1, 1, 7); Tt, U = np.meshgrid(t, u, indexing='ij'); la = .022+.03*Tt
        G = np.stack([bx-.112-.02*Tt+.016*np.sin(U*3+Tt*4+k)*(.3+Tt), by-.03+dx+U*la, h+.63-lo*Tt], -1); L('Linge_etui', 'papier').grille(G, tuile=.3); L('Linge_etui', 'papier').grille(G[:, ::-1]+V(.002, 0, 0), tuile=.3)
    return dict(chanson=dict(c=[x0-.0205, yp+.0, 1.36], n=[-1, 0, 0], u=[0, 0, 1]), etui=dict(p=e.tolist(), d=d.tolist()), cabane=[[x0, y0, 0], [x1, y1, zf]], perron=[[x0-1.35, y0-.1, z], [x0, y1+.1, z]])


def flacon(m, c, R, e=1.):
    m.plus(Piece().tourne((0, 0, 0), np.array([(0, 0), (.026, 0), (.031, .006), (.033, .04), (.03, .066), (.013, .084), (.0105, .1), (.0145, .104), (.0145, .11), (.009, .11), (0, .104)])*e, 10, tuile=.3).pose(R, c))


def reserve(L):
    """Reserve de l'apothicaire : baraque sur pilotis, porte ouverte sur le ponton, etageres vides, cuve, alambic."""
    cx, cy = au(RES[1], RES[0]), RES[1]; x0, x1, y0, y1 = cx-RLX, cx+RLX, cy-RLY, cy+RLY; z = PONT; zm = 2.75; zf = zm+.75; b = L('Reserve', 'bois'); yp = cy; u = y1-yp; pente = lambda x: zf-(zf-zm)*(x-x0)/(2*RLX)   # toit a un pan, descend vers l'est
    planches(L, 'Reserve_murs', (x0, y1), (x0, y0), z-.15, lambda q: zf, [(u-.52, u+.52, z-.2, 2.55)], s=11); planches(L, 'Reserve_murs', (x1, y0), (x1, y1), z-.15, lambda q: zm, [(1.55, 2.75, 1.45, 2.2)], s=12, manque=.03)
    planches(L, 'Reserve_murs', (x0, y0), (x1, y0), z-.15, lambda q: pente(x0+q), s=13); planches(L, 'Reserve_murs', (x1, y1), (x0, y1), z-.15, lambda q: pente(x1-q), s=14, manque=.03)
    k = 0; x = x0-.02
    while x < x1: L('Plancher_reserve', 'bois').bloc((x+.12, cy, z-.028), (.232, 2*RLY, .05), b=.006, use=.005, s=90+k, tuile=1.5, fil=1); x += .24; k += 1
    xp = au(cy, LARG/2-.02); 
    if x0-xp > .03: L('Plancher_reserve', 'bois').bloc(((x0+xp)/2, yp, z-.026), (x0-xp+.06, 1.5, .05), b=.006, use=.005, s=88, tuile=1.5, fil=0)
    for X in (x0+.12, cx, x1-.12):
        for Y in (y0+.12, y1-.12): pieu(L, 'Reserve_pieux', X, Y, H(X, Y)-.5, z-.12, .1, 9, .012)
    for X in (x0+.06, x1-.06):
        for Y in (y0+.06, y1-.06): b.poutre((X, Y, z), (X, Y, pente(X)), .11, .11, s=int(X*5+Y))
    for w in (-1, 1): b.poutre((x0+.02, yp+w*.56, z), (x0+.02, yp+w*.56, 2.62), .1, .1, s=w+3)
    b.poutre((x0+.02, yp-.7, 2.6), (x0+.02, yp+.7, 2.6), .1, .12, s=6); b.poutre((x1-.02, cy-.75, 1.42), (x1-.02, cy+.8, 1.42), .1, .06, s=7); b.poutre((x1-.02, cy-.75, 2.23), (x1-.02, cy+.8, 2.23), .1, .07, s=8)
    for Y in np.linspace(y0+.08, y1-.08, 6): b.poutre((x0-.4, Y, zf+.03), (x1+.4, Y, zm-.08), .09, .12, s=int(Y*9))
    s0 = (zf-zm)/(2*RLX); A, B, C, D = (x1+.42, y0-.3, zm+.06-.42*s0), (x1+.42, y1+.3, zm+.06-.42*s0), (x0-.42, y1+.3, zf+.06+.42*s0), (x0-.42, y0-.3, zf+.06+.42*s0); bardeaux(L('Reserve_toit', 'bardeau'), A, B, C, D, s=95); L('Reserve_toit_dessous', 'bois').quads(np.array([[A, D, C, B]])-UP*.03, tuile=1.5)
    # etageres vides, quatre tablettes au nord et au sud
    et = L('Etageres', 'bois')
    for sy, Y in ((1, y1-.2), (-1, y0+.2)):
        for h in (.95, 1.35, 1.75, 2.15): et.bloc((cx+.05, Y, z+h-.5), (2*RLX-.7, .28, .028), rot([0, 1, 0], (.0, .004, -.005, .02)[int((h-.95)/.4)]*sy), b=.005, use=.004, s=int(h*9)+sy, tuile=1.5, fil=0)
        for X in (x0+.42, cx+.05, x1-.32): et.poutre((X, Y-.11*sy, z), (X, Y-.11*sy, z+1.75), .05, .05, s=int(X*7)); et.poutre((X, Y+.11*sy, z), (X, Y+.11*sy, z+1.75), .05, .05, s=int(X*7)+3)
    # cuve : demi-tonneau
    cu = V(cx+.95, cy-.75, z); m, f = L('Cuve', 'bois'), L('Cuve_cercles', 'fer rouille'); a = np.linspace(0, 2*np.pi, 23)
    for k in range(22):
        w = np.linspace(a[k]+.006, a[k+1]-.006, 3); Z = np.linspace(0, .58, 4)[:, None]; r = .46+.09*Z/.58
        for e, inv in ((0, True), (.03, False)): P = np.stack([(r-e)*np.cos(w), (r-e)*np.sin(w), np.broadcast_to(Z, (4, 3))], -1); m.grille(P+cu, np.stack(np.broadcast_arrays(w*.5/1.5+k*.37, Z/1.5), -1), envers=inv)
        P = np.stack([np.stack([(.55-e)*np.cos(w), (.55-e)*np.sin(w), 0*w+.58], -1) for e in (0, .03)]); m.grille(P+cu, tuile=1.5, envers=True)
    for h in (.1, .44): r = .46+.09*h/.58; f.tourne(cu+UP*h, [(r-.01, 0), (r+.006, 0), (r+.012, .045), (r-.004, .045)], 26)
    L('Cuve_eau', 'eau cuve').tourne(cu+UP*.47, [(.5, 0), (0, .0)], 26)
    m.poutre(cu+V(-.3, -.2, .62), cu+V(.42, .2, .6), .07, .02, s=4)   # planche posee en travers
    # table, alambic, mortier
    t = V(cx+.35, cy+.95, z); auberge.table(L, t, 0., 1.6, s=17); zt = z+.786; c = V(cx+.75, cy+.98, zt); co = L('Alambic', 'cuivre'); co.tourne(c, [(0, .05), (.1, .05), (.15, .09), (.165, .16), (.14, .24), (.075, .29), (.06, .3), (.066, .31), (.066, .33), (.09, .37), (.1, .42), (.08, .47), (.035, .5), (0, .505)], 24)
    s_ = np.linspace(0, 1, 16); co.balaye(np.stack([c[0]-.05-.52*s_, c[1]-.02*s_, c[2]+.47+.09*np.sin(s_*2.4)-.33*s_**2.2], 1), rond(.018, 8), 1-.45*s_, bouts=False)
    for k in range(3): w = k*2.09; L('Ferrures', 'fer rouille').poutre(c+V(.11*np.cos(w), .11*np.sin(w), .06), c+V(.15*np.cos(w), .15*np.sin(w), 0), .014, .014, use=0)
    auberge.vaisselle(L, (c[0]-.6, c[1]-.02, zt), 'cruche', 8); L('Mortier', 'pierre claire').tourne((cx-.08, cy+.8, zt), [(0, 0), (.055, 0), (.06, .012), (.05, .03), (.075, .1), (.08, .115), (.066, .115), (.05, .05), (0, .035)], 18, tuile=.6); L('Mortier', 'pierre claire').balaye([(cx-.09, cy+.79, zt+.04), (cx-.02, cy+.83, zt+.12), (cx+.02, cy+.85, zt+.17)], rond(.014, 7), [1.3, .9, 1.1], .6); auberge.vaisselle(L, (cx-.28, cy+1.12, zt), 'bol', 4)
    g = np.random.default_rng(33); v = L('Flacons', 'verre'); bou = L('Bouchons', 'jute')
    for k in range(9): bou.tourne((cx+g.uniform(-1.2, 1.2), cy+g.uniform(-1.5, 1.4), z+.002), [(0, 0), (.011, 0), (.013, .02), (0, .02)], 7)
    flacon(v, (cx-.4, y0+.62, z+.032), rot([0, 1, 0], 1.57)@rot(UP, .4))
    F = []
    for k in range(70):   # flacons a la derive entre le ponton et la reserve, puis derriere
        X, Y = (au(cy, g.uniform(1.1, 2.4)), g.choice([g.uniform(-9, -.6), g.uniform(5.2, 15)])) if k < 44 else (x1+g.uniform(.3, 3), cy+g.uniform(-4, 4))
        if k < 44: X = au(Y, g.gamma(2., .55)+1.05)
        R = rot(UP, g.uniform(0, 6.28))@rot([0, 1, 0], g.uniform(1.2, 1.75)); flacon(v, (X, Y, -.004), R, g.uniform(1., 1.5)); F.append((X, Y))
    return dict(aveu=dict(c=[cx-.55, y1-.2, z+1.35-.5+.018], n=[0, 0, 1], u=[0, 1, 0]), lampe=[cx+.1, cy+.1, pente(cx)-.12], cuve=(cu+UP*.47).tolist(), reserve=[[x0+.05, y0+.05, z-.1], [x1-.05, y1-.05, zf]])


def toile(L, W, l, coupe, s, mat='lin', nom='Toiles'):
    """Drap jete en travers : coupe est la ligne suivie (k,2) = (travers, hauteur), l la largeur."""
    c = np.asarray(coupe, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; n = max(18, int(d[-1]/.035)); t = np.linspace(0, d[-1], n); Q = np.stack([np.interp(t, d, c[:, k]) for k in (0, 1)], 1)
    for _ in range(3): Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4
    m = int(l/.035); u = np.linspace(-.5, .5, m)*l; T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); N *= np.sign(N[:, 1:]+1e-6); U, S = np.meshgrid(u, t, indexing='ij'); p = np.stack([U, S*.35, 0*U+s*5.3], -1); pend = np.abs(T[:, 1])
    f = .012+(.022+.03*pend)*(1+np.sin(U*15+4*bruit(p, 1.6, s)+s))*.5+.02*fbm(p, 3.5, 3, s); bord = .06*fbm(np.stack([S, 0*S, U*.2+s], -1), 2.2, 3, s+4); P = np.stack([U*(1-.12*pend*lisse(0, .5, S))+bord, Q[None, :, 0]+f*N[None, :, 0], Q[None, :, 1]+f*N[None, :, 1]], -1); L(nom, mat).grille(W(P), np.stack([U, S], -1)/.6)


def passeurs(L):
    """Ponton des Passeurs : registre sur un pupitre, guerite du batelier, civieres, bac vide aux toiles defaites."""
    ya, yb = BACY; z = PONT; g = np.random.default_rng(71); y = ya; k = 0; xb = au(30, BACX)
    while y < yb: w = g.uniform(.19, .25); a = au(y, LARG/2-.03); L('Plancher_passeurs', 'bois').bloc(((a+xb)/2, y+w/2, z-.025+g.normal(0, .003)), (xb-a+g.uniform(-.05, .06), w-.012, .046), b=.007, use=.007, s=200+k, tuile=1.5, fil=0); y += w; k += 1
    for X in np.linspace(au(30, 1.6), xb-.15, 4):
        L('Longerons', 'bois').poutre((X, ya+.05, z-.13), (X, yb, z-.13), .1, .15, s=int(X*3))
        for Y in (ya+.15, 28.2, 30.8, yb-.15): pieu(L, 'Pieux', X, Y, H(X, Y)-.5, z-.06 if X < xb-.5 else z+(.75 if Y in (ya+.15, yb-.15) else -.06), .085, 12, .012)
    # bac : fond plat, bords courbes, deux abattants
    W = lambda P: np.asarray(P)@(rot([1, 0, 0], .012)@rot([0, 1, 0], -.02)).T@rot(UP, 1.5708).T+V(xb+1.28, 29.6, .02); m = L('Bac', 'bois'); l, b = 6.8, 1.05
    for j in range(9): m.balaye(W([(u, -b+.117+.233*j, .06+.46*abs(u/l*2)**4) for u in np.linspace(-l/2, l/2, 13)]), [(-.113, -.02), (.113, -.02), (.113, .02), (-.113, .02)], tuile=1.5)
    for s in (-1, 1):
        for h in range(3): u = np.linspace(-l/2, l/2, 13); m.balaye(W(np.stack([u, 0*u+s*(b+.02+.012*h), -.1+.2*h+.2*np.abs(u/l*2)**4*(1+.3*h)], 1)), [(-.018, -.098), (.018, -.098), (.018, .098), (-.018, .098)], tuile=1.5)
        u = np.linspace(-l/2, l/2, 13); m.balaye(W(np.stack([u, 0*u+s*(b+.04), .425+.3*np.abs(u/l*2)**4], 1)), [(-.05, -.025), (.05, -.025), (.05, .025), (-.05, .025)], tuile=1.5)
    for u in (-2.2, 0, 2.2): m.poutre(W([u, -b, .12]), W([u, b, .12]), .09, .1, s=int(u*3)+5)
    B = b+.04
    toile(L, lambda P: W(P+V(-1.5, 0, 0)), .85, [(.75, .13), (.0, .12), (-.7, .13), (-.95, .22), (-B, .47), (-B-.1, .4), (-B-.14, .1), (-B-.16, -.25)], 1); toile(L, lambda P: W(P+V(.4, 0, 0)), .8, [(-.8, .13), (-.2, .12), (.3, .13), (.75, .15)], 2, 'toile'); toile(L, lambda P: W(P+V(1.75, 0, 0)), .9, [(-.5, .13), (.3, .12), (.82, .15), (B, .47), (B+.1, .36), (B+.13, .05)], 3)
    for s, X in ((-1, -2.9), (1, 2.9)): t = np.linspace(0, 1, 14)[:, None]; a = V(xb-.15, ya+.15 if s < 0 else yb-.15, z+.6); q = W([s*2.95, B, .5]); brume.toron(L, a+(q-a)*t-UP*.22*4*t*(1-t), .017, pas=.05)
    m = L('Gaffe', 'bois'); m.balaye(W(np.array([(-2.6, .5, .17), (0, .62, .2), (2.7, .7, .3)])), rond(.021, 7), tuile=1.5)
    # pupitre
    px, py = xb-.75, 28.; p = Piece(); p.poutre((0, 0, 0), (0, 0, .98), .09, .09); p.poutre((-.24, 0, .04), (.24, 0, .04), .09, .08); p.poutre((0, -.24, .04), (0, .24, .04), .09, .08); I = rot([0, 1, 0], -.42); p.bloc((0, 0, 1.04), (.46, .66, .03), I, b=.006, use=.004, tuile=1.5, fil=1); p.bloc(I@V(-.235, 0, .02)+V(0, 0, 1.04), (.025, .66, .05), I, b=.005, tuile=1.5, fil=1); L('Pupitre', 'bois').plus(p.pose(None, (px, py, z)))
    li = Piece().bloc((0, 0, .006), (.33, .5, .012), b=.004, tuile=.5); L('Registre_cuir', 'cuir').plus(li.pose(I, I@V(0, 0, .015)+V(px, py, z+1.04))); f = Piece()
    for s in (-1, 1): v, u = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-.5, .5, 5), indexing='ij'); f.grille(np.stack([u*.31, s*(.004+v*.232), .014+.02*np.sin(np.pi*np.clip(v*.92+.1, 0, 1))**.7], -1), tuile=.4, envers=s > 0)
    L('Registre_pages', 'papier').plus(f.pose(I, I@V(0, 0, .015)+V(px, py, z+1.04))); rg = I@V(0, -.12, .0515)+V(px, py, z+1.04); 
    # guerite ouverte au sud
    gx, gy, t = au(32, 2.55), 32.35, .72; pe = lambda u: 2.75; planches(L, 'Guerite', (gx+t, gy-t), (gx+t, gy+t), z-.02, lambda u: 2.62-.12*u/t, s=41); planches(L, 'Guerite', (gx+t, gy+t), (gx-t, gy+t), z-.02, lambda u: 2.38, s=42); planches(L, 'Guerite', (gx-t, gy+t), (gx-t, gy-t), z-.02, lambda u: 2.38+.12*u/t, [(.45, .95, 1.55, 2.)], s=43)
    b = L('Guerite_bois', 'bois')
    for X in (-t, t):
        for Y, h in ((-t, 2.66), (t, 2.4)): b.poutre((gx+X, gy+Y, z), (gx+X, gy+Y, h), .09, .09, s=int(X*9+Y*5))
    A, B_, C, D = (gx+t+.2, gy+t+.2, 2.38), (gx-t-.2, gy+t+.2, 2.38), (gx-t-.2, gy-t-.25, 2.78), (gx+t+.2, gy-t-.25, 2.78); bardeaux(L('Guerite_toit', 'bardeau'), A, B_, C, D, s=45, pas=.22); L('Guerite_toit_dessous', 'bois').quads(np.array([[A, D, C, B_]])-UP*.025, tuile=1.5)
    b.bloc((gx, gy+.42, z+.92), (2*t-.06, .52, .035), b=.006, use=.004, s=4, tuile=1.5, fil=0); b.poutre((gx-t+.05, gy+.2, z+.88), (gx+t-.05, gy+.2, z+.88), .05, .06); auberge.vaisselle(L, (gx+.48, gy+.5, z+.94), 'chope', 6); auberge.banc(L, (gx+.35, gy-.05, z), .1, .62, s=5)
    d = L('Deniers', 'laiton'); lt = V(gx-.12, gy+.38, z+.94)
    for X, Y in ((-.052, .075), (-.02, .083)): d.tourne(lt+V(X, Y, .003), [(0, 0), (.0115, 0), (.012, .0008), (.0115, .0018), (.009, .0014), (0, .0016)], 16, tuile=.1)
    def civ(c, R, s, dr=True):
        P = Piece(); [P.balaye([(-1.15, e*.27, 0), (0, e*.28, -.02), (1.15, e*.27, 0)], rond(.021, 7), tuile=1.5) for e in (-1, 1)]; [P.poutre((x, -.28, .0), (x, .28, .0), .035, .035, use=.002) for x in (-.8, .8)]; L('Civieres', 'bois').plus(P.pose(R, c)); X, Y = np.meshgrid(np.linspace(-.78, .78, 26), np.linspace(-1, 1, 12), indexing='ij'); q = np.stack([X, Y, 0*X+s], -1); Z = .02-.07*(1-Y**2)*(1-(X/.8)**4)+.012*fbm(q, 2.4, 3, s); G = np.stack([X, Y*.285, Z], -1); m = L('Civieres_toile', 'toile brune'); m.grille(G@R.T+V(*c), np.stack([X, Y*.3], -1)/.6); m.grille((G-V(0, 0, .006))@R.T+V(*c), np.stack([X, Y*.3], -1)/.6, envers=True)
    civ((au(26.6, 3.7), 26.55, z+.06), rot(UP, .1), 1); civ((gx+t+.32, gy+.12, z+1.13), rot(UP, 1.5708)@rot([0, 1, 0], -1.5708)@rot([0, 0, 1], .0)@rot([0, 1, 0], .16), 2)
    e = [V(au(ya, .84), ya+.12, z), V(xb-.1, ya+.12, z), V(xb-.1, yb-.12, z), V(au(yb, .84), yb-.12, z)]
    return dict(bac=dict(c=rg.tolist(), n=(I@V(0, 0, 1)).tolist(), u=(I@V(1, 0, 0)).tolist()), passage=dict(c=lt.tolist(), n=[0, 0, 1], u=[0, 1, 0]), lampe2=[gx+.42, gy+.1, 2.42], pupitre=[px, py, z], guerite=[[gx-t, gy-t, z], [gx+t, gy+t, 2.4]]), list(zip(e[:-1], e[1:]))


def gue(L):
    x, y = au(GUE[1], GUE[0]), GUE[1]; n = 15; X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij'); r = (np.abs(X)**5+np.abs(Y)**5)**.2; p = np.stack([X, Y, 0*X], -1); R = rot(UP, -.25)@rot([1, 0, 0], .05); m = Piece()
    k = np.where(r > 1, 1/np.maximum(r, 1), 1); G = np.stack([X*k*.72*(1+.05*fbm(p, 1.4, 3, 8)), Y*k*.47*(1+.06*fbm(p, 1.6, 3, 9)), .008*fbm(p, 1.5, 3, 5)-.05*lisse(.86, 1.04, r)], -1); m.grille(G, G[..., :2]/1.2); b = np.concatenate([G[:, 0], G[-1, 1:], G[-2::-1, -1], G[0, -2:0:-1]]); m.grille(np.stack([b, b*V(1.07, 1.08, 1)-UP*.2, b*V(1.1, 1.1, 1)-UP*.7]), tuile=1.2, fv=True); L('Pierre_gue', 'pierre claire').plus(m.pose(R, (x, y, -.17)))
    return dict(c=(R@V(0, 0, .008)+V(x, y, -.17)).tolist(), n=(R@UP).tolist(), u=(R@V(0, 1, 0)).tolist())


def moulin(L):
    """Moulin noye : deux pignons, roue a aubes arretee, toit creve."""
    cx, cy = au(MOULIN[1], MOULIN[0]), MOULIN[1]; a, b = 2.7, 3.3; bas = -1.8; g = np.random.default_rng(12); cr = lambda k: (lambda u: 3.9+.9*fbm(np.stack([np.asarray(u, float), 0*np.asarray(u, float), 0*np.asarray(u, float)+k*3.], -1), .5, 3, k)); pig = lambda k: (lambda u: np.minimum(cr(k)(u)+2.6, 4.1+.95*(a-np.abs(np.asarray(u)-a))))
    abbaye.Mur(L, 'Moulin', (cx+a, cy-b), (cx+a, cy+b), 5.4, [(4.3, 5.2, .1, 1.9, 0), (1.3, 1.95, 2.2, 3., 0)], .6, haut=cr(1), bas=bas, graine=21, pas=.3).parer('d', z0=-.6); abbaye.Mur(L, 'Moulin', (cx-a, cy+b), (cx-a, cy-b), 5.4, [], .6, haut=cr(2), bas=bas, graine=22, pas=.4)
    abbaye.Mur(L, 'Moulin', (cx-a, cy-b), (cx+a, cy-b), 7., [(2.2, 2.95, 1.9, 2.8, 0)], .6, haut=pig(3), bas=bas, graine=23, pas=.3).parer('d', z0=-.6); abbaye.Mur(L, 'Moulin', (cx+a, cy+b), (cx-a, cy+b), 7., [], .6, haut=pig(5), bas=bas, graine=24, pas=.3)
    m = L('Moulin_charpente', 'bois'); m.poutre((cx, cy-b-.2, 6.55), (cx, cy+b+.1, 6.35), .18, .22, arc=.15, s=1)
    for k, y in enumerate(np.linspace(cy-b+.2, cy+b-.2, 7)):
        for s in (-1, 1):
            if (k, s) in ((4, 1), (5, 1)): continue
            m.poutre((cx+s*(a+.45), y, 3.75), (cx, y, 6.6), .1, .13, s=k+s)
    m.poutre((cx+.6, cy+1.2, 1.4), (cx+a+.3, cy+1.6, 4.2), .1, .13, s=20)
    for s in (-1, 1):
        A, C = ((cx+s*(a+.5), cy-b-.25, 3.8), (cx+s*(a+.5), cy+b+.25, 3.8))[::s]; f = lambda q: (cx, q[1], 6.72); t = (lambda u, v, s=s: fbm(np.array([[u*4, v*3, s*2.]]), .9, 3, 6)[0] > (.02 if s > 0 else .2)) ; bardeaux(L('Moulin_toit', 'bardeau'), A, C, f(C), f(A), s=100+s, pas=.34, large=.28, trou=t)
    R = 2.65; o = V(cx+a+1.05, cy-.6, 1.55); K = rot([0, 1, 0], .035)@rot([0, 0, 1], .02); W = lambda x, r, w: K@V(x, r*np.cos(w), r*np.sin(w))+o; w = L('Moulin_roue', 'bois'); n = 20
    for x in (-.42, .42):
        for r, l in ((R, .16), (R-.55, .12)):
            for k in range(n): w.poutre(W(x, r, k*2*np.pi/n), W(x, r, (k+1.06)*2*np.pi/n), .07, l, n=3, use=.004, s=k, haut=V(1, .01, 0))
        for k in range(5): w.poutre(W(x, R-.1, k*np.pi/5+.2), W(x, R-.1, k*np.pi/5+.2+np.pi), .11, .1, s=k)
    for k in range(n):
        if k in (3, 8, 9, 15): continue
        q = (k+.5)*2*np.pi/n; w.quads(np.array([[W(-.4, R+.06, q), W(.4, R+.06, q), W(.4, R-.62, q+.05), W(-.4, R-.62, q+.05)], [W(-.4, R-.62, q+.06), W(.4, R-.62, q+.06), W(.4, R+.06, q+.012), W(-.4, R+.06, q+.012)]]), tuile=1.5)
    w.balaye([o-V(1.6, 0, .05), o+V(.75, 0, .02)], rond(.17, 10), tuile=1.5); pieu(L, 'Moulin_charpente', o[0]+.7, o[1], -1.6, 1.42, .16, 4, .01); L('Moulin_meule', 'pierre').plus(Piece().tourne((0, 0, 0), [(.12, -.12), (.7, -.12), (.72, 0), (.7, .12), (.12, .12), (.12, -.12)], 26, tuile=1.4).pose(rot([0, 1, 0], 1.1)@rot(UP, .3), (cx+a+.9, cy+3.6, -.05)))
    return [cx, cy, 0.]


def anguille(L):
    """Une anguille de 78 cm le long de x, tete en +x, ondulee ensuite par le shader."""
    t = np.linspace(0, 1, 34); x = (t-.5)*.78; r = .021*np.sqrt(np.clip(t/.55, .0, 1))*(1-.25*lisse(.8, .93, t))*np.sqrt(np.clip((1.004-t)/.05, 0, 1)); w = np.linspace(0, 2*np.pi, 10, endpoint=False); f = .012*np.sin(np.pi*np.clip(1-t/.75, 0, 1)); c, s = np.cos(w), np.sin(w)
    P = np.stack([np.broadcast_to(x[:, None], (34, 10)), r[:, None]*c*.86, r[:, None]*(1+s)+f[:, None]*np.maximum(s, 0)**8], -1); L('Anguille', 'anguille').grille(P, None, np.stack(np.broadcast_arrays(1., t[:, None], (s*.5+.5)[None]), -1), fv=True, tuile=.2, envers=True)


def libre(x, y, m=0.):
    """Vrai loin du ponton, de la file, des batiments et du bac."""
    d = x-axe(y); ok = (np.abs(d) > 1.25+m) & (np.abs(x-file(y)) > 1.5+m) & ~((np.abs(y-RES[1]) < RLY+.4+m) & (d > 0) & (d < RES[0]+RLX+.7+m)) & ~((y > BACY[0]-.6-m) & (y < BACY[1]+.6+m) & (d > 0) & (d < BACX+3.2+m))
    ok &= ~((np.abs(d-CAB[0]) < CLX+.4+m) & (np.abs(y-CAB[1]) < CLY+.4+m)) & ~((np.abs(y-CAB[1]) < CLY+.3) & (d > .8) & (d < CAB[0]+CLX)) & ~((np.abs(d-MOULIN[0]) < 4.6) & (np.abs(y-MOULIN[1]) < 4.)) & (np.hypot(d-GUE[0], y-GUE[1]) > 1.5+m) & ~((np.abs(d-2.2) < 1.2) & (np.abs(y+62.2) < 1.2))
    return ok & ~((d > -26) & (d < -4) & (np.abs(y-MOULIN[1]) < 1.+.16*np.abs(d)))   # trouee vers le moulin


def roseaux(L):
    """Roseaux en massifs dans l'eau peu profonde et sur les rives, massettes, herbe des rives."""
    g = np.random.default_rng(88); m = 26000; y = g.uniform(-84, 96, m); al = g.choice([-1, 1], m)*(1.3+g.gamma(1.25, 8.5, m)); x = axe(y)+al; h = hauteur(x, y); p = np.stack([x, y, 0*x], -1); massif = fbm(p, .17, 3, 61)
    ok = libre(x, y) & (np.abs(al) < 40) & (h > -1.1) & (h < .3) & (massif > np.where(h > -.45, -.08, .1)+.25*lisse(6, 1.5, np.abs(al))) & (np.hypot((al-BANC[0])/RB[0], (y-BANC[1])/RB[1]) > .86); x, y, al, h, massif = x[ok], y[ok], al[ok], h[ok], massif[ok]; M = L('Massettes', 'toile brune')
    for loin in (0, 1):
        i0 = np.flatnonzero((np.abs(al) > 7.5) == loin); i = np.repeat(i0, g.integers(5, 9, len(i0)) if loin else g.integers(9, 15, len(i0))); k = len(i); a = g.uniform(0, 6.28, k); H_ = (1.35+.9*np.clip(massif[i]+.3, 0, 1)+g.normal(0, .2, k))*np.where(al[i] > 0, .92, 1.)*g.uniform(.6, 1.05, k); o = g.normal(0, .17, (k, 2)); z0 = np.minimum(h[i], 0)-.05; l = H_+np.maximum(-h[i], 0)*.8; d = np.stack([np.cos(a), np.sin(a)], 1); c = g.uniform(.05, .3, k); w = np.stack([-d[:, 1], d[:, 0]], 1)*(.022 if loin else .0095)*1.2; W = np.c_[w, np.zeros(k)]; B = np.c_[x[i]+o[:, 0], y[i]+o[:, 1], z0]; t0 = np.clip(.45+.5*g.normal(0, .35, k)+.3*massif[i], 0, 1); n = 1 if loin else 3; S = [B+np.c_[d*(c*l*(j/n)**2.2)[:, None], l*(j/n)*(1-.12*c*(j/n))] for j in range(n+1)]; b = np.clip(((y[i]+90)//36).astype(int), 0, 5)
        for j in range(n):
            e0, e1 = 1-.35*(j/n), (.12 if j == n-1 else 1-.35*((j+1)/n)); q = np.stack([S[j]-W*e0, S[j]+W*e0, S[j+1]+W*e1, S[j+1]-W*e1], 1); co = np.zeros((k, 4, 3)); co[..., 0] = 1; co[..., 1] = t0[:, None]; co[:, :2, 2] = j/n; co[:, 2:, 2] = (j+1)/n
            for u in range(6): r = b == u; L(f'Roseaux_{int(loin)}{u}', 'herbe').quads(q[r], np.stack([-W*e0, W*e0, W*e1, -W*e1], 1)[r][..., :2], co[r])   # uv : demi-largeur, pour tourner la tige vers l'oeil
        if not loin:
            for j in g.choice(k, 330, replace=False):
                t = S[1][j]+(S[2][j]-S[1][j])*.9; d3 = S[3][j]-S[1][j]; d3 /= np.linalg.norm(d3); M.plus(Piece().tourne((0, 0, 0), [(0, 0), (.0115, .008), (.0135, .06), (.012, .135), (.003, .15), (.0025, .24), (0, .24)], 6, tuile=.2).pose(vers(d3), t))
    # herbe rase des rives et du banc
    m = 9000; y = np.r_[g.uniform(-84, -56, m//2), g.uniform(66, 98, m//2), g.uniform(-40, -26, 900)]; al = np.r_[g.choice([-1, 1], m//2*2)*(1.7+g.gamma(1.2, 6., m//2*2)), g.uniform(1., 13, 900)]; x = axe(y)+al; h = hauteur(x, y); p = np.stack([x, y, 0*x], -1); ok = (h > .12) & (np.abs(al) < 28) & libre(x, y, -.6) & (np.abs(x-file(y)) > 1.7) & (fbm(p, .3, 2, 77) > -.35); x, y, h = x[ok], y[ok], h[ok]; i = np.repeat(np.arange(len(x)), 8); k = len(i); a = g.uniform(0, 6.28, k); l = g.uniform(.14, .5, k); d = np.stack([np.cos(a), np.sin(a)], 1); W = np.c_[-d[:, 1], d[:, 0], 0*a]*.009; B = np.c_[x[i]+g.normal(0, .15, k), y[i]+g.normal(0, .15, k), h[i]-.02]; T = B+np.c_[d*l[:, None]*.45, l*.9]; q = np.stack([B-W, B+W, T+W*.15, T-W*.15], 1); co = np.zeros((k, 4, 3)); co[..., 0] = 1; co[..., 1] = g.uniform(.2, .8, k)[:, None]; co[:, 2:, 2] = 1
    for u in range(6): r = np.clip(((y[i]+90)//36).astype(int), 0, 5) == u; L(f'Roseaux_h{u}', 'herbe').quads(q[r], np.zeros((int(r.sum()), 4, 2)), co[r])
    print('touffes', len(i0), len(x))


def arbres(L):
    g = np.random.default_rng(97); n = 0; P = []
    while n < 24:
        y = g.uniform(-70, 84); al = g.choice([-1, 1])*g.uniform(6.5, 34); x = au(y, al)
        if not libre(x, y, 1.8) or hauteur(x, y) > .2 or any(np.hypot(x-a, y-b) < 6 for a, b in P): continue
        P.append((x, y)); n += 1; h = g.uniform(3.5, 8.5); L('Arbres', 'ecorce').plus(route.arbre(g, h, .035*h).pose(rot([g.normal(), g.normal(), .001], abs(g.normal(0, .14))), (x, y, H(x, y)-.1)))


def eau(L):
    """Nappe d'eau, plus fine pres du joueur pour les vaguelettes."""
    x = np.r_[np.arange(-260, -40, 20), np.arange(-40, 41, 2.), np.arange(60, 261, 20)]; y = np.r_[np.arange(-120, -70, 10), np.arange(-70, 91, 2.), np.arange(100, 181, 20)]; X, Y = np.meshgrid(x, y, indexing='ij'); L('Eau', 'marais').grille(np.stack([X, Y, 0*X], -1), tuile=1.)


def noyes():
    """Places des morts debout dans l'eau, autour du moulin : (x, y, lacet)."""
    cx, cy = au(MOULIN[1], MOULIN[0]), MOULIN[1]; return [(cx+6.4, cy+3.3, 1.45), (cx+8.6, cy-2.6, 1.9), (cx+11.3, cy+1.1, 1.2), (cx+7.3, cy+6.2, .7), (cx+13.5, cy-4.4, 2.3)]


if __name__ == '__main__':
    S = sys.argv[1]; L = Lot(); relief(L); murs = ponton(L); R = dict(tarif=panneau(L)); R.update(pecheurs(L)); R.update(reserve(L)); q, m = passeurs(L); R.update(q); murs += m; R['gue'] = gue(L); moulin(L); anguille(L); eau(L); arbres(L); roseaux(L)
    a = np.linspace(-2.75, 2.75, 23); bx, by = au(BANC[1], BANC[0]), BANC[1]; P = [V(bx+.9*RB[0]*np.cos(t), by+.9*RB[1]*np.sin(t), .2) for t in a]; P = [V(au(-33.2, .84), -33.2, .2)]+P+[V(au(-31.5, .84), -31.5, .2)]; murs += list(zip(P[:-1], P[1:])); murs += rivages()
    R['murs'] = [dict(a=np.asarray(a, float).tolist(), b=np.asarray(b, float).tolist(), h=1.6) for a, b in murs]; R['noyes'] = [(x, y, H(x, y), c) for x, y, c in noyes()]
    R['bornes'] = [route.borne(L, y, s, k) for k, (y, s) in enumerate([(-73, -1), (91, 1)])]; Y = np.arange(-84, 100, 1.); R['axe'] = [(float(axe(y)), float(y), float(max(H(axe(y), y), tablier_z(y) if -60 < y < 70 else -9))) for y in Y]; R['file'] = [(float(file(y)), float(y), H(file(y), y)) for y in Y]; R['lucernes'] = [(*route.au_bord(y, s)[:2], H(*route.au_bord(y, s)[:2]), route.au_bord(y, s)[2]) for y, s in ((-70, 1), (87, 1))]
    brume.trancher(L); L.ecrit(S+'/paludes.vmsh'); json.dump(R, open(sys.argv[2], 'w')); t = {k: p.tris() for k, p in L.o.items()}; print('triangles', sum(t.values()), 'objets', len(t)); print(', '.join(f'{k[0]} {v//1000}k' for k, v in sorted(t.items(), key=lambda q: -q[1])[:24]))
