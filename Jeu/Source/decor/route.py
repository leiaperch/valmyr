"""La Via Mortua autour de l'auberge : relief, bornes, statue, arbres morts, herbe, charrette. La cite a l'horizon vient de ville.py."""
import json
import sys
import numpy as np
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot, vers
from terrain import DEMI, NORD, SOCLE, SUD, axe, hauteur, melange
import auberge
import ville

rng = np.random.default_rng(9)
H = lambda x, y: float(hauteur(x, y))
BORNES = [(-62, 1), (-46, -1), (-30, 1), (-13.5, -1), (13, 1), (31, -1), (50, 1), (70, -1), (90, 1)]
LUCERNES = [(-54, -1), (-37, 1), (-20, 1), (22, -1), (42, 1), (64, -1), (86, 1)]
STATUE = (5.4, -11.6)
MORT = (-4.35, -24.5)


def au_bord(y, s, d=3.15):
    e = .5; t = np.array([axe(y+e)-axe(y-e), 2*e]); t /= np.linalg.norm(t); return float(axe(y)+s*d*t[1]), float(y-s*d*t[0]), float(np.arctan2(-t[0], t[1]))


def relief(L):
    pas = [np.arange(-DEMI, -40, 4.), np.arange(-40, -14, 1.6), np.arange(-14, -5.4, .55), np.arange(-5.4, 5.4, .24), np.arange(5.4, 14, .55), np.arange(14, 40, 1.6), np.arange(40, DEMI+1, 4.)]
    d = np.concatenate(pas); ys = np.arange(SUD, NORD+.1, .6); b = np.r_[np.arange(0, len(ys)-1, 48), len(ys)-1]
    for k in range(len(b)-1):
        y = ys[b[k]:b[k+1]+1]; X = axe(y)[None]*np.exp(-(d[:, None]/45)**2)+d[:, None]; Y = np.broadcast_to(y[None], X.shape); Z = hauteur(X, Y)
        cx, cy = SOCLE; m = (np.abs((X[:-1, :-1]+X[1:, 1:])/2-cx) < auberge.LX-.1) & (np.abs((Y[:-1, :-1]+Y[1:, 1:])/2-cy) < auberge.LY-.1)
        v, bo = melange(X, Y); ombre = 1-.45*np.exp(-np.maximum(0, np.maximum(np.abs(X-cx)-auberge.LX-auberge.EP, np.abs(Y-cy)-auberge.LY-auberge.EP))/.5)
        L(f'Terrain_{k}', 'sol').grille(np.stack([X, Y, Z], -1), np.stack([X, Y], -1)/2.2, np.stack([ombre, v, bo], -1), masque=~m)


def borne(L, y, s, k):
    x, yy, a = au_bord(y, s); z = H(x, yy); g = np.random.default_rng(k+50); h = g.uniform(1.02, 1.18)
    zs = np.array([-.3, 0, .12, .16, .4, .65, h-.2, h-.09, h-.02, h]); r = np.array([.27, .27, .265, .225, .222, .216, .208, .185, .11, .0]); t = np.linspace(0, 2*np.pi, 28, endpoint=False)
    c, q = np.cos(t), np.sin(t); e = (np.abs(c)**5+np.abs(q)**5)**(-1/5); P = np.stack([r[:, None]*c*e, r[:, None]*q*e*.82, np.broadcast_to(zs[:, None], (10, 28))], -1)
    ecl = np.clip(fbm(P+k*3.3, 3.2, 3)-.22, 0, 1); P[..., :2] *= (1-ecl*.5+bruit(P+k, 9)*.02)[..., None]; P[..., 2] -= ecl*.1*(zs[:, None] > .7)
    penche = rot((g.normal(), g.normal(), 0), g.uniform(.02, .09)); R = rot(UP, a)@penche
    L('Bornes', 'pierre claire').plus(Piece().grille(P, np.stack(np.broadcast_arrays(np.linspace(0, 1.2, 29)[None], zs[:, None]), -1), fv=True, envers=True).pose(R, (x, yy, z)))
    # planche du mandement, clouee vers la route et un peu vers le sud
    f = rot(UP, a)@rot(UP, s*.55-s*np.pi/2)@penche; b = Piece().bloc((0, -.262, .7), (.5, .03, .4), rot([0, 1, 0], g.normal(0, .04)), b=.006, use=.004, s=k, tuile=1.5, fil=0)
    n = Piece()
    for u in (-.21, .21):
        for v in (.55, .85): n.plus(Piece().tourne((0, 0, 0), [(.013, 0), (.012, .008), (0, .014)], 6).pose(rot([1, 0, 0], np.pi/2), (u, -.277, v)))
    L('Planches', 'bois').plus(b.pose(f, (x, yy, z))); L('Clous', 'fer').plus(n.pose(f, (x, yy, z)))
    # socle de pierres a son pied
    for j in range(4): o = g.uniform(0, 6.28); L('Pierres', 'roche').plus(rocher(g, g.uniform(.08, .16), 9).pose(None, (x+.42*np.cos(o), yy+.42*np.sin(o), z+.02)))
    c = f@np.array([0, -.281, .7])+[x, yy, z]; n = f@np.array([0, -1., 0])
    return dict(x=x, y=yy, z=z, angle=a, cote=s, planche=c.tolist(), normale=n.tolist(), haut=(f@UP).tolist())


