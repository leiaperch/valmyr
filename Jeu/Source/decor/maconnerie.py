"""Pierre taillee : assises de blocs, arcs brises, couvertures. Partage par les lieux batis."""
import numpy as np
from forme import Piece, UP, bruit, fbm, lisse


def assises(p, P, u0, u1, z0, z1, h, l, libre=None, joint=.022, jeu=.03, manque=.012, tuile=1.6, s=0):
    """Blocs saillants pose a joints croises. P(u, z, d) -> xyz, d vers l'exterieur ; libre(u, z) : faux la ou rien n'est bati."""
    g = np.random.default_rng(s); Z = [z0]
    while Z[-1] < z1-.4*h: Z.append(min(z1, Z[-1]+h*g.uniform(.86, 1.14)))
    A = []
    for a, b in zip(Z[:-1], Z[1:]):
        u = u0-g.uniform(0, l*.6)
        while u < u1:
            w = l*g.uniform(.55, 1.45); A.append((max(u, u0), min(u+w, u1), a, b)); u += w
    A = np.array(A); A = A[A[:, 1]-A[:, 0] > .06]
    if libre is not None:
        G = []; Q = A   # une pierre qui mord sur une ouverture est retaillee
        for k in range(4):
            ok = np.all([libre(Q[:, 0]*(1-t)+Q[:, 1]*t, Q[:, i]) for t in (.04, .35, .65, .96) for i in (2, 3)], 0); G.append(Q[ok]); R = Q[~ok]; R = R[R[:, 1]-R[:, 0] > .2]; m = (R[:, 0]+R[:, 1])/2; Q = np.r_[np.c_[R[:, 0], m, R[:, 2:]], np.c_[m, R[:, 1:]]]
        A = np.concatenate(G)
    n = len(A); d = .055+np.clip(g.normal(0, jeu*.5, n), -.03, .04); b = np.minimum(.035, .22*np.minimum(A[:, 1]-A[:, 0], A[:, 3]-A[:, 2])); j = joint/2
    U = np.stack([A[:, 0]+j, A[:, 0]+j+b, A[:, 1]-j-b, A[:, 1]-j], 1); V = np.stack([A[:, 2]+j, A[:, 2]+j+b, A[:, 3]-j-b, A[:, 3]-j], 1); dec = g.random((n, 2))*7; coin = g.normal(0, .016, (n, 4, 2))
    def q(i, k, prof):
        x = np.stack([U[:, a] for a in i], 1); y = np.stack([V[:, a] for a in k], 1); D = np.stack([np.where(f, d, -.10) for f in prof], 1)
        x = x+coin[..., 0]; y = y+coin[..., 1]; p.quads(P(x, y, D), np.stack([x, y], -1)/tuile+dec[:, None])
    q((1, 2, 2, 1), (1, 1, 2, 2), (1, 1, 1, 1)); q((0, 3, 2, 1), (0, 0, 1, 1), (0, 0, 1, 1)); q((3, 3, 2, 2), (0, 3, 2, 1), (0, 0, 1, 1)); q((3, 0, 1, 2), (3, 3, 2, 2), (0, 0, 1, 1)); q((0, 0, 1, 1), (3, 0, 1, 2), (0, 0, 1, 1))
    return n


def arc(u0, u1, zn, k=1., n=24):
    """Arc brise de u0 a u1, naissance a zn."""
    w = u1-u0; t = np.linspace(0, 1, n+1); a = np.minimum(t, 1-t)*w; return np.stack([u0+t*w, zn+k*np.sqrt(np.maximum(0, w*w-(w-a)**2))], 1)


def fleche(u0, u1, k=1.): return .8661*k*(u1-u0)


