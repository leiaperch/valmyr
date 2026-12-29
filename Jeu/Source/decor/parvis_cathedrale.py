"""Facade ouest de la cathedrale des Suies, vue du parvis. python parvis_cathedrale.py sortie.vmsh reperes.json
Silhouette de ville.cathedrale decalee de 195 m au nord ; h compte au-dessus du parvis.
Couleurs de sommet, pierre : R = ciel visible, V = teinte autour de .5, B = lueur des foyers. Flammes : R = eclat, V = graine, B = opacite."""
import json
import sys
import numpy as np
import forme
import ville
from forme import Lot, Piece, UP, bruit, fbm, lisse, mur, rocher, rot
from maconnerie import assises

V = lambda *a: np.array(a, float)
SOL, YF = 9., 215.                                    # sol du parvis, nu de la facade
XT, YT = 18.5, 221.                                   # centre des tours
ETAGES = [(16., 0., 27.), (15., 27., 52.), (13.6, 52., 82.)]   # largeur, bas, haut
ROSE, HROSE = 8., 38.                                 # rayon et hauteur du centre
TUILE = 2.6                                           # metres couverts par une tuile de pierre
g = np.random.default_rng(215)


# ---------------------------------------------------------------- reperes de face et outils de trait
def plan(x, y, t=(1., 0.)):
    """P(u, h, d) : u le long de t, d vers l'exterieur, a droite de t."""
    return lambda u, h, d: np.stack(np.broadcast_arrays(x+t[0]*u+t[1]*d, y+t[1]*u-t[0]*d, SOL+np.asarray(h, float)), -1)


def arc(u0, u1, zn, k=1., n=24):
    """Arc brise equilateral, pas angulaire constant."""
    w = u1-u0; a = np.linspace(0, np.pi/3, max(1, n//2)+1); q = np.stack([w*np.cos(a), zn+k*w*np.sin(a)], 1); return np.r_[np.c_[u1-q[:, 0], q[:, 1]], np.c_[u0+q[-2::-1, 0], q[-2::-1, 1]]]


def dedans(P): return lambda u, h, d: P(u, h, -np.asarray(d, float))


def fin(ch, pas=2.):
    """Recoupe les segments plus longs que pas."""
    ch = np.asarray(ch, float); R = [ch[:1]]
    for a, b in zip(ch[:-1], ch[1:]): n = max(1, int(np.ceil(np.linalg.norm(b-a)/pas))); R.append(a+(b-a)*np.linspace(0, 1, n+1)[1:, None])
    return np.concatenate(R)


def moulure(p, P, ch, pr, ferme=False, tuile=1.7, ech=None):
    """Balaye le profil (ecart a gauche, saillie) le long de ch (u, h) ; ecarts croissants, onglets aux angles."""
    ch, pr = np.asarray(ch, float), np.asarray(pr, float)
    if ferme: a, b = ch-np.roll(ch, 1, 0), np.roll(ch, -1, 0)-ch
    else: d = np.diff(ch, axis=0); a, b = np.r_[d[:1], d], np.r_[d, d[-1:]]
    a = a/(np.linalg.norm(a, axis=1, keepdims=True)+1e-9); b = b/(np.linalg.norm(b, axis=1, keepdims=True)+1e-9); m = a+b; m /= np.linalg.norm(m, axis=1, keepdims=True)+1e-9
    N = np.stack([-m[:, 1], m[:, 0]], 1)/np.maximum(np.einsum('ij,ij->i', m, a), .45)[:, None]; e = np.ones(len(ch)) if ech is None else np.asarray(ech, float)
    X = ch[:, None]+N[:, None]*pr[None, :, :1]*e[:, None, None]; D = pr[None, :, 1]*e[:, None]
    c = np.r_[ch, ch[:1]] if ferme else ch; lg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; pe = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    return p.grille(P(X[..., 0], X[..., 1], D), np.stack(np.broadcast_arrays(pe[None]/tuile+ch[0, 0]*.37, lg[:, None]/tuile+ch[0, 1]*.13), -1), fu=ferme)


def barre(w, dep, d=0.):
    """Meneau : nez etroit, flancs chanfreines."""
    return V((-w/2, d-dep), (-w/2, d-dep*.5), (-w*.17, d), (w*.17, d), (w/2, d-dep*.5), (w/2, d-dep))


def filet(w, dep, d=0.): return V((-w/2, d-dep), (-w*.2, d), (w*.2, d), (w/2, d-dep))


def arche(u0, u1, zn, bas=None, n=10, pas=2.2):
    A = arc(u0, u1, zn, 1., n); return A if bas is None else np.r_[fin([[u0, bas], [u0, zn]], pas)[:-1], A, fin([[u1, zn], [u1, bas]], pas)[1:]]


def accolade(u, h, l, H, n=8):
    """Arc en accolade : depart d'aplomb, pointe effilee."""
    t = np.linspace(0, 1, n+1)[:, None]; b = V((l/2, 0), (l/2, .62*H), (.03*l, .5*H), (0, H)); q = (1-t)**3*b[0]+3*(1-t)**2*t*b[1]+3*(1-t)*t*t*b[2]+t**3*b[3]
    return np.r_[np.c_[u-q[:, 0], h+q[:, 1]], np.c_[u+q[::-1, 0], h+q[::-1, 1]][1:]]


def cercle(u, h, r, n=24, a0=0.):
    a = a0-np.arange(n)*2*np.pi/n; return np.stack([u+r*np.cos(a), h+r*np.sin(a)], 1)


def paroi(p, P, u0, u1, h0, h1, baies=(), ep=1.4, haut=None, pas=1.8, dos=False, s=0, tetes=None):
    """Mur epais perce d'arcs brises (u0, u1, bas, naissance). tetes : courbes d'arc imposees."""
    q = Piece(); D = dedans(P); T, A = [], []
    for k, (a, b, c, zn) in enumerate(baies): A.append(arc(a, b, zn, 1., 14) if tetes is None or tetes[k] is None else tetes[k]); T.append((a, b, c, A[-1][:, 1].max()+.12))
    mur(q, D, np.linspace(u0, u1, max(2, int((u1-u0)/pas)+2)), np.linspace(h0, h1, max(2, int((h1-h0)/pas)+2)), T, ep, haut, TUILE, .02, s)
    if not dos: [L.pop(1) for L in (q.q, q.uv, q.c)]
    for A_, t in zip(A, T):
        k = np.linspace(0, 1, 3)[None]; U = np.repeat(A_[:, :1], 3, 1); H = A_[:, 1:]+(t[3]-A_[:, 1:])*k; q.grille(P(U, H, 0*U), np.stack([U, H], -1)/TUILE)
        if dos: q.grille(P(U, H, 0*U-ep), np.stack([U, H], -1)/TUILE, envers=True)
        d = np.repeat(V(0, .5, 1)[None]*ep, len(A_), 0); q.grille(P(U, np.repeat(A_[:, 1:], 3, 1), -d), np.stack([d, H*0+np.arange(len(A_))[:, None]*.4], -1)/TUILE, envers=True)
    p.plus(q); return p


def parement(p, x, y, a, b, h0, h1, h, l, cotes, s):
    """Assises sur les faces d'une pile a l'aplomb."""
    for k in cotes: t, m, w = {'s': ((1, 0), (0, -b/2), a), 'e': ((0, 1), (a/2, 0), b), 'o': ((0, -1), (-a/2, 0), b)}[k]; assises(p, plan(x+m[0], y+m[1], t), -w/2+.44, w/2-.44, h0, h1, h, l, libre((), 0, .62, s), jeu=.05, s=s+ord(k), tuile=1.7)


def libre(baies, marge=.85, manque=.6, s=0):
    """Faux dans les baies et la ou des pierres sont tombees."""
    def f(u, h):
        ok = bruit(np.stack([u, h*1.0, 0*u+s*3.3], -1), .42, s) < manque
        for a, b, c, zn in baies: m, l = (a+b)/2, (b-a)/2+marge; x = np.abs(u-m)/l; ok &= ~((x < 1) & (h > c-marge*.6) & (h < zn+marge+.866*(b-a)*(1-np.minimum(x, 1)**2)))
        return ok
    return f


# ---------------------------------------------------------------- ornements
def _hampe(cp, ec, k):
    q = Piece(); cp = np.asarray(cp, float); a = np.arange(k)*2*np.pi/k; ch = np.stack([cp[:, 0], 0*cp[:, 0], cp[:, 1]], 1); q.balaye(ch, np.stack([np.cos(a), np.sin(a)], 1)*.2, ec, .6, False, haut=(0, 1, 0)); return q.q[0], q.uv[0]


CROCHET = {True: _hampe([(-.1, 0), (.4, .08), (.8, .36), (.86, .78), (.55, 1.), (.36, .8)], [1., .75, .7, 1.1, 1.25, .3], 5), False: _hampe([(-.1, 0), (.72, .22), (.5, .95)], [1.5, 1.5, .3], 3)}


def crochet(p, c, dehors, haut, r, pres=False):
    """Feuille recourbee, x vers le dehors, z le long de l'arete."""
    q, uv = CROCHET[pres]; x = np.asarray(dehors, float)/np.linalg.norm(dehors); z = np.asarray(haut, float); z = z-x*(x@z); z /= np.linalg.norm(z); R = np.stack([x, np.cross(z, x), z], 1); p.quads(q*r*g.uniform(.85, 1.15)@R.T+np.asarray(c, float), uv)


def crochets(p, a, b, dehors, r, pas, pres=False, manque=.12):
    a, b = np.asarray(a, float), np.asarray(b, float); n = max(1, int(np.linalg.norm(b-a)/pas))
    for k in range(n):
        if g.random() > manque: crochet(p, a+(b-a)*(k+.5)/n, dehors, b-a, r, pres)


def fleuron(p, c, r, pres=False):
    p.tourne(c, (V((.35, -.6), (.3, 0), (.62, .25), (.66, .45), (.25, .7), (.2, 1.2), (.42, 1.45), (.3, 1.8), (0, 2.1)) if pres else V((.35, -.6), (.66, .35), (.2, .9), (.45, 1.45), (0, 2.1)))*r, 6 if pres else 4, 1.)
    for k in range(4 if pres else 3): a = k*(np.pi/2 if pres else 2.094)+.4; d = V(np.cos(a), np.sin(a), 0); crochet(p, np.asarray(c)+d*.2*r+V(0, 0, .75*r), d, UP, r*.95, pres)


def section(a, b, c, simple=False):
    """Plan de pile a double ressaut rentrant, sens direct."""
    q = V((0, -1), (-.38, -1), (-.38, -.38), (-1, -.38), (-1, 0))[[0, 2, 4] if simple else slice(None)]*c; R = []
    for sx, sy, inv in ((1, 1, 0), (-1, 1, 1), (-1, -1, 0), (1, -1, 1)): e = (V(a/2, b/2)+q)*V(sx, sy); R.append(e[::-1] if inv else e)
    return np.concatenate(R)


def pile(p, x, y, a, b, niv, c=.42, tuile=TUILE, dessus=False, pas=2.6, simple=False):
    """niv : (hauteur, retrait) de bas en haut."""
    N = [niv[0]]
    for q in niv[1:]:
        m = max(1, int((q[0]-N[-1][0])/pas)); h0, r0 = N[-1]; N += [(h0+(q[0]-h0)*k/m, r0+(q[1]-r0)*k/m) for k in range(1, m+1)]
    P = np.stack([np.c_[section(a-2*r, b-2*r, min(c, .3*(min(a, b)-2*r)), simple)+V(x, y), np.full(12 if simple else 20, SOL+h)] for h, r in N]); pe = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P[0], P[0, :1]], axis=0), axis=1))]
    p.grille(P, np.stack(np.broadcast_arrays(pe[None]/tuile, V(*[h for h, _ in N])[:, None]/tuile), -1), fv=True, envers=True)
    if dessus: c_ = P[-1].mean(0); n = np.roll(P[-1], -1, 0); p.quads(np.stack([np.broadcast_to(c_, P[-1].shape), P[-1], n, n], 1), tuile=tuile)


def ressaut(h, r0, r1, s=.14): return [(h-.45, r0), (h-.32, r0-s), (h-.08, r0-s), (h+(r1-r0)*2.4+.05, r1)]


