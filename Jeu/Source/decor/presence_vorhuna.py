"""Mains de Vorhuna, cimetiere : blender -b -P presence_vorhuna.py -- <ouverte|fermee|sol> <dossier> [pas]
Repere du monde du cimetiere : x est, y nord, z haut, metres ; sol a z = 0. Doigts 0 a 3 : index a auriculaire, 4 : pouce."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from forme import rot, fbm, bruit, lisse, _hash
from uzhrael_corps import champ, smin

V = lambda *a: np.array(a, float)
unit = lambda d: d/np.linalg.norm(d)
Z = V(0, 0, 1); DEG = np.pi/180; IPS = 30
TRI_CORPS = 51500; FOND = -2.2                # triangles du corps ; coupe sous terre
JOINT = np.array([2.25, 2.02, 1.74, 1.16])    # rayon aux articulations d'un doigt, du metacarpe au bout
GROS = (.97, 1., .96, .84, 1.12)              # finesse de chaque doigt
FLOU = .75                                    # fondu des poids entre deux os, metres


# --- squelettes
def chaine(o, l, plis, ecart, devie, T, A, D):
    """Doigt en cinematique directe : flexions vers la paume et deviations laterales, en degres."""
    e = ecart*DEG; d, x, n = A*np.cos(e)+T*np.sin(e), T*np.cos(e)-A*np.sin(e), D; P, R = [o], []
    for lj, f, k in zip(l, plis, devie):
        f, k = f*DEG, k*DEG; d, n = d*np.cos(f)-n*np.sin(f), n*np.cos(f)+d*np.sin(f); d, x = d*np.cos(k)+x*np.sin(k), x*np.cos(k)-d*np.sin(k)
        P.append(P[-1]+d*lj); R.append(np.stack([x, d, n], 1))
    return P, R


def arc(M, Q, l, dos, s, ratio=.55):
    """Doigt pose : trois os de M a Q, jointures du cote dos, flexion trouvee par dichotomie."""
    def plan(f): a = np.array([0, -f, -(1+ratio)*f]); return np.cumsum(np.c_[np.array(l)*np.cos(a), np.array(l)*np.sin(a)], 0)
    L, a, b = np.linalg.norm(Q-M), .0, 2.; assert L < sum(l), ('doigt trop court', L, sum(l))
    for _ in range(50): m = (a+b)/2; a, b = (m, b) if np.linalg.norm(plan(m)[2]) > L else (a, m)
    p = plan(a); t = np.arctan2(p[2, 1], p[2, 0]); e = unit(Q-M); u = unit(dos-e*(e@dos)); P = [M]+[M+e*(q[0]*np.cos(t)+q[1]*np.sin(t))+u*(q[1]*np.cos(t)-q[0]*np.sin(t)) for q in p]
    x = s*np.cross(e, u); print('FLEXION', round(a/DEG, 1)); return P, [reperes(P[j+1]-P[j], x, s) for j in range(3)]


def reperes(d, x, s):
    d = unit(d); x = unit(x-d*(d@x)); return np.stack([x, d, s*np.cross(x, d)], 1)


def suit(P, n, s):
    """Reperes d'une chaine donnee par ses points, dos vers n."""
    return [reperes(b-a, s*np.cross(unit(b-a), n), s) for a, b in zip(P, P[1:])]


def main_ouverte():
    """Main droite dressee, paume vers le sud et un peu vers la route."""
    s = -1; W = V(-25.2, 33.2, .6); A = unit(V(-.03, .10, 1)); D = V(-.24, .97, 0); D = unit(D-A*(A@D)); T = s*np.cross(A, D); S = .214; g = S*1.05
    mcp = [(29, 96, 3), (7.5, 101, 6), (-13.5, 95, 4), (-32, 84, -2)]; lg = [(44, 26, 21), (49, 30, 22), (46, 28, 21), (36, 21, 19)]
    plis = [(-6, 34, 26), (7, 20, 18), (-4, 42, 30), (2, 40, 22)]; ec = (23, 4, -13, -32); dv = [(0, -3, -9), (0, 3, 6), (0, 6, -8), (0, 9, 9)]
    C = [chaine(W+(T*a+A*b+D*c)*S, np.array(l)*g, f, e, k, T, A, D) for (a, b, c), l, f, e, k in zip(mcp, lg, plis, ec, dv)]
    P = [V(-20.6, 32.2, 5.2), V(-14.9, 31.4, 12.3), V(-8.6, 30.2, 15.3), V(-3.0, 29.6, 16.9)]; C.append((P, suit(P, unit(V(.25, .55, -.75)), s)))
    return dict(nom='Ouverte', s=s, W=W, T=T, A=A, D=D, B=V(-25., 33., -5.), P=[c[0] for c in C], R=[c[1] for c in C], os_nu=[(3, 1), (3, 2)], arrache=0, dense=9.)


def main_fermee():
    """Main gauche, avant-bras droit, poignet plie au sud, cinq doigts plantes."""
    s = 1; W = V(31.6, 32.1, 16.4); m = V(24.6, 10.4, 19.2); A = unit(m-W); D = unit(Z-A*A[2]); T = s*np.cross(A, D); g = .256
    mcp = [m+T*5.5-A*.7-D*.9, m, m-T*5.2-A*1.1-D*.6, m-T*9.6-A*3.4-D*2.9]; lg = [(45, 26.5, 21), (49, 30, 22.5), (46, 28.5, 21.5), (36, 22, 19.5)]
    bouts = [V(13.4, 3.6, -.8), V(21.2, -2.6, -.9), V(29.8, -3.1, -.8), V(37.6, 3.0, -.75)]; dos = [V(-.5, -.45, .75), V(-.1, -.5, .85), V(.12, -.5, .85), V(.55, -.4, .7)]
    C = [arc(a, b, np.array(l)*g, d, s) for a, b, l, d in zip(mcp, bouts, lg, dos)]
    C.append(arc(W+A*3.2+T*4.6-D*2.2, V(11.2, 16.2, -.8), np.array((46, 34, 33))*g, V(-.45, .30, .85), s, .8))
    return dict(nom='Fermee', s=s, W=W, T=T, A=A, D=D, B=V(33., 38.6, -5.), P=[c[0] for c in C], R=[c[1] for c in C], os_nu=[], arrache=2, dense=6.5)


def lateral(H):
    """Axe de l'avant-bras, travers cote pouce, dos."""
    F = unit(H['W']-H['B']); l = unit(H['T']-F*(F@H['T'])); return F, l, H['s']*np.cross(l, F)


# --- volumes : ('c', a, b, ra, rb, k, signe) ou ('e', centre, rayons, repere, 0, k, signe)
class Volumes(list):
    def c(self, a, b, ra, rb, k=.4, s=1): self.append(('c', np.asarray(a, float), np.asarray(b, float), ra, rb, k, s))
    def e(self, o, r, R=None, k=.4, s=1): self.append(('e', np.asarray(o, float), V(*r), np.eye(3) if R is None else R, 0, k, s))


def doigt(L, P, R, g, nus, i):
    """Doigt de famine : os, cordes laterales, tendon du dos, jointures larges, tiges creusees."""
    r = JOINT*g
    for j in range(3):
        a, b = P[j], P[j+1]; x, d, n = R[j].T; m = (a+b)/2; w = .50*(r[j]+r[j+1])*.74
        if (i, j) in nus:
            for c, z, u in ((.62, -.35, .75), (-.55, .45, .55), (.1, -.75, 1.)): q = a+(b-a)*u; L.c(a+x*c*r[j]*.8+n*z*r[j], (a+q)/2+x*c*.55*g+n*z*.6*g, .30, .20, .15); L.c((a+q)/2+x*c*.55*g+n*z*.6*g, q+x*c*r[j+1]*.7+n*z*r[j+1]*.7, .20, .24, .15)
            continue
        fin = .55 if (i, j+1) in nus else 1.
        if fin < 1: b = a+(b-a)*fin; m = (a+b)/2
        L.c(a, m, r[j]*.74, w, .35); L.c(m, b, w, r[j+1]*.74*(.8 if fin < 1 else 1), .35)
        for c in (-1, 1): L.c(a+x*c*r[j]*.60-n*.25, m+x*c*w*.62-n*.3, .52*g, .40*g, .30); L.c(m+x*c*w*.62-n*.3, b+x*c*r[j+1]*(.60 if j < 2 else .3)-n*.25, .40*g, .50*g*(1 if j < 2 else .7), .30)
        L.c(a+n*r[j]*.70, m+n*w*.86, .42*g, .34*g, .22); L.c(m+n*w*.86, b+n*r[j+1]*.66*(1 if j < 2 else .3), .34*g, .38*g, .22); L.c(a-n*r[j]*.55, b-n*r[j+1]*.45, .66*g, .60*g, .45)
        if j: L.e(a, (r[j]*1.03, r[j]*.92, r[j]*.98), R[j], .35); L.e(a+n*r[j]*.35+x*r[j]*.45, (r[j]*.55,)*3, None, .3); L.e(a+n*r[j]*.35-x*r[j]*.45, (r[j]*.55,)*3, None, .3)
        else: L.e(a, (r[0]*.98, r[0]*1.0, r[0]*1.02), R[0], .7)
        if j == 2: L.e(a+(b-a)*.60-n*.22*g, (1.25*g, np.linalg.norm(b-a)*.44, 1.02*g), R[2], .35)


