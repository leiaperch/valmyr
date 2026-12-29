"""Maillages en numpy : pieces, normales lissees par angle, ecriture pour l'import Unity. Repere : x est, y nord, z haut, en metres."""
import json
import numpy as np

UP = np.array([0., 0., 1.])


def _hash(i, j, k, s):
    n = (i*374761393+j*668265263+k*2147483647+s*1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13))*1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF)/65535.


def bruit(p, f=1., s=0):
    """Bruit de valeur trilineaire, entre -1 et 1."""
    p = np.asarray(p, float)*f
    i = np.floor(p).astype(np.int64); u = p-i; u = u*u*(3-2*u); r = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (u[..., 0] if a else 1-u[..., 0])*(u[..., 1] if b else 1-u[..., 1])*(u[..., 2] if c else 1-u[..., 2])
                r = r+w*_hash(i[..., 0]+a, i[..., 1]+b, i[..., 2]+c, s)
    return r*2-1


def fbm(p, f=1., n=4, s=0):
    return sum(bruit(p, f*2**k, s+k)*.5**k for k in range(n))/(2-.5**(n-1))


def lisse(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def rot(axe, a):
    axe = np.asarray(axe, float)/np.linalg.norm(axe); K = np.cross(np.eye(3), axe)
    return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K


def vers(d, haut=UP):
    """Base (x, y, z) dont z suit d."""
    d = np.asarray(d, float)/np.linalg.norm(d); x = np.cross(haut, d)
    x = np.array([1., 0, 0]) if np.linalg.norm(x) < 1e-5 else x/np.linalg.norm(x)
    return np.stack([x, np.cross(d, x), d], 1)


class Piece:
    """Quads (n,4,3), uv (n,4,2), couleur (n,4,3). Un triangle repete son dernier point."""

    def __init__(self):
        self.q, self.uv, self.c = [], [], []

    def quads(self, q, uv=None, c=None, tuile=1.):
        q = np.asarray(q, float).reshape(-1, 4, 3)
        if not len(q): return self
        if uv is None:
            n = np.abs(np.cross(q[:, 2]-q[:, 0], q[:, 3]-q[:, 1])); a = n.argmax(1)
            ax = np.array([[1, 2], [0, 2], [0, 1]])[a]
            uv = np.take_along_axis(q, np.repeat(ax[:, None], 4, 1), 2)/tuile
        self.q.append(q); self.uv.append(np.asarray(uv, float).reshape(-1, 4, 2))
        self.c.append(np.broadcast_to(np.array([1., 0, 0]) if c is None else np.asarray(c, float), q.shape).copy())
        return self

    def grille(self, P, uv=None, c=None, fu=False, fv=False, masque=None, tuile=1., envers=False):
        P = np.asarray(P, float); nu, nv = P.shape[:2]
        i, j = np.meshgrid(np.arange(nu if fu else nu-1), np.arange(nv if fv else nv-1), indexing='ij')
        if masque is not None: i, j = i[masque], j[masque]
        i, j = i.ravel(), j.ravel(); a = [(i, j), (i+1, j), (i+1, j+1), (i, j+1)]
        if envers: a = a[::-1]
        def tire(A, per): return np.stack([A[(x % nu) if per else x, (y % nv) if per else y] for x, y in a], 1)
        U = None if uv is None else tire(np.asarray(uv, float), False)
        C = None if c is None else tire(np.asarray(c, float), True)
        return self.quads(tire(P, True), U, C, tuile)

    def balaye(self, ch, profil, ech=None, tuile=1., bouts=True, haut=UP, tour=None):
        """Profil ferme (k,2) le long de ch ; v court dans la longueur pour suivre le fil du bois."""
        ch, pr = np.asarray(ch, float), np.asarray(profil, float)
        t = np.gradient(ch, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-9
        h = np.asarray(haut, float); x = np.cross(h, t); m = np.linalg.norm(x, axis=1) < 1e-3; x[m] = [1, 0, 0]
        x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(t, x)
        s = np.ones(len(ch)) if ech is None else np.asarray(ech, float)
        a = np.zeros(len(ch)) if tour is None else np.asarray(tour, float)
        ca, sa = np.cos(a)[:, None, None], np.sin(a)[:, None, None]
        u, v = pr[None, :, :1], pr[None, :, 1:]
        P = ch[:, None]+((u*ca-v*sa)*x[:, None]+(u*sa+v*ca)*y[:, None])*s[:, None, None]
        lg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ch, axis=0), axis=1))]
        per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[pr, pr[:1]], axis=0), axis=1))]
        dec = np.random.default_rng(int(abs(ch[0]@[917, 331, 77]*100)) % 2**31).random(2)
        U = np.stack(np.broadcast_arrays(per[None]/tuile+dec[0], lg[:, None]/tuile+dec[1]), -1)
        self.grille(P, U, fv=True, envers=True)
        if bouts:
            for e, inv in ((0, False), (-1, True)):
                c = P[e].mean(0); k = len(pr); n = np.roll(P[e], -1, 0)
                q = np.stack([np.broadcast_to(c, (k, 3)), P[e], n, n] if not inv else [np.broadcast_to(c, (k, 3)), n, P[e], P[e]], 1)
                self.quads(q, tuile=tuile)
        return self

    def tourne(self, c, prof, seg=16, tuile=1., ecrase=1., bosse=None, teinte=None):
        """prof : (rayon, z)."""
        prof = np.asarray(prof, float); a = np.linspace(0, 2*np.pi, seg, endpoint=False)
        P = np.stack([prof[:, :1]*np.cos(a), prof[:, :1]*np.sin(a)*ecrase, np.broadcast_to(prof[:, 1:], (len(prof), seg))], -1)
        if bosse is not None: P = bosse(P)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; R = max(prof[:, 0].max(), .02)
        U = np.stack(np.broadcast_arrays(np.linspace(0, 1, seg+1)[None]*2*np.pi*R/tuile, s[:, None]/tuile), -1)
        return self.grille(P+np.asarray(c, float), U, None if teinte is None else np.broadcast_to(teinte, P.shape), fv=True, envers=True)

    def bloc(self, c, t, R=None, b=.02, use=0., s=0, tuile=1., fil=None):
        """Pave aux aretes abattues, ecorne par le bruit. fil : axe local (0,1,2) du fil du bois."""
        t = np.asarray(t, float); b = min(b, t.min()*.3); R = np.eye(3) if R is None else np.asarray(R, float)
        g = [np.array([-t[k]/2, -t[k]/2+b, t[k]/2-b, t[k]/2]) for k in range(3)]
        for a in range(3):
            u, v = (a+1) % 3, (a+2) % 3
            for sg in (-1, 1):
                P = np.zeros((4, 4, 3)); P[..., u] = g[u][:, None]; P[..., v] = g[v][None]; P[..., a] = sg*t[a]/2
                bord = ((np.arange(4)[:, None] % 3 == 0).astype(int)+(np.arange(4)[None] % 3 == 0))
                P[..., a] -= sg*b*.8*(bord > 0)
                P[..., u] *= 1-.0*bord; L = P.copy()
                for q in (u, v): P[..., q] -= np.sign(P[..., q])*b*.25*(bord == 2)
                if use: P = P+np.stack([bruit(L+np.asarray(c), 3/max(t.max(), .3), s+k) for k in range(3)], -1)*use
                f = fil if fil is not None else -1
                if f == a or f < 0: U = L[..., [u, v]]
                else: U = L[..., [u if f == v else v, f]]
                dec = _hash(int(c[0]*97), int(c[1]*89), int(c[2]*83)+a, s)
                self.grille(P@R.T+np.asarray(c), U/tuile+dec, envers=sg < 0)
        return self

    def poutre(self, a, b, w, h=None, arc=0., use=.012, tuile=1.5, n=None, s=0, haut=UP):
        """Piece de charpente equarrie a la main : aretes abattues, legerement torse."""
        a, b = np.asarray(a, float), np.asarray(b, float); h = h or w; L = np.linalg.norm(b-a); n = n or max(4, int(L/.38)+2)
        t = np.linspace(0, 1, n)[:, None]; ch = a+(b-a)*t; ch[:, 2] -= arc*np.sin(np.pi*t[:, 0])
        ch[1:-1] += np.stack([bruit(ch[1:-1]+7*k, 1.1, s+k) for k in range(3)], -1)*use*1.6
        k = .16; W, H = w/2, h/2
        pr = np.array([[-W*(1-k), -H], [W*(1-k), -H], [W, -H*(1-k)], [W, H*(1-k)], [W*(1-k), H], [-W*(1-k), H], [-W, H*(1-k)], [-W, -H*(1-k)]])
        return self.balaye(ch, pr, 1+bruit(ch, 1.7, s+9)*.07, tuile, haut=haut)

    def pose(self, R=None, T=(0, 0, 0), e=1.):
        R = np.eye(3) if R is None else np.asarray(R, float)
        self.q = [(q*e)@R.T+np.asarray(T, float) for q in self.q]
        return self

    def plus(self, *autres):
        for o in autres: self.q += o.q; self.uv += o.uv; self.c += o.c
        return self

    def copie(self):
        r = Piece(); r.q = [x.copy() for x in self.q]; r.uv = list(self.uv); r.c = [x.copy() for x in self.c]; return r

    def tris(self): return sum(len(q) for q in self.q)*2


