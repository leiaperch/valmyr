"""Tete du colosse pendue dans la fonderie des Suies. python tete_fonderie.py <sortie.vmsh> <reperes.json>
Repere de la tete : visage vers -x, nord +y, z = 0 au front ; azimut 0 au nez, positif vers le nord. W() la penche et la porte dans la scene.
Couleurs de sommet : R = part de ciel, V = teinte, B = feu de la fosse, de la gorge et des yeux, avec l'ombre de la coque."""
import json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from forme import Lot, Piece, UP, bruit, compile_, fbm, rot, vers
from colosse import jonc, rivets, roue_dentee

V = lambda *a: np.array(a, float)
rng = np.random.default_rng(77)
E = .39                                             # 18 unites d'origine = 7 m
CENTRE, BAS, POUTRE = V(30, 98), 3., 13.
PENCHE, ROULIS, LACET = np.radians([16., 9., 7.])  # nez vers le sol, oreille sud plus basse, visage vers l'entree
FOSSE, RAYON = V(30, 98, .6), 2.5
CO = V(191, 269.2, 30.3)


# ------------------------------------------------------------------ casque et sa carte de rayons
def charge(nom='Helm'):
    A = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sortie/faubourgs/cinder.npz'))[nom].astype(float); a = np.radians(220.08); c, s = np.cos(a), np.sin(a)
    M = V([c, -s, 0], [s, c, 0], [0, 0, 1])@V([0, 0, 1], [0, 1, 0], [-1, 0, 0]); return (A[..., :3]-CO)@M.T*E, A[..., 3:]


AZ, ZZ = np.radians(np.arange(-180, 180, 5.)), np.arange(-5.4, 1.45, .2)


def carte(T):
    """Rayon interieur de la coque, sans pointes ni rivets ; trous combles."""
    A, B, C = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; R = np.full((len(AZ), len(ZZ)), np.nan)
    for j, z in enumerate(ZZ):
        k = (T[..., 2].min(1) <= z) & (T[..., 2].max(1) >= z); b, c, q = B[k], C[k], V(0, 0, z)-A[k]
        for i, a in enumerate(AZ):
            d = V(-np.cos(a), np.sin(a), 0); h = np.cross(d, c); e = np.einsum('ij,ij->i', b, h); e = np.where(abs(e) < 1e-12, 1e-12, e); u = np.einsum('ij,ij->i', q, h)/e; w = np.cross(q, b); v = w@d/e; t = np.einsum('ij,ij->i', c, w)/e
            m = (u >= 0) & (v >= 0) & (u+v <= 1) & (t > .1)
            if m.any(): R[i, j] = t[m].min()
    R[(np.abs(AZ) > np.radians(110))[:, None] & (ZZ < -3.5)] = np.nan       # couvre-nuque evase
    for i in range(len(AZ)): m = np.isfinite(R[i]); R[i] = np.interp(ZZ, ZZ[m], R[i][m])
    return gaussian_filter(R, (.7, .8), mode=('wrap', 'nearest'))


def rayon(az, z):
    i = (np.asarray(az, float)-AZ[0])/(AZ[1]-AZ[0]) % len(AZ); j = (np.asarray(z, float)-ZZ[0])/(ZZ[1]-ZZ[0]); i, j = np.broadcast_arrays(i, j)
    return map_coordinates(RI, [np.atleast_1d(i), np.atleast_1d(np.clip(j, 0, len(ZZ)-1))], order=1, mode='grid-wrap').reshape(i.shape)


def S(az, z, off=0.):
    """Point de la face externe de la coque (az en degres), decale de off vers le dehors."""
    a = np.radians(az); r = rayon(a, z)+.17+off; return np.stack(np.broadcast_arrays(-np.cos(a)*r, np.sin(a)*r, z), -1)


def N(az, z):
    d = S(az+2, z)-S(az-2, z); e = S(az, np.asarray(z)+.12)-S(az, np.asarray(z)-.12); n = np.cross(e, d); n /= np.linalg.norm(n, axis=-1, keepdims=True); a = np.radians(az)
    return n*np.sign(n[..., :1]*-np.cos(a)[..., None]+n[..., 1:2]*np.sin(a)[..., None]) if np.ndim(a) else n*np.sign(n@V(-np.cos(a), np.sin(a), 0))


# ------------------------------------------------------------------ ouvertures
LEVRE = lambda az: -3.32-.36*(np.abs(az)/36)**2.2      # voute, plus basse aux commissures
COIN = lambda z: 34+6.5*np.clip(-3.4-np.asarray(z, float), 0, 1.9)
TEMPE = (-31.5, .17, 17.5, .8)                     # azimut, hauteur, demi-largeurs
FLANC = (-122., -2.45, 23., .72)


def trou(az, z):
    """Positif dans une ouverture, en metres environ."""
    ov = lambda c: (1-((np.abs(az-c[0])/c[2])**3.4+(np.abs(z-c[1])/c[3])**3.4)**(1/3.4))*c[3]
    return np.maximum(np.minimum(LEVRE(az)-z, (COIN(z)-np.abs(az))*.05), np.maximum(ov(TEMPE), ov(FLANC)))


