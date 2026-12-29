"""Demon de la faim geant de l'auberge : blender -b -P presence_geant.py -- sortie.fbx [dossier d'apercus] [pas]
Repere : x a gauche de la bete, -y devant, z haut, metres ; z = 0 est le sol, origine sous le bassin."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import rodeur_corps as rc
from forme import rot, fbm, bruit, lisse

V, unit = rc.V, rc.unit
X, Y, Z = np.eye(3); DEG = np.pi/180
IPS = 30; TRI_CORPS, TRI_TETE = 17000, 3400; PAS_TETE = .065; FLOU = .30
COTES_ = (('G', 1), ('D', -1))
CYCLE, FOULEE, APPUI = 6., 15.6, .62      # duree d'un cycle (s), distance par cycle (m), part du cycle pied pose
VITESSE = FOULEE/CYCLE
ARRET, FREIN, REPRISE, ELAN, HALTE = 3.42, 2.6, 9.42, 3.2, 13.6  # Halte : phase d'arret x CYCLE, freinage, depart, relance, duree

# --- squelette
COL = np.array([(0, .2, 14.6), (0, 1.3, 17.2), (0, 1.5, 20.2), (0, .0, 23.4), (0, -2.5, 25.4), (0, -5.3, 25.2), (0, -7.9, 23.9), (0, -9.8, 21.6)])
COLONNE = ['bassin', 'rein', 'dos', 'cage', 'cou', 'nuque', 'gorge']
EPAULE, COUDE, POIGNET = V(3.3, -2.8, 23.6), V(5.0, .1, 13.6), V(4.5, -4.2, 4.6)
AV = unit(V(.02, -.10, -.99)); BAS = V(-.62, .78, 0); BAS = unit(BAS-AV*(BAS@AV)); LAT = np.cross(BAS, AV)
DOIGTS = [(.62, 1.55, 3.0), (.18, 1.75, 3.5), (-.28, 1.65, 3.2), (.75, .55, 2.3)]  # lateral, base, longueur ; le dernier est le pouce
HANCHE, GENOU, CHEVILLE, PLANTE, ORTEIL = V(1.45, .2, 14.2), V(1.9, -2.2, 8.0), V(1.75, 1.3, 2.7), V(1.75, -.5, .42), V(1.85, -2.5, .22)
FACE = unit(V(0, -.66, -.75)); FRONT = np.cross(FACE, X); FRONT = FRONT if FRONT[2] > 0 else -FRONT; O = COL[7]
GUEULE = O+FACE*1.75-FRONT*1.45
PRISE = POIGNET+AV*2.2+BAS*.75
MIR = {1: V(1, 1, 1), -1: V(-1, 1, 1)}


def doigts():
    """Quatre doigts de trois phalanges : quatre points chacun."""
    R = []
    for i, (l, b, L) in enumerate(DOIGTS):
        p = POIGNET+AV*b+LAT*l; d = unit(AV+LAT*(l*.30 if i < 3 else .95)+BAS*(.02 if i < 3 else .25)); P = [p]
        for x in (.42, .33, .25): P.append(P[-1]+d*L*x); d = unit(d+BAS*.16-LAT*(.4 if i == 3 else 0))
        R.append(P)
    return R


# Peaux pendantes : nom, os porteur, deux points de couture, longueur, graine, trous
PEAUX = [('aisselleG', 'brasG', V(3.3, .9, 21.0), V(4.3, -1.0, 18.3), 7.2, 1, 3), ('aisselleD', 'brasD', V(-3.2, 1.0, 20.6), V(-4.4, -.6, 18.9), 5.6, 2, 2),
         ('avantG', 'avantG', V(5.05, .7, 13.4), V(4.8, -1.7, 9.8), 4.6, 3, 1), ('avantD', 'avantD', V(-5.05, .7, 13.4), V(-4.9, -1.1, 11.0), 5.6, 4, 2),
         ('flancG', 'dos', V(2.5, -1.6, 17.4), V(2.0, -4.6, 17.7), 3.8, 5, 1), ('flancD', 'dos', V(-2.5, -1.2, 17.6), V(-1.6, -5.4, 17.7), 5.0, 6, 2),
         ('sternum', 'cage', V(.6, -5.6, 17.7), V(-.6, -6.7, 18.6), 4.6, 7, 1), ('ventre', 'bassin', V(1.7, -.6, 14.6), V(.1, -1.0, 14.1), 5.4, 8, 1),
         ('croupe', 'bassin', V(-1.8, .4, 14.6), V(-.2, 1.3, 14.0), 5.6, 9, 1), ('gosier', 'nuque', V(.15, -4.2, 24.6), V(-.1, -8.4, 23.0), 3.4, 10, 1), ('coudeD', 'brasD', V(-4.7, -.1, 16.0), V(-5.0, .8, 13.9), 3.0, 11, 0)]


def os_repos():
    """nom -> (parent, tete, bout)"""
    B = dict(racine=(None, V(0, 0, 0), V(0, 0, 2.))); p = 'racine'
    for i, n in enumerate(COLONNE): B[n] = (p, COL[i], COL[i+1]); p = n
    B['tete'] = ('gorge', O, O+FACE*2.7); B['machoire'] = ('tete', O+FACE*.55-FRONT*.45, O+FACE*2.05-FRONT*4.05)
    for c, s in COTES_:
        m = lambda p: p*MIR[s]
        B['clavicule'+c] = ('cage', m(V(.7, -1.6, 24.6)), m(EPAULE)); B['bras'+c] = ('clavicule'+c, m(EPAULE), m(COUDE)); B['avant'+c] = ('bras'+c, m(COUDE), m(POIGNET)); B['main'+c] = ('avant'+c, m(POIGNET), m(POIGNET+AV*1.6))
        for i, P in enumerate(doigts()):
            for j in range(3): B[f'd{i}{j}{c}'] = ('main'+c if j == 0 else f'd{i}{j-1}{c}', m(P[j]), m(P[j+1]))
        B['cuisse'+c] = ('bassin', m(HANCHE), m(GENOU)); B['jambe'+c] = ('cuisse'+c, m(GENOU), m(CHEVILLE)); B['pied'+c] = ('jambe'+c, m(CHEVILLE), m(PLANTE)); B['orteil'+c] = ('pied'+c, m(PLANTE), m(ORTEIL))
    for n, o, a, b, l, *_ in PEAUX: q = (a+b)/2; B[n+'0'] = (o, q, q-Z*l*.45); B[n+'1'] = (n+'0', q-Z*l*.45, q-Z*l)
    B['prise'] = ('mainG', PRISE, PRISE-Z*1.2); return B


B = os_repos()


# --- volumes
def cote(i, a, s):
    """Point du barreau i, de l'echine (a = 0) au sternum (a = pi)."""
    t = 1.95+.375*i; k = int(min(t, 3.999)); S = COL[k]+(COL[k+1]-COL[k])*(t-k); T_ = unit(np.interp(t, [2, 3, 4], [.30, -.35, -.62])*Y+Z*.9); n = np.cross(X, T_); n = n if n[1] < 0 else -n
    W, D = 3.0*np.sin(np.pi*(.27+.085*i))**.6, (2.5, 3.25, 3.7, 3.8, 3.5, 2.7)[i]
    return S+X*s*W*np.sin(a)**.85+n*D*(1-np.cos(a))-T_*((6., 5., 3.2, 1.7, 1.1, .8)[i]*np.sin(a*.5)**2-.5*max(a-2., 0))


