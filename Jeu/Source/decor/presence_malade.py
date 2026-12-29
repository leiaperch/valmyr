"""Malade mal releve de l'Abbaye, corps retourne et chemise dechiree.
blender -b --factory-startup -P presence_malade.py -- <etape> <dossier de travail> [sortie.fbx]
Etapes, dans l'ordre : corps, tissu (simulation, 2 a 3 minutes), assemble (ecrit le FBX), planche, verifie ; brut, brut_mouvement, brut_tissu et glisse pour le controle.
Repere : x a sa gauche, -y devant (sens de la marche), z haut, metres, sol a z = 0. La pose de repos est deja cassee."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import time, bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from forme import fbm, bruit, lisse, rot
from uzhrael_corps import champ

V = lambda *a: np.array(a, float)
unit = lambda d: np.asarray(d, float)/np.linalg.norm(d)
X, Y, Z, I3, DG = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1), np.eye(3), np.pi/180
penche = lambda t: V(0, np.sin(t*DG), np.cos(t*DG))    # direction inclinee de t degres vers l'arriere
IPS, COTES = 30, (('G', 1), ('D', -1))
CUISSE, JAMBE, BRAS, AVANT = .435, .415, .285, .245


# --- squelette de repos
def genou(h, a, pole=V(0, -1, .1)):
    d = a-h; D = min(np.linalg.norm(d), (CUISSE+JAMBE)*.999); u = unit(d); x = (CUISSE**2-JAMBE**2+D*D)/(2*D); n = unit(pole-(pole@u)*u); return h+u*x+n*np.sqrt(max(CUISSE**2-x*x, 0))


def thorax():
    """Axe des vertebres au-dessus de la cassure : points et inclinaisons, 41 pas."""
    a = np.linspace(47, 69, 41); p = [CASSE]
    for t in a[1:]: p.append(p[-1]+penche(t)*LT/40)
    return np.array(p), a


BAS, S1, CASSE, LT = V(0, -.01, .875), V(0, .012, .94), V(0, -.030, 1.035), .405
AXE, INC = thorax(); DORS, C7 = AXE[19], AXE[40]; C4 = C7+penche(100)*.062; ATLAS = C4+penche(143)*.052
TV, TF = penche(166), np.cross(X, penche(166))        # sommet du crane et visage, tete renversee
TM = np.stack([np.cross(TF, TV), TF, TV], 1); TO = ATLAS+TV*.072+TF*.016
tete_ = lambda x, y, z: TO+TM@V(x, y, z)
CHARNIERE, OUVRE = V(0, .004, -.034), 27               # machoire
EP = {'G': C7-penche(66)*.050+V(.158, 0, 0)+np.cross(X, penche(66))*-.012, 'D': C7-penche(66)*.056+V(-.152, 0, 0)+np.cross(X, penche(66))*-.002}
DB = {'G': (unit(V(.26, -.44, -.86)), unit(V(.20, .95, .02))), 'D': (unit(V(-.30, -.16, -.94)), unit(V(-.10, .80, -.58)))}
CO = {c: EP[c]+DB[c][0]*BRAS for c in 'GD'}; PO = {c: CO[c]+DB[c][1]*AVANT for c in 'GD'}
MAIN = {'G': (unit(V(.02, .97, -.22)), unit(V(-.10, .22, .97))), 'D': (unit(V(-.04, .42, -.90)), unit(V(.30, .86, .40)))}   # doigts, paume
HA = {'G': V(.088, -.030, .845), 'D': V(-.088, -.026, .845)}; CH = {'G': V(.112, -.015, .078), 'D': V(-.118, .20, .0175)}
GE = {c: genou(HA[c], CH[c]) for c in 'GD'}
PIED = {'G': (unit(V(.20, -.98, 0)), Z), 'D': (unit(V(.14, .93, -.36)), None)}
PIED['D'] = (PIED['D'][0], unit(V(0, 0, -1)-PIED['D'][0]*(V(0, 0, -1)@PIED['D'][0])))   # dos du pied vers le sol


def repere_main(c):
    D, N = MAIN[c]; N = unit(N-D*(N@D)); return D, N, np.cross(N, D) if c == 'G' else np.cross(D, N)


def doigts(c):
    """Quatre doigts puis le pouce, quatre points chacun ; courbure inegale."""
    D, N, T = repere_main(c); P0 = PO[c]; R = []; mou = (.16, .24, .34, .30) if c == 'G' else (.34, .22, .42, .52)
    for i, (l, b, L) in enumerate(((.028, .092, .078), (.009, .097, .087), (-.011, .093, .081), (-.029, .083, .064))):
        p = P0+D*b+T*l; d = unit(D+T*l*4.5+N*mou[i]*.5); P = [p]
        for x in (.46, .30, .24): P.append(P[-1]+d*L*x); d = unit(d+N*mou[i]*1.5)
        R.append(P)
    p = P0+D*.022+T*.026; d = unit(D*.60+T*.75+N*.22); P = [p]
    for x in (.040, .032, .024): P.append(P[-1]+d*x); d = unit(d+D*.40+N*.10)
    return R+[P]


def os_repos():
    """nom -> (parent, tete, bout)"""
    B = dict(racine=(None, V(0, 0, 0), V(0, 0, .2)), bassin=('racine', BAS, S1), rein=('bassin', S1, CASSE), dos=('rein', CASSE, DORS), cage=('dos', DORS, C7), cou=('cage', C7, C4), nuque=('cou', C4, ATLAS),
             tete=('nuque', ATLAS, ATLAS+TV*.17), machoire=('tete', tete_(*CHARNIERE), tete_(0, .07, -.13)))
    for c, s in COTES:
        B['clavicule'+c] = ('cage', C7-penche(66)*.03+V(s*.03, 0, 0), EP[c]); B['bras'+c] = ('clavicule'+c, EP[c], CO[c]); B['avant'+c] = ('bras'+c, CO[c], PO[c]); D, *_ = repere_main(c); B['main'+c] = ('avant'+c, PO[c], PO[c]+D*.085)
        for i, P in enumerate(doigts(c)): B[f'd{i}a{c}'] = ('main'+c, P[0], P[1]); B[f'd{i}b{c}'] = (f'd{i}a{c}', P[1], P[3])
        D, U = PIED[c]; B['cuisse'+c] = ('bassin', HA[c], GE[c]); B['jambe'+c] = ('cuisse'+c, GE[c], CH[c]); B['pied'+c] = ('jambe'+c, CH[c], CH[c]+D*.125-U*.058); B['orteils'+c] = ('pied'+c, CH[c]+D*.125-U*.058, CH[c]+D*.19-U*.062)
    return B


B = os_repos(); ORDRE = list(B)


# --- volumes
def tranche(s):
    """Section du thorax a la fraction s : axe, direction, devant, demi-largeur, demi-profondeur."""
    k = np.clip(s, 0, 1)*40; p = np.array([np.interp(k, range(41), AXE[:, i]) for i in range(3)]); u = penche(np.interp(k, range(41), INC)); f = -np.cross(X, u)*-1
    f = f if f[2] > 0 else -f; T = (0, .18, .4, .62, .82, 1.); return p, u, f, np.interp(s, T, (.080, .108, .128, .130, .112, .060)), np.interp(s, T, (.052, .072, .088, .088, .070, .040))


def cote_(i, a, s):
    """Point de la cote i (0 en bas) a l'angle a, du rachis (0) au sternum (pi)."""
    t = .20+.082*i; p, u, f, w, d = tranche(t); return p+X*s*(w-.009)*np.sin(a)+f*(d*(1-np.cos(a))-.036)-u*(.030*(1-np.cos(a))+.012*np.sin(a))


PLAIES = [(CASSE+V(0, .060, .012), .060, .010), (CASSE+V(.05, .075, .045), .040, .006), (tranche(.42)[0]-tranche(.42)[2]*.05, .045, .006), (tranche(.80)[0]-tranche(.8)[2]*.045+X*.02, .040, .005), (tranche(.62)[0]-tranche(.62)[2]*.04-X*.085, .038, .005),
          (CO['G']+V(0, -.030, -.005), .040, .007), (CO['D']+V(0, -.030, .0), .046, .008), (C7+V(.035, .02, .035), .034, .005), (tete_(.045, .045, .075), .034, .004), (tete_(-.050, .058, -.052), .022, .004),
          (CH['D']+V(.01, -.030, .035), .042, .007), (GE['D']*.45+CH['D']*.55+V(-.02, -.02, 0), .036, .004), (GE['G']*.6+CH['G']*.4+V(.03, -.02, 0), .040, .004), (PO['G']*.55+CO['G']*.45+V(.01, 0, .02), .032, .004), (PO['D']*.7+CO['D']*.3, .030, .004), (CH['G']+PIED['G'][0]*.10-V(0, 0, .02), .028, .003)]


def volumes():
    """Liste (partie, os, primitive)."""
    L = []; ici = ['tronc']
    def c(o, a, b, ra, rb=None, k=.010): L.append((ici[0], o, ('c', np.asarray(a, float), np.asarray(b, float), ra, ra if rb is None else rb, k, 1)))
    def e(o, p, r, R=I3, k=.012, s=1): L.append((ici[0], o, ('e', np.asarray(p, float), V(*r), R, 0, k, s)))
    tronc(c, e)
    for c_, s in COTES: ici[0] = 'bras'+c_; bras(c, e, c_, s)
    for c_, s in COTES: ici[0] = 'jambe'+c_; jambe(c, e, c_, s)
    ici[0] = 'tete'; crane(c, e); return L


