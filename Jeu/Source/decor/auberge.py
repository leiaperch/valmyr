"""L'auberge de Hael : 15 m sur 8,5, murs de moellon, charpente a poincons, toit creve au-dessus de la salle."""
import numpy as np
from forme import Lot, Piece, UP, bruit, fbm, lisse, mur, rot, vers
from terrain import SEUIL, SOCLE, axe, hauteur

rng = np.random.default_rng(431)
LX, LY, EP = 7.5, 4.25, .62
EGOUT, FAITE, DEBORD = 3.75, 8.3, .55
FENETRES_N = [(-5.3, -4.3), (-2.4, -1.2), (.5, 1.7), (3.6, 4.7)]
PORTE = (-1.95, -.6)


def faite(x): return FAITE-.42*np.cos(np.clip(x/LX, -1, 1)*np.pi/2)**2-.1*np.sin(x*1.7)
def toit(x, y): return EGOUT+(faite(x)-EGOUT)*(1-np.abs(y)/(LY+EP))


def trou(x, y, s=0.):
    """Positif la ou la couverture est tombee."""
    p = np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), 0.), -1)
    e = ((np.asarray(x)-2.4)/2.7)**2+((np.asarray(y)-.9)/2.9)**2
    f = ((np.asarray(x)+5.7)/1.1)**2+((np.asarray(y)+2.6)/1.2)**2
    return np.maximum(1-e, .8-f)+fbm(p, .9, 3, 3)*.55-s


def gros_oeuvre(L):
    m = L('Murs', 'pierre'); pas = np.arange(-LX-EP, LX+EP+.01, .3); zs = np.arange(-.5, EGOUT+.01, .3)
    long = lambda y, s: (lambda u, z, d: np.stack([u, y+s*(EP-d), z], -1))
    mur(m, long(LY, 1), pas, zs, [(a, b, 1.3, 2.75) for a, b in FENETRES_N], EP, s=1)
    mur(m, long(-LY, -1), pas, zs, [(-5.2, -4.5, 1.45, 2.3), (5.35, 6.05, 1.45, 2.3)], EP, s=2)
    pig = lambda u: np.maximum(EGOUT, toit(np.full_like(u, 0.)+LX, u)-.12)
    zg = np.arange(-.5, FAITE+.3, .3); pu = np.arange(-LY, LY+.01, .28)
    mur(m, lambda u, z, d: np.stack([LX+EP-d, u, z], -1), pu, zg, [(-1.05, 1.05, .14, 1.62)], EP, haut=pig, s=3)
    mur(m, lambda u, z, d: np.stack([-LX-EP+d, u, z], -1), pu, np.arange(-.5, 3.31, .3), [(*PORTE, SEUIL, 2.3)], EP, s=4)
    # chaine d'angle
    q = L('Chaines', 'dalle')
    for sx in (-1, 1):
        for sy in (-1, 1):
            z = -.35; k = 0
            while z < EGOUT-.1:
                h = rng.uniform(.27, .4); a, b = (.78, .46) if k % 2 else (.46, .78)
                q.bloc((sx*(LX+EP-a/2+.05), sy*(LY+EP-b/2+.05), z+h/2), (a, b, h-.02), b=.035, use=.014, s=k, tuile=1.4); z += h; k += 1
    # appuis, linteaux et piedroits
    bois, fer = L('Menuiserie', 'bois'), L('Ferrures', 'fer')
    ouv = [(a, b, 1.3, 2.75, LY, 1) for a, b in FENETRES_N]+[(a, b, 1.45, 2.3, -LY, -1) for a, b in ((-5.2, -4.5), (5.35, 6.05))]
    for a, b, z0, z1, y, s in ouv:
        c = (a+b)/2; w = b-a
        q.bloc((c, y+s*(EP/2+.05), z0-.07), (w+.34, EP+.2, .15), b=.025, use=.01, s=int(c*9), tuile=1.4)
        bois.poutre((a-.28, y+s*EP*.72, z1+.1), (b+.28, y+s*EP*.72, z1+.1), .26, .2, use=.01)
        bois.poutre((a-.28, y+s*EP*.2, z1+.1), (b+.28, y+s*EP*.2, z1+.1), .24, .2, use=.01)
        if z1-z0 > 1:
            bois.poutre((c, y+s*EP*.55, z0-.02), (c, y+s*EP*.55, z1+.02), .085, .1, use=.004)
            if c != FENETRES_N[1][0]+.6: bois.poutre((a-.02, y+s*EP*.55, z0+.82), (b+.02, y+s*EP*.55, z0+.8), .07, .08, use=.004)
    y0, y1 = PORTE; xp = -LX-EP/2
    bois.poutre((xp, y0-.02, SEUIL), (xp, y0-.02, 2.34), .2, .3, use=.008); bois.poutre((xp, y1+.02, SEUIL), (xp, y1+.02, 2.34), .2, .3, use=.008)
    bois.poutre((xp, y0-.35, 2.42), (xp, y1+.35, 2.42), .34, .24, use=.012)
    q.bloc((xp-.1, (y0+y1)/2, SEUIL-.07), (EP+.5, 1.7, .18), b=.04, use=.012, tuile=1.4)
    # porte entrouverte vers l'interieur : ni serrure ni verrou, un simple tirant de cuir
    v = Piece(); lar = y1-y0-.24
    for k in range(5):
        w = lar/5; v.bloc((0, (k+.5)*w, 1.05), (.05, w-.008, 2.1-.03*(k % 2)), b=.007, use=.003, s=k, tuile=1.5, fil=2)
    for z in (.32, 1.05, 1.8): v.bloc((.045, lar/2, z), (.04, lar-.06, .13), b=.008, use=.003, s=int(z*9), tuile=1.5, fil=1)
    g = Piece()
    for z in (.32, 1.8): g.balaye([(-.032, y, z) for y in np.linspace(.0, .72, 8)], [(-.02, -.005), (.02, -.005), (.02, .005), (-.02, .005)], np.linspace(1.2, .5, 8), 1.)
    R = rot(UP, -1.15); T = (-LX-.12, y0+.12, SEUIL+.02); bois.plus(v.pose(R, T)); fer.plus(g.pose(R, T))