class Lot:
    """Objets nommes, un materiau chacun, ecrits dans un seul fichier binaire."""

    def __init__(self): self.o = {}

    def __call__(self, nom, mat):
        return self.o.setdefault((nom, mat), Piece())

    def ecrit(self, chemin, angle=38.):
        tete, corps, pos = [], [], 0
        for (nom, mat), p in self.o.items():
            if not p.q: continue
            v, n, uv, c, t = compile_(p, np.cos(np.radians(angle)))
            blocs = [a.astype(ty).tobytes() for a, ty in ((v[:, [0, 2, 1]], '<f4'), (n[:, [0, 2, 1]], '<f4'), (uv, '<f4'), (c, '<f4'), (t[:, [0, 2, 1]], '<i4'))]
            tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += blocs; pos += sum(map(len, blocs))
        h = json.dumps(dict(objets=tete)).encode()
        with open(chemin, 'wb') as f: f.write(np.array([len(h)], '<i4').tobytes()); f.write(h); [f.write(b) for b in corps]
        tot = sum(o['triangles'] for o in tete); print(f"{chemin.split('/')[-1]} : {len(tete)} objets, {tot} triangles, {pos/1e6:.1f} Mo")
        return tete


def compile_(p, cs):
    q = np.concatenate(p.q); uv = np.concatenate(p.uv); c = np.concatenate(p.c)
    fn = np.cross(q[:, 2]-q[:, 0], q[:, 3]-q[:, 1]); air = np.linalg.norm(fn, axis=1)
    ok = air > 1e-10; q, uv, c, fn, air = q[ok], uv[ok], c[ok], fn[ok], air[ok]; nu = fn/air[:, None]
    v = q.reshape(-1, 3); f = np.repeat(np.arange(len(q)), 4)
    _, vid = np.unique(np.round(v*2000).astype(np.int64), axis=0, return_inverse=True); vid = vid.ravel()
    o = np.argsort(vid, kind='stable'); g = vid[o]; n = fn[f].copy()
    for pas in range(1, int(np.bincount(vid).max())):
        i = np.nonzero(g[pas:] == g[:-pas])[0]; a, b = o[i], o[i+pas]; k = np.einsum('ij,ij->i', nu[f[a]], nu[f[b]]) > cs; a, b = a[k], b[k]
        for x, y in ((a, b), (b, a)): n += np.stack([np.bincount(x, fn[f[y], e], len(v)) for e in range(3)], 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
    cle = np.concatenate([np.round(v*2000), np.round(n*200), np.round(uv.reshape(-1, 2)*2000), np.round(c.reshape(-1, 3)*100)], 1).astype(np.int64)
    _, prem, inv = np.unique(cle, axis=0, return_index=True, return_inverse=True); inv = inv.ravel().reshape(-1, 4)
    t = np.concatenate([inv[:, [0, 1, 2]], inv[:, [0, 2, 3]]]); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return v[prem], n[prem], uv.reshape(-1, 2)[prem], c.reshape(-1, 3)[prem], t


def mur(p, P, us, zs, trous, ep, haut=None, tuile=2., rel=.03, s=0):
    """Mur epais. P(u, z, d) -> xyz, d compte vers l'interieur ; trous : (u0, u1, z0, z1)."""
    us = np.unique(np.round(np.r_[us, [x for t in trous for x in t[:2]]], 3)); zs = np.unique(np.round(np.r_[zs, [x for t in trous for x in t[2:]]], 3))
    U, Z = np.meshgrid(us, zs, indexing='ij'); H = np.full(U.shape, zs[-1]) if haut is None else haut(U); Zc = np.minimum(Z, H)
    cu, cz = (us[:-1]+us[1:])/2, (zs[:-1]+zs[1:])/2; m = np.ones((len(cu), len(cz)), bool)
    for a, b, c, d in trous: m &= ~((cu[:, None] > a) & (cu[:, None] < b) & (cz[None] > c) & (cz[None] < d))
    if haut is not None: m &= zs[None, :-1] < haut(cu)[:, None]-.01
    A = P(U, Zc, 0*U); B = P(U, Zc, 0*U+ep)
    d = P(np.array([0.]), np.array([0.]), np.array([1.]))[0]-P(np.array([0.]), np.array([0.]), np.array([0.]))[0]
    A = A+d*(fbm(A, 1.6, 3, s)*rel)[..., None]; B = B+d*(fbm(B, 1.6, 3, s+5)*rel)[..., None]
    uv = np.stack([U, Zc], -1)/tuile
    droit = np.dot(np.cross(P(np.array([1.]), np.array([0.]), np.array([0.]))[0]-P(np.array([0.]), np.array([0.]), np.array([0.]))[0], UP), d) < 0
    p.grille(A, uv, masque=m, envers=not droit); p.grille(B, uv, masque=m, envers=droit)
    g = np.pad(m, 1)
    def tranche(a, b, c, e, inv): p.quads(np.stack([a, b, c, e] if inv == droit else [e, c, b, a], 1), tuile=tuile)
    i, j = np.nonzero(g[1:-1, 1:] != g[1:-1, :-1]); inv = g[1:-1, 1:][i, j]
    for w in (True, False): k = inv == w; a, b = i[k], j[k]; tranche(A[a, b], B[a, b], B[a+1, b], A[a+1, b], w)
    i, j = np.nonzero(g[1:, 1:-1] != g[:-1, 1:-1]); inv = g[1:, 1:-1][i, j]
    for w in (True, False): k = inv == w; a, b = i[k], j[k]; tranche(A[a, b], A[a, b+1], B[a, b+1], B[a, b], w)


def rocher(rng, r=1., seg=12):
    """Bloc de roche : sphere aplatie par des plans de fracture puis bruitee."""
    seg += 4
    a = np.linspace(0, 2*np.pi, seg, endpoint=False); b = np.linspace(-np.pi/2, np.pi/2, seg//2+2)
    D = np.stack([np.cos(b)[:, None]*np.cos(a), np.cos(b)[:, None]*np.sin(a), np.broadcast_to(np.sin(b)[:, None], (len(b), seg))], -1)
    N = rng.standard_normal((16, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); d = rng.uniform(.5, .92, 16)
    R = np.minimum(1.05, np.min(np.where(D@N.T > .05, d/np.maximum(D@N.T, .05), 9), -1))
    P = D*R[..., None]*rng.uniform([.8, .7, .5], [1.2, 1., .85])*r; P += fbm(P/r+rng.random(3)*50, 2.2, 3)[..., None]*D*.05*r
    return Piece().grille(P, fv=True, envers=True, tuile=1.4)