def tronc(c, e):
    e('bassin', BAS+V(0, 0, -.01), (.118, .070, .078), k=.03); e('bassin', BAS+V(0, -.022, -.070), (.052, .036, .040), k=.03)
    for s in (1, -1):
        P = [V(s*.035, .046, .925), V(s*.092, .026, .945), V(s*.120, -.022, .934), V(s*.104, -.066, .896)]; [c('bassin', P[i], P[i+1], .015, .014, .030) for i in range(3)]
        e('bassin', V(s*.060, .034, .845), (.046, .038, .070), k=.035); k = 'cuisse'+'GD'[s < 0]; H, G = HA['GD'[s < 0]], GE['GD'[s < 0]]; d = G-H
        e(k, H+V(s*.018, 0, 0), (.050, .054, .058), k=.03); c(k, H, G, .049, .031, .02); c(k, H+d*.1+V(0, -.020, 0), H+d*.80+V(0, -.010, 0), .034, .020, .028); c(k, H+d*.1+V(0, .022, 0), H+d*.88+V(0, .010, 0), .032, .016, .028); c(k, H+d*.05-X*s*.02, H+d*.7-X*s*.006, .030, .012, .028)
    # ventre tendu entre le bassin et les cotes, pli de la cassure derriere
    c('rein', S1+V(0, -.045, 0), CASSE+V(0, -.040, 0), .066, .058, .03); e('rein', V(0, -.056, .985), (.086, .030, .078), k=.03); e('rein', CASSE+V(0, -.030, .005), (.082, .050, .050), k=.03)
    for s in (1, -1): c('rein', S1+V(s*.024, .012, 0), CASSE+V(s*.026, .020, -.012), .017, .015, .012)
    for i in range(11):
        t = .04+.09*i; p, u, f, w, d = tranche(t); R = np.stack([X, f, u], 1); o = 'dos' if t < .48 else 'cage'; e(o, p+f*(d-.040), (w-.006, d-.004, .036), R, k=.022)
    for i in range(9):   # cotes en relief sous la peau
        for s in (1, -1):
            A = np.linspace(.15, 2.45-.12*max(2-i, 0), 9); P = [cote_(i, a, s) for a in A]; o = 'dos' if i < 3 else 'cage'
            for j in range(8): c(o, P[j], P[j+1], .0074+.0012*np.sin(i*3.1+j), .0074+.0012*np.sin(i*3.1+j+1), .013)
    p0, p1 = tranche(.38), tranche(.95); c('cage', p0[0]+p0[2]*(2*p0[4]-.040), p1[0]+p1[2]*(2*p1[4]-.030), .013, .012, .015)
    for i in range(12):  # epines des vertebres
        t = .05+.083*i; p, u, f, *_ = tranche(t); c('dos' if t < .48 else 'cage', p-f*.030, p-f*(.052+.010*np.exp(-t*5))-u*.006, .0095, .0060, .006)
        for s in (1, -1): c('dos' if t < .48 else 'cage', p-f*.030+X*s*.020, p-f*.030+X*s*.020+u*.030, .010, .010, .012)
    for c_, s in COTES:
        cl, E = 'clavicule'+c_, EP[c_]; p, u, f, *_ = tranche(.80); q = tranche(.42); r = tranche(.97)
        c(cl, r[0]+r[2]*.040+X*s*.014, E+f*.018-X*s*.020+u*.020, .0085, .0085, .010); c(cl, E-f*.010-X*s*.012, p-f*.036+X*s*.048, .0105, .0085, .010)   # clavicule, epine de l'omoplate
        c(cl, p-f*.034+X*s*.050, q[0]-q[2]*.036+X*s*.072, .0095, .0080, .012); c(cl, q[0]-q[2]*.036+X*s*.072, E-f*.014-X*s*.012, .0090, .010, .012); e(cl, (p[0:3]-f*.030+X*s*.085)-u*.030, (.036, .012, .048), np.stack([X, f, u], 1), k=.015)
        c(cl, r[0]-r[2]*.006, E+u*.006, .017, .022, .025); c(cl, E-X*s*.02, tranche(.55)[0]+tranche(.55)[2]*.07+X*s*.06, .020, .018, .025); e('bras'+c_, E, (.033, .034, .034), k=.02); c('bras'+c_, E, E+(CO[c_]-E)*.6, .026, .020, .015)
    # cou replie : gorge tendue par-dessus, peau plissee dessous
    c('cou', C7-penche(66)*.02, C4, .036, .033, .015); c('nuque', C4, ATLAS, .033, .034, .015); n0 = tranche(.96); G0 = n0[0]+n0[2]*.045; M0 = tete_(0, .020, -.082)
    m = (G0+M0)/2+V(0, 0, .010); c('cou', G0, m, .016, .015, .012); c('nuque', m, M0, .015, .018, .012)
    for k in range(5): q = G0+(M0-G0)*(.15+.17*k)+V(0, 0, .010*np.sin(np.pi*(.15+.17*k))+.006); c('cou' if k < 2 else 'nuque', q-X*.010, q+X*.010, .0085, .0085, .005)
    for s in (1, -1): a, b = n0[0]+n0[2]*.040+X*s*.016, tete_(-s*.056, -.012, -.050); m = (a+b)/2+V(s*.012, 0, .016); c('cou', a, m, .0090, .0085, .008); c('nuque', m, b, .0085, .010, .008); b2 = tete_(-s*.038, -.055, -.050); c('cou', n0[0]+X*s*.06-n0[2]*.01, C4+X*s*.030, .012, .010, .010); c('nuque', C4+X*s*.030, b2, .010, .012, .010)


def bras(c, e, c_, s):
    E, C, P = EP[c_], CO[c_], PO[c_]; b, a = 'bras'+c_, 'avant'+c_; d, f = C-E, P-C; n = unit(np.cross(d, f)); av = unit(-unit(f)+unit(d)*(unit(f)@unit(d)))   # av : cote ouvert du coude, vers l'avant
    c(b, E+d*.25, C, .0165, .0150, .012); c(b, E+d*.12+av*.010, E+d*.80+av*.004, .0195, .0080, .022); c(b, E+d*.12-av*.012, E+d*.88-av*.004, .0170, .0070, .022)
    e(b, C+n*.018, (.0145, .0135, .0140), k=.008); e(b, C-n*.018, (.0145, .0135, .0140), k=.008); c(b, E+d*.80, C+unit(d)*.016+av*.010, .0125, .0165, .010)      # condyles qui poussent la peau vers l'avant
    c(a, C-av*.010, P, .0155, .0120, .010); w = [(C+n*.013*(1-.2*t)+f*t, .0125-.004*t+.004*np.sin(np.pi*min(t*1.6, 1))) for t in np.linspace(0, 1, 5)]; z = [(C-n*.013*(1-.2*t)+f*t, .0115-.0035*t+.003*np.sin(np.pi*min(t*1.6, 1))) for t in np.linspace(0, 1, 5)]
    for q in (w, z): [c(a, q[i][0], q[i+1][0], q[i][1], q[i+1][1], .006) for i in range(4)]
    c(a, C-av*.018, C-av*.026+f*.10, .0110, .0085, .008)
    D, N, T = repere_main(c_); h = 'main'+c_; e(a, P-T*.017+N*-.006, (.0085,)*3, k=.006); c(h, P, P+D*.024, .0165, .0175, .010)
    for i, F in enumerate(doigts(c_)):
        r = (.0082, .0086, .0082, .0072, .0094)[i]
        if i < 4:
            c(h, P+D*.018+T*((F[0]-P)@T*.55), F[0], .0115, .0095, .008); c(h, P+D*.02+T*((F[0]-P)@T*.5)-N*.007, F[0]-N*.006, .0035, .0040, .003)
        else: c(h, P+D*.012+T*.010, F[0], .0145, .0125, .010); c(h, F[0], F[1], .0115, .0095, .010)
        e(f'd{i}a{c_}', F[0]-N*.002, (r*1.20,)*3, k=.004)
        for j in range(3):
            o = f'd{i}{"abb"[j]}{c_}'; c(o, F[j], F[j+1], r*(.98-.09*j), r*(.88-.10*j), .003)
            if j: e(o, F[j]-N*.001, (r*(1.12-.08*j),)*3, k=.003)
        t = unit(F[3]-F[2]); c(f'd{i}b{c_}', F[3]-t*.006-N*r*.45, F[3]+t*.010-N*r*.25, r*.50, .0022, .002)
    c(h, P+D*.030-T*.022+N*.006, P+D*.078-T*.026+N*.006, .0125, .0095, .010)


def jambe(c, e, c_, s):
    H, K, A = HA[c_], GE[c_], CH[c_]; j, p = 'jambe'+c_, 'pied'+c_; f = A-K; d = K-H; dev = unit(V(0, -1, 0)-unit(f)*(V(0, -1, 0)@unit(f)))
    c('cuisse'+c_, H+d*.75, K, .0325, .0300, .030); e('cuisse'+c_, K+V(0, .004, .014), (.0335, .0310, .040), k=.030); e(j, K+dev*.022+V(0, 0, -.002), (.0190, .0140, .0240), k=.014)
    e(j, K+f*.045+X*.013, (.0200, .0240, .0270), k=.026); e(j, K+f*.045-X*.013, (.0190, .0240, .0260), k=.026); c(j, K-f*.02, K+f*.30, .0295, .0220, .034); c(j, K+dev*.018, K+f*.15+dev*.014, .0130, .0090, .012); c(j, K, A, .026, .0185, .012); c(j, K+f*.10+dev*.016, A-f*.08+dev*.006, .0130, .0100, .008); c(j, K+f*.12-dev*.016, K+f*.62-dev*.008, .0250, .0110, .022); c(j, K+f*.12-dev*.012+X*.012, K+f*.55-dev*.004+X*.004, .0185, .0080, .022); c(j, K+f*.6-dev*.012, A-dev*.020, .0085, .0080, .008)
    D, U = PIED[c_]; T = np.cross(D, U)*(1 if s < 0 else -1)*-1; T = T if T[0]*s < 0 or c_ == 'D' else -T   # T : cote du gros orteil
    if c_ == 'D': T = np.cross(U, D)
    q = lambda x, y, z: A+D*x+T*y+U*z
    e(j, q(-.002, .024, .004), (.0125, .0115, .0145), k=.006); e(j, q(-.006, -.025, -.004), (.0125, .0115, .0150), k=.006); e(p, q(-.036, 0, -.048), (.030, .024, .026), np.stack([D, T, U], 1), k=.014); c(p, q(-.022, 0, -.018), q(-.040, 0, -.040), .018, .018, .012)
    for i, (y0, y1, x1, r0, r1) in enumerate(((.010, .028, .132, .0190, .0150), (.004, .011, .138, .0165, .0115), (-.004, -.005, .132, .0155, .0110), (-.010, -.020, .122, .0145, .0105), (-.014, -.033, .110, .0135, .0110))):
        c(p, q(.012, y0, -.014), q(x1, y1, -.060), r0, r1, .010); c(p, q(.02, y0, .002), q(x1-.010, y1, -.048), .0036, .0032, .003)   # tendons
        l, r = ((.046, .0112), (.040, .0082), (.034, .0077), (.028, .0072), (.024, .0068))[i]; o = 'orteils'+c_; a0, a1, a2 = q(x1, y1, -.060), q(x1+l*.55, y1*1.07, -.058), q(x1+l, y1*1.10, -.0655); c(o, a0, a1, r*1.02, r*.95, .004); c(o, a1, a2, r*.98, r*.90, .003); e(o, a1, (r*1.12,)*3, k=.003); c(o, a2+U*r*.5, a2+U*r*.35+D*.006, r*.55, r*.30, .002)
    c(p, q(-.030, -.006, -.060), q(.105, -.026, -.064), .0145, .0120, .012)


def ouvert(p, a=OUVRE):
    """Point de la machoire fermee -> ouverte, repere de la tete."""
    q = V(*p)-CHARNIERE; t = -a*DG; return tuple(CHARNIERE+V(q[0], q[1]*np.cos(t)-q[2]*np.sin(t), q[1]*np.sin(t)+q[2]*np.cos(t)))


MACH = [ouvert(p) for p in ((.054, .004, -.040), (.047, .014, -.084), (.034, .054, -.104), (.014, .081, -.112), (0, .085, -.113))]