def arbre(rng, h=6., r=.17):
    p = Piece()
    def branche(a, d, l, r, n):
        k = max(4, int(l/.32)); P = [a]; D = d
        for i in range(k): D = D+rng.normal(0, .17+.04*n, 3)+UP*(.05 if n else .02); D /= np.linalg.norm(D); P.append(P[-1]+D*l/k)
        P = np.array(P); t = np.linspace(0, 1, k+1); e = (1-t)**.8*(1-.18)+.12; cote = max(4, 9-n*2); u = np.linspace(0, 2*np.pi, cote, endpoint=False)
        if n == 0: e = e*(1+1.1*np.exp(-t*l/.28))
        p.balaye(P, np.stack([r*np.cos(u), r*np.sin(u)], 1), e*(1+bruit(P, 2.3)*.16), 1.2, bouts=False)
        if n >= 3 or r < .012: return
        for i in range([6, 4, 3][n]):
            j = int(rng.uniform(.32 if n == 0 else .2, 1)*k); ax = rng.standard_normal(3); ax -= ax@D*D; ax /= np.linalg.norm(ax); g = rng.uniform(.5, 1.15); q = D*np.cos(g)+ax*np.sin(g)+UP*.12
            branche(P[j], q/np.linalg.norm(q), l*rng.uniform(.38, .62), max(.007, r*e[j]*.62), n+1)
    branche(np.array([0, 0, -.25]), np.array([rng.normal(0, .12), rng.normal(0, .12), 1.]), h, r, 0); return p


def herbe(L):
    n = 0
    for _ in range(9000):
        y = rng.uniform(-88, 112); a = rng.choice([-1, 1])*(3.1+rng.exponential(5.5)); x = float(axe(y))+a
        if abs(a) > 26 or (abs(x-SOCLE[0]) < 9 and abs(y-SOCLE[1]) < 5.8) or (2 < x < 15 and -16.5 < y < -4.6 and rng.random() < .85) or fbm(np.array([x, y, 0.]), .22, 2, 77) < -.12: continue
        z = H(x, y); k = rng.integers(7, 12); g = rng.uniform(0, 6.28, k); l = rng.uniform(.16, .5, k)*(1.25 if abs(abs(a)-3.7) < .8 else .9); o = rng.normal(0, .09, (k, 2)); d = np.stack([np.cos(g), np.sin(g)], 1); w = np.stack([-d[:, 1], d[:, 0]], 1)*.007
        B = np.c_[x+o[:, 0], y+o[:, 1], np.full(k, z-.02)]; M = B+np.c_[d*l[:, None]*.16, l*.62]; T = B+np.c_[d*l[:, None]*.5, l*.93]; W = np.c_[w, np.zeros(k)]; t = rng.random()
        q = np.concatenate([np.stack([B-W, B+W, M+W*.8, M-W*.8], 1), np.stack([M-W*.8, M+W*.8, T, T], 1)]); c = np.zeros((2*k, 4, 3)); c[..., 0] = 1; c[..., 1] = t; c[:k, 2:, 2] = .62; c[k:, :2, 2] = .62; c[k:, 2:, 2] = 1
        L(f'Herbe_{int((y+100)//32)}', 'herbe').quads(q, np.zeros((2*k, 4, 2)), c); n += 1
    print('touffes', n)