COTES, FIN = 6, [2.05, 2.75, 2.95, 2.95, 2.90, 2.6]
CASSEES = {(2, 1): 1.55, (2, -1): 1.30, (4, -1): 2.2, (0, 1): 1.9, (0, -1): 1.7}


def buste(c, e):
    """Colonne, epines, barreaux de la cage, bassin."""
    t = np.linspace(0, 7, 23); P = np.stack([np.interp(t, range(8), COL[:, i]) for i in range(3)], 1); P[1:-1] = (P[:-2]+2*P[1:-1]+P[2:])/4; rng = np.random.default_rng(4)
    for i in range(22):
        o = COLONNE[min(int(t[i]), 6)]; d = unit(P[i+1]-P[i]); h = np.cross(d, X); h = h if h[1]+h[2] > 0 else -h; cou = t[i] > 4.2; r = .40 if cou else .52
        c(o, P[i]-h*.25, P[i+1]-h*.25, r, r, .25); e(o, P[i]-h*.1, (.56, .40, .40) if cou else (.66, .46, .46), k=.12)
        H = np.interp(t[i], [0, 1, 2.4, 3.6, 4.6, 5.6, 7], [.5, 1.4, 2.8, 4.4, 3.6, 1.5, .5])*rng.uniform(.62, 1.12); pt = P[i]+h*H-d*H*.42*rng.uniform(.6, 1.3)+X*rng.normal(0, .12)
        if i % 5 != 3: c(o, P[i], P[i]*.45+pt*.55, .30, .20, .22); c(o, P[i]*.45+pt*.55, pt-d*.12*H, .20, .055, .05)
        else: c(o, P[i], P[i]+(pt-P[i])*.35, .30, .24, .2)
    for i in range(COTES):
        for s in (1, -1):
            a = np.linspace(.12, CASSEES.get((i, s), FIN[i]), 11); Q = [cote(i, x, s) for x in a]; o = 'dos' if i < 3 else 'cage'; r = .20+.03*np.sin(np.arange(11)*1.9+i+s); r = r*(1 if (i, s) not in CASSEES else np.linspace(1, .55, 11))
            for j in range(10): c(o, Q[j], Q[j+1], r[j], r[j+1], .10)
            if i: # peau tendue entre les barreaux, pres de l'echine seulement
                for j in range(1+(i % 2)): m0, m1 = (Q[j]+cote(i-1, a[j], s))/2, (Q[j+1]+cote(i-1, a[j+1], s))/2; c(o, m0, m1, .24, .16, .30)
    for i in range(3, COTES-1): A, B_ = cote(i, FIN[i], 1)*[0, 1, 1], cote(i+1, FIN[i+1], 1)*[0, 1, 1]; c('dos' if i < 3 else 'cage', A, B_, .26, .30, .2)
    for i, s in ((3, 1), (3, -1), (4, 1), (5, 1), (5, -1)): p = cote(i, FIN[i], s); c('dos' if i < 3 else 'cage', p, p*[0, 1, 1], .22, .22, .2)
    for s in (1, -1): # ailes du bassin, creuses et evasees
        c('bassin', (s*.3, .5, 14.7), (s*2.0, .9, 16.1), .50, .28, .3); c('bassin', (s*2.0, .9, 16.1), (s*2.15, -.7, 15.5), .28, .24, .2); c('bassin', (s*2.15, -.7, 15.5), (s*1.2, -.5, 14.1), .24, .34, .25); c('bassin', (s*1.2, -.5, 14.1), (0, -.7, 13.5), .32, .28, .25)
        c('rein', (s*.55, 1.0, 16.2), (s*.8, 1.0, 19.3), .20, .16, .2)
    e('bassin', (0, .4, 14.2), (.9, .7, .8), k=.4)


def chairs(c):
    """Boyaux sous la cage et morceaux de viande restes aux barreaux."""
    A, B_ = V(.4, .6, 17.9), V(-.3, -.5, 14.6); T = np.linspace(0, 1, 10); P = [A+(B_-A)*u-Z*4*u*(1-u)*1.1+X*.25*np.sin(u*9)-Y*1.3*np.sin(u*np.pi) for u in T]
    for j in range(9): c('dos' if j < 3 else 'rein' if j < 6 else 'bassin', P[j], P[j+1], .20+.03*np.sin(j*2), .20+.03*np.sin(j*2+2), .06)
    rng = np.random.default_rng(8)
    for i, a, s in ((1, 2.5, 1), (1, 1.9, -1), (2, 1.5, 1), (3, 2.7, 1), (3, 2.9, -1), (4, 2.1, 1), (0, 1.8, 1), (0, 1.6, -1)):
        p = cote(i, a, s); l = rng.uniform(.5, 1.5); c('dos' if i < 3 else 'cage', p, p-Z*l*.5+rng.normal(0, .08, 3), .33, .26, .10); c('dos' if i < 3 else 'cage', p-Z*l*.5, p-Z*l+rng.normal(0, .1, 3), .25, .08, .08)