def pinacle(p, x, y, h, l, H, crans=5, pres=False, casse=1., loin=False):
    """Fut a ressauts, quatre gables, aiguille a crochets."""
    hf = H*.34; pile(p, x, y, l, l, [(h, 0), (h+hf, 0)] if loin else [(h, 0), (h+hf*.12, 0), (h+hf*.2, .08*l), (h+hf, .08*l)], .2*l, pas=9., simple=not pres); R = l*.46; crans = min(crans, 3) if loin else crans
    for t in ((1, 0), (0, 1), (-1, 0), (0, -1))[:0 if loin else 4]:
        P = plan(x+t[1]*l*.47, y-t[0]*l*.47, t); b = h+hf; p.quads(P(V(-l*.5, l*.5, 0, 0), V(b, b, b+l*1.05, b+l*1.05), 0*V(0, 0, 0, 0)-.02*l)[None], tuile=1.7); moulure(p, P, [(-l*.56, b-.05*l), (0, b+l*1.12), (l*.56, b-.05*l)], filet(.16*l, .25*l, .1*l))
    ha = H*(1-.34)*casse; r1 = R*(1-casse)+.05*l*casse; a = np.arange(4)*np.pi/2+np.pi/4; z = np.linspace(0, 1, 4); S = np.stack([np.cos(a), np.sin(a)], 1)*R*1.414
    k = (1-z)*(1-.10*np.sin(np.pi*z))+r1/R*z; Q = np.stack([np.c_[V(x, y)+S*e, np.full(4, SOL+h+hf+.2*l+ha*t)] for e, t in zip(k, z)])
    if casse < 1: Q[-1, :, 2] += g.uniform(-.5, .5, 4)*l
    B = np.c_[V(x, y)+S*.98, np.full(4, SOL+h+hf-.12*l)]; p.grille(np.r_[B[None], Q], None, fv=True, envers=True, tuile=1.7)
    for j in range(4): crochets(p, Q[0, j]*.85+Q[-1, j]*.15, Q[-1, j], V(np.cos(a[j]), np.sin(a[j]), 0), .24*l, ha/crans, pres)
    if casse == 1 and not loin: fleuron(p, (x, y, SOL+h+hf+.2*l+ha), .24*l, pres)


def colonnette(p, x, y, h0, h1, r, seg=8, tuile=1.4):
    H = h1-h0; m = [(1, z) for z in np.linspace(3.2*r, H-3.4*r, max(2, int(H/2.6)+1))[1:-1]]
    p.tourne((x, y, SOL+h0), [(1.9*r, 0), (1.9*r, .7*r), (1.35*r, 1.2*r), (1.6*r, 1.7*r), (r, 2.4*r)]+[(r*a, z) for a, z in m]+[(r, H-3.4*r), (1.3*r, H-3.1*r), (1.05*r, H-2.8*r), (1.8*r, H-1.1*r), (2.*r, H-.6*r), (2.*r, H)], seg, tuile)


def dais(p, c, r, H):
    """Couronnement en etoile au-dessus d'une statue."""
    def etoile(P): P = P.copy(); k = np.arange(12) % 2; P[..., :2] *= np.where(k, .92, 1.)[None, :, None]; P[1:3, :, 2] += .30*H*k; P[4, :, 2] += .14*H*k; return P
    p.tourne(c, V((.05, .34), (.82, -.02), (1., -.02), (.93, .30), (.68, .44), (.27, .86), (.19, .95), (.03, 1.14))*V(r, H), 12, 1.2, bosse=etoile)


# ---------------------------------------------------------------- statues drapees
def _peau(p, G, axe, **kw):
    """Grille orientee vers l'exterieur de l'axe donne."""
    q = Piece(); q.grille(G, tuile=1.1, **kw); f = q.q[0]; n = np.cross(f[:, 2]-f[:, 0], f[:, 3]-f[:, 1]); m = f.mean(1)
    if np.einsum('ij,ij->', n, m-axe(m)) < 0: q = Piece(); q.grille(G, tuile=1.1, envers=True, **kw)
    p.plus(q)


def _corps(genre, s, fin_=2):
    """Statue de hauteur 1, face vers -y : robe a plis creux, chape ouverte devant, manches, capuchon creux. Rend (pierre, noir)."""
    G = np.random.default_rng(900+s); p, noir = Piece(), Piece(); haut = dict(tronc=.52, brisee=.86).get(genre, 2.); ligne = lambda z: .016*np.sin(3.1*z+s*1.9); fut = lambda m: np.stack([ligne(m[:, 2]), 0*m[:, 2]-.01, m[:, 2]], 1)
    def tour(a, zs, xs, ys, pli, k):
        """Section elliptique plissee : crete et creux alternent d'une colonne a l'autre."""
        Z, A = np.meshgrid(zs, a, indexing='ij'); n = len(a); e = np.where(np.arange(n) % 2, 1., -1.)*G.uniform(.55, 1.35, n); r = 1+np.asarray(pli)[:, None]*e[None]; A = A+.10*np.sin(4*Z+k+s)*np.asarray(pli)[:, None]*8
        return np.stack([np.asarray(xs)[:, None]*r*np.sin(A)+ligne(Z), -np.asarray(ys)[:, None]*r*np.cos(A), Z], -1)
    coupe = lambda z, *c: [np.asarray(z)[np.asarray(z) < haut-.02].tolist()+[haut]*(haut < 1)] and [np.r_[np.asarray(z)[np.asarray(z) < haut-.02], [haut] if haut < 1 else []]]+[np.interp(np.r_[np.asarray(z)[np.asarray(z) < haut-.02], [haut] if haut < 1 else []], z, q) for q in c]
    z, X, Y, pl = coupe([0, .03, .14, .32, .50, .60, .70, .79, .84], [.142, .130, .112, .104, .100, .096, .104, .100, .045], [.124, .114, .098, .088, .082, .078, .082, .074, .040], [.17, .16, .15, .12, .09, .06, .04, .02, 0]); nu = (10, 14, 18)[fin_]
    if fin_ < 2: k = np.r_[0, 2:len(z)] if fin_ else np.r_[0, 3:len(z)]; z, X, Y, pl = z[k], X[k], Y[k], pl[k]
    R = tour(np.arange(nu)*2*np.pi/nu, z, X, Y, pl, 0); R[0, :, 2] += .012*np.abs(np.sin(np.arange(nu)*2.3))
    if haut < 1: R[-1, :, 2] += G.uniform(-.05, .05, nu)*(1 if genre == 'tronc' else .3)+(.05*np.cos(np.arange(nu)*2*np.pi/nu-1) if genre == 'tronc' else 0)
    _peau(p, R, fut, fv=True); c = R[-1].mean(0); n = np.roll(R[-1], -1, 0); q = np.stack([np.broadcast_to(c, n.shape), R[-1], n, n], 1); p.quads(q if np.cross(q[0, 1]-q[0, 0], q[0, 2]-q[0, 0])[2] > 0 else q[:, ::-1], tuile=1.1)
    # chape : tombe des epaules, les deux bords s'ecartent devant
    z, X, Y, pl, ou = coupe([.05, .20, .40, .58, .70, .775, .815, .845], [.178, .160, .150, .150, .152, .142, .110, .064], [.128, .118, .108, .102, .098, .088, .072, .050], [.13, .12, .10, .07, .035, .01, 0, 0], [.95, .92, .85, .78, .62, .45, .30, .22]); m = (6, 10, 14)[fin_]
    if fin_ < 2: k = np.unique(np.r_[0, 2, 4:len(z)][np.r_[0, 2, 4:len(z)] < len(z)]) if fin_ else np.unique(np.r_[0, 3, 5:len(z)][np.r_[0, 3, 5:len(z)] < len(z)]); z, X, Y, pl, ou = z[k], X[k], Y[k], pl[k], ou[k]
    a = np.linspace(0, 1, m); W = np.stack([tour(o+(2*np.pi-2*o)*a, [h], [x], [y], [l], 1)[0] for h, x, y, l, o in zip(z, X, Y, pl, ou)]); e = V(.80, .72, 1); W = np.concatenate([W[:, :1]*e+V(0, .01, 0), W, W[:, -1:]*e+V(0, .01, 0)], 1); W[0, :, 2] += G.uniform(-.02, .03, m+2)
    _peau(p, W, fut)
    if genre == 'tronc': return p, noir
    # avant-bras croises sous de larges manches
    b = np.stack([np.cos(q := np.arange(6)*np.pi/3), np.sin(q)*1.25], 1)
    for sg in (-1, 1):
        if genre == 'brisee' and sg > 0: continue
        ch = V((sg*.108, -.040, .69), (sg*.104, -.075, .625), (sg*.082, -.098, .596), (sg*.050, -.112, .605), (sg*.018, -.116, .632+.012*sg))[slice(None) if fin_ else [0, 2, 4]]; p.balaye(ch+V(ligne(.62), 0, 0), b, V(.030, .034, .036, .038, .030)[slice(None) if fin_ else [0, 2, 4]], 1.1); 
        if not fin_: continue
        ch = V((sg*.074, -.100, .590), (sg*.060, -.112, .52), (sg*.050, -.106, .43)); p.balaye(ch+V(ligne(.55), 0, 0), b[::1 if fin_ > 1 else 2]*V(.8, 1.), V(.042, .034, .006), 1.1)
    if genre == 'brisee': p.tourne((ligne(.84), 0, .83), V((.062, -.02), (.050, .012), (.044, .030), (0, .036)), 7, 1.1, bosse=lambda P: P+V(0, 0, 1)*(P[..., 2:] > .02)*G.uniform(-.014, .02, 7)[None, :, None]); return p, noir
    # capuchon : anneaux le long d'un axe horizontal, bord avance, fond noir ou visage use
    k = (7, 8, 12)[fin_]; f = np.arange(k)*2*np.pi/k+np.pi/2; o = V(ligne(.92), .0, .912); T = V((.074, .012), (.060, .046), (.020, .072), (-.030, .076), (-.074, .066), (-.082, .056), (-.066, .046), (-.020, .040)); T = T[[slice(None), [0, 2, 3, 4, 5, 6, 7], slice(None)][fin_]] if fin_ else T[[0, 2, 4, 5, 7]]
    H = np.stack([np.stack([o[0]+r*.94*np.cos(f), o[1]+y-.022*np.sin(f)*(y < 0), o[2]+r*np.sin(f)*np.where(np.sin(f) > 0, 1.12, 1.30)+.10*r*(np.sin(f) > .99)], -1) for y, r in T]); H = H[:, ::-1]; n = len(H)
    q = Piece(); q.grille(H, fv=True, tuile=1.1); g_ = q.q[0]; w = np.cross(g_[:, 2]-g_[:, 0], g_[:, 3]-g_[:, 1])[k:2*k]; ok = np.einsum('ij,ij->', w, g_[k:2*k].mean(1)-o) > 0; q = q if ok else Piece().grille(H, fv=True, tuile=1.1, envers=True); p.plus(q)
    def bouche(A, c, dest): B = np.roll(A, -1, 0); t = np.stack([np.broadcast_to(c, A.shape), A, B, B], 1); dest.quads(t if np.cross(t[0, 1]-t[0, 0], t[0, 2]-t[0, 0])[1] < 0 else t[:, ::-1], tuile=1.1)
    if genre == 'usee':
        A = H[-2]; M = (H[-1]-o)*V(.86, 1, .92)+o; M[:, 1] = o[1]-.062-.010*np.cos(f); q = Piece(); q.grille(np.stack([A, M]), fv=True, tuile=1.1); g_ = q.q[0]; w = np.cross(g_[:, 2]-g_[:, 0], g_[:, 3]-g_[:, 1]); p.plus(q if w[:, 1].sum() < 0 else Piece().grille(np.stack([A, M]), fv=True, tuile=1.1, envers=True)); [bouche(M, V(o[0], o[1]-.080, o[2]-.006), p)]
    else: bouche(H[-1], H[-1].mean(0), noir)
    p.tourne((ligne(.84), 0, 0), V((.088, .800), (.078, .835), (.056, .862), (.050, .885)), 9, 1.1); return p, noir


_CORPS = {}


def statue(p, c, h, a=0., genre='creuse', s=0, fin_=1, porte=False, R=None):
    """a : angle de la face, 0 vers le sud. porte : tient une petite porte, embleme de la Dame des Seuils. p.noir recoit le creux du capuchon."""
    k = (genre, fin_, s % 5); k in _CORPS or _CORPS.__setitem__(k, _corps(genre, s % 5, fin_)); R = rot(UP, a) if R is None else R; q = Piece(); q.plus(_CORPS[k][0].copie())
    if porte and genre in ('creuse', 'usee'):
        F = lambda u, z, d: np.stack(np.broadcast_arrays(np.asarray(u, float), -.135-np.asarray(d, float), np.asarray(z, float)), -1); l, b, t = .052, .600, .690; A = np.r_[[[-l, b]], arc(-l, l, t, 1., 6), [[l, b]]]; M = V(0, (b+t)/2)
        q.quads([[F(*x, .012), F(*y, .012), F(*M, .012), F(*M, .012)] for x, y in zip(np.r_[A[1:], A[:1]], A)], tuile=.4); moulure(q, F, np.r_[A, A[:1]], V((-.010, .010), (-.010, .024), (.010, .024), (.010, -.03)), tuile=.4)
    for w, d in ((q, p), (_CORPS[k][1].copie(), getattr(p, 'noir', None))):
        if d is not None and w.q: d.plus(w.pose(np.diag([.86, .92, 1.]), (0, 0, 0), h).pose(R, c))