def polaire(P): return np.degrees(np.arctan2(P[..., 1], -P[..., 0])), np.hypot(P[..., 0], P[..., 1])


def decoupe(P, U):
    """Coupe les triangles sur le bord des ouvertures, uv interpolees."""
    az, r = polaire(P); az = np.where(np.abs(az-az[:, :1]) > 180, az+360*np.sign(az[:, :1]), az); d = trou(az, P[..., 2]); d = np.where(r < .5, -1, d); X = np.concatenate([P, U], -1); n = (d > 0).sum(1); O = [X[n == 0][:, [0, 1, 2, 2]]]
    for k in (1, 2):
        x, e = X[n == k], d[n == k]; seul = np.argmax((e > 0) == (k == 1), 1); i = (seul[:, None]+np.arange(3)) % 3; x = np.take_along_axis(x, i[..., None], 1); e = np.take_along_axis(e, i, 1); c = lambda a, b: x[:, a]+(x[:, b]-x[:, a])*(e[:, a]/(e[:, a]-e[:, b]))[:, None]
        O.append(np.stack([c(0, 1), x[:, 1], x[:, 2], c(0, 2)], 1) if k == 1 else np.stack([x[:, 0], c(0, 1), c(0, 2), c(0, 2)], 1))
    O = np.concatenate(O); return O[..., :3], O[..., 3:]


# ------------------------------------------------------------------ outils de forge
def coque(p, f, u, v, ep=.15, tuile=1.8, bosse=.012, s=0):
    """Tole fermee : f(u, v, off) avec off vers le dehors."""
    A, B = np.meshgrid(u, v, indexing='ij'); O = f(A, B, ep/2); I = f(A, B, -ep/2); g = fbm(O, 1.5, 3, s)[..., None]*bosse; m = O-I; m /= np.linalg.norm(m, axis=-1, keepdims=True)+1e-9; O = O+m*g; I = I+m*g
    lu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O[:, len(v)//2], axis=0), axis=1))]; lv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O[len(u)//2], axis=0), axis=1))]; T = np.stack(np.broadcast_arrays(lu[:, None], lv[None]), -1)/tuile
    dehors = np.einsum('ijk,ijk->', np.cross(O[1:, :-1]-O[:-1, :-1], O[:-1, 1:]-O[:-1, :-1]), m[:-1, :-1]) > 0; p.grille(O, T, envers=not dehors); p.grille(I, T, envers=dehors)
    for a, b, inv in ((O[0], I[0], 1), (O[-1], I[-1], 0), (O[:, 0], I[:, 0], 0), (O[:, -1], I[:, -1], 1)): p.grille(np.stack([a, b], 1), tuile=tuile, envers=bool(inv) != dehors)


def bande(p, C, H, w, e, tuile=1.4, bouts=True, ferme=False):
    """Fer plat aux aretes abattues, couche le long de C, face tournee vers H."""
    C, H = np.asarray(C, float), np.asarray(H, float); t = np.roll(C, -1, 0)-np.roll(C, 1, 0) if ferme else np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); H = H-t*np.einsum('ij,ij->i', H, t)[:, None]; H /= np.linalg.norm(H, axis=1, keepdims=True); B = np.cross(H, t); k = min(w, e)*.22; W, h = w/2, e/2
    pr = V([-W, -h], [W, -h], [W, h-k], [W-k, h], [-W+k, h], [-W, h-k]); w_ = 1+.05*bruit(C, 2.3, 4)[:, None, None]; P = C[:, None]+(pr[None, :, :1]*B[:, None]+pr[None, :, 1:]*H[:, None])*w_
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[pr, pr[:1]], axis=0), axis=1))]
    if ferme: P = np.concatenate([P, P[:1]]); l = np.r_[l, l[-1]+np.linalg.norm(C[0]-C[-1])]
    p.grille(P, np.stack(np.broadcast_arrays(per[None], l[:, None]), -1)/tuile, fv=True)
    if bouts and not ferme:
        for q, inv in ((P[0], 0), (P[-1], 1)): q = q if inv else q[::-1]; p.quads(np.stack([q[[0, 1, 2, 5]], q[[5, 2, 3, 4]]]), tuile=tuile)


def croc(p, a, d, face, L, w, e, courbe=0.):
    """Dent forgee comme les pointes de la couronne : arete vive au milieu, fut epais, pointe aigue."""
    d = d/np.linalg.norm(d); face = face-d*(face@d); face /= np.linalg.norm(face); l = np.cross(face, d); t = V(-.12, 0, .3, .62, .86, 1.); k = V(.92, 1., .82, .5, .23, .02); pr = V([-.5, 0], [-.27, .3], [0, .62], [.27, .3], [.5, 0], [0, -.4]); vr = rng.uniform(.94, 1.06, 6)
    P = np.stack([a+d*L*q+face*courbe*L*q**2+(pr[:, :1]*w*r*l+pr[:, 1:]*e*r*face)*vr[i] for i, (q, r) in enumerate(zip(t, k))]); p.grille(P, np.stack(np.broadcast_arrays(np.linspace(0, 1.1, 7)[None], t[:, None]*L), -1), fv=True)
    p.quads(np.stack([P[0][[0, 1, 2, 5]], P[0][[5, 2, 3, 4]]])[:, ::-1])


