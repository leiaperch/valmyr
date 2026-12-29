"""Le Pic d'Uzhrael : relief, sentier, chaines, echafaudage, stele, abri. Usage : python pic.py dossier_sortie reperes.json"""
import json
import sys
import numpy as np
import abri
import terrain
from forme import Lot, Piece, UP, bruit, fbm, lisse, rocher, rot, vers
from uzhrael_corps import AD, AG, B, CD, CG, F, G, M, PD, PG, Z

V = lambda *a: np.array(a, float)
SOMMET = V(-24, 19)
ABRI = (-5.3, 5.2)
DENTS = [(-28.6, 14.4, 6.2, 15., 1), (-33.4, 17.6, 4.6, 8., 2), (-29.8, 20.4, 4., 6.5, 3), (-47.5, 12, 5., 7., 4), (-31, 47, 5.5, 8., 5), (-14.6, 24.6, 3.4, 5.5, 6), (-44.5, 30, 4.5, 6., 7), (-13.6, 11.6, 3.6, 4.5, 8), (-10, 29, 4.5, 5., 9)]
SENTIER = np.array([(1.2, 30, .15), (-9, 37, 3.4), (-23, 40.5, 8.2), (-37, 33, 13.2), (-42.5, 20, 17.6), (-38, 8.5, 21.6), (-29, 5.6, 25), (-20, 9.5, 28.4), (-17.6, 18, 31.), (-23, 20.5, 32.6)], float)
rng = np.random.default_rng(17)


def courbe(P, pas):
    """Catmull-Rom reechantillonnee a pas constant."""
    Q = np.r_[[2*P[0]-P[1]], P, [2*P[-1]-P[-2]]]; R = []
    for i in range(1, len(Q)-2):
        t = np.linspace(0, 1, 40, endpoint=False)[:, None]; a, b, c, d = Q[i-1:i+3]; R.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    R = np.r_[np.concatenate(R), [P[-1]]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[:, :2], axis=0), axis=1))]; u = np.arange(0, s[-1], pas)
    return np.stack([np.interp(u, s, R[:, k]) for k in range(R.shape[1])], 1)


CHEMIN = courbe(SENTIER, .5)


def axe(y):
    y = np.asarray(y, float); return 1.3*np.exp(-((y+15)/11)**2)+3.5*np.sin((y+28)/19)*lisse(-26, -50, y)+34*lisse(38, 112, y)**1.4