def crane(c, e):
    E = lambda o, p, r, k=.010, s=1: e(o, tete_(*p), r, TM, k, s); C = lambda o, a, b, ra, rb=None, k=.008: c(o, tete_(*a), tete_(*b), ra, rb, k); t = 'tete'
    E(t, (0, -.012, .038), (.071, .095, .083), .014); E(t, (0, .042, .032), (.056, .049, .048), .020); E(t, (0, .036, -.030), (.047, .044, .062), .026); E(t, (0, -.058, .000), (.050, .044, .046), .022)
    C(t, (-.036, .083, .023), (.036, .083, .021), .0090, k=.018); C(t, (0, .084, .014), (.001, .102, -.018), .0072, .0088, .014); E(t, (.001, .102, -.025), (.0125, .0090, .0075), .010)
    for s in (1, -1):
        C(t, (s*.036, .083, .021), (s*.060, .054, .016), .0090, .0075, .016); C(t, (s*.038, .080, -.017), (s*.060, .050, -.013), .0095, .0085, .008); C(t, (s*.059, .050, -.013), (s*.062, .006, -.006), .0085, .0060, .018); E(t, (s*.040, .046, -.030), (.022, .030, .026), .018); C(t, (s*.020, .084, -.026), (s*.038, .080, -.017), .0070, .0090, .008)
        E('tete-', (s*.082, .040, .034), (.017, .034, .028), .016, -1); E('tete-', (s*.030, .094, .000), (.0185, .0330, .0155), .008, -1); E('tete-', (s*.064, .052, -.054), (.019, .032, .027), .014, -1); E('tete-', (s*.0052, .111, -.0315), (.0034, .0080, .0045), .002, -1)
        oreille(e, s)
    for s in (1, -1): C(t, (s*.016, .083, .0075), (s*.044, .074, .0055), .0046, .0050, .004); C(t, (s*.018, .080, -.0105), (s*.042, .073, -.0115), .0036, .0040, .004)   # paupieres affaissees
    H = [(s*x, y, -.060) for s, x, y in ((-1, .034, .040), (-1, .030, .064), (-1, .017, .084), (1, 0, .089), (1, .017, .084), (1, .030, .064), (1, .034, .040))]
    for a, b in zip(H, H[1:]): C(t, a, b, .0080, .0080, .014); C(t, tuple(np.array(a)*[1.08, 1.04, .98]), tuple(np.array(b)*[1.08, 1.04, .98]), .0042, .0042, .005)
    E('tete-', (0, .056, -.080), (.0245, .0420, .0230), .006, -1); E('tete-', (0, .010, -.090), (.0200, .0300, .0240), .008, -1)
    m = 'machoire'
    for s in (1, -1):
        P = [(s*x, y, z) for x, y, z in MACH]; r = (.0085, .0105, .0088, .0092, .0105); [C(m, P[i], P[i+1], r[i], r[i+1], .007) for i in range(4)]
        C(t, (s*.058, .036, -.022), (s*.054, .022, -.050), .0080, .0065, .008); C(m, (s*.054, .022, -.050), P[1], .0070, .0090, .008)   # masseter
        for q, (y, r0) in enumerate(((.030, .0060), (.040, .0046), (.049, .0032 if s > 0 else 0), (.056, .0020 if s < 0 else 0))):   # joue fendue en lanieres
            if r0: a = V(s*(.042-.12*(y-.03)), y, -.054); b = V(*ouvert((s*(.043-.10*(y-.03)), y, -.098))); mi = (a+b)/2+V(-s*.004, -.004, 0); C(t, a, mi, r0, r0*.8, .008); C(m, mi, b, r0*.8, r0, .008)
        P2 = [np.array(p)*[1.05, 1.03, 1]+V(0, 0, .012) for p in P[2:]]; [C(m, tuple(P2[i]), tuple(P2[i+1]), .0048, .0050, .004) for i in range(2)]
    E(m, ouvert((0, .050, -.092)), (.0140, .0290, .0075), .005); C(m, ouvert((-.016, .036, -.102)), ouvert((.016, .036, -.102)), .012, .012, .012)


def oreille(e, s):
    """Pavillon en anneau, rabougri du cote droit."""
    A = np.linspace(-.6, 4.6, 9); g = 1. if s > 0 else .72; P = [tete_(s*(.068+.007*np.sin(a*.5)), -.012-.013*g*np.cos(a)*-1, -.008+.023*g*np.sin(a)) for a in A]
    for q in P: e('tete', q, (.0058, .0058, .0058), k=.009)
    e('tete', tete_(s*.066, -.010, -.008), (.0035, .012*g, .020*g), TM, .004)


def nus():
    """Os a nu : (os porteur, primitives). Epines sorties, extremites d'humerus, cote brisee."""
    R = []; q = lambda a, b, ra, rb, k=.004: ('c', np.asarray(a, float), np.asarray(b, float), ra, rb, k, 1)
    for i, (t, h, g) in enumerate(((-.02, .082, .3), (.065, .080, -.4), (.150, .070, .5), (.235, .063, -.2), (.32, .058, .3), (.49, .056, -.3), (.575, .057, .2))):
        p, u, f, *_ = tranche(max(t, 0)); p = p+u*min(t, 0)*LT; x = X*g*.018; R.append(('dos' if t < .48 else 'cage', [q(p-f*.034, p-f*h*.80-u*.010+x*.5, .0085, .0068), q(p-f*h*.80-u*.010+x*.5, p-f*h-u*.020+x, .0072, .0050), q(p-f*.040-X*.017, p-f*.040+X*.017, .0052, .0052)]))
    for c_ in 'GD':
        E, C, P = EP[c_], CO[c_], PO[c_]; d, f = unit(C-E), unit(P-C); n = unit(np.cross(d, f)); av = unit(-f+d*(f@d)); o = C+d*.020+av*.016
        R.append(('bras'+c_, [q(C-d*.045+av*.004, o-d*.006, .0095, .0115), q(o-n*.017, o+n*.017, .0118, .0128), q(o-n*.017, o-n*.017+av*.004, .0135, .0120)]))
    a, b, d_ = cote_(2, .75, -1), cote_(2, .42, -1), tranche(.36); R.append(('dos', [q(a, b, .0062, .0066), q(b, b-d_[2]*.034+X*.004, .0064, .0026)])); return R


def dents(rng):
    """(os, base, bout, demi-largeur), dents humaines dechaussees."""
    R = []
    for haut in (1, 0):
        for a in np.linspace(-78, 78, 14 if haut else 12):
            if rng.random() < .16: continue
            x, y = .0265*np.sin(a*DG), .046+.040*np.cos(a*DG); l = rng.uniform(.010, .0145); g = rng.normal(0, .0016, 2); b, p = (V(x, y, -.063), V(x+g[0], y+.002+g[1], -.066-l)) if haut else (V(*ouvert((x*.94, y-.006, -.101))), V(*ouvert((x*.94+g[0], y-.005+g[1], -.099+l))))
            R.append(('tete' if haut else 'machoire', tete_(*b), tete_(*p), .0036 if abs(a) < 45 else .0043))
    return R


# --- maillage
def distance(P, v):
    K, p, q, r, rb, *_ = P
    if K == 'c': d = q-p; t = np.clip((v-p)@d/(d@d+1e-12), 0, 1); return np.linalg.norm(v-p-t[:, None]*d, axis=1)-(r+(rb-r)*t)
    w = (v-p)@r/q; k0 = np.linalg.norm(w, axis=1); return k0*(k0-1)/np.maximum(np.linalg.norm(w/q, axis=1), 1e-6)


def poids(v, L, flou=.0095):
    """Quatre os au plus par sommet, selon la distance a leurs volumes."""
    best = {}
    for _, o, P in L:
        if not o.endswith('-'): best[o] = np.minimum(best.get(o, 9.), distance(P, v))
    N = list(best); D = np.stack([best[n] for n in N]); w = np.exp(-np.clip(D-D.min(0), 0, 1)/flou); w[w < np.sort(w, 0)[-4]] = 0; w[w < .02] = 0; return N, w/w.sum(0)


def maillage(P, h, marge=.03):
    import openvdb
    pts = np.concatenate([[p-(r if K == 'c' else q.max()), (q+rb if K == 'c' else p+q.max())] if K == 'e' else [np.minimum(p-r, q-rb), np.maximum(p+r, q+rb)] for K, p, q, r, rb, *_ in P if K == 'c' or _[1] > 0])
    D, lo = champ(P, h, pts.min(0)-marge, pts.max(0)+marge); g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = g.convertToQuads(0.); return v*h+lo, q.astype(np.int64)


def dehors(v, f): t = v[f]; return f if np.einsum('ij,ij->', t[:, 0]-v.mean(0), np.cross(t[:, 1]-v.mean(0), t[:, 2]-v.mean(0))) > 0 else f[:, ::-1]