def tour(p, a, b, prof, seg=12, tuile=1.2):
    """Piece tournee de a vers b, prof = (rayon, distance)."""
    p.plus(Piece().tourne((0, 0, 0), prof, seg, tuile).pose(vers(np.asarray(b, float)-a), a))


def arbre(p, a, b, r, seg=10): l = np.linalg.norm(np.asarray(b, float)-a); tour(p, V(*a), V(*b), [(0, 0), (r, 0), (r, l), (0, l)], seg)


T0 = np.linspace(0, 2*np.pi, 13)[:-1]


def maillon(p, c, d, h, L=.45, l=.31, r=.045, ouvre=0.):
    """Maillon oblong : L et l hors tout, r rayon du fer ; ouvre ecarte un bout."""
    a = (l/2-r); s = L/2-r-a; u = np.linspace(0, 2*np.pi, 14, endpoint=False)+.22; x, y = a*np.cos(u), a*np.sin(u)+np.sign(np.sin(u))*s; q = np.cross(d, h)
    if ouvre: u = np.linspace(-1.1, 4.15, 13); x, y = a*np.cos(u)*(1+ouvre*np.clip(-np.sin(u), 0, 1)), a*np.sin(u)+np.sign(np.sin(u))*s
    C = c+x[:, None]*h+y[:, None]*d; t = np.roll(C, -1, 0)-np.roll(C, 1, 0) if not ouvre else np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); m = np.cross(q, t); f = np.linspace(0, 2*np.pi, 7)[:-1]; us = r*(1-.10*np.abs(np.sin(u))**8)
    P = C[:, None]+(np.cos(f)[None, :, None]*q+np.sin(f)[None, :, None]*m[:, None])*(us[:, None, None]); k = len(C); per = np.linspace(0, 1, k+1 if not ouvre else k)*2*(np.pi*a+2*s)
    p.grille(P, np.stack(np.broadcast_arrays(np.linspace(0, 2*np.pi*r, 7)[None], per[:, None]), -1)/.6+rng.random(2), fu=not ouvre, fv=True, envers=True)
    if ouvre:
        for q_, inv in ((P[0], 1), (P[-1], 0)): p.quads(np.stack([q_[[0, 1, 2, 3]], q_[[0, 3, 4, 5]]])[:, ::-1 if inv else 1])


def chaine(p, A, B, fleche=.02, pas=.272, rompue=False):
    """Maillons alternes a angle droit de A vers B, legere fleche de chainette."""
    A, B = V(*A), V(*B); L = np.linalg.norm(B-A); n = max(2, int(round(L/pas))); t = (np.arange(n)+.5)/n; C = A+(B-A)*t[:, None]; C[:, 2] -= fleche*L*4*t*(1-t); D = np.gradient(C, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); k = L/n/pas; b = np.cross(D[0], (.31, .87, .2)); b /= np.linalg.norm(b)
    for i in range(n):
        h = b-D[i]*(b@D[i]); h /= np.linalg.norm(h); h = rot(D[i], (np.pi/2 if i % 2 else 0)+rng.uniform(-.16, .16)+.015*i)@h; maillon(p, C[i], D[i], h, .45*k, ouvre=.75 if rompue and i == n-1 else 0)
    return n


def oeil(p, q, c, n, v, e=1.):
    """Anneau de levage : platine rivee, chape, anneau tire vers v. Rend le fond de l'anneau."""
    n = n/np.linalg.norm(n); v = V(*v)/np.linalg.norm(v); x = np.cross(v, n); x /= np.linalg.norm(x); y = np.cross(n, x); B = np.stack([x, y, n], 1); p.bloc(c+n*.03, (.46*e, .62*e, .1*e), B, b=.02, use=.006, tuile=1.2)
    rivets(q, [c+x*a*.16*e+y*b*.23*e+n*.075*e for a in (-1, 1) for b in (-1, 1)], [n]*4, .055*e); u = np.linspace(-.1, np.pi+.1, 9); o = c+n*.09*e; ch = o+np.cos(u)[:, None]*x*0+np.cos(u)[:, None]*y*.13*e+np.sin(u)[:, None]*n*.2*e; jonc(p, ch, .052*e, 1., 7)
    f = o+n*.13*e+v*.12*e; u = np.linspace(0, 2*np.pi, 17); r = .2*e; m = np.cross(x, v); m = v; l = x; p.balaye(f+np.cos(u)[:, None]*m*r+np.sin(u)[:, None]*l*r, np.stack([np.cos(T0[::2]), np.sin(T0[::2])], 1)*.048*e, tuile=1., bouts=False, haut=np.cross(m, l)); return f+v*(r+.02)


# ------------------------------------------------------------------ pose dans la scene
def pose_scene(P):
    global RW, C0, TW
    RW = rot(UP, LACET)@rot((1, 0, 0), ROULIS)@rot((0, 1, 0), -PENCHE); C0 = V(-.6, 0, -2.2); Q = (P-C0)@RW.T; TW = V(*CENTRE, 0); lo = np.quantile(Q[:, 2], 0); TW[2] = BAS-lo


def W(P): return (np.asarray(P, float)-C0)@RW.T+TW
def Wi(P): return (np.asarray(P, float)-TW)@RW+C0