def bras(c, e, o, s):
    m = lambda p: p*MIR[s]; E, C, P = m(EPAULE), m(COUDE), m(POIGNET); b, a, h = 'bras'+o, 'avant'+o, 'main'+o; cl = 'clavicule'+o; d, f = C-E, P-C
    c(cl, (s*.5, -.6, 25.2), E, .34, .50, .3); c(cl, (s*.9, .7, 23.6), (s*2.6, -1.2, 24.8), .24, .30, .3); c(cl, (s*2.6, -1.2, 24.8), (s*2.0, 1.1, 22.4), .26, .10, .3); c(cl, (s*2.6, -1.2, 24.8), (s*3.7, -2.7, 24.5), .28, .20, .2); c(cl, (s*.5, -4.0, 23.6), E, .22, .30, .25)
    e(b, E+V(s*.05, .1, -.25), (.52, .62, .80), k=.35); q = unit(np.cross(np.cross(d, f), d)); w = X*s
    for k in range(5): # muscles seches en cordes autour de l'os
        g = k*2*np.pi/5; T = np.linspace(.03, .95 if k != 2 else .55, 6); R = [E+d*t+(q*np.cos(g+t*1.1)+w*np.sin(g+t*1.1))*(.16+.24*np.sin(np.pi*min(t*1.3, 1))) for t in T]
        for j in range(5): c(b, R[j], R[j+1], .20+.09*np.sin(np.pi*T[j]), .20+.09*np.sin(np.pi*T[j+1]), .10)
    e(b, C, (.55, .52, .55), k=.2); c(b, C, C+unit(d-f)*0-q*1.15+unit(f)*-.2, .34, .10, .15); n = w
    c(a, C, P, .24, .22, .1); c(a, C+n*.2, C+f*.45+n*.32, .36, .26, .2); c(a, C-n*.2+f*.03, C+f*.38-n*.34, .32, .22, .2); c(a, C+f*.4+n*.3, P+n*.22, .20, .17, .15); c(a, C+f*.35-n*.3, P-n*.22, .18, .16, .15); e(a, P, (.42, .40, .38), k=.2)
    A, L_ = m(AV), m(LAT); c(h, P, P+A*1.0, .32, .42, .2)
    for i, D in enumerate(doigts()):
        D = [m(x) for x in D]; r = (.21, .23, .21, .20)[i]; c(h, P+A*.2+L_*(.12 if i in (0, 3) else -.1), D[0], .24, r, .15)
        for j in range(3): c(f'd{i}{j}{o}', D[j], D[j+1], r*(1-.16*j), r*(.84-.16*j) if j < 2 else .045, .06); e(f'd{i}{j}{o}', D[j], (r*1.35*(1-.12*j),)*3, k=.08)


def jambe(c, e, o, s):
    m = lambda p: p*MIR[s]; H, K, A, F, G = m(HANCHE), m(GENOU), m(CHEVILLE), m(PLANTE), m(ORTEIL); q, j, p, t = 'cuisse'+o, 'jambe'+o, 'pied'+o, 'orteil'+o; d, f, u = K-H, A-K, F-A
    e(q, H, (.62, .74, .8), k=.4); c(q, H, K, .50, .36, .2); c(q, H+Y*.4+d*.05, H+d*.72+Y*.25, .62, .26, .25); c(q, H-Y*.35+d*.02, H+d*.85-Y*.3, .46, .26, .25); e(q, K+V(0, -.18, .1), (.44, .40, .62), k=.3); e(q, K+V(0, .15, .05), (.52, .42, .40), k=.25)
    c(j, K, A, .33, .24, .15); c(j, K+f*.05+Y*.35, K+f*.55+Y*.34, .46, .20, .25); c(j, K+f*.5+Y*.3, A+Y*.28, .20, .16, .15); e(j, A, (.42, .44, .44), k=.15); c(p, A, A+Y*.75+Z*.35, .30, .12, .15)
    c(p, A, F, .32, .36, .15); c(p, A+u*.1-Y*.2, F-Y*.1+Z*.15, .22, .24, .15)
    for i in (-1, 0, 1): v = G+X*(i*.62)+Y*abs(i)*.35-F; c(p, A+u*.5+X*i*.12, F+X*i*.34, .20, .24, .12); c(t, F+X*i*.34, F+X*i*.2+v*.55+Z*.10, .27, .20, .10); c(t, F+X*i*.2+v*.55+Z*.10, F+v*1.0-Z*.05, .20, .05, .06); e(t, F+X*i*.2+v*.55+Z*.12, (.24,)*3, k=.08)
    c(p, F, F+Y*.85+X*s*.2-Z*.1, .24, .07, .12)


