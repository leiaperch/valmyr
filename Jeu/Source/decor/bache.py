"""Bache mouillee jetee sur une perche : tissu masse-ressort relache par le moteur de tissu de Blender (bache_sim.py)."""
import numpy as np
from forme import fbm


def tomber(fichier, larg, avant, arriere, faite, hem, sol, pas=.055, pierres=5, graine=4):
    """Prepare la bache posee a plat sur la perche. faite(x) -> (y, z) ; hem : attaches des coins avant ; sol(x, y) -> z. bache_sim.py la laisse tomber."""
    g = np.random.default_rng(graine); nu, na, nr = int(larg/pas)+1, int(avant/pas), int(arriere/pas); nv = na+nr+1; x = np.linspace(-larg/2, larg/2, nu); P = np.zeros((nu, nv, 3)); yf, zf = faite(x)
    for i in range(nu):
        t = i/(nu-1); A = np.asarray(hem[0])*(1-t)+np.asarray(hem[1])*t; F = np.array([x[i], yf[i], zf[i]+.012]); P[i, :na+1] = A+(F-A)*np.linspace(0, 1, na+1)[:, None]
        q = F.copy(); a = -1.05
        for k in range(1, nr+1):   # pan arriere : pente droite jusqu'au sol, puis a plat
            q = q+np.array([0, np.cos(a), np.sin(a)])*pas; z = sol(q[0], q[1])+.02
            if q[2] < z: q[2] = z; a = 0.
            P[i, na+k] = q
    P[..., 2] += .012*fbm(P, 3., 3, 9)*(np.arange(nv) != na); w = np.zeros((nu, nv)); w[0, 0] = w[-1, 0] = 1; w[np.linspace(1, nu-2, 6).astype(int), na] = 1
    lest = [(int(k), nv-4) for k in np.linspace(3, nu-4, pierres)+g.integers(-2, 3, pierres)]
    for k in lest: w[k] = 1
    X, Y = np.meshgrid(np.linspace(-3, 3, 25), np.linspace(-3, 4, 29), indexing='ij'); xs = np.linspace(-2.4, 2.4, 20); ys, zs = faite(xs)
    np.savez(fichier, P=P, w=w, mou=(np.arange(nv) > na)*1., na=na, lest=np.array(lest), sol=np.stack([X, Y, sol(X, Y)], -1), perche=np.stack([xs, ys, zs-.05], -1))


def dechirer(P, champ):
    """Retire les mailles ou champ > 0 et rabat les bords sur la courbe champ = 0. Rend (P, masque des mailles gardees)."""
    f = champ; m = (f[:-1, :-1]+f[1:, :-1]+f[:-1, 1:]+f[1:, 1:])/4 < 0; t = np.zeros(f.shape, int); n = np.zeros(f.shape, int)
    for a in (0, 1):
        for b in (0, 1): s = (slice(a, a+m.shape[0]), slice(b, b+m.shape[1])); t[s] += m; n[s] += 1
    bord = (t > 0) & (t < n); gu, gv = np.gradient(f); g2 = gu**2+gv**2+1e-9; du, dv = np.clip(-f*gu/g2, -.75, .75)*bord, np.clip(-f*gv/g2, -.75, .75)*bord
    U, K = np.meshgrid(np.arange(f.shape[0]), np.arange(f.shape[1]), indexing='ij'); return prendre(P, U+du, K+dv), m


def prendre(P, i, k):
    i, k = np.clip(i, 0, P.shape[0]-1.001), np.clip(k, 0, P.shape[1]-1.001); a, b = i.astype(int), k.astype(int); s, t = (i-a)[..., None], (k-b)[..., None]; return (P[a, b]*(1-s)+P[a+1, b]*s)*(1-t)+(P[a, b+1]*(1-s)+P[a+1, b+1]*s)*t


def normales(P):
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); return n/(np.linalg.norm(n, axis=-1, keepdims=True)+1e-9)