# ------------------------------------------------------------------ visage
HAUT_M = lambda a: -4.6-.34*np.clip((np.abs(a)-6)/30, 0, 1)**1.3+1.4*np.clip((np.abs(a)-42)/38, 0, 1)**1.4
BAS_M = lambda a: -5.4-.16*np.exp(-(a/8)**2)+1.38*np.clip((np.abs(a)-26)/54, 0, 1)**1.35
PLI = .44
PIVOT = 80.
BAILLE = np.radians(11.5)
ZP = -3.82


def machoire(P):
    """Ouvre la mandibule autour de ses deux pivots."""
    o = S(PIVOT, ZP); o[1] = 0; return (P-o)@rot((0, 1, 0), -BAILLE).T+o


def visage(L):
    ac, fe, ri, la = L('Tete_visage', 'acier sombre'), L('Tete_visage', 'acier sombre'), L('Tete_visage', 'acier sombre'), L('Tete_dedans_laiton', 'laiton vieux')
    # sourcils : deux toles en auvent, plongeantes vers le nez
    for s in (-1, 1):
        k = 0 if s > 0 else .05
        f = lambda t, v, off, s=s, k=k: S(s*(3+48*t), (-2.2-k+.98*t**.8)*(1-v)+(-1.18+.36*t)*v, off+.08+.34*np.interp(v, [0, .3, 1], [1, .72, 0])*(1-.35*t))
        coque(ac, f, np.linspace(0, 1, 15), V(0, .15, .3, .6, 1), .14, bosse=.024, s=3+s); t = np.linspace(0, 1, 18); jonc(ac, f(t, 0*t, .02), .06, 1.2, 6); t = np.linspace(.06, .95, 7); rivets(ri, f(t, 0*t+.84, .07), N(s*(3+48*t), 0*t-.9), .062)
    # levre superieure : fer plat rive qui borde la bouche et descend aux commissures
    a = np.linspace(-35.7, 35.7, 29); e = np.linspace(-4.98, LEVRE(35.7)-.16, 7); az = np.r_[-COIN(e), a, COIN(e[::-1])]; z = np.r_[e, LEVRE(a), e[::-1]]; bande(ac, S(az, z, .0), N(az, z), .22, .3); k = np.r_[1, 3, 5, np.arange(9, len(az)-8, 6), len(az)-V(6, 4, 2).astype(int)]; w = np.sign(az[k])*(np.abs(az[k]) > 35.5)*4.6; h = np.where(w == 0, .2, 0); rivets(ri, S(az[k]+w, z[k]+h, .0), N(az[k]+w, z[k]+h), .065)
    # mandibule
    f = lambda t, v, off: machoire(S(PIVOT*t, BAS_M(PIVOT*t)*(1-v)+HAUT_M(PIVOT*t)*v, off+.12+.27*np.where(v < PLI, v/PLI, (1-v)/(1-PLI))*(1-.6*np.abs(t))+.12*np.exp(-(t/.08)**2)*(1-v*.6)))
    coque(ac, f, np.sort(np.r_[np.linspace(-1, 1, 41), -.035, .035]), V(0, .15, .3, PLI, .62, .8, 1), .17, bosse=.028, s=8); t = np.linspace(-1, 1, 52)
    for v in (0, 1): jonc(ac, f(t, 0*t+v, .03), .085, 1.2, 7)
    for q in (-1, 1): coque(ac, lambda t, v, off: f(t, v, off+.13), q*np.linspace(.4, .86, 9), V(.1, .25, PLI, .7, .9), .1, bosse=.02, s=20+q)
    v = np.linspace(-.02, 1.03, 10); C = f(0*v, v, .1); bande(ac, C, C-f(0*v, v, -.6), .4, .12); rivets(ri, np.concatenate([f(0*v[2::3]+q, v[2::3], .15) for q in (-.028, .028)]), np.tile(V(-1, 0, .1), (6, 1)), .05); croc(ac, f(np.array(0.), np.array(.1), .06), V(.12, 0, -1), V(-1, 0, 0), .72, .4, .24, .1)
    for c in (-.24, .24): v = np.linspace(.04, .96, 8); C = f(0*v+c, v, .09); bande(fe, C, f(0*v+c, v, .4)-C, .26, .08); rivets(ri, C[[1, 3, 6]]+.05*(f(0*v+c, v, 1.)-f(0*v+c, v, 0))[[1, 3, 6]], (f(0*v+c, v, 1.)-f(0*v+c, v, 0))[[1, 3, 6]], .06)
    # herse : longues broches irregulieres sous la levre, l'une tordue ; quelques chicots sur la mandibule
    for a, l, w, g in ((-31, .72, .2, .1), (-25.5, 1.32, .25, -.02), (-19, .92, .2, .05), (-13.6, 1.52, .27, -.04), (-7.6, .55, .22, .2), (-1.4, 1.22, .24, .02), (5.2, 1.62, .27, -.03), (11.4, .84, .2, .06), (17, 1.4, .25, 0.), (23.6, 1.06, .23, -.08), (30.4, .8, .21, .05)): n = N(a, LEVRE(a)); croc(ac, S(a, LEVRE(a)+.03, -.03), V(0, 0, -1)-n*.05+V(0, g, 0), n, l, w, .19, .08)
    for a, l, w in ((-37, .62, .3), (-27, .46, .22), (-10.5, .5, .24), (1.5, .3, .22), (13.5, .58, .25), (22, .34, .2), (35.5, .74, .32)): c = f(a/PIVOT, 1., -.04); n = N(a, -4.5); croc(ac, c, V(0, 0, 1)-n*.12+V(0, rng.uniform(-.1, .1), 0), n, l, w, .2, .05)
    # pivots de la mandibule, tournes
    for s in (-1, 1):
        c, n = S(s*PIVOT, ZP, .2), N(s*PIVOT, ZP); tour(ac, c-n*.3, c, [(0, 0), (.56, 0), (.56, .34), (.5, .42), (.36, .44), (.34, .52), (.2, .56), (0, .56)], 24); h = np.linspace(0, 2*np.pi, 9)[:-1]; x = np.cross(n, UP); x /= np.linalg.norm(x); y = np.cross(n, x); rivets(la, [c+n*.12+(x*np.cos(q)+y*np.sin(q))*.44 for q in h], [n]*8, .05)
    return f