# ---------------------------------------------------------------- remplages, gables, garde-corps
def remplage(p, P, u0, u1, bas, zn, w=.24, dep=.4, d=-.55, traverses=(), genre=0, casse=0.):
    """Deux lancettes sous un soufflet ou un oculus, meneau et traverses."""
    l = u1-u0; m = (u0+u1)/2; zs = zn-.1*l; B, F = barre(w, dep, d), filet(w*.85, dep*.8, d-.04); h0 = bas+(zs-bas)*casse
    moulure(p, P, fin([(m, bas), (m, h0 if casse else zs+.02)]), B)
    if casse: return
    for a, b in ((u0, m), (m, u1)):
        moulure(p, P, arc(a, b, zs, 1., 8), F)
        for t in traverses:
            moulure(p, P, arc(a, b, t-.55*l/2, .8, 6), filet(w*.7, dep*.7, d-.05))
    for t in traverses:
        moulure(p, P, [(u0, t+.12), (u1, t+.12)], B)
    if genre: b = zs+.36*l; H = zn+.866*l-b; t = np.linspace(0, 1, 9); [moulure(p, P, np.c_[m+e*.21*l*np.sin(np.pi*t)**1.15, b+H*t], F) for e in (-1, 1)]; moulure(p, P, [(m, zs), (m, b+.05)], B)
    else: c = zn+.40*l; moulure(p, P, cercle(m, c, .215*l, 12), F, True); [moulure(p, P, cercle(m+.11*l*np.sin(a), c+.11*l*np.cos(a), .10*l, 6), filet(w*.5, dep*.5, d-.08), True) for a in (0, 2.09, 4.19)]


CADRE = V((0, -.6), (0, -.1), (.10, .04), (.24, .08), (.34, -.06), (.44, -.08), (.52, .10), (.66, .18), (.78, .10), (.82, -.05))


def baie(p, P, b, w=.24, traverses=(), genre=0, casse=0., cadre=1., ouvert=True, pres=False):
    u0, u1, bas, zn = b; moulure(p, P, arche(u0, u1, zn, bas, 10 if pres else 8 if ouvert else 6, 2.4 if pres else 5.), (CADRE if pres else CADRE[[0, 2, 3, 4, 7, 9]])*cadre if ouvert else CADRE[[0, 3, 4, 7, 9]]*cadre); moulure(p, P, [(u0-.8, bas-.35), (u1+.8, bas-.35)], V((-.12, -.05), (-.1, .22), (.1, .28), (.42, -.45)))
    if ouvert: remplage(p, P, u0, u1, bas, zn, w, traverses=traverses, genre=genre, casse=casse)


def gable(p, P, u, h, l, H, d=.3, pres=False, trou=True, ep=.45, w=.42, pas=.95, casse=False):
    """Gable ajoure a rampants concaves, crochets et fleuron. casse : pointe tombee."""
    t = np.linspace(0, 1, 7 if pres else 5 if l > 3 else 4); c = np.c_[l/2*(1-t)*(1-.16*np.sin(np.pi*t)), h+H*t]
    if casse: c = c[:-2]
    pr = V((-w*.5, d-ep), (-w*.5, d-ep*.35), (-w*.25, d-.05), (0, d), (w*.15, d-.1), (w*.32, d-.02), (w*.55, d+.08), (w*.62, d-ep))
    G, D = np.c_[u-c[:, 0], c[:, 1]], np.c_[u+c[:, 0], c[:, 1]][::-1]
    if casse: moulure(p, P, G, pr); moulure(p, P, D, pr)
    else: moulure(p, P, np.r_[G, D[1:]], pr)
    for c_, sg in ((G, -1), (D[::-1], 1)):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c_, axis=0), axis=1))]; n = max(2, int(s[-1]/pas)); f = lambda t: P(np.interp(t, s, c_[:, 0]), np.interp(t, s, c_[:, 1]), d-.1); o = P(sg*1., 0., 0.)-P(0., 0., 0.)
        for k in range(n):
            t = s[-1]*(k+.5)/n; e = f(t+.05)-f(t-.05); e /= np.linalg.norm(e)
            if g.random() > .12: crochet(p, f(t), o-e*(o@e), e, .42*w+.14, pres)
    if not casse and (pres or w > .35): fleuron(p, P(u, h+H+.1, d-.15), .5*w+.1, pres)
    elif not casse: q = P(u, h+H-.1, d-.1); p.tourne(q, V((.5, 0), (.9, .9), (.3, 1.3), (0, 2.6))*w*.8, 4, 1.)
    if trou:
        r = .20*l; c0 = h+.33*H; moulure(p, P, cercle(u, c0, r, 18 if pres else 10), barre(.22*w+.08, ep*.7, d-.06), True); n = 5 if pres else 3; e = .56 if pres else .5
        for k in range(n): a = k*2*np.pi/n; moulure(p, P, cercle(u+e*r*np.sin(a), c0+e*r*np.cos(a), (.93-e)*r, 9 if pres else 6), filet(.12*w+.05, ep*.5, d-.1), True)
        q = np.linspace(0, 1, 6 if pres else 5); [moulure(p, P, np.c_[u+sg*.16*l*np.sin(np.pi*q)*(1-q*.6), c0+r+q*(H*.52-r*.6)], filet(.2*w+.05, ep*.5, d-.08)) for sg in (-1, 1)]


def garde(p, P, u0, u1, h, H=1.5, pas=1.25, d=.3, manque=.08):
    """Garde-corps ajoure de mouchettes couchees ; des panneaux manquent."""
    n = max(1, int((u1-u0)/pas)); X = np.linspace(u0, u1, n+1); ok = g.random(n) > manque; q = np.linspace(0, 1, 4)
    moulure(p, P, X[:, None]*V(1, 0)+V(0, h), V((-.12, d-.35), (-.1, d+.06), (.12, d+.02), (.16, d-.35)))
    for a, b, o in zip(X[:-1], X[1:], ok):
        if not o: continue
        l = b-a; moulure(p, P, [(a, h+H), (b, h+H)], V((-.1, d-.3), (-.1, d), (.0, d+.08), (.12, d+.02), (.16, d-.3)))
        for e in (-1, 1): moulure(p, P, np.c_[a+l*q, h+.1+(H-.2)*(q+.3*e*np.sin(np.pi*q))], filet(.13, .2, d-.04))
        moulure(p, P, [(a, h), (a, h+H)], filet(.18, .28, d))


def arcature(p, P, u0, u1, n, bas, zn, w=.2, dep=.28, d=.26, pas=2.6, na=6, tete=True):
    """Arcs aveugles accoles, un sous-arc trefle dans chacun."""
    X = np.linspace(u0, u1, n+1)
    for a, b in zip(X[:-1], X[1:]):
        A = arche(a, b, zn, bas, na, pas); moulure(p, P, A if b == X[-1] else A[:int(np.argmax(A[:, 0] >= b-1e-6))+1], filet(w, dep, d)); l = b-a
        if tete: c = zn+.24*l; moulure(p, P, cercle((a+b)/2, c, .2*l, 7), filet(w*.55, dep*.7, d-.06), True)


def cordon(p, P, u0, u1, h, e=1., pas=3., pr=V((-.32, -.05), (-.30, .07), (-.21, .09), (-.15, .20), (-.07, .23), (-.02, .17), (.03, .31), (.12, .36), (.17, .30), (.42, -.05))):
    n = max(1, int((u1-u0)/pas)); moulure(p, P, np.c_[np.linspace(u0, u1, n+1), np.full(n+1, h)], pr*e)


def gargouille(p, c, d, l=2.4, s=0):
    """Bete tendue hors du mur : echine arquee, cou bas, gueule ouverte, ailes serrees."""
    d = V(*d, 0.)/np.linalg.norm(d); cote = np.cross(UP, d); c = np.asarray(c, float); t = np.linspace(0, 1, 6); z = .16*np.sin(np.pi*t*.9)-.24*t**2.2; ch = c+d*(l*t)[:, None]+UP*(l*z)[:, None]
    a = np.arange(6)*2*np.pi/6; b = np.stack([np.cos(a), 1.15*np.sin(a)], 1)*l*.12; p.balaye(ch, b, V(1.5, 1.4, 1.05, .8, .95, .8)*(1+.05*np.sin(s+t*9)), 1.1)
    e = ch[-1]
    for up, k in ((.12, 1.), (-.2, .8)): u = d*1.+UP*up; u /= np.linalg.norm(u); q = np.linspace(0, 1, 3)[:, None]; p.balaye(e-d*.06*l+u*(q*l*.27*k)+UP*(up*.14*l), b[::2]*.72, V(1, 1., .3), 1.1)
    for sg in (-1, 1):
        p.balaye(e-d*l*.02+cote*sg*l*.07+UP*l*.06+(UP*.9-d*.5+cote*sg*.35)*(np.linspace(0, 1, 3)[:, None]*l*.17), b[::2]*.3, V(1, .7, .1), 1.1, False)
        A = c+d*l*.30+UP*l*.16+cote*sg*l*.13; W = np.stack([A-d*l*.12, A+d*l*.22, A+d*l*.10+UP*l*.40+cote*sg*l*.20, A-d*l*.22+UP*l*.52+cote*sg*l*.12]); n = cote*sg*.05*l; p.quads([W+n, (W-n)[::-1]] if sg > 0 else [(W+n)[::-1], W-n], tuile=1.1)
        r = c+d*l*.18+cote*sg*l*.14-UP*l*.08; p.balaye(r+(d*1.-UP*.75)*(np.linspace(0, 1, 3)[:, None]*l*.26), b[::2]*.5, V(1.2, .9, .7), 1.1)


LETTRES = dict(Q=[[(.75, .2), (.5, 0), (.25, .2), (.2, .75), (.5, 1), (.8, .75), (.75, .2)], [(.5, .3), (.95, -.18)]], U=[[(.18, 1), (.2, .2), (.42, 0), (.75, .2)], [(.78, 1), (.78, 0)]], E=[[(.75, 1), (.35, .92), (.22, .5), (.35, .08), (.78, .02)], [(.24, .52), (.66, .52)]], N=[[(.2, 0), (.2, 1)], [(.2, .95), (.78, .05)], [(.78, 0), (.78, 1)]],
               L=[[(.25, 1), (.25, .05), (.8, .02)]], S=[[(.78, .88), (.45, 1), (.22, .78), (.75, .3), (.5, 0), (.18, .12)]], T=[[(.1, .96), (.9, .96)], [(.5, .96), (.48, 0)]], A=[[(.12, 0), (.5, 1), (.88, 0)], [(.27, .36), (.73, .36)]], I=[[(.5, 1), (.5, 0)]])


def inscription(p, P, texte, u0, u1, h, H, d):
    """Plaque de laiton et lettres en relief, meme priere que la litanie des murs."""
    U = np.linspace(u0, u1, 9); q = P(np.repeat(U[:, None], 2, 1), np.repeat(V(h, h+H)[None], 9, 0), d+0.); p.grille(q, tuile=1.3); l = (u1-u0-.3)/len(texte)
    for e, s in ((h, 1), (h+H, -1)): moulure(p, P, [(u0, e), (u1, e)], V((-.09, d-.1), (-.07, d+.06), (.07, d+.06), (.09, d-.02)))
    for k, c in enumerate(texte):
        for t in LETTRES.get(c, []): X = np.array(t)*V(l*.86, H*.60)+V(u0+.15+l*k+l*.07, h+H*.2)+g.normal(0, .006, 2); moulure(p, P, X, V((-.045, d-.01), (-.032, d+.085), (.032, d+.085), (.045, d-.01)))


# ---------------------------------------------------------------- feu
ECLAT = .55                                           # les nappes s'ajoutent : quatre a six se superposent dans une baie


def ruban(L, base, haut, penche, l0, l1, lit, nom='Cath_feu', n=4, axe=0):
    """Nappe de flammes aux bords decoupes, uv et couleurs de ville.ruban. axe 1 : panneau tourne vers l'est."""
    t = np.linspace(0, 1, n+1); gr = g.random(); s = np.linspace(-1, 1, 5); l = (l0+(l1-l0)*t**.75)*(1+.22*np.sin(7*t+gr*20)*t); x = penche*t**1.5+l0*.22*np.sin(5*t+gr*9)*t; z = SOL+base[2]+haut*t
    P = np.stack([np.stack([x+l*u, 0*t, z+haut*.08*np.cos(2.2*u+gr*8)*t], -1) for u in s]); P = P[..., [1, 0, 2]] if axe else P; P = P+V(base[0], base[1], 0)
    L(nom, 'brasier').grille(P, np.stack([np.stack([0*t+u, t], -1) for u in s]), np.broadcast_to([lit*ECLAT, gr, 1.], P.shape))


