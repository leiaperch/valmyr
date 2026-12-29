"""Cinerea a l'horizon, posee autour de l'origine. python ville.py sortie
Couleurs de sommet, pierre : R = eclat d'une ouverture, V = nature (0 pierre, .5 toit, .75 ouverture, 1 colline), B = racine de la lumiere des foyers.
Fumee et flammes : R = part eclairee, V = graine, B = opacite ; uv.x de -1 a 1 en travers, uv.y de 0 a 1 en montant."""
import sys
import numpy as np
from forme import Lot, bruit, fbm, lisse

PIERRE, TOIT, OUVERT, COLLINE = 0., .5, .75, 1.
PARVIS = 52.  # hauteur du sol de la cathedrale
rng = np.random.default_rng(41)


def mur(x): return -60+.0009*np.asarray(x, float)**2


def sol(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); d = y-mur(x)
    return 60*np.exp(-np.abs(x/150)**2.4)*lisse(6, 128, d)+32*np.exp(-((x+200)/62)**2)*lisse(8, 100, d)+24*np.exp(-((x-212)/66)**2)*lisse(8, 100, d)+7*lisse(4, 60, d)+2.5*bruit(np.stack([x, y, 0*x], -1), .02, 5)


# foyers : x, distance au rempart, puissance
SITES = [(-262, 34, .7), (-214, 52, .9), (-160, 30, 1.1), (-122, 62, .9), (-88, 24, 1.2), (-64, 70, 1.1), (-27, 22, 1.1), (6, 40, .9), (34, 62, 1.1), (54, 20, 1.1), (83, 74, 1.), (108, 28, 1.3),
         (152, 55, .9), (196, 26, .7), (238, 48, .7), (-44, 122, 1.2), (52, 128, 1.2), (-98, 130, .8), (112, 128, .8)]
FOYERS = [(x, float(mur(x))+d, float(sol(x, mur(x)+d))+7, p) for x, d, p in SITES]
LUMIERES = [(x, y, z, p, 17.) for x, y, z, p in FOYERS]+[(0, 6, PARVIS+16, 1.5, 24.), (0, 60, PARVIS+48, 2.4, 36.), (0, 125, PARVIS+50, 2.4, 36.)]


def pan(m, P, nature, centre=None, feu=0.):
    """Grille de points (nu, nv, 3) tournee vers l'exterieur du centre donne."""
    P = np.asarray(P, float); q = np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]], 2).reshape(-1, 4, 3)
    if centre is not None:
        n = np.cross(q[:, 2]-q[:, 0], q[:, 3]-q[:, 1]); f = np.einsum('ij,ij->i', n, q.mean(1)-np.asarray(centre, float)) < 0; q[f] = q[f][:, ::-1]
    c = np.zeros(q.shape); c[..., 0] = feu; c[..., 1] = nature; m.quads(q, c=c, tuile=10)