def pres_sentier(x, y):
    """Distance au sentier et altitude voulue a cet endroit."""
    s = x.shape; p = np.stack([x.ravel(), y.ravel()], 1); d = np.full(len(p), 99.); z = np.zeros(len(p)); m = np.nonzero((np.abs(p[:, 0]+20) < 32) & (np.abs(p[:, 1]-23) < 28))[0]
    for i in np.array_split(m, max(1, len(m)//2000)):
        if len(i): e = np.linalg.norm(p[i, None]-CHEMIN[None, :, :2], axis=2); w = np.exp(-(e-e.min(1, keepdims=True))/.35); d[i] = e.min(1); z[i] = (w*CHEMIN[:, 2]).sum(1)/w.sum(1)
    return d.reshape(s), z.reshape(s)


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); q = p-B; a, b = q@F, q@G; al = np.abs(x-axe(y))
    route = .05*np.cos(np.clip(al/2.7, -1, 1)*np.pi/2)-.07*np.exp(-((al-.82)/.2)**2)+.018*fbm(p, 1.7, 3, 4); bord = .5*lisse(3.4, 9, al)*(1+.8*fbm(p, .13, 3, 8))+.18*lisse(2.5, 5, al)*fbm(p, .6, 4, 5)
    ex, ey = x-SOMMET[0], y-SOMMET[1]; r = np.hypot(ex, ey); an = np.stack([ex/(r+1e-6)*1.9, ey/(r+1e-6)*1.9, r*.03], -1); arete = 1-2*np.abs(bruit(an, 1.3, 41)); r = r*(1-.13*arete+.08*fbm(p, .07, 3, 42)); dome = np.minimum(33.5*np.clip(1-(r/28)**1.45, 0, 1)+3.2*np.exp(-(r-24)**2/30)*lisse(29, 23, r), 32)
    rude = lisse(1, 9, dome); cr = 1-2*np.abs(fbm(p, .13, 4, 43)); fin = 1-2*np.abs(fbm(p, .42, 3, 45)); k = (dome+2.6*fbm(p, .07, 2, 46))/3.4; strate = (np.floor(k)+lisse(.35, .75, k-np.floor(k))-k)*3.4
    dents = sum(np.maximum(0, h0*(1-(np.hypot((x-cx)*(1+.25*bruit(p, .35, s0)), y-cy)/r0)**.86)) for cx, cy, r0, h0, s0 in DENTS)
    roc = dome+rude*(2.7*cr+.75*strate*(.5+.5*fbm(p, .05, 2, 49))+.9*fin+.35*fbm(p, 1.1, 2, 44))+dents*(1+.10*fin)*lisse(3, 12, dome); roc = roc*lisse(2.8, 8.5, al)*lisse(2.9, 6.4, np.hypot(x-ABRI[0], y-ABRI[1]))
    dos = lisse(-5.5, -4.2, a-.5*fbm(p, .4, 2, 47))*np.exp(-(b/10.5)**6); roc = roc*(1-dos)
    ds, zs = pres_sentier(x, y); f = lisse(3.4, 1.25, ds); f = np.where(zs < 1.2, f*lisse(.1, 1.2, zs), f); roc = roc*(1-f)+f*(zs+.05*fbm(p, 1.5, 3, 48))
    h = (route+bord)*(1-lisse(.4, 3, roc))+roc
    # talus sous la paume, montee par le sud-ouest
    t = lisse(6.6, 1.0, np.hypot((x-7.2)/1.1, (y+4.8)/.95)); u = np.linalg.norm(np.stack([(x-7.3)/2.9, (y+1.9)/1.95], -1), axis=-1); mont = 2.72*t*(1-.36*lisse(1.12, .8, u)); h = np.maximum(h, h*(1-t)+mont*lisse(1.9, 3.6, al)+t*lisse(.9, 1.5, u)*(.42*(1-2*np.abs(fbm(p, .55, 3, 51)))+.10*fbm(p, 1.7, 2, 49)))
    loin = lisse(48, 130, np.hypot(x+8, y-4)); az = np.degrees(np.arctan2(x, y)); vue = np.exp(-((az-68)/42)**2)
    return h+loin*(1-vue)*(20+13*fbm(p, .016, 4, 50))*lisse(6, 40, al)-loin*vue*7


H = lambda x, y: float(hauteur(x, y))
terrain.axe, terrain.hauteur = axe, hauteur
import route
import auberge
route.H = H
route.axe = axe


def relief(L):
    x = np.r_[np.arange(-420, -100, 32), np.arange(-100, -48, 5), np.arange(-48, -2.6, .55), np.arange(-2.6, 5.2, .28), np.arange(5.2, 14, .5), np.arange(14, 34, 1.6), np.arange(34, 100, 5), np.arange(100, 421, 32)]
    y = np.r_[np.arange(-420, -110, 32), np.arange(-110, -76, 4), np.arange(-76, -32, 1.1), np.arange(-32, 46, .55), np.arange(46, 90, 1.3), np.arange(90, 130, 4), np.arange(130, 421, 32)]
    X, Y = np.meshgrid(x, y, indexing='ij'); Q = hauteur(X, Y); p = np.stack([X, Y, 0*X], -1); al = np.abs(X-axe(Y)); ds, _ = pres_sentier(X, Y)
    v = np.clip(lisse(3.2, 1.9, al+fbm(p, .7, 3, 31)*.8)+.75*lisse(1.6, .7, ds+fbm(p, .9, 3, 32)*.5), 0, 1); bo = np.clip(np.exp(-((al-.82)/.3)**2)*.9+lisse(.05, .45, fbm(p, .28, 3, 35))*.75*(Q < 4), 0, 1)
    c = np.stack([np.ones_like(v), v, bo], -1); bx = [0, *np.searchsorted(x, (-60, -26, 0, 30)), len(x)-1]; by = [0, *np.searchsorted(y, (-50, -14, 14, 46)), len(y)-1]
    for i in range(5):
        for j in range(5):
            s = (slice(bx[i], bx[i+1]+1), slice(by[j], by[j+1]+1)); L(f'Terrain_{i}{j}', 'sol').grille(np.stack([X, Y, Q], -1)[s], p[s][..., :2]/2.2, c[s])


def anneau(c, d, R, r, seg=12, cote=5, etire=1.):
    """Tore de rayon R dont l'axe suit d."""
    t = np.linspace(0, 2*np.pi, seg, endpoint=False); a = np.linspace(0, 2*np.pi, cote, endpoint=False); e = np.stack([np.cos(t), np.sin(t)*etire], 1); n = np.stack([np.cos(t)*etire, np.sin(t)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    P = np.concatenate([(R*e[:, None]+n[:, None]*(r*np.cos(a))[None, :, None]), np.broadcast_to((r*np.sin(a))[None, :, None], (seg, cote, 1))], -1); return Piece().grille(P, fu=True, fv=True, tuile=1.).pose(vers(d), c)


def chaine(L, nom, a, b, mou, maillon=.92, r=.085):
    """Chaine pendue de a vers b ; mou = fleche au milieu, en metres."""
    t = np.linspace(0, 1, 200)[:, None]; P = a+(b-a)*t; P[:, 2] -= mou*4*(t*(1-t))[:, 0]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; pas = maillon-2.6*r; n = max(3, int(s[-1]/pas)); u = (np.arange(n)+.5)*s[-1]/n
    Q = np.stack([np.interp(u, s, P[:, k]) for k in range(3)], 1); D = np.gradient(Q, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); p = L(nom, 'fer rouille')
    for i in range(n):
        x = np.cross(D[i], UP); x = V(1, 0, 0) if np.linalg.norm(x) < .05 else x/np.linalg.norm(x); y = np.cross(D[i], x); g = .35+(i % 2)*np.pi/2+rng.normal(0, .16); w = x*np.cos(g)+y*np.sin(g)
        R = np.stack([np.cross(D[i], w), D[i], w], 1); q = anneau(V(0, 0, 0), UP, .235, r, 12, 5, maillon/2/.235*.86); p.plus(q.pose(R@np.linalg.inv(vers(UP)), Q[i]))
    return Q


def ferrure(L, v, c, d, h, jeu=.12, borne=1.75):
    """Bracelet de fer ajuste au corps ; renvoie son rayon."""
    d = d/np.linalg.norm(d); q = v-c; t = q@d; e = q-np.outer(t, d); l = np.linalg.norm(e, axis=1); m = (np.abs(t) < h/2) & (l < borne); c = c+(e[m].max(0)+e[m].min(0))/2*.9; q = v-c; t = q@d; e = q-np.outer(t, d); l = np.linalg.norm(e, axis=1); m = (np.abs(t) < h/2) & (l < borne); R = np.percentile(l[m], 97)+jeu
    pr = np.array([(R, -h/2), (R+.16, -h/2), (R+.2, -h/2+.08), (R+.2, h/2-.08), (R+.16, h/2), (R, h/2)]); Rb = vers(d); a = np.linspace(0, 2*np.pi, 40, endpoint=False); P = np.stack([pr[:, :1]*np.cos(a), pr[:, :1]*np.sin(a), np.broadcast_to(pr[:, 1:], (6, 40))], -1)
    p = L('Ferrures', 'fer rouille'); p.plus(Piece().grille(P, fu=True, fv=True, envers=True, tuile=1.).pose(Rb, c))
    for k in range(14): b = k*2*np.pi/14; p.plus(Piece().tourne((0, 0, 0), [(.1, 0), (.085, .06), (0, .09)], 7).pose(Rb@rot(UP, b)@rot([0, 1, 0], np.pi/2), c+Rb@V((R+.19)*np.cos(b), (R+.19)*np.sin(b), h*.28*(1 if k % 2 else -1))))
    return c, R+.2


def ancre(L, x, y, vise):
    z = H(x, y); o = V(x, y, z); d = vise-o; d /= np.linalg.norm(d); d = d+UP*.35; d /= np.linalg.norm(d); p = L('Ancres', 'fer rouille'); p.plus(Piece().tourne((0, 0, 0), [(.2, -.5), (.2, .1), (.32, .12), (.32, .24), (.15, .28), (.13, .5), (0, .52)], 9).pose(vers(d), o))
    e = o+d*.62; p.plus(anneau(e, np.cross(d, UP)+V(.01, 0, 0), .3, .07, 14, 6)); return e+d*.25


def chaines(L, v):
    """Quarante chaines, autant d'anneaux dans la roche."""
    cp, rp = ferrure(L, v, PG+(CG-PG)*.10, PG-CG, .95); cc, rc = ferrure(L, v, CG+(EG_-CG)*.16, CG-EG_, .9); cd, rd = ferrure(L, v, PD+(CD-PD)*.10, PD-CD, .95); ce, re = ferrure(L, v, CD+(ED_-CD)*.16, CD-ED_, .9)
    ck, rk = ferrure(L, v, M(-.62, .05, 17.3), M(.2, .1, 18.9)-M(-1.5, 0, 15.6), .9, .2, 2.5); ct, rt = M(-.9, 0, 6.3), 3.0; ca, ra = ferrure(L, v, AG+(KG_-AG)*.14, KG_-AG, .9); cb, rb = ferrure(L, v, AD+(KD_-AD)*.14, KD_-AD, .9)
    pr = np.array([[-.55, 0], [.55, 0], [.5, .18], [-.5, .18]]); t = np.linspace(0, 2*np.pi, 60, endpoint=False); q = np.array([M(-.9, 0, 6.3)+F*np.cos(x)*2.75+G*np.sin(x)*3.75 for x in t])
    pts = []
    for x, c0 in zip(t, q): d = F*np.cos(x)+G*np.sin(x); w = v[(np.abs(v[:, 2]-6.3) < .5)]-M(-.9, 0, 6.3); w = w[np.linalg.norm(w[:, :2], axis=1) < 4.6]; w = w[(w@d)/(np.linalg.norm(w[:, :2], axis=1)+1e-6) > .97]; k = (np.percentile(w@d, 95) if len(w) else 3.)+.1; pts.append((M(-.9, 0, 6.3), d, k))
    K = np.array([p[2] for p in pts]); K = np.maximum(K, (np.roll(K, 1)+np.roll(K, -1))/2); P = np.stack([np.stack([p[0]+p[1]*(k+e)+UP*z for z, e in ((-.5, 0), (-.5, .16), (.5, .16), (.5, 0))]) for p, k in zip(pts, K)]); L('Ferrures', 'fer rouille').grille(P, fu=True, fv=True, tuile=1.)
    plan = [
        ('Chaine_pg', cp, rp, [(3.7, 4.2), (5.6, 5.6), (8.4, 5.4), (11.2, 3.6), (12.6, .4), (12.9, -4.4), (3.7, -8.2), (3.9, 7.4)], .5),
        ('Chaine_cg', cc, rc, [(-4.2, 11.5), (-8.2, 10.4), (-6.2, 13.6)], .5),
        ('Chaine_pd', cd, rd, [(-34.8, 5.1), (-26.2, 2.6), (-35.8, 3.6), (-37.2, -.6), (-33.6, -4.8), (-24.2, 3.8), (-29.2, -5.6)], .35),
        ('Chaine_cd', ce, re, [(-23.4, 1.4), (-31.6, -8.4), (-26.4, -10.2)], .4),
        ('Chaine_cou', ck, rk, [(-26.6, .6), (-22.8, 4.4), (-19.6, 6.2), (-15.6, 7.2), (-12.2, 7.6), (-8.6, 8.4), (-23.8, 6.), (-17.2, 8.6)], .7),
        ('Chaine_taille', ct, 3.5, [(-10.2, 6.6), (-7.2, 5.4), (-23.6, -5.2), (-25.4, -8.4), (-12.6, 6.2)], .3),
        ('Chaine_ag', ca, ra, [(-2.3, -9.6), (-3., -20.6), (-7.6, -18.6)], .25), ('Chaine_ad', cb, rb, [(-16.4, -24.2), (-14.2, -31.), (-6.2, -28.4)], .25)]
    n, bouts = 0, {}
    for nom, c, R, A, mou in plan:
        for k, (x, y) in enumerate(A):
            o = V(x, y, H(x, y)); d = o-c; d /= np.linalg.norm(d)
            if nom == 'Chaine_taille': w = V(d[0], d[1], 0); w /= np.linalg.norm(w); i = int(np.argmax([p[1]@w for p in pts])); s = pts[i][0]+pts[i][1]*(K[i]+.2)
            else: s = c+d*(R+.05)
            e = ancre(L, x, y, s); L('Ferrures', 'fer rouille').plus(anneau(s, np.cross(d, UP)+V(0, .01, 0), .26, .07, 12, 5)); bouts[f'{nom}_{k}'] = chaine(L, nom, s+d*.2, e, mou*np.linalg.norm(e-s)/9); n += 1
    print('chaines', n); return bouts


from uzhrael_corps import EG as EG_, ED as ED_, KG as KG_, KD as KD_


def echafaudage(L):
    """Trois rampes en va-et-vient, puis le plancher dans la cage. Renvoie les garde-corps et les points de passage."""
    p, m, cd = L('Echafaudage', 'bois'), [], L('Cordes', 'toile'); z0 = float(hauteur(*M(14.4, -1.1, 0)[:2])); R0 = np.stack([F, G, Z], 1)
    def rampe(a0, za, a1, zb, b, w=1.36):
        n = int(np.hypot(a1-a0, zb-za)/.27); t = (np.arange(n)+.5)/n; u = M(a1, b, zb)-M(a0, b, za); lg = np.linalg.norm(u); u /= lg; R = np.stack([u, np.cross(np.cross(u, G), u) if False else G, np.cross(u, G)], 1); R[:, 2] = np.cross(R[:, 0], R[:, 1])
        for k in range(n):
            if k in (n//3+2,) and za > 5: continue
            c = M(a0+(a1-a0)*t[k], b+rng.normal(0, .02), za+(zb-za)*t[k]); p.bloc(c, (.25, w+rng.uniform(-.1, .12), .05), R@rot([0, 0, 1], rng.normal(0, .02)), b=.008, use=.008, s=k, tuile=1.5, fil=1)
        for s in (-1, 1): p.poutre(M(a0, b+s*.5, za-.12), M(a1, b+s*.5, zb-.12), .12, .16, s=int(abs(za)*9)+s)
    def palier(a0, a1, b0, b1, z, trou=()):
        n = int((a1-a0)/.27)
        for k in range(n):
            if k in trou: continue
            p.bloc(M(a0+(k+.5)*(a1-a0)/n, (b0+b1)/2+rng.normal(0, .03), z), (.25, b1-b0+rng.uniform(-.08, .16), .05), R0@rot([0, 0, 1], rng.normal(0, .015)), b=.008, use=.008, s=k+70, tuile=1.5, fil=1)
        for s in (b0+.2, b1-.2): p.poutre(M(a0-.1, s, z-.12), M(a1+.1, s, z-.12), .13, .16)
    z1, z2, z3 = 3.9, 7.2, 10.1; rampe(14.4, z0+.02, 5.1, z1, -1.1); palier(3.5, 5.1, -1.85, 1.1, z1); rampe(5.1, z1, 13., z2, .42); palier(13., 14.7, -1.85, 1.15, z2); rampe(13., z2, 4.6, z3, -1.1); palier(-3.1, 4.6, -1.8, 1.6, z3, (22,))
    sol = lambda a, b: float(hauteur(*M(a, b, 0)[:2]))
    for a, b, h in [(3.4, -1.95, z3+.9), (3.4, 1.2, z3+.9), (5.2, -1.95, z3+1.), (5.2, 1.2, 6.2), (9.2, -1.95, z3-.4), (9.2, 1.25, 6.7), (13.1, -1.95, z2+1.1), (13.1, 1.25, z2+1.1), (14.8, -1.95, z2+1.), (14.8, 1.25, z2+1.)]: p.poutre(M(a, b, sol(a, b)-.4), M(a+rng.normal(0, .06), b, h), .15, .15, s=int(a*7))
    for a, za, zb in ((3.4, .6, 3.6), (5.2, 1., 3.5), (9.2, 4.4, 5.3), (13.1, 3.4, 6.9), (14.8, 3.2, 6.9)): p.poutre(M(a, -1.95, za), M(a, 1.25, zb), .09, .12, s=int(za*5)); p.poutre(M(a, -1.95, zb), M(a, 1.25, zb), .1, .12)
    for b, L_ in ((-1.95, ((5.2, 9.2, 1., 8.2), (9.2, 13.1, 8.2, 3.))), (1.25, ((5.2, 9.2, 4., 1.), (9.2, 13.1, 1.4, 6.)))): [p.poutre(M(a, b, za), M(c, b, zc), .09, .12) for a, c, za, zc in L_]
    cote = np.linspace(0, 2*np.pi, 6)[:-1]; rond = np.stack([np.cos(cote), np.sin(cote)], 1)*.022
    def corde(P): cd.balaye(np.array(P), rond, tuile=.5, bouts=False)
    for h in (.55, 1.): u = np.linspace(0, 1, 12); corde([M(14.4-9.3*k, -1.88, z0+(z1-z0)*k+h-.12*np.sin(np.pi*k*3)**2) for k in u]); corde([M(5.1+7.9*k, 1.18, z1+(z2-z1)*k+h-.1*np.sin(np.pi*k*3)**2) for k in u]); corde([M(13-8.4*k, -1.88, z2+(z3-z2)*k+h-.1*np.sin(np.pi*k*3)**2) for k in u])
    # murs invisibles : (pied a, pied b, hauteur)
    for a0, b0, a1, b1, z in ((14.4, -1.9, 5.1, -1.9, 0), (14.4, -.36, 5.4, -.36, 0), (5.1, -1.95, 3.45, -1.95, z1-.2), (3.45, -1.95, 3.45, 1.2, z1-.2), (3.45, 1.2, 13., 1.2, z1-.2), (5.4, -.33, 12.7, -.33, z1-.2), (13., 1.25, 14.75, 1.25, z2-.2), (14.75, 1.25, 14.75, -1.95, z2-.2), (14.75, -1.95, 13., -1.95, z2-.2), (13., -1.9, 4.6, -1.9, z2-.2), (12.7, -.38, 4.6, -.38, z2-.2), (4.6, -1.9, 2.2, -2., z3-.2), (4.6, -.38, 4.6, 1.75, z3-.2), (4.6, 1.75, 2.2, 1.75, z3-.2)): m.append((M(a0, b0, z), M(a1, b1, z), 3.2 if z else 3.4))
    # restes des forgerons : etabli, masses, seau, copeaux de cuivre
    for k, (a, b) in enumerate(((3.6, 1.2), (3.2, 1.35))): L('Outils', 'fer').plus(Piece().bloc((0, 0, .09), (.34, .16, .17), b=.02, tuile=1.).pose(rot(UP, k*1.3+.4), M(a, b, z3+.03))); L('Outils_bois', 'bois').poutre(M(a, b, z3+.13), M(a-.9+.3*k, b-.15*k, z3+.06), .04, .045, tuile=1.)
    auberge.vaisselle(L, tuple(M(-1.7, -.35, z3+.03)), 'cruche', 3); auberge.vaisselle(L, tuple(M(-1.35, -.62, z3+.03)), 'bol', 5); auberge.ballot(L, tuple(M(-2.4, .9, z3+.03)), .24, 41, 'toile brune')
    return m, [M(14.8, -1.1, z0), M(9.7, -1.1, (z0+z1)/2), M(4.4, -1.1, z1), M(4.4, .42, z1), M(9, .42, (z1+z2)/2), M(13.8, .42, z2), M(13.8, -1.1, z2), M(9, -1.1, (z2+z3)/2), M(4, -1., z3), M(0, .2, z3), M(-1.7, .9, z3)], z3


def stele(L):
    """Dalle dressee de quatre metres, posee sur deux marches ; la face regarde la route."""
    x, y = 4.9, -38.; x += float(axe(y)); z = H(x, y); a = np.arctan2(-(axe(y)-x), 1e-9); f = V(-.86, -.51, 0); R = np.stack([np.cross(UP, -f), -f, UP], 1); p = Piece()
    for w, d, h, z0 in ((3.1, 1.9, .3, -.12), (2.5, 1.35, .26, .18)): p.bloc((0, 0, z0+h/2), (w, d, h), b=.05, use=.03, s=int(w*7), tuile=1.4)
    zs = np.r_[.4, .55, np.linspace(.8, 3.6, 16), 3.85, 4.1]; W = np.interp(zs, [.4, 3.6, 4.1], [.98, .86, .70]); D = np.interp(zs, [.4, 3.6, 4.1], [.30, .24, .16]); t = np.linspace(0, 2*np.pi, 56, endpoint=False); c, s = np.cos(t), np.sin(t); e = (np.abs(c)**9+np.abs(s)**9)**(-1/9)
    P = np.stack([W[:, None]*c*e, D[:, None]*s*e, np.broadcast_to(zs[:, None], (len(zs), 56))], -1); ec = np.clip(fbm(P*[1, .4, 1], 1.7, 4, 61)-.18, 0, 1)*lisse(.45, .95, np.abs(P[..., 0]/W[:, None])); P[..., :2] *= (1-ec*.55)[..., None]; P[-1, :, 2] += .16*fbm(P[-1], 2.2, 3, 62); p.grille(P, fv=True, envers=True, tuile=1.4); p.grille(np.stack([P[-1], np.broadcast_to(P[-1].mean(0), P[-1].shape)]), fv=True, envers=True, tuile=1.4)
    q = Piece()
    for s in (-1, 1): q.bloc((s*.80, -.285, 2.2), (.05, .03, 3.0), b=.008, use=.004)
    q.bloc((0, -.262, 3.62), (1.62, .03, .05), b=.008, use=.004); q.bloc((0, -.30, .74), (1.62, .03, .05), b=.008, use=.004); L('Stele', 'pierre claire').plus(p.pose(R, (x, y, z))); L('Stele_cuivre', 'cuivre').plus(q.pose(R, (x, y, z)))
    for k in range(14): b = rng.uniform(-1.3, 1.3); d = rng.uniform(.95, 1.5); g = V(x, y, 0)+f*d+R[:, 0]*b; auberge.chandelle(L, (g[0], g[1], H(g[0], g[1])-.005), rng.uniform(.03, .1), rng.uniform(.014, .024), k)
    return dict(c=(V(x, y, z+2.2)+f*.272).tolist(), n=f.tolist(), u=[0, 0, 1])


def cendreur(L):
    """Feu eteint, epee plantee et fourreau appuye sur une pierre."""
    y = -21.; x = float(axe(y))+4.6; z = H(x, y); p = V(x, y, z)
    for k in range(9): a = k*2*np.pi/9; q = p+V(.62*np.cos(a), .62*np.sin(a), 0); L('Rochers', 'roche').plus(rocher(rng, rng.uniform(.13, .2), 10).pose(None, (q[0], q[1], H(q[0], q[1])+.03)))
    for k in range(6): a = rng.uniform(0, 6.28); d = V(np.cos(a), np.sin(a), 0); L('Buches', 'bois brule').poutre(p+d*.42+UP*.04, p-d*.1+UP*.17, .07, .07, use=.02, s=k, tuile=.8)
    t = np.linspace(0, 2*np.pi, 28, endpoint=False); r = np.array([.0, .2, .42, .58]); P = np.stack([x+r[:, None]*np.cos(t), y+r[:, None]*np.sin(t), z+np.array([.07, .055, .03, -.02])[:, None]+0*t], -1); L('Cendre', 'cendre').grille(P, fv=True, envers=True)
    # epee, fichee en terre
    b = Piece(); zs = np.array([-.25, .1, .6, .98]); w = np.array([.028, .034, .038, .040]); n = np.array([[-1, 0], [-.35, .13], [0, .15], [.35, .13], [1, 0], [.35, -.13], [0, -.15], [-.35, -.13]]); b.grille(np.stack([n[None, :, 0]*w[:, None], n[None, :, 1]*w[:, None]*.9, np.broadcast_to(zs[:, None], (4, 8))], -1), fv=True, envers=True, tuile=.6)
    b.poutre((-.16, 0, 1.0), (.16, 0, 1.0), .028, .034, use=.001, tuile=.5); b.tourne((0, 0, 1.245), [(0, -.03), (.03, -.02), (.036, 0), (.03, .02), (0, .03)], 12, .5); g = Piece().tourne((0, 0, 0), [(.017, 1.015), (.02, 1.06), (.016, 1.13), (.018, 1.2), (.014, 1.225)], 10, .4)
    Rq = rot((.4, 1, 0), .13); o = V(x-1.05, y+.55, 0); o[2] = H(o[0], o[1]); L('Epee', 'fer').plus(b.pose(Rq, o)); L('Epee_cuir', 'cuir').plus(g.pose(Rq, o))
    c = V(x-.2, y-1.35, 0); c[2] = H(c[0], c[1]); L('Rochers', 'roche').plus(rocher(rng, .52, 16).pose(None, c+UP*.12)); f = Piece(); zs = np.linspace(0, .98, 10); m = np.linspace(0, 2*np.pi, 14, endpoint=False); f.grille(np.stack([.052*np.cos(m)[None]*np.interp(zs, [0, .06, 1], [.4, .85, 1.05])[:, None], .02*np.sin(m)[None]+0*zs[:, None], np.broadcast_to(zs[:, None], (10, 14))], -1), fv=True, envers=True, tuile=.6)
    d = V(.05, .42, .9); d /= np.linalg.norm(d); Rf = vers(d, V(1, 0, 0)); Rf = np.stack([np.cross(d, V(-1, .1, 0))/np.linalg.norm(np.cross(d, V(-1, .1, 0))), np.zeros(3), d], 1); Rf[:, 1] = np.cross(Rf[:, 2], Rf[:, 0]); o = c+V(-.45, -.35, 0); o[2] = H(o[0], o[1])-.02; L('Epee_cuir', 'cuir').plus(f.pose(Rf, o)); L('Epee', 'fer').plus(Piece().tourne((0, 0, 0), [(.056, -.03), (.058, 0), (.056, .02)], 16, .5, ecrase=.42).pose(Rf, o+d*.98))
    return dict(bouche=(o+d*1.0).tolist(), axe=d.tolist(), large=Rf[:, 0].tolist(), n=Rf[:, 1].tolist())


def camp(L):
    rng.normal(size=4); rng.uniform(size=180)   # conserve la suite du tirage pour le reste du lieu
    return abri.abri(L, ABRI, H, hauteur, sys.argv[1])


def sommet(L):
    """Pierre levee plus vieille que les chaines et sa vasque d'eau de pluie."""
    x, y = -24.6, 21.6; z = H(x, y); f = V(.60, -.80, 0); R = np.stack([np.cross(UP, -f), -f, UP], 1); zs = np.r_[-.3, 0, np.linspace(.2, 1.7, 9), 1.86, 1.95]; t = np.linspace(0, 2*np.pi, 40, endpoint=False); r = np.interp(zs, [-.3, .4, 1.5, 1.86, 1.95], [.62, .58, .47, .28, .02]); P = np.stack([r[:, None]*np.cos(t), .24*r[:, None]/.5*np.sin(t), np.broadcast_to(zs[:, None], (len(zs), 40))], -1)
    P[..., :2] *= (1+.10*fbm(P, 1.1, 3, 91)+.03*fbm(P, 5, 2, 92))[..., None]; P[..., 1] = np.where(P[..., 1] < 0, np.maximum(P[..., 1], -.20+.012*fbm(P, 3, 2, 93)), P[..., 1]); L('Pierre_sommet', 'roche').plus(Piece().grille(P, fv=True, envers=True, tuile=1.4).pose(R@rot([1, 0, 0], -.05), (x, y, z)))
    c = V(x, y, 0)+f*1.55+R[:, 0]*.95; c[2] = H(c[0], c[1]); t = np.linspace(0, 2*np.pi, 44, endpoint=False); pr = np.array([(.86, -.3), (.88, .14), (.80, .25), (.66, .24), (.55, .10), (.3, .02), (0, 0)]); g = 1+.09*fbm(np.stack([np.cos(t), np.sin(t), 0*t], -1), 1.3, 3, 94); P = np.stack([pr[:, :1]*np.cos(t)*g, pr[:, :1]*np.sin(t)*g*.86, np.broadcast_to(pr[:, 1:], (7, 44))+.02*bruit(np.stack([np.cos(t), np.sin(t), 0*t], -1), 4)*(pr[:, 1:] > .1)], -1); L('Vasque', 'roche').plus(Piece().grille(P, fv=True, envers=True, tuile=1.4).pose(None, c))
    q = np.array([0, .66]); P = np.stack([q[:, None]*np.cos(t)*g, q[:, None]*np.sin(t)*g*.86, .18+0*q[:, None]*t], -1); L('Vasque_eau', 'eau').plus(Piece().grille(P, fv=True).pose(None, c))
    for k in range(7): a = k*2*np.pi/7+.4; d = 3.1+rng.uniform(-.2, .3); g = V(SENTIER[-1][0]+d*np.cos(a), SENTIER[-1][1]+d*np.sin(a), 0); (np.linalg.norm(CHEMIN[:-6, :2]-g[:2], axis=1).min() < 1.5) or L('Rochers', 'roche').plus(rocher(rng, rng.uniform(.4, .7), 14).pose(rot(UP, a), (g[0], g[1], H(g[0], g[1])+.1)))
    return dict(c=(V(x, y, z+1.12)+f*.2).tolist(), n=(R@rot([1, 0, 0], -.05)@V(0, -1, 0)).tolist(), u=(R@rot([1, 0, 0], -.05)@UP).tolist())


def semis(L):
    """Eboulis au pied du pic, herbe rase au bord de la route."""
    n = 0
    for _ in range(420):
        x, y = rng.uniform(-50, 24), rng.uniform(-60, 62); al = abs(x-float(axe(y))); q = V(x, y, 0)-B; a, b = q@F, q@G; ds = np.linalg.norm(CHEMIN[:, :2]-[x, y], axis=1).min()
        if al < 3 or ds < 1.9 or (a > -4 and a < 24 and abs(b) < 9) or np.hypot(x-7, y+4.5) < 6.5 or np.hypot(x-ABRI[0], y-ABRI[1]) < 3 or np.hypot(x-4.6-float(axe(-21.)), y+21) < 3 or np.hypot(x-4.9-float(axe(-38.)), y+38) < 3: continue
        z = H(x, y)
        if z > 27 or (z > 3 and rng.random() < .7): continue
        r = rng.uniform(.18, .5)*(1+2.2*(rng.random() < .16)); L(f'Rochers_{int((y+60)//41)}', 'roche').plus(rocher(rng, r, 9 if r < .5 else 14).pose(rot(UP, rng.uniform(0, 6)), (x, y, z+r*.12))); n += 1
        if n > 210: break
    m = 0
    for _ in range(4200):
        y = rng.uniform(-72, 74); al = rng.choice([-1, 1])*(2.9+rng.exponential(5.)); x = float(axe(y))+al
        if abs(al) > 22 or fbm(V(x, y, 0), .2, 2, 77) < .02: continue
        z = H(x, y); q = V(x, y, 0)-B
        if z > 1.9 or (q@F > -4 and q@F < 21 and abs(q@G) < 8) or np.hypot(x-ABRI[0], y-ABRI[1]) < 1.9 or np.hypot(x-4.6-float(axe(-21.)), y+21) < 1.2: continue
        k = rng.integers(6, 10); g = rng.uniform(0, 6.28, k); l = rng.uniform(.12, .36, k); o = rng.normal(0, .08, (k, 2)); d = np.stack([np.cos(g), np.sin(g)], 1); w = np.stack([-d[:, 1], d[:, 0]], 1)*.011; P0 = np.c_[x+o[:, 0], y+o[:, 1], np.full(k, z-.02)]; P1 = P0+np.c_[d*l[:, None]*.2, l*.6]; P2 = P0+np.c_[d*l[:, None]*.62, l*.86]; W = np.c_[w, np.zeros(k)]
        q = np.concatenate([np.stack([P0-W, P0+W, P1+W*.8, P1-W*.8], 1), np.stack([P1-W*.8, P1+W*.8, P2, P2], 1)]); c = np.zeros((2*k, 4, 3)); c[..., 0] = 1; c[..., 1] = rng.random(); c[:k, 2:, 2] = .62; c[k:, :2, 2] = .62; c[k:, 2:, 2] = 1; L(f'Herbe_{int((y+72)//37)}', 'herbe').quads(q, np.zeros((2*k, 4, 2)), c); m += 1
    print('rochers', n, 'touffes', m)


if __name__ == '__main__':
    S = sys.argv[1]; v = np.load(S+'/dieu.npz')['v']; L = Lot(); relief(L); semis(L); R = {}
    R['stele'] = stele(L); R['fourreau'] = cendreur(L); R['lange'] = camp(L); R['sommet'] = sommet(L); murs, passage, z3 = echafaudage(L)
    C = Lot(); bouts = chaines(C, v)
    for y, a in ((-50., 1.3), (47., .9)): x = float(axe(y))+(5.4 if y < 0 else -5.2); L('Arbres', 'ecorce').plus(route.arbre(np.random.default_rng(int(y+90)), 5.2, .17).pose(rot(UP, a), (x, y, H(x, y))))
    route.charrette(L, float(axe(-9.))+5.6-1.2, -13.2, 1.9)
    bornes = [route.borne(L, y, s, k) for k, (y, s) in enumerate([(-58, 1), (-30, -1), (14, 1), (34, 1), (54, 1)])]
    t = .5*np.arange(len(CHEMIN)); D = np.gradient(CHEMIN[:, :2], axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); n = np.stack([-D[:, 1], D[:, 0]], 1); bord = []
    for s in (-1, 1): bord.append([(CHEMIN[i, 0]+s*1.55*n[i, 0], CHEMIN[i, 1]+s*1.55*n[i, 1], CHEMIN[i, 2]) for i in range(7 if s > 0 else 7, len(CHEMIN)-7, 4)])
    for i in range(3): pass
    c = SENTIER[-1]; a0 = np.arctan2(*(CHEMIN[-8, :2]-c[:2])[::-1]); bord.append([(c[0]+3.0*np.cos(a), c[1]+3.0*np.sin(a), c[2]) for a in np.linspace(a0+.55, a0+2*np.pi-.55, 16)])
    R['sentier'] = CHEMIN[::4].tolist(); R['bords'] = [dict(p=np.array(b).tolist()) for b in bord]; R['murs'] = [dict(a=a.tolist(), b=b.tolist(), h=h) for a, b, h in murs]; R['passage'] = [p.tolist() for p in passage]; R['plancher'] = z3
    np.savez(S+'/chaines_pts.npz', p=np.concatenate(list(bouts.values())), n=np.concatenate([[k]*len(b) for k, b in bouts.items()]))
    q = bouts['Chaine_pd_0']; R['priere'] = dict(c=q[-3].tolist(), d=(q[-4]-q[-2]).tolist()); ys = np.arange(-84, 100, 1.); R['axe'] = [(float(axe(y)), float(y), H(axe(y), y)) for y in ys]
    R['lucernes'] = [(*route.au_bord(y, s)[:2], H(*route.au_bord(y, s)[:2]), route.au_bord(y, s)[2]) for y, s in ((-66, -1), (-47, 1), (-27, -1), (8, 1), (24, 1), (44, 1), (64, -1))]
    R['bornes'] = bornes; R['paume'] = M(0, 0, 0).tolist()
    R['forgeron'] = dict(p=M(-2.35, -1.05, z3+.03).tolist(), d=(F*.9+G*.45).tolist()); R['aveu'] = dict(vise=M(-3.4, 1.55, 11.65).tolist(), de=M(-.6, 1.2, 11.65).tolist())
    L.ecrit(S+'/pic.vmsh'); C.ecrit(S+'/chaines.vmsh', 50.); json.dump(R, open(sys.argv[2], 'w'))
    w = [(np.concatenate(p.q), nom, mat) for (nom, mat), p in list(L.o.items())+list(C.o.items()) if mat != 'herbe']; teinte = dict(sol=(.22, .2, .17), roche=(.25, .24, .23), bois=(.35, .22, .12), toile=(.5, .45, .35)); q = np.concatenate([a for a, _, _ in w]); c = np.concatenate([np.repeat([teinte.get(m, (.45, .3, .22) if 'rouille' in m else (.4, .4, .4))], len(a)*4, 0) for a, _, m in w]); np.savez(S+'/pic.npz', v=q.reshape(-1, 3), q=np.arange(len(q)*4).reshape(-1, 4), c=c)