def charpente(L):
    b = L('Charpente', 'bois'); d = L('Torchis', 'torchis')
    for x in (-7.5, -4.6, -1.7, 1.2, 4.3, 7.2):
        h = faite(x); casse = x == 1.2
        if not casse: b.poutre((x, -LY-.3, EGOUT-.16), (x, LY+.3, EGOUT-.16), .27, .3, arc=.05, s=int(x*7))
        else: b.poutre((x, -LY-.3, EGOUT-.16), (x+.1, -1.1, EGOUT-.5), .27, .3, s=3)
        for s in (-1, 1):
            if casse and s > 0: b.poutre((x, LY+EP, EGOUT-.12), (x+.15, 2.5, toit(x, 2.5)-.3), .19, .23, s=5); continue
            b.poutre((x, s*(LY+EP), EGOUT-.12), (x, 0, h-.2), .19, .23, arc=.05, s=int(x*3)+s)
            if not casse: b.poutre((x, s*1.35, EGOUT), (x, s*.1, EGOUT+1.25), .13, .15, s=s)
        if not casse: b.poutre((x, 0, EGOUT-.05), (x, 0, h-.12), .19, .19, s=2); b.poutre((x, -1.9, toit(x, 1.9)-.34), (x, 1.9, toit(x, 1.9)-.34), .15, .18, s=6)
    xs = np.linspace(-LX-EP-.1, LX+EP+.1, 30)
    def filiere(y, z, w, x0=-99, x1=99):
        k = (xs > x0) & (xs < x1); P = np.stack([xs[k], np.full(k.sum(), y), z(xs[k])], 1); a = w/2
        b.balaye(P, [(-a, -a), (a, -a), (a, a), (-a, a)], 1+bruit(P, 1.3)*.07, 1.5)
    for r in ((-99, .4), (4.1, 99)): filiere(0, lambda x: faite(x)-.13, .17, *r)
    for y in (2.3, -2.3):
        for r in (((-99, .3), (3.9, 99)) if y > 0 else ((-99, 99),)): filiere(y, lambda x, y=y: toit(x, y)-.16, .15, *r)
    for y in (LY+.32, -LY-.32): filiere(y, lambda x: 0*x+EGOUT-.02, .2)
    # chevrons, rompus autour du trou
    for x in np.arange(-LX-.45, LX+.6, .56):
        for s in (-1, 1):
            y = np.linspace(LY+EP+DEBORD, .03, 24)*s; k = trou(x, y, .34+.25*rng.random()) < 0; j = np.nonzero(~k)[0]
            for seg in ([y] if not len(j) else [y[:j[0]], y[j[-1]+1:]]):
                if len(seg) > 2: b.poutre((x, seg[0], toit(x, seg[0])+.02), (x+rng.normal(0, .02), seg[-1], toit(x, seg[-1])+.02), .085, .1, n=7, s=int(x*11), use=.006)
    # pignon ouest a pans de bois
    mur(d, lambda u, z, e: np.stack([-LX-.38+e, u, z], -1), np.arange(-LY-.2, LY+.21, .24), np.arange(3.28, FAITE, .24), [(-.45, .45, 4.7, 5.55)], .16, haut=lambda u: toit(-LX, u)-.1, tuile=1.7, rel=.022, s=7)
    x = -LX-.33
    b.poutre((x, -LY-.55, 3.3), (x, LY+.55, 3.3), .28, .26); b.poutre((x, -2.6, 5.7), (x, 2.6, 5.7), .2, .2)
    for y in (-3.1, -1.55, -.5, .5, 1.55, 3.1): b.poutre((x, y, 3.35), (x+.0, y+rng.normal(0, .04), toit(-LX, y)-.12), .19, .17, s=int(y*5))
    for s in (-1, 1): b.poutre((x, s*3., 3.4), (x, s*1.6, 5.1), .17, .15, s=s); b.poutre((x, s*(LY+.75), 3.55), (x, 0, FAITE+.02), .2, .22, s=s+4)
    # soupente au-dessus de l'entree
    for y in np.arange(-3.7, 3.9, .92): b.poutre((-LX-.2, y, 2.78), (-3.95, y, 2.78), .15, .17, s=int(y*7))
    b.poutre((-4.05, -LY-.1, 2.6), (-4.05, LY+.1, 2.6), .24, .24, arc=.04)
    for y in (-2.1, 1.7): b.poutre((-4.05, y, SEUIL-.05), (-4.05, y, 2.55), .22, .22, s=int(y)); b.poutre((-4.05, y, 2.), (-4.05, y+.62, 2.5), .11, .12)
    pl = L('Planchers', 'bois'); k = 0
    for u in np.arange(-4.1, 4.2, .225):
        k += 1
        if k in (9, 10, 21, 30, 31): continue
        fin = -3.85-rng.random()*.12-(1.6*rng.random() if k in (8, 11, 22, 29) else 0); pl.bloc(((-LX+fin)/2, u, 2.9), (LX+fin, .215, .04), b=.006, use=.004, s=k, tuile=1.5, fil=0)