def encadre(L):
    """Joues des ouvertures laissees par les toles manquantes : cadre perce, nervures a nu."""
    ac, fe, ri = L('Tete_visage', 'acier sombre'), L('Tete_visage', 'acier sombre'), L('Tete_visage', 'acier sombre'); u = np.linspace(0, 2*np.pi, 41)[:-1]
    for c in (TEMPE, FLANC):
        p = lambda k: (c[0]+c[2]*k*np.sign(np.cos(u))*np.abs(np.cos(u))**.59, c[1]+c[3]*k*np.sign(np.sin(u))*np.abs(np.sin(u))**.59)
        a, z = p(1.); bande(fe, S(a, z, -.04), N(a, z), .24, .26, ferme=True); a, z = p(1.16); k = np.arange(0, 40, 3); rivets(ri, S(a[k], z[k], .0), N(a[k], z[k]), .045)
    for az, z0, z1 in ((-23.5, -.9, 1.05), (-39.5, -.9, 1.05), (-114, -3.3, -1.6), (-131, -3.3, -1.6)): z = np.linspace(z0, z1, 9); bande(fe, S(0*z+az, z, -.2), N(0*z+az, z), .13, .12)
    for z0, a0, a1 in ((.42, -51, -13), (-2.75, -147, -97)): a = np.linspace(a0, a1, 10); bande(fe, S(a, 0*a+z0, -.3), N(a, 0*a+z0), .15, .1)


# ------------------------------------------------------------------ dedans
def orbite(s): return S(s*24., -1.98, -.62)


def dedans(L):
    la, fe, tu, ch = L('Tete_dedans_laiton', 'laiton vieux'), L('Tete_dedans', 'fer rouille'), L('Tete_dedans', 'fer rouille'), L('Tete_cou_cuir', 'cuir')
    # colonne : vertebres tournees, jusqu'au cou coupe
    prof = [(0, -6.05), (.3, -6.05), (.34, -5.98)]
    for k in range(9): z = -5.9+.52*k; prof += [(.3, z), (.5, z+.05), (.54, z+.12), (.54, z+.27), (.5, z+.34), (.3, z+.39)]
    fe.tourne((.55, 0, 0), prof+[(.25, -1.2), (.25, .7), (0, .7)], 14, 1.6)
    for y in (-1, 1): arbre(fe, (.55, y*.78, -5.5), (.2, y*.7, -.6), .11, 8); arbre(fe, (.55, y*.78, -4.1), (.45, y*.75, -2.2), .19, 10)
    # train de la tempe
    n = N(-31, .1); c = S(-34, -.05, -.62); B = vers(n); roue_dentee(la, c, B, .74, 26, .16, 5, (3, 4)); roue_dentee(fe, c+B[:, 0]*.72+B[:, 1]*.64-n*.02, B, .37, 13, .2, 0, (), .5); arbre(fe, c-n*1.5, c+n*.16, .09, 8); roue_dentee(la, c-n*.5+B[:, 0]*.5-B[:, 1]*.2, B@rot(UP, .1), 1.06, 36, .14, 6, (20,)); arbre(fe, c+B[:, 0]*.72+B[:, 1]*.64-n*1., c+B[:, 0]*.72+B[:, 1]*.64+n*.2, .07, 8)
    # train de la nuque sud
    n = N(-122, -2.45); c = S(-126, -2.5, -.6); B = vers(n); roue_dentee(la, c, B, .9, 30, .18, 6, (11,)); roue_dentee(fe, c+B[:, 0]*.86+B[:, 1]*.72-n*.02, B, .38, 13, .22, 0, (), .5); arbre(fe, c-n*1.2, c+n*.2, .1, 8)
    # verins de mandibule, visibles aux commissures
    for s in (-1, 1): a, b = S(s*31, -2.95, -.75), machoire(S(s*30, -4.95, -.12)); d = (b-a)/np.linalg.norm(b-a); l = np.linalg.norm(b-a); tour(fe, a, b, [(0, 0), (.13, 0), (.15, .05), (.15, l*.55), (.18, l*.56), (.18, l*.63), (.075, l*.64), (.075, l), (0, l)], 10)
    # orbites : tringles d'attente devant la lueur, sans globe
    for s, T in ((-1, ((32, -2.75, 29, -1.3, .045), (8, -2.5, 48, -2.2, .035))), (1, ((36, -2.7, 33, -1.3, .045),))):
        for a0, z0, a1, z1, r in T: t = np.linspace(0, 1, 6); jonc(fe, S(s*(a0+(a1-a0)*t), z0+(z1-z0)*t, -.36-.1*np.sin(np.pi*t)), r, 1.2, 6)
    # conduites plaquees sous la tole
    for a0, a1, z0, z1, r in ((-60, 40, -.5, .75, .07), (-55, 60, .62, .3, .055), (-160, -80, -2.95, -1.9, .08), (70, 150, -1., -2.9, .08)): t = np.linspace(0, 1, 18); jonc(tu, S(a0+(a1-a0)*t, z0+(z1-z0)*t, -.42-.12*np.sin(t*9)), r, 1.2, 7)


