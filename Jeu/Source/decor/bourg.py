"""Maisons de bourg a pans de bois : etages en encorbellement, toits affaisses, portes clouees. Chaque maison se batit dans son repere (x le long de la facade, y vers l'interieur, z haut), puis se deforme et se pose."""
import numpy as np
from forme import Lot, Piece, UP, bruit, fbm, lisse, mur, rot
import auberge
from maconnerie import assises, bardeaux

V = lambda *a: np.array(a, float)
HR, HE = 2.95, 2.5          # hauteur du rez-de-chaussee, d'un etage


def nappe(p, G, uv, N, masque=None, tuile=None):
    """Grille tournee vers N."""
    G = np.asarray(G, float); n = np.cross(G[-1, 0]-G[0, 0], G[0, -1]-G[0, 0]); p.grille(G, uv if tuile is None else uv/tuile, masque=masque, envers=bool(n@np.asarray(N, float) < 0)); return p


def voile(p, P, u0, u1, z0, z1, d=0., trous=(), pas=.5, tuile=2., rel=.02, s=0, haut=None):
    """Paroi d'une seule epaisseur, percee, vue du cote exterieur. P(u, z, d), d vers l'interieur."""
    us = np.unique(np.round(np.r_[np.linspace(u0, u1, max(2, int((u1-u0)/pas)+2)), [x for t in trous for x in t[:2]]], 3)); zs = np.unique(np.round(np.r_[np.linspace(z0, z1, max(2, int((z1-z0)/pas)+2)), [x for t in trous for x in t[2:]]], 3)); us, zs = us[(us >= u0-1e-3) & (us <= u1+1e-3)], zs[(zs >= z0-1e-3) & (zs <= z1+1e-3)]
    U, Z = np.meshgrid(us, zs, indexing='ij'); cu, cz = (us[1:]+us[:-1])/2, (zs[1:]+zs[:-1])/2; m = np.ones((len(cu), len(cz)), bool)
    for a, b, c, e in trous: m &= ~((cu[:, None] > a) & (cu[:, None] < b) & (cz[None] > c) & (cz[None] < e))
    if haut is not None: m &= zs[None, :-1] < haut(cu)[:, None]-.02; Z = np.minimum(Z, haut(U))
    A = P(U, Z, 0*U+d); N = P(V(0), V(0), V(-1))[0]-P(V(0), V(0), V(0))[0]; A = A+N*(rel*fbm(A, 1.7, 3, s))[..., None]; nappe(p, A, np.stack([U, Z], -1)/tuile+s*.37, N, m)


def pave(p, c, t, R=None, tuile=1.3, fil=2, s=0):
    """Pave a aretes vives, douze triangles, pour les pieces menues ou lointaines."""
    R = np.eye(3) if R is None else np.asarray(R, float); t = np.asarray(t, float)/2; c = np.asarray(c, float)
    for a in range(3):
        u, v = (a+1) % 3, (a+2) % 3
        if u == fil: u, v = v, u
        for sg in (-1, 1):
            G = np.zeros((2, 2, 3)); G[..., a] = sg*t[a]; G[..., u] = [[-t[u]]*2, [t[u]]*2]; G[..., v] = [[-t[v], t[v]]]*2; nappe(p, G@R.T+c, G[..., [u, v]]/tuile+s*.37, R[:, a]*sg)


def barre(p, a, b, w, h, s=0, n=2, arc=0.):
    """Piece de bois a quatre pans, pour les bois menus ou hauts."""
    a, b = np.asarray(a, float), np.asarray(b, float); q = np.linspace(0, 1, n)[:, None]; ch = a+(b-a)*q; ch[:, 2] -= arc*np.sin(np.pi*q[:, 0]); p.balaye(ch, np.array([[-w, -h], [w, -h], [w, h], [-w, h]])/2, 1+bruit(ch+s, 1.7, 9)*.07, 1.4)


def face(R, c): return lambda u, z, d: np.stack(np.broadcast_arrays(*[np.asarray(q, float) for q in (u, d, z)]), -1)@np.asarray(R).T+np.asarray(c, float)


