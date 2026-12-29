"""Uzhrael enchaine : fibres, cicatrices d'eclair et chevelure posees sur le corps. Usage : python uzhrael.py finesse(dieu|loin|choc)"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from forme import Lot, bruit, fbm, lisse
from uzhrael_corps import M, T, MEMBRES, TETE, RT, UT, PG, PD, B, F, G, Z

D = 'sortie/pic/'


def normales(v, q):
    n = np.cross(v[q[:, 2]]-v[q[:, 0]], v[q[:, 3]]-v[q[:, 1]]); s = np.stack([np.bincount(q.ravel(), np.repeat(n[:, i], 4), len(v)) for i in range(3)], 1)
    return s/(np.linalg.norm(s, axis=1, keepdims=True)+1e-9)


def crete(p, f, s): return 1-np.abs(bruit(p, f, s))*2


def fibres(v):
    """Relief en brins le long des os, melange aux articulations."""
    W, H = [], []
    for i, (a, b) in enumerate(MEMBRES):
        d = b-a; L = np.linalg.norm(d); d = d/L; t = (v-a)@d; e = np.linalg.norm(v-a-np.clip(t, 0, L)[:, None]*d, axis=1); W.append(np.exp(-e/.45)); tr = i == 8
        p = v-np.outer(t, d)*(1-(.55 if tr else .11)); p = p+np.stack([bruit(v, .22, 40+k) for k in range(3)], 1)*.55
        H.append(crete(p, .62, 3)*.13+crete(p, 1.45, 4)*.075+crete(p, 3.1, 5)*.03)
    W = np.array(W)+1e-9; W /= W.sum(0); return (W*np.array(H)).sum(0)


def raides(v, q, n):
    """Relief final, attenue sur la tete, la paume et l'interieur de la cage."""
    tete = np.linalg.norm((v-T(.05, 0, .45))/UT, axis=1); lo = (v-B); a, b, z = lo@F, lo@G, v[:, 2]
    f = lisse(.42, .8, tete); cage = (np.abs(b) < 3.4) & (a < 2) & (a > -4) & (z > 8.3) & (z < 15.9) & ((n@F*(a+.9)+n@G*b) < 0)
    h = fibres(v)*np.where(cage, .45, f*.85+.15)+fbm(v, 1.1, 3, 9)*.05*f+fbm(v, 4.5, 2, 12)*.014
    pl = np.linalg.norm((v-np.array([6.9, -2.2, 3.05]))/np.array([2., 1.6, .7]), axis=1); h = h*(.25+.75*lisse(.8, 1.4, pl))
    return v+n*h[:, None], cage


def cicatrices(v, q, cage):
    """Figures de Lichtenberg : plus courts chemins sur la peau, a cout tire au hasard."""
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]], q[:, [0, 2]], q[:, [1, 3]]]); lg = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); rng = np.random.default_rng(3); mi = (v[e[:, 0]]+v[e[:, 1]])/2
    cout = lg*np.exp(1.5*bruit(mi, .9, 21)+1.1*bruit(mi, 2.6, 22)+rng.uniform(0, .9, len(e)))*np.where(cage[e[:, 0]], 6, 1); g = coo_matrix((cout, (e[:, 0], e[:, 1])), (len(v), len(v))).tocsr()
    c = np.zeros(len(v))
    for o, portee, nb in ((M(1.2, 3.6, 13.5), 15, 90), (M(1.2, -3.6, 13.), 15, 80), (PG+Z*.8, 8, 36), (PD, 9, 34), (M(4.5, 3.4, 7.4), 8, 34)):
        i = np.linalg.norm(v-o, axis=1).argmin(); d, pr = dijkstra(g, False, i, return_predecessors=True); r = np.linalg.norm(v-v[i], axis=1)
        for j in rng.choice(np.nonzero((r < portee) & (r > 1.5) & np.isfinite(d))[0], nb):
            while j != i and j >= 0: c[j] += 1; j = pr[j]
    x = np.where(c > 0, np.clip(.45+.18*np.log1p(c), 0, 1), 0); vo = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(v), len(v))).tocsr(); vo = vo+vo.T
    y = np.asarray(vo.multiply(0+(vo > 0)).tocsr()@x)/np.maximum(np.asarray(vo.sum(1)).ravel(), 1)
    return np.maximum(x, y*.8)