def paume(L, H):
    """Metacarpiens saillants, peau creusee entre eux, eminences fondues, tendons tires des deux cotes."""
    W, T, A, D = H['W'], H['T'], H['A'], H['D']; M = [P[0] for P in H['P'][:4]]; q = lambda x, y, z: W+T*x+A*y+D*z; carpe = [q(2.7, 3.4, .4), q(.9, 3.8, .7), q(-1.0, 3.6, .6), q(-2.7, 3.0, .1)]
    L.e(q(0, 1.6, 0), (5.0, 3.6, 2.9), np.stack([T, A, D], 1), 1.0)
    for i, (a, b) in enumerate(zip(carpe, M)):
        m = a*.5+b*.5+D*.35; L.c(a, m, 1.75, 1.22, .6); L.c(m, b, 1.22, 1.75, .6); L.c(q((-.6, -.2, .2, .7)[i]*-1.6, .6, 2.6), a*.45+b*.55+D*(1.75+.1*i), .46, .36, .25); L.c(a*.45+b*.55+D*(1.75+.1*i), b+D*1.75, .36, .44, .25)
        if H['nom'] == 'Fermee': L.c(a*.35+b*.65-D*1.5, b-D*1.3, .75, .95, .7)
    for a, b, c, d in zip(carpe, M, carpe[1:], M[1:]):
        for t in np.linspace(.05, .93, 10): r = 1.45-.62*min(t*1.6, 1); L.c(a+(b-a)*t-D*.35, c+(d-c)*t-D*.35, r, r, .8)
    p = H['P'][4]; L.c(q(3.2, 1.8, -1.2), p[0], 2.2, 2.1, .9); L.e((q(2.4, 5, -1.8)*.4+p[0]*.25+p[1]*.35), (2.0, 5.2, 1.7), reperes(p[1]-p[0], T, H['s']), 1.0); palmure(L, p, carpe[0], M[0], D)
    L.c(q(-4.0, 2.4, -1.4), M[3]*.7+q(-4, 2.4, -1.4)*.3-D*.6, 2.0, 1.25, .9)
    if H['nom'] == 'Ouverte': return coussins(L, H, q, M)
    for x, i in ((1.0, 0), (.3, 1), (-.4, 2), (-1.1, 3)): L.c(q(x, 0, -2.7), M[i]*.62+carpe[i]*.38-D*1.5, .52, .40, .30)


def coussins(L, H, q, M):
    """Face interne : masse du pouce, talon de la main, bourrelets sous les doigts, pulpe des phalanges, creux central."""
    A, D, P, R = H['A'], H['D'], H['P'], H['R']; p = P[4]
    L.e(q(4.7, 7.6, -2.7), (3.0, 5.9, 2.9), reperes(p[1]-q(2.2, 2.4, -1.4), H['T'], H['s']), .9); L.e(p[0]*.35+p[1]*.65-D*.7, (2.1, 4.2, 2.0), R[4][0], .9)
    L.e(q(-4.9, 7.6, -1.7), (2.3, 6.0, 2.6), np.stack([H['T'], A, D], 1), .9)
    for m, x in zip(M, (1.9, 2.0, 1.9, 1.7)): L.e(m-A*1.9-D*1.35, (x, 2.0, 1.55), np.stack([H['T'], A, D], 1), .7)
    for i in range(5):
        for j in range(3):
            if (i, j) in H['os_nu'] or (i == 4 and j == 0): continue
            c, n = (P[i][j]+P[i][j+1])/2, R[i][j][:, 2]; e = JOINT[j]*GROS[i]; L.e(c-n*e*.62, (e*.80, np.linalg.norm(P[i][j+1]-P[i][j])*.36, e*.66), R[i][j], .45)


def valeur(L, p):
    """Distance signee des volumes au point p."""
    D = 9.
    for K, a, b, ra, rb, k, s in L:
        if K == 'c': d = b-a; t = np.clip((p-a)@d/(d@d), 0, 1); f = np.linalg.norm(p-a-d*t)-(ra+(rb-ra)*t)
        else: w = (p-a)@ra/b; k0 = np.linalg.norm(w); f = k0*(k0-1)/max(np.linalg.norm(w/b), 1e-6)
        if abs(f) < 9: D = float(smin(np.float64(D), np.float64(f), k)) if s > 0 else -float(smin(np.float64(-D), np.float64(f), k))
    return D


# travers cote pouce, hauteur : pli de vie, pli de tete, pli de coeur, pli du poignet
PLIS_MAIN = [[(6.6, 14.4), (4.4, 13.4), (2.6, 11.4), (1.5, 8.6), (1.1, 5.6), (1.4, 3.0)], [(6.2, 15.2), (3.6, 14.4), (1.0, 13.0), (-2.2, 11.6), (-4.8, 9.6)], [(-7.4, 14.2), (-4.6, 15.3), (-2.2, 16.0), (.8, 17.0), (3.2, 18.6)], [(-4.4, .9), (0, 1.3), (4.4, .9)]]


def plis_paume(L, H):
    """Plis de flexion creuses sur la peau de la paume et sous les jointures des doigts."""
    W, T, A, D = H['W'], H['T'], H['A'], H['D']; C = []
    def peau(o, n):
        for z in np.arange(6.5, -1.2, -.12):
            if valeur(L, o-n*z) < .05: return o-n*z
    for l in PLIS_MAIN:
        l = np.array(l); u = np.linspace(0, len(l)-1, 5*len(l)); X = [peau(W+T*np.interp(v, range(len(l)), l[:, 0])+A*np.interp(v, range(len(l)), l[:, 1]), D) for v in u]
        C += [(a, b, .62) for a, b in zip(X, X[1:]) if a is not None and b is not None and np.linalg.norm(a-b) < 2.2]
    for i in range(5):
        for j in range(1, 3):
            if (i, j) in H['os_nu'] or (i, j-1) in H['os_nu']: continue
            x, d, n = H['R'][i][j].T; e = JOINT[j]*GROS[i]; X = [peau(H['P'][i][j]+x*e*v, n) for v in (-.8, -.4, 0, .4, .8)]; C += [(a, b, .42) for a, b in zip(X, X[1:]) if a is not None and b is not None and np.linalg.norm(a-b) < 1.6]
    for a, b, r in C: L.c(a, b, r, r, .22, -1)
    print('PLIS', len(C))


def palmure(L, p, a, b, D):
    """Voile de peau tendu entre le pouce et l'index, bord libre creuse."""
    for t in np.linspace(0, 1, 9):
        u, v = p[0]*(1-t*.80)+p[1]*t*.80, a*(1-t*.62)+b*t*.62-D*.6; m = (u+v)/2-(p[1]-p[0])*.10*t; e = 1.35-.75*t; L.c(u, m, e+.3, e, .7); L.c(m, v, e, e+.3, .7)


def avant_bras(L, H):
    """Radius, cubitus et tendons sous une peau vide."""
    F, l, n = lateral(H); W, B = H['W'], H['B']; h = np.linalg.norm(W-B); p = lambda x, t, z: W-F*t+l*x+n*z
    L.c(p(0, -.4, 0), p(0, h, 0), 2.5, 2.9, 1.4); L.c(p(3.3, .2, 0), p(3.0, 6, .1), 2.15, 1.55, .8); L.c(p(3.0, 6, .1), p(3.5, h, 0), 1.55, 1.9, .8); L.c(p(-3.2, .4, .3), p(-2.9, 6, .4), 1.95, 1.4, .8); L.c(p(-2.9, 6, .4), p(-3.4, h, .3), 1.4, 1.7, .8)
    L.e(p(-3.3, .9, 1.3), (1.5, 1.7, 1.5), None, .5); L.e(p(3.9, .6, .2), (1.4, 2.0, 1.6), None, .6)
    for x, z, r in ((1.0, -2.6, .55), (-.4, -2.75, .5), (-2.0, -2.35, .5), (2.5, -2.1, .42), (.9, 2.5, .48), (-.8, 2.6, .46), (2.4, 2.2, .42)): L.c(p(x*.8, -.6, z), p(x*1.25, h*.55, z*1.02), r*.9, r*1.15, .28); L.c(p(x*1.25, h*.55, z*1.02), p(x*1.4, h, z), r*1.15, r, .28)