def planche(p, P, a, b, l, e, d, s=0, use=.006, n=3):
    """Planche posee contre la paroi, de a = (u, z) a b, a la profondeur d."""
    A, B = P(V(a[0]), V(a[1]), V(d))[0], P(V(b[0]), V(b[1]), V(d))[0]; N = P(V(0), V(0), V(-1))[0]-P(V(0), V(0), V(0))[0]; 
    if min(a[1], b[1]) < 3.4: p.poutre(A, B, l, e, use=use, s=s, n=n, haut=N, tuile=1.3); return
    q = np.linspace(0, 1, max(2, n-1))[:, None]; ch = A+(B-A)*q; ch[1:-1] += np.stack([bruit(ch[1:-1]+7*k, 1.1, s+k) for k in range(3)], -1)*use*1.6; p.balaye(ch, np.array([[-l, -e], [l, -e], [l, e], [-l, e]])/2, 1+bruit(ch, 1.7, s+9)*.07, 1.3, haut=N)


def fenetre(M, P, u, z, l, h, etat, g):
    """Dormant, croisee et volets. etat : close, ouverte, pendante, clouee, nue."""
    bo, pa = M('bois', 'bois'), M('volets', 'bois pale'); a, b = u-l/2, u+l/2; N = P(V(0), V(0), V(-1))[0]-P(V(0), V(0), V(0))[0]
    nappe(M('noir', 'charbon'), np.stack([P(V(q, q), V(z-.3, z+h+.3), V(.24, .24)) for q in (a-.32, b+.32)]), np.zeros((2, 2, 2)), N)
    for q in (a-.04, b+.04): planche(bo, P, (q, z-.08), (q, z+h+.08), .1, .2, -.0, 1, .003, 2)
    planche(bo, P, (a-.14, z-.06), (b+.14, z-.06), .11, .3, -.05, 2, .004, 2); planche(bo, P, (a-.1, z+h+.05), (b+.1, z+h+.05), .11, .22, -.01, 3, .004, 2)
    planche(bo, P, (u, z), (u, z+h), .05, .06, .06, 4, .002, 2); planche(bo, P, (a, z+h*.62), (b, z+h*.62), .05, .06, .07, 5, .002, 2)
    if etat in ('close', 'clouee', 'ouverte', 'pendante'):
        for s in (-1, 1):
            if etat == 'pendante' and s < 0: continue
            v = Piece(); w = l/2
            for k in range(3): pave(v, (w*(k+.5)/3, 0, 0), (w/3-.008, .03, h-.02+g.normal(0, .008)), tuile=1.2, s=k)
            for zz in (-h*.34, h*.34): pave(v, (w/2, -.026, zz), (w-.03, .024, .08), tuile=1.2, fil=0, s=7)
            t = {'close': g.uniform(0, .1), 'clouee': 0., 'ouverte': g.uniform(1.7, 2.9), 'pendante': g.uniform(1.2, 2.4)}[etat]; R = np.stack([(P(V(1), V(0), V(0))-P(V(0), V(0), V(0)))[0], -N, UP], 1); T = rot(UP, t*s if s > 0 else -t)
            if s > 0: v.pose(rot(UP, np.pi))
            if etat == 'pendante': T = T@rot([0, 1, 0], .32); 
            pa.plus(v.pose(R@T, P(V(b if s > 0 else a), V(z+h/2-(.12 if etat == 'pendante' else 0)), V(-.06))[0]))
    if etat == 'clouee':
        for k in range(2): planche(pa, P, (a-.16, z+h*(.25+.42*k)+g.normal(0, .05)), (b+.16, z+h*(.25+.42*k)+g.normal(0, .08)), .15, .035, -.12, 20+k)


def clous(m, P, pts, d):
    for u, z in pts: c = P(V(u), V(z), V(d))[0]; pave(m, c, (.026, .026, .026), rot([1, 1, .3], u*7))


