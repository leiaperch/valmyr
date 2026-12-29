"""Demon de la faim des Paludes : volumes, os et maillage de repos (Blender, openvdb).
Repere : x lateral, -y devant, z haut, metres ; z = 0 est la surface de l'eau. Pose de repos : a plat ventre, bras a demi tendus."""
import numpy as np
from forme import fbm, bruit, lisse
from uzhrael_corps import champ

V = lambda *a: np.array(a, float)
unit = lambda d: d/np.linalg.norm(d)

# articulations du cote x > 0 ; l'autre cote est en miroir
COL = np.array([(0, 2.15, .10), (0, 1.35, .22), (0, .45, .42), (0, -.45, .66), (0, -1.25, .80), (0, -1.85, .96), (0, -2.40, .98)])
EPAULE, COUDE, POIGNET = V(1.02, -1.02, .62), V(2.67, -2.32, 1.42), V(2.47, -4.52, .02)
HANCHE, GENOU, CHEVILLE = V(.50, 2.2, -.05), V(1.35, 4.25, -.05), V(.95, 6.4, -.45)
AV = unit(V(-.04, -.93, -.36)); BAS = unit(V(.05, .36, -.93)); LAT = np.cross(BAS, AV)  # repere de la main : doigts, paume, cote du pouce
DOIGTS = [(.33, .30, 1.02), (.12, .36, 1.16), (-.10, .35, 1.10), (-.30, .27, .88)]  # lateral, base, longueur


def os_repos():
    """nom -> (parent, tete, bout)"""
    B = dict(racine=(None, V(0, 2.6, .05), V(0, 2.15, .1)), bassin=('racine', COL[0], COL[1]), rein=('bassin', COL[1], COL[2]), dos=('rein', COL[2], COL[3]), cage=('dos', COL[3], COL[4]),
             cou=('cage', COL[4], COL[5]), nuque=('cou', COL[5], COL[6]), tete=('nuque', COL[6], COL[6]+V(0, -.85, .1)), machoire=('tete', COL[6]+V(0, -.20, -.12), COL[6]+V(0, -.78, -.80)))
    for c, s in (('G', 1), ('D', -1)):
        m = lambda p: p*[s, 1, 1]
        B['clavicule'+c] = ('cage', m(V(.18, -1.05, .72)), m(EPAULE)); B['bras'+c] = ('clavicule'+c, m(EPAULE), m(COUDE)); B['avant'+c] = ('bras'+c, m(COUDE), m(POIGNET)); B['main'+c] = ('avant'+c, m(POIGNET), m(POIGNET+AV*.78))
        for i, P in enumerate(doigts()):
            for j in range(3): B[f'd{i}{j}{c}'] = ('main'+c if j == 0 else f'd{i}{j-1}{c}', m(P[j]), m(P[j+1]))
        B['cuisse'+c] = ('bassin', m(HANCHE), m(GENOU)); B['jambe'+c] = ('cuisse'+c, m(GENOU), m(CHEVILLE)); B['pied'+c] = ('jambe'+c, m(CHEVILLE), m(CHEVILLE+V(0, .9, -.25)))
    return B


def doigts():
    """Quatre doigts puis le pouce : quatre points chacun."""
    R = []
    for l, b, L in DOIGTS:
        p = POIGNET+AV*(.62+b*.45)+LAT*l; d = unit(AV+LAT*l*.35-BAS*.14); P = [p]
        for k, x in enumerate((.44, .32, .24)): P.append(P[-1]+d*L*x); d = unit(d+BAS*.30)
        R.append(P)
    p = POIGNET+AV*.22+LAT*.30; d = unit(AV*.55+LAT*.75+BAS*.2); P = [p]
    for x in (.36, .33, .27): P.append(P[-1]+d*x); d = unit(d+AV*.35+BAS*.1)
    R.append(P); return R


COTES = 8; FIN = [2.78, 2.80, 2.80, 2.80, 2.78, 2.74, 2.35, 1.95]


def cote(i, a, s):
    """Point du barreau i (reel admis) a l'angle a, de l'echine (0) au sternum (pi)."""
    y = -1.10+.222*i; z = float(np.interp(-y, -COL[:, 1], COL[:, 2])); W = .80*np.sin(np.pi*(.27+.075*i))**.6; D = .49*np.sin(np.pi*(.31+.060*i))**.6
    return V(s*W*np.sin(a), y+.16*np.sin(a*.5)-.24*max(a-1.7, 0), z-.10-D*(1-np.cos(a)))