def cou(L):
    """Conduites, courroies et cables du cou tranche, pendus a l'aplomb dans la scene."""
    fe, cu, la, no = L('Tete_dedans', 'fer rouille'), L('Tete_cou_cuir', 'cuir'), L('Tete_dedans_laiton', 'laiton vieux'), L('Tete_visage', 'acier sombre'); bouts = []
    for k in range(13):
        a = k*2.39996+.4; r = .75+.95*((k*7) % 13)/13; h = V(.75+r*np.cos(a)*.95, r*np.sin(a)*1.15, -2.2-.5*rng.random()); b = V(.75+(r+.15)*np.cos(a), (r+.15)*np.sin(a)*1.1, -4.7); A, B = W(h), W(b); l = rng.uniform(.35, 1.75); g = B+V(rng.uniform(-.25, .25), rng.uniform(-.25, .25), -l); g[2] = max(g[2], 1.25)
        t = np.linspace(0, 1, 13)[:, None]; P = (1-t)**3*A+3*(1-t)**2*t*(A*.4+B*.6)+3*(1-t)*t**2*(B+V(0, 0, -.25*l))+t**3*g; r = (.13, .08, .055, .1, .05)[k % 5]; jonc(cu if k % 5 == 2 else fe, P, r, 1.2, 8 if r > .07 else 6); d = P[-1]-P[-2]; d /= np.linalg.norm(d); bouts.append(P[-1])
        if r > .07: tour(la if k % 3 == 0 else fe, P[-1]-d*.16, P[-1], [(r*.72, .0), (r*1.05, 0), (r*1.45, .02), (r*1.45, .12), (r*1.12, .15), (r*1.12, .24), (r*.78, .24), (r*.7, .02)], 10)
    for y, l, w in ((-1.15, 2., .3), (.95, 1.35, .26), (.1, 1.7, .22)):       # courroies plates rompues
        A = W(V(1.35, y, -3.4)); t = np.linspace(0, 1, 16); P = A+np.stack([.18*np.sin(t*4+y), .12*np.sin(t*5+2*y), -(l+1.3)*t], -1); P[:, 2] = np.maximum(P[:, 2], 1.3); q = .5*np.sin(t*3+y); bande(cu, P, np.stack([np.cos(q), np.sin(q), 0*q], -1), w, .035)
    for a, b, f in ((V(.2, -1.45, -4.4), V(1.9, .6, -3.9), 1.5), (V(-.6, 1.3, -4.5), V(1.6, -.9, -4.), 1.15), (V(-.9, -.9, -4.6), V(-.2, 1.5, -4.4), .9)): t = np.linspace(-1, 1, 17); A, B = W(a), W(b); P = A+(B-A)*(t[:, None]+1)/2; P[:, 2] -= f*(np.cosh(1.6)-np.cosh(1.6*t))/(np.cosh(1.6)-1); jonc(cu, P, .045, 1.2, 6)
    return bouts