def porte(M, P, u, l, h, etat, g, z0=0.):
    """etat : clouee (condamnee), declouee (rouverte par l'Hospice), close, vide."""
    bo, pa, fe = M('bois', 'bois'), M('portes', 'bois'), M('fer', 'fer rouille'); a, b = u-l/2, u+l/2; N = P(V(0), V(0), V(-1))[0]-P(V(0), V(0), V(0))[0]; X = (P(V(1), V(0), V(0))-P(V(0), V(0), V(0)))[0]; R = np.stack([X, -N, UP], 1)
    for q in (a-.09, b+.09): planche(bo, P, (q, z0-.05), (q, z0+h+.12), .18, .3, -.01, 1, .006, 3)
    planche(bo, P, (a-.24, z0+h+.12), (b+.24, z0+h+.12), .24, .34, -.03, 2, .008, 3); M('seuils', 'pierre').bloc(P(V(u), V(z0+.0), V(-.12))[0], (l+.3, .5, .16), R, b=.03, use=.02, s=3, tuile=1.4)
    if etat != 'creuse': nappe(M('noir', 'charbon'), np.stack([P(V(q, q), V(z0-.1, z0+h+.05), V(.62, .62)) for q in (a-.1, b+.1)]), np.zeros((2, 2, 2)), N)
    if etat not in ('vide', 'creuse'):
        v = Piece(); n = 5
        for k in range(n): v.bloc((l*(k+.5)/n, 0, h/2), (l/n-.01, .05, h-.03+g.normal(0, .008)), b=.008, use=.006, s=int(g.integers(99)), tuile=1.4, fil=2)
        for zz in (.38, h-.4): v.bloc((l/2, .035, zz), (l-.06, .03, .13), b=.006, s=9, tuile=1.4, fil=0)
        t = -1.15 if etat == 'declouee' else 0.; pa.plus(v.pose(R@rot(UP, -t), P(V(a), V(z0+.04), V(.16))[0]))
        if etat != 'declouee':
            for zz in (.42, h-.42): planche(fe, P, (a+.02, z0+zz), (a+l*.72, z0+zz), .05, .02, .125, 4, .003, 2)
            t = np.linspace(0, 2*np.pi, 13); c = P(V(b-.17), V(z0+1.02), V(.09))[0]; fe.balaye(c+.055*np.cos(t)[:, None]*X+.055*np.sin(t)[:, None]*UP, [(-.007, -.007), (.007, -.007), (.007, .007), (-.007, .007)], bouts=False)
    if etat == 'clouee':
        C = [(z0+.55, .10), (z0+1.0, -.06), (z0+1.42, .05), (z0+1.86, -.11)]; o = []
        for k, (zz, i) in enumerate(C): i += g.normal(0, .05); planche(M('planches', 'bois pale'), P, (a-.3-g.uniform(0, .12), zz-i), (b+.3+g.uniform(0, .12), zz+i), g.uniform(.15, .21), .036, -.19-.01*k, 30+k, .008); o += [(q, zz+i*(q-u)/(l/2+.3)+w) for q in (a-.18, b+.18) for w in (-.035, .035)]
        clous(fe, P, o, -.222)
    if etat == 'declouee':          # planches arrachees au pied, marque a la craie sur le montant
        for k in range(3): q = P(V(u+g.uniform(-.8, .8)), V(z0+.05), V(-.55-g.uniform(0, .5)))[0]; t = g.uniform(0, 3); d = V(np.cos(t), np.sin(t), 0)*.55; M('planches', 'bois pale').poutre(q-d, q+d+UP*g.uniform(0, .12), .17, .036, use=.008, s=k, n=3)
        t = np.linspace(.3, 6.4, 15); c = P(V(b+.42), V(z0+1.5), V(-.05))[0]; m = M('craie', 'craie'); B = [(-.011, -.004), (.011, -.004), (.011, .004), (-.011, .004)]; m.balaye(c+.11*np.cos(t)[:, None]*X+(.13*np.sin(t))[:, None]*UP, B, haut=N); m.balaye([c-UP*.24, c-UP*.02, c+UP*.09], B, haut=N)


def pains(M, P, u, z, l, g):
    """Trois pains moisis au haut d'une fenetre, sur leur planche."""
    planche(M('bois', 'bois'), P, (u-l*.62, z), (u+l*.62, z), .05, .3, -.12, 6, .004, 2)
    for k in range(3): c = P(V(u+(k-1)*l*.36+g.normal(0, .02)), V(z+.085), V(-.14))[0]; auberge.miche(M('pains', 'pain'), np.asarray(c)-(0, 0, .06), .118, .125, int(abs(c[1])*13)+k, 18)