def chairs(L, H, rng):
    """Paquets de viande qui pendent des plaies et des jointures, courts et epais."""
    for i, j, t, l in H['chairs']:
        p = H['P'][i][j]*(1-t)+H['P'][i][j+1]*t; a = p-Z*1.1*GROS[i]; m = a-Z*l*.5+rng.normal(0, .18, 3); L.c(p, a, .9, .75, .4); L.c(a, m, .70, .52, .25); L.c(m, m-Z*l*.5+rng.normal(0, .2, 3), .50, .22, .2)


def os_doigts(H):
    """Phalanges nues : tige fine, base evasee, double condyle en tete."""
    L = Volumes()
    for P, R, g in zip(H['P'], H['R'], GROS):
        r = JOINT*g
        for j in range(3):
            x, d, n = R[j].T; a, b = P[j]+d*.35, P[j+1]-d*.55; m = (a+b)/2; w = .33*r[j]
            L.c(a, m, r[j]*.52, w, .5); L.c(m, b, w, r[j+1]*(.46 if j < 2 else .30), .5); L.e(a, (r[j]*.72, r[j]*.48, r[j]*.66), R[j], .4)
            if j < 2:
                for c in (-1, 1): L.e(b+x*c*r[j+1]*.42, (r[j+1]*.34, r[j+1]*.50, r[j+1]*.60), R[j], .12)
            else: L.e(b-d*.2, (r[3]*.75, .55, r[3]*.42), R[j], .3)
    F, l, n = lateral(H); W = H['W']; h = np.linalg.norm(W-H['B']); M, T, A, D = [P[0] for P in H['P'][:4]], H['T'], H['A'], H['D']
    for x in (3.1, -3.0): L.c(W+l*x-F*.6, W+l*x*.95-F*6, 1.45, .95, .6); L.c(W+l*x*.95-F*6, W+l*x*1.05-F*h, .95, 1.15, .6)
    for i, b in enumerate(M): L.c(W+T*(2.7-1.8*i)+A*3.6+D*.4, b, .95, .85, .5); L.e(b+A*.1, (1.35, 1.2, 1.45), np.stack([T, A, D], 1), .4)
    return L


def plaies(H):
    """Creusements a bord dechire : (centre, rayons, repere)."""
    P, R, W, T, A, D = H['P'], H['R'], H['W'], H['T'], H['A'], H['D']; F, l, n = lateral(H); G = np.stack([T, A, D], 1); Lb = np.stack([l, F, n], 1); q = lambda x, y, z: W+T*x+A*y+D*z
    def au(i, j, t, x, z, r): a = P[i][j]*(1-t)+P[i][j+1]*t; return a+R[i][j][:, 0]*x+R[i][j][:, 2]*z, r, R[i][j]
    if H['nom'] == 'Ouverte':
        return [au(0, 1, .02, 1.2, -1.4, (1.5, 2.0, 1.3)), au(4, 1, .52, -.3, 1.5, (1.5, 2.5, 1.15)), au(2, 0, .55, -.6, -1.6, (.95, 2.6, 1.0)), au(1, 1, .5, .7, -1.5, (.8, 1.9, .9)), (W+l*2.6+F*1.2-n*2.6, (1.5, 3.4, 1.5), Lb),
                (q(-.7, 14.6, 2.3), (.72, 3.7, 2.9), G), (q(-5.0, 13.2, 2.3), (.60, 2.4, 2.9), G), (P[3][0]*.42+P[3][1]*.58+R[3][0][:, 2]*1.1, (1.7, 1.2, .8), R[3][0])]
    return [(P[1][0]+D*2.0-T*.2-A*.6, (1.2, 3.4, 1.2), np.stack([unit(T+A*.35), unit(A-T*.35), D], 1)), au(2, 1, .10, .4, 1.8, (1.1, 3.0, 1.2)), au(0, 2, .45, -1.0, -1.3, (1.0, 1.7, 1.1)), au(4, 1, .75, .2, 1.6, (1.1, 2.0, 1.0)), au(1, 1, .6, -1.3, .2, (.9, 1.9, .9)), au(3, 0, .55, .2, 1.6, (1.1, 2.4, .9)), au(1, 1, .95, .1, 1.7, (1.15, 1.7, 1.1)), au(0, 1, .06, .2, 1.8, (1.2, 1.9, 1.2)), au(3, 2, .10, -.2, 1.4, (.9, 1.5, .9)),
            (q(2.6, 14.5, 0), (.62, 3.4, 4.5), G), (W-l*3.0-F*10+n*1.6, (1.3, 3.6, 1.3), Lb)]


CHAIRS = dict(Ouverte=[(0, 1, .1, 2.6), (1, 1, .55, 1.8), (2, 0, .5, 2.4), (4, 1, .35, 1.0), (3, 0, .5, 2.6)], Fermee=[(0, 0, .55, 2.2), (1, 0, .4, 2.6), (2, 0, .5, 2.0), (4, 0, .45, 2.4), (3, 0, .35, 1.6), (0, 1, .85, 1.5), (2, 1, .7, 1.7), (1, 2, .1, 1.3), (4, 1, .7, 1.4)])


def volumes(H):
    L = Volumes(); H['chairs'] = CHAIRS[H['nom']]; paume(L, H); avant_bras(L, H)
    for i in range(5): doigt(L, H['P'][i], H['R'][i], GROS[i], H['os_nu'], i)
    if H['nom'] == 'Ouverte': plis_paume(L, H)
    chairs(L, H, np.random.default_rng(5)); return L


# --- os d'animation
def os_repos(H):
    """nom -> (parent, tete, bout)"""
    P = H['P']; W = H['W']; bas = V(*(W-(W[2]+1.)/unit(W-H['B'])[2]*unit(W-H['B']))) if W[2] > 3 else W-Z*2.4
    B = dict(racine=(None, bas-Z*2, bas)); pere = 'racine'
    if H['nom'] == 'Fermee': B['avant'] = ('racine', bas, W); pere = 'avant'
    B['poignet'] = (pere, W, W+H['A']*8)
    for i in range(5):
        for j in range(3): B[f'd{i}{j}'] = ('poignet' if j == 0 else f'd{i}{j-1}', P[i][j], P[i][j+1])
    return B


def segments(H):
    """os -> segments (a, b, rayon) qui servent aux poids."""
    P, W, A, T = H['P'], H['W'], H['A'], H['T']; S = {f'd{i}{j}': [(P[i][j], P[i][j+1], 1.5)] for i in range(5) for j in range(3)}
    S['poignet'] = [(W+A*1.5+T*(2.4-1.6*i), P[i][0], 1.6) for i in range(4)]+[(W+A*1.5, P[4][0], 2.2)]
    if H['nom'] == 'Fermee': F, l, n = lateral(H); S['avant'] = [(W+l*x, H['B']+l*x, 2.) for x in (-3., 0, 3.)]
    return S


def dist_seg(v, a, b): d = b-a; t = np.clip((v-a)@d/(d@d), 0, 1); return np.linalg.norm(v-a-t[:, None]*d, axis=1)


def poids(v, H, S):
    """Noms, matrice de poids : voisinage de l'os le plus proche ; le ras du sol tient a la racine."""
    N = list(S); E = np.stack([np.min([dist_seg(v, a, b)-r for a, b, r in S[n]], 0) for n in N], 1); w = np.exp(-(E-E.min(1)[:, None])/FLOU); w[w < .03] = 0; w /= w.sum(1)[:, None]
    z = v[:, 2]; bas = 1-(lisse(-.5, 13., z) if H['nom'] == 'Fermee' else lisse(.2, 7., z)); k = [i for i, n in enumerate(N) if n in ('avant', 'poignet')]; r = (w[:, k].sum(1)*bas)[:, None]; w[:, k] *= (1-bas)[:, None]; return ['racine']+N, np.c_[r, w]


def deplie(v, H, N, w):
    """Coordonnees de peau : travers, longueur cumulee, epaisseur, continues d'un os a l'autre."""
    P, R = H['P'], H['R']; F, l, n = lateral(H); G = np.stack([H['T'], H['A'], H['D']], 1); Q = np.zeros_like(v)
    for k, o in enumerate(N):
        if o == 'poignet': q = (v-H['W'])@G
        elif o in ('racine', 'avant'): q = (v-H['W'])@np.stack([l, F, n], 1)
        else: i, j = int(o[1]), int(o[2]); d = (P[i][0]-H['W'])@G; d[1] += sum(np.linalg.norm(P[i][q+1]-P[i][q]) for q in range(j)); q = (v-P[i][j])@R[i][j]+d
        Q += w[:, k, None]*q
    return Q