# ------------------------------------------------------------------ levage
def levage(L):
    p, q = L('Tete_chaines', 'fer'), L('Tete_chaines', 'fer'); att, prise = {}, {}
    def platine(nom, x, y): c = V(x, y, POUTRE); att[nom] = c; p.bloc(c-V(0, 0, .05), (.62, .5, .1), b=.02, use=.006); rivets(p, [c+V(i*.22, j*.16, -.1) for i in (-1, 1) for j in (-1, 1)], [-UP]*4, .055); return c-V(0, 0, .1)
    def lie(nom, az, z, x, y, fl=.008):
        c, n = W(S(az, z, .02)), N(az, z)@RW.T; h = platine(nom, x, y); d = h-c; a = oeil(p, q, c, n, d/np.linalg.norm(d)); b = h-d/np.linalg.norm(d)*.2; u = np.linspace(0, np.pi, 9); e = np.cross(d, V(1, 0, 0)); e /= np.linalg.norm(e); jonc(p, h+np.cos(u)[:, None]*e*.15+np.sin(u)[:, None]*(b-h)*1.05, .055, 1., 7); chaine(p, a, b+(h-b)*.1, fl); prise[nom] = c
    lie('oreille_sud', -83, -1.2, 30.9, 93.6); lie('oreille_nord', 84, -1.2, 30.9, 101.6); lie('nuque_nord', 128, -2.6, 30.9, 105., .014)
    # moufle et crochet, elingue a deux brins, au nord de la crete
    m = platine('crochet', 31.05, 98.72); o = m-V(0, 0, .5); y = V(0, 1, 0)
    for s in (-1, 1): tour(p, o+y*s*.13, o+y*s*.2, [(0, 0), (.4, 0), (.42, .02), (.42, .05), (.4, .07), (0, .07)], 20); [arbre(p, o+V(.24*k, s*.06, .05), m+V(.24*k, s*.06, .1), .022, 6) for k in (-1, 1)]
    tour(p, o-y*.09, o+y*.09, [(0, 0), (.33, 0), (.36, .03), (.27, .08), (.27, .1), (.36, .15), (.33, .18), (0, .18)], 20); arbre(p, o-y*.3, o+y*.3, .08, 10); tour(p, o-V(0, 0, .27), o-V(0, 0, 1.), [(0, 0), (.17, 0), (.19, .06), (.19, .14), (.1, .18), (.1, .3), (0, .3)], 14)
    c = o-V(0, 0, .82); u = np.linspace(np.pi*.5, -np.pi*1.02, 22); R = .3; C = np.stack([c[0]+R*np.cos(u)*1., 0*u+c[1], c[2]-.1+R*np.sin(u)*1.08], -1); k = np.interp(np.linspace(0, 1, 22), [0, .15, .55, .8, .93, 1], [.75, .95, 1.4, 1.1, .75, .25]); p.balaye(C, V([-.1, -.07], [0, -.1], [.1, -.07], [.13, 0], [.1, .07], [0, .1], [-.1, .07], [-.12, 0]), k, 1.2, haut=(0, 1, 0)); fond = c+V(0, 0, -.1-R+.02)
    for nom, az in (('nuque', 161), ('nuque_droite', 134)): h, n = W(S(az, -.35, .03)), N(az, -.35)@RW.T; d = fond-h; d /= np.linalg.norm(d); a = oeil(p, q, h, n, d); chaine(p, a, fond, .004); prise[nom] = h
    # chaine rompue, et son bout reste a l'anneau
    h = platine('rompue', 30.9, 91.7); chaine(p, h+V(0, 0, .02), h+V(-.22, .12, -3.35), 0, rompue=True); c, n = W(S(-104, -1.2, .02)), N(-104, -1.2)@RW.T; a = oeil(p, q, c, n, -UP); chaine(p, a, a-V(-.02, .06, .84), 0); prise['rompue'] = c; att['crochet_fond'] = fond
    return att, prise


# ------------------------------------------------------------------ lueur : uv et couleur du shader Brasier (R = force, V = graine)
def nappe(p, f, nu, nv, ux, uy, force, monde=True):
    a, b = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij'); P = f(a, b); g = rng.random(); p.grille(W(P) if monde else P, np.stack([a*ux, uy[0]+(uy[1]-uy[0])*b], -1), np.broadcast_to([force, g, 1.], P.shape))


def lueur(L):
    p = L('Tete_lueur', 'brasier')
    for x, y, l, z0, z1, k in ((-1.5, 0, 1.9, -5.8, -2.5, .62), (-1.3, -.8, 1., -5.5, -2.0, .7), (-1.2, .9, 1., -5.5, -2.2, .7), (.1, 0, 1.5, -5.2, -.6, .5)): nappe(p, lambda a, b: np.stack([x-.35*(1-a**2)*(x < -1.5)+.2*b, y+a*l*(1-.25*b), z0+(z1-z0)*b], -1), 7, 5, .95, (0., 1.), k)
    for s, k in ((-1, 1.), (1, .72)): nappe(p, lambda a, b: S(s*(26+21*a), -2.78+1.5*b, -.7), 9, 5, .62, (.05, .8), .7*k); nappe(p, lambda a, b: S(s*(20+11*a), -2.8+1.3*b, -.5), 5, 5, .8, (.02, .95), .85*k)


# ------------------------------------------------------------------ lumiere dans les sommets
BORD = lambda az: np.interp(np.abs(az), [0, 40, 57, 70, 90, 105, 125, 180], [-5.9, -5.4, -4.7, -4.6, -4.25, -3.8, -3.5, -3.45])


def dans(P): az, r = polaire(P); R = rayon(np.radians(az), P[..., 2])+.09; z = P[..., 2]; return (r < R) & (z < 1.4), az, z


def masque(P, s, pas=22):
    """Vrai la ou le segment P -> s ne traverse pas la coque."""
    t = np.linspace(.03, 1, pas); libre = np.ones(len(P), bool); av, _, _ = dans(P+(s-P)*t[0])
    for q in t[1:]: X = P+(s-P)*q; d, az, z = dans(X); libre &= ~((d != av) & (z > BORD(az)) & ((trou(az, z) < 0) | ((np.abs(az) < COIN(z)) & (z < HAUT_M(az)-.6)))); av = d
    return libre