def repere(i, a, s):
    """Repere d'un noye au barreau : colonnes x le long du barreau, y vers l'exterieur, z vers la tete."""
    x = unit(cote(i, a+.05, s)-cote(i, a-.05, s)); y = cote(i, a, s)-cote(i, 1.6, 1)*[0, 1, 1]; y = unit(y-x*(x@y)); z = np.cross(x, y)
    if z[1] > 0: x, z = -x, -z
    return np.stack([x, y, z], 1)


def captifs():
    """(modele, os, rotation, position, echelle) : ceux de la cage, puis celui de la gorge."""
    R = []; incline = lambda M, g: M@np.array([[np.cos(g), 0, np.sin(g)], [0, 1, 0], [-np.sin(g), 0, np.cos(g)]])
    for m, i, a, s, creux, g, k in (('cri', 1.5, 2.45, 1, .15, .25, 1.25), ('plainte', 2.55, 2.75, -1, .16, -.45, 1.22), ('cri', 3.5, 2.25, 1, .16, -.30, 1.22), ('plainte', 1.45, 2.10, -1, .16, .5, 1.2), ('cri', 4.5, 2.6, -1, .16, .15, 1.15)):
        M = repere(i, a, s); R.append((m, {'cage': 1.} if i < 4 else {'cage': .5, 'dos': .5}, incline(M, g), cote(i, a, s)-M[:, 1]*creux, k))
    for i, a, s in ((1, 2.05, 1), (2, 2.62, 1), (3, 2.62, -1), (2, 1.85, -1), (4, 2.0, 1), (4, 2.25, -1)): R.append(('poing', {'cage': 1.}, repere(i, a, s), cote(i, a, s), 1.22))
    for i, a, s, g in ((2.5, 2.10, 1, .5), (.5, 2.35, -1, -.4), (3.5, 2.75, -1, .2)): M = repere(i, a, s); R.append(('bras', {'cage': 1.}, incline(M, g), cote(i, a, s)-M[:, 1]*.02, 1.2))
    av = unit(V(0, -1, -.18)); ha = np.cross(V(-1, 0, 0), av); M = np.stack([V(-1, 0, 0), av, ha], 1); R.append(('avale', {'tete': .5, 'machoire': .5}, incline(M, .22), O+V(.02, -.25, -.45), 1.30))
    a, b = O+V(.232, -.44, -.60), O+V(.160, -.66, -.735); x = unit(b-a); y = unit(np.cross(x, V(0, 0, 1))); y = y if y[0] > 0 else -y; x = np.cross(y, V(0, 0, 1)); R.append(('agrippe', {'machoire': 1.}, np.stack([unit(x), y, np.cross(unit(x), y)], 1), PRISE, 1.15))
    return R


BAS_LEVE = unit(V(0, .62, -.78))  # bas du monde vu du repos, une fois le corps dresse