# --- maillage
def tire(D, lo, h, v):
    """Lecture trilineaire de la grille."""
    p = (v-lo)/h; i = np.clip(np.floor(p).astype(int), 0, np.array(D.shape)-2); u = p-i; r = 0.
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r+np.where(a, u[:, 0], 1-u[:, 0])*np.where(b, u[:, 1], 1-u[:, 1])*np.where(c, u[:, 2], 1-u[:, 2])*D[i[:, 0]+a, i[:, 1]+b, i[:, 2]+c]
    return r


def surface(H, h):
    """Chair creusee par les plaies, os en dessous ; renvoie quads et part d'os nu."""
    import openvdb
    L = volumes(H); pts = np.array([p for P in H['P'] for p in P]+[H['W'], H['B']]); lo, hi = pts.min(0)-4.5, pts.max(0)+4.5; lo[2] = FOND-2*h; hi[2] = min(hi[2], 47)
    C, lo = champ(L+[('e', o, V(*r), R, 0, .12, -2) for o, r, R in plaies(H)], h, lo, hi); O, _ = champ(os_doigts(H), h, lo, hi); k = .12; g = np.clip(.5+.5*(O-C)/k, 0, 1); D = O*(1-g)+C*g-k*g*(1-g)
    z = lo[2]+np.arange(D.shape[2])*h; D = np.maximum(D, (FOND-z)[None, None].astype(np.float32)); G = openvdb.FloatGrid(3*h); G.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h).astype(np.float32))); v, q = G.convertToQuads(0.); v = v*h+lo
    return v, q[:, ::-1].astype(np.int64), lisse(-.02, .14, tire(C, lo, h, v)-tire(O, lo, h, v))


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def dehors(v, f): t = v[f]; return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def cellules(p, s):
    """Voronoi 3D : ecart entre les deux germes les plus proches, et tirage propre a la cellule."""
    i = np.floor(p).astype(np.int64); d1 = np.full(len(p), 9.); d2 = d1.copy(); t = np.zeros(len(p))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                j = i+[a, b, c]; g = np.stack([_hash(j[:, 0], j[:, 1], j[:, 2], s+k) for k in range(3)], 1); d = np.linalg.norm(j+.15+.7*g-p, axis=1); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); t = np.where(m, g[:, 0], t); d1 = np.where(m, d, d1)
    return d2-d1, t


def croute(v, n, H, nu):
    """Relief de peau brulee et part de chair a vif : ecailles, fentes, bourrelets, plis de jointure."""
    N, w = poids(v, H, segments(H)); Q = deplie(v, H, N, w); q = Q+np.stack([fbm(Q, .35, 3, 40+k) for k in range(3)], 1)*.9
    e, t = cellules(q/[2.7, 5.2, 2.7], 7); e2, t2 = cellules(q/[1.1, 1.7, 1.1], 19); m = lisse(-.02, .34, fbm(Q, .11, 2, 3)); f = np.exp(-(e/(.05+.07*m))**2); f2 = np.exp(-(e2/.12)**2); ride = np.abs(bruit(Q*[1.5, .22, 1.5], 1., 61)); a = 1-.48*w[:, [k for k, o in enumerate(N) if o[0] == 'd']].sum(1)
    r = -(.05+.62*m)*a*f+(.03+.10*m)*a*np.exp(-((e-.21)/.09)**2)+(t-.5)*(.05+.10*m)*a-(.03+.07*m)*f2+fbm(v, .55, 3, 2)*.13*a-.13*np.clip(1-ride*3.2, 0, 1)*(1-.5*m)
    for i in range(5):
        for j in (1, 2):
            if (i, j) in H['os_nu']: continue
            x, d, k = H['R'][i][j].T; a = H['P'][i][j]; p = v-a; s = p@unit(d+H['R'][i][j-1][:, 1]); g = np.exp(-(np.linalg.norm(p, axis=1)/(JOINT[j]*GROS[i]*1.45))**4); r -= g*.13*(.5+.5*np.cos(2*np.pi*(s+.12*bruit(v, 1.1, 9))/.72))*lisse(-.2, .5, np.abs(n@k))
    pres = 1-lisse(H['dense'], H['dense']+2.5, v[:, 2]); e3, t3 = cellules(q/[.72, 1.05, .72], 23); r += pres*((t3-.5)*.10-.11*np.exp(-(e3/.14)**2)+fbm(v, 2.1, 2, 6)*.06)
    vif = np.maximum(.95*lisse(.45, .9, f)*m, .4*f2*m*lisse(.4, .8, t)); vif = np.maximum(vif, pres*lisse(.86, .98, t3+.10*bruit(v, 2.3, 17))*.62)
    for o, R_, M in plaies(H): g = (v-o)@M/np.array(R_); vif = np.maximum(vif, lisse(1.42, 1.08, np.linalg.norm(g, axis=1)+.42*bruit(v, .55, 12)+.16*bruit(v, 1.6, 13)))
    nu = np.clip(nu, 0, 1); return (r*(1-nu)+nu*(fbm(v, 1.6, 3, 4)*.09-.10*np.clip(1-np.abs(bruit(v*[1, 1, .5], 1.3, 71))*4, 0, 1))), vif*(1-nu)


