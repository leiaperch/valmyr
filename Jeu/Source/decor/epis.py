"""Ble vu de tout pres, en vraie geometrie : tige noueuse, feuilles seches, epi de grains en chevron, barbes."""
import numpy as np
UP = np.array((0., 0, 1))
norme = lambda v: v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)


def cadre(P):
    """Tangente et deux travers le long d'une ligne."""
    t = norme(np.gradient(P, axis=0)); u = norme(np.cross(t, np.cross(UP, t[0])+np.array((1e-3, 2e-3, 0)))); return t, u, np.cross(t, u)


def tube(P, r, c, k):
    """Quadrilateres d'un tube de rayon r et de couleur c donnes a chaque point."""
    _, u, v = cadre(P); a = np.linspace(0, 2*np.pi, k+1); R = P[:, None]+(np.cos(a)[None, :, None]*u[:, None]+np.sin(a)[None, :, None]*v[:, None])*np.asarray(r)[:, None, None]; C = np.broadcast_to(np.asarray(c)[:, None], (len(P), k+1, 3))
    f = lambda X: np.stack([X[:-1, :-1], X[:-1, 1:], X[1:, 1:], X[1:, :-1]], 2).reshape(-1, 4, 3); return f(R), f(C)


def ruban(P, w, l, c):
    """Ruban de demi-largeur l dans la direction w."""
    A, B = P-w*np.asarray(l)[:, None], P+w*np.asarray(l)[:, None]; C = np.asarray(c); return np.stack([A[:-1], B[:-1], B[1:], A[1:]], 1), np.stack([C[:-1], C[:-1], C[1:], C[1:]], 1)


def pied(g, B, haut, fin, oeil):
    """Un pied : (quadrilateres, couleurs). Les barbes font face a l'oeil, larges d'au moins un pixel en 1080p. Couleur : g = clarte, b = hauteur dans le vent, la meme pour tout l'epi."""
    Q, C = [], []; pose = lambda x: (Q.append(x[0]), C.append(x[1])); a = g.uniform(0, 6.28); d = np.array((np.cos(a), np.sin(a), 0)); ton = g.uniform(.25, .6)
    s = np.linspace(0, 1, 9 if fin else 5); penche = g.uniform(.03, .16); T = B+UP*(haut*s)[:, None]+d*(haut*penche*s**2.3)[:, None]; r = np.interp(s, (0, 1), (.0021, .0012)); noeud = np.exp(-((s[:, None]-np.array((.36, .7)))/.03)**2).sum(1) if fin else 0*s; pose(tube(T, r*(1+.5*noeud), np.stack([0*s+1, ton*(1-.45*noeud), .9*s], 1), 5 if fin else 3))
    for q in g.uniform(.3, .78, g.integers(1, 3)):
        i = q*(len(s)-1); P0 = np.array([np.interp(i, np.arange(len(s)), T[:, e]) for e in range(3)]); b = g.uniform(0, 6.28); o = np.array((np.cos(b), np.sin(b), 0)); l = g.uniform(.13, .25); u = np.linspace(0, 1, 9 if fin else 4); P = P0+o*(l*.8*u)[:, None]+UP*(l*(.95*u-1.55*u**2))[:, None]; w = norme(np.cross(UP, o)+UP*(1.5*np.sin(u*3+b))[:, None]*.55); pose(ruban(P, w, .0042*np.sin(np.pi*np.clip(u*.88+.12, 0, 1))**.7+.0002, np.stack([0*u+1, ton*(.75-.35*u), 0*u+.9*q], 1)))
    n = g.integers(9, 12); L = g.uniform(.072, .1); t = norme(T[-1]-T[-2]); pen = g.uniform(.15, 1.35); axe = np.cross(t, d+UP*.01); axe = norme(axe); p = T[-1].copy(); lat = norme(np.cross(t, axe)*np.cos(g.uniform(0, 3.14))+axe*np.sin(g.uniform(0, 3.14))); lat = norme(lat-t*(lat@t)); pas = L/n
    def tourne(v, k, w): return v*np.cos(w)+np.cross(k, v)*np.sin(w)+k*(k@v)*(1-np.cos(w))
    for j in range(n+1):
        w = -pen/n*(j/n)**.6*1.6; t = tourne(t, axe, w); lat = tourne(lat, axe, w); f = np.cross(t, lat); k = 1-.42*(j/n)**2.2-.25*np.exp(-j*1.1)
        for e in (-1, 1) if j < n else (0,):
            ouv = g.uniform(.3, .46)*abs(e); q = norme(t*np.cos(ouv)+lat*e*np.sin(ouv)+f*g.normal(0, .06)); c0 = p+lat*e*.0012+t*(pas*.5*(e > 0)); long = .0155*k; clair = ton+g.uniform(.12, .4)
            if fin: v = np.array((0, .16, .42, .72, 1.)); ry = np.array((.25, .85, 1., .66, .06))*.0037*k; m = 6
            else: v = np.array((0, .4, 1.)); ry = np.array((.3, 1., .06))*.0038*k; m = 3
            x = norme(np.cross(q, f)); y = np.cross(q, x); an = np.linspace(0, 2*np.pi, m+1); G = (c0+q*(long*v)[:, None])[:, None]+(np.cos(an)[None, :, None]*x*.8+np.sin(an)[None, :, None]*y*1.12)*ry[:, None, None]; cc = np.broadcast_to(np.stack([0*v+1, np.clip(clair*np.interp(v, (0, .25, .8, 1), (.12, .75, 1.1, 1.25)), 0, 1), 0*v+.9], 1)[:, None], (len(v), m+1, 3)); h = lambda X: np.stack([X[:-1, :-1], X[:-1, 1:], X[1:, 1:], X[1:, :-1]], 2).reshape(-1, 4, 3); pose((h(G), h(cc)))
            b = norme(q+lat*e*.1+f*g.normal(0, .12)); la = g.uniform(.045, .075)*(1-.25*j/n); u = np.linspace(0, 1, 4 if fin else 2); A = c0+q*long*.93+b*(la*u)[:, None]+lat*(e*la*.16*u**2)[:, None]; pose(ruban(A, norme(np.cross(b, oeil-c0)), np.interp(u, (0, 1), (1., .75))*max(.0006, .00072*np.linalg.norm(oeil-c0)), np.stack([0*u+1, 0*u+min(1, clair*1.15), 0*u+.9], 1)))
        p = p+t*pas
    return np.concatenate(Q), np.concatenate(C)