def viandes():
    """Chair en volume : (genre, os, a, b, ra, rb). Morceaux restes aux barreaux, boyaux sous le ventre."""
    rng = np.random.default_rng(21); R = []
    for i, a, s in ((0, 1.7, 1), (1, 1.2, 1), (1, 2.5, -1), (2, 1.9, 1), (2, 1.3, -1), (3, 1.5, 1), (3, 2.0, -1), (4, 1.35, 1), (4, 2.45, 1), (4, 1.7, -1), (5, 1.8, 1), (5, 2.4, -1), (6, 1.6, 1), (6, 1.9, -1), (7, 1.5, 1), (7, 1.3, -1)):
        o = 'cage' if i < 5 else 'dos'
        for q in range(4):
            p = cote(i, a+.075*(q-1.5), s); ec = unit(p-cote(i, 1.6, 1)*[0, 1, 1]); l = rng.uniform(.05, .20)*(1 if q in (1, 2) else .6); m = p+ec*rng.uniform(.015, .04)+BAS_LEVE*l*.5+rng.normal(0, .012, 3); R += [('viande', o, p+ec*.012, m, rng.uniform(.036, .052), rng.uniform(.028, .044)), ('viande', o, m, m+BAS_LEVE*l*.55+rng.normal(0, .016, 3), rng.uniform(.028, .042), rng.uniform(.008, .018))]
    for (y0, x0), (y1, x1), fl in (((.30, -.20), (.95, .16), .42), ((.45, .22), (1.10, -.12), .30), ((.20, .10), (.70, -.22), .24), ((.75, -.05), (1.35, .14), .36)):
        z = lambda y: float(np.interp(-y, -COL[:, 1], COL[:, 2]))-.24; A, B = V(x0, y0, z(y0)), V(x1, y1, z(y1)); T = np.linspace(0, 1, 13); lat = rng.uniform(-.09, .09)
        P = [A+(B-A)*t+BAS_LEVE*fl*4*t*(1-t)+V(lat*np.sin(t*7+y0*9), .035*np.sin(t*11), 0) for t in T]; r = [.040+.009*np.sin(t*31+y0*5) for t in T]
        R += [('boyau', 'dos' if P[j][1] < .8 else 'rein', P[j], P[j+1], r[j], r[j+1]) for j in range(12)]
    P = V(.06, .55, .12); d = BAS_LEVE*.10
    for j in range(7): q = P+d+V(.028*np.sin(j*1.9), .02*np.cos(j*2.3), 0); R.append(('boyau', 'dos', P, q, .037-.002*j, .035-.003*j)); P = q
    return R


def plaies():
    """Peau arrachee : (centre, rayon, profondeur), sur la pose de repos."""
    p = lambda x, y, z: O+V(x, -y, z); R = [(p(.27, .12, .36), .19, .026), (p(-.20, -.22, .44), .21, .026), (p(-.27, .52, .10), .13, .020), (p(.05, .66, .32), .10, .014), (V(-.18, -1.85, 1.06), .19, .024), (V(.20, -1.55, .72), .15, .022), (V(.22, -.55, 1.02), .26, .028), (V(-.30, .15, .72), .24, .028), (V(.16, 1.1, .36), .24, .028), (V(-.30, 1.9, .10), .22, .026)]
    for s, L in ((1, ((.18, .20), (.62, .17))), (-1, ((.40, .24), (.80, .14)))): m = V(s, 1, 1); R += [(m*(EPAULE+(COUDE-EPAULE)*t)+V(0, -.06, .06), r, .022) for t, r in L]
    for s, L in ((1, ((.35, .20),)), (-1, ((.18, .15), (.66, .20)))): m = V(s, 1, 1); R += [(m*(COUDE+(POIGNET-COUDE)*t)+V(0, -.05, .07), r, .020) for t, r in L]
    return R+[(V(1.0, 3.3, .10), .26, .028), (V(-.75, 2.9, .12), .22, .026)]


def ecorche(v):
    """Part de peau arrachee (limite a .5), chair rapportee (viande, boyau) et enfoncement en metres."""
    a = np.zeros(len(v)); creux = np.zeros(len(v)); bord = fbm(v, 5., 3, 14)*.42
    for c_, r, p in plaies(): m = np.clip(.5+(r*(1+bord)-np.linalg.norm(v-c_, axis=1))/.09, 0, 1); a = np.maximum(a, m); creux = np.maximum(creux, p*lisse(.45, .85, m)-.45*p*np.exp(-((m-.34)/.13)**2))
    ch = {'viande': np.zeros(len(v)), 'boyau': np.zeros(len(v))}
    for g, _, A, B, ra, rb in viandes(): d = B-A; t = np.clip((v-A)@d/(d@d), 0, 1); ch[g] = np.maximum(ch[g], np.clip(1.4-(np.linalg.norm(v-A-t[:, None]*d, axis=1)-(ra+(rb-ra)*t))/.030, 0, 1))
    return np.maximum(a, ch['viande']), ch['boyau'], -creux