def allege(v, q, n, dense):
    """Quads -> n triangles, plus serres sous la hauteur `dense`."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name='g')
    haut = lisse(dense-1.5, dense+1.5, v[:, 2])
    for k in range(5): i = np.flatnonzero((haut >= k/5-1e-6) & (haut < (k+1)/5+(k == 4))); g.add(i.tolist(), (.04, .2, .45, .75, 1.)[k], 'REPLACE')
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); m.vertex_group = 'g'; m.vertex_group_factor = 1.; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    w = np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co', w); f = np.zeros(len(e.loop_triangles)*3, 'i4'); e.loop_triangles.foreach_get('vertices', f); w, f = w.reshape(-1, 3), f.reshape(-1, 3); bpy.data.objects.remove(o); return w, dehors(w, f)


def corps(H, h):
    """Corps complet : sommets, triangles, genre (r os, a chair a vif)."""
    v, q, nu = surface(H, h); f = np.r_[q[:, :3], q[:, [0, 2, 3]]]; f = dehors(v, f); n = normales(v, f); r, vif = croute(v, n, H, nu); p = v+n*r[:, None]; K = KDTree(len(p))
    for i, x in enumerate(p): K.insert(x, i)
    K.balance(); w, t = allege(p, q, TRI_CORPS, H['dense']); i = np.array([K.find(x)[1] for x in w]); C = np.zeros((len(w), 4)); C[:, 0], C[:, 3] = np.clip(nu[i], 0, 1)*(.74+.26*bruit(w, .9, 33)), vif[i]; return w, t, C


# --- pieces rapportees
class Pieces:
    """Accumule des pieces : sommets, triangles, genre, poids par sommet."""
    def __init__(self, H, v, f): self.H, self.S, self.v, self.f, self.c, self.w, self.n = H, segments(H), [], [], [], [], 0; self.A = BVHTree.FromPolygons(v.tolist(), f.tolist()); self.peaux, self.noir = [], []
    def ajoute(self, v, f, c, w, noir=None): self.noir.append(np.ones(len(v)) if noir is None else noir); self.v.append(v); self.f.append(f+self.n); self.c.append(c); self.w.append(w); self.n += len(v)
    def poids(self, p): N, w = poids(np.atleast_2d(p), self.H, self.S); return {o: float(x) for o, x in zip(N, w[0]) if x > .03}
    def touche(self, p, n, recul=4.):
        """Point de peau vu depuis p+n*recul ; None si rien."""
        a, b, *_ = self.A.ray_cast(Vector(p+n*recul), Vector(-n), recul*2); return (None, None) if a is None else (np.array(a), np.array(b))


def feuille(P, N, ep):
    """Coque epaisse sur une grille (nu, nv, 3) : dessus, dessous, tranches ; renvoie v, f, part de dessous."""
    a, b = P.shape[:2]; v = np.r_[(P+N*ep[..., None]*.5).reshape(-1, 3), (P-N*ep[..., None]*.5).reshape(-1, 3)]; k = a*b; f = []
    for i in range(a-1):
        for j in range(b-1): p, q, r, s = i*b+j, (i+1)*b+j, (i+1)*b+j+1, i*b+j+1; f += [(p, q, r), (p, r, s), (p+k, r+k, q+k), (p+k, s+k, r+k)]
    bord = [i*b for i in range(a)]+[(a-1)*b+j for j in range(1, b)]+[i*b+b-1 for i in range(a-2, -1, -1)]+[j for j in range(b-2, 0, -1)]
    for p, q in zip(bord, bord[1:]+bord[:1]): f += [(p, p+k, q+k), (p, q+k, q)]
    f = np.array(f); return v, dehors(v, f), np.repeat([0., 1.], k)


def plaque(K, p, n, bas, t, rng, nu=5, nv=6):
    """Ecaille de cuir : tenue en haut, decollee en bas, bord irregulier."""
    x = unit(np.cross(n, bas)); y = unit(np.cross(x, n)); y = y if y@bas > 0 else -y; P, N = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); leve = rng.uniform(.12, .75)*t[1]*.36; a = rng.uniform(-.3, .3)
    for i, u in enumerate(np.linspace(-1, 1, nu)):
        for j, w in enumerate(np.linspace(0, 1, nv)):
            serre = np.sqrt(max(1-(2*w-1)**4*.72, .05))*(1+.16*rng.normal()); o = p+x*(u*t[0]*.5*serre+a*w*t[0])+y*((w-.35)*t[1]*(1-.16*u*u)+rng.normal(0, .06)*t[1]); h, m = K.touche(o, n, 2.5)
            if h is None or abs((h-p)@n) > 1.1 or m@n < .25: return None
            m = unit(m+n); P[i, j] = h+m*(.03+leve*w**2.2*(1+.35*u*a*3)+.05*abs(u)*w); N[i, j] = m
    v, f, d = feuille(P, N, np.full((nu, nv), rng.uniform(.13, .22)*min(1, .35+.35*t[1]))); return v, f, np.c_[np.zeros((len(v), 3)), .7*d]


def plaques(K, v, f, H, n, rng, pied=False):
    """Semis d'ecailles sur la peau, hors os nu, plus frequent la ou l'on passe et sur la paume."""
    t = v[f]; g = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = np.linalg.norm(g, axis=1); c = t.mean(1); z = c[:, 2]; k = a*(z > .4)*(z < H['dense']) if pied else a*(z > .8)*(1+1.5*(z < 8)); pris = []; m = 0
    for i in rng.choice(len(f), 900, p=k/k.sum(), replace=False):
        if m >= n: break
        l = rng.uniform(.55, 1.35) if pied else rng.uniform(1.5, 3.4)*(.72 if z[i] < 7 else 1.); nn = g[i]/a[i]
        if any(np.linalg.norm(c[i]-q) < (l+r)*.52 for q, r in pris) or any(np.linalg.norm((c[i]-o)@M/np.array(r)) < 1.3 for o, r, M in plaies(H)) or K.touche(c[i]-nn*.0, nn, 1.2)[0] is None: continue
        if any((i_, j_) in H['os_nu'] and dist_seg(c[i][None], H['P'][i_][j_], H['P'][i_][j_+1])[0] < 2.4 for i_, j_ in H['os_nu']): continue
        r = plaque(K, c[i], nn, unit(-Z+rng.normal(0, .5, 3)), (l*rng.uniform(.6, .95), l), rng, *((4, 5) if pied else (5, 6)))
        if r is not None and np.linalg.norm(r[0]-c[i], axis=1).max() < l*1.3: K.ajoute(*r, [K.poids(c[i])]*len(r[0])); pris.append((c[i], l)); m += 1
    print('plaques', m)


def lambeau(K, i, j, t, ang, l, larg, rng, libre):
    """Peau arrachee qui pend : langue epaisse, vrillee, bout dechiquete ; os propre si elle est longue."""
    H = K.H; P, R = H['P'], H['R']; a = P[i][j]*(1-t)+P[i][j+1]*t; x, d, n = R[i][j].T; dir_ = unit(x*np.sin(ang*DEG)+n*np.cos(ang*DEG)); h, m = K.touche(a, dir_, 5.)
    if h is None: print('lambeau perdu', i, j); return
    trav = unit(d+rng.normal(0, .15, 3)); trav = unit(trav-m*(trav@m)); glisse = -Z-m*(-Z@m); glisse = unit(glisse) if np.linalg.norm(glisse) > .15 else x; langues = (1., rng.uniform(.45, .7)) if larg > 1.3 else (1.,); W0 = K.poids(h); nom = None
    if l > 2.9 and libre: nom = f'peau{len(K.peaux)}'; K.peaux.append((nom, max(W0, key=W0.get), h, h-Z*l))
    for q, part in enumerate(langues):
        L_ = l*part; w = larg*(.62 if len(langues) > 1 else 1); o = h+trav*(larg*.42*(-1 if q else .55)*(len(langues) > 1)); nr = 9; u = np.linspace(-1, 1, 5); G, N = np.zeros((nr, 5, 3)), np.zeros((nr, 5, 3)); ph = rng.uniform(0, 6); c = o-m*.35; prec = None
        for r, s in enumerate(np.linspace(0, 1, nr)):
            pend = lisse(.0, .38, s); v = unit(glisse*(1-pend)+m*.55*np.sin(np.pi*min(s*2.4, 1))*(s < .42)-Z*pend); tw = .55*np.sin(ph+s*2.6)*s; tr = rot(Z, tw)@trav; tr = unit(tr-v*(tr@v)); c = c+v*L_/(nr-1)*(r > 0)+m*(.26 if r == 1 else 0); nn = np.cross(tr, v); nn = nn if nn@m > 0 else -nn
            e = w*.62*lisse(-.22, .24, s)*(1-.24*s**2.2)*(1+.18*np.sin(ph*2+s*9)+rng.normal(0, .06))
            for k in range(5): G[r, k] = c+tr*e*u[k]*(1+.20*rng.normal())+nn*(.30*w*np.cos(u[k]*2.4+ph+s*2)*s**.5)-Z*(.085*L_*s**3*np.sin(u[k]*5.6+ph)*(1+.5*rng.normal())); N[r, k] = nn
        ep = np.linspace(.27, .15, nr)[:, None]*(1+.25*np.cos(u*1.4))[None]; v, f, dd = feuille(G, N, ep); s = np.tile(np.repeat(np.linspace(0, 1, nr), 5), 2); vif = np.clip(.62*dd*(.25+1.0*rng.random(len(dd)))+.6*(s > .86)+.3*(s < .12), 0, .95); g = lisse(.12, .7, s)
        K.ajoute(v, f, np.c_[np.zeros((len(v), 3)), vif], [W0 if nom is None else {**{a_: b_*(1-y) for a_, b_ in W0.items() if b_*(1-y) > .03}, **({nom: float(y)} if y > .03 else {})} for y in g])


def ongle(K, P, R, g, l, rng, os_):
    """Ongle long, cintre en travers et en long, strie, fendu et casse au bout."""
    x, d, n = R.T; L_ = np.linalg.norm(P[3]-P[2]); o = P[2]+d*L_*.42+n*.98*g; nu, nv = 16, 13; G, N = np.zeros((nu, nv, 3)), np.zeros((nu, nv, 3)); w = .90*g; ebreche = 1+rng.normal(0, .07, (2, 13)); fente = rng.integers(5, nu-5); casse = rng.uniform(.80, 1., nu); casse[fente] = .52; casse[0] = casse[-1] = .72
    for i, u in enumerate(np.linspace(-1, 1, nu)):
        a = u*1.25
        for j, s in enumerate(np.linspace(0, 1, nv)):
            t = s*(1-(1-casse[i])*lisse(.35, 1, s)); b = lisse(-.03, .13, t)*(1-.16*t)*(1+(ebreche[int(u > 0), j]-1)*lisse(.55, 1, abs(u))); nn = n*np.cos(a)+x*np.sin(a); G[i, j] = o+x*w*b*np.sin(a)/np.sin(1.25)+n*(w*.78*(np.cos(a)-1)*b+.32*g*np.sin(np.pi*min(t*1.1, 1))-.55*t*t*g)+d*l*t+nn*(.065*(i % 2)+.05*np.sin(i*1.3)+.10*(((s*3.4+.25*np.sin(i*1.9)) % 1)-.5)+.20*(i > fente)-.42*(i == fente)*lisse(.06, .22, s)); N[i, j] = nn
    v, f, dd = feuille(G, N, np.full((nu, nv), .15)); s = np.tile(np.tile(np.linspace(0, 1, nv), nu), 2); creux = np.tile(np.repeat((np.arange(nu) % 2)*.35+.65-.4*(np.arange(nu) == fente), nv), 2); K.ajoute(v, f, np.c_[.80-.34*lisse(.05, .5, s)-.6*(s < .06), np.zeros((len(v), 2)),  .9*(s < .06)], [{os_: 1.}]*len(v), (.36-.27*lisse(.0, .45, s))*creux)


def racine(K, p, n, l, r, rng, monte):
    """Racine blanche epaisse plaquee sur la peau : marche au hasard projetee, section a six pans."""
    C, N = [], []; x = unit(np.cross(n, Z)+1e-6); d = unit(Z*monte+x*rng.uniform(-.8, .8)); pas_ = .5
    for k in range(int(l/pas_)):
        h, m = K.touche(p, n, 1.6)
        if h is None: break
        n = unit(m*.6+n*.4); C.append(h+n*r*.35); N.append(n); d = unit(d+rng.normal(0, .30, 3)+Z*monte*.15); d = unit(d-n*(d@n)); p = h+d*pas_
    if len(C) < 4: return
    C, N = np.array(C), np.array(N); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Y = np.cross(N, T); e = r*np.linspace(1, .32, len(C))*(1+.18*np.sin(np.arange(len(C))*2.1+rng.uniform(0, 6))); a = np.arange(6)*np.pi/3
    v = (C[:, None]+(np.cos(a)[None, :, None]*Y[:, None]+np.sin(a)[None, :, None]*N[:, None])*e[:, None, None]).reshape(-1, 3); m = len(C); f = [t for i in range(m-1) for j in range(6) for b in [(j+1) % 6] for t in ((i*6+j, i*6+b, i*6+6+b), (i*6+j, i*6+6+b, i*6+6+j))]+[(0, j+1, j) for j in range(1, 5)]+[((m-1)*6, (m-1)*6+j, (m-1)*6+j+1) for j in range(1, 5)]
    K.ajoute(v, dehors(v, np.array(f)), np.tile([.62, 0, 0, 0], (len(v), 1)), [K.poids(q) for q in v])


# doigt, phalange, place, angle (0 dos, 90 cote pouce, 180 paume), longueur, largeur
LAMBEAUX = dict(Ouverte=[(3, 0, .50, 150, 5.8, 2.3), (3, 0, .42, -60, 3.4, 1.4), (0, 1, .30, 120, 4.2, 1.8), (0, 0, .62, -150, 3.2, 1.5), (1, 1, .62, 160, 3.8, 1.7), (1, 0, .30, -110, 5.0, 1.9), (2, 0, .72, 170, 5.4, 2.0), (2, 1, .5, -80, 2.8, 1.2), (0, 2, .3, -100, 2.4, 1.1), (2, 2, .2, 100, 2.6, 1.1),
                         (4, 1, .25, 20, 1.6, 1.4), (4, 1, .78, -30, 1.9, 1.2), (4, 0, .80, 60, 2.0, 1.6), (4, 2, .35, 30, 2.2, 1.1)],
                Fermee=[(1, 0, .35, 180, 5.2, 2.2), (1, 0, .72, 110, 3.6, 1.6), (2, 0, .55, 170, 4.6, 2.0), (2, 1, .12, -80, 3.0, 1.5), (0, 0, .50, 90, 4.8, 2.0), (0, 0, .75, 180, 2.8, 1.4), (3, 0, .45, -100, 4.0, 1.7), (3, 1, .2, 60, 2.4, 1.2), (4, 0, .40, 180, 4.2, 2.0), (4, 0, .82, -90, 3.6, 1.7), (4, 1, .55, 80, 2.4, 1.2), (1, 1, .55, -90, 2.4, 1.1), (0, 1, .6, -80, 2.2, 1.1)])


def poignet_lambeaux(K, rng):
    """Trois manches de peau au poignet."""
    H = K.H; F, l, n = lateral(H); fermee = H['nom'] == 'Fermee'
    for x, t, s, long_, larg in ((3.4, .5 if fermee else -5.8, -1, 5.6 if fermee else 4.4, 2.4), (-2.6, 2.5 if fermee else -5.4, -1, 4.2, 2.0), (-4.2, 1.5 if fermee else -6., 1, 5. if fermee else 3.6, 2.0)):
        a = H['W']+l*x-F*t; h, m = K.touche(a, unit(n*s+l*np.sign(x)*.35), 7.)
        if h is not None: Q = dict(P=[[h-n*s*2-F*1, h-n*s*2+F*1]], R=[[np.stack([l*np.sign(x), F, n*s], 1)]]); garde = K.H; K.H = {**H, 'P': Q['P'], 'R': Q['R']}; w = K.poids; K.poids = lambda p: (lambda N, z: {o: float(y) for o, y in zip(N, z[0]) if y > .03})(*poids(np.atleast_2d(p), H, K.S)); lambeau(K, 0, 0, .5, 18, long_, larg, rng, True); K.poids = w; K.H = garde


def pieces(H, v, f):
    K = Pieces(H, v, f); rng = np.random.default_rng(12); plaques(K, v, f, H, 40, rng); plaques(K, v, f, H, 46, rng, True)
    for i, j, t, a, l, w in LAMBEAUX[H['nom']]: lambeau(K, i, j, t, a, l, w, rng, True)
    poignet_lambeaux(K, rng)
    for i in range(5):
        if i != H['arrache'] and (i, 2) not in H['os_nu']: ongle(K, H['P'][i], H['R'][i][2], GROS[i], (5.6, 5.9, 5.2, 4.6, 5.4)[i]*(1 if H['nom'] == 'Ouverte' else .86), rng, f'd{i}2')
    F, l, n = lateral(H); pied = H['W']-F*(H['W'][2]-.0)/F[2]
    for k in range(11): a = k*2*np.pi/11+rng.uniform(-.2, .2); u = unit(l*np.cos(a)+n*np.sin(a)); racine(K, pied-Z*.4+u*3, u, rng.uniform(4, 8.5), rng.uniform(.20, .36), rng, 1.)
    if H['nom'] == 'Fermee':
        for i in range(5):
            for k in range(2): a = rng.uniform(0, 6.28); u = V(np.cos(a), np.sin(a), 0); racine(K, H['P'][i][3]+V(0, 0, .5), u, rng.uniform(2.4, 4.2), rng.uniform(.12, .2), rng, 1.)
    return K


def occlusion(v, n, A, portee=9., rayons=18):
    D = np.random.default_rng(1).normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.zeros(len(v)); T = [(Vector(d), Vector(-d)) for d in D]; S = n@D.T > 0
    for i in range(len(v)): p = Vector(v[i]+n[i]*.06); R[i] = sum(A.ray_cast(p, a if s else b, portee)[0] is None for (a, b), s in zip(T, S[i]))/rayons
    return R


def construit(H, h):
    v, f, C = corps(H, h); K = pieces(H, v, f); N, w = poids(v, H, segments(H)); W = [{N[k]: float(x[k]) for k in np.flatnonzero(x > .02)} for x in w]
    v0, f0 = len(v), len(f); v, f, C = np.concatenate([v]+K.v), np.concatenate([f]+[x+v0 for x in K.f]), np.concatenate([C]+K.c)
    for x in K.w: W.extend(x)
    n = normales(v, f); q = 60.; A = BVHTree.FromPolygons(v.tolist()+[(-q, -q, 0), (q, -q, 0), (q, q+20, 0), (-q, q+20, 0)], f.tolist()+[(len(v), len(v)+1, len(v)+2), (len(v), len(v)+2, len(v)+3)])
    ao = occlusion(v, n, A); ao[v0:] *= np.concatenate(K.noir); H['peaux'] = K.peaux; H['corps'] = (v0, f0); return v, f, W, np.clip(C, 0, 1), ao


# --- mouvements : pose = os -> (rotation globale, position de tete)
def resout(H, B, P):
    """P : rotations locales par os (matrices), decalages de tete ; l'ordre de B va du parent a l'enfant."""
    R, T = {}, {}
    for o, (p, t, _) in B.items(): R[o] = (R[p] if p else np.eye(3))@P['rot'].get(o, np.eye(3)); T[o] = (T[p]+R[p]@(t-B[p][1]) if p else t)+P['dec'].get(o, 0)
    return R, T


def flexion(H, i, a):
    """Rotations locales des trois os du doigt i, degres, vers la paume."""
    return {f'd{i}{j}': rot(H['R'][i][j][:, 0], -H['s']*x*DEG) for j, x in enumerate(a)}


ATTENTE_O, FERME, OUVRE, ATTENTE_F = 12., 7., 9., 14.
PLI = [(12, 13, 7), (9, 13, 7), (12, 12, 5), (11, 10, 4), (9, 11, 8)]  # degres par articulation, main refermee sur le vide


def tension(H, t, k=1.):
    """Fremissement de la main dressee, nul au debut et a la fin de la boucle."""
    w = 2*np.pi*t/ATTENTE_O; r = {'poignet': rot(H['T'], .22*np.sin(w)*k*DEG)@rot(H['D'], .16*np.sin(2*w)*k*DEG)}
    for i in range(5): p = 1.3*i; f = .42*(np.sin(w+p)-np.sin(p))+.16*(np.sin(3*w+2*p)-np.sin(2*p)); r |= flexion(H, i, (.5*f*k, .9*f*k, .7*f*k))
    return r


def balance(H, r, t, T_, k):
    for q, (n, *_) in enumerate(H['peaux']): w = 2*np.pi*t/T_; p = 1.9*q; r[n] = rot(V(1, 0, 0), k*(2.6*np.sin(2*w+p)-2.6*np.sin(p))*DEG)@rot(V(0, 1, 0), k*(1.8*np.sin(3*w+p*2)-1.8*np.sin(2*p))*DEG)
    return r


def attente_ouverte(H, t): return dict(rot=balance(H, tension(H, t, .6), t, ATTENTE_O, .5), dec={})


def serre(H, u, t, T_):
    """u de 0 (ouverte) a 1 (repliee) ; l'auriculaire part le premier, le pouce le dernier."""
    r = {}
    for i in range(5): x = lisse(.10*(3-i if i < 4 else 3.4), .10*(3-i if i < 4 else 3.4)+.62, u); r |= flexion(H, i, [a*x for a in PLI[i]])
    r['poignet'] = rot(H['T'], H['s']*-1.2*DEG*lisse(0, 1, u)); return dict(rot=balance(H, r, t, T_, np.sin(np.pi*t/T_)*1.6), dec={})