def etage(M, P, w, z0, z1, g, baies, dens=1.15, tor='torchis', etats=('close', 'ouverte', 'pendante', 'nue', 'clouee')):
    """Pan de bois : sablieres, poteaux, decharges et remplissage ; baies : rangs des travees percees."""
    n = max(2, int(round(w/dens))); X = np.linspace(-w/2+.09, w/2-.09, n+1); X[1:-1] += g.normal(0, .05, n-1); m = M('bois', 'bois'); T = []; al = z0+.86; hf = min(1.08, z1-al-.36)
    for i in baies:
        if i < n: T.append((X[i]+.17, X[i+1]-.17, al, al+hf))
    voile(M(tor, tor), P, -w/2, w/2, z0, z1, .035, T, .48, 2.1, .022, int(g.integers(99)))
    for z, h in ((z0+.1, .2), (z1-.09, .17)): planche(m, P, (-w/2, z), (w/2, z), h, .2, .0, int(g.integers(99)), .012, 5)
    for x in X: planche(m, P, (x, z0+.18), (x+g.normal(0, .02), z1-.16), .17, .18, .0, int(g.integers(99)), .012, 4)
    for i in range(n):
        a, b = X[i]+.07, X[i+1]-.07
        if i in baies: planche(m, P, (a, al-.12), (b, al-.12), .12, .16, .01, i, .006, 2); planche(m, P, (a+(b-a)*.5, z0+.18), (a+(b-a)*.5, al-.18), .11, .15, .012, i, .006, 2); t = T[[k for k in baies if k < n].index(i)]; fenetre(M, P, (t[0]+t[1])/2, t[2], t[1]-t[0], t[3]-t[2], str(g.choice(etats)), g); continue
        k = g.integers(4); lo, hi = z0+.2, z1-.18; md = (lo+hi)/2
        if k == 0: planche(m, P, (a, lo), (b, hi), .14, .15, .012, i, .01, 4)
        elif k == 1: planche(m, P, (b, lo), (a, hi), .14, .15, .012, i, .01, 4)
        elif k == 2: planche(m, P, (a, md), (b, md), .13, .15, .012, i, .008, 3); planche(m, P, (a, lo), (b, md-.06), .12, .14, .014, i, .008, 3); planche(m, P, (b, lo), (a, md-.06), .12, .14, .02, i+3, .008, 3)
        else: planche(m, P, (a, md), (b, md), .13, .15, .012, i, .008, 3); planche(m, P, ((a+b)/2, md), ((a+b)/2, hi), .12, .14, .012, i, .008, 2)