def lambeaux(v, n, w, a, rng, nombre=110):
    """Bandes de peau dechiree pendues aux bords des plaies : (sommets, triangles, poids, face interne)."""
    K = np.where((a > .30) & (a < .52) & (n[:, 2] < .75))[0]; K = rng.permutation(K); pris = []; R = []
    for i in K:
        if len(pris) >= nombre: break
        if pris and np.min(np.linalg.norm(v[pris]-v[i], axis=1)) < .075: continue
        pris.append(i); p = v[i]; N = n[i]; bas = V(0, 0, -1) if p[1] < -2.1 else BAS_LEVE; dirn = unit(bas-N*(bas@N)*.8+N*.30+rng.normal(0, .22, 3)); cot = unit(np.cross(dirn, N)); long, larg = rng.uniform(.14, .46), rng.uniform(.07, .19); nu, nv = 7, 7
        fin = 1-.45*rng.random(nu)*(1+np.cos(np.arange(nu)*2.6+rng.uniform(0, 6)))/2; X = np.zeros((nv, nu, 3)); q = p-dirn*.02; d = dirn.copy(); tor = rng.normal(0, .7)
        for j in range(nv):
            t = j/(nv-1); co = unit(cot*np.cos(tor*t)+N*np.sin(tor*t)); g = larg*(1-.45*t**1.4)
            for k in range(nu): u = k/(nu-1)-.5; X[j, k] = q+co*g*u*2*.5+N*(.030*np.sin(u*np.pi*2+i)*t+.05*u*u*t)+d*long/(nv-1)*0
            q = q+d*long/(nv-1); d = unit(d+bas*.30-N*.05+rng.normal(0, .10, 3))
        for k in range(nu): # bout dechire : chaque fil s'arrete plus ou moins tot
            c_ = X[:, k].copy(); T = np.linspace(0, 1, nv)*fin[k]
            for x in range(3): X[:, k, x] = np.interp(T, np.linspace(0, 1, nv), c_[:, x])
        ep = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); ep /= np.linalg.norm(ep, axis=2)[..., None]+1e-9; ep = ep if ep[0, 3]@N > 0 else -ep; e_ = .0055*(1-.6*np.linspace(0, 1, nv))[:, None, None]*np.minimum(1, 3*np.minimum(np.arange(nu), nu-1-np.arange(nu)))[None, :, None]
        A = np.concatenate([(X+ep*e_).reshape(-1, 3), (X-ep*e_).reshape(-1, 3)]); F = []
        for j in range(nv-1):
            for k in range(nu-1): b = j*nu+k; F += [(b, b+1, b+nu+1), (b, b+nu+1, b+nu), (b+49, b+nu+50, b+50), (b+49, b+nu+49, b+nu+50)]
        F = np.array(F); f0 = F[0]; F = F if np.cross(A[f0[1]]-A[f0[0]], A[f0[2]]-A[f0[0]])@ep[0, 0] > 0 else F[:, ::-1]
        R.append((A, F, w[i], np.r_[np.tile(np.array([.44, .33, .28, .25, .28, .33, .44]), nv)+np.repeat(np.linspace(0, .12, nv), nu), np.ones(49)]))
    print("lambeaux", len(R))
    return R