def deux_os(M, C, a, b, x, s):
    """Jointure de deux os de M a C, pli dans le plan normal a x, cote dos."""
    d = C-M; D = np.linalg.norm(d); e = d/D; u = s*np.cross(unit(x-e*(e@x)), e); k = (a*a-b*b+D*D)/(2*D); return M+e*k+u*np.sqrt(max(a*a-k*k, 0))


def attente_fermee(H, t):
    """Respiration : poignet et voute montent, derniers os immobiles, les deux premiers se recalculent."""
    w = 2*np.pi*t/ATTENTE_F; m = .5-.5*np.cos(w); m = m**1.2; R0 = rot(H['T'], -H['s']*.12*m*DEG); W = H['W']; dz = Z*.20*m; r = {'poignet': R0}; dec = {'avant': dz}
    for i in range(5):
        P, R = H['P'][i], H['R'][i]; M = W+dz+R0@(P[0]-W); l = [np.linalg.norm(P[j+1]-P[j]) for j in range(3)]; x = R[0][:, 0]; K0 = deux_os(P[0], P[2], l[0], l[1], x, H['s']); K = deux_os(M, P[2], l[0], l[1], x, H['s'])
        assert np.linalg.norm(K0-P[1]) < .02, ('repos', i, np.linalg.norm(K0-P[1]))
        Ra, Rb = reperes(K-M, x, H['s'])@R[0].T, reperes(P[2]-K, x, H['s'])@R[1].T; r[f'd{i}0'] = R0.T@Ra; r[f'd{i}1'] = Ra.T@Rb; r[f'd{i}2'] = Rb.T
    return dict(rot=balance(H, r, t, ATTENTE_F, .55), dec=dec)