def eclaire(v, n, mat):
    """R, V, B d'un objet, positions et normales de scene."""
    P, m = Wi(v), n@RW; i, az, z = dans(P-m*.0+m*.03); i = i & (z > BORD(az)-.2); B = np.zeros(len(P)); u = np.arange(7)*2.39996; D = FOSSE+np.stack([np.cos(u), np.sin(u), 0*u], -1)*(RAYON*np.sqrt((np.arange(7)+.5)/7))[:, None]; pres = P+m*.06
    def source(s, g, loi=2., plan=None): d = s-pres; r = np.linalg.norm(d, axis=1); c = np.clip(np.einsum('ij,ij->i', d, m)/r*.85+.15, 0, 1); c = c*(np.clip(-(d@plan)/r, 0, 1) if plan is not None else 1); return g*c/(1+(r/loi)**2)*masque(pres, s)
    for s in Wi(D): B += source(s, 1.55/7, 3.1, RW.T@UP)
    for s, g, l in ((V(-1.5, 0, -4.3), .95, 1.1), (V(-1.4, -.9, -3.4), .4, .9), (V(-1.4, .9, -3.4), .4, .9), (orbite(-1)+V(.3, 0, 0), .55, .5), (orbite(1)+V(.3, 0, 0), .55, .5), (V(.2, 0, -2.2), .35, 1.1)): B += source(s, g, l)
    B += i*.34*np.exp(-np.clip(z+4.6, 0, 9)/1.5); B *= 1+.25*fbm(v, 1.4, 2, 3); R = np.where(i, .05, .15+.13*np.clip(n[:, 2]*.5+.5, 0, 1)); T = .5+.32*fbm(v, .9, 3, 12)
    return np.clip(np.stack([R, T, B], -1), 0, 1)


def ecrit(L, chemin):
    """Meme format que Lot.ecrit, couleurs calculees apres le lissage des normales."""
    tete, corps, pos = [], [], 0
    for (nom, mat), p in L.o.items():
        v, n, uv, c, t = compile_(p, np.cos(np.radians(38.))); c = c if mat == 'brasier' else eclaire(v, n, mat); b = [a.astype(k).tobytes() for a, k in ((v[:, [0, 2, 1]], '<f4'), (n[:, [0, 2, 1]], '<f4'), (uv, '<f4'), (c, '<f4'), (t[:, [0, 2, 1]], '<i4'))]
        tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += b; pos += sum(map(len, b)); print(f'{nom:20s} {mat:14s} {len(t):6d} tri {len(v):6d} som  B moy {c[:, 2].mean():.2f} max {c[:, 2].max():.2f}')
    h = json.dumps(dict(objets=tete)).encode(); os.makedirs(os.path.dirname(chemin) or '.', exist_ok=True)
    with open(chemin, 'wb') as f: f.write(np.array([len(h)], '<i4').tobytes()+h); f.writelines(corps)
    print(len(tete), 'objets', sum(o['triangles'] for o in tete), 'triangles'); return tete


def fait(chemin, reperes):
    global RI
    P, U = charge(); RI = carte(P); L = Lot(); tole = L('Tete_casque', 'cinder Helm'); creux = L('Tete_dedans', 'fer rouille')
    f = visage(L); pose_scene(np.concatenate([P[P[:, 0, 2] < -3].reshape(-1, 3), f(np.linspace(-1, 1, 41), np.zeros(41), .1)])); encadre(L); dedans(L)
    q, u = decoupe(P, U); m = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]); g = q.mean(1); az, r = polaire(g); a = np.radians(az); i = (r < rayon(a, g[:, 2])+.06) & (-np.cos(a)*m[:, 0]+np.sin(a)*m[:, 1] < -.0) & (g[:, 2] > -5.6) & (g[:, 2] < 1.3)
    tole.quads(q[~i], u[~i]); creux.quads(q[i], tuile=1.6)
    for p in L.o.values(): p.q = [W(x) for x in p.q]
    bouts = cou(L); att, prise = levage(L); lueur(L); T = ecrit(L, chemin); Q = np.concatenate([x.reshape(-1, 3) for k, p in L.o.items() if k[0] == 'Tete_casque' for x in p.q]); l = lambda x: [round(float(y), 3) for y in x]
    json.dump(dict(centre=l(W(C0)), casque_min=l(Q.min(0)), casque_max=l(Q.max(0)), regard=l(RW@V(-1, 0, 0)), oeil_nord=l(W(S(24, -1.98))), oeil_sud=l(W(S(-24, -1.98))), bouche=l(W(S(0, -4.1, -.3))), tempe=l(W(S(*TEMPE[:2]))), point_bas={k: l(x[x[:, 2].argmin()]) for k, x in ((n, np.concatenate([q.reshape(-1, 3) for q in L(n, m).q])) for n, m in (('Tete_visage', 'acier sombre'), ('Tete_dedans', 'fer rouille'), ('Tete_cou_cuir', 'cuir')))}, pointe=l(Q[Q[:, 2].argmax()]), menton=l(W(f(np.array(0.), np.array(0.), .1))), poutre={k: l(v) for k, v in att.items()}, prises={k: l(v) for k, v in prise.items()}, fosse=l(FOSSE), triangles={f"{o['nom']}|{o['matiere']}": o['triangles'] for o in T}), open(reperes, 'w', encoding='utf-8'), indent=1)


if __name__ == '__main__': fait(*sys.argv[1:3])