def allege(v, q, n, bouge=None):
    """Quads -> n triangles au plus ; bouge(v, normales) deplace les sommets avant la reduction."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update()
    if bouge: a = np.zeros(len(v)*3); me.vertices.foreach_get('normal', a); me.vertices.foreach_set('co', bouge(v, a.reshape(-1, 3)).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, dehors(v, f)


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def ecorche(v):
    """Part de peau arrachee (limite a .5) et enfoncement en metres."""
    a, creux, bord = np.zeros(len(v)), np.zeros(len(v)), fbm(v, 26., 3, 14)*.55
    for p, r, h in PLAIES: m = np.clip(.5+(r*(1+bord)-np.linalg.norm(v-p, axis=1))/.018, 0, 1); a = np.maximum(a, m); creux = np.maximum(creux, h*lisse(.45, .85, m)-.35*h*np.exp(-((m-.34)/.13)**2))
    return a, -creux+a*np.abs(fbm(v, 70., 2, 5))*.0035


def relief(v, w, N):
    """Peau tendue, plis en travers, veines ; metres le long de la normale."""
    fin = np.isin(np.array(N)[w.argmax(0)], ['tete', 'machoire']+[x for x in N if x[0] == 'd' and x[1].isdigit()]); veine = 1-np.abs(fbm(v, 11., 3, 5))*9
    return np.where(fin, .45, 1.)*(bruit(v*[1.6, 1., .8], 130., 4)*.0010+fbm(v, 14., 3, 2)*.0030+bruit(v*[.5, .5, 1.6], 60., 9)*.0007+np.clip(veine, 0, 1)*.0016)


def lambeaux(v, n, w, a, rng, nombre):
    """Bandes de peau et de chair pendues aux bords des plaies : (sommets, triangles, poids, part interne)."""
    K = rng.permutation(np.where((a > .34) & (a < .56) & (n[:, 2] < .6))[0]); pris, R = [], []; nu, nv = 4, 4
    for i in K:
        if len(pris) >= nombre: break
        if pris and np.min(np.linalg.norm(v[pris]-v[i], axis=1)) < .013: continue
        pris.append(i); p, N = v[i], n[i]; d = unit(-Z+N*.35+rng.normal(0, .25, 3)); cot = unit(np.cross(d, N)); lg = rng.uniform(.014, .055); la = lg*rng.uniform(.30, .60)+.004; P = np.zeros((nv, nu, 3)); q = p-d*.005-N*.0005; tor = rng.normal(0, .7); U = np.linspace(-1, 1, nu); fin = 1-.45*U**2-.12*rng.random(nu)
        for j in range(nv):
            t = j/(nv-1); co = unit(cot*np.cos(tor*t)+N*np.sin(tor*t))
            for k in range(nu): x = k/(nu-1)-.5; P[j, k] = q+co*la*(1-.35*t**2)*x+N*(.006*np.sin(x*6+i)*t+.012*x*x*t)
            q = q+d*lg/(nv-1); d = unit(d-Z*.35+rng.normal(0, .10, 3))
        for k in range(nu):
            T = np.linspace(0, 1, nv); P[:, k] = np.stack([np.interp(T*fin[k], T, P[:, k, x].copy()) for x in range(3)], 1)
        ep = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); ep /= np.linalg.norm(ep, axis=2)[..., None]+1e-9; ep = ep if ep[0, 2]@N > 0 else -ep; m = .0019*np.minimum(1, 3*np.minimum(np.arange(nu), nu-1-np.arange(nu)))[None, :, None]+.0002
        A = np.concatenate([(P+ep*m).reshape(-1, 3), (P-ep*m).reshape(-1, 3)]); A[:, 2] = np.maximum(A[:, 2], .002); F = []; s = nu*nv
        for j in range(nv-1):
            for k in range(nu-1): b = j*nu+k; F += [(b, b+1, b+nu+1), (b, b+nu+1, b+nu), (b+s, b+nu+s+1, b+s+1), (b+s, b+nu+s, b+nu+s+1)]
        F = np.array(F); F = F if np.cross(A[F[0][1]]-A[F[0][0]], A[F[0][2]]-A[F[0][0]])@ep[0, 0] > 0 else F[:, ::-1]; R.append((A, F, w[i], np.r_[np.tile([.44, .26, .26, .44], nv), np.ones(s)]))
    return R


PARTIES_NUES = 5                                       # rang de la tete, puis os et dents : jamais sous l'etoffe
PARTIES = dict(tronc=(.0060, 8000), brasG=(.0030, 3400), brasD=(.0030, 3400), jambeG=(.0040, 2500), jambeD=(.0040, 2500), tete=(.0028, 6000))


def corps(d):
    """Peau, os a nu, dents et lambeaux ; ecrit corps.npz (couleur r os, g livide, b dedans, a chair)."""
    L = volumes(); rng = np.random.default_rng(4); vs, fs, W, cols, zone = [], [], [], [], []; n0 = 0; gorge = tete_(0, .045, -.088)
    def ajoute(v, f, w, col, z): nonlocal n0; vs.append(v); fs.append(np.asarray(f)+n0); W.extend(w); cols.append(np.broadcast_to(col, (len(v), 4))); zone.append(np.full(len(f), z)); n0 += len(v)
    def bouge(v, n): N, w = poids(v, L); return v+n*(relief(v, w, N)+ecorche(v)[1])[:, None]
    for z, (nom, (h, n)) in enumerate(PARTIES.items()):
        v, f = allege(*maillage([P for p, _, P in L if p == nom], h), n, bouge); N, w = poids(v, L); w = [{b: w[i, k] for i, b in enumerate(N) if w[i, k] > 0} for k in range(len(v))]; a = ecorche(v)[0]; nn = normales(v, f); col = np.zeros((len(v), 4)); col[:, 1] = 1; col[:, 3] = a
        g = (v-TO)@TM; dans = np.exp(-(((g-[0, .040, -.086])/[.025, .040, .024])**2).sum(1)*1.1)*1.35; creve = np.exp(-(((g-[-.030, .080, .001])/[.015, .022, .012])**2).sum(1))*1.5
        if nom == 'tete': col[:, 2] = np.clip(np.maximum(dans, creve), 0, 1)
        ajoute(v, f, w, col, z); print(nom, len(f))
        for A, F, w_, p in lambeaux(v, nn, w, a, rng, dict(tronc=20, tete=5).get(nom, 7)): ajoute(A, F, [w_]*len(A), np.c_[np.zeros(len(A)), np.ones(len(A)), np.zeros(len(A)), p], z)
    for o, P in nus(): v, f = allege(*maillage(P, .0022, .012), 180); v = v+normales(v, f)*(fbm(v, 60., 2, 3)*.0012)[:, None]; ajoute(v, f, [{o: 1.}]*len(v), V(1, 0, 0, 0), 9)
    v, f = allege(*maillage([('e', tete_(.030, .0645, .000), V(.0122, .0122, .0122), I3, 0, .001, 1)], .003, .01), 110); ajoute(v, f, [{'tete': 1.}]*len(v), V(1, 0, 0, 0), 9)   # oeil restant, laiteux
    for o, b, p, r in dents(rng):
        u = unit(p-b); x = unit(np.cross(u, TF)); y = np.cross(u, x); A = [b-u*.004+(p-b+u*.004)*t+r*e_*(np.cos(q)*x+np.sin(q)*y*.75) for t, e_ in ((0, .85), (.6, 1.), (1., .55)) for q in np.linspace(0, 2*np.pi, 6)[:-1]]
        F = [t for i in range(2) for j in range(5) for t in ((i*5+j, i*5+(j+1) % 5, (i+1)*5+(j+1) % 5), (i*5+j, (i+1)*5+(j+1) % 5, (i+1)*5+j))]+[(10, 11, 12), (10, 12, 13), (10, 13, 14)]; A = np.array(A); ajoute(A, dehors(A, np.array(F)), [{o: 1.}]*15, V(1, 0, 0, 0), 9)
    v, f = np.concatenate(vs), np.concatenate(fs); M = np.zeros((len(v), len(ORDRE)))
    for i, w in enumerate(W):
        for o, x in w.items(): M[i, ORDRE.index(o)] = x
    for c in 'GD':
        for o in ('pied', 'orteils', 'jambe'): print(o, c, 'bas', v[M[:, ORDRE.index(o+c)] > .6, 2].min().round(4))
    print('haut', v[:, 2].max().round(3), 'triangles', len(f)); np.savez(d+'/corps.npz', v=v, f=f, W=M, c=np.concatenate(cols), zone=np.concatenate(zone))
    # doublure grossiere pour le tissu
    cv, cf = allege(*maillage([P for _, o, P in L if not (o[0] == 'd' and o[1].isdigit())], .011), 3600); N, w = poids(cv, L, .02); M = np.zeros((len(cv), len(ORDRE)))
    for i, o in enumerate(N): M[:, ORDRE.index(o)] = w[i]
    np.savez(d+'/collision.npz', v=cv, f=cf, W=M)


# --- mouvement
VITESSE, CYCLE, FOULEE = .25, 78, .25*78/IPS                 # m/s, images, metres par cycle
G_AV, APPUI_G, D_AV, APPUI_D = -.24, .68, -.005, (.60, 1.02)  # position avant du pied et part du cycle en appui
sn, cs = lambda f, d=0.: np.sin(2*np.pi*(f-d)), lambda f, d=0.: np.cos(2*np.pi*(f-d))


def courbe(t, cles):
    """Cles (instant, valeur) en Hermite monotone."""
    K = np.array(cles, float); x, y = K.T; s = np.diff(y)/np.diff(x); m = np.r_[0, np.where(s[:-1]*s[1:] > 0, 2*s[:-1]*s[1:]/(s[:-1]+s[1:]+1e-12), 0), 0]; i = int(np.clip(np.searchsorted(x, t)-1, 0, len(x)-2)); h = x[i+1]-x[i]; u = np.clip((t-x[i])/h, 0, 1)
    return y[i]*(1+2*u)*(1-u)**2+h*m[i]*u*(1-u)**2+y[i+1]*u*u*(3-2*u)+h*m[i+1]*u*u*(u-1)


def hermite(u, a, b, ma, mb): return a*(1+2*u)*(1-u)**2+ma*u*(1-u)**2+b*u*u*(3-2*u)+mb*u*u*(u-1)
def tourne(e): return rot(Z, e[2]*DG)@rot(Y, e[1]*DG)@rot(X, e[0]*DG)


def pieds(f):
    """Pieds dans le repere de la racine a l'instant f du cycle : (cheville, tangage, lacet, roulis)."""
    f = f % 1
    if f < APPUI_G: G = (V(CH['G'][0], G_AV+FOULEE*f, CH['G'][2]), 0., 0., 0.)
    else:
        L = 1-APPUI_G; u = (f-APPUI_G)/L; m = FOULEE*L; t = 21*np.sin(np.pi*u)*(1-.75*u); G = (V(CH['G'][0]+.022*np.sin(np.pi*u), hermite(u, G_AV+FOULEE*APPUI_G, G_AV, m, m), CH['G'][2]+.030*np.sin(np.pi*u)**1.3+.150*np.sin(t*DG)), t, -5*np.sin(np.pi*u), 0.)
    a, b = APPUI_D; fd = f if f >= a else f+1
    if fd <= b: D = (V(CH['D'][0], D_AV+FOULEE*(fd-a), CH['D'][2]), 0., 0., 0.)
    else: L = a+1-b; u = (fd-b)/L; m = FOULEE*L; w = u+.035*np.sin(4*np.pi*u)*np.sin(np.pi*u)**2; D = (V(CH['D'][0]-.034*np.sin(np.pi*u), hermite(w, D_AV+FOULEE*(b-a), D_AV, m, m), CH['D'][2]+.003*np.sin(np.pi*u)), 0., 9*np.sin(np.pi*u)*np.cos(np.pi*u*.8), 0.)
    return G, D


def corps_marche(f):
    """Angles (degres) et decalages du corps a l'instant f du cycle, pieds non compris."""
    q = dict(b=V(.030*cs(f, .32), .018*sn(f, .10), -.026+.022*cs(f, .32)-.005*cs(2*f, .06)), bassin=(3*sn(f, .55), -4*cs(f, .32), -7*cs(f)), rein=(2*sn(f, .62), 3*cs(f, .36), 4*cs(f, .03)), dos=(3*sn(f, .70), 3*cs(f, .40), 4*cs(f, .06)), cage=(2.2*sn(2*f, .10), 2*cs(f, .46), 2*cs(f, .10)))
    q.update(cou=(2*sn(2*f, .18), 3*sn(f, .56), 0), nuque=(3*sn(2*f, .24), 4*sn(f, .60), 2*sn(f, .5)), tete=(4*sn(2*f, .30), 6*sn(f, .66), 7*sn(f, .55)), machoire=(3*sn(2*f, .22), 0, 0))
    q.update(clavG=(2*sn(f, .2), 0, 3*sn(f, .2)), brasG=(5*sn(f, .30), 2*sn(f), 6*sn(f, .22)), avantG=(5*sn(f, .42), 0, 9*sn(f, .36)), mainG=(8*sn(f, .55), 0, 7*sn(f, .45)), dG=6+7*sn(f, .5))
    q.update(clavD=(1.5*sn(2*f, .1), 2*sn(f, .3), 0), brasD=(9*sn(f, .48), 5*sn(f, .55), 0), avantD=(8*sn(f, .56), 0, 5*sn(f, .5)), mainD=(11*sn(f, .64), 0, 5*sn(f, .6)), dD=4*sn(f, .7)); return q


def elan(t, D, court=.42):
    """Instant du cycle pendant un temps fixe : garde la vitesse de la marche au depart et a l'arrivee."""
    a, b = max(1-t/court, 0), max(1-(D-t)/court, 0); r = court*IPS/CYCLE; return r*((1-a**3)/3*(1 if t < D/2 else 0))*np.clip(1-(t-court)/1.2, 0, 1)**2-r*((1-b**3)/3*(1 if t >= D/2 else 0))*np.clip(1-(D-t-court)/1.2, 0, 1)**2


def ajoute(q, **k):
    for n, d in k.items(): q[n] = q[n]+d if np.isscalar(q[n]) else np.asarray(q[n], float)+d
    return q


def marche(i): f = i/CYCLE; q = corps_marche(f % 1); q['pieds'] = pieds(f); return q


DUREE_A, DUREE_T = 306, 102


def arret(i):
    """Il s'arrete, la tete cherche d'un cote, puis de l'autre, se fige, repart."""
    t, D = i/IPS, DUREE_A/IPS; e = elan(t, D); q = corps_marche(e % 1); q['pieds'] = pieds(0.); k = lambda *c: courbe(t, c); vit = lambda a: a*np.sin(np.pi*min(t/1.2, 1))**2 if t < 1.2 else 0
    lac = k((0, 0), (1.3, 0), (2.5, 30), (2.66, 37), (3.7, 36), (4.2, 33), (5.5, -26), (5.7, -40), (7.5, -41), (7.75, -36), (9.2, 0), (D, 0)); inc = k((0, 0), (2.5, 0), (3.0, 13), (4.1, 12), (5.6, -8), (6.05, -20), (7.5, -20), (9.2, 0), (D, 0)); leve = k((0, 0), (5.8, 0), (6.12, -13), (7.5, -13), (9.0, 0), (D, 0)); m = k((0, 0), (1.2, 0), (2.4, -13), (6.0, -15), (6.35, 9), (7.4, 11), (8.8, 0), (D, 0))
    vie = min(t/1.5, 1)*min((D-t)/1.5, 1); tr = lambda s, a: a*vie*float(fbm(np.array([[t*1.7+s, s*3.1, 0.]]), 1., 2, 3)[0]); main = k((0, 0), (1.5, 0), (3.2, -14), (5.9, -10), (6.2, -20), (7.5, -20), (9.2, 0), (D, 0)); ouv = k((0, 0), (5.9, 0), (6.15, -9), (7.5, -9), (8.6, 0), (D, 0))
    ajoute(q, b=V(vie*.010*np.sin(t*.9)+tr(1, .01), -FOULEE*e, k((0, 0), (1.0, -.010), (6, -.012), (9, -.004), (D, 0))), dos=(tr(2, 3), .10*inc, .10*lac), cage=(tr(3, 3)+.3*leve, .15*inc, .16*lac), cou=(.2*leve, .15*inc, .12*lac), nuque=(.3*leve, .30*inc, .25*lac), tete=(.5*leve+tr(4, 5), .50*inc, .55*lac), machoire=(m+tr(5, 4), 0, 0), brasG=(.5*main, 0, .20*lac), avantG=(main+tr(6, 5), 0, .22*lac), mainG=(.5*main+tr(7, 9), 0, tr(8, 8)), dG=ouv+tr(9, 8), brasD=(vit(5), 0, 0), avantD=(tr(10, 5)+vit(6), 0, 0), mainD=(tr(11, 6)+vit(8), 0, 0)); return q