def volumes():
    L = []
    def c(o, a, b, ra, rb, k=.08): L.append((o, ('c', V(*a), V(*b), ra, rb, k, 1)))
    def e(o, p, r, R=None, k=.08, s=1): L.append((o, ('e', V(*p), V(*r), np.eye(3) if R is None else R, 0, k, s)))
    def deux(o, f):
        for cote, s in (('G', 1), ('D', -1)): f(o+cote if o else cote, s)
    # colonne : corps continu mince, une epine saillante par vertebre
    t = np.linspace(0, 1, 7); T = np.linspace(.0, .98, 19); X = np.stack([np.interp(T, t, COL[:, i]) for i in range(3)], 1); noms = ['bassin', 'rein', 'dos', 'cage', 'cou', 'nuque', 'nuque']
    for i in range(18):
        o = noms[min(int(T[i]*6), 6)]; d = unit(X[i+1]-X[i]); h = np.cross(V(1, 0, 0), d); h = h if h[2] > 0 else -h; q = X[i]-h*.10; cou = T[i] > .68
        c(o, q, X[i+1]-h*.10, .19 if cou else .22, .19 if cou else .22, .10); H = (.13 if cou else .21+.05*np.sin(T[i]*9))
        c(o, X[i]+h*.02, X[i]+h*H-d*.05, .075, .040, .05)
        for s in (1, -1): c(o, X[i]-h*.02, X[i]-h*.05+V(s*.24, 0, 0), .06, .045, .06)
    # bassin et cretes iliaques
    e('bassin', (0, 2.1, -.12), (.40, .42, .30)); e('bassin', (0, 2.45, -.08), (.16, .30, .14))
    for s in (1, -1): c('bassin', (s*.16, 2.3, .02), (s*.60, 1.72, .12), .12, .10, .09); c('bassin', (s*.60, 1.72, .12), (s*.48, 1.55, -.16), .10, .07, .08)
    # ventre creux
    e('rein', (0, 1.0, .08), (.30, .75, .16), k=.15); e('dos', (0, .45, .20), (.42, .5, .24), k=.15)
    for s in (1, -1): c('rein', (s*.2, 1.75, .06), (s*.34, .55, .22), .10, .12, .1)
    # cage : barreaux espaces, dos ferme par la peau, ventre ouvert sur ceux qu'il a avales
    for y, z, r in ((.10, .20, .24), (-.35, .40, .22), (-.80, .52, .22)): e('dos' if y > -.2 else 'cage', (0, y, z), (.30, .34, r), k=.10)
    c('cage', V(0, -1.12, .30), V(0, -1.20, -.02), .07, .06, .06); L_ = {}; tirage = np.random.default_rng(5)
    for i in range(COTES):
        for s in (1, -1):
            A = np.linspace(.18, FIN[i], 11); P = [cote(i, a, s) for a in A]; o = 'cage' if i < 5 else 'dos'
            for j in range(10): b = .050+.012*np.sin(j*2.3+i*1.7+s); c(o, P[j], P[j+1], b, .050+.012*np.sin((j+1)*2.3+i*1.7+s), .024)
            L_[i, s] = P
            if i in (1, 4) and s > 0 or i == 3 and s < 0: c(o, P[-1], P[-1]+V(s*.06, -.03, -.17), .045, .012, .02)   # cote brisee, pointe dehors
            elif i < 6: c(o, P[-1], (0, P[-1][1], P[-1][2]+.02), .048, .045, .04)
            if i: # peau restee entre les barreaux, dechiree vers le ventre
                for j in range(10):
                    if A[j] < 1.15+.35*np.sin(i*2.1+s) and tirage.random() > .10: m0, m1 = (P[j]+L_[i-1, s][j])/2, (P[j+1]+L_[i-1, s][j+1])/2; n = V(m0[0], 0, m0[2]-.05)*.10; c(o, m0-n, m1-n, .052, .052, .07)
    for i in range(5): c('cage' if i < 4 else 'dos', V(0, cote(i, 3, 1)[1], cote(i, FIN[i], 1)[2]+.02), V(0, cote(i+1, 3, 1)[1], cote(i+1, FIN[i+1], 1)[2]+.02), .055, .050, .05)
    for g, o, A, B, ra, rb in viandes(): c(o, A, B, ra, rb, .012)
    # omoplates en lames, trapezes, clavicules
    def epaule(o, s):
        cl = 'clavicule'+o; c(cl, (s*.36, -.38, .98), (s*.92, -1.0, .82), .055, .085, .06); c(cl, (s*.36, -.38, .98), (s*.40, -1.05, .92), .05, .06, .06); e(cl, (s*.55, -.78, .85), (.30, .34, .10), k=.10)
        c(cl, (s*.12, -1.28, .42), (s*.95, -1.08, .52), .06, .065, .05); [c('cou', (s*.10, -1.80+.10*q, .98-.10*q), (s*(.50+.12*q), -1.02-.03*q, .92-.07*q), .036, .030, .02) for q in range(4)]
        [c(cl, (s*.10, -1.17+.07*q, .20-.10*q), (s*.96, -1.13+.03*q, .56-.05*q), .034, .030, .018) for q in range(5) if q != 3 or s > 0]
    deux('', epaule)
    # bras : os apparent, muscles en cordes
    def bras(o, s):
        m = lambda p: p*[s, 1, 1]; E, C, P = m(EPAULE), m(COUDE), m(POIGNET); b, a = 'bras'+o, 'avant'+o
        d = C-E; n = unit(np.cross(d, P-C)); u = unit(np.cross(n, d)); e(b, E, (.17, .165, .165), k=.06); c(b, E, C, .062, .058, .04)
        for i in range(8): # muscles seches en cordes vrillees, deux arrachees a mi-longueur
            if i == (2 if s > 0 else 5): continue
            t = np.linspace(.02, .97 if i % 4 != 1 else .46, 8); g = i*np.pi/4+.75*t; e_ = .075+.062*np.sin(np.pi*np.clip(t*1.15, 0, 1))**.8*(1 if i % 2 else .8); X = [E+d*x+(np.cos(y)*u+np.sin(y)*n)*z for x, y, z in zip(t, g, e_)]
            for j in range(7): c(b, X[j], X[j+1], .018+.026*np.sin(np.pi*t[j]), .018+.026*np.sin(np.pi*t[j+1]), .014)
        e(b, C+n*.085, (.105, .10, .10), k=.04); e(b, C-n*.085, (.10, .095, .10), k=.04); c(b, C-u*.07, C-u*.25-d*.02, .085, .042, .04)
        f = P-C; q = unit(np.cross(n, f)); w = [C+f*t+n*(.060+.050*np.sin(np.pi*t)) for t in np.linspace(0, 1, 5)]; z = [C+f*t-n*(.055+.045*np.sin(np.pi*t)) for t in np.linspace(0, 1, 5)]
        for i in range(4): c(a, w[i], w[i+1], .056, .056, .025); c(a, z[i], z[i+1], .048, .048, .025); c(a, (w[i]+z[i])/2-q*.012, (w[i+1]+z[i+1])/2-q*.012, .040, .040, .05)
        c(a, C+f*.02+q*.06, C+f*.30+q*.085, .080, .030, .035); c(a, C+f*.02-q*.05, C+f*.26-q*.07, .070, .026, .035)
        for k in (-.07, 0, .07): c(a, C+f*.26+q*.080+n*k*.6, P+q*.075+n*k, .019, .017, .015)
        c(a, C+f*.24-q*.070, P-q*.085, .022, .020, .02); e(a, P+n*.09, (.085, .085, .085), k=.05); e(a, P-n*.09, (.08, .08, .08), k=.05)
        # main
        h = 'main'+o; A, Bb, G = m(AV), m(BAS), m(LAT)
        def l(p, w, bb): return P+A*p+G*w+Bb*bb
        c(h, l(0, 0, 0), l(.62, .02, 0), .13, .15, .08)
        for i, F in enumerate(doigts()):
            F = [m(x) for x in F]; r = (.072, .076, .074, .064, .082)[i]
            if i < 4: c(h, l(.05, (F[0]-P)@G*.4, -.02), F[0], .075, .078, .06); c(h, l(.08, (F[0]-P)@G*.35, -.10), F[0]-Bb*.055, .024, .024, .022)
            else: c(h, l(.05, .08, .03), F[0], .11, .09, .07)
            e(f'd{i}0{o}', F[0]-Bb*.02, (r*1.22,)*3, k=.03)
            for j in range(3):
                c(f'd{i}{j}{o}', F[j], F[j+1], r*(1-.10*j), r*(.86-.10*j), .025)
                if j: e(f'd{i}{j}{o}', F[j]-Bb*.008, (r*(1.20-.09*j),)*3, k=.02)
            t_ = unit(F[3]-F[2]); c(f'd{i}2{o}', F[3]-t_*.04-Bb*r*.45, F[3]+t_*.17+Bb*.02, r*.52, .012, .012)
    deux('', bras)
    # jambes repliees derriere
    def jambe(o, s):
        m = lambda p: p*[s, 1, 1]; H, K, A = m(HANCHE), m(GENOU), m(CHEVILLE); q, j, p = 'cuisse'+o, 'jambe'+o, 'pied'+o; d = K-H; f = A-K
        e(q, H, (.26, .26, .26), k=.12); c(q, H, K, .15, .095, .07); c(q, H+d*.05+V(0, 0, .1), H+d*.7+V(0, 0, .07), .17, .08, .08); c(q, H+d*.1-V(0, 0, .1), H+d*.75-V(0, 0, .06), .16, .07, .08); e(q, K, (.18, .18, .17), k=.07)
        c(j, K, A, .10, .065, .06); c(j, K+f*.08+V(0, 0, .09), A+V(0, 0, .05), .11, .04, .06); e(j, A, (.12, .12, .12), k=.05); c(p, A, A+V(s*.05, .75, -.28), .12, .10, .07)
        for i in range(4): c(p, A+V(s*(-.12+.09*i), .7, -.26), A+V(s*(-.17+.13*i), 1.05, -.36), .055, .035, .03)
    deux('', jambe)
    # cou : tendons et trachee
    for s in (1, -1): c('cou', (s*.10, -1.30, .42), (s*.17, -1.95, .74), .05, .05, .05); c('nuque', (s*.17, -1.95, .74), (s*.20, -2.45, .84), .05, .055, .05)
    c('cou', (0, -1.30, .46), (0, -1.90, .66), .095, .09, .06); c('nuque', (0, -1.90, .66), (0, -2.40, .66), .09, .08, .06)
    for i in range(7): c('cou' if i < 4 else 'nuque', (-.05, -1.4-.13*i, .37+.045*i), (.05, -1.4-.13*i, .37+.045*i), .045, .045, .02)
    tete(c, e); return L