def couverture(L):
    n = 0
    for s in (-1, 1):
        for i, t in enumerate(np.arange(0, 1.0, .0415)):
            y = s*(LY+EP+DEBORD)*(1-t)
            for x in np.arange(-LX-EP-.28, LX+EP+.3, .285):
                x += (i % 2)*.14+rng.normal(0, .012); u = trou(x, y)
                if u > 0 or rng.random() < .012+.25*max(0, .25+u): continue
                nom = f"Toit_{'N' if s > 0 else 'S'}{'O' if x < 0 else 'E'}"; w = rng.uniform(.235, .278)
                pt = (faite(x)-EGOUT)/(LY+EP); d = np.array([0, s, -pt]); d /= np.linalg.norm(d); g = rng.normal(0, .05)+(.35*rng.choice([-1, 1]) if rng.random() < .02 else 0)
                ax = np.array([1., 0, 0]); nor = np.cross(ax, d)*s; nor = nor if nor[2] > 0 else -nor
                R = np.stack([ax, np.cross(nor, ax), nor], 1)@rot(UP, g)@rot([1, 0, 0], .085*s+rng.normal(0, .02))
                c = np.array([x, y, toit(x, y)+.1])+d*.12; h = .46; b = np.array([[-w/2, -h/2], [w/2, -h/2], [w/2, h/2], [-w/2, h/2]]); b = b+rng.normal(0, .009, b.shape)
                H, B = np.c_[b, np.full(4, .011)], np.c_[b, np.full(4, -.011)]; f = rng.random(2)*3; te = rng.random()
                q = [H]+[np.stack([B[a], B[(a+1) % 4], H[(a+1) % 4], H[a]]) for a in range(4)]+([B[::-1]] if abs(y) > LY else [])
                uv = [b/1.3+f]*(1)+[np.array([[0, 0], [.2, 0], [.2, .02], [0, .02]])+f]*4+([b/1.3+f] if abs(y) > LY else [])
                L(nom, 'bardeau').quads(np.array(q)@R.T+c, np.array(uv), np.broadcast_to([1., te, 0], (len(q), 4, 3))); n += 1
    b = L('Voliges', 'bois')
    for s in (-1, 1):
        for t in np.arange(.02, 1., .062):
            y = s*(LY+EP+DEBORD)*(1-t); xs = np.linspace(-LX-EP-.2, LX+EP+.2, 60); k = trou(xs, y, .12) < 0; i = 0
            while i < 60:
                j = i
                while j < 60 and k[j]: j += 1
                if j-i > 2: X = xs[i:j]; P = np.stack([X, np.full(j-i, y), toit(X, y)+.075], 1)[::3 if j-i > 8 else 1]; b.balaye(P, [(-.09, -.011), (.09, -.011), (.09, .011), (-.09, .011)], tuile=1.5, bouts=False)
                i = max(j, i+1)
    print('bardeaux', n)


def foyer(L):
    p = L('Cheminee', 'pierre'); q = L('Cheminee_taille', 'dalle'); x = LX-.02
    for y in (-1.28, 1.28):
        z = SEUIL
        for k, h in enumerate((.3, .34, .28, .33, .25)): q.bloc((x-.34, y, z+h/2), (.86-.03*(k % 2), .42+.04*(k % 2), h-.012), b=.03, use=.012, s=k+int(y*3), tuile=1.4); z += h
    L('Cheminee_poutre', 'bois').poutre((x-.42, -1.75, 1.8), (x-.42, 1.75, 1.76), .42, .34, arc=.03, use=.016)
    fd = L('Contrecoeur', 'pierre'); fd.bloc((LX+EP-.06, 0, .95), (.2, 2.4, 1.75), b=.03, use=.02, tuile=2.)
    # hotte
    zs = np.linspace(1.93, 7.9, 14); P = []
    for z in zs:
        t = lisse(1.9, 4.6, z); w, d = 1.6*(1-t)+.62*t, .78*(1-t)+.36*t
        for e in [[(x+.1, -w), (x-d, -w), (x-d, -w*.33), (x-d, w*.33), (x-d, w), (x+.1, w)]]: P.append([(a, b, z) for a, b in e])
    P = np.array(P); P += fbm(P, 1.4, 3, 3)[..., None]*.03; p.grille(P, tuile=2.)
    # souche hors toit
    S = Piece(); z = 7.1; k = 0
    while z < 10.2:
        h = .3
        for (cx, cy, a, b) in ((-.42, 0, .3, 1.15), (.42, 0, .3, 1.15), (0, -.43, .54, .29), (0, .43, .54, .29)):
            if z > 9.3 and rng.random() < .35: continue
            S.bloc((LX+.1+cx, cy, z+h/2), (a, b, h-.012), b=.03, use=.016, s=k, tuile=1.4); k += 1
        z += h
    L('Souche', 'dalle').plus(S)
    q.bloc((x-.55, 0, SEUIL+.03), (1.5, 2.3, .16), b=.04, use=.014, tuile=1.4)
    c = L('Cendre', 'cendre'); a = np.linspace(-1, 1, 15); X, Y = np.meshgrid(a, a, indexing='ij'); r = np.hypot(X, Y)
    pt = np.stack([x-.35+X*.52, Y*.85, SEUIL+.1+.17*np.clip(1-r*r, 0, 1)*(1+.6*bruit(np.stack([X, Y, 0*X], -1), 3))], -1); c.grille(pt, tuile=1.)
    bu = L('Buches', 'charbon')
    for k in range(6):
        t = rng.uniform(-.5, .5); g = rng.uniform(-.6, .6); d = np.array([np.sin(g), np.cos(g), .1*rng.normal()])*rng.uniform(.25, .42); o = np.array([x-.35, t, SEUIL+.24+.05*k])
        P = np.linspace(o-d, o+d, 7); P += bruit(P*6, 1, k)[:, None]*.012; bu.balaye(P, [(.055*np.cos(u), .055*np.sin(u)) for u in np.linspace(0, 2*np.pi, 9)[:-1]], 1+bruit(P, 9)*.2, 1.)
    f = L('Chaudron', 'fer')
    f.tourne((x-.42, .1, SEUIL+.62), [(0, 0), (.1, .008), (.19, .05), (.245, .13), (.25, .21), (.225, .28), (.235, .3), (.252, .31), (.235, .325), (.215, .3), (.225, .2), (.2, .1), (0, .04)], 20)
    f.balaye([(x-.42, .1+.235*np.cos(u), SEUIL+.92+.23*np.sin(u)) for u in np.linspace(0, np.pi, 13)], [(.009*np.cos(u), .009*np.sin(u)) for u in np.linspace(0, 2*np.pi, 7)[:-1]], haut=(1, 0, 0))
    for k in range(9):
        z = SEUIL+1.18+k*.07; R = rot(UP, np.pi/2*(k % 2)); P = np.array([(.017*np.cos(u), 0, .045*np.sin(u)) for u in np.linspace(0, 2*np.pi, 11)])@R.T+[x-.42, .1, z]
        f.balaye(P, [(.006*np.cos(u), .006*np.sin(u)) for u in np.linspace(0, 2*np.pi, 6)[:-1]], bouts=False, haut=R@[0, 1, 0])