def meche(L, p, d, lg, r, rng, colle, seg=11, cote=5, tenue=.62, poids=.55):
    """Meche mouillee : suit le crane, puis pend ; tenue = part de la direction gardee a chaque pas."""
    pts = [np.array(p)]; d = np.array(d, float); d /= np.linalg.norm(d); pas = lg/seg; ph = rng.uniform(0, 9)
    for k in range(seg):
        g = min(1, (k+1)/4) if tenue > .7 else 1; d = d*(1-(1-tenue)*g)+np.array([0, 0, -poids*g])+np.array([np.sin(ph+k*.8), np.cos(ph*1.3+k*.7), 0])*.07; d /= np.linalg.norm(d); q = pts[-1]+d*pas
        for c, ra in colle:
            w = (q-c)/ra; m = np.linalg.norm(w)
            if m < 1: q = c+w/m*ra
        pts.append(q)
    t = np.linspace(0, 1, seg+1); a = np.linspace(0, 2*np.pi, cote, endpoint=False); L('Cheveux', 'poil').balaye(np.array(pts), np.stack([np.cos(a), np.sin(a)*.5], 1)*r, (1-t)**.7*.95+.05, tuile=1.2, bouts=False)


def chevelure(L):
    rng = np.random.default_rng(11); u = UT
    garde = [(T(-.06, 0, .66), np.full(3, .335)*u), (T(.08, 0, .32), np.full(3, .235)*u), (M(-.7, 0, 16.6), np.array([1.9, 1.9, 2.])), (M(-1.3, 3.6, 15.), np.array([2.5, 2.5, 2.])), (M(-1.3, -3.6, 15.), np.array([2.5, 2.5, 2.])), (M(-2.6, 0, 14.), np.array([2.9, 2.9, 3.]))]
    for i in range(250):   # raie au milieu, meches rejetees sur les cotes et la nuque
        s = 1 if i % 2 else -1; x = .25*(1-rng.uniform(0, 1)**.7*2.3); y = s*rng.uniform(0, 1)**.8*.29*np.sqrt(max(1-(x/.42)**2, .05)); h = 1-(x/.40)**2-(y/.305)**2; z = .66+.325*np.sqrt(max(h, 0)) if h > 0 else .60
        p = T(-.06+x, y, z)
        no = np.array([x/.16, y/.093, .5]); no /= np.linalg.norm(no); d = np.array([-.75, s*.65, 0]); d = d-no*(d@no); meche(L, p, RT@d, rng.uniform(4.6, 9.6), rng.uniform(.11, .24), rng, garde, 13, 5, .74, .42)
    for i in range(7): s = rng.choice([-1, 1]); meche(L, T(.24, s*rng.uniform(.03, .12), .87), RT@np.array([.4, s*.35, .1]), rng.uniform(3., 5.), rng.uniform(.05, .09), rng, garde[:2], 11, 4)
    for i in range(150):   # barbe
        s = rng.uniform(-1, 1); y = s*.20; x = .245-.20*abs(s)**2.2+rng.uniform(-.04, .01); z = .085+.25*abs(s)**2.+rng.uniform(-.03, .02)
        meche(L, T(x, y, z), RT@np.array([.35, s*.45, -.7]), rng.uniform(1.4, 4.6)*(1.1-.6*abs(s)), rng.uniform(.10, .21), rng, [], 9, 5, .8, .3)
    for s in (1, -1):
        for i in range(16): p = T(.302-.0035*i, s*(.04+.0075*i), .538+.0016*i-.00022*i*i); meche(L, p, RT@np.array([.35, s, .3]), rng.uniform(.35, .6), .05, rng, [], 4, 4, .8, .08)
        for i in range(18): p = T(.322-.0032*i, s*(.012+.0055*i), .287-.0022*i); meche(L, p, RT@np.array([.25, s, -.5]), rng.uniform(.6, 1.3), .055, rng, [], 6, 4)


if __name__ == '__main__':
    nom = sys.argv[1]; d = np.load(D+nom+'_brut.npz'); v, q = d['v'], d['q']; n = normales(v, q); v, cage = raides(v, q, n)
    c = np.zeros((len(v), 3)); c[:, 0] = 1
    if nom == 'dieu':
        c[:, 1] = cicatrices(v, q, cage); v = v-normales(v, q)*c[:, 1:2]*.05
    np.savez(D+nom+'.npz', v=v, q=q, c=np.c_[.25+.6*c[:, 1], np.full(len(v), .25), np.full(len(v), .25)]); L = Lot(); L('Dieu', 'chair').quads(v[q], c=c[q], tuile=3.)
    if nom != 'choc': chevelure(L)
    L.ecrit(D+nom+'.vmsh', 60.)
    if ('Cheveux', 'poil') in L.o:
        w = np.concatenate(L.o['Cheveux', 'poil'].q).reshape(-1, 3); np.savez(D+nom+'_poil.npz', v=w, q=np.arange(len(w)).reshape(-1, 4), c=np.full((len(w), 3), .16))