def clips(H):
    if H['nom'] == 'Fermee': return [('Attente', lambda t: attente_fermee(H, t), ATTENTE_F)]
    doux = lambda u: lisse(0, 1, u)*.5+u*.5
    return [('Attente', lambda t: attente_ouverte(H, t), ATTENTE_O), ('Ferme', lambda t: serre(H, doux(t/FERME), t, FERME), FERME), ('Ouvre', lambda t: serre(H, 1-doux(t/OUVRE), t, OUVRE), OUVRE)]


# --- controles
def anime(v, W, B, pose):
    """Peau deplacee par une pose."""
    R, T = pose; r = np.zeros_like(v); N = list(B); w = np.zeros((len(v), len(N)))
    for i, d in enumerate(W):
        for o, x in d.items(): w[i, N.index(o)] = x
    w /= w.sum(1)[:, None]
    for k, o in enumerate(N): i = np.flatnonzero(w[:, k]); r[i] += w[i, k, None]*((v[i]-B[o][1])@R[o].T+T[o])
    return r


def controle(H, B, v, W, corps_):
    """Emprises, hauteurs libres et amplitudes, sur la peau reellement deplacee de chaque clip."""
    nom = H['nom']; s = v[np.abs(v[:, 2]) < .35]; k = corps_
    if nom == 'Ouverte': print('CONTROLE emprise au sol', s.min(0).round(2), s.max(0).round(2), 'bouts', [P[3].round(1).tolist() for P in H['P']], 'sommet', v[:, 2].max().round(2))
    else: a = s[s[:, 1] > 25]; print('CONTROLE emprise avant-bras', a.min(0).round(2), a.max(0).round(2))
    for c, f, T_ in clips(H):
        haut, nord, abri, bout, amp, peau = 99., -99, 99., 0., 0., 0.; zone = 99.
        for t in np.linspace(0, T_, 9 if T_ > 10 else 8):
            p = anime(v, W, B, resout(H, B, f(t))); z = p[:, 2]; route = np.abs(p[:, 0]) < 4; haut = min(haut, z[route].min()) if route.any() else haut; e = z[p[:, 0] > -13]; zone = min(zone, e.min()); nord = max(nord, p[z < 8, 1].max()); amp = max(amp, np.linalg.norm(p-v, axis=1).max()); peau = max(peau, np.linalg.norm((p-v)[:k], axis=1).max())
            if nom == 'Fermee': a = (p[:, 0] > 16) & (p[:, 0] < 32) & (p[:, 1] > 2) & (p[:, 1] < 24); abri = min(abri, z[a].min()); m = (v[:, 2] < 1.5) & (v[:, 1] < 25); bout = max(bout, np.linalg.norm((p-v)[m], axis=1).max())
        print('CONTROLE', nom, c, 'route |x|<4 : plus bas %.2f' % haut, '| x>-13 : plus bas %.2f' % zone if nom == 'Ouverte' else '| abri : plus bas %.2f, bouts bougent de %.4f' % (abri, bout), '| nord sous 8 m : y max %.2f, deplacement max %.2f, sans les lambeaux %.2f' % (nord, amp, peau))
    if nom == 'Fermee': passages(H, v)
    a, b = clips(H)[0][1:]; q = lambda x, y: max(np.linalg.norm(x[1][o]-y[1][o])+np.linalg.norm(x[0][o]-y[0][o]) for o in B); print('CONTROLE boucle', '%.5f' % q(resout(H, B, a(0)), resout(H, B, a(b))), 'repos %.5f' % q(resout(H, B, a(0)), ({o: np.eye(3) for o in B}, {o: B[o][1] for o in B})))


def passages(H, v):
    """Distance libre entre deux doigts voisins, chair de 0 a 2,5 m de haut projetee au sol."""
    G = []; m = (v[:, 2] > -.1) & (v[:, 2] < 2.5) & (v[:, 1] < 27)
    for P in H['P']: G.append(v[m & (np.linalg.norm(v[:, :2]-P[3][:2], axis=1) < 5.)][:, :2])
    for a, b, n in ((4, 0, 'pouce-index'), (0, 1, 'index-majeur'), (1, 2, 'majeur-annulaire'), (2, 3, 'annulaire-auriculaire')): d = min(np.linalg.norm(G[b]-p, axis=1).min() for p in G[a]); print('CONTROLE passage', n, round(float(d), 2))


# --- terre soulevee et solides
def dist_vol(p, L):
    """Distance signee approchee aux volumes (union franche)."""
    d = np.full(len(p), 99.)
    for K, a, b, r, rb, k, s in L:
        if K == 'c': u = b-a; t = np.clip((p-a)@u/(u@u), 0, 1); f = np.linalg.norm(p-a-t[:, None]*u, axis=1)-(r+(rb-r)*t)
        else: w = (p-a)@r/b; k0 = np.linalg.norm(w, axis=1); f = k0*(k0-1)/np.maximum(np.linalg.norm(w/b, axis=1), 1e-6)
        d = np.minimum(d, f)
    return d


def motte(c, r, rng):
    """Motte ou caillou : icosaedre subdivise une fois, cabosse."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2 if r > .35 else 1, radius=1.); v = np.array([x.co[:] for x in bm.verts]); f = np.array([[x.index for x in y.verts] for y in bm.faces]); bm.free()
    v = v*(1+.34*bruit(v+c, 1.3, 3)+.12*bruit(v+c, 3.1, 5))[:, None]*rng.uniform(.6, 1.1, 3)*r; return v@rot(rng.normal(size=3), rng.uniform(0, 3)).T+c, f


def bourrelet(L, c, demi, pas_, large, haut, rng, g):
    """Anneau de terre crevassee autour d'une chair qui sort du sol ; hauteur en fonction de la distance a la peau."""
    x = np.arange(-demi, demi+pas_, pas_); X, Y = np.meshgrid(x+c[0], x+c[1], indexing='ij'); n = len(x); P = np.stack([X, Y, np.zeros_like(X)], -1).reshape(-1, 3); P[:, :2] += rng.normal(0, pas_*.18, (len(P), 2)); d = dist_vol(P+Z*.4, L); u = np.arctan2(P[:, 1]-c[1], P[:, 0]-c[0])
    ha = haut*(.72+.55*fbm(np.stack([np.cos(u)*2, np.sin(u)*2, 0*u+g], 1), 1., 2, 31)); la = large*(.85+.35*fbm(np.stack([np.cos(u)*2, np.sin(u)*2, 0*u-g], 1), 1., 2, 37)); f = lisse(1, .08, d/la)**1.5*(.72+.28*lisse(0, .22*large, d)); e, t = cellules(P/[large*.30]*1.+g, 23)
    P[:, 2] = -.5+(ha+.5)*f+(t-.5)*.45*ha*f-.30*ha*np.exp(-(e/.10)**2)*f+fbm(P, 1.1, 3, 6)*.14*ha*f; ok = (d > -1.0) & (d < la*1.25); I = np.arange(n*n).reshape(n, n); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); q = q[ok[q].all(1)]; k, i = np.unique(np.r_[q[:, :3], q[:, [0, 2, 3]]], return_inverse=True)
    return P[k], i.reshape(-1, 3), (P, d, la)