def table(L, c, a, l=2.3, renverse=False, s=0):
    b = Piece()
    for k in range(4): b.bloc((0, (k-1.5)*.195, .76), (l-.04*(k % 2), .185, .05), b=.008, use=.005, s=s+k, tuile=1.5, fil=0)
    for x in (-l*.36, l*.36):
        b.poutre((x, 0, .1), (x, 0, .72), .15, .11, use=.005); b.poutre((x, -.34, .05), (x, .34, .05), .12, .1, use=.006); b.poutre((x, -.33, .69), (x, .33, .69), .1, .08, use=.004)
    b.poutre((-l*.42, 0, .34), (l*.42, 0, .34), .05, .13, use=.004)
    R = rot(UP, a)
    if renverse: R = R@rot([1, 0, 0], 1.72); c = (c[0], c[1], c[2]+.42)
    L('Mobilier', 'bois').plus(b.pose(R, c))


def banc(L, c, a, l=2., R=None, s=0):
    b = Piece().bloc((0, 0, .44), (l, .27, .05), b=.01, use=.006, s=s, tuile=1.5, fil=0)
    for x in (-l*.38, l*.38):
        for y in (-1, 1): b.poutre((x, y*.06, .43), (x*1.08, y*.14, .01), .055, .055, use=.003)
    L('Mobilier', 'bois').plus(b.pose(rot(UP, a) if R is None else R, c))


def tonneau(m, f, c, r=.29, h=.82, R=None, s=0):
    P, F = Piece(), Piece(); z = np.linspace(0, h, 7); rr = r*(1-.17*(2*z/h-1)**2)
    for k in range(14):
        u = np.linspace(k, k+.93, 3)/14*2*np.pi; g = np.stack([rr[:, None]*np.cos(u), rr[:, None]*np.sin(u), np.broadcast_to(z[:, None], (7, 3))], -1)
        P.grille(g, np.stack(np.broadcast_arrays(u*r/1.5+k*.37, z[:, None]/1.5), -1), envers=True)
    P.tourne((0, 0, 0), [(rr[0]*.96, .0), (rr[0]*.94, .04), (0, .04)], 14); P.tourne((0, 0, 0), [(0, h-.05), (rr[-1]*.94, h-.05), (rr[-1]*.94, h), (rr[-1], h)][::-1], 14)
    for t in (.1, .3, .7, .9): q = r*(1-.17*(2*t-1)**2)+.006; F.tourne((0, 0, t*h-.022), [(q-.01, 0), (q, 0), (q, .044), (q-.01, .044)], 18)
    T = np.eye(3) if R is None else R; m.plus(P.pose(T, c)); f.plus(F.pose(T, c))