def ecoincon(p, P, u0, u1, zn, zt, ep, k=1., tuile=2., n=24):
    """Bouche le haut d'un trou rectangulaire entre l'arc et zt. d va vers l'interieur du mur."""
    A = arc(u0, u1, zn, k, n); t = np.linspace(0, 1, 4)[None]; U = np.repeat(A[:, :1], 4, 1); Z = A[:, 1:]+(zt-A[:, 1:])*t; uv = np.stack([U, Z], -1)/tuile
    p.grille(P(U, Z, 0*U), uv); p.grille(P(U, Z, 0*U+ep), uv, envers=True)
    D = np.repeat(np.linspace(0, ep, 5)[None], n+1, 0); p.grille(P(np.repeat(A[:, :1], 5, 1), np.repeat(A[:, 1:], 5, 1), D), np.stack([D, np.repeat(np.arange(n+1)[:, None]*(u1-u0)*1.4/n, 5, 1)], -1)/tuile, envers=True)


def claveaux(p, P, u0, u1, zn, bas, larg=.34, saillie=.095, k=1., n=19, tuile=1.4, s=0):
    """Encadrement : piedroits et claveaux separes, en saillie."""
    g = np.random.default_rng(s); A = arc(u0, u1, zn, k, 96); L = np.r_[[[u0, bas]], A, [[u1, bas]]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; m = max(9, int(c[-1]/.46)); S = np.linspace(0, c[-1], m+1)
    T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-9; N = np.stack([-T[:, 1], T[:, 0]], 1)
    f = lambda s0, e: np.stack([np.interp(s0, c, L[:, i])+e*np.interp(s0, c, N[:, i]) for i in (0, 1)], -1)
    for a, b in zip(S[:-1], S[1:]):
        e = larg*g.uniform(.88, 1.16); h = saillie+g.normal(0, .008); q = [f(a+.012, 0), f(b-.012, 0), f(b-.012, e), f(a+.012, e)]; X = np.array(q); M = X.mean(0); Y = M+(X-M)*.93; dec = g.random(2)*5
        def pose(Z, d): return P(Z[:, 0], Z[:, 1], -np.asarray(d, float))
        F, G = pose(Y, [h]*4), pose(X, [-.12]*4); C = (F.mean(0)+G.mean(0))/2; sens = lambda q: 1 if np.cross(q[1]-q[0], q[2]-q[0])@(q.mean(0)-C) > 0 else -1; e_ = sens(F); p.quads(F[None, ::e_], Y[None, ::e_]/tuile+dec)
        for i in range(4): j = (i+1) % 4; q = np.stack([F[i], F[j], G[j], G[i]]); e_ = sens(q); p.quads(q[None, ::e_], np.array([[[0, 0], [.4, 0], [.4, .2], [0, .2]]])[:, ::e_]+dec)


def bardeaux(p, a, b, c, d, pas=.27, large=.2, s=0, trou=None):
    """Couvre le pan a-b (egout) d-c (faite) de rangs qui se chevauchent."""
    g = np.random.default_rng(s); a, b, c, d = (np.asarray(x, float) for x in (a, b, c, d)); L = np.linalg.norm(b-a); H = np.linalg.norm(d-a); n = np.cross(b-a, d-a); n /= np.linalg.norm(n)
    for r in range(int(H/pas)+1):
        v0, v1 = r*pas/H, min(1.03, (r*pas+pas*1.65)/H); u = -g.uniform(0, large)
        while u < L:
            w = large*g.uniform(.7, 1.3); x0, x1 = max(0, u)/L, min(L, u+w-.012)/L; u += w
            if x1-x0 < .01 or g.random() < .02 or (trou is not None and trou((x0+x1)/2, v0)): continue
            f = lambda x, v: (a+(b-a)*x)*(1-v)+(d+(c-d)*x)*v
            e = .034+g.uniform(0, .02); z = g.uniform(-.025, .02)/H; q = np.array([f(x0, v0+z)+n*e, f(x1, v0+z)+n*e, f(x1, v1)+n*.006, f(x0, v1)+n*.006]); o = np.array([f(x0, v0+z), f(x1, v0+z)]); t = g.random(2)*6; U = np.array([[0, 0], [w, 0], [w, pas*1.6], [0, pas*1.6]])+t
            p.quads(q[None], U[None]); p.quads(np.stack([o[0], o[1], q[1], q[0]])[None], U[None])