def terre(Hs, dossier):
    vs, fs, n0 = [], [], 0; rng = np.random.default_rng(9)
    def ajoute(v, f): nonlocal n0; vs.append(v); fs.append(f+n0); n0 += len(v)
    for H in Hs:
        L = [x for x in volumes(H) if min(x[1][2], x[2][2] if x[0] == 'c' else x[1][2]) < 5]; F = unit(H['W']-H['B']); c = H['W']-F*H['W'][2]/F[2]; lieux = [(c, 11., .46, 3.6, 1.9, 50)]+([(P[3], 4.2, .30, 1.7, .75, 9) for P in H['P']] if H['nom'] == 'Fermee' else [])
        for g, (c, demi, p_, large, haut, m) in enumerate(lieux):
            v, f, (P, d, la) = bourrelet(L, c, demi, p_, large, haut, rng, g*3.7+(H['s'] > 0)*11); ajoute(v, f); ok = np.flatnonzero((d > .25) & (d < la*1.15))
            for i in rng.choice(ok, m): r = rng.uniform(.10, .5)**1.3*(1.5 if large > 2 else .75); ajoute(*motte(P[i]+Z*r*.25, r, rng))
            for _ in range(m//2):   # terre restee collee a la peau
                a = rng.uniform(0, 6.28); u = V(np.cos(a), np.sin(a), 0); p = c+u*9+Z*rng.uniform(.3, 1.6 if large > 2 else .9)
                for _ in range(30): p = p-u*max(dist_vol(p[None], L)[0], 0)*.9
                r = rng.uniform(.14, .30)*(1 if large > 2 else .6)
                if dist_vol(p[None], L)[0] < .2: ajoute(*motte(p, r, rng))
    v, f = np.concatenate(vs), np.concatenate(fs); np.savez(f'{dossier}/terre.npz', v=v.astype(np.float32), t=f.astype(np.int32)); print('TERRE triangles', len(f), 'boite', v.min(0).round(2), v.max(0).round(2)); return v


HAUT_SOLIDE = 6.


def capsules(H):
    """Capsules de collision de tout ce qui descend sous HAUT_SOLIDE."""
    F, l, n = lateral(H); W, T, A = H['W'], H['T'], H['A']; R = []; coupe = lambda a, b, z=6.6: a+(b-a)*min(1., max(0., (z-a[2])/(b[2]-a[2]+1e-9))) if b[2] > z else b
    for x, y, r in ((-3.4, 0, 2.5), (0, 0, 3.2), (3.5, 0, 2.8), (1.2, -1.3, 2.7), (-2.4, -1.3, 2.4)):
        a = W+l*x+n*y-F*(W[2]+1.)/F[2]
        R.append((a, coupe(a, W+l*x+n*y+A*(9 if H['nom'] == 'Ouverte' else 0)), r))
    if H['nom'] == 'Ouverte': R.append((W+T*4.2, coupe(W+T*4.2, H['P'][4][0]), 2.7)); R.append((W-T*3.7-n*2.2, W-T*3.9+A*6.5-n*2.0, 2.6)); R.append((W+T*4.8-n*2.4, W+T*5.6-n*2.6+A*5, 1.6)); R.append((H['P'][4][0], coupe(H['P'][4][0], H['P'][4][1], 7.5), 2.7))
    else:
        for i, P in enumerate(H['P']):
            for j in (2, 1):
                if P[j+1][2] < 6.6: R.append((P[j+1], coupe(P[j+1], P[j]), float(JOINT[j]*GROS[i]*1.10)))
    return R


def sol(dossier):
    Hs = [main_ouverte(), main_fermee()]; terre(Hs, dossier); J = {}
    for H in Hs:
        C = capsules(H); J[H['nom'].lower()] = [[a.round(2).tolist(), b.round(2).tolist(), round(r, 2)] for a, b, r in C]; ch = f"{dossier}/{H['nom'].lower()}.npz"
        if os.path.exists(ch): v = np.load(ch)['v']; v = v[(v[:, 2] > 0) & (v[:, 2] < HAUT_SOLIDE)]; d = np.min([dist_seg(v, a, b)-r for a, b, r in C], 0); print('SOLIDES', H['nom'], len(C), 'couverts %.1f %%' % (100*np.mean(d < .15)), 'depassement max %.2f' % d.max())
    json.dump(J, open(f'{dossier}/solides.json', 'w'))


# --- Blender
def maille_objet(nom, v, f, W, col, ao):
    me = bpy.data.meshes.new(nom); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); x = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('normal', x); n = x.reshape(-1, 3)
    k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    for u, U in (('repos', v[:, :2]), ('hauteur', np.stack([v[:, 2], ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=u).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', col[li].astype(np.float32).ravel()); ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob); G = {}
    for i, d in enumerate(W):
        for o, x in d.items(): G.setdefault(o, []).append((i, x))
    for o, l in G.items():
        g = ob.vertex_groups.new(name=o)
        for i, x in l: g.add([i], float(x), 'REPLACE')
    return ob


def squelette(nom, B):
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); bpy.context.scene.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, b) in B.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    ar.animation_data_create().action = bpy.data.actions.new(nom); return ar


def cle(ar, B, M0, pose, image, avant):
    R, T = pose; M = {}
    for o in B: m = np.eye(4); m[:3, :3] = R[o]@M0[o][:3, :3]; m[:3, 3] = T[o]; M[o] = m
    for o, (p, *_) in B.items():
        L_ = np.linalg.inv(M0[p])@M0[o] if p else M0[o]; Q = np.linalg.inv(M[p])@M[o] if p else M[o]; mat = Matrix((np.linalg.inv(L_)@Q).tolist()); pb = ar.pose.bones[o]; q = mat.to_quaternion()
        if o in avant and avant[o].dot(q) < 0: q.negate()
        avant[o] = q; pb.rotation_quaternion = q; pb.location = mat.to_translation(); pb.keyframe_insert('rotation_quaternion', frame=image); pb.keyframe_insert('location', frame=image)


def exporte(H, B, v, f, W, col, ao, chemin):
    S = bpy.context.scene; S.render.fps = IPS; ob, ar = maille_objet(H['nom'], v, f, W, col, ao), squelette(H['nom'], B); ob.parent = ar; ob.modifiers.new('a', 'ARMATURE').object = ar; M0 = {b.name: np.array(b.matrix_local) for b in ar.data.bones}; fin = 1
    for nom, f_, duree in clips(H):
        n = round(duree*IPS); avant = {}
        for j in list(range(0, n, 3))+[n]: cle(ar, B, M0, resout(H, B, f_(j/IPS)), fin+j, avant)
        print('CLIP', nom, fin, fin+n); fin += n+10
    S.frame_start, S.frame_end = 1, fin-10; bpy.ops.object.select_all(action='DESELECT'); ar.select_set(True); ob.select_set(True); S.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=2, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


def main():
    quoi, dossier, *r = sys.argv[sys.argv.index('--')+1:]; h = float(r[0]) if r else .15; bpy.ops.wm.read_factory_settings(use_empty=True)
    if quoi == 'sol': return sol(dossier)
    H = main_ouverte() if quoi == 'ouverte' else main_fermee(); v, f, W, col, ao = construit(H, h); B = os_repos(H)
    for n, p, a, b in H['peaux']: B[n] = (p, a, b)
    print('BILAN', H['nom'], 'triangles', len(f), 'corps', H['corps'][1], 'sommets', len(v), 'os', len(B), 'boite', v.min(0).round(1), v.max(0).round(1), 'occlusion', np.percentile(ao, [5, 50, 95]).round(2)); controle(H, B, v, W, H['corps'][0])
    np.savez(f"{dossier}/{quoi}.npz", v=v, t=f, c=col, ao=ao)
    if h < .25: exporte(H, B, v, f, W, col, ao, f"{dossier}/{H['nom']}.fbx")


if __name__ == '__main__': main()