def brasier(L, x0, x1, y, h, H, lit, l=2.6, rangs=2, dy=2.2, nom='Cath_feu', vent=.22):
    """Rangs de nappes decales en profondeur."""
    n = max(1, int(np.ceil((x1-x0)/(l*1.15))))
    for r in range(rangs):
        for k in range(n): e = H*g.uniform(.75, 1.15)*(1+.12*r); ruban(L, (x0+(k+.5+.5*(r % 2)*(n > 1))*(x1-x0)/n+g.normal(0, .2), y+r*dy+g.uniform(-.3, .3), h+g.uniform(-.4, .4)), e, e*vent*g.uniform(.4, 1.2), l*g.uniform(.9, 1.3), l*g.uniform(.7, 1.1), lit*g.uniform(.8, 1.15), nom)


# ---------------------------------------------------------------- portails
def voussures(p, P, li, lo, prof, zn, rangs, n=16):
    """Rangs de tores et de gorges qui s'evasent du passage vers le parvis."""
    E = lo-li; de, dd = E/rangs, prof/rangs; pr = [(0., -prof)]
    for i in range(rangs):
        r = .30*min(1.6*de, dd)*(1.25 if i % 2 else .9); c = V(i*de+r*.95, -prof+dd*(i+.45)); a = np.radians(np.linspace(262, 8, 7)); pr += [tuple(c+r*V(np.cos(q), np.sin(q))) for q in a]
        pr += [(i*de+de*.90, -prof+dd*(i+.62)), (i*de+de*.98, -prof+dd*(i+.86))]
    pr = V(*pr, (E, -.02), (E+.06, .06), (E+.2, .16), (E+.34, .12), (E+.38, -.1)); A = arc(-li, li, zn, 1., n); return moulure(p, P, A, np.maximum.accumulate(pr*V(1, 0))+pr*V(0, 1), tuile=1.4)


def portail(L, x, ym, li, lo, prof, zn, st, hs, soc, rangs, central):
    """li, lo : demi-largeurs au fond et au nu ; st statues par ebrasement."""
    p, o, S = L('Cath_portails', 'pierre'), L('Cath_portails_ornements', 'pierre claire'), L('Cath_statues', 'pierre claire'); P = plan(x, ym); voussures(o, P, li, lo, prof, zn, rangs, 20 if central else 12)
    lg = np.hypot(lo-li, prof); T = V(lo-li, -prof)/lg
    for sg in (-1, 1):
        J = plan(x+li, ym+prof, T) if sg > 0 else plan(x-li, ym+prof, V(T[0], -T[1])); w = (lambda u: u) if sg > 0 else (lambda u: -u); a, b = sorted((w(-.1), w(lg)))
        F = lambda u, h, d, J=J: J(u, h, np.asarray(d, float)-.42); paroi(p, F, a, b, -.5, zn, ep=.2, pas=1.); assises(p, F, a, b, -.1, zn-.3, .42, .8, s=int(x*3+sg*5+90), jeu=.03, tuile=1.4)
        cordon(o, J, a, b, zn-.14, .8, pas=1., pr=V((-.36, -.5), (-.24, -.2), (-.1, .0), (.02, .1), (.16, .1), (.2, -.5))); cordon(o, J, *sorted((w(.14), w(lg))), .12, 1., pas=1., pr=V((-.3, .12), (.05, .12), (.13, .02), (.2, -.1), (.24, -.5)))
        for k in range(st):
            u = w(lg*(k+.82)/(st+.32)); c = J(u, 0., -.13); s = int(abs(x))+k*3+(sg > 0)*7; r = .27 if central else .24
            o.tourne(c, [(r*1.12, -.3), (r*1.12, .16), (r*.98, .24), (r*.94, soc*.45), (r*.94, soc-.32), (r*1.0, soc-.26), (r*.92, soc-.2), (r*1.12, soc-.08), (r*1.12, soc), (0, soc)], 8, 1.2)
            genre = 'brisee' if (k+(sg > 0)*2+int(abs(x))) % 5 == 1 else 'usee' if k % 2 else 'creuse'; n = J(0., 0., 1.)-J(0., 0., 0.); statue(S, c+V(0, 0, soc-.01), hs*g.uniform(.96, 1.04), np.arctan2(n[0], -n[1])*.75, genre, s, 2 if central else 1, k % 2 == 0)
            dais(o, J(u, soc+hs+.06, -.12), r*1.12, zn-soc-hs-.22); u2 = w(lg*(k+.32)/(st+.32)); q = J(u2, 0., -.24); colonnette(o, q[0], q[1], .1, zn-.3, .075, 6)
    # figures assises dans une gorge de l'arc
    A = arc(-li-.34*(lo-li), li+.34*(lo-li), zn, 1., 40); T2 = np.gradient(A, axis=0); T2 /= np.linalg.norm(T2, axis=1, keepdims=True)
    for k in (range(3, 38, 5) if central else range(5, 36, 6)):
        if abs(k-20) < 3 or k in (28, 11): continue
        t = T2[k]*(1 if k < 20 else -1); up = V(t[0], 0, t[1]); f = V(-A[k, 0]*.35, -1, 0); f -= up*(f@up); f /= np.linalg.norm(f); R = np.stack([np.cross(-f, up)*1., -f, up], 1); statue(S, P(A[k, 0], A[k, 1], -prof*.42)-up*.35, .82 if central else .6, genre='creuse', s=k, fin_=0, R=R)


def portails(L):
    L('Cath_statues', 'pierre claire').noir = L('Cath_fonds', 'charbon'); p, o, S, b, f = L('Cath_portails', 'pierre'), L('Cath_portails_ornements', 'pierre claire'), L('Cath_statues', 'pierre claire'), L('Cath_portes', 'bois brule'), L('Cath_fer', 'fer rouille')
    # massif du portail central, nu a y = 212
    P0 = plan(0, 212.); li, lo, zn = 1.62, 2.72, 4.7; portail(L, 0, 212., li, lo, 3., zn, 4, 2.3, 1.35, 5, True)
    a = lo-li; r = 2*li+a; tete = lambda c, l0, r0, z0, n=20: np.stack([c+np.sign(q := np.linspace(-1, 1, n+1))*(r0*np.cos(a := (1-np.abs(q))*np.arccos(l0/r0))-l0)*1., z0+r0*np.sin(a)], 1)
    paroi(p, P0, -3.8, 3.8, -.6, 11., [(-lo, lo, -.6, zn)], .6, tetes=[tete(0, li, r, zn)], pas=1.2); assises(p, P0, -3.75, 3.75, 0, 9., .52, .95, lambda u, h: (np.hypot(np.abs(u)+li, np.maximum(h-zn, 0)) > r+.42) | (h > 9.), jeu=.04, s=17, tuile=1.5); inscription(L('Cath_inscription', 'laiton vieux'), P0, 'QUE NUL NE SE TAISE', -3.7, 3.7, 9.55, .85, .22)
    cordon(o, P0, -3.8, 3.8, 9.3, .9); cordon(o, P0, -3.8, 3.8, 10.65, .9)
    for sg in (-1, 1): paroi(p, plan(sg*3.8, 212., (0, sg)) if sg > 0 else plan(-3.8, 215., (0, -1)), 0, 3, 9.2, 11., ep=.2)
    p.quads(P0(V(-3.8, 3.8, 3.8, -3.8), V(11., 11., 11.9, 11.9), V(0., 0, -3, -3))[None], tuile=TUILE)
    gable(o, P0, 0, 11., 7.2, 7.4, .12, True, True, .55, .5, .62); D = L('Cath_inscription', 'laiton vieux'); embleme(D, plan(0, 212.35), 0, 12.65, .62, .95)
    redents(o, plan(0, 214.9), li, zn, 5)
    for sg in (-1, 1): assises(p, plan(sg*li, 215.85, (0, -sg)), -.74, .74, 0, 4.7, .42, .8, s=88+sg, jeu=.03, tuile=1.4)
    # portails lateraux
    for x in (-7.6, 7.6):
        P1 = plan(x, 213.); l0, l1, z1 = 1.12, 1.74, 3.5; portail(L, x, 213., l0, l1, 2., z1, 2, 1.75, .95, 3, False); r = l0+l1; paroi(p, P1, -2.15, 2.15, -.6, 8., [(-l1, l1, -.6, z1)], .5, tetes=[tete(0, l0, r, z1, 14)], pas=1.2)
        assises(p, P1, -2.1, 2.1, 0, 7.4, .5, .85, lambda u, h: np.hypot(np.abs(u)+l0, np.maximum(h-z1, 0)) > r+.42, jeu=.04, s=19+int(x), tuile=1.5); p.quads(P1(V(-2.15, 2.15, 2.15, -2.15), V(8., 8., 8.6, 8.6), V(0., 0, -2, -2))[None], tuile=TUILE); cordon(o, P1, -2.15, 2.15, 7.75, .8); gable(o, P1, 0, 6.3, 4.1, 6.4, .34, True, True, .4, .36, .6, casse=x > 0)
        Q = plan(x, 215.05); remplage(o, Q, -l0, l0, 3.5, 3.72, .13, .25, 0., genre=0); moulure(o, Q, [(-l0, 3.4), (l0, 3.4)], V((-.2, -.3), (-.18, .12), (.0, .16), (.16, .06), (.18, -.3)))
        vantail(b, f, plan(x, 215.35), -l0, l0, 3.25, .45 if x > 0 else .15, 15+int(x))
    # vantaux du portail central, rabattus contre le passage
    vantail(b, f, plan(-1.66, 218.1, (0, -1)), 0, 1.45, 5.2, .5, 21); vantail(b, f, plan(1.66, 216.65, (0, 1)), 0, 1.45, 3.4, .8, 22)
    # piles entre les portails
    for sg in (-1, 1):
        x = sg*4.68; niv = [(-.6, -.28), (.25, -.28), (.45, -.12), (1.2, -.12), (1.45, 0), *ressaut(7.4, 0, .12), *ressaut(13.2, .12, .24), (18.4, .24)]; pile(p, x, 213.1, 1.75, 3.6, niv, .34); pinacle(o, x, 212.7, 18.3, 1.15, 6.0, 7, casse=1. if sg > 0 else .55)
        Q = plan(x, 211.3+.12); gable(o, plan(x, 211.45), 0, 6.1, 1.5, 2.2, .2, True, False, .3, .2, .5); arcature(o, Q, -.5, .5, 1, 8.3, 11.6, .14, .2, .12); arcature(o, plan(x, 211.6), -.45, .45, 1, 14.3, 17., .14, .2, .1)
        dais(o, plan(x, 211.3)(0., 5.2, .28), .36, 1.); c = plan(x, 211.3)(0., 0, .22); o.tourne(c+V(0, 0, 1.9), [(.04, 0), (.2, .25), (.36, .5), (.36, .62), (0, .62)], 8, 1.2); statue(S, c+V(0, 0, 2.5), 2.5, 0, 'creuse' if sg < 0 else 'brisee', 3+sg, 2, sg < 0); parement(p, x, 213.1, 1.75, 3.6, 1.5, 7., .5, .9, 'seo', 60+sg)
        gargouille(o, (x, 211.6, SOL+13.6), (sg*.25, -1), 1.9, sg)
    L('Cath_dalles', 'pave').grille(np.stack(np.meshgrid(np.linspace(-11.4, 11.4, 13), np.linspace(212., 262., 27), [SOL], indexing='ij'), -1)[:, :, 0]*1., tuile=2.4)


def redents(p, P, l, zn, n):
    """Festons suspendus a l'arc du passage, en partie tombes."""
    A = arc(-l, l, zn, 1., 2*n)
    for k, (a, b) in enumerate(zip(A[:-1], A[1:])):
        if k in (3, 8): continue
        t = (b-a); N = V(t[1], -t[0]); q = np.linspace(-.04, 1.04, 7)[:, None]; moulure(p, P, a+t*q+N*(.36*np.sin(np.pi*np.clip(q, 0, 1))**.8-.03), filet(.13, .26, .05)); crochet(p, P(*(a+t*.5+N*.36), -.08), P(*N, 0.)-P(0., 0., 0.), P(*t, 0.)-P(0., 0., 0.), .13, True)