O = COL[6]
PRISE = O+V(.205, -.55, -.665)


def tete(c, e):
    """Crane chauve allonge, orbites recouvertes de peau, joues fendues, machoire ouverte en deux au menton."""
    p = lambda x, y, z: O+V(x, -y, z)
    e('tete', p(0, .28, .17), (.34, .47, .35), k=.08); e('tete', p(.015, -.10, .27), (.29, .46, .29), k=.16); e('tete', p(-.10, .02, .40), (.17, .24, .15), k=.14); e('tete', p(0, .55, -.02), (.250, .26, .33), k=.10); e('tete', p(0, .10, -.05), (.24, .26, .20), k=.10)
    c('tete', p(0, .755, .06), p(0, .790, -.05), .040, .022, .06); c('tete', p(0, .48, -.20), p(0, .74, -.24), .13, .085, .07)
    for k in range(5): e('nuque', p(0, -.38-.10*k, .30-.075*k), (.055, .060, .075), k=.05)
    for s in (1, -1):
        c('tete', p(s*.05, .735, .150), p(s*.17, .715, .115), .050, .046, .09); c('tete', p(s*.17, .715, .115), p(s*.268, .56, .03), .046, .036, .08)
        c('tete', p(s*.310, .26, -.10), p(s*.235, .67, -.14), .036, .042, .05); c('tete', p(s*.235, .67, -.14), p(s*.085, .78, -.24), .042, .034, .07)
        e('tete-', p(s*.142, .835, .000), (.082, .095, .078), k=.05, s=-1); e('tete-', p(s*.40, .42, .10), (.090, .22, .16), k=.08, s=-1)
        e('tete-', p(s*.030, .87, -.150), (.020, .12, .062), k=.012, s=-1); e('tete-', p(s*.290, .50, -.27), (.085, .24, .095), k=.04, s=-1)
        for q in range(4): c('tete', p(s*(.085+.030*q), .795-.022*q, .062-.006*q), p(s*(.105+.026*q), .800-.030*q, -.075), .0075, .0065, .012)   # peau tendue en travers de l'orbite
    H = [(.215, .36), (.190, .60), (.135, .745), (.066, .82), (0, .835)]; arc = [(-x, y) for x, y in H]+H[-2::-1]
    for a, b in zip(arc, arc[1:]): c('tete', p(a[0], a[1], -.30), p(b[0], b[1], -.30), .044, .044, .035)
    e('tete-', p(0, .44, -.40), (.150, .36, .11), k=.03, s=-1)
    # gorge : fond ferme, parois tendues du crane a la machoire
    e('tete', p(0, -.02, -.32), (.22, .09, .26), k=.07); c('machoire', p(-.16, .06, -.52), p(.16, .06, -.52), .09, .09, .08)
    for s in (1, -1):
        c('machoire', p(s*.285, .20, -.12), p(s*.262, .16, -.43), .046, .052, .03)
        B = [(.262, .16, -.45), (.238, .44, -.62), (.172, .66, -.745), (.112, .79, -.800), (.135, .90, -.775)]; r = (.050, .046, .044, .036, .010)
        for k in range(4): c('machoire', p(s*B[k][0], *B[k][1:]), p(s*B[k+1][0], *B[k+1][1:]), r[k], r[k+1], .03)
        c('machoire', p(s*.18, .22, -.52), p(s*.12, .58, -.70), .050, .026, .05)
        for y, r0, d in ((.05, .050, .0), (.12, .045, .0), (.20, .036, -.01), (.275, .024, .02), (.335, .010, -.03), (.40, .015, .03), (.475, .007, -.02), (.55, .010, .02)): c('machoire', p(s*(.236-.05*max(y-.4, 0)), y, -.27), p(s*(.262-.14*max(y-.3, 0)), y+d, -.45-(y-.16)*.60), r0, r0*.8, .035)
    for q, (y, z) in enumerate(((.60, -.735), (.69, -.785), (.755, -.80))): c('machoire', p(-.15+.02*q, y, z), p(.15-.02*q, y+.015, z+.012), .010-.002*q, .008, .022)   # lambeaux entre les deux moities