PAS_G, PAS_D = ((.05, .25), (.37, .57), (.69, .89)), ((.23, .41), (.55, .73), (.83, .995))


def demi_tour(i):
    """Demi-tour vers sa gauche : trois pas de 60 degres du pied valide, le pied casse racle derriere."""
    u = i/DUREE_T; t, D = i/IPS, DUREE_T/IPS; e = elan(t, D, .3); q = corps_marche(e % 1); th = courbe(u, ((0, 0), (.08, 5), (.33, 62), (.42, 72), (.65, 124), (.74, 134), (.94, 176), (1, 180))); P0 = pieds(0.); R = []
    for (a, *_), F, leve in zip(P0, (PAS_G, PAS_D), (1, 0)):
        w = [np.clip((u-x)/(y-x), 0, 1) for x, y in F]; an = 60*sum(lisse(0, 1, x) for x in w); h = sum(np.sin(np.pi*x) for x in w); r = (1+(.06 if leve else -.05)*h); p = rot(Z, (an-th)*DG)@(a*[r, r, 1]); ta = 14*h*leve; R.append((p+V(0, 0, leve*(.028*h+.150*np.sin(ta*DG))), ta, an-th, 0.))
    q['pieds'] = R; q['th'] = th; g, d = (sum(np.sin(np.pi*np.clip((u-x)/(y-x), 0, 1)) for x, y in F) for F in (PAS_G, PAS_D)); vt = (courbe(min(u+.03, 1), ((0, 0), (.33, 62), (.65, 124), (1, 180)))-courbe(max(u-.03, 0), ((0, 0), (.33, 62), (.65, 124), (1, 180))))/11.*np.sin(np.pi*u)**.6
    ajoute(q, b=V(-.030*g+.022*d, 0, -.030*np.sin(np.pi*u)**.5-.012*g), bassin=(0, 3*g-3*d, 0), dos=(2*g, -3*g+3*d, 3*vt), cage=(0, -2*g, 3*vt), nuque=(0, 0, -5*vt), tete=(3*g-2*d, 4*d-4*g, -9*vt), machoire=(5*g, 0, 0), brasG=(0, -4*vt, -4*vt), avantG=(0, 0, -7*vt), brasD=(5*g-4*d, -7*vt, 0), avantD=(6*d, 0, -7*vt), mainD=(0, 0, -8*vt)); return q


CLIPS = (('Marche', CYCLE, marche), ('Arret', DUREE_A, arret), ('Tourne', DUREE_T, demi_tour))


def repere_(d, pole): d = unit(d); n = unit(pole-(pole@d)*d); return np.stack([d, n, np.cross(d, n)], 1)


def resout(q, droit=0.):
    """Repere de chaque os (rotation depuis le repos, position de sa tete). droit = 1 redresse l'echine, pour la coupe de la chemise."""
    R, T = {'racine': rot(Z, q.get('th', 0)*DG)}, {'racine': np.asarray(q.get('p', V(0, 0, 0)), float)}; Rr = R['racine']; pied = dict(zip('GD', q['pieds']))
    redresse = dict(rein=2, dos=52*droit, cage=10*droit, cou=20*droit, nuque=45*droit, tete=30*droit)
    for n in ORDRE[1:]:
        if n[:-1] in ('cuisse', 'jambe', 'pied', 'orteils'): continue
        p = B[n][0]; T[n] = T[p]+R[p]@(B[n][1]-B[p][1]); base = R[p]
        if n == 'bassin': T[n] = T[n]+Rr@q['b']
        if n[0] == 'd' and n[1].isdigit(): D, N, T_ = repere_main(n[-1]); R[n] = base@rot(np.cross(D, N), q['d'+n[-1]]*(1.5 if n[2] == 'b' else 1.)*DG*(.4 if n[1] == '4' else 1)); continue
        k = n.replace('clavicule', 'clav'); a = q.get(k, (0, 0, 0)); R[n] = (Rr if k[:4] == 'bras' and droit else base)@tourne(np.asarray(a, float)+[redresse.get(n, 0)*(droit > 0), 0, 0])
    for c in 'GD':
        a, ta, la, ro = pied[c]; a = T['racine']+Rr@a; h = T['bassin']+R['bassin']@(HA[c]-BAS); P0 = V(0, -1, .1); P1 = Rr@rot(Z, .5*la*DG)@P0; k = genou(h, a, P1); T['cuisse'+c], T['jambe'+c], T['pied'+c] = h, k, a
        R['cuisse'+c] = repere_(k-h, P1)@repere_(GE[c]-HA[c], P0).T; R['jambe'+c] = repere_(a-k, P1)@repere_(CH[c]-GE[c], P0).T; F = Rr@rot(Z, la*DG)@rot(X, ta*DG); R['pied'+c] = F; o = 'orteils'+c; T[o] = a+F@(B[o][1]-CH[c]); R[o] = F@rot(X, -.8*ta*DG)
    return R, T


def matrices(R, T): return np.array([np.c_[R[n], T[n]-R[n]@B[n][1]] for n in ORDRE])
def peau(v, W, M): return np.einsum('vb,bij,vj->vi', W, M, np.c_[v, np.ones(len(v))], optimize=True)


def glisse(d):
    """Glissement des pieds en appui, enfoncement et raccords, mesures sur le maillage."""
    D = np.load(d+'/corps.npz'); v, W = D['v'], D['W']
    for nom, n, f in CLIPS:
        Q = [f(i) for i in range(n+1)]; M = [matrices(*resout(q)) for q in Q]; pas = 0 if nom != 'Marche' else VITESSE/IPS
        for c in 'GD':
            k = np.where(W[:, ORDRE.index('pied'+c)]+W[:, ORDRE.index('orteils'+c)] > .98)[0]; P = np.array([peau(v[k], W[k], m) for m in M]); P[:, :, 1] -= pas*np.arange(n+1)[:, None]; bas = P[..., 2].min(1); dp = np.linalg.norm(np.diff(P, axis=0)[..., :2], axis=2).mean(1)
            if nom == 'Marche': ph = (np.arange(n)+.5)/n; ap = ph < APPUI_G-.01 if c == 'G' else (ph > APPUI_D[0]+.01) | (ph < .01)
            elif nom == 'Arret': ap = np.ones(n, bool)
            else: ph = (np.arange(n)+.5)/n; F = PAS_G if c == 'G' else PAS_D; ap = ~np.any([(ph > x-.01) & (ph < y+.01) for x, y in F], 0)
            print(f'{nom} {c} : glissement max {dp[ap].max()*1000:.2f} mm/image en appui, total {dp[ap].sum()*1000:.1f} mm ; bas {bas.min()*1000:.0f} a {bas.max()*1000:.0f} mm')
        M0 = matrices(*resout(marche(0))); fin = M[-1]; dem = np.eye(3); dem = rot(Z, np.pi) if nom == 'Tourne' else dem; fin = np.einsum('ij,bjk->bik', dem.T, fin); print(f'{nom} raccord : debut {np.abs(M[0]-M0).max():.2e}, fin {np.abs(fin-M0).max():.2e}')
        s = np.array([peau(v[::60], W[::60], m) for m in M]); a = np.linalg.norm(np.diff(s, axis=0), axis=2).max(1)*IPS; print(nom, 'vitesse max', a.max().round(2), 'm/s image', int(a.argmax()), 'haut', s[..., 2].max().round(2))


# --- chemise : coupe debout, chute simulee, puis os d'etoffe ajustes aux trajectoires
MAILLE, N_ETOFFE, PRE, ARRET_COL = .0232, 40, 100, .092


def vide(): q = marche(0); q.update({k: (0, 0, 0) for k in list(q) if k not in ('b', 'pieds', 'dG', 'dD')}); q['b'] = V(0, 0, 0); q['pieds'] = [(CH[c], 0., 0., 0.) for c in 'GD']; return q


def mele(a, b, t):
    """Pose intermediaire entre deux reglages."""
    q = {k: np.asarray(a[k], float)*(1-t)+np.asarray(b[k], float)*t for k in a if k != 'pieds'}; q['pieds'] = [(np.asarray(x[0])*(1-t)+np.asarray(y[0])*t, *[u*(1-t)+w*t for u, w in zip(x[1:], y[1:])]) for x, y in zip(a['pieds'], b['pieds'])]; return q


def decoupe(v, F, s, colle=.28):
    """Coupe des triangles le long de s = 0 ; les sommets proches de la coupe y sont colles."""
    v, s = v.copy(), s.copy(); E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); a, b = E.T; x = s[a]*s[b] < 0; a, b = a[x], b[x]; t = s[a]/(s[a]-s[b]); fait = np.zeros(len(v), bool); v0 = v.copy()
    for i, j, u in zip(np.r_[a, b], np.r_[b, a], np.r_[t, 1-t]):
        if u < colle and not fait[i]: v[i] = v0[i]+(v0[j]-v0[i])*u; s[i] = 0; fait[i] = True
    neufs, cle, R = [], {}, []
    def coin(i, j):
        k = (min(i, j), max(i, j))
        if k not in cle: u = s[i]/(s[i]-s[j]); cle[k] = len(v)+len(neufs); neufs.append(v[i]+(v[j]-v[i])*u)
        return cle[k]
    for f in F.tolist():
        q = []
        for i, j in zip(f, f[1:]+f[:1]):
            if s[i] >= 0: q.append(i)
            if s[i]*s[j] < 0: q.append(coin(i, j))
        if max(s[f]) > 0: R += [(q[0], q[k], q[k+1]) for k in range(1, len(q)-1)]
    return np.concatenate([v, np.array(neufs).reshape(-1, 3)]), np.array(R)


