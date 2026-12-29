"""Abri de fortune du Pic : branches fourchues liees a la corde, bache simulee, litiere, berceau, lange sur une corde."""
import os
import subprocess
import numpy as np
import auberge
import bache
from forme import Piece, UP, fbm, rocher, rot

V = lambda *a: np.array(a, float)
BLENDER = 'C:/Program Files/Blender Foundation/Blender 5.1/blender.exe'
w = np.linspace(0, 2*np.pi, 7)[:-1]; ROND = np.stack([np.cos(w), np.sin(w)], 1)
faite = lambda x: (-.1+.05*np.sin(np.asarray(x)*1.3), 2.36-.05*np.cos(np.asarray(x)*.9))
COINS = [(-1.72, -1.76, 2.1), (1.74, -1.7, 2.2)]


def branche(p, a, b, r0, r1, g, tors=.05, fourche=0., haut=UP):
    """Branche torse, noueuse, amincie vers le haut ; fourche : longueur des deux bras en tete."""
    a, b = np.asarray(a, float), np.asarray(b, float); n = max(6, int(np.linalg.norm(b-a)/.16)); t = np.linspace(0, 1, n); s = g.uniform(0, 90); o = np.stack([fbm(np.stack([t*2.2, 0*t+s+k*7, 0*t], -1), 1., 3, k+1) for k in range(3)], 1)*np.sin(np.pi*t)[:, None]*tors*4
    k = np.linspace(0, 2*np.pi, 10)[:-1]; pr = np.stack([np.cos(k), np.sin(k)], 1)*(1+.10*np.sin(k*3+s))[:, None]; p.balaye(a+(b-a)*t[:, None]+o, pr, (r0+(r1-r0)*t)*(1+.09*np.sin(t*23+s)), tuile=.5, haut=haut)
    if fourche:
        for e in (-1, 1): d = V(.1*e, .55*e, .85); p.balaye([b-UP*.05, b+d*fourche*.5, b+d*fourche], pr, [r1*.95, r1*.8, r1*.55], tuile=.5)


def lier(L, c, axe, r, g, tours=5):
    """Corde enroulee autour d'un assemblage."""
    ax = np.asarray(axe, float)/np.linalg.norm(axe); x = np.cross(ax, V(.31, .87, .2)); x /= np.linalg.norm(x); y = np.cross(ax, x); a = np.linspace(0, 2*np.pi*tours, tours*11); L('Liens', 'toile').balaye(np.asarray(c)+(x*np.cos(a)[:, None]+y*np.sin(a)[:, None])*(r+.004*np.sin(a*.37))[:, None]+ax*np.linspace(-.035, .035, len(a))[:, None], ROND*.007, tuile=.3)
    q = np.asarray(c)+x*r; L('Liens', 'toile').balaye([q, q+V(.02, -.02, -.06), q+V(.01, -.035, -.17+g.uniform(-.04, .04))], ROND*.006, tuile=.3)


def corde(L, a, b, mou=.04, r=.008): t = np.linspace(0, 1, 16)[:, None]; a, b = np.asarray(a, float), np.asarray(b, float); L('Cordes', 'toile').balaye(a+(b-a)*t-UP*mou*np.sin(np.pi*t), ROND*r, tuile=.3, bouts=False)