def dents(rng):
    """Aiguilles sur deux rangs, dechaussees, longueurs tres inegales : (os, base, pointe, rayon)."""
    R = []; p = lambda x, y, z: O+V(x, -y, z); haut = [(.212, .34, -.325), (.188, .60, -.325), (.135, .745, -.325), (.066, .82, -.325), (0, .835, -.325)]; bas = [(.236, .42, -.585), (.172, .66, -.710), (.112, .79, -.770)]
    for os_, pts, sens, n, retrait, l0, l1 in (('tete', haut, -1, 31, 0., .09, .26), ('tete', haut, -1, 23, .055, .06, .15), ('machoire', bas, 1, 13, 0., .08, .24), ('machoire', bas, 1, 9, .05, .05, .13)):
        for cote_ in ((0,) if sens < 0 else (1, -1)):
            Q = np.array(pts); Q = np.r_[Q*[-1, 1, 1], Q[-2::-1]] if sens < 0 else Q*[cote_, 1, 1]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
            for t in np.linspace(.02, .98, n)+rng.uniform(-.010, .010, n):
                if rng.random() < .13: continue
                b = np.array([np.interp(t*s[-1], s, Q[:, i]) for i in range(3)]); b[:2] -= unit(np.r_[b[0], b[1]-.35])*retrait
                if os_ == 'machoire' and np.linalg.norm(p(*b)-PRISE) < .085: continue
                long = l0+(l1-l0)*rng.random()**1.8; fuite = rng.normal(0, .16, 2)*long; R.append((os_, p(*b), p(b[0]+fuite[0], b[1]+fuite[1]+.05*long, b[2]+sens*long), rng.uniform(.011, .017)+.028*long))
    return R