def coupe():
    """Chemise debout : tronc conique, manches courtes, col, ourlet et dechirure du dos. Quads."""
    import openvdb
    R, T = resout(vide(), 1.); ep = {c: T['bras'+c] for c in 'GD'}; co = {c: T['bras'+c]+R['bras'+c]@(CO[c]-EP[c]) for c in 'GD'}; c7 = T['cage']+R['cage']@(C7-DORS); zs = (ep['G'][2]+ep['D'][2])/2; cy = (T['dos'][1]+c7[1])/2-.055
    lo = V(-.54, -.44, .30); n = (int(1.08/MAILLE)+1, int(.88/MAILLE)+1, int((zs+.2-.30)/MAILLE)+1); g = np.stack(np.meshgrid(*[np.arange(k)*MAILLE for k in n], indexing='ij'), -1).reshape(-1, 3)+lo; x, y, z = g.T
    w = np.interp(z, (.45, .85, 1.05, 1.25, zs-.06, zs+.02), (.235, .190, .168, .172, .172, .150)); d = np.interp(z, (.45, .85, 1.05, 1.25, zs-.06, zs+.02), (.205, .150, .128, .125, .108, .070)); yc = np.interp(z, (.5, .95, 1.10, 1.3), (-.004, -.008, cy, cy))
    q = np.hypot(x/w, (y-yc)/d); D = (q-1)*np.minimum(w, d); h = z-(zs+.040-.22*np.maximum(np.abs(x)-.06, 0)); k = .03; f = lambda a, b, s: s*(np.log(np.exp(np.clip(a/s, -60, 60))+np.exp(np.clip(b/s, -60, 60)))); D = f(D, h, .010)
    for c in 'GD': a, b = ep[c], ep[c]+(co[c]-ep[c])*.80; u = b-a; t = np.clip((g-a)@u/(u@u), -.1, 1.15); m = np.linalg.norm(g-a-t[:, None]*u, axis=1)-(.047+.020*t); D = -f(-D, -m, .008)
    G = openvdb.FloatGrid(1.); G.copyFromArray(np.ascontiguousarray((D/MAILLE).reshape(n).astype(np.float32))); v, F = G.convertToQuads(0.); v = v*MAILLE+lo; F = F.astype(np.int64); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); X_, Y_, Z_ = v.T; nb = fbm(v, 7., 3, 11); nf = fbm(v, 24., 2, 12); H = lambda a, b: np.maximum(a, b)
    s = H(np.hypot(X_/1.15, Y_-c7[1]+.012)-ARRET_COL-.030*nb, zs-.055-Z_)                                                 # col ; s > 0 garde l'etoffe
    s = np.minimum(s, Z_-.425-.10*nb-.10*nf-.05*(np.abs(np.arctan2(X_, Y_)+1.9) < .22))                                   # ourlet arrache
    for s_, k_ in ((1, 'G'), (-1, 'D')): a, u = ep[k_], co[k_]-ep[k_]; t = (v-a)@u/(u@u); s = np.minimum(s, H(H(((.74 if s_ > 0 else .58)+.30*nb+.32*nf-t)*.285, .13-X_*s_), H(np.linalg.norm(v-a-t[:, None]*u, axis=1)-.092, np.interp(Z_, (.9, 1.3), (.185, .185))-X_*s_)))
    t = np.clip((Z_-.90)/(zs+.05-.90), 0, 1); larg = np.interp(t, (0, .12, .35, .7, 1.), (0, .045, .082, .070, .055)); s = np.minimum(s, H(H(np.abs(X_-.012-.03*fbm(np.c_[Z_*0, Z_*0, Z_], 5., 2, 3))-larg*(1+1.1*nb+1.1*nf), .90-Z_), np.interp(Z_, (.5, .95, 1.10, 1.3), (-.004, -.008, cy, cy))-Y_))
    for p, r_ in ((V(.16, -.10, .72), .030), (V(-.10, -.16, .86), .022), (V(-.19, .04, .64), .038), (V(.10, .15, .70), .026), (V(-.13, -.10, 1.18), .024), (V(.17, .02, 1.12), .022)): s = np.minimum(s, np.linalg.norm(v-p, axis=1)-r_*(1+1.4*nf))
    v, F = decoupe(v, F, s); garde = np.ones(len(F), bool)
    F = F[garde]; lien = np.arange(len(v))
    for _ in range(200):   # ne garde que le plus grand morceau
        m = lien[F].min(1); a = lien.copy(); np.minimum.at(a, F.ravel(), np.repeat(m, 3))
        if (a == lien).all(): break
        lien = a
    lab, cnt = np.unique(lien[F[:, 0]], return_counts=True); F = F[lien[F[:, 0]] == lab[cnt.argmax()]]; u, inv = np.unique(F, return_inverse=True); v, F = v[u], inv.reshape(-1, 3)
    a = v[F]; nn = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); F = F if np.einsum('ij,ij->', nn, a.mean(1)-V(0, cy, 1.)) > 0 else F[:, ::-1]
    return v, F, dict(zs=zs, cy=cy, c7=c7, ep=ep, co=co)


def armature(noms=(), centres=()):
    """Squelette Blender ; os d'etoffe rattaches a la racine."""
    sq = bpy.data.objects.new('Squelette', bpy.data.armatures.new('Squelette')); bpy.context.scene.collection.objects.link(sq); bpy.context.view_layer.objects.active = sq; bpy.ops.object.mode_set(mode='EDIT'); E = sq.data.edit_bones
    for n in ORDRE: b = E.new(n); b.head, b.tail = B[n][1], B[n][2]; b.parent = E[B[n][0]] if B[n][0] else None; b.use_connect = False
    for n, c in zip(noms, centres): b = E.new(n); b.head, b.tail = c, c+V(0, 0, -.08); b.parent = E['racine']
    bpy.ops.object.mode_set(mode='OBJECT'); return sq


def anime(sq, noms, M, images, tetes, parents):
    """Pose les cles : M (images, os, 3, 4) applique au repos."""
    act = bpy.data.actions.new('Clips'); sq.animation_data_create(); sq.animation_data.action = act; F = len(M); one = np.tile([0, 0, 0, 1.], (F, 1, 1)); W = {}
    for k, n in enumerate(noms): L0 = np.array(sq.data.bones[n].matrix_local); W[n] = (np.concatenate([M[:, k], one], 1)@L0, L0)
    for n in noms:
        P = parents.get(n); Q, L0 = W[n]; L = np.linalg.inv(L0)@Q if P is None else np.linalg.inv(np.linalg.inv(W[P][1])@L0)@np.linalg.inv(W[P][0])@Q
        q = np.array([Matrix(m[:3, :3].tolist()).to_quaternion()[:] for m in L]); s = np.cumprod(np.r_[1, np.where((q[1:]*q[:-1]).sum(1) < 0, -1, 1)]); q *= s[:, None]; sq.pose.bones[n].rotation_mode = 'QUATERNION'
        for chemin, A in ((f'pose.bones["{n}"].rotation_quaternion', q), (f'pose.bones["{n}"].location', L[:, :3, 3])):
            for i in range(A.shape[1]): fc = act.fcurve_ensure_for_datablock(sq, chemin, index=i, group_name=n); fc.keyframe_points.add(F); fc.keyframe_points.foreach_set('co', np.c_[images, A[:, i]].astype(np.float32).ravel()); fc.keyframe_points.foreach_set('interpolation', np.ones(F, np.int32)); fc.update()


def groupes(o, W, noms, sq):
    for k, n in enumerate(noms):
        g = o.vertex_groups.new(name=n); i = np.where(W[:, k] > 1e-4)[0]
        for x in np.unique(np.round(W[i, k], 4)): g.add(i[np.round(W[i, k], 4) == x].tolist(), float(x), 'REPLACE')
    o.parent = sq; m = o.modifiers.new('squelette', 'ARMATURE'); m.object = sq; return o


def deroule():
    """Poses du monde jouees par la simulation : redressement inverse, deux cycles, arret, demi-tour. Rend aussi le debut de chaque clip."""
    q0, m0 = vide(), marche(0); S = []; debut = {}
    for i in range(PRE): S.append((mele(q0, m0, float(lisse(12, 85, i))), 1-float(lisse(10, 80, i))))
    p = V(0, 0, 0); av = V(0, -VITESSE/IPS, 0)
    for nom, n, f, r_ in (('', CYCLE, marche, 1), ('Marche', CYCLE, marche, 1), ('Arret', DUREE_A, arret, 1), ('Tourne', DUREE_T, demi_tour, 1)):
        for _ in range(r_):
            if nom: debut[nom] = len(S)
            for i in range(n): q = f(i); q['p'] = p.copy(); S.append((q, 0.)); p = p+(av if f is marche else 0)
    q = demi_tour(DUREE_T); q['p'] = p.copy(); S.append((q, 0.)); return S, debut


def tissu(d, limite=0):
    """Simule la chemise et range ses trajectoires dans le repere de la racine."""
    from mathutils.kdtree import KDTree
    S = bpy.context.scene; v, F, rep = coupe(); C = np.load(d+'/collision.npz'); seq, debut = deroule(); seq = seq[:int(limite) or None]; RT = [resout(q, k) for q, k in seq]; M = np.array([matrices(*x) for x in RT]); cv = peau(C['v'], C['W'], M[0]); t = KDTree(len(cv)); [t.insert(p, i) for i, p in enumerate(cv)]; t.balance()
    W = np.zeros((len(v), len(ORDRE)))
    for i, p in enumerate(v):
        for _, k, e in t.find_n(p, 6): W[i] += C['W'][k]/(e+.01)
    W[:, [k for k, n in enumerate(ORDRE) if n[:4] in ('mach', 'tete', 'nuqu', 'cou')]] = 0; W[:, ORDRE.index('cage')] += 1e-6; W /= W.sum(1)[:, None]
    A = np.einsum('vb,bij->vij', W, M[0]); rest = np.array([np.linalg.solve(a[:, :3], p-a[:, 3]) for a, p in zip(A, v)])
    sq = armature(); anime(sq, ORDRE, M, np.arange(len(M))+1, None, {n: B[n][0] for n in ORDRE}); c = objet('corps', C['v'], C['f'], np.ones((len(C['v']), 3))); groupes(c, C['W'], ORDRE, sq); m = c.modifiers.new('c', 'COLLISION'); c.collision.thickness_outer = .010; c.collision.cloth_friction = 3
    o = objet('chemise', rest, F, np.ones((len(v), 3))); groupes(o, W, ORDRE, sq); zs = rep['zs']; x = np.abs(v[:, 0]); ep = np.clip((v[:, 2]-(zs-.030-.10*np.maximum(x-.08, 0)))/.03, 0, 1)*np.clip((.165-x)/.03, 0, 1); g = o.vertex_groups.new(name='pris'); [g.add([int(i)], float(ep[i]), 'REPLACE') for i in np.where(ep > .01)[0]]
    q = o.modifiers.new('drap', 'CLOTH'); s = q.settings; s.quality = 6; s.mass = .32; s.tension_stiffness = s.compression_stiffness = 40; s.shear_stiffness = 12; s.bending_stiffness = 1.8; s.air_damping = 2.2; s.tension_damping = s.compression_damping = 14; s.shear_damping = 10; s.bending_damping = 1.2; s.vertex_group_mass = 'pris'; s.pin_stiffness = 2.; k = q.collision_settings; k.distance_min = .005; k.collision_quality = 3; k.use_self_collision = True; k.self_distance_min = .004; k.self_friction = 3; q.point_cache.frame_end = len(M)
    print('chemise', len(v), 'sommets', len(F), 'triangles', len(M), 'images', debut); S.frame_end = len(M); P = np.zeros((len(M), len(v), 3), np.float32); t0 = time.time()
    for i in range(1, len(M)+1):
        S.frame_set(i); a = np.empty(len(v)*3, np.float32); o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get('co', a); w = a.reshape(-1, 3); R, T = RT[i-1]; P[i-1] = (w-T['racine'])@R['racine']
    print('simulation', round(time.time()-t0), 's'); np.savez(d+'/tissu.npz', plat=v, F=F, P=P, nom=list(debut), deb=list(debut.values()), zs=zs, cy=rep['cy'], M=M); print('etendue', P[-60:].min((0, 1)).round(2), P[-60:].max((0, 1)).round(2), 'arete max', (np.linalg.norm(P[-1][F[:, 0]]-P[-1][F[:, 1]], axis=1).max()).round(3))


# --- os d'etoffe
def simplexe(w):
    """Projection de chaque ligne sur les poids positifs de somme 1."""
    u = -np.sort(-w, 1); c = np.cumsum(u, 1)-1; k = np.arange(1, w.shape[1]+1); r = (u-c/k > 0).sum(1); return np.maximum(w-(c[np.arange(len(w)), r-1]/r)[:, None], 0)


def rigide(P, Q, m):
    """Mouvement rigide de moindre ecart de P (n, 3) vers Q (images, n, 3)."""
    m = m/m.sum(); p, q = m@P, np.einsum('n,fnj->fj', m, Q); H = np.einsum('n,ni,fnj->fij', m, P-p, Q-q[:, None]); U, _, Vt = np.linalg.svd(H); D = np.tile(np.eye(3), (len(Q), 1, 1)); D[:, 2, 2] = np.sign(np.linalg.det(np.einsum('fji,fkj->fik', Vt, U))); R = np.einsum('fji,fjk,flk->fil', Vt, D, U); return np.concatenate([R, (q-np.einsum('fij,j->fi', R, p))[..., None]], 2)