def tete(c, e):
    """Crane bombe a face courte, orbites noyees de peau, machoire decrochee qui pend."""
    p = lambda x, y, z: O+X*x+FACE*y+FRONT*z; R = np.stack([X, FACE, FRONT], 1)
    e('tete', p(0, .25, .55), (.98, 1.45, .80), R, .35); e('tete', p(.16, 1.10, .62), (.92, 1.0, .66), R, .4); c('tete', p(0, 1.4, .1), p(0, 2.35, -.15), .80, .56, .3)
    for s in (1, -1):
        c('tete', p(s*.30, 1.98, .85), p(s*.90, 1.40, .55), .20, .18, .2); c('tete', p(s*.90, 1.40, .55), p(s*1.0, .5, -.20), .18, .16, .2); c('tete', p(s*1.0, .75, -.2), p(s*.62, 2.1, -.45), .17, .18, .2)
        c('tete', p(s*.62, 1.7, -.50), p(s*.30, 2.60, -.55), .22, .17, .15); e('tete-', p(s*.50, 2.02, .38), (.36, .46, .40), R, .15, -1); e('tete-', p(s*1.05, 1.1, .05), (.30, .50, .32), R, .25, -1); e('tete-', p(s*.13, 2.72, .02), (.10, .30, .20), R, .06, -1)
        for (a, b, ra, rb) in zip(MACHOIRE, MACHOIRE[1:], (.22, .24, .21, .19), (.24, .21, .19, .17)): c('machoire', p(s*a[0], *a[1:]), p(s*b[0], *b[1:]), ra, rb, .15)
        c('machoire', p(s*.82, .75, -.3), p(s*.78, .75, -1.9), .11, .08, .2); c('machoire', p(s*.76, 1.25, -.45), p(s*.72, .95, -2.1), .06, .05, .15)
    for y, z, l, x in ((-.75, .75, .75, .1), (-.35, 1.05, .95, -.12), (.15, 1.22, .55, .05), (-.3, .8, .6, .62), (-.45, .7, .5, -.60)): c('tete', p(x, y, z-.1), p(x*1.5, y-l*.75, z+l*.8), .24, .05, .2)
    e('tete-', p(0, 1.7, -.75), (.42, .95, .36), R, .12, -1); c('tete', p(0, .3, -.5), p(0, .35, -1.2), .5, .36, .3); c('machoire', p(-.5, .35, -1.6), p(.5, .35, -1.6), .28, .28, .25)
    c('machoire', p(0, .5, -1.7), p(.1, 1.25, -2.9), .26, .10, .15)
    for s in (1, -1): c('gorge', (s*.30, -7.9, 23.3), (s*.40, -9.6, 21.2), .17, .17, .2); c('cou', (s*.4, -3.2, 23.9), (s*.35, -5.6, 24.5), .24, .17, .2); c('nuque', (s*.35, -5.6, 24.5), (s*.30, -7.9, 23.3), .17, .17, .2)


MACHOIRE = [(.92, .55, -.35), (.90, .45, -1.55), (.62, 1.15, -2.9), (.40, 1.75, -3.75), (.10, 2.05, -4.05)]  # lateral, face, front : de la charniere au menton


def dents():
    """Crocs dechausses : (os, base, pointe, rayon)."""
    rng = np.random.default_rng(3); R = []; p = lambda x, y, z: O+X*x+FACE*y+FRONT*z; haut, bas = np.array([(.70, 1.2, -.55), (.56, 1.8, -.62), (.32, 2.52, -.66), (0, 2.72, -.62)]), np.array([(.74, .95, -2.3), (.58, 1.35, -2.95), (.38, 1.92, -3.65), (.12, 2.2, -3.95)])
    for os_, Q, sens, n, a, b in (('tete', haut, V(0, .1, -1), 9, .35, 1.0), ('machoire', bas, V(0, .92, .40), 9, .25, .75)):
        for s in (1, -1):
            for u in np.linspace(.03, .97, n)*(len(Q)-1):
                if rng.random() < .14: continue
                q = np.array([np.interp(u, range(len(Q)), Q[:, i]) for i in range(3)])*[s, 1, 1]; l = a+(b-a)*rng.random()**1.6; R.append((os_, p(*q), p(*(q+sens*l+rng.normal(0, .07, 3))), .05+.07*l))
    return R


def volumes():
    L = []
    def c(o, a, b, ra, rb, k=.15): L.append((o, ('c', V(*a), V(*b), ra, rb, k, 1)))
    def e(o, p, r, R=None, k=.15, s=1): L.append((o, ('e', V(*p), V(*r), np.eye(3) if R is None else R, 0, k, s)))
    buste(c, e); chairs(c)
    for o, s in COTES_: bras(c, e, o, s); jambe(c, e, o, s)
    tete(c, e); return L


BOEUF = 1.4  # depouille de 3,8 m du mufle a la croupe


def bete():
    """Depouille de boeuf tenue par le dos, axe le long de y, centree sur la prise."""
    L = []; c = lambda a, b, ra, rb, k=.14: L.append(('x', ('c', PRISE+V(*a)*BOEUF, PRISE+V(*b)*BOEUF, ra*BOEUF, rb*BOEUF, k, 1)))
    c((0, 0, -.35), (.05, -1.0, -.75), .42, .36); c((0, 0, -.35), (-.05, 1.0, -.85), .42, .36); c((.05, -1.0, -.75), (.1, -1.45, -1.6), .24, .17); c((.1, -1.45, -1.6), (.12, -1.75, -2.2), .20, .10)
    for s, y, z in ((1, -.85, -.9), (-1, -.95, -.95), (1, .95, -1.0), (-1, 1.05, -1.05)): c((s*.16, y, z), (s*.22, y*1.12, z-.75), .13, .08); c((s*.22, y*1.12, z-.75), (s*.18, y*1.02, z-1.45), .08, .055)
    return L