def vaisselle(L, c, genre, s=0):
    """Terre montee au tour : ventre inegal, levre ronde, eclat au bord, anse ecrasee au pouce."""
    p = {'bol': [(0, .012), (.018, .011), (.03, 0), (.041, .002), (.047, .012), (.062, .024), (.075, .04), (.083, .056), (.0865, .066), (.0845, .0695), (.0805, .068), (.077, .056), (.068, .04), (.052, .026), (.03, .019), (0, .017)],
         'chope': [(0, .004), (.036, .003), (.043, 0), (.048, .005), (.0475, .014), (.044, .022), (.0445, .05), (.043, .075), (.0445, .1), (.0465, .113), (.0455, .1175), (.0425, .116), (.0395, .1), (.038, .06), (.037, .022), (.028, .014), (0, .013)],
         'cruche': [(0, .004), (.05, .003), (.06, 0), (.067, .008), (.079, .03), (.09, .062), (.0955, .098), (.092, .13), (.08, .162), (.062, .19), (.05, .208), (.0455, .222), (.047, .238), (.0525, .25), (.0515, .2545), (.047, .252), (.0415, .236), (.039, .218), (.04, .2), (0, .19)],
         'assiette': [(0, .009), (.03, .008), (.045, 0), (.056, .003), (.075, .012), (.098, .019), (.114, .0265), (.1165, .0305), (.1125, .0325), (.095, .0255), (.07, .0185), (.045, .0145), (0, .0135)]}[genre]
    g = np.random.default_rng(s+int(abs(c[0])*100)); haut = max(z for _, z in p); f = g.uniform(0, 6.28, 4); eb = g.uniform(0, 6.28); la = g.uniform(.1, .22); pr = g.uniform(.05, .16) if g.random() < .45 else 0.
    def main(P):
        a = np.arctan2(P[..., 1], P[..., 0]); z = P[..., 2]/haut; k = 1+.018*np.sin(a+f[0])+.016*np.sin(2*a+f[1])*z+.007*np.sin(3*a+f[2]+4*z)+.006*np.sin(z*31+f[3]); d = np.abs((a-eb+np.pi) % (2*np.pi)-np.pi); casse = pr*haut*np.clip(1-d/la, 0, 1)**.6*lisse(.8, .97, z)
        return np.stack([P[..., 0]*k, P[..., 1]*k, P[..., 2]+.012*haut*np.sin(a+f[1])*z-casse], -1)
    v = Piece().tourne((0, 0, 0), p, 28, tuile=.5, bosse=main)
    if genre in ('chope', 'cruche'):
        r, z0, z1 = (.045, .025, .1) if genre == 'chope' else (.085, .09, .22); u = np.linspace(-1.45, 1.45, 13)
        v.balaye(np.stack([r-.01+.036*np.cos(u)+.004*np.sin(u*2), 0*u, (z0+z1)/2+(z1-z0)/2*np.sin(u)], 1), [(.0048*np.cos(w), .0085*np.sin(w)) for w in np.linspace(0, 6.2832, 9)[:-1]], 1+.35*np.abs(u/1.45)**3, haut=(0, 1, 0), tuile=.5)
    R = rot(UP, g.uniform(0, 6))@(rot([1, 0, 0], {'bol': 3.1416, 'assiette': 0.}.get(genre, 1.5)) if g.random() < .16 else np.eye(3)); v = v.pose(R, (0, 0, 0)); bas = min(float(np.asarray(q)[..., 2].min()) for q in v.q)
    L('Vaisselle', 'terre cuite').plus(v.pose(np.eye(3), np.asarray(c, float)-(0, 0, bas)))


def chandelle(L, c, h=.1, r=.017, s=0):
    """Suif coule : cordons qui descendent plus ou moins bas, flaque a lobes, cuvette autour d'une meche courbee."""
    g = np.random.default_rng(s); n = 26; a = np.linspace(0, 2*np.pi, n, endpoint=False); u = np.linspace(0, 1, 11)
    G = [(g.uniform(0, 6.28), g.uniform(.16, .34), g.uniform(.12, .42), g.uniform(.15, .95)) for _ in range(g.integers(5, 9))]
    def coul(P):
        w = np.arctan2(P[..., 1], P[..., 0]); z = P[..., 2]/h; k = 1+.05*np.sin(w+s)+.03*np.sin(3*w+s*2+5*z)
        for w0, l, e, bas in G: d = np.abs((w-w0+np.pi) % (2*np.pi)-np.pi); k = k+e*np.exp(-(d/l)**2)*lisse(bas-.05, bas+.05, z)*(1-.6*lisse(.9, 1.02, z))+e*.9*np.exp(-(d/l)**2-((z-bas)/.07)**2)+e*1.1*np.exp(-(d/(l*2))**2)*(z < .13)
        return np.concatenate([P[..., :2]*k[..., None], P[..., 2:]-(.05*h*np.sin(w-s)*lisse(.85, 1, z))[..., None]], -1)
    P = [(0, 0), (r*2., 0), (r*2.1, .003), (r*1.75, .007), (r*1.25, .012)]+[(r*(1+.05*g.normal()), .016+t*(h-.016)) for t in u[1:]]+[(r*.82, h+.0015), (r*.6, h-.002), (r*.3, h-.006), (0, h-.007)]
    q = Piece(); q.tourne(c, P, n, tuile=.3, bosse=coul)
    for i, f in enumerate(q.q):     # la flaque recoit la matiere a plat, sinon ses coulures rayonnent en plis
        m = np.cross(f[:, 2]-f[:, 0], f[:, 3]-f[:, 1]); m = np.abs(m[:, 2]) > .72*np.linalg.norm(m, axis=1); q.uv[i][m] = f[m][..., :2]/.3
    L('Cire', 'cire').plus(q); t = np.linspace(0, 1, 5); b = g.uniform(0, 6.28)
    L('Meches', 'charbon').balaye(np.stack([c[0]+.004*np.cos(b)*t**2, c[1]+.004*np.sin(b)*t**2, c[2]+h-.008+.02*t], 1), [(.0013*np.cos(w), .0013*np.sin(w)) for w in np.linspace(0, 6.28, 6)[:-1]], 1-.35*t, tuile=.3)


def miche(p, c, r=.12, h=.13, s=0, n=22):
    """Pain rond affaisse : base plate, deux grignes ouvertes et relevees au bord, croute bosselee, un creux du cote rassis."""
    g = np.random.default_rng(4100+s); w = g.uniform(0, 3.14); w1 = g.uniform(0, 6.28); u = np.linspace(0, np.pi/2, 9)
    def croute(P):
        q = P/r; X = q[..., 0]*np.cos(w)+q[..., 1]*np.sin(w); Y = -q[..., 0]*np.sin(w)+q[..., 1]*np.cos(w)+.16*X; haut = lisse(.45, .8, P[..., 2]/h); z = 0*X
        for y0 in (-.3, .28): d = Y-y0; l = 1-lisse(.45, .8, np.abs(X)); z = z+haut*l*(-.17*np.exp(-(d/.07)**2)+.07*np.exp(-((np.abs(d)-.15)/.06)**2))
        k = 1+.07*bruit(q*1.3+s, 1., s)+.03*bruit(q*4., 1., s+1)+.04*np.cos(np.arctan2(P[..., 1], P[..., 0])-w1)
        return np.stack([P[..., 0]*k, P[..., 1]*k*.93, P[..., 2]*(1+.06*bruit(q*1.7, 1., s+2))+z*h], -1)
    p.tourne(c, [(0, .004), (r*.72, .002), (r*.93, .008), (r, h*.2)]+[(r*np.cos(a)**.8, h*(.2+.8*np.sin(a))) for a in u[1:-1]]+[(0, h)], n, .3, bosse=croute)