def ajuste(V0, Q, K, tours=9):
    """Decomposition en K os rigides et quatre poids par sommet. Rend (poids, matrices (images, K, 3, 4))."""
    T = Q[::4].transpose(1, 0, 2).reshape(len(V0), -1)/np.sqrt(len(Q[::4])); T = np.c_[T, V0*.6]; c = [int(np.argmax(V0[:, 2]))]
    while len(c) < K: c.append(int(np.argmax(np.min([((T-T[k])**2).sum(1) for k in c], 0))))
    C = T[c]
    for _ in range(25): a = np.argmin(((T[:, None]-C[None])**2).sum(-1), 1); C = np.array([T[a == k].mean(0) if (a == k).any() else C[k] for k in range(K)])
    M = np.stack([rigide(V0[a == k], Q[:, a == k], np.ones((a == k).sum())) for k in range(K)], 1); vh = np.c_[V0, np.ones(len(V0))]; W = None
    for t in range(tours):
        X_ = np.einsum('fkij,nj->nkfi', M, vh); X_ = X_.reshape(len(V0), K, -1); S_ = Q.transpose(1, 0, 2).reshape(len(V0), -1); e = ((X_-S_[:, None])**2).sum(-1); idx = np.argsort(e, 1)[:, :4]; G = np.take_along_axis(X_, idx[..., None], 1)-S_[:, None]; A = np.einsum('nif,njf->nij', G, G); L = np.trace(A, axis1=1, axis2=2)[:, None]; w = np.full((len(V0), 4), .25); y, tk = w, 1.
        for _ in range(160): n_ = simplexe(y-np.einsum('nij,nj->ni', A, y)/L); tn = (1+np.sqrt(1+4*tk*tk))/2; y = n_+(tk-1)/tn*(n_-w); w, tk = n_, tn
        W = np.zeros((len(V0), K)); np.put_along_axis(W, idx, w, 1); R = Q-np.einsum('nk,nkfi->fni', W, X_.reshape(len(V0), K, len(Q), 3)); er = np.linalg.norm(R, axis=2)
        if t == tours-1: break
        for k in range(K):
            i = np.where(W[:, k] > .02)[0]
            if len(i) < 4: continue
            x = np.einsum('fij,nj->fni', M[:, k], vh[i]); q = x+R[:, i]/W[i, k][:, None]; N = rigide(V0[i], q, W[i, k]**2); R[:, i] -= (np.einsum('fij,nj->fni', N, vh[i])-x)*W[i, k][:, None]; M[:, k] = N
    print(f'etoffe : {K} os, ecart moyen {er.mean()*1000:.1f} mm, 99 % {np.percentile(er, 99)*1000:.1f}, max {er.max()*1000:.1f}'); return W, M


def trajectoires(K):
    """Etoffe de chaque clip, raccordee a la pose de l'image 0 de Marche."""
    P, deb = K['P'].astype(float), dict(zip(K['nom'], K['deb'])); V0 = P[deb['Marche']]; R = {}
    for nom, n, _ in CLIPS:
        Q = P[deb[nom]:deb[nom]+n+1].copy(); t = np.arange(n+1); a, b = Q[0]-V0, Q[-1]-V0
        if nom == 'Marche': Q -= b*lisse(0, 1, t/n)[:, None, None]
        else: Q -= a*(1-lisse(0, 28, t))[:, None, None]+b*lisse(n-34, n, t)[:, None, None]
        R[nom] = Q
    return V0, R


def patron(v, F, K):
    """Depliage en metres, par coin : tour du corps et hauteur, manches deroulees autour du bras."""
    zs, cy = float(K['zs']), float(K['cy']); yc = np.interp(v[:, 2], (.5, .95, 1.10, 1.3), (-.004, -.008, cy, cy)); x, y = v[:, 0], v[:, 1]-yc; a = np.arctan2(x, -y); r = np.hypot(x, y); haut = v[:, 2]+np.clip(.165-r, 0, .2)*(v[:, 2] > zs-.07); U = np.stack([a[F]*.190, haut[F]], 2); d = a[F]; U[..., 0] += .190*2*np.pi*((d < 0) & (d.max(1)-d.min(1) > np.pi)[:, None])
    R, T = resout(vide(), 1.)
    for c, s in COTES:
        p, u = T['bras'+c], R['bras'+c]@(CO[c]-EP[c]); L = np.linalg.norm(u); u = u/L; e1 = unit(np.cross(u, Y)); e2 = np.cross(u, e1); g = v-p; t = g@u; an = np.arctan2(g@e2, g@e1); q = np.linalg.norm(g-t[:, None]*u, axis=1); m = ((v[F][..., 0]*s > .165) & (q[F] < .105) & (t[F] > .0)).all(1); d = an[F[m]]; A = d+2*np.pi*((d < 0) & (d.max(1)-d.min(1) > np.pi)[:, None]); U[m] = np.stack([A*.062+s*1.5, -t[F[m]]+1.2], 2)
    return U


def epaissit(v, F, U, W, e=.0016):
    """Deux faces et une tranche au bord."""
    n = normales(v, F); N = len(v); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); Ue = np.concatenate([U[:, [0, 1]], U[:, [1, 2]], U[:, [2, 0]]]); s, inv, c = np.unique(np.sort(E, 1), axis=0, return_inverse=True, return_counts=True); b = c[inv.ravel()] == 1; a, z = E[b].T; ua, uz = Ue[b, 0], Ue[b, 1]
    f = np.concatenate([F, F[:, ::-1]+N, np.stack([z, a, a+N], 1), np.stack([z, a+N, z+N], 1)]); return np.concatenate([v+n*e, v-n*e]), f, np.concatenate([U, U[:, ::-1], np.stack([uz, ua, ua], 1), np.stack([uz, ua, uz], 1)]), np.concatenate([W, W])


# --- assemblage
COUVERT = .016                                         # retrait sous la peau : une face qui affleure sous l'etoffe compte comme couverte


def occlusion(v, n, A, portee, rayons):
    rng = np.random.default_rng(1); D = rng.normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.zeros(len(v)); S_ = np.sign(n@D.T); D_ = [[Vector(d), Vector(-d)] for d in D]
    for i in range(len(v)): p = Vector(v[i]+n[i]*.004); R[i] = sum(A.ray_cast(p, D_[k][int(S_[i, k] < 0)], portee)[0] is None for k in range(rayons))/rayons
    return R


def visibles(corps_, drap, F, FD, images, libres):
    """Faces du corps que l'etoffe ne couvre pas a l'un des instants donnes ; libres : faces gardees d'office."""
    vu = libres.copy(); az = np.arange(0, 2*np.pi, np.pi/6); D = np.array([[np.cos(a)*np.cos(e), np.sin(a)*np.cos(e), np.sin(e)] for a in az for e in (-4*DG, 14*DG, 38*DG)]); DV = [Vector(d) for d in D]
    for i in images:
        v = corps_(i); A = BVHTree.FromPolygons(drap(i).tolist(), FD.tolist()); a = v[F]; n = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12; c = a.mean(1)-n*COUVERT; s = n@D.T
        for k in np.where(~vu)[0]:
            J = np.where(s[k] > .22)[0]
            if not len(J): continue
            p, reste = Vector(c[k]), max(int(len(J)*.15), 1)
            for j in J:
                if A.ray_cast(p, DV[j], 1.2)[0] is None:
                    reste -= 1
                    if not reste: vu[k] = True; break
    return vu


def assemble(d, sortie):
    """Corps et chemise en un maillage, squelette, trois clips, FBX ; garde scene.blend pour les vues."""
    S = bpy.context.scene; D, K = np.load(d+'/corps.npz'), np.load(d+'/tissu.npz'); v, F, W, col = D['v'], D['f'], D['W'], D['c']; V0, TR = trajectoires(K); Q = np.concatenate([TR[n] for n, *_ in CLIPS]); WD, MD = ajuste(V0, Q, N_ETOFFE); FD = K['F']
    RT = [resout(f(i)) for _, n, f in CLIPS for i in range(n+1)]; MC = np.array([matrices(*x) for x in RT]); Rr = np.array([np.c_[R['racine'], T['racine']] for R, T in RT]); MW = np.concatenate([np.einsum('fij,fkjl->fkil', Rr[:, :, :3], MD), ], 1); MW[..., 3] += Rr[:, None, :, 3]
    corps_ = lambda i: peau(v, W, MC[i]); drap = lambda i: peau(V0, WD, MW[i]); O_ = np.cumsum([0]+[n+1 for _, n, _ in CLIPS]); im = [0, 13, 26, 39, 52, 65, O_[1]+90, O_[1]+125, O_[1]+195, O_[2]+20, O_[2]+45, O_[2]+70]
    vu = visibles(corps_, drap, F, FD, im, D['zone'] >= PARTIES_NUES); print('corps', len(F), 'visible', vu.sum(), {z: int(vu[D['zone'] == k].sum()) for k, z in enumerate(list(PARTIES)+['', '', '', 'os'])}); F = F[vu]; u, inv = np.unique(F, return_inverse=True); v, W, col, F = v[u], W[u], col[u], inv.reshape(-1, 3)
    U = patron(K['plat'], FD, K); vd, fd, U, wd = epaissit(V0, FD, U, WD); n, nd = normales(v, F), normales(vd, fd); p0 = peau(v, W, MC[0]); A = BVHTree.FromPolygons(np.r_[p0, V0].tolist(), np.r_[F, FD+len(v)].tolist()); ao = np.r_[occlusion(p0, normales(p0, F), A, .30, 24), occlusion(vd, nd, A, .30, 20)]; ao = .12+.88*ao
    pl = np.r_[K['plat'], K['plat']]; dos_ = np.exp(-(((pl-[.0, .13, 1.08])/[.13, .09, .20])**2).sum(1)); sang = np.clip(dos_*1.5+.5*fbm(pl, 9., 3, 7)+.25*(fbm(pl, 5., 3, 21) > .28), 0, 1); vase = np.clip((.74-pl[:, 2])/.22+.6*fbm(pl, 8., 3, 8), 0, 1); cd = np.c_[np.zeros(len(vd)), np.clip(.55+.6*fbm(pl, 6., 3, 9)-.35*vase-.25*sang, 0, 1), vase, sang]
    noms = ORDRE+[f'etoffe{k:02d}' for k in range(N_ETOFFE)]; tv, tf = np.r_[v, vd], np.r_[F, fd+len(v)]; tw = np.zeros((len(tv), len(noms))); W = W*(W >= np.sort(W, 1)[:, -4][:, None])*(np.argsort(np.argsort(-W, 1, 'stable'), 1) < 4); W = W/W.sum(1)[:, None]; tw[:len(v), :len(ORDRE)] = W; tw[len(v):, len(ORDRE):] = wd; tn = np.r_[n, nd]; tc = np.r_[col, cd]
    me = bpy.data.meshes.new('Malade'); me.from_pydata(tv.tolist(), [], tf.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(tf), bool)); [me.materials.append(bpy.data.materials.new(x)) for x in ('chair', 'etoffe')]; me.polygons.foreach_set('material_index', np.r_[np.zeros(len(F), int), np.ones(len(fd), int)]); me.update(); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li); k = np.abs(tn)**4+1e-6; k /= k.sum(1)[:, None]
    for nom, T_ in (('repos', tv[:, :2]), ('hauteur', np.stack([tv[:, 2], ao], 1)), ('plans', k[:, :2])):
        L = T_[li].copy()
        if nom == 'repos': L[len(F)*3:] = U.reshape(-1, 2)
        me.uv_layers.new(name=nom).data.foreach_set('uv', L.astype(np.float32).ravel())
    c = me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER'); c.data.foreach_set('color_srgb', tc[li].astype(np.float32).ravel()); assert np.array_equal(li, tf.ravel())
    vue = np.r_[couleur(v, col), couleur(pl, cd, True)]*(.35+.65*ao[:, None]); c = me.color_attributes.new('vue', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[vue, np.ones(len(tv))].astype(np.float32).ravel())
    centres = [np.average(V0, axis=0, weights=WD[:, k]+1e-9) for k in range(N_ETOFFE)]; sq = armature(noms[len(ORDRE):], centres); ob = bpy.data.objects.new('Malade', me); S.collection.objects.link(ob); groupes(ob, tw, noms, sq); par = {x: B[x][0] for x in ORDRE}; par.update({x: 'racine' for x in noms[len(ORDRE):]}); images, fin = [], 1
    for nom, n_, _ in CLIPS: images += list(range(fin, fin+n_+1)); print('CLIP', nom, fin, fin+n_, f'{n_/IPS:.2f} s'); fin += n_+10
    anime(sq, noms, np.concatenate([MC, MW], 1), np.array(images), None, par); S.frame_start, S.frame_end = 1, fin-10; print('triangles', len(tf), 'corps', len(F), 'chemise', len(fd), 'sommets', len(tv), 'os', len(noms), 'influences max', int((tw > 1e-4).sum(1).max()))
    bpy.ops.wm.save_as_mainfile(filepath=d+'/scene.blend'); me.color_attributes.remove(me.color_attributes['vue']); bpy.ops.object.select_all(action='DESELECT'); sq.select_set(True); ob.select_set(True); S.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=sortie, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=0., mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