# --- peaux pendantes
def peau_pendante(nom, porteur, a, b, long, graine, trous, nu=11, nv=13):
    """Nappe dechiree : sommets, triangles, poids, couleur ; chaque fil s'arrete plus ou moins haut."""
    rng = np.random.default_rng(graine); u, t = np.linspace(0, 1, nu), np.linspace(0, 1, nv); travers = b-a; dehors_ = unit(np.cross(travers, Z)); larg = np.linalg.norm(travers)
    fin = np.clip(.62+.28*np.sin(u*np.pi*rng.uniform(1.6, 2.6)+rng.uniform(0, 6))+rng.normal(0, .09, nu), .25, 1); fin[rng.integers(2, nu-2)] = 1.; P = np.zeros((nv, nu, 3))
    for j in range(nv):
        for i in range(nu):
            h = t[j]*fin[i]; serre = 1-.38*h**.8; pli = np.sin(u[i]*np.pi*2.6+graine+h*1.5); P[j, i] = a+travers*(.5+(u[i]-.5)*serre)-Z*(long*h+.25*larg*np.sin(np.pi*u[i])*(1-h)*.5)+dehors_*(.20*pli*(.3+h)+.25*np.sin(h*4+graine)*h)+unit(travers)*.18*np.sin(h*7+i*1.3)*h
    F = [(j*nu+i, j*nu+i+1, (j+1)*nu+i+1, (j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)]; troues = {(rng.integers(3, nv-3), rng.integers(1, nu-2)) for _ in range(trous*2)}
    f = np.array([x for k, (p, q, r, s) in enumerate(F) if (k//(nu-1), k % (nu-1)) not in troues for x in ((p, q, r), (p, r, s))]); v = P.reshape(-1, 3); h = np.repeat(t, nu)*np.tile(fin, nv); W = []
    for x in h: g = lisse(.0, .16, x); k = lisse(.25, .75, x); W.append({o: float(w) for o, w in ((porteur, 1-g), (nom+'0', g*(1-k)), (nom+'1', g*k)) if w > .02})
    bord = np.clip(np.repeat(t, nu)*1.1-.55, 0, .5)+.35*(np.abs(np.tile(u, nv)-.5) > .42); return v, f, W, np.c_[np.zeros((len(v), 3)), np.clip(bord, 0, .7)], np.interp(h, [0, .3, 1], [.45, .7, .85])


# --- maillage
def allege(v, q, n, bouge=None):
    """Quads -> triangles, n au plus ; bouge(v, normales) deplace les sommets avant la reduction."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update()
    if bouge: a = np.zeros(len(v)*3); me.vertices.foreach_get('normal', a); me.vertices.foreach_set('co', bouge(v, a.reshape(-1, 3)).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, dehors(v, f)


def dehors(v, f):
    """Faces vers l'exterieur (volume signe positif)."""
    t = v[f]; return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def occlusion(v, n, A, portee=6., rayons=20):
    rng = np.random.default_rng(1); D = rng.normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.zeros(len(v))
    for i in range(len(v)):
        p = Vector(v[i]+n[i]*.05); R[i] = sum(A.ray_cast(p, Vector(d if d@n[i] > 0 else -d), portee)[0] is None for d in D)/rayons
    return R


def relief(v, n):
    """Peau tendue et creux de muscle, en metres le long de la normale."""
    a = np.where(v[:, 2] < 1.2, .3, 1.); corde = np.abs(bruit(v*[1.6, 1.6, .22], 1., 11))*.13; return a*(fbm(v, .55, 4, 2)*.13+fbm(v, 1.9, 2, 8)*.05-corde+np.clip(1-np.abs(fbm(v*[1, .6, 1], .8, 3, 5))*8, 0, 1)*.05)


def couleurs(v, n):
    """Genre : r os nu, g boyau, b interieur de cage et de gueule, a chair a vif."""
    C = np.zeros((len(v), 4)); a = fbm(v, .42, 3, 14); buste_ = lisse(15., 17.5, v[:, 2])*lisse(-5.5, -3.8, v[:, 1]); axe = np.stack([np.zeros(len(v)), np.interp(v[:, 2], [17, 25], [-.8, -2.6]), v[:, 2]], 1); r = v-axe; vers = -(n*r).sum(1)/(np.linalg.norm(r, axis=1)+1e-6)
    C[:, 2] = np.clip(vers*1.5, 0, .8)*buste_; g = (v-GUEULE)@np.stack([X, FACE, FRONT], 1); C[:, 2] = np.maximum(C[:, 2], np.exp(-((g/[.6, 1.3, .8])**2).sum(1))); C[:, 3] = np.clip(.5+(a-.22)*2.2, 0, 1); C[:, 0] = lisse(26.6, 28.2, v[:, 2])*.8; return C


def construit(h):
    """Sommets, triangles, poids, genre et part de ciel."""
    L = volumes(); T = ('tete', 'tete-', 'machoire'); vs, fs, W, cols, aos = [], [], [], [], []; n0 = 0
    def ajoute(v, f, w, col, ao): nonlocal n0; vs.append(v); fs.append(f+n0); W.extend(w); cols.append(col); aos.append(ao); n0 += len(v)
    bouge = lambda v, n: v+n*relief(v, n)[:, None]
    corps = allege(*rc.maillage([x for x in L if x[0] not in T], h, V(-7.5, -11.5, -.4), V(7.5, 7.5, 32)), TRI_CORPS, bouge)
    crane = allege(*rc.maillage([x for x in L if x[0] in T], PAS_TETE, O+V(-1.9, -4.2, -5.4), O+V(1.9, 3.6, 2.4)), TRI_TETE, lambda v, n: v+n*relief(v, n)[:, None]*.6)
    A = BVHTree.FromPolygons(np.r_[corps[0], crane[0]].tolist(), np.r_[corps[1], crane[1]+len(corps[0])].tolist())
    for v, f in (corps, crane):
        N, w = rc.poids(v, L, FLOU); n = normales(v, f); ajoute(v, f, [{b: w[i, k] for i, b in enumerate(N) if w[i, k] > .02} for k in range(len(v))], couleurs(v, n), occlusion(v, n, A))
    for os_, b, p, r in dents():
        d = p-b; x = unit(np.cross(d, X+Y*.3)); y = unit(np.cross(d, x)); a = np.linspace(0, 2*np.pi, 6)[:-1]; K = np.array([b-d*.25+r*(np.cos(t)*x+np.sin(t)*y) for t in a]+[b+d*.5+r*.7*(np.cos(t)*x+np.sin(t)*y) for t in a]+[p]); F = [t for j in range(5) for t in ((j, (j+1) % 5, 5+(j+1) % 5), (j, 5+(j+1) % 5, 5+j), (5+j, 5+(j+1) % 5, 10))]
        ajoute(K, dehors(K, np.array(F)), [{os_: 1.}]*11, np.tile([1., 0, 0, 0], (11, 1)), np.repeat([.45, .8, 1.], [5, 5, 1]))
    for args in PEAUX: ajoute(*peau_pendante(*args))
    v, f = allege(*rc.maillage(bete(), .05, PRISE+V(-1.1, -3.1, -4.3), PRISE+V(1.1, 2.6, .8)), 700); ajoute(v, f, [{'prise': 1.}]*len(v), np.tile([0, 0, 0, .75], (len(v), 1)), np.full(len(v), .7))
    return np.concatenate(vs), np.concatenate(fs), W, np.concatenate(cols), np.concatenate(aos)


# --- mouvements
def courbe(t, *cles):
    """Hermite monotone : pas de depassement entre deux cles."""
    T, Y_ = np.array([c[0] for c in cles], float), np.array([c[1] for c in cles], float); Y_ = Y_.reshape(len(T), -1); h = np.diff(T)[:, None]; d = np.diff(Y_, axis=0)/h; m = np.zeros_like(Y_)
    a, b = d[:-1], d[1:]; ok = a*b > 0; m[1:-1] = np.where(ok, 2*a*b/np.where(ok, a+b, 1), 0); t = np.clip(t, T[0], T[-1]); i = min(np.searchsorted(T, t, 'right')-1, len(T)-2); u = (t-T[i])/h[i, 0]
    r = (2*u**3-3*u**2+1)*Y_[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*Y_[i+1]+(u**3-u*u)*h[i]*m[i+1]; return r if len(r) > 1 else float(r[0])


CONTACT, LEVE = -5.7, 1.9  # y de la plante au contact ; hauteur du pied en l'air


def pied(f):
    """Phase du pied (0 = contact) -> plante (y, z), inclinaison du pied et des orteils en degres."""
    f = f % 1.; y1 = CONTACT+FOULEE*APPUI
    if f < APPUI: return CONTACT+FOULEE*f, PLANTE[2], courbe(f, (0, -10), (.10, 0), (.34, 4), (APPUI, 34)), courbe(f, (0, -14), (.07, 0), (.45, 0), (APPUI, -4))
    u = (f-APPUI)/(1-APPUI); p = FOULEE*(1-APPUI); y = (2*u**3-3*u*u+1)*y1+(u**3-2*u*u+u)*p+(3*u*u-2*u**3)*CONTACT+(u**3-u*u)*p
    return y, PLANTE[2]+LEVE*np.sin(np.pi*u**.8)**1.3, courbe(u, (0, 34), (.22, 52), (.7, 8), (1, -10)), courbe(u, (0, -4), (.25, 30), (.75, 4), (1, -14))


def marche(f, k=1.):
    """Pose de marche a la phase f ; k = part de l'allure, 1 en marche, 0 a l'arret."""
    w = 2*np.pi*f; o = lambda r, n=1: np.cos(n*(w-2*np.pi*r)); vif = .35+.65*k
    P = dict(racine=V(.62*np.sin(w-.3), 0, -.55-.36*o(.07, 2)), roulis=[-3.2*o(.30), 1.2*o(.36), 1.6*o(.42), 1.8*o(.46), 1.*o(.5), .8*o(.56), .8*o(.62)],
             tangages=[1.2*o(.12, 2), .9*o(.17, 2), 1.*o(.21, 2), 1.2*o(.25, 2), 1.7*o(.30, 2), 2.*o(.35, 2), 2.2*o(.40, 2)], lacets=[-6*o(.0), 4.5*o(.05), 5.*o(.09), 5.5*o(.13), -3.*o(.20), -3.5*o(.26), -3.*o(.32)], tete=(2.6*o(.45, 2), -2.5*o(.38), 3*o(.42)), machoire=3.2*o(.52, 2), prise=0.)
    for c, s in COTES_:
        g = f if s > 0 else f+.5; P['pied'+c] = (s*1.75, *pied(g)); v = -np.sin(2*np.pi*(g-.12)); u = .5+.5*np.sin(2*np.pi*(g-.12))
        P['main'+c] = (V(s*(4.7+.25*v), -6.1+3.2*np.cos(2*np.pi*(g-.12)), 5.), V(s*-.06, .24-.26*v*vif, -1.), .30+.55*u*u, 8+7*v*vif)
    for i, (n, *_) in enumerate(PEAUX): q = i*1.7; P[n] = (4*k+vif*4.5*np.sin(w+q), 4*k+vif*9*np.sin(w+q-1.0), vif*4*np.sin(w*2+q))
    return P


def allure(t):
    """Halte : phase de marche et part de vitesse. La plante posee suit exactement cette vitesse."""
    S = lambda u: u**3-.5*u**4; a = ARRET-FREIN/2; u, r = np.clip((t-a)/FREIN, 0, 1), np.clip((t-REPRISE)/ELAN, 0, 1)
    d = min(t, a)+FREIN*(u-S(u))+ELAN*S(r)+max(t-REPRISE-ELAN, 0); return d/CYCLE, 1-u*u*(3-2*u)+r*r*(3-2*r)


def halte(t):
    """Il ralentit, ramasse une bete de la main gauche, la porte a sa gueule, repart."""
    f, k = allure(t); P = marche(f, k); q = lambda *c: courbe(t, *c)
    plie = q((1.4, 0), (5.2, 1), (6.3, 1), (9.6, .28), (HALTE, 0)); P['racine'] = P['racine']+V(-.25*plie, .5*plie, -1.55*plie)
    P['tangages'] = [a+plie*b for a, b in zip(P['tangages'], (5, 7, 7, 6, 3, 2, 0))]; P['lacets'] = [a+plie*b for a, b in zip(P['lacets'], (0, -2, -3, -4, -3, -3, -3))]
    mange = q((7.4, 0), (9.0, 1), (10.4, .9), (11.2, -.9), (12., -.5), (HALTE, 0)); avale = q((9.9, 0), (10.9, 1), (11.5, .9), (12.8, 0)); P['tangages'] = [a-avale*b for a, b in zip(P['tangages'], (0, 1, 2, 3, 7, 12, 14))]; P['tangages'][6] += 7*max(mange, 0); ta, la, ro = P['tete']
    P['tete'] = (ta+q((1., 0), (3.4, 9), (6.2, 13), (8.6, -9), (9.7, -4), (10.3, 9), (10.9, -22), (11.5, -19), (HALTE, 0)), la-q((1., 0), (3., 11), (6.4, 9), (8.4, 0), (HALTE, 0)), ro+q((6., 0), (9., 8), (10.5, -9), (11.4, 3), (HALTE, 0)))
    P['machoire'] += q((5., 0), (8.6, 17), (9.4, 15), (9.75, -24), (10.15, -6), (10.5, -27), (11.1, -10), (11.7, -20), (12.5, -4), (HALTE, 0))
    c, d, h, x = P['mainG']; sol = q((2.2, 0), (4.9, 1), (6.4, 1), (7.6, 0)); P['mainG'] = (c+(V(4.3, -9.6, 5.)-c)*max(sol, float(6.4 < t < 7.6)), d+(V(-.05, -.42, -1.)-d)*sol, h+(.05-h)*sol, x+q((2.6, 0), (4.6, -14), (5.4, -8), (6.2, 30), (9.6, 34), (10.2, 8), (12, 4), (HALTE, 0)))
    P['gueule'] = q((6.3, 0), (9.3, 1), (10.05, 1), (HALTE-.35, 0)); P['prise'] = float(5.95 < t < 9.8)
    bal = np.sin(t*2.4)*np.exp(-max(t-6.5, 0)*.18)*float(t > 6.2); n = 'aisselleG'; P[n] = (P[n][0]+plie*6, P[n][1]+9*bal, P[n][2]+5*bal); P['ballant'] = 13*bal; return P


def base(d, n):
    d = unit(d); s = unit(np.cross(d, n)); return np.stack([s, d, np.cross(s, d)], 1)


def deux_os(R, T, h, k, cible, pole):
    """Os h puis k vers une cible, pli du cote du pole ; renvoie le bout atteint."""
    H = T[h]; la, lb = np.linalg.norm(B[h][2]-B[h][1]), np.linalg.norm(B[k][2]-B[k][1]); d = cible-H; D = min(np.linalg.norm(d), (la+lb)*.996); u = unit(d); x = (la*la-lb*lb+D*D)/(2*D); v = unit(pole-(pole@u)*u); K = H+u*x+v*np.sqrt(max(la*la-x*x, 0)); F = H+u*D
    n0 = np.cross(B[h][2]-B[h][1], B[k][2]-B[k][1]); n1 = np.cross(K-H, F-K); R[h] = base(K-H, n1)@base(B[h][2]-B[h][1], n0).T; T[k] = K; R[k] = base(F-K, n1)@base(B[k][2]-B[k][1], n0).T; return F


def place_bras(R, T, P, c, s, suit):
    """Bras vers sa cible ; la hauteur du poignet se regle pour que le doigt le plus bas frole le sol."""
    m = MIR[s]; cible, d, frole, flex = P['main'+c]; w = P.get('gueule', 0) if c == 'G' else 0.; suit('clavicule'+c); R['clavicule'+c] = rot(X, .05*(cible[1]+6.1)*-1*(1-w))@R['cage']; suit('bras'+c, np.eye(3)); cible = cible.copy(); d = unit(d)
    bouche = T['tete']+R['tete']@(GUEULE-O); u = lisse(0, 1, w); arc = np.sin(np.pi*u); paume = unit(BAS*m*(1-u)+V(-.25*s, .55, .8)*u); dir_ = unit(d*(1-u)+V(-.72*s, -.30, .10)*u); tenue = bouche+V(1.5*s, .55, .75)
    for tour in range(4):
        but = cible*(1-u)+tenue*u+V(.9*s, -1.6, 0)*arc; F = deux_os(R, T, 'bras'+c, 'avant'+c, but, V(s*(.35+.8*u), 1., -.5*u)); h = 'main'+c; T[h] = F; R[h] = base(dir_, paume)@base(AV*m, BAS*m).T; bas = []
        for i in range(4):
            axe = unit(np.cross(B[f'd{i}1{c}'][1]-B[f'd{i}0{c}'][1], BAS*m))
            for j in range(3): n = f'd{i}{j}{c}'; suit(n); R[n] = R[B[n][0]]@rot(axe, flex*(.6, 1.1, .9)[j]*(1+.16*np.sin(i*2.1))*DEG)
            bas.append((T[n]+R[n]@(B[n][2]-B[n][1]))[2])
        cible[2] += frole-min(bas) if u < .02 or tour == 0 and u < .5 else 0


def resout(P):
    """Pose -> nom -> (rotation globale), (position de tete), echelle de la prise."""
    R, T = {}, {}
    def suit(n, Rg=None): p = B[n][0]; T[n] = T[p]+R[p]@(B[n][1]-B[p][1]); R[n] = R[p] if Rg is None else Rg
    R['racine'], T['racine'] = np.eye(3), V(0, 0, 0); a = l = r = 0.
    for i, n in enumerate(COLONNE):
        a += P['tangages'][i]; l += P['lacets'][i]; r += P['roulis'][i]; suit(n, rot(Z, l*DEG)@rot(X, a*DEG)@rot(Y, r*DEG))
        if i == 0: T[n] = B[n][1]+P['racine']
    ta, la, ro = P['tete']; suit('tete', rot(Z, (l*.6+la)*DEG)@rot(X, (a*.7+ta)*DEG)@rot(Y, (r*.5+ro)*DEG)); suit('machoire', R['tete']@rot(X, P['machoire']*DEG))
    for c, s in COTES_:
        place_bras(R, T, P, c, s, suit); x, y, z, inc, ort = P['pied'+c]; pl = V(x, y, z); Rp = rot(X, inc*DEG); ch = pl+Rp@((CHEVILLE-PLANTE)*MIR[s]); suit('cuisse'+c, np.eye(3)); F = deux_os(R, T, 'cuisse'+c, 'jambe'+c, ch, V(s*.22, -1, .1))
        T['pied'+c] = F; R['pied'+c] = Rp; T['orteil'+c] = F+Rp@((PLANTE-CHEVILLE)*MIR[s]); R['orteil'+c] = rot(X, ort*DEG); RATE.append(np.linalg.norm(F-ch))
    for n, *_ in PEAUX: g, h, j = P[n]; suit(n+'0', rot(X, -g*DEG)@rot(Y, j*DEG)); suit(n+'1', rot(X, -h*DEG)@rot(Y, j*1.5*DEG))
    suit('prise', rot(X, P.get('ballant', 0)*DEG)); return R, T, max(P['prise'], .001)


RATE = []  # ecart entre cheville voulue et cheville atteinte
CLIPS = (('Marche', lambda t: marche(t/CYCLE), CYCLE), ('Halte', halte, HALTE))


def controle():
    """Glissement de la plante posee, reserve d'extension, hauteur des doigts, raccord des clips."""
    for nom, f_, duree in CLIPS:
        av = lambda t: VITESSE*t if nom == 'Marche' else FOULEE*allure(t)[0]; gl, bas = 0., []; prec = {}
        for t in np.arange(0, duree+1e-6, 1/IPS):
            R, T, _ = resout(f_(t))
            for c, s in COTES_:
                p = T['orteil'+c]-Y*av(t); sol = T['orteil'+c][2] < PLANTE[2]+.002; gl = max(gl, np.linalg.norm(p-prec[c][0])) if sol and prec.get(c, (0, 0))[1] else gl; prec[c] = (p, sol); bas.append(min((T[f'd{i}2{c}']+R[f'd{i}2{c}']@(B[f'd{i}2{c}'][2]-B[f'd{i}2{c}'][1]))[2] for i in range(4)))
        print('CONTROLE', nom, 'glissement par image %.4f m' % gl, 'doigt le plus bas %.2f, median %.2f' % (min(bas), np.median(bas)))
    a, b, c = resout(marche(0.)), resout(halte(0.)), resout(halte(HALTE)); e = lambda p, q: max(np.linalg.norm(p[1][n]-q[1][n]) for n in B); print('CONTROLE raccord debut %.4f fin %.4f m, phase finale %.4f, jambe trop courte de %.3f m' % (e(a, b), e(a, c), allure(HALTE)[0], max(RATE)))


# --- Blender
def maille_objet(v, f, W, col, ao):
    me = bpy.data.meshes.new('Geant'); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); x = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('normal', x); n = x.reshape(-1, 3)
    k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    for nom, U in (('repos', v[:, :2]), ('hauteur', np.stack([v[:, 2], ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=nom).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', col[li].astype(np.float32).ravel()); ob = bpy.data.objects.new('Geant', me); bpy.context.scene.collection.objects.link(ob); G = {}
    for i, d in enumerate(W):
        for o, x in d.items(): G.setdefault(o, []).append((i, x))
    for o, l in G.items():
        g = ob.vertex_groups.new(name=o)
        for i, x in l: g.add([i], float(x), 'REPLACE')
    return ob


def squelette():
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); bpy.context.scene.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, b) in B.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    ar.animation_data_create().action = bpy.data.actions.new('Geant'); return ar


def cle(ar, M0, pose, image, avant):
    R, T, taille = pose; M = {}
    for o in B: m = np.eye(4); m[:3, :3] = R[o]@M0[o][:3, :3]; m[:3, 3] = T[o]; M[o] = m
    for o, (p, *_) in B.items():
        L_ = np.linalg.inv(M0[p])@M0[o] if p else M0[o]; Q = np.linalg.inv(M[p])@M[o] if p else M[o]; mat = Matrix((np.linalg.inv(L_)@Q).tolist()); pb = ar.pose.bones[o]; q = mat.to_quaternion()
        if o in avant and avant[o].dot(q) < 0: q.negate()
        avant[o] = q; pb.rotation_quaternion = q; pb.location = mat.to_translation(); pb.keyframe_insert('rotation_quaternion', frame=image); pb.keyframe_insert('location', frame=image)
        if o == 'prise': pb.scale = (taille,)*3; pb.keyframe_insert('scale', frame=image)


def main():
    a = sys.argv[sys.argv.index('--')+1:]; h = float(a[2]) if len(a) > 2 else .10; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = IPS; controle()
    if a[0] == 'controle': return
    v, f, W, col, ao = construit(h); print('triangles', len(f), 'sommets', len(v), 'os', len(B), 'boite', v.min(0).round(2), v.max(0).round(2), 'occlusion', np.percentile(ao, [5, 50, 95]).round(2))
    ob, ar = maille_objet(v, f, W, col, ao), squelette(); ob.parent = ar; ob.modifiers.new('a', 'ARMATURE').object = ar; M0 = {b.name: np.array(b.matrix_local) for b in ar.data.bones}; fin = 1
    for nom, f_, duree in CLIPS:
        n = round(duree*IPS); avant = {}
        for j in list(range(0, n, 2))+[n]: cle(ar, M0, resout(f_(j/IPS)), fin+j, avant)
        print('CLIP', nom, fin, fin+n); fin += n+10
    S.frame_start, S.frame_end = 1, fin-10
    if len(a) > 1 and a[1] != '-': import importlib.util as iu; m = iu.spec_from_file_location('vues', a[1]+'/vues.py'); k = iu.module_from_spec(m); m.loader.exec_module(k); k.rendre(S, ob, a[1])
    bpy.ops.object.select_all(action='DESELECT'); ar.select_set(True); ob.select_set(True); S.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=a[0], use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=2, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


main()