def embleme(p, P, u, h, l, H):
    """La porte entrouverte."""
    zn = h+H-.75*l; A = np.r_[[[u-l/2, h]], arc(u-l/2, u+l/2, zn, 1., 8), [[u+l/2, h]]]; moulure(p, P, A, V((0, -.1), (0, .1), (.16*l, .14), (.2*l, -.1))); m = V(u, h+H*.4)
    C = A[A[:, 0] <= u+1e-6]; q = np.r_[C, [[u, h]]]; k = V(u-l*.2, h+H*.4); p.quads([[P(*x, .02), P(*k, .02), P(*k, .02), P(*y, .02)] for x, y in zip(q[:-1], q[1:])], tuile=1.)
    C = A[A[:, 0] >= u-1e-6]; X = np.where(C[:, 0] > u, u+(C[:, 0]-u)*.45, u); D = .02+(C[:, 0]-u)*0; p.quads([[P(u+l/2-(a[0]-u)*.5, a[1], .30*l*(a[0]-u)/l*2), P(u+l/2-(b[0]-u)*.5, b[1], .30*l*(b[0]-u)/l*2), P(u+l/2-(b[0]-u)*.5, h, .30*l*(b[0]-u)/l*2), P(u+l/2-(a[0]-u)*.5, h, .30*l*(a[0]-u)/l*2)] for a, b in zip(C[:-1], C[1:])], tuile=1.)
    moulure(p, P, [(u-l*.75, h-.04), (u+l*.75, h-.04)], V((-.1, -.1), (-.1, .16), (.04, .16), (.04, -.1)))


def vantail(b, f, P, u0, u1, H, casse, s):
    """Planches debout mangees par le feu en tete, pentures de fer."""
    G = np.random.default_rng(s); n = max(4, int(round((u1-u0)/.27))); X = np.linspace(u0, u1, n+1)
    for k, (x, y) in enumerate(zip(X[:-1], X[1:])):
        if G.random() < casse*.22: continue
        h = H*(1-casse*max(0, .25+.75*bruit(V((k*.55, s, 0)), 1., s)[0])); m = max(3, int(h/.6)); z = np.linspace(-.02, h, m+1); r = y-x-.02-G.uniform(0, .03); w = np.ones(m+1); w[-1] = .45; pr = V((-.5*r, -.05), (-.5*r, .03), (-.38*r, .05), (.38*r, .05), (.5*r, .03), (.5*r, -.05))
        ch = np.c_[np.full(m+1, -(x+y)/2), z]; ch[:, 0] += .012*bruit(np.c_[z*1.3, 0*z+k, 0*z+s], 1.); c = np.c_[-ch[:, 0], ch[:, 1]]; X_ = c[:, :1]+pr[None, ::-1, 0]*w[:, None]; Z = np.repeat(c[:, 1:], 6, 1); Z[-1] += G.uniform(-.1, .1, 6); D = np.repeat(pr[None, ::-1, 1], m+1, 0); U = np.stack(np.broadcast_arrays(np.arange(6)[None]*.06+k*.37, z[:, None]/1.5), -1)
        b.grille(P(X_, Z, D), U); b.grille(P(X_[:, [0, -1]], Z[:, [0, -1]], D[:, [0, -1]]), U[:, [0, -1]], envers=True)
    for h in (.45, H*.5): moulure(f, P, np.c_[np.linspace(u0, u1, 5), np.full(5, h)], V((-.05, .03), (-.045, .075), (.045, .075), (.05, .03)))


# ---------------------------------------------------------------- corps central
def corps(L):
    p, o, S = L('Cath_corps', 'pierre'), L('Cath_corps_ornements', 'pierre claire'), L('Cath_statues', 'pierre claire'); P = plan(0, YF)
    gal = [(k*3.-.78, k*3.+.78, 19.4, 22.9) for k in range(-3, 4)]; bas = [(-1.62, 1.62, -.6, 4.7), (-7.6-1.12, -7.6+1.12, -.6, 3.5), (7.6-1.12, 7.6+1.12, -.6, 3.5), (-1.7, 1.7, 12.6, 14.6)]
    paroi(p, P, -10.7, 10.7, -.6, 28.2, bas+gal, 1.6, pas=2.9); assises(p, P, -10.6, 10.6, 8.2, 27.6, .8, 1.75, libre(bas+gal, .5, .62, 3), jeu=.06, s=31, tuile=1.9); remplage(o, P, -1.7, 1.7, 12.6, 14.6, .2)
    # galerie des saints, chacun devant une baie en feu
    for k, b in zip(range(-3, 4), gal):
        u = k*3.; moulure(o, P, arche(b[0], b[1], b[3], b[2], 8, 4.), CADRE[[0, 2, 3, 4, 7, 9]]*.55); gable(o, P, u, 23.3, 2.5, 2.5, .5, False, False, .3, .26, .6)
        moulure(o, P, accolade(u, 22.9, 2.3, 2.2), V((-.12, .1), (-.1, .42), (.1, .42), (.12, .1)))
        if k == 0: embleme(L('Cath_inscription', 'laiton vieux'), plan(0, YF-.55), 0, 19.75, 1.5, 3.1); continue
        c = P(u, 19.05, .85); o.tourne(c-V(0, 0, .75), [(.05, 0), (.3, .3), (.55, .55), (.62, .62), (.62, .78), (0, .78)], 8, 1.4)
        if k != 2: statue(S, c, 3.35*g.uniform(.97, 1.04), g.normal(0, .12), {-3: 'usee', -1: 'brisee', 1: 'creuse', -2: 'creuse', 3: 'creuse'}[k], k+4, 1, k in (-2, 3))
        else: statue(S, c, 3.3, .1, 'tronc', 2)
    for k in range(-4, 4): x = k*3.+1.5; colonnette(o, x, YF-.42, 19.1, 23.3, .15, 7); pinacle(o, x, YF-.4, 23.3, .52, 3.2, 4, loin=True)
    cordon(o, P, -10.4, 10.4, 18.6, 1.7); cordon(o, P, -10.4, 10.4, 26.7, 1.5); garde(o, P, -10., 10., 27., 1.5, 1.25, .45, .15)
    rosace(L, P)
    # claire-voie au-dessus de la rose
    cv = [(x-.62, x+.62, 50.9, 53.) for x in np.arange(-8.4, 8.5, 2.1)]; paroi(p, P, -10.7, 10.7, 49.6, 56., cv, 1.6); [moulure(o, P, arche(a, b, z, c, 8, 4.), CADRE[[0, 3, 4, 7, 9]]*.5) for a, b, c, z in cv]; [colonnette(o, x, YF-.3, 50.2, 53.4, .13, 5) for x in np.arange(-9.45, 9.5, 2.1)]
    cordon(o, P, -10.6, 10.6, 50.0, 1.4); cordon(o, P, -10.6, 10.6, 55.6, 1.8); garde(o, P, -10.4, 10.4, 56., 1.5, 1.3, .55, .45); pignon(L)


def rosace(L, P):
    """Rose de seize metres : douze soufflets tournoyants, deux creves par le feu."""
    p, o = L('Cath_corps', 'pierre'), L('Cath_corps_ornements', 'pierre claire'); c = V(0, HROSE); u1, h0, h1 = 10.7, 28.2, 49.6
    a = np.unique(np.r_[np.linspace(-np.pi, np.pi, 65), [np.arctan2(y-HROSE, x) for x in (-u1, u1) for y in (h0, h1)]]); d = np.stack([np.cos(a), np.sin(a)], 1); m = np.minimum(u1/np.maximum(np.abs(d[:, 0]), 1e-6), np.where(d[:, 1] > 0, h1-HROSE, HROSE-h0)/np.maximum(np.abs(d[:, 1]), 1e-6))
    R = ROSE+.1+(m-ROSE-.1)[:, None]*np.linspace(0, 1, 4)[None]; U, H = d[:, :1]*R, HROSE+d[:, 1:]*R; p.grille(P(U, H, 0*U), np.stack([U, H], -1)/TUILE, envers=True)
    k = np.linspace(0, 1.7, 3)[None]; p.grille(P(d[:, :1]*(ROSE+.1)+0*k, HROSE+d[:, 1:]*(ROSE+.1)+0*k, -np.repeat(k, len(a), 0)), np.stack(np.broadcast_arrays(k, a[:, None]*ROSE), -1)/TUILE)
    moulure(o, P, cercle(*c, ROSE-.55, 52), V((0, -1.1), (0, -.55), (.12, -.38), (.28, -.42), (.36, -.6), (.48, -.55), (.56, -.2), (.7, -.02), (.86, -.08), (.95, -.25), (1.05, -.2), (1.15, .12), (1.32, .3), (1.55, .34), (1.72, .2), (1.78, -.04)), True)
    # arc de decharge et ses crochets
    A = np.stack([9.75*np.cos(q := np.linspace(np.pi*1.02, -np.pi*.02, 37)), HROSE+9.75*np.sin(q)+.9*np.exp(-((q-np.pi/2)/.16)**2)], 1); moulure(o, P, A, V((-.25, .0), (-.2, .3), (.0, .42), (.2, .3), (.3, .5), (.42, .5), (.5, .0)))
    for a_, b_ in zip(A[2:-3:2], A[3:-2:2]): n = V(a_[0], a_[1]-HROSE); crochet(o, P(*(a_*1.0+n/np.linalg.norm(n)*.4), .35), P(*n, 0.)-P(0., 0., 0.), P(*(b_-a_), 0.)-P(0., 0., 0.), .5)
    # ecoincons : quatre oculi aveugles
    for x in (-8.7, 8.7):
        for h in (30.6, 47.0): moulure(o, P, cercle(x, h, 1.45, 14), filet(.35, .3, .28), True); [moulure(o, P, cercle(x+.75*np.cos(q), h+.75*np.sin(q), .52, 8), filet(.18, .2, .18), True) for q in np.arange(4)*np.pi/2+.5]
    # remplage
    K = 12; pas = 2*np.pi/K; tw = lambda r: .42*((np.asarray(r)-1.5)/5.8)**1.4; pol = lambda r, a: np.stack([r*np.sin(a+tw(r)), HROSE+r*np.cos(a+tw(r))], -1); B1, B2, B3 = barre(.42, .7, -.55), barre(.30, .55, -.62), filet(.2, .35, -.7); creves = {2, 3, 8}
    moulure(o, P, cercle(*c, 1.55, 20), B1, True); [moulure(o, P, cercle(.72*np.sin(q), HROSE+.72*np.cos(q), .46, 10), B3, True) for q in np.arange(6)*np.pi/3]
    for k in range(K):
        a0 = k*pas; r = np.linspace(1.6, 4.5, 8); q = np.linspace(0, 1, 10); bord = a0-pas/2
        if k in creves and k-1 in creves: moulure(o, P, pol(np.linspace(1.6, g.uniform(2.2, 2.8), 4), bord), B1)
        else: moulure(o, P, pol(r, bord), B1)
        for sg in (-1, 1):
            rr = 4.4+(7.05-4.4)*q; aa = a0+sg*pas/2*(1-q**1.5)*(1+.35*np.sin(np.pi*q)*(1-q)); C = pol(rr, aa)
            if k in creves: C = C[-g.integers(3, 6):]
            moulure(o, P, C, filet(.34, .6, -.6))
        moulure(o, P, pol(V(6.95, 7.6), V(a0, a0)), B2)
        if k in creves: continue
        [moulure(o, P, pol(V(5.0+.52*np.cos(q)), V(a0+.52*np.sin(q)/5.))[0]+cercle(0, 0, .5, 7), filet(.13, .25, -.75), True) for q in (0, 2.09, 4.19)]
        moulure(o, P, pol(3.0+.95*np.sin(np.pi*q)**.8, a0+pas/2*np.linspace(-1, 1, 10)), B3); m = pol(V(4.95), V(a0))[0]; moulure(o, P, cercle(*m, 1.12, 14), B3, True); moulure(o, P, cercle(*pol(V(6.72), V(a0+pas/2))[0], .60, 10), B3, True)