# --- images de controle
def couleur(v, c, etoffe=False):
    """Teinte de controle proche du jeu, par sommet."""
    t = (.5+.5*fbm(v, 9., 3, 1))[:, None]; fin = (.5+.5*fbm(v, 45., 2, 2))[:, None]; mel = lambda a, b, k: a+(b-a)*np.clip(k, 0, 1)[:, None]
    if etoffe: q = V(.44, .39, .30)*(.55+.6*t)*(.8+.3*fin); q = mel(q, V(.10, .085, .06), c[:, 2]); return mel(q, V(.17, .030, .020), c[:, 3])
    q = mel(V(.50, .49, .43)*(.65+.45*t)*(.85+.25*fin), V(.22, .06, .055), lisse(.30, .5, c[:, 3])*.75); q = mel(q, V(.33, .035, .028)*(.6+.8*fin), lisse(.44, .56, c[:, 3])); q = mel(q, V(.05, .012, .012), c[:, 2]*1.1); return mel(q, V(.72, .64, .47)*(.8+.3*fin), c[:, 0])


def objet(nom, v, f, teinte):
    me = bpy.data.meshes.new(nom); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(f).tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); a = me.color_attributes.new('t', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[teinte, np.ones(len(v))].astype(np.float32).ravel()); o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o); return o


def atelier(w, h, ombre=False):
    S = bpy.context.scene; S.render.engine = 'BLENDER_WORKBENCH'; q = S.display.shading; q.light = 'FLAT' if ombre else 'STUDIO'; q.show_cavity = not ombre; q.cavity_type = 'BOTH'; q.show_shadows = not ombre; q.color_type = 'SINGLE' if ombre else 'VERTEX'; q.single_color = (0, 0, 0); q.show_backface_culling = False
    S.render.resolution_x, S.render.resolution_y = w, h; S.render.image_settings.file_format = 'PNG'; m = S.world or bpy.data.worlds.new('m'); S.world = m; q.background_type = 'WORLD'; m.color = (.75, .75, .75) if ombre else (.10, .10, .11)
    if not S.camera: k = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(k); S.camera = k
    return S


def cliche(S, p, cible, lens, chemin, ortho=0):
    k = S.camera; k.location = p; k.rotation_euler = (Vector(cible)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); k.data.lens = lens; k.data.type = 'ORTHO' if ortho else 'PERSP'; k.data.ortho_scale = ortho or 1; k.data.clip_start = .02; S.render.filepath = chemin; bpy.ops.render.render(write_still=True)


def montage(chemins, colonnes, sortie, w):
    """Planche de vignettes par numpy, sans Pillow dans Blender."""
    A = []
    for c in chemins: i = bpy.data.images.load(c); a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); A.append(a.reshape(i.size[1], i.size[0], 4)); bpy.data.images.remove(i)
    while len(A) % colonnes: A.append(np.zeros_like(A[0]))
    T = np.concatenate([np.concatenate(A[k:k+colonnes], 1) for k in range(0, len(A), colonnes)][::-1], 0); i = bpy.data.images.new('p', T.shape[1], T.shape[0]); i.pixels.foreach_set(T.ravel()); i.file_format = 'JPEG'; i.filepath_raw = sortie; i.save(quality=90)


VUES = dict(face=((.0, -4, 1.0), (0, .12, .68), 1.5), profil=((4, .12, 1.0), (0, .12, .68), 1.5), arriere=((.4, 4, 1.25), (0, .12, .68), 1.5), quart=((2.4, -3, 1.6), (0, .12, .68), 1.5), quart2=((-2.6, 2.8, 1.5), (0, .12, .68), 1.5), tete=((.5, 2.6, 1.30), (0, .42, 1.16), .36), coude=((-2.2, 1.5, 1.2), (-.05, .38, 1.12), .40), pieds=((1.8, -1.6, .9), (0, .08, .22), .75))


def brut(d):
    D = np.load(d+'/corps.npz'); objet('corps', D['v'], D['f'], couleur(D['v'], D['c'])); S = atelier(640, 640); F = []
    for n, (p, c, o) in VUES.items(): cliche(S, p, c, 50, f'{d}/tmp_{n}.png', o); F.append(f'{d}/tmp_{n}.png')
    montage(F, 4, d+'/brut.jpg', 640)


POSES = (('Marche', 0), ('Marche', 18), ('Marche', 38), ('Marche', 56), ('Marche', 68), ('Arret', 85), ('Arret', 120), ('Arret', 200), ('Tourne', 20), ('Tourne', 45), ('Tourne', 70), ('Tourne', 102))


def brut_mouvement(d):
    D = np.load(d+'/corps.npz'); o = objet('corps', D['v'], D['f'], couleur(D['v'], D['c'])); S = atelier(400, 460); F = []; f = {n: g for n, _, g in CLIPS}
    for k, (n, i) in enumerate(POSES):
        o.data.vertices.foreach_set('co', peau(D['v'], D['W'], matrices(*resout(f[n](i)))).astype(np.float32).ravel()); o.data.update(); cliche(S, (3.6, -1.6, 1.1), (0, .08, .66), 50, f'{d}/tmp_{k}.png', 1.55); F.append(f'{d}/tmp_{k}.png')
    montage(F, 6, d+'/mouvement.jpg', 400)


def brut_tissu(d):
    D, K = np.load(d+'/corps.npz'), np.load(d+'/tissu.npz'); o = objet('corps', D['v'], D['f'], couleur(D['v'], D['c'])); t = objet('drap', K['plat'], K['F'], couleur(K['plat'], np.zeros((len(K['plat']), 4)), True)); S = atelier(480, 480); F = []; deb = dict(zip(K['nom'], K['deb'])); n = 0
    seq, _ = deroule(); vues = ((3.6, -1.6, 1.1), (-1.5, 3.4, 1.5), (.3, -3.9, 1.1))
    for im in (0, 45, int(deb['Marche']), int(deb['Marche'])+38, int(deb['Arret'])+200, int(deb['Tourne'])+45):
        q, k = seq[im]; R, T = resout(q, k); w = (peau(D['v'], D['W'], matrices(R, T))-T['racine'])@R['racine']; o.data.vertices.foreach_set('co', w.astype(np.float32).ravel()); o.data.update(); t.data.vertices.foreach_set('co', K['P'][im].ravel()); t.data.update()
        for p in vues: cliche(S, p, (0, .08, .72), 50, f'{d}/tmp_{n}.png', 1.6); F.append(f'{d}/tmp_{n}.png'); n += 1
    montage(F, 6, d+'/tissu.jpg', 480)


PLANCHE = (('Marche', 0, 'face'), ('Marche', 0, 'profil'), ('Marche', 0, 'quart'), ('Marche', 0, 'quart2'), ('Marche', 0, '*profil'), ('Marche', 26, '*quart'), ('Marche', 0, 'tete'), ('Marche', 0, 'coude'),
           ('Marche', 14, 'profil'), ('Marche', 34, 'profil'), ('Marche', 54, 'profil'), ('Marche', 68, 'profil'), ('Arret', 85, 'arriere'), ('Arret', 190, 'arriere'), ('Tourne', 30, 'quart'), ('Tourne', 62, 'quart'))   # * : silhouette noire


def planche(d):
    """Planche de seize vues tirees de scene.blend, squelette livre."""
    bpy.ops.wm.open_mainfile(filepath=d+'/scene.blend'); me = bpy.data.objects['Malade'].data; me.color_attributes.active_color = me.color_attributes['vue']; bpy.data.objects['Squelette'].hide_render = True; deb, n, L = {}, 1, []
    for nom, k, _ in CLIPS: deb[nom] = n; n += k+10
    for i, (nom, k, w) in enumerate(PLANCHE): S = atelier(560, 560, w[0] == '*'); S.frame_set(deb[nom]+k); p, c, o = VUES[w.strip('*')]; cliche(S, p, c, 50, f'{d}/tmp_{i}.png', o); L.append(f'{d}/tmp_{i}.png')
    montage(L, 4, d+'/planche.jpg', 560)


def verifie(d, fbx):
    """Relit le FBX livre : triangles, matieres, couches, clips, glissement du pied d'appui."""
    bpy.ops.import_scene.fbx(filepath=fbx); o = next(x for x in bpy.data.objects if x.type == 'MESH'); a = next(x for x in bpy.data.objects if x.type == 'ARMATURE'); me = o.data; S = bpy.context.scene; S.render.fps = IPS; me.calc_loop_triangles(); print('triangles', len(me.loop_triangles), 'matieres', [m.name for m in me.materials], [int(sum(p.material_index == k for p in me.polygons)) for k in (0, 1)], 'uv', [u.name for u in me.uv_layers], 'couleurs', [c.name for c in me.color_attributes], 'os', len(a.data.bones), 'actions', [(x.name, tuple(x.frame_range)) for x in bpy.data.actions])
    dec = int(round(bpy.data.actions[0].frame_range[0]))-1   # decalage d'une image propre a l'import de Blender
    def lit(i): S.frame_set(i+dec); m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = np.empty(len(me.vertices)*3, np.float32); m.data.vertices.foreach_get('co', c); w = np.array(o.matrix_world); return c.reshape(-1, 3)@w[:3, :3].T+w[:3, 3]
    noms = {g.index: g.name for g in o.vertex_groups}; g = {c: np.array([v.index for v in me.vertices if sum(x.weight for x in v.groups if noms[x.group] in ('pied'+c, 'orteils'+c)) > .98]) for c in 'GD'}; P = {i: lit(i) for i in range(1, CYCLE+2)}
    for c, ok in (('G', lambda f: f < APPUI_G-.02), ('D', lambda f: f > APPUI_D[0]+.02)):
        e = [np.linalg.norm((P[i+1][g[c]]-P[i][g[c]]-[0, VITESSE/IPS, 0])[:, :2], axis=1).mean()*1000 for i in range(1, CYCLE+1) if ok((i-.5)/CYCLE)]; print('pied', c, 'glissement max', round(max(e), 3), 'mm/image')
    print('boucle Marche', round(float(np.abs(P[1]-P[CYCLE+1]).max())*1000, 2), 'mm ; sol', P[1][:, 2].min().round(4), 'haut', P[1][:, 2].max().round(3)); n = CYCLE+11; A, Z_ = lit(n), lit(n+DUREE_A); print('Arret : debut', round(float(np.abs(A-P[1]).max())*1000, 2), 'fin', round(float(np.abs(Z_-P[1]).max())*1000, 2), 'mm')
    n += DUREE_A+10; A, Z_ = lit(n), lit(n+DUREE_T); print('Tourne : debut', round(float(np.abs(A-P[1]).max())*1000, 2), 'fin tournee', round(float(np.abs(Z_*[-1, -1, 1]-P[1]).max())*1000, 2), 'mm')


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = IPS; globals()[a[0]](*a[1:])