def statue(L):
    x, y = STATUE; z = H(x, y); q = Piece()
    for w, h, z0 in ((1.75, .2, -.08), (1.5, .16, .12)): q.bloc((0, 0, z0+h/2), (w, w, h), b=.04, use=.018, s=int(w*9), tuile=1.4)
    zs = np.array([.28, .34, .4, .46, .7, .95, 1.02, 1.08, 1.16, 1.2]); r = np.array([.62, .62, .56, .53, .525, .53, .56, .61, .61, .58]); t = np.linspace(0, 2*np.pi, 40, endpoint=False); c, s = np.cos(t), np.sin(t); e = (np.abs(c)**14+np.abs(s)**14)**(-1/14)
    P = np.stack([r[:, None]*c*e, r[:, None]*s*e, np.broadcast_to(zs[:, None], (10, 40))], -1); P[..., :2] *= (1-np.clip(fbm(P, 2.6, 3)-.3, 0, 1)*.35)[..., None]; q.grille(P, fv=True, envers=True, tuile=1.4); q.tourne((0, 0, 0), [(.86, 1.199), (0, 1.2)], 4, tuile=1.4)
    L('Socle_statue', 'pierre claire').plus(q.pose(None, (x, y, z)))
    # batons de marche laisses contre le socle
    b = L('Batons', 'bois')
    for k in range(13):
        a = rng.uniform(-2.6, 2.6)+np.pi/2; d = np.array([np.cos(a), np.sin(a)]); u = .52/max(abs(d)); l = rng.uniform(1.35, 1.75); p0 = np.array([x+d[0]*(u+.42), y+d[1]*(u+.42), z-.03]); p1 = np.array([x+d[0]*(u+.02), y+d[1]*(u+.02), z+1.18]); D = (p1-p0)/np.linalg.norm(p1-p0); P = p0+D*np.linspace(0, l, 9)[:, None]; P[1:-1] += np.stack([bruit(P[1:-1]+9*j+k, 1.9) for j in range(3)], 1)*.02
        w = np.linspace(0, 2*np.pi, 7)[:-1]; b.balaye(P, np.stack([.017*np.cos(w), .017*np.sin(w)], 1), 1+bruit(P+k, 7)*.18, .9)
    for k in range(26):
        a = rng.uniform(0, 6.28); d = rng.uniform(.95, 1.5); p = (x+d*np.cos(a), y+d*np.sin(a)); auberge.chandelle(L, (*p, H(*p)-.005), rng.uniform(.03, .11), rng.uniform(.014, .024), k)
        if k < 9: p = (x+d*np.cos(a+.25), y+d*np.sin(a+.25)); auberge.vaisselle(L, (*p, H(*p)), 'bol' if k % 3 else 'assiette', k)
    for k, (a, d) in enumerate([(2.2, 1.5), (4.1, 1.55), (5.4, 1.45)]): p = (x+d*np.cos(a), y+d*np.sin(a)); auberge.ballot(L, (*p, H(*p)-.02), .18+.03*k, k+30, 'toile brune' if k % 2 else 'toile')
    # tas d'offrandes qui cache l'inscription, face a la route : il s'ecarte d'un bloc
    O = Lot(); f = lambda dx, dy, dz: (x-dx, y+dy, z+dz)
    n = 26; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(-.5, .5, n), indexing='ij'); pl = .03*np.sin(v*26+3*bruit(np.stack([u, v, 0*u], -1), 2))*(.25+u); lg = 1.14
    haut = np.clip(u*lg/.62, 0, 1); X = .63+.035+pl+.16*np.clip((u-.62)/.38, 0, 1)**1.6; Z = 1.225-np.clip(u*lg-.06, 0, 9); X = np.where(u*lg < .06, .56+u*lg*1.4, X); Z = np.where(u*lg < .06, 1.225+pl*.1, Z)
    D = np.stack([x-X, y+v*(.98+.1*u), z+np.maximum(Z, .1)], -1)
    for e in (True, False): O('Offrandes', 'toile brune').grille(D+[0 if e else .004, 0, 0], np.stack([v, u], -1)*1.8, envers=e)
    for k in range(5): auberge.chandelle(O, f(.82+.04*(k % 2), -.34+k*.17, .26), .05+.02*(k % 3), .017, k)
    auberge.vaisselle(O, f(.93, .12, .26), 'bol', 4); auberge.vaisselle(O, f(.95, -.2, .26), 'cruche', 2)
    return O, dict(x=x, y=y, z=z)