def pignon(L):
    """Deux pans de pignon restes debout de part et d'autre du feu."""
    p, o = L('Cath_corps', 'pierre'), L('Cath_corps_ornements', 'pierre claire'); P = plan(0, YF-.1); pente = 1.72
    for sg, hh in ((-1, 65.6), (1, 72.6)):
        h = np.arange(56., hh+.01, .75); ext = 11.-(h-56)/pente; k = (h-56)/(hh-56); inn = np.minimum(ext-.25*(1-k)-.05, 8.6-(8.6-ext[-1])*k**1.25+(1.-.6*k)*bruit(np.c_[h*.8, 0*h+sg*5, 0*h], 1., 7)*1.5*(k > 0)); t = np.linspace(0, 1, 4)[None]; U = sg*(inn[:, None]+(ext-inn)[:, None]*t); H = np.repeat(h[:, None], 4, 1); uv = np.stack([U, H], -1)/TUILE
        for d, e in ((0., sg > 0), (-1.5, sg < 0)): p.grille(P(U, H, d), uv, envers=e)
        D = np.repeat(V(0, -.75, -1.5)[None], len(h), 0); p.grille(P(sg*np.repeat(inn[:, None], 3, 1), H[:, :3], D), np.stack([D, H[:, :3]], -1)/TUILE, envers=sg < 0); p.grille(P(sg*np.repeat(ext[:, None], 3, 1), H[:, :3], D), np.stack([D, H[:, :3]], -1)/TUILE, envers=sg > 0)
        assises(p, P, *sorted((sg*2., sg*11.)), 56.1, hh, .75, 1.3, lambda u, z, sg=sg, h=h, inn=inn, ext=ext: (np.abs(u) > np.interp(z, h, inn)+.1) & (np.abs(u) < np.interp(z, h, ext)-.1) & (z < h[-1]), jeu=.09, s=50+sg, tuile=1.9)
        R = np.c_[sg*ext, h][::1 if sg < 0 else -1]; moulure(o, P, R[::2] if len(R) % 2 else R, V((-.5, -.2), (-.45, .2), (-.1, .3), (.1, .18), (.35, .42), (.6, .42), (.7, -1.6))); Q = P(sg*(ext+.55), h, -.4); crochets(o, Q[0], Q[-1], V(sg, 0, .5), .8, 1.6, manque=.2)
        moulure(o, P, cercle(sg*8.6, 59.0, 1.15, 12), filet(.35, .35, .3), True); pinacle(o, sg*10.6, YF-.4, 56., 1.5, 8.5, 6)
    

# ---------------------------------------------------------------- tours
def tour(L, s):
    """s = -1 a l'ouest, brisee ; s = 1 a l'est, coiffee d'une fleche."""
    c = 'o' if s < 0 else 'e'; x = s*XT
    for k, (w, h0, h1) in enumerate(ETAGES):
        z = f'Cath_tour_{c}_'+('bas' if k < 1 else 'haut'); p, o = L(z, 'pierre'), L(z+'_ornements', 'pierre claire'); y0 = YT-w/2; H = h1-h0; ub = .2*w
        faces = dict(sud=plan(x, y0), dehors=plan(x+s*w/2, YT, (0, s)), dedans=plan(x-s*w/2, YT, (0, -s)), nord=plan(x, YT+w/2, (-1, 0)))
        sb, zn = [(8.6, 17.4), (31.2, 43.2), (56.2, 72.6)][k]; B = [(u-1.4, u+1.4, sb, zn) for u in (-ub, ub)]; tr = [(), (37.,), (61.6, 67.2)][k]; lu = w/2-1.2
        for nom, P in faces.items():
            if nom == 'dedans' and k < 2: h_ = 28. if k == 0 else 52; continue
            av = nom == 'sud'; paroi(p, P, -w/2, w/2, h0-.6*(k == 0), h1, B if nom != 'nord' else (), 1.3, pas=2.3 if av else 4. if nom != 'nord' else 9., s=k)
            if nom == 'nord': continue
            for j, b in enumerate(B): cas = .55 if (s < 0 and k == 2 and j == 1) or (s > 0 and k == 0 and j == 0) else 0.; baie(o, P, b, .26, tr, k > 0, cas, 1.15 if k else 1., av or (nom == 'dedans' and k == 2), k == 0)
            cordon(o, P, -lu, lu, h1-.55, 1.9); cordon(o, P, -lu, lu, sb-1.3, 1.1)
            if not av: k == 2 and arcature(o, P, -lu, lu, 6, h1-4.6, h1-2.6, .2, .3, .28, na=4, pas=9., tete=False); continue
            if k < 2: assises(p, P, -lu, lu, (1.4, h0+.6)[k], h1-1.3, (.88, 1.6)[k], (1.85, 3.2)[k], libre(B, .6, .62, 11+k+s), jeu=.07, s=70+k*3+s, tuile=1.9)
            # contrefort median et niches etroites de part et d'autre des baies
            yb = y0-.35; pile(p, x, yb, 1.15, 1.5, [(h0-.6*(k == 0), 0), *ressaut(h0+H*.45, 0, .1), (h1-3.4, .1)], .24); pinacle(o, x, yb-.1, h1-3.5, 1.05, 7.2+k, 5); gable(o, plan(x, yb-.75), 0, h0+H*.45-2.2, 1.2, 2., .1, False, False, .25, .18, .55); arcature(o, plan(x, yb-.75), -.27, .27, 1, h0+(1.6, 1., 1.)[k], h0+H*.45-3.4, .12, .16, .14, pas=9.)
            for u in (-lu+.25, lu-1.35): arcature(o, P, u, u+1.1, 1, sb+.4, zn-.8, .18, .3, .3, pas=4.)
            for sg in (-1, 1): gable(o, P, sg*ub, zn+.4, 4.3, (6.6, 6.4, 8.4)[k], .55, False, True, .45, .4, 1.5, casse=(s, k, sg) in ((-1, 2, 1), (1, 1, -1)))
            arcature(o, P, -lu, lu, (9, 8, 7)[k], h1-3.6, h1-2.2, .18, .3, .3, na=4, tete=k == 0)
            garde(o, P, -lu, lu, h1, 1.6, 1.3, .55, .12 if s > 0 else .3)
        if k == 0: socle(L, faces['sud'], p, o, s)
        # contreforts d'angle
        for sx in (-1, 1):
            for sy in (-1, 1):
                if sy > 0 and sx == -s and k < 2: continue
                a = 3.4-.4*k; b = a+(.9 if sy < 0 else 0); cx, cy = x+sx*w/2, YT+sy*w/2-(.45 if sy < 0 else 0)
                if sx == -s and sy < 0 and k == 0: a = 2.5; cx = s*10.95
                r = .1; niv = [(h0-.6 if k == 0 else h0-1., -.25*(k == 0))]+([(.4, -.3), (.7, -.1), (1.5, -.1), (1.8, 0)] if k == 0 else [])+[*ressaut(h0+H*.34, 0, r), *ressaut(h0+H*.70, r, 2*r), (h1+3, 2*r)]; pile(p, cx, cy, a, b, niv, pas=(3.4, 6., 9.)[k] if sy < 0 else 14., simple=sy > 0 or k == 2)
                if k == 0 and sy < 0: parement(p, cx, cy, a, b, 1.9, 9., .62, 1.3, 'se' if s < 0 else 'so', 30+sx*3+s)
                casse = 1. if g.random() > (.35 if s < 0 else .12) else g.uniform(.3, .6); pinacle(o, cx, cy, h1+2.9, a-.75, 8.2+k*1.2, 5, casse=casse, loin=sy > 0)
                if sy > 0: continue
                Q = plan(cx, cy-b/2+r); l = a*.5-.42
                for j, (e0, e1) in enumerate(((.03, .34), (.38, .70), (.74, 1.02))): q0, q1 = h0+H*e0+(2. if k == 0 and j == 0 else .8), h0+H*e1-1.; arcature(o, plan(cx, cy-b/2+r*j), -l, l, 2 if a > 2.8 else 1, q0, q1-2.2, .15, .22, .18, tete=k == 0); gable(o, plan(cx, cy-b/2+r*j), 0, q1-1.0, a*.95, 2.6, .3, False, False, .3, .22, 1.6)
                gargouille(o, (cx, cy-b/2+.2, SOL+h1-1.), (sx*.5, -1), 2.6+.3*k, sx+k)
    (couronne_brisee if s < 0 else fleche)(L, x)


def socle(L, P, p, o, s):
    """Bas de tour : plinthe, arcature a statues, cordon."""
    S = L('Cath_statues', 'pierre claire'); cordon(o, P, -6.5, 6.5, .4, 1., pr=V((-1., .42), (.0, .42), (.12, .34), (.2, .2), (.55, .2), (.68, .1), (.8, -.05))); X = np.linspace(-6., 6., 6); st = 0
    for k, (a, b) in enumerate(zip(X[:-1], X[1:])):
        m = (a+b)/2
        if k == 2: continue
        moulure(o, P, arche(a+.2, b-.2, 5.1, 1.5, 12, 1.9), V((-.05, -.05), (-.02, .2), (.08, .34), (.2, .4), (.3, .24), (.36, .3), (.44, .1), (.44, -.05))); moulure(o, P, accolade(m, 5.4, 2.1, 2.1), V((-.1, .1), (-.08, .46), (.08, .46), (.1, .1))); fleuron(o, P(m, 7.4, .3), .24)
        for e in (a+.12, b-.12): q = P(e, 0., .32); colonnette(o, q[0], q[1], 1.3, 5.1, .11, 7)
        c = P(m, 0., .42); o.tourne(c+V(0, 0, 1.2), [(.45, 0), (.45, .15), (.36, .25), (.36, .5), (.48, .62), (.48, .74), (0, .74)], 8, 1.2); dais(o, P(m, 5.0, .40), .48, 1.15)
        genre = ('creuse', 'brisee', '', 'tronc', 'usee')[k] if s < 0 else ('usee', 'creuse', '', 'creuse', 'brisee')[k]; statue(S, c+V(0, 0, 1.93), 2.85, g.normal(0, .1), genre, k+(s > 0)*2, 2, k in (0, 3))


def couronne_brisee(L, x):
    """Etage du beffroi eventre : pans dechiquetes, charpente calcinee, cloche pendue de travers."""
    p, o, b = L('Cath_tour_o_haut', 'pierre'), L('Cath_tour_o_haut_ornements', 'pierre claire'), L('Cath_charpente_tour', 'bois brule'); w = 12.
    hauts = dict(sud=((-6, 97), (-4.6, 96), (-3.4, 92.5), (-2.3, 88), (0, 85), (2.2, 86.2), (3.2, 89.5), (4.6, 91.5), (6, 90.)), dehors=((-6, 90), (-3, 93), (0, 86), (3, 91), (6, 96.5)), dedans=((-6, 90.), (-3, 87), (0, 84.5), (3, 88), (6, 86)), nord=((-6, 86), (0, 90), (6, 95)))
    for nom, P in dict(sud=plan(x, YT-6), dehors=plan(x-6, YT, (0, -1)), dedans=plan(x+6, YT, (0, 1)), nord=plan(x, YT+6, (-1, 0))).items():
        q = V(*hauts[nom]); f = lambda u, q=q: np.interp(u, q[:, 0], q[:, 1])+.9*bruit(np.stack([u*1., 0*u, 0*u+w], -1), 1.1, 4); T = [(-2.3, 2.3, 83.6, 99.)] if nom == 'sud' else []
        t = Piece(); mur(t, dedans(P), np.linspace(-6, 6, 13), np.linspace(81.8, 98, 11), T, 1.3, f, TUILE, .08, 3); p.plus(t); nom in ('sud', 'dedans') and assises(p, P, -5.9, 5.9, 82.6, 98., .8, 1.5, lambda u, z, f=f, T=T: (z < f(u)-.3) & ((np.abs(u) > 2.6) | (z < 83) | (not T)), jeu=.12, s=9, tuile=1.9)
        if nom == 'sud': A = arche(-2.3, 2.3, 89.6, 83.6, 12); moulure(o, P, A[:9], CADRE*1.1); moulure(o, P, A[-4:], CADRE*1.1)
    B = lambda a, c, e, s: b.poutre((x+a[0], YT+a[1], SOL+a[2]), (x+c[0], YT+c[1], SOL+c[2]), e, n=6, s=s, use=.05, tuile=1.4)
    for k, (u, v, h) in enumerate(((-3.6, -3.4, 103.5), (3.4, -3.4, 93.2), (-3.6, 3.4, 99), (3.4, 3.4, 101.5))): B((u, v, 82), (u*.86, v*.86, h), .62, k)
    B((-4.5, -5, 84), (-3.1, 0, 103), .5, 11); B((-1.5, -5, 84), (-1., 0, 110), .55, 12); B((2, -5, 84), (1.2, 0, 101), .5, 13); B((-1.2, -1.5, 106), (1.9, -3.1, 98.), .36, 14); B((-4.2, -3.2, 95.), (-1.2, -3.1, 94.3), .5, 15); B((3.2, -3.2, 92.8), (.6, -3., 85.8), .5, 22); B((-1.9, -2.4, 95.6), (1.7, -2.4, 95.4), .4, 23); B((-4.2, 3.2, 95.), (4.2, 3.2, 94), .5, 16); B((-3.5, -3.3, 86), (-1.4, -3.3, 92), .36, 17); B((-1.6, -3.4, 95.5), (-1.6, 3.4, 95), .5, 18); B((1.4, -3.6, 94.6), (1.4, 3.4, 95), .5, 19); B((3.4, -3.4, 93.), (6.6, -6.4, 88.2), .38, 21)
    C = Piece(); C.tourne((0, 0, 0), V((0, 1.1), (.34, 1.08), (.55, .95), (.62, .7), (.68, .4), (.82, .15), (1., 0), (.96, -.04), (.8, .1), (.6, .5))*1.75, 16, 1.2); C.pose(rot((.3, 1, 0), .38), (x-.2, YT-2.4, SOL+91.4)); L('Cath_inscription', 'laiton vieux').plus(C)
    for a in (-.35, .35): L('Cath_fer', 'fer rouille').poutre((x-.2+a, YT-2.4, SOL+95.3), (x+.4+a*.6, YT-2.4, SOL+93.), .1, n=3)