def distance(P, v):
    K, p, q, r, rb, *_ = P
    if K == 'c': d = q-p; t = np.clip((v-p)@d/(d@d), 0, 1); return np.linalg.norm(v-p-t[:, None]*d, axis=1)-(r+(rb-r)*t)
    w = (v-p)@r/q; k0 = np.linalg.norm(w, axis=1); return k0*(k0-1)/np.maximum(np.linalg.norm(w/q, axis=1), 1e-6)


def poids(v, L, flou=.045):
    best = {}
    for o, P in L:
        if o.endswith('-'): continue
        f = distance(P, v); best[o] = np.minimum(best.get(o, 9.), f)
    N = list(best); D = np.stack([best[n] for n in N]); w = np.exp(-np.clip(D-D.min(0), 0, 1)/flou)
    ordre = np.sort(w, 0)[-4]; w[w < ordre] = 0; return N, w/w.sum(0)


def maillage(L, h, lo=V(-3.6, -7.2, -1.6), hi=V(3.6, 7.8, 2.1)):
    import openvdb
    P = [p for _, p in L]; D, lo = champ(P, h, lo, hi); g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = g.convertToQuads(0.)
    return v*h+lo, q.astype(np.int64)


def relief(v, n, w, N):
    """Peau tendue, plis en travers des articulations, veines ; en metres le long de la normale."""
    fin = np.isin(np.array(N)[w.argmax(0)], ['tete', 'machoire']+[x for x in N if x[0] == 'd' and x[1].isdigit()]); a = np.where(fin, .5, 1.)
    veine = 1-np.abs(fbm(v*[1, .55, 1], 3.1, 3, 5))*9; tronc = lisse(1.1, .7, np.abs(v[:, 0])); pli = bruit(v*[.6, 3.4, .6], 5.5, 9)*tronc
    return a*(fbm(v, 2.6, 4, 2)*.026+fbm(v, 9., 3, 8)*.010+pli*.009+np.clip(veine, 0, 1)*.018)