def ballot(L, c, r=.24, s=0, mat='toile'):
    """Balluchon noue : pli rayonnant depuis le noeud."""
    g = np.random.default_rng(s); f = g.uniform(0, 6, 3)
    z = [(0, .0), (.75, .02), (1.02, .22), (1., .5), (.72, .78), (.3, .93), (.14, 1.), (.22, 1.1), (.3, 1.2), (.05, 1.16), (0, 1.12)]
    def pli(P):
        a = np.arctan2(P[..., 1], P[..., 0]); t = P[..., 2:]/r; k = (np.sin(5*a+f[0]+t[..., 0])+.6*np.sin(9*a+f[1])+.4*np.sin(14*a+f[2]))[..., None]
        return P*np.concatenate([1+k*(.03+.09*lisse(.5, 1.1, t))]*2+[np.ones_like(k)], -1)+bruit(P/r+f, 1.3)[..., None]*.05*r
    L('Ballots', mat).plus(Piece().tourne((0, 0, 0), [(a*r, b*r*g.uniform(.9, 1.05)) for a, b in z], 22, tuile=.6, bosse=pli).pose(rot(UP, g.uniform(0, 6)), c))


def oreiller(L, R, T, t=(.34, .5, .13), s=0, mat='lin'):
    """Sac de balle cousu : deux faces gonflees, coins pinces, creux de la tete, plis tires vers les coutures. R, T : repere du dessous."""
    n = 26; u = np.linspace(-1, 1, n); u = np.sign(u)*np.abs(u)**.8; X, Y = np.meshgrid(u, u, indexing='ij'); q = np.stack([X, Y, 0*X+s*2.3], -1); g = np.random.default_rng(s)
    pince = 1-.10*(np.abs(X)*np.abs(Y))**2-.07*(1-X**2)*np.abs(Y)**3-.07*(1-Y**2)*np.abs(X)**3; x, y = X*t[0]/2*(2-pince)*pince, Y*t[1]/2*(2-pince)*pince
    b = (np.clip(1-np.abs(X)**3.2, 0, 1)*np.clip(1-np.abs(Y)**3.2, 0, 1))**.42; bord = np.maximum(np.abs(X), np.abs(Y)); ang = np.arctan2(Y, X); tire = np.sin(ang*13+2.5*bruit(q, 1.7, s))*lisse(.35, .8, bord)*(1-lisse(.9, 1., bord))
    creux = g.uniform(.22, .42)*np.exp(-((X-g.uniform(-.2, .2))/.55)**2-((Y-g.uniform(-.2, .2))/.5)**2); m = t[2]*.42; uv = np.stack([x, y], -1)/.6+s*.37; pl = L('Oreillers', mat)
    haut = m+t[2]*(.58*b*(1-creux)+(.05*tire+.05*bruit(q, 3.1, s+1))*b); bas = m-m*np.minimum(b*1.5, 1)
    pl.grille(np.stack([x, y, haut], -1)@R.T+T, uv); pl.grille(np.stack([x, y, bas], -1)@R.T+T, uv+.4, envers=True)


def drap(L, c, t, a, s=0, mat='toile', ep=.05, nom='Couvertures', dessous=None):
    """Etoffe jetee : plis en vallees qui se rejoignent, un coin rabattu, ourlet roule. dessous(x, y) : hauteur du support au-dessus de c, l'etoffe l'epouse."""
    g = np.random.default_rng(7000+s); n = 46; u = np.linspace(-.5, .5, n); X, Y = np.meshgrid(u*t[0], u*t[1], indexing='ij'); p = np.stack([X, Y, 0*X+s*3.1], -1); R = rot(UP, a); f = 0*X
    for _ in range(7):
        w = g.uniform(0, 3.14); o = g.normal(0, .3)*min(t); d = X*np.cos(w)+Y*np.sin(w)-o+.10*bruit(p, 2.3, s+int(w*50)); l = -X*np.sin(w)+Y*np.cos(w)-g.normal(0, .25)*max(t); e = g.uniform(.016, .034); f = f+g.uniform(.5, 1.)*np.exp(-np.abs(d/e)**1.5)*np.exp(-(l/(g.uniform(.2, .45)*max(t)))**2)
    r = np.maximum(np.abs(X)/t[0], np.abs(Y)/t[1])*2; z = ep*(.45*np.tanh(f)+.30*(1+fbm(p, 2.6, 3, s))*.6+.10*(1-np.abs(bruit(p, 9., s))))
    co = 1-.10*(4*np.abs(X*Y)/(t[0]*t[1]))**2.5; x, y = X*co+bruit(p, 1.3, s+1)*.12+.016*bruit(p, 6., s+5), Y*co+bruit(p, 1.3, s+2)*.12+.016*bruit(p, 6., s+6)
    ci, cj = g.choice([-1, 1], 2); k = ci*X/t[0]+cj*Y/t[1]-g.uniform(.66, .8); pli = np.maximum(k, 0); nx, ny = ci/t[0], cj/t[1]; q = nx*nx+ny*ny; x, y = x-2*pli*nx/q, y-2*pli*ny/q; z = z+.016*lisse(0, .05, k)+.010*np.exp(-(k/.03)**2)
    z = np.where(k > .02, z, z*(1-.75*r**9))+.004
    if dessous is not None: z = z+dessous(x, y)
    P = np.stack([x, y, z], -1)@R.T+c; L(nom, mat).grille(P, np.stack([X, Y], -1)/(1.6 if mat.startswith('couverture') else .6)+s*.27)