def fleche(L, x):
    """Tambour octogonal et fleche ajouree a crochets, 136 m."""
    p, o = L('Cath_tour_e_haut', 'pierre'), L('Cath_tour_e_haut_ornements', 'pierre claire'); y = YT; S = lambda r, k: V(x+r*np.cos(k*np.pi/4+np.pi/8), y+r*np.sin(k*np.pi/4+np.pi/8))
    for k in range(8):
        a, b = S(5.8, k), S(5.8, k+1); t = b-a; l = np.linalg.norm(t); t /= l; m = (a+b)/2; P = plan(*m, t); T = [(-1.05, 1.05, 83.4, 87.)]; paroi(p, P, -l/2, l/2, 81.8, 90., T, .8, pas=2.2); moulure(o, P, arche(-1.05, 1.05, 87., 83.4, 6, 9.), CADRE[[0, 3, 4, 7, 9]]*.7); moulure(o, P, [(0, 83.4), (0, 88.6)], barre(.18, .3, -.3)); cordon(o, P, -l/2-.25, l/2+.25, 89.7, 1.6, 9.); gable(o, P, 0, 88.6, 3.6, 5., .5, False, False, .35, .3, 1.5); pile(o, *S(6.0, k), .8, .8, [(82, 0), (89.4, 0)], .2)
    n = 8; H = 46.; z = np.r_[np.linspace(0, .93, n+1)]; R = 6.2*(1-z)*(1-.12*np.sin(np.pi*z))+.12
    for k in range(8):
        A = np.stack([np.r_[S(r, k), SOL+90+H*q] for r, q in zip(R, z)]); C = np.stack([np.r_[S(r, k+1), SOL+90+H*q] for r, q in zip(R, z)]); d = np.r_[S(1., k)-V(x, y), 0]
        o.balaye(A+d*.05, V((-.24, -.24), (.24, -.24), (.24, .24), (-.24, .24)), 1.-.6*z, 1.6, False, haut=d); crochets(o, A[0]+d*.2, A[-1]+d*.12, d, .85, 3.4, manque=.08)
        for i in range(n):                              # panneau perce d'une lancette
            q = lambda u, v: (A[i]*(1-u)+C[i]*u)*(1-v)+(A[i+1]*(1-u)+C[i+1]*u)*v; E = V((0, 0), (.5, 0), (1, 0), (1, .55), (1, 1), (.5, 1), (0, 1), (0, .55)); I = V((.28, .16), (.5, .12), (.72, .16), (.72, .6), (.6, .78), (.5, .9), (.4, .78), (.28, .6)); ok = i < n-1
            X, W = np.stack([q(*e) for e in E]), np.stack([q(*e) for e in I]); uv = np.stack([(np.r_[E, E[:1]])*3, (np.r_[I, I[:1]])*3], 1)
            if ok: p.grille(np.stack([X, W], 1), uv, fu=True); c = V(x, y, 0); D = W-(W-np.c_[np.full(8, x), np.full(8, y), W[:, 2]])*.10; p.grille(np.stack([W, D], 1), uv, fu=True)
            else: p.quads([[A[i], C[i], C[i+1], A[i+1]]], tuile=TUILE)
    fleuron(o, (x, y, SOL+90+H*.915), .95); f = L('Cath_fer', 'fer rouille'); P = plan(x, y); moulure(f, P, arche(-.42, .42, 136.2, 134.9, 8), V((-.07, -.07), (-.07, .07), (.07, .07), (.07, -.07))); moulure(f, plan(x, y, (-1, 0)), arche(-.42, .42, 136.2, 134.9, 8), V((-.07, -.07), (-.07, .07), (.07, .07), (.07, -.07)))
    for u in (-1, 1):
        for v in (-1, 1): pinacle(o, x+u*5., y+v*5.-.2*(v < 0), 83., 2., 12., 6, casse=1. if (u, v) != (-1, -1) else .62)


# ---------------------------------------------------------------- derriere la facade
def arriere(L):
    p, o, b, n = L('Cath_nef', 'pierre'), L('Cath_nef_ornements', 'pierre claire'), L('Cath_charpente_nef', 'bois brule'), L('Cath_fonds', 'charbon')
    for s in (-1, 1):
        P = plan(s*12.5, 280., (0, s)); f = lambda u: 51-5.5*np.clip(bruit(np.stack([np.asarray(u, float), 0*np.asarray(u, float), 0*np.asarray(u, float)+s], -1), .22, 8)+.2, 0, 1); paroi(p, P, -55, 55, 18, 52.5, (), 1.2, f, 5.)
        A = plan(s*25., 280., (0, s)); paroi(p, A, -55, 55, -2, 20, ep=.6, pas=11.); p.quads(np.stack([V(s*25, 225, SOL+20), V(s*25, 335, SOL+20), V(s*12.5, 335, SOL+24), V(s*12.5, 225, SOL+24)])[::s][None], tuile=TUILE)
        for k in range(9):
            y = 242.+k*11.1; pile(p, s*27.5, y, 3.4, 2.4, [(-2, 0), (20, 0), (21, .2), (34, .3)], .4, pas=16.); pinacle(o, s*27.5, y, 34., 1.9, 9., 2, loin=True)
            for h in (27., 38.): t = np.linspace(0, 1, 5); C = np.stack([s*(26.4-13.8*t), 0*t+y, SOL+h-4+13*np.sin(t*np.pi/2)**.9], 1); p.balaye(C, V((-.55, -.8), (.55, -.8), (.55, .8), (0, 1.1), (-.55, .8)), None, TUILE)
        # fond noir qui regarde la nef, piles vues par la porte
        Y, H = np.meshgrid(np.linspace(217, 284, 12), np.linspace(-1, 49, 8), indexing='ij'); n.grille(np.stack([0*Y+s*11.4, Y, SOL+H], -1), envers=s < 0, tuile=2.)
        for k in range(6): h = g.uniform(9, 22); lobes = lambda P: P*np.where(np.arange(12) % 2, .8, 1.08)[None, :, None]**V(1, 1, 0); p.tourne((s*6.2, 224+k*8., SOL), [(1.4, -.2), (1.4, .7), (1., 1.2), (.95, h*.5), (.92, h-.4), (1.25, h), (0, h+.5)], 12, TUILE, bosse=lobes)
        T = plan(s*29, 286.5); f = lambda u: 46+4.5*bruit(np.stack([np.asarray(u, float), 0*np.asarray(u, float)+s*3, 0*np.asarray(u, float)], -1), .3, 9); Bt = [(k*8-1.9, k*8+1.9, 14., 32.) for k in (-1, 0, 1)]; paroi(p, T, -17, 17, -2, 51, Bt, 1.2, f, 6.); paroi(p, plan(s*46, 295, (0, s)), -8.5, 8.5, -2, 50, (), 1.2, f, 5.)
        for q in Bt: moulure(o, T, [(sum(q[:2])/2, 14.), (sum(q[:2])/2, 35.)], barre(.4, .4, -.5)); moulure(o, T, arche(*q[:2], q[3], q[2], 6, 9.), filet(.7, .5, .3))
        for u in (-13, 13): pile(p, s*29+u, 286.2, 2.2, 2.4, [(-2, 0), (30, 0), (31, .2), (49, .3)], .4, pas=20.); pinacle(o, s*29+u, 286.2, 49, 1.7, 8, 4, loin=True)
    U, H = np.meshgrid(np.linspace(-12, 12, 6), np.linspace(-1, 46, 8), indexing='ij'); n.grille(np.stack([U, 0*U+285, SOL+H+2*bruit(np.stack([U, 0*U, 0*U], -1), .4, 2)*(H > 40)], -1), tuile=2.)
    for k in range(17):                                 # fermes calcinees
        y = 229.+k*6.1; h = 76-4*g.random(); c = g.random(2); q = 1. if k % 3 else .55
        for s, e in ((-1, c[0]), (1, c[1])):
            if e < .8: l = q if e < .3 else 1.; b.poutre((s*12.3, y, SOL+50), (s*(12.3-12.1*l), y, SOL+50+(h-50)*l), .75, .95, n=4, s=k, use=.06, tuile=1.6)
        if k % 2 and max(c) < .8: b.poutre((-7, y, SOL+61.5), (7, y, SOL+61.2), .5, .6, n=5, s=k+40)
    # croisee et sa fleche dont il ne reste que les cotes
    f = lambda u: 78+5*bruit(np.stack([np.asarray(u, float), 0*np.asarray(u, float), 0*np.asarray(u, float)], -1), .35, 12); Bc = [(k*3.6-1.4, k*3.6+1.4, 57., 69.) for k in (-1, 1)]
    for t, (x, y) in (((1, 0), (0, 287.5)), ((0, 1), (7.5, 295)), ((0, -1), (-7.5, 295)), ((-1, 0), (0, 302.5))): Q = plan(x, y, t); paroi(p, Q, -7.5, 7.5, 50, 82, Bc, 1., f, 5.); [moulure(o, Q, arche(*q[:2], q[3], q[2], 6, 6.), filet(.6, .5, .3)) for q in Bc]
    for x in (-7.5, 7.5): [pile(p, x, y, 2.2, 2.2, [(55, 0), (80, .2)], .35, pas=30.) for y in (287.5, 302.5)]; [pinacle(o, x, y, 80, 1.7, 7.5, 4, casse=g.choice([1., .5]), loin=True) for y in (287.5, 302.5)]
    a = np.arange(9)*np.pi/4; z = np.linspace(0, .55, 9); R = 7.6*(1-z); Q = np.stack([np.stack([R*np.cos(q), 295+R*np.sin(q), SOL+77+64*z], -1) for q in a]); i, j = np.meshgrid(range(8), range(8), indexing='ij'); b.grille(Q, masque=g.random((8, 8)) > .12+j*.13, envers=False, tuile=1.6)
    for k in range(8): m = g.integers(6, 10); b.balaye(Q[k, :m], V((-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3)), None, 1.6)


def cheminees(L):
    """Fonderies du Mechanarium, places et hauteurs de ville.cathedrale."""
    p, f = L('Cath_cheminees', 'pierre'), L('Cath_fer', 'fer rouille'); R = []
    for x, y, h, r in ((-49, 78, 70, 4.6), (-62, 92, 84, 5.2), (50, 74, 62, 4.4), (65, 88, 88, 5.4), (78, 104, 71, 4.6)):
        z = float(ville.sol(x, y))-ville.PARVIS+SOL; c = (x, y+195, z-8); H = h+8; pr = V((1.25, 0), (1.16, .12), (1.18, .125), (1.18, .14), (1.08, .15), (.95, .5), (.86, .78), (.80, .93), (.95, .945), (1.0, .95), (1., .985), (.92, .99), (.86, 1.), (.62, 1.), (.6, .93))*V(r, H); p.tourne(c, pr, 13, TUILE); R.append((x, y+195, z-8+H))
        for t in (.36, .6, .84): q = np.interp(t, pr[:, 1]/H, pr[:, 0]); f.tourne(c, [(q-.05, t*H-.35), (q+.16, t*H-.3), (q+.16, t*H+.3), (q-.05, t*H+.35)], 12, 1.5)
    return R


def fonds(L):
    """Plans noirs derriere les baies des tours."""
    n = L('Cath_fonds', 'charbon')
    for s in (-1, 1):
        for k, (w, h0, h1) in enumerate(ETAGES):
            h = h1 if not (s < 0 and k == 2) else 70.; U, H = np.meshgrid(np.linspace(-w/2+1.2, w/2-1.2, 7), np.linspace(h0, h, 9), indexing='ij'); n.grille(plan(s*XT, YT+1.5)(U, H, 0.), tuile=2.)
            for sg in (-1, 1): P = plan(s*XT+sg*(w/2-3.), YT, (0, sg)); U, H = np.meshgrid(np.linspace(-w/2+1.4, 1.5, 4), np.linspace(h0, h, 6), indexing='ij'); n.grille(P(U*sg if sg > 0 else -U[::-1], H, 0.), tuile=2.)