def abri(L, lieu, H, hauteur, D):
    c = V(*lieu, 0); c[2] = H(*lieu); R = rot(UP, -.32); W = lambda x, y, z: c+R@V(x, y, z); g = np.random.default_rng(4117); S = lambda x, y: hauteur(c[0]+R[0, 0]*np.asarray(x)+R[0, 1]*np.asarray(y), c[1]+R[1, 0]*np.asarray(x)+R[1, 1]*np.asarray(y))-c[2]; sol = lambda x, y: W(x, y, float(S(x, y)))
    if not os.path.exists(D+'/bache.npz'):
        bache.tomber(D+'/bache0.npz', 3.7, 1.72, 3.0, faite, COINS, S); d = os.path.abspath(D).replace('\\', '/'); r = subprocess.run([BLENDER, '-b', '--factory-startup', '-P', 'bache_sim.py', '--', d+'/bache0.npz', d+'/bache.npz', '80'], capture_output=True, text=True); print([l for l in r.stdout.splitlines() if 'BACHE' in l or 'Error' in l])
    B = np.load(D+'/bache.npz'); P0 = B['P']; nu, nv, _ = P0.shape; u, v = np.meshgrid(np.arange(nu)*.055, np.arange(nv)*.055, indexing='ij'); q = np.stack([u, v, 0*u], -1)
    # toile : ourlets effiloches, une dechirure le long d'une couture, deux trous uses
    f = fbm(q, 1.1, 4, 72)-.62; f = np.maximum(f, .05-.09*(1+fbm(q, 2.6, 3, 74))*0+(.045*(1+fbm(q, 3., 3, 75))-np.minimum(v, u.max()-u))*3-.05); f = np.maximum(f, (.05*(1+2*fbm(q, 2.2, 3, 76))-(v.max()-v))*3); f = np.maximum(f, (.03+.045*fbm(q, 5, 2, 77)-np.abs(u-2.62-.03*np.sin(v*9)))*3*(np.abs(v-3.) < .62)-1.*(np.abs(v-3.) >= .62))
    f -= .5*np.exp(-(np.minimum(np.hypot(u, v), np.hypot(u-u.max(), v))/.14)**2)   # les coins attaches restent entiers
    P, m = bache.dechirer(P0, f); N = bache.normales(P); X = P@R.T+c; NX = N@R.T; uv = np.stack([u, v], -1)*.9
    for e in (0, 1): L('Abri_toile', 'toile').grille(X-NX*.005*e, uv, envers=bool(e), masque=m)
    for i0, k0, a, b, mat in ((12, 40, 9, 7, 'toile brune'), (44, 14, 8, 9, 'lin'), (30, 52, 10, 8, 'toile brune')):   # pieces cousues
        i, k = np.meshgrid(np.linspace(0, a, 14), np.linspace(0, b, 12), indexing='ij'); t = g.uniform(-.25, .25); I = i0+i*np.cos(t)-k*np.sin(t)+.07*np.sin(k*1.9); K = k0+i*np.sin(t)+k*np.cos(t)+.07*np.sin(i*2.3); Q = bache.prendre(X, I, K); M = bache.prendre(NX, I, K); L('Pieces', mat).grille(Q+M*.011, np.stack([i, k], -1)*.055*1.3); L('Pieces', mat).grille(Q-M*.015, np.stack([i, k], -1)*.055*1.3, envers=True)
        bd = [(0, j) for j in np.linspace(.4, b-.4, 9)]+[(a, j) for j in np.linspace(.4, b-.4, 9)]+[(j, 0) for j in np.linspace(.4, a-.4, 9)]+[(j, b) for j in np.linspace(.4, a-.4, 9)]
        for x, y in bd:   # points de couture
            dx, dy = ((.45, .15) if x in (0, a) else (.15, .45)); z = [bache.prendre(X, *(np.array([i0+(x+s*dx)*np.cos(t)-(y+s*dy)*np.sin(t)+.07*np.sin(y*1.9)]), np.array([k0+(x+s*dx)*np.sin(t)+(y+s*dy)*np.cos(t)+.07*np.sin(x*2.3)]))[:2])[0] for s in (-1, 0, 1)]; n = bache.prendre(NX, np.array([i0+x]), np.array([k0+y]))[0]; L('Coutures', 'toile').balaye([z[0]+n*.004, z[1]+n*.017, z[2]+n*.004], ROND[::2]*.0028, tuile=.2, bouts=False)
    L('Ourlet', 'toile').balaye(X[:, 1]+NX[:, 1]*.0, ROND*.009, tuile=.3)
    for i, k in B['lest']: r = g.uniform(.11, .17); z = X[i, k]; L('Lest', 'pierre').plus(rocher(g, r, 9).pose(rot(UP, g.uniform(0, 6)), z+UP*r*.45))
    for s in (0, -1): q = X[s, 0]; h = W(*COINS[s])+R@V(.045 if s else -.045, -.035, .02); L('Ourlet', 'toile').balaye([X[s, 1], q, (q+h)/2-UP*.008, h], ROND*.011, tuile=.3)
    # ossature : deux fourches, une perche, deux perches d'auvent
    b = L('Abri_bois', 'ecorce'); xs = np.linspace(-2.2, 2.15, 6); fy, fz = faite(xs); pe = np.array([W(x, y, z-.045) for x, y, z in zip(xs, fy, fz)])
    for i in range(1): branche(b, pe[0], pe[-1], .046, .036, g, 0.)
    for s in (-1, 1):
        y, z = faite(s*1.84); branche(b, sol(s*1.98, .06)-UP*.3, W(s*1.84, y, z-.11), .062, .047, g, .045, .2); lier(L, W(s*1.84, y, z-.05), R@V(.2, .1, 1), .066, g)
        q = V(*COINS[(s+1)//2]); branche(b, sol(q[0]+s*.12, q[1]-.1)-UP*.25, W(q[0]+s*.045, q[1]-.035, q[2]+.14), .042, .029, g, .05); lier(L, W(q[0]+s*.045, q[1]-.035, q[2]-.01), R@V(0, 0, 1), .038, g, 4)
        k = sol(q[0]+s*.85, q[1]-1.05); branche(b, k-UP*.2+R@V(-s*.03, .05, 0), k+UP*.2+R@V(s*.05, -.07, 0), .02, .017, g, 0.); corde(L, W(q[0]+s*.045, q[1]-.035, q[2]), k+UP*.13, .06)
    # claie de branches adossee du cote du vent
    for k in range(13): y = -.75+.17*k+g.normal(0, .04); z = 2.2-.62*max(0, y-.05)*1.5-.5*max(0, -.1-y); branche(L('Claie', 'ecorce'), sol(-2.55+g.normal(0, .1), y+g.normal(0, .07))-UP*.08, W(-1.98+g.normal(0, .05), y*.75, max(.7, z)+g.uniform(-.05, .3)), g.uniform(.018, .03), .009, g, .06)
    for z in (.55, 1.15): branche(L('Claie', 'ecorce'), W(-2.42+.24*z, -.85, z), W(-2.42+.24*z, 1.4-.4*z, z+.05), .02, .013, g, .06)
    # litiere, ballots, berceau, foyer mort
    for k in range(150): a = g.uniform(0, 3.1); x, y = g.uniform(-1.5, .25), g.uniform(-.25, .75); p = sol(x, y)+UP*g.uniform(.02, .1); d = V(np.cos(a), np.sin(a), g.normal(0, .12))*g.uniform(.1, .2); L('Paille', 'paille').poutre(p-d, p+d, .009, .009, use=.001, n=2)
    n = 30; X1, Y1 = np.meshgrid(np.linspace(-.85, .85, n), np.linspace(-.42, .42, 18), indexing='ij'); q = np.stack([X1, Y1, 0*X1], -1); Z1 = .11*(1-np.maximum(np.abs(X1)/.87, np.abs(Y1)/.44)**6)+.035*fbm(q, 2.6, 3, 5)+.02*np.sin(Y1*19+4*fbm(q, 1.3, 2, 6)); T = np.stack([X1-.62, Y1+.25, Z1], -1); T[..., 2] += S(T[..., 0], T[..., 1]); L('Litiere', 'toile brune').grille(T@R.T+c, q[..., :2]*1.4)
    for k in range(3): auberge.ballot(L, tuple(sol(-1.55+.5*k, .92)+UP*.02), .17+.03*k, 80+k, 'toile brune' if k % 2 else 'toile')
    q = Piece()
    for s in (-1, 1): q.bloc((0, s*.2, .28), (.78, .022, .26), rot([1, 0, 0], -s*.22), b=.005, use=.004, tuile=1.2, fil=0); q.bloc((s*.38, 0, .3), (.024, .44, .36), b=.006, use=.004, tuile=1.2, fil=1); q.poutre((s*.34, -.27, .07), (s*.34, .27, .07), .05, .05, arc=.05)
    q.bloc((0, 0, .16), (.76, .34, .02), b=.004, tuile=1.2, fil=0); L('Berceau', 'bois').plus(q.pose(R@rot(UP, .35), sol(1.02, .12)))
    for k in range(9): a = k*.698+g.normal(0, .08); r = g.uniform(.07, .1); L('Foyer_abri', 'pierre').plus(rocher(g, r, 8).pose(rot(UP, a), sol(.95+.3*np.cos(a), -1.05+.3*np.sin(a))+UP*r*.35))
    a, r = np.meshgrid(np.linspace(0, 2*np.pi, 19), np.linspace(0, .27, 6), indexing='ij'); x, y = .95+r*np.cos(a), -1.05+r*np.sin(a); L('Cendres_abri', 'cendre').grille(np.stack([x, y, S(x, y)+.05*(1-(r/.3)**2)+.006], -1)@R.T+c, np.stack([x, y], -1)*2)
    for k in range(5): a = g.uniform(0, 6.3); d = V(np.cos(a), np.sin(a), .12)*g.uniform(.1, .2); p = sol(.95, -1.05)+UP*.07; branche(L('Tisons', 'charbon'), p-d, p+d*.6, .022, .014, g, .03)
    auberge.vaisselle(L, tuple(sol(.42, -.62)+UP*.005), 'bol', 7)
    # corde tendue d'une perche a l'autre, et le lange
    a, d = V(COINS[0][0], COINS[0][1], 1.53), V(1.86, -.02, 1.5); corde(L, W(*a), W(*d), .1); t = (d-a)/np.linalg.norm(d-a); t[2] = 0; t /= np.linalg.norm(t); n = V(t[1], -t[0], 0); o = a+(d-a)*.42; o[2] = 1.335
    u, v = np.meshgrid(np.linspace(-.36, .36, 30), np.linspace(-.09, .78, 28), indexing='ij'); dv = np.maximum(v, 0); tb = np.where(v < 0, .012, 0); off = (.014*np.sin(u*24+1.)+.012*np.sin(u*11+2.))*(.25+dv)+.01; zz = o[2]+.075-np.abs(v)-.075*(v >= 0)*0+.010*np.sin(u*9)-.02*np.sin((u+.36)/.72*np.pi)
    Q = o+t*u[..., None]*(1-.05*dv[..., None])+n*(off-tb*1.6)[..., None]; Q[..., 2] = zz-.0; fm = .018*(1+1.5*fbm(np.stack([u, v, 0*u], -1), 6, 3, 9))-(.78-v); QL, ml = bache.dechirer(Q, fm)
    for e in (0, 1): L('Lange', 'lin').grille((QL-n*.004*e)@R.T+c, np.stack([u, v], -1)*1.6, envers=not e, masque=ml)
    k = o+n*.022; k[2] = .945; return dict(c=(R@k+c).tolist(), n=(R@n).tolist(), u=[0, 0, 1], centre=c.tolist())