def salle(L):
    so = L('Sol', 'dalle')
    X, Y = np.meshgrid(np.linspace(-LX-.02, LX+.02, 76), np.linspace(-LY-.02, LY+.02, 44), indexing='ij'); p = np.stack([X, Y, 0*X], -1)
    so.grille(np.stack([X, Y, SEUIL+.014*fbm(p, .7, 3, 2)], -1), np.stack([X, Y], -1)/2)
    z = SEUIL
    table(L, (-1.1, .6, z), .06, s=1); banc(L, (-1.15, 1.35, z), .02, s=1); banc(L, (-1., -.2, z), .12, s=2)
    table(L, (4.4, -2., z), 1.52, 2., s=5); banc(L, (3.62, -2.1, z), 1.6, 1.8, s=3)
    table(L, (1.9, 2.55, z), -.35, renverse=True, s=9); banc(L, (2.4, .1, z+.14), 0, R=rot(UP, .9)@rot([1, 0, 0], 1.57), s=4)
    table(L, (-5.6, 2.9, z), .02, 1.9, s=12); banc(L, (-5.6, 2.15, z), -.03, 1.7, s=6)
    v = [((-1.9, .5), 'bol'), ((-1.55, .8), 'chope'), ((-.9, .45), 'assiette'), ((-.72, .82), 'bol'), ((-.3, .6), 'cruche'), ((.0, .4), 'chope'), ((4.3, -2.7), 'bol'), ((4.55, -2.3), 'assiette'), ((4.4, -1.4), 'chope'), ((4.6, -1.6), 'bol'), ((-6.1, 2.95), 'cruche'), ((-5.4, 2.8), 'bol'), ((-5., 3.), 'chope')]
    for k, ((x, y), g) in enumerate(v): vaisselle(L, (x, y, z+.787), g, k)
    for k, (x, y, h) in enumerate([(-1.25, .62, .07), (-1.16, .66, .035), (4.42, -1.95, .05), (-5.7, 2.95, .09), (7.05, -1.5, .08), (6.98, -1.44, .05)]): chandelle(L, (x, y, z+.785 if x < 6 else 1.95), h, s=k)
    # comptoir et tonneaux
    T, F = L('Tonneaux', 'bois'), L('Ferrures', 'fer')
    for x, y, s in ((5.2, 3.72, 1), (5.88, 3.66, 2), (5.55, 3.1, 3)): tonneau(T, F, (x, y, z), s=s)
    tonneau(T, F, (6.35, 2.6, z+.27), R=rot(UP, .5)@rot([1, 0, 0], 1.57), s=4)
    # couchages des gens de la route, contre le mur sud et sous la soupente
    pa = L('Paille', 'paille')
    for k, (x, y, a) in enumerate([(-2.6, -3.45, .03), (-.95, -3.4, -.05), (.75, -3.5, .02), (2.3, -3.42, .06), (-6.5, -3.35, .1), (-6.6, .3, 1.5)]):
        R = rot(UP, a)
        for i in range(130):
            q = np.array([rng.uniform(-.8, .8), rng.uniform(-.42, .42), rng.uniform(.008, .05)]); g = rng.uniform(0, 3.14); d = np.array([np.cos(g), np.sin(g), rng.normal(0, .06)])*rng.uniform(.1, .22); w = np.array([-d[1], d[0], 0])/np.linalg.norm(d)*.0035
            h = np.array([0, 0, .004]); pa.quads(np.array([[q-d-w, q+d-w, q+d+h, q-d+h], [q-d+h, q+d+h, q+d+w, q-d+w]])@R.T+[x, y, z], c=[1, rng.random(), 0])
        drap(L, (x+.1, y, z+.01), (1.5, 1.), a+rng.normal(0, .12), s=k, mat='couverture' if k % 2 else 'couverture brune', ep=.10)
    for k, (x, y, r) in enumerate([(-3.35, -3.75, .22), (1.6, -3.85, .2), (3.2, -3.8, .27), (3.62, -3.45, .19), (-7.05, -2.6, .24), (-6.9, 1.2, .21), (-1.8, -3.9, .17)]): ballot(L, (x, y, z), r, k, 'toile' if k % 2 else 'toile brune')
    # tabouret bas pres du feu, pour le livre
    b = Piece().tourne((0, 0, 0), [(0, .27), (.16, .27), (.17, .285), (.17, .305), (.16, .315), (0, .315)][::1], 14, tuile=1.2)
    for u in (0.4, 2.5, 4.6): b.poutre((.09*np.cos(u), .09*np.sin(u), .28), (.14*np.cos(u), .14*np.sin(u), 0), .035, .035, use=.002)
    L('Mobilier', 'bois').plus(b.pose(None, (5.75, -1.75, z)))
    # eboulis du toit sous le trou
    e = L('Eboulis', 'bardeau')
    for k in range(230):
        x, y = rng.normal(2.3, 1.15), rng.normal(1., 1.25)
        if abs(x) > 6.5 or abs(y) > 3.9: continue
        d = max(0, 1-np.hypot((x-2.3)/2.3, (y-1)/2.3)); R = rot(rng.standard_normal(3), rng.uniform(0, .5+d*.5))@rot(UP, rng.uniform(0, 6))
        w, l = rng.uniform(.08, .135), rng.uniform(.12, .23); c = np.array([(-w, -l), (w, -l), (w, l), (-w, l)])*rng.uniform(.8, 1.1, (4, 2)); H, B = np.c_[c, np.full(4, .01)], np.c_[c, np.full(4, -.01)]; f = rng.random(2)*3
        qs = [H, B[::-1]]+[np.stack([B[i], B[(i+1) % 4], H[(i+1) % 4], H[i]]) for i in range(4)]
        e.quads(np.array(qs)@R.T+[x, y, z+.02+rng.random()*d*.38], np.array([c/1.3+f, c[::-1]/1.3+f]+[np.zeros((4, 2))+f]*4), np.broadcast_to([1., rng.random(), 0], (6, 4, 3)))
    X, Y = np.meshgrid(np.linspace(-2.6, 2.6, 26), np.linspace(-2.4, 2.4, 24), indexing='ij'); r = np.hypot(X/2.5, Y/2.3); p = np.stack([X, Y, 0*X], -1)
    L('Tas', 'gravats').grille(np.stack([X+2.3, Y+1., z-.03+.34*np.clip(1-r*r, 0, 1)*(1+.9*fbm(p, 1.3, 3, 6))], -1), tuile=1.5)
    b = L('Poutres_tombees', 'bois')
    b.poutre((1.35, -.9, z+.12), (2.35, 3.1, z+.95), .26, .29, arc=.03); b.poutre((.8, 2.2, z+.2), (3.6, .4, z+.34), .17, .19); b.poutre((3.3, 2.6, z+.1), (3.05, .2, 3.3), .09, .1); b.poutre((1.6, 3.4, z+.05), (.9, 1.2, z+.3), .085, .1)