def roue(c, R, m, f, r=.52):
    p, q = Piece(), Piece(); n = 30; t = np.linspace(0, 2*np.pi, n, endpoint=False); pr = np.array([[-.03, -.045], [.03, -.045], [.03, .045], [-.03, .045]]); A = np.stack([(r+pr[:, :1])*np.cos(t), (r+pr[:, :1])*np.sin(t), np.broadcast_to(pr[:, 1:], (4, n))], -1).transpose(1, 0, 2)
    p.grille(A, fu=True, fv=True, tuile=1.5); p.tourne((0, 0, -.1), [(0, 0), (.06, 0), (.085, .05), (.085, .15), (.06, .2), (0, .2)], 12)
    for k in range(10): a = k*2*np.pi/10; d = np.array([np.cos(a), np.sin(a), 0]); (k == 3) or p.poutre(d*.06, d*(r-.02), .04, .05, use=.002, haut=(0, 0, 1))
    q.tourne((0, 0, -.047), [(r+.026, 0), (r+.036, 0), (r+.036, .094), (r+.026, .094)], 30); m.plus(p.pose(R, c)); f.plus(q.pose(R, c))


def charrette(L, x, y, a, essieu=True):
    z = H(x, y); b, f = Piece(), Piece()
    for k in range(7): b.bloc((0, (k-3)*.17, .72), (2.1-.2*(k == 5), .16, .035), b=.006, use=.006, s=k, tuile=1.5, fil=0)
    for s in (-1, 1):
        b.poutre((-1.05, s*.52, .66), (2.35, s*.46, .62), .08, .1); [b.poutre((u, s*.58, .68), (u, s*.66, 1.2), .05, .05) for u in (-.95, -.3, .35, .98)]
        for h in (.88, 1.08):
            if not (s > 0 and h > 1): b.bloc((0, s*(.6+(h-.7)*.14), h), (2.05, .028, .14), b=.005, use=.006, s=int(h*9)+s, tuile=1.5, fil=0)
    b.poutre((0, -.86, .54), (0, .86, .54), .09, .09); roue((0, .8, .54), rot([1, 0, 0], np.pi/2), b, f)
    roue((.35, -1.5, .1), rot([1, 0, 0], .12), b, f); R = rot(UP, a)@rot([1, 0, 0], .33)@rot([0, 1, 0], .12); T = (x, y, z-.12)
    L('Charrette', 'bois').plus(b.pose(R, T)); L('Ferrures_route', 'fer').plus(f.pose(R, T))
    for k, (u, v) in enumerate([(-.6, .1), (-.15, -.2), (.4, .15), (1.7, -.9), (1.2, -1.3)]):
        p = R@np.array([u, v, .75])+T if k < 3 else np.array([x+u, y+v, H(x+u, y+v)]); auberge.ballot(L, p, .22+.03*(k % 3), k+80, 'toile brune' if k % 2 else 'toile')