def foyers(L):
    """Nappes derriere chaque ouverture. Rend les sources (x, y, h, puissance, portee)."""
    F = []
    # portail central et nef
    brasier(L, -5, 5, 224., -1., 13, 1.15, 2.6, 3, 5., 'Cath_feu_nef'); brasier(L, -8, 8, 243, -1., 22, 1.1, 3.6, 3, 9., 'Cath_feu_nef')
    brasier(L, -1.8, 1.8, 217.4, 10.6, 8.5, .9, 1.6, 2, 1.2); brasier(L, -2.2, 2.2, 214.1, 11.2, 6.5, .55, 1.5, 1)      # derriere le gable
    for x in (-7.6, 7.6): brasier(L, x-1.2, x+1.2, 216.4, -.4, 8.2, .75, 1.3, 2, 1.2); F += [(x, 214.2, 4., .5, 3.), (x, 212.6, 2.2, .16, 3.)]
    for k in range(-3, 4): ruban(L, (k*3., 217.2, 17.8), 9.5, .8, 1.5, 1.3, .8); F.append((k*3., 214.75, 21.3, .34, 1.7))
    # rose, claire-voie, pignon
    brasier(L, -8.5, 8.5, 217.6, 26., 20, .95, 3., 3, 2.2); brasier(L, -8, 8, 226, 30., 26, 1.15, 4., 2, 5.); brasier(L, -9.5, 9.5, 218.4, 48.6, 12, 1., 2.6, 2, 1.8); brasier(L, -8, 8, 224., 47., 27, 1.25, 4., 3, 7., vent=.3)
    for v, h in ((241, 22), (261, 30), (283, 26), (307, 34), (331, 24)): ruban(L, (g.uniform(-3, 3), v, 44.), h*1.25, h*.3, 11, 9, 1.3, 'Cath_feu_nef'); F.append((0, v, 50., 1.8, 20.))
    for x, i0 in ((-XT, (.35, .6, .95)), (XT, (.2, .36, .5))):
        for (w, h0, h1), i, (sb, zn) in zip(ETAGES, i0, ((8.6, 17.4), (31.2, 43.2), (56.2, 72.6))):
            H = zn-sb+9
            for u in (-.2*w, .2*w):
                for r in range(2): ruban(L, (x+u+g.normal(0, .3), YT-w/2+1.9+r*1.3, sb-2.5+r), H*g.uniform(.85, 1.2), g.uniform(-.5, 1.4), 2.1, 1.7, i*g.uniform(.85, 1.15))
                F += [(x+u, YT-w/2-.35, sb+1.5+(zn-sb)*q, i*.42, 2.4) for q in (0., .5, 1.)]
                for sg in (-1, 1): ruban(L, (x+sg*(w/2-1.9), YT+u, sb-2.5), H, .8, 2.1, 1.7, i, axe=1); F.append((x+sg*(w/2+.4), YT+u, (sb+zn)/2, i*.4, 4.))
    brasier(L, -XT-4, -XT+4, YT-1, 79., 24, 1.15, 3.6, 2, 3., vent=.3)
    for x in (-29, 29): brasier(L, x-10, x+10, 289, 12, 26, .9, 3.6, 1, nom='Cath_feu_nef')
    brasier(L, -4, 4, 292, 55, 24, 1., 3.4, 1, nom='Cath_feu_nef')
    a = np.arange(8)*np.pi/4
    F += [(0, 213., 4.2, .6, 3.), (0, 216.6, 4., 1.1, 5.), (0, 210.4, 1.6, .15, 4.), (-2., 210.6, 8.7, .22, 1.8), (2., 210.6, 8.7, .22, 1.8), (0, 213.3, 13.2, .5, 2.8), (0, 220., 5., 1., 8.), (0, 240., 8., 1.4, 14.), (0, 219., HROSE, 1.2, 9.)]+[(5.4*np.cos(q), 214.45, HROSE+5.4*np.sin(q), .36, 3.4) for q in a]+[(0, 214.3, HROSE, .3, 5.)]
    F += [(x, 214.6, 52.4, .28, 1.7) for x in np.arange(-8.4, 8.5, 2.1)]+[(0, 216., 60., 1.1, 6.), (0, 219., 68., .9, 8.), (-3.5, 214., 58., .5, 4.), (3.5, 214., 58., .5, 4.), (-XT, YT, 90., 1.3, 6.5), (-XT, YT-6.5, 87., .5, 4.), (0, 201., 12., .06, 26.), (0, 292, 66, 1.4, 10.)]
    return F


# ---------------------------------------------------------------- ruine
def lezardes(L):
    """Fissures sombres a bords levres, du plus haut au plus bas."""
    n = L('Cath_fonds', 'charbon')
    def fente(P, a, b, l, s, d=.12):
        t = np.linspace(0, 1, 15); c = V(*a)+(V(*b)-V(*a))*t[:, None]; c[1:-1, 0] += (.9*bruit(np.c_[t*9, 0*t+s, 0*t], 1, s)+.5*bruit(np.c_[t*21, 0*t+s, 0*t], 1, s+1))[1:-1]; e = l*np.sin(np.pi*np.clip(t*.92+.05, 0, 1))**.6*(1+.5*bruit(np.c_[t*30, 0*t+s, 0*t], 1, s+2)); n.grille(P(np.stack([c[:, 0]-e/2, c[:, 0]+e/2], 1), np.repeat(c[:, 1:], 2, 1), d+0.), envers=c[-1, 1] > c[0, 1])
    fente(plan(0, YF), (8.0, 45.), (9.9, 29.), .34, 3, .10); fente(plan(0, YF), (-9.4, 47.8), (-7.9, 43.6), .22, 5, .10); fente(plan(0, YF), (-5.9, 18.3), (-6.7, 9.), .26, 9, .14); fente(plan(XT, YT-8), (5.3, 26.), (4.9, 7.8), .24, 8, .14)


def gravats(L):
    """Pierres et morceaux de sculpture tombes au pied des tours ; rien devant le portail central."""
    p, o, S = L('Cath_tour_o_bas', 'pierre'), L('Cath_statues', 'pierre claire'), L('Cath_statues', 'pierre claire')
    for k in range(24):
        s = -1 if k % 3 else 1; x = s*g.uniform(11.8, 25.5); y = 212.7-abs(g.normal(0, 1.1)); r = g.uniform(.12, .5)*(1.4 if k % 9 == 0 else 1)
        if k % 2: L(f'Cath_tour_{"o" if s < 0 else "e"}_bas', 'pierre').bloc((x, y, SOL+r*.32), (r*1.7, r*1.1, r*.8), rot(g.normal(size=3), g.uniform(0, .9)), b=.04, use=.04, s=k, tuile=1.5)
        else: o.plus(rocher(g, r*.8, 5).pose(None, (x, y, SOL+r*.2)))
    statue(S, (-14.6, 209.9, SOL+.34), 2.6, genre='brisee', s=2, R=rot(UP, .5)@rot((1, 0, 0), 1.48)); q = Piece(); q.plus(rocher(g, .26, 8)); q.pose(None, (-12.3, 209.3, SOL+.18)); S.plus(q)
    q = Piece(); pinacle(q, 0, 0, -SOL, .95, 4.6, 5, True); q.pose(rot((0, 0, 1), 2.2)@rot((1, 0, 0), 1.5)@rot((0, 0, 1), .62), (14.8, 210.3, SOL+.45)); o.plus(q)


# ---------------------------------------------------------------- lumiere
class Voxels:
    """Occupation de la pierre par mailles de 50 cm."""

    def __init__(self, pieces, pas=.5):
        self.o, self.pas = V(-50, 205, 6), pas; self.n = np.array([200, 270, 300]); self.b = np.zeros(self.n, bool); q = np.concatenate([x for p in pieces for x in p.q]); l = np.maximum(np.linalg.norm(q[:, 1]-q[:, 0], axis=1), np.linalg.norm(q[:, 2]-q[:, 3], axis=1)); m = np.maximum(np.linalg.norm(q[:, 3]-q[:, 0], axis=1), np.linalg.norm(q[:, 2]-q[:, 1], axis=1))
        cu, cv = (np.minimum(np.ceil(x/(pas*.8)).astype(int), 40)+1 for x in (l, m))
        for a, b in np.unique(np.c_[cu, cv], axis=0):
            t = q[(cu == a) & (cv == b)]
            for u in np.linspace(0, 1, a):
                for v in np.linspace(0, 1, b): self.pose((t[:, 0]*(1-u)+t[:, 1]*u)*(1-v)+(t[:, 3]*(1-u)+t[:, 2]*u)*v)

    def pose(self, P): i = ((P-self.o)/self.pas).astype(int); k = np.all((i >= 0) & (i < self.n), 1); self.b[tuple(i[k].T)] = True

    def lit(self, P): i = ((P-self.o)/self.pas).astype(int); k = np.all((i >= 0) & (i < self.n), 1); r = np.zeros(len(P), bool); r[k] = self.b[tuple(i[k].T)]; return r


def teindre(vx, sources, v, n):
    """Couleurs d'un nuage de sommets : ciel visible, teinte, lueur."""
    a = np.arange(18)*2.399963; z = np.linspace(-.1, .97, 18); D = np.stack([np.sqrt(1-z*z)*np.cos(a), np.sqrt(1-z*z)*np.sin(a), z], 1); ciel, poids = np.zeros(len(v)), np.zeros(len(v)); S = v+n*.75
    for d in D:
        w = np.clip(n@d+.12, 0, None); h = np.zeros(len(v), bool)
        for r in (.4, .9, 1.6, 2.6, 4., 6., 9., 14.): h |= vx.lit(S+d*r)
        ciel += w*~h; poids += w
    B = np.zeros(len(v))
    for x, y, h, p, r in sources:
        d = V(x, y, SOL+h)-v; l = np.linalg.norm(d, axis=1)+1e-6; f = np.clip(np.einsum('ij,ij->i', n, d)/l*.92+.08, 0, 1)*p/(1+(l/r)**2); k = np.nonzero(f > .006)[0]; o = np.zeros(len(k)); m = max(4, min(24, int(np.median(l[k])/.5))) if len(k) else 0
        for t in np.linspace(0, .9, m): o += vx.lit(S[k]+(d[k]-n[k]*.75)*t)
        B[k] += f[k]*np.exp(-.9*o)
    h = v[:, 2]-SOL; suie = np.clip(fbm(v*V(1, 1, .35), .16, 3, 4), -1, 1)
    return np.stack([np.clip(.08+.52*(ciel/np.maximum(poids, 1e-6))**.9+.0008*h, .1, .6), np.clip(.5+.20*suie+.10*bruit(v, 1.3, 9), .2, .8), np.clip(1.15*B/(1+.45*B), 0, 1)*np.where(np.abs(v[:, 0]) > 47, .2, 1)], 1)


def fait(sortie, reperes):
    L = Lot(); portails(L); corps(L); tour(L, -1); tour(L, 1); arriere(L); R = cheminees(L); fonds(L); lezardes(L); gravats(L); F = foyers(L)
    for (nom, mat), p in L.o.items():                   # les murs ne sont ni droits ni d'aplomb
        if mat in ('brasier', 'pave'): continue
        for q in p.q: k = lisse(2., 14., q[..., 2:]-SOL); q += np.stack([bruit(q, .11, 60+e)*(.05, .05, .02)[e] for e in range(3)], -1)*(.3+k*1.3)
    vx = Voxels([p for (nom, mat), p in L.o.items() if mat != 'brasier' and p.q]); brut = forme.compile_
    def compile_teint(p, cs):
        v, n, uv, c, t = brut(p, cs); return v, n, uv, c if p in feu else teindre(vx, F, v, n), t
    feu = [p for (_, mat), p in L.o.items() if mat == 'brasier']; forme.compile_ = compile_teint
    try: tete = L.ecrit(sortie, 40.)
    finally: forme.compile_ = brut
    json.dump(dict(portail=dict(centre=[0., 212., SOL], normale=[0., -1., 0.], largeur=3.1, profondeur=3., hauteur=7.4), rose=dict(centre=[0., YF, SOL+HROSE], rayon=ROSE), foyers=[[float(x), float(y), float(SOL+h), float(p), float(r)] for x, y, h, p, r in F],
                   fumees=[[-XT, YT, SOL+100.], [0., 224., SOL+68.], [0., 262., SOL+58.], [0., 295., SOL+112.]]+[[float(a) for a in q] for q in R], cheminees=[[float(a) for a in q] for q in R], sol=SOL), open(reperes, 'w'), indent=1)
    for o in sorted(tete, key=lambda o: o['nom']): print(f"  {o['nom']:32s} {o['matiere']:14s} {o['triangles']}")
    q = np.concatenate([x for (_, m), p in L.o.items() if m != 'brasier' for x in p.q]); lo, hi = q.min(1), q.max(1); print('dans le passage :', int(((hi > V(-1.5, 205, SOL+.06)) & (lo < V(1.5, 222, SOL+3))).all(1).sum()), 'faces')


if __name__ == '__main__': fait(sys.argv[1], sys.argv[2])