def dehors(L):
    # appentis de l'ecurie contre le mur sud
    b = L('Ecurie', 'bois'); y1 = -LY-EP-3.2; g = hauteur(0, 0)*0-.02
    for x in (.6, 3.4, 6.2): b.poutre((x, y1, g-.3), (x+rng.normal(0, .06), y1, 2.15), .2, .2, s=int(x)); b.poutre((x, y1, 2.1), (x, -LY-EP+.05, 3.1), .13, .15, s=int(x)); b.poutre((x, y1, 1.6), (x+.5, y1, 2.1), .1, .1)
    b.poutre((.2, y1, 2.2), (6.7, y1, 2.12), .18, .2, arc=.06)
    for t in (.33, .66): b.poutre((.2, y1+3.2*t, 2.2+.95*t), (6.7, y1+3.2*t, 2.18+.95*t), .1, .1)
    for k, x in enumerate(np.arange(.25, 6.7, .24)):
        if k in (4, 5, 13, 18, 19, 20): continue
        l = rng.uniform(.75, 1.) if rng.random() < .3 else 1.
        A, B = np.array([x, y1-.35, 2.2]), np.array([x, -LY-EP, 3.33]); d = B-A; b.bloc(A+d*(1-l/2), (.225, np.linalg.norm(d)*l, .03), rot([1, 0, 0], np.arctan2(d[2], d[1]))@rot(UP, rng.normal(0, .012)), b=.005, use=.006, s=k, tuile=1.5, fil=1)
    for z in (.55, 1.05): b.poutre((.6, y1, z), (3.4, y1, z+.03), .09, .1)
    a = L('Auge', 'dalle'); a.bloc((5., y1+.5, .1), (1.5, .5, .16), b=.03, use=.01, tuile=1.4)
    for x, y, u, v in ((4.32, .5, .14, .5), (5.68, .5, .14, .5), (5., .3, 1.5, .11), (5., .7, 1.5, .11)): a.bloc((x, y1+y, .34), (u, v, .34), b=.025, use=.01, s=int(x*9), tuile=1.4)
    # enseigne : une main ouverte pendue a une potence
    f, w = L('Ferrures', 'fer'), L('Enseigne', 'bois'); x = -LX-EP; y = 1.35
    f.balaye([(x+.1, y, 3.0), (x-.4, y, 3.05), (x-.95, y, 3.02), (x-1.25, y, 2.92)], [(-.018, -.018), (.018, -.018), (.018, .018), (-.018, .018)])
    f.balaye([(x+.05, y, 2.45), (x-.3, y, 2.62), (x-.62, y, 3.0)], [(-.012, -.012), (.012, -.012), (.012, .012), (-.012, .012)])
    for d in (.62, 1.1): f.balaye([(x-d, y, 3.02), (x-d, y, 2.84)], [(-.006, -.006), (.006, -.006), (.006, .006), (-.006, .006)])
    c = [(-.29, 0), (.29, 0), (.31, -.42), (.2, -.62), (0, -.7), (-.2, -.62), (-.31, -.42)]
    n = len(c); P = np.array([[(x-.86+u, y+e, 2.85+v) for u, v in c] for e in (-.022, .022)]); w.grille(P, fv=True, tuile=1.5)
    for e, inv in ((0, 1), (1, 0)):
        for k in range(1, n-1): t = [P[e, 0], P[e, k], P[e, k+1], P[e, k+1]]; w.quads([t if inv else [t[0], t[2], t[1], t[1]]], tuile=1.5)


def fait():
    L = Lot(); gros_oeuvre(L); charpente(L); couverture(L); foyer(L); salle(L); dehors(L)
    for p in L.o.values(): p.pose(None, (SOCLE[0], SOCLE[1], 0))
    return L


if __name__ == '__main__':
    import sys; L = fait(); L.ecrit(sys.argv[1]+'/auberge.vmsh')
    for (n, m), p in sorted(L.o.items(), key=lambda t: -t[1].tris())[:12]: print(n, m, p.tris())