def fait(dos):
    L = Lot(); relief(L); info = dict(bornes=[borne(L, y, s, k) for k, (y, s) in enumerate(BORNES)])
    O, info['statue'] = statue(L); O.ecrit(dos+'/offrandes.vmsh')
    info['lucernes'] = [dict(zip('xyz', (*au_bord(y, s, 3.0)[:2], H(*au_bord(y, s, 3.0)[:2]))), angle=au_bord(y, s)[2], cote=s) for y, s in LUCERNES]
    A = [arbre(np.random.default_rng(k), h, r) for k, (h, r) in enumerate([(6.5, .19), (5.2, .15), (7.4, .23), (4.3, .13)])]
    pos = [(-7.5, -58), (9.5, -49), (-13, -41), (-8, -29), (12.5, -27), (-9.8, -7), (-13, 6), (-7.4, 19), (13, 24), (27, -13), (30, 9), (8, 47), (-10, 36), (18, 38), (-4, 61), (20, 66), (-20, -20), (24, -38), (-24, 24)]
    for k, (x, y) in enumerate(pos):
        x = x+float(axe(y)) if abs(y) > 16 else x; L(f'Arbres_{k//4}', 'ecorce').plus(A[k % 4].copie().pose(rot(UP, k*2.1), (x, y, H(x, y)), .85+.35*rng.random()))
    for k in range(130):
        y = rng.uniform(-88, 110); a = rng.choice([-1, 1])*(4.4+rng.exponential(6)); x = float(axe(y))+a
        if abs(x-SOCLE[0]) < 9.5 and abs(y+1) < 9: continue
        L(f'Rochers_{int((y+100)//40)}', 'roche').plus(rocher(rng, rng.uniform(.12, .75)*(1+(abs(a) > 9)*.9), 12).pose(rot(UP, rng.uniform(0, 6)), (x, y, H(x, y)-.05)))
    herbe(L); charrette(L, float(axe(-42))+5.1, -42, 1.25); b = L('Clotures', 'bois')
    for y0, y1, s in ((-40, -21, -1), (14, 33, 1), (-74, -60, 1)):
        P = []
        for y in np.arange(y0, y1, 2.3):
            x = float(axe(y))+s*6.1; z = H(x, y); p = np.array([x, y, z]); t = p+[rng.normal(0, .12), rng.normal(0, .12), rng.uniform(.85, 1.15)]; b.poutre(p-[0, 0, .3], t, .1, .09, s=int(y)); P.append((p, t))
        for (p, t), (q, u) in zip(P, P[1:]):
            for f in (.45, .85):
                r = rng.random()
                if r < .2: continue
                a, c = p+(t-p)*f, q+(u-q)*f; c = c if r > .4 else np.array([*c[:2], q[2]+.02]); b.poutre(a, c, .045, .09, arc=.02, s=int(f*10), use=.008)
    ville.fait(dos); L.ecrit(dos+'/route.vmsh')
    # carreau de lucerne : cadre de laiton a charniere, x vers l'ouverture
    C = Lot(); c = C('Cadre', 'laiton'); w, h = .15, .235
    for a, d in (((0, 0, 0), (w, 0, 0)), ((0, 0, h), (w, 0, h)), ((0, 0, 0), (0, 0, h)), ((w, 0, 0), (w, 0, h)), ((w/2, 0, 0), (w/2, 0, h))): c.poutre(a, d, .012, .012, use=.0006, tuile=.4)
    g = C('Carreau', 'verre'); q = np.array([[0, 0, 0], [w, 0, 0], [w, 0, h], [0, 0, h]]); g.quads([q, q[::-1]]); C.ecrit(dos+'/carreau.vmsh')
    # dalle qui ferme la cachette de la borne, livre d'enfant, denier, papier plie
    D = Lot(); D('Dalle_cachette', 'roche').bloc((0, 0, .02), (.36, .3, .055), b=.018, use=.012, tuile=1.4); D('Denier', 'fer').tourne((0, 0, 0), [(0, 0), (.012, 0), (.0125, .0008), (.012, .0017), (0, .0017)], 16)
    v = D('Livre', 'cuir'); v.bloc((0, -.075, .012), (.2, .15, .006), b=.002, tuile=.6); v.bloc((0, .075, .012), (.2, .15, .006), b=.002, tuile=.6)
    t = np.linspace(0, 1, 9)
    for s in (-1, 1): e = np.stack([t*.142*s, .015+.017*np.sin(t*2.6+.35)*(1-t*.5)], 1); P = np.stack([np.stack([0*t+x, e[:, 0], e[:, 1]], 1) for x in (-.093, .093)]); D('Pages', 'papier').grille(P, np.stack([np.stack([np.full(9, u), .5+s*t*.5], 1) for u in (0, 1)]), envers=s > 0)
    p = D('Papier', 'papier'); u, w = np.meshgrid(np.linspace(-.5, .5, 9), np.linspace(-.5, .5, 7), indexing='ij'); P = np.stack([u*.15, w*.105, .006*np.cos(u*9)*np.sin(w*5+1)+.004], -1); p.grille(P, np.stack([u+.5, w+.5], -1)); p.grille(P-[0, 0, .0006], np.stack([u+.5, w+.5], -1), envers=True); D.ecrit(dos+'/objets.vmsh')
    x, y = MORT; info['mort'] = dict(x=x, y=y, z=H(x, y)); info['axe'] = [[float(axe(y)), float(y), H(axe(y), y)] for y in np.arange(SUD+1, NORD, 1.)]
    info['ouest'] = dict(x=SOCLE[0]-auberge.LX-auberge.EP, y=SOCLE[1]-1.27); json.dump(info, open(dos+'/reperes.json', 'w'))
    for (n, m), p in sorted(L.o.items(), key=lambda t: -t[1].tris())[:14]: print(n, m, p.tris())


if __name__ == '__main__': fait(sys.argv[1])