def murs(m, x, y, w, d, z0, z1, a=0., ruine=0., pas=5., dessus=True):
    """Quatre murs ; ruine abaisse la crete au hasard."""
    e, f = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)]); C = [np.array([x, y])+e*u*w/2+f*v*d/2 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; c = (x, y, (z0+z1)/2)
    for i in range(4):
        A, B = C[i], C[(i+1) % 4]; n = max(2, int(np.linalg.norm(B-A)/(pas if not ruine else 2.2))+1); t = np.linspace(0, 1, n+1)[:, None]; xy = A+(B-A)*t; k = max(1, int((z1-max(z0, 0))/8))
        h = z1-ruine*(z1-z0)*.6*rng.random(n+1); s = np.linspace(0, 1, k+1); z = z0+(h[:, None]-z0)*s
        pan(m, np.concatenate([np.repeat(xy[:, None], k+1, 1), z[..., None]], -1), PIERRE, c)
    if dessus and not ruine: pan(m, [[[*C[0], z1], [*C[3], z1]], [[*C[1], z1], [*C[2], z1]]], TOIT, (x, y, z0))
    return e, f


def ouverture(m, p, u, l, h, feu, pointe=0.):
    """Baie allumee : p milieu du seuil, u axe horizontal, pointe = hauteur de l'arc brise."""
    p, u = np.asarray(p, float), np.asarray(u, float); z = np.array([0, 0, 1.]); s = np.array([0, .5, 1.])if pointe else np.array([0.]); R = [(0, l/2), (h, l/2)]+[(h+pointe*k, l/2*(1-k**1.6)) for k in s[1:]]
    pan(m, [[p+z*a+u*b*sg for a, b in R] for sg in (-1, 1)], OUVERT, None, feu)


def maison(m, x, y, w, d, h, a, brule):
    z0 = float(sol(x, y)); e, f = murs(m, x, y, w, d, z0-7, z0+h, a, .75 if brule else 0., dessus=False); c = np.array([x, y, z0]); E, F = np.r_[e, 0], np.r_[f, 0]; Z = np.array([0, 0, 1.])
    face = -1 if F[1] > 0 else 1; av = c+F*face*(d/2+.5)
    for k in range(int(w/3.4)):
        for et in range(max(1, int(h/3.8))):
            if rng.random() < (.8 if brule else .10): ouverture(m, av+E*((k+.5)*3.4-w/2)+Z*(1.2+et*3.8), E, 1.3, 2., rng.uniform(.6, 1.) if brule else rng.uniform(.12, .4))
    if brule:
        for k in range(int(w/3)):
            if rng.random() < .55: s = (k+.5)*3-w/2; t = c+E*s+Z*(h+w*.0+d*.55*rng.uniform(.5, 1)); b = c+E*s+F*face*d/2+Z*h*.8; pan(m, [[b-E*.35, t-E*.35], [b+E*.35, t+E*.35]], PIERRE)
        return
    p = d*rng.uniform(.5, .85); D = .7; n = 4; s = np.linspace(-w/2-D, w/2+D, n+1); creux = -rng.uniform(0, .8)*np.sin(np.linspace(0, np.pi, n+1)); fa = c+E*s[:, None]+Z*(h+p+creux)[:, None]
    for sg in (-1, 1):
        eg = c+E*s[:, None]+F*sg*(d/2+D)+Z*(h-.7); pan(m, np.stack([eg, (eg+fa)/2-Z*.25, fa], 1), TOIT, c)
        g = c+E*sg*w/2; pan(m, [[g-F*d/2+Z*h, g+Z*(h+p)], [g+F*d/2+Z*h, g+Z*(h+p)]], PIERRE, c)
    if rng.random() < .6: q = c+E*rng.uniform(-.35, .35)*w; murs(m, q[0], q[1], 1.5, 1.5, z0+h, z0+h+p+rng.uniform(1, 2.6), a)


def pointe(m, x, y, z, r, h, seg=8, casse=1., creux=.0):
    """Fleche ou toit conique, tronque si casse < 1."""
    t = np.linspace(0, casse, 6); a = np.linspace(0, 2*np.pi, seg+1)+.2; R = r*(1-t)*(1-creux*np.sin(np.pi*t)); H = z+h*t[None]+np.where(t == casse, rng.uniform(-.09, .03, (seg+1, 1))*h*(casse < 1), 0); H[-1] = H[0]
    pan(m, np.stack([x+R*np.cos(a)[:, None], y+R*np.sin(a)[:, None], H], -1), TOIT, (x, y, z+h*.2))


def ronde(m, x, y, z0, z1, r, seg=12, crene=True):
    a = np.linspace(0, 2*np.pi, seg+1); z = np.linspace(z0, z1, 5); pan(m, np.stack(np.broadcast_arrays(x+r*np.cos(a)[:, None], y+r*np.sin(a)[:, None], z[None]), -1), PIERRE, (x, y, (z0+z1)/2)); R = np.array([r, r*1.14, r*1.14])
    pan(m, np.stack([x+R*np.cos(a)[:, None], y+R*np.sin(a)[:, None], np.broadcast_to([z1-2.2, z1-1, z1+1.], (seg+1, 3))], -1), PIERRE, (x, y, z1-4))
    if crene: [murs(m, x+r*1.08*np.cos(b), y+r*1.08*np.sin(b), 1.9, 1.3, z1+.8, z1+3, b+np.pi/2) for b in a[:-1:2]]


def rempart(m):
    T = np.array([-338, -291, -252, -196, -158, -109, -74, -57, -33, 3, 41, 97, 131, 186, 219, 274, 322.]); PORTE = {-74, -57}; BRECHE = (97, 131)
    for x, u in zip(T, T[1:]):
        if (x, u) == (-74, -57): murs(m, -65.5, float(mur(-65))+1, 14, 12, -14, 33); continue
        n = max(2, int((u-x)/4)); X = np.linspace(x, u, n+1); Y = mur(x)+(mur(u)-mur(x))*(X-x)/(u-x); Zt = 19+1.6*bruit(np.stack([X, 0*X, 0*X], -1), .06, 8)
        if (x, u) == BRECHE: Zt = np.clip(Zt-22*np.exp(-((X-116)/6.5)**2)-rng.random(n+1)*3, 1.5, None)
        for s, k in ((-3, 0), (3, 1)): z = np.linspace(0, 1, 4); pan(m, np.stack([np.repeat(X[:, None], 4, 1), np.repeat((Y+s)[:, None], 4, 1), -14+(Zt[:, None]+14)*z], -1), PIERRE, (0, (mur(x)+mur(u))/2-s*50, 0))
        pan(m, np.stack([np.stack([X, Y-3, Zt], -1), np.stack([X, Y+3, Zt], -1)], 1), TOIT, (0, 0, -99))
        for a, b, z in zip(X, Y, Zt):
            if rng.random() < .8 and z > 15: murs(m, a, b-2.4, 2., 1.3, z-.5, z+2.1)
        for a in X[1:-1:3]: murs(m, a, float(np.interp(a, X, Y))-3.6, 2.2, 1.8, -14, float(np.interp(a, X, Zt))-6)
    for k, x in enumerate(T):
        y, h, r = float(mur(x))-2, 28+rng.uniform(-5, 6)+7*(x in PORTE), rng.uniform(5.2, 7.6)
        if k % 5 == 3: h *= .72
        if k % 3 == 1: murs(m, x, y, r*1.9, r*1.9, -14, h, .0, .35 if k % 5 == 3 else 0); [murs(m, x+u*r*.75, y-r*.9, 1.8, 1.3, h-.3, h+2.2) for u in (-1, 0, 1) if k % 5 != 3]
        else: ronde(m, x, y, -14, h, r, crene=k % 5 != 3)
        if k % 4 == 0 or x in PORTE: pointe(m, x, y, h+1, r*1.22, rng.uniform(11, 17), 12, .55 if k == 8 else 1.)


def cathedrale(m):
    Z = PARVIS; U = np.array([1., 0, 0]); V = np.array([0, 1., 0])
    def baie(x, y, z, l, h, feu, axe=U): ouverture(m, (x, y, Z+z), axe, l, h, feu, l*1.1)
    for s in (-1, 1):
        x, y, bas = s*18.5, 26., 0
        for k, (w, h) in enumerate(((16, 27), (15, 52), (13.6, 82))):
            murs(m, x, y, w, w, Z+bas-(20 if not k else 0), Z+h); murs(m, x, y, w+1.4, w+1.4, Z+h-1.2, Z+h+.5)
            for u in (-1, 1):
                for v in (-1, 1): murs(m, x+u*w*.5, y+v*w*.5, 3.4-.4*k, 3.4-.4*k, Z+bas-(20 if not k else 0), Z+h+3); pointe(m, x+u*w*.5, y+v*w*.5, Z+h+3, 1.9-.2*k, 7+k, 4)
            for u in (-1, 1): baie(x+u*w*.2, y-w/2-.8, bas+5, 2.7, (h-bas)*.5, (.22, .5, .85)[k] if s < 0 else (.12, .28, .4)[k]); baie(x-s*(w/2+.8), y+u*w*.2, bas+5, 2.7, (h-bas)*.5, .4, V)
            bas = h
        if s < 0: murs(m, x, y, 12, 12, Z+82, Z+97, 0, .8); [pan(m, [[[x+u-.4, y-5, Z+82], [x+u*.6-.4, y, Z+97+a]], [[x+u+.4, y-5, Z+82], [x+u*.6+.4, y, Z+97+a]]], PIERRE) for u, a in ((-4.5, 6), (-1.5, 13), (2, 4))]
        else: ronde(m, x, y, Z+82, Z+90, 5.8, 8, False); pointe(m, x, y, Z+90, 6.4, 46, 8, 1., .12); [pointe(m, x+u*5, y+v*5, Z+84, 1.5, 11, 4) for u in (-1, 1) for v in (-1, 1)]
    # facade : trois portails, rose, galerie, pignon ouvert sur le feu
    murs(m, 0, 24, 22, 7, Z-20, Z+56, dessus=False); y = 20.; baie(0, y, 0, 5.4, 8, 1.); [baie(k*7.6, y, 0, 3.6, 6, .7) for k in (-1, 1)]; [baie(k*3., y, 19, 1.5, 4.5, .55) for k in range(-3, 4)]
    for k in range(12):
        a = k*np.pi/6; r = [(2.4, .33), (4.6, .40), (6.6, .43), (7.6, .24)]; pan(m, [[[r0*np.sin(a+s*d), y, Z+38+r0*np.cos(a+s*d)] for r0, d in r[:4]] for s in (-.6, .6)], OUVERT, None, .8)
    a = np.linspace(0, 2*np.pi, 9); pan(m, np.stack([np.stack([0*a, 0*a+y, 0*a+Z+38], -1), np.stack([1.5*np.sin(a), 0*a+y, Z+38+1.5*np.cos(a)], -1)], 1), OUVERT, None, 1.)
    for u in (-1, 1): pan(m, [[[u*12, 24, Z+56], [u*12, 24, Z+56]], [[u*2.6, 24, Z+69+u*4], [u*9, 24, Z+56]]], PIERRE)
    # nef sans toit : murs hauts, baies, fermes calcinees, arcs-boutants
    for s in (-1, 1):
        Y = np.linspace(30, 152, 34); H = Z+52-6*rng.random(34)**2; pan(m, np.stack([np.stack([0*Y+s*12.5, Y, 0*Y+Z-20], -1), np.stack([0*Y+s*12.5, Y, 0*Y+Z+20], -1), np.stack([0*Y+s*12.5, Y, H], -1)], 1), PIERRE, (0, 90, Z)); murs(m, s*19, 92, 12, 116, Z-20, Z+20)
        for k in range(10):
            v = 42+k*11.4; baie(s*13.4, v, 25, 4.2, 15, 1., V); baie(s*25.6, v, 5, 3.4, 7, .6, V); murs(m, s*27.5, v+5.7, 3.4, 2.4, Z-20, Z+34); pointe(m, s*27.5, v+5.7, Z+34, 1.8, 9, 4)
            for e in (-1, 1): pan(m, [[[s*26.5, v+5.7+e, Z+h1-3.2], [s*26.5, v+5.7+e, Z+h1]] if t == 0 else [[s*(26.5-14*t), v+5.7+e, Z+h1-3.2+16*t**.7], [s*(26.5-14*t), v+5.7+e, Z+h1+15*t]] for h1 in (30,) for t in (0, .33, .66, 1)], PIERRE, (s*20, v+5.7, Z))
    for k in range(17):
        if rng.random() < .3: continue
        v = 34+k*7.; h = 76-4*rng.random()
        for s in (-1, 1):
            if rng.random() < .8: pan(m, [[[s*12.5, v, Z+50], [s*.2, v, Z+h]], [[s*12.5, v, Z+51.6], [s*.2, v, Z+h+1.4]]], PIERRE)
    for s in (-1, 1): murs(m, s*29, 100, 34, 17, Z-20, Z+50, 0, .25); [baie(s*29+k*8, 91, 14, 3.6, 20, .9) for k in (-1, 0, 1)]
    murs(m, 0, 100, 15, 15, Z+40, Z+80, 0, .22); [baie(k*3.6, 92, 58, 2.6, 13, 1.) for k in (-1, 1)]; pointe(m, 0, 100, Z+76, 8, 64, 8, .55)
    # fonderies du Mechanarium
    for x, y, h, r in ((-49, 78, 70, 4.6), (-62, 92, 84, 5.2), (50, 74, 62, 4.4), (65, 88, 88, 5.4), (78, 104, 71, 4.6)):
        z = float(sol(x, y)); a = np.linspace(0, 2*np.pi, 11); t = np.array([0, .5, .97, .97, 1.]); R = r*np.array([1.25, .95, .8, 1., 1.]); pan(m, np.stack(np.broadcast_arrays(x+R*np.cos(a)[:, None], y+R*np.sin(a)[:, None], z-8+(h+8)*t[None]), -1), PIERRE, (x, y, z+h/2))


def cite(m):
    pris = []
    def libre(x, y, r):
        if any((x-a)**2+(y-b)**2 < (r+c)**2 for a, b, c in pris): return False
        pris.append((x, y, r)); return True
    for x, y, z, p in FOYERS: pris.append((x, y, 3.5))
    for x, d, w, h, f in ((-205, 78, 9, 25, 24), (-140, 95, 8, 30, 22), (-106, 52, 7, 24, 17), (128, 82, 8, 27, 26), (214, 74, 9, 22, 19), (74, 46, 7, 22, 16), (-268, 58, 7, 19, 13), (268, 60, 7, 18, 0)): # eglises et tours de guet
        y = float(mur(x))+d; z = float(sol(x, y)); libre(x, y, w); murs(m, x, y, w, w, z-8, z+h, .1); [ouverture(m, (x+u*w*.22, y-w/2-.6, z+h-8), (1, 0, 0), 1.6, 4, .35, 1.6) for u in (-1, 1)]; pointe(m, x, y, z+h, w*.78, f, 4 if w < 8 else 8) if f else None; maison(m, x+w*1.4, y+3, w*2, w*1.1, h*.5, .1, False)
    n = 0
    for _ in range(5200):
        x = rng.uniform(-312, 312); y = float(mur(x))+rng.uniform(13, 205); w, d = rng.uniform(8, 17), rng.uniform(7, 10)
        if y > 185 or (abs(x) < 36 and y > 0) or not libre(x, y, max(w, d)*.46): continue
        r = min(np.hypot(x-a, y-b) for a, b, *_ in FOYERS); maison(m, x, y, w, d, rng.uniform(6.5, 13.5)+4*np.exp(-(x/120)**2), rng.choice([0, np.pi/2], p=[.62, .38])+rng.normal(0, .16)+x*.0006, r < 17 and rng.random() < .8); n += 1
    X, Y = np.linspace(-345, 345, 116), np.linspace(-56, 215, 40); G = np.stack(np.meshgrid(X, Y, indexing='ij'), -1); pan(m, np.concatenate([G, sol(G[..., 0], np.maximum(G[..., 1], mur(G[..., 0])))[..., None]-.4], -1), TOIT, (0, 0, -9999)); print('maisons', n)


def collines(m):
    X = np.linspace(-560, 560, 220)
    for k, (y, h, l) in enumerate([(-175, 4.5, 70), (-330, 2.5, 60)]):
        z = h+17*np.abs(X/300)**1.7+6*fbm(np.stack([X, 0*X+k*99, 0*X], -1), .011, 5, 60+k); t = np.linspace(0, 1, 7); P = np.stack([np.stack([X, 0*X+y-l*(1-s), z*s**.7-9*(1-s)+1.3*fbm(np.stack([X, 0*X+s*60, 0*X+k], -1), .05, 3, 9)*np.sin(np.pi*s)], -1) for s in t], 1); pan(m, P, COLLINE, (0, 0, -9999))
        if k: continue
        for _ in range(34): # tentes et perches de ceux qui attendaient devant la porte
            x = rng.normal(-70, 95); b = float(np.interp(x, X, z)); w, g = rng.uniform(2.2, 4.4), rng.uniform(-1.2, 1.2)
            if rng.random() < .65: pan(m, [[[x-w, y-1, b-1], [x+g, y-1, b+w*rng.uniform(.7, 1.1)]], [[x+w, y-1, b-1], [x+g, y-1, b+w*.8]]], PIERRE)
            else: H = rng.uniform(4, 8); pan(m, [[[x-.25, y-1, b-1], [x+g-.2, y-1, b+H]], [[x+.25, y-1, b-1], [x+g+.2, y-1, b+H]]], PIERRE)


def eclairer(m):
    """Lumiere des foyers sur chaque sommet, ombres portees lues dans une carte des hauteurs."""
    q = np.concatenate(m.q); c = np.concatenate(m.c); n = np.cross(q[:, 2]-q[:, 0], q[:, 3]-q[:, 1]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; pas = 1.5; x0, y0 = -360, -90; H = np.full((480, 220), -20.)
    bat = c[:, 0, 1] < .7; P = q[bat]
    for u in np.linspace(0, 1, 9):
        for v in np.linspace(0, 1, 9): p = (P[:, 0]*(1-u)+P[:, 1]*u)*(1-v)+(P[:, 3]*(1-u)+P[:, 2]*u)*v; i, j = ((p[:, 0]-x0)/pas).astype(int), ((p[:, 1]-y0)/pas).astype(int); k = (i >= 0) & (i < 480) & (j >= 0) & (j < 220); np.maximum.at(H, (i[k], j[k]), p[k, 2])
    S = q.reshape(-1, 3)+np.repeat(n, 4, 0)*1.2; N = np.repeat(n, 4, 0); B = np.zeros(len(S))
    for x, y, z, p, r in LUMIERES:
        v = np.array([x, y, z+5])-S; d = np.linalg.norm(v, axis=1); f = np.clip(np.einsum('ij,ij->i', N, v)/d*.85+.15, 0, 1)*p/(1+(d/r)**2); a = f > .004; o = np.zeros(a.sum())
        for t in np.linspace(.08, .8, 22): w = S[a]+v[a]*t; i, j = np.clip(((w[:, 0]-x0)/pas).astype(int), 0, 479), np.clip(((w[:, 1]-y0)/pas).astype(int), 0, 219); o = np.maximum(o, H[i, j]-w[:, 2]-1.5)
        B[a] += f[a]*np.clip(1-o/7, .0, 1)
    c[..., 2] = np.sqrt(np.clip(B, 0, 1)).reshape(-1, 4); print('eclaire', len(q), 'quads, part eclairee %.2f' % (B > .05).mean()); m.q, m.c, m.uv = [q], [c], [np.concatenate(m.uv)]


def ruban(L, nom, mat, base, haut, penche, l0, l1, lit, op, n=10):
    """Panneau qui monte en se couchant sous le vent."""
    t = np.linspace(0, 1, n+1); x = base[0]+penche*t**1.5; z = base[2]+haut*t; l = l0+(l1-l0)*t**.75; g = rng.random(); s = np.linspace(-1, 1, 5)
    P = np.stack([np.stack([x+l*u, 0*t+base[1], z], -1) for u in s]); U = np.stack([np.stack([0*t+u, t], -1) for u in s]); L(nom, mat).grille(P, U, np.broadcast_to([lit, g, op], P.shape))


def feux(L):
    O = sorted(FOYERS, key=lambda f: -f[1])
    for k, (x, y, z, p) in enumerate(O):
        for _ in range(3): h = rng.uniform(9, 19)*p; ruban(L, 'Ville Flammes', 'brasier', (x+rng.uniform(-7, 7), y+rng.uniform(-3, 3), z-5), h, h*.22, h*.34, h*.30, p, 1, 3)
        haut = rng.choice([70, 120, 175, 250])*rng.uniform(.8, 1.2)*p**.5
        ruban(L, f'Ville Fumee {k}', 'fumee', (x, y+4, z+1), haut, haut*rng.uniform(.22, .75), rng.uniform(5, 10), haut*rng.uniform(.2, .38), .75*p, rng.uniform(.45, .95))
    for v, h in ((46, 22), (66, 30), (88, 26), (112, 34), (136, 24)): ruban(L, 'Ville Flammes', 'brasier', (rng.uniform(-3, 3), v, PARVIS+44), h*1.25, h*.3, 11, 9, 1.3, 1, 3)
    ruban(L, 'Ville Flammes', 'brasier', (-18.5, 26, PARVIS+80), 24, 7, 6.5, 5, 1.1, 1, 3); ruban(L, 'Ville Flammes', 'brasier', (0, 8, PARVIS-2), 13, 3, 9, 8, .9, 1, 3)
    for k, (y, z, h, l, o) in enumerate(((172, 44, 95, 330, .8), (24, 22, 60, 300, .5), (-36, 4, 40, 340, .45))): ruban(L, f'Ville Nappe {k}', 'nappe', (0, y, z), h, 30, l, l, .7, o, 4)
    ruban(L, 'Ville Colonne 0', 'colonne', (2, 96, PARVIS+56), 540, 330, 17, 215, 1.25, 1., 16); ruban(L, 'Ville Colonne 1', 'colonne', (-14, 58, PARVIS+92), 380, 260, 9, 105, 1., .8, 12)


def fait(dos):
    L = Lot(); m = L('Ville', 'silhouette'); rempart(m); cathedrale(m); cite(m); eclairer(m); collines(m); feux(L); L.ecrit(dos+'/ville.vmsh', 25.)


if __name__ == '__main__': fait(sys.argv[1])