def maison(L, grp, x, y, z, a, w, p, et=2, s=0, jet=.34, sens='pignon', rdc='bois', prt=('close', None), fen=(1,), flancs=(0, 0), brule=0., inc=None, pente=1.25, lucarne=False, detail=True, chem=True, pain=False, creuse=None, base=-1.2, bv=None, etats=('close', 'ouverte', 'pendante', 'nue', 'clouee')):
    """Pose une maison ; a = direction de la facade (angle de sa normale). Rend le repere du monde et le nez du faite."""
    g = np.random.default_rng(1000+s); B = Lot(); M = lambda n, m: B(n, m); H = HR+et*HE; I = np.eye(3); F = lambda j: face(I, (0, -j, 0)); G = lambda sg: face(rot(UP, sg*np.pi/2), (sg*w/2, p/2, 0)); inc = g.normal(0, .028) if inc is None else inc
    # rez-de-chaussee
    etat, up = prt; up = g.uniform(-.2, .2)*w if up is None else up; T = [] if etat == 'aucune' else [(up-.52, up+.52, -.1, 2.05)]; n = max(2, int(round(w/1.15))); wf = []
    for i in fen:
        c = -w/2+w*(i+.5)/n
        if all(abs(c-up) > 1.1 for _ in T): wf.append(c)
    Tf = [(c-.36, c+.36, 1.05, 1.95) for c in wf]; P0 = F(0)
    if creuse is not None: creuse(M, w, p, T, Tf, g)
    elif rdc == 'pierre':
        Q = lambda u, zz, d: P0(u, zz, -np.asarray(d, float)); libre = lambda u, zz: np.all([(u < a_-.12) | (u > b_+.12) | (zz < c_-.1) | (zz > d_+.12) for a_, b_, c_, d_ in T+Tf], 0) if T+Tf else np.ones(np.broadcast(u, zz).shape, bool)
        assises(M('pierre', 'pierre'), Q, -w/2, w/2, base, HR-.1, .4, .72, libre=libre, s=s, jeu=.03, tuile=1.7); voile(M('fond', 'pierre'), P0, -w/2, w/2, base, HR, .04, T+Tf, .9, 2., .0, s)
    else:
        Q = lambda u, zz, d: P0(u, zz, -np.asarray(d, float)); libre = lambda u, zz: np.all([(u < a_-.1) | (u > b_+.1) | (zz < c_-.1) for a_, b_, c_, _ in T], 0) if T else np.ones(np.broadcast(u, zz).shape, bool)
        assises(M('pierre', 'pierre'), Q, -w/2, w/2, base, .62, .34, .6, libre=libre, s=s, jeu=.03, tuile=1.7); voile(M('torchis', 'torchis'), P0, -w/2, w/2, .5, HR, .05, T+Tf, .5, 2.1, .03, s)
        for c in np.unique(np.round([-w/2+.1, w/2-.1]+[q for t in T for q in (t[0]-.36, t[1]+.36)], 2)): planche(M('bois', 'bois'), P0, (c, .6), (c, HR-.1), .2, .22, .0, int(c*9) % 50, .012, 4)
        planche(M('bois', 'bois'), P0, (-w/2, HR-.12), (w/2, HR-.12), .22, .24, .0, 4, .012, 5); voile(M('fond', 'pierre'), P0, -w/2, w/2, base, .62, .045, (), .9, 2., .0, s)
    for c in wf: fenetre(M, P0, c, 1.05, .72, .9, str(g.choice(etats)), g); pain and pains(M, P0, c, 2.1, .72, g)
    if T: porte(M, P0, up, 1.0, 2.05, etat, g)
    # etages en saillie
    for k in range(et):
        j = jet*(k+1); z0 = HR+k*HE; Pk = F(j); nb = max(2, int(round(w/1.15))); bs = tuple(i for i in range(nb) if (i+k+s) % 2 == 1) if nb > 2 else (int(g.integers(2)),); etage(M, Pk, w, z0, z0+HE, g, bs if detail else (), etats=etats); nappe(M('dessous', 'bois'), np.array([[[-w/2, -j, z0+.02], [-w/2, -j+jet+.1, z0+.02]], [[w/2, -j, z0+.02], [w/2, -j+jet+.1, z0+.02]]]), np.array([[[0, 0], [0, .3]], [[w, 0], [w, .3]]])/1.5, -UP)
        for c in np.linspace(-w/2+.12, w/2-.12, max(3, int(w/.75))): barre(M('bois', 'bois'), (c, -j-.12, z0-.06), (c, -j+jet+.12, z0-.06), .15, .17, int(c*31) % 77)
        for c in (-w/2+.13, 0., w/2-.13): t = np.linspace(0, np.pi/2, 5); M('bois', 'bois').balaye(np.stack([0*t+c, -j+jet+.03-jet*np.sin(t), z0-.62+.5*(1-np.cos(t))], 1), [(-.06, -.06), (.06, -.06), (.06, .06), (-.06, .06)], 1+.3*np.sin(2*t), 1.4, haut=(1, 0, 0))
    jt = jet*et; xt = w/2; zf = H+pente*(w/2 if sens == 'pignon' else (p+jt)/2)
    # flancs, revers, pignons
    for q, sg in enumerate((-1, 1)):
        Gs = G(sg); lim = lambda u: 0*u+H if sens == 'pignon' else np.maximum(H, H+pente*((p+jt)/2-np.abs(np.asarray(u)-sg*-0*0+sg*jt/2)))
        if flancs[q] and detail:
            assises(M('pierre', 'pierre'), lambda u, zz, d: Gs(u, zz, -np.asarray(d, float)), -p/2, p/2, base, .62, .34, .6, s=s+q, jeu=.03, tuile=1.7); etage(M, Gs, p, .55, HR, g, (1,), etats=etats)
            for k in range(et): etage(M, Gs, p, HR+k*HE, HR+(k+1)*HE, g, tuple(i for i in range(9) if (i+k) % 3 == 1), etats=etats)
        else: voile(M('torchis', 'torchis'), Gs, -p/2, p/2, base, H, .02, (), 1.3, 2.1, .03, s+q)
        for k in range(et): j0 = jet*(k+1); z0 = HR+k*HE; nappe(M('torchis', 'torchis'), np.array([[[sg*(w/2-.02), -j0, z0], [sg*(w/2-.02), 0, z0]], [[sg*(w/2-.02), -j0, z0+HE], [sg*(w/2-.02), 0, z0+HE]]]), np.array([[[0, 0], [1, 0]], [[0, 1], [1, 1]]], float), (sg, 0, 0))
    Pr = face(rot(UP, np.pi), (0, p, 0)); voile(M('torchis', 'torchis'), Pr, -w/2, w/2, base, H, .0, (), 1.6, 2.1, .02, s+5)
    bo, dep = M('bois', 'bois'), .5
    if sens == 'pignon':
        tri = lambda u: H+pente*(w/2-np.abs(u)); Pg = F(jt); to = [(-.34, .34, H+.55, H+1.45)] if w > 3.4 else []; voile(M('torchis', 'torchis'), Pg, -w/2, w/2, H, zf, .035, to, .4, 2.1, .02, s+7, tri); voile(M('torchis', 'torchis'), Pr, -w/2, w/2, H, zf, 0., (), .7, 2.1, .02, s+8, tri)
        if to: fenetre(M, Pg, 0., H+.55, .68, .9, str(g.choice(etats)), g)
        for sg in (-1, 1): planche(bo, Pg, (sg*w/2, H+.05), (0, zf-.05), .2, .2, -.0, 3+sg, .012, 6); planche(bo, Pg, (sg*(w/2+.3), H-.3*pente), (0, zf+.1), .24, .07, -dep, 5+sg, .01, 6); planche(bo, Pg, (sg*w*.25, H+.1), (sg*w*.25, tri(w*.25)-.1), .15, .16, .0, 8+sg, .01, 3)
        planche(bo, Pg, (-w/2, H+.08), (w/2, H+.08), .2, .22, -.01, 6, .012, 5); planche(bo, Pg, (-w*.26, H+pente*w*.23), (w*.26, H+pente*w*.23), .15, .17, .0, 7, .01, 3)
        y0, y1 = -jt-dep, p+.25; e = w/2+.32; ze = H-.32*pente; pans = [((e, y0, ze), (e, y1, ze), (0, y1, zf), (0, y0, zf)), ((-e, y1, ze), (-e, y0, ze), (0, y0, zf), (0, y1, zf))]; ch = [((0, yy, zf-.1), (sg*e, yy, ze-.1)) for yy in np.arange(y0+.2, y1, .62) for sg in (-1, 1)]
        nez = V(0, y0, zf)
    else:
        ym = (p-jt)/2; e = (p+jt)/2+.42; ze = H-.42*pente; x0, x1 = -w/2-.3, w/2+.3; pans = [((x0, ym-e, ze), (x1, ym-e, ze), (x1, ym, zf), (x0, ym, zf)), ((x1, ym+e, ze), (x0, ym+e, ze), (x0, ym, zf), (x1, ym, zf))]; ch = [((xx, ym, zf-.1), (xx, ym+sg*e, ze-.1)) for xx in np.arange(x0+.2, x1, .62) for sg in (-1, 1)]; nez = V(0, ym, zf)
        for sg in (-1, 1): voile(M('torchis', 'torchis'), face(rot(UP, sg*np.pi/2), (sg*w/2, ym, 0)), -(p+jt)/2, (p+jt)/2, H, zf, .02, (), .7, 2.1, .03, s+20+sg, lambda u: H+pente*((p+jt)/2-np.abs(u)))
        for c in np.linspace(-w/2+.1, w/2-.1, max(4, int(w/.6))): barre(bo, (c, -jt+.3, H-.06), (c, -jt-.36, H-.12), .1, .12, int(c*17) % 50)
    tr = None if not brule else (lambda q, k: lambda u, v: fbm(V(u*3.1+q*5, v*2.7, s*.7)[None], 1.1, 3, s)[0]*1.7+brule-.55 > 0)
    for q, t in enumerate(pans):
        tq = tr(q, 0) if tr else None; bardeaux(M('toit', 'bardeau'), *t, pas=.42 if detail else .6, large=.34 if detail else .6, s=s+q, trou=tq); a_, b_, c_, d_ = (V(*v) for v in t); no = np.cross(b_-a_, d_-a_); no /= np.linalg.norm(no); U = np.linspace(0, 1, 9); W = np.linspace(0, 1, 7); uu, vv = np.meshgrid(U, W, indexing='ij'); Q = (a_+(b_-a_)*uu[..., None])*(1-vv[..., None])+(d_+(c_-d_)*uu[..., None])*vv[..., None]; mk = np.ones((8, 6), bool)
        if tq: mk = np.array([[not tq((U[i]+U[i+1])/2, (W[j]+W[j+1])/2) for j in range(6)] for i in range(8)])
        uv = np.stack([uu*np.linalg.norm(b_-a_), vv*np.linalg.norm(d_-a_)], -1)/1.5; m = M('voliges', 'bois brule' if brule else 'bois'); nappe(m, Q-no*.01, uv, no, mk); nappe(m, Q-no*.05, uv, -no, mk)
    for k, (c, d) in enumerate(ch):
        if brule or k % 2 == 0: barre(M('chevrons', 'bois brule' if brule else 'bois'), c, d, .1, .12, k, 4 if brule else 2, .12*bool(brule))
    if chem:
        cx, cy = (w*.22*g.choice([-1, 1]), p*.62) if sens == 'pignon' else (w*.3*g.choice([-1, 1]), nez[1]+.35); zz = H; ht = zf+.9
        while zz < ht: pave(M('cheminee', 'pierre'), (cx+g.normal(0, .014), cy+g.normal(0, .014), zz+.15), (.86+g.normal(0, .02), .72, .3), rot(UP, g.normal(0, .025)), 1.6, 0, int(zz*9)); zz += .3
        M('cheminee', 'pierre').bloc((cx, cy, zz+.05), (1.06, .92, .14), b=.03, use=.02, s=3, tuile=1.6)
    # deformation : devers, ventre des etages, faite creuse
    f0 = .06+.05*g.random(); sag = .22*g.uniform(.5, 1.3); ph = g.uniform(0, 50)
    def tordu(Q):
        S = Q.shape; Q = Q.reshape(-1, 3).copy(); k = lisse(2.3, 6., Q[:, 2]); N = np.stack([bruit(Q*[1, 1, .8]+ph+q*13, .33, s+q) for q in range(3)], -1)
        Q[:, 0] += inc*np.maximum(Q[:, 2]-2.4, 0)**1.15+f0*2*k*N[:, 0]; Q[:, 1] += k*f0*1.6*N[:, 1]-.012*np.maximum(Q[:, 2]-2.4, 0)*g0; t = lisse(H-.4, zf, Q[:, 2]); l = np.clip((Q[:, 1]+jt)/(p+jt), 0, 1) if sens == 'pignon' else np.clip(Q[:, 0]/w+.5, 0, 1); Q[:, 2] += k*f0*N[:, 2]-sag*t*np.sin(np.pi*l); return Q.reshape(S)
    g0 = g.uniform(-.3, 1.2); R = rot(UP, a+np.pi/2); T0 = V(x, y, z)
    for (n_, m_), pc in B.o.items(): pc.q = [tordu(np.asarray(q)) for q in pc.q]; L(f'{grp}_{n_}', m_).plus(pc.pose(R, T0))
    monde = lambda *q: tordu(V(*q)[None])[0]@R.T+T0
    return dict(monde=monde, R=R, a=a, etat=etat, nez=monde(*nez), porte=monde(up, 0, 0), fen=[monde(c, 0, 1.05) for c in wf], H=H, zf=zf)


if __name__ == '__main__':
    import sys
    L = Lot(); maison(L, 'A', 0, 0, 0, -np.pi/2, 4.8, 6., 2, 1, prt=('clouee', None), pain=True); maison(L, 'B', 5.2, 0, 0, -np.pi/2, 5.2, 6., 3, 2, rdc='pierre', prt=('declouee', None), fen=(0, 3)); maison(L, 'C', 10.8, 0, 0, -np.pi/2, 5.6, 6., 1, 3, sens='goutte', fen=(0, 3, 4)); maison(L, 'D', 16.4, 0, 0, -np.pi/2, 4.8, 6, 2, 4, brule=.55)
    L.ecrit(sys.argv[1]); print({g: sum(p.tris() for (n, _), p in L.o.items() if n.startswith(g)) for g in 'ABCD'})
