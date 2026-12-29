"""Petit demon de la faim des Faubourgs : blender -b -P presence_rongeur.py -- <dossier de sortie> [apercus 0|1] [pas de grille]
Ecrit Rongeur.fbx (bete, os, clips Ronge, Leve, File) et RongeurProie.fbx (tas de chair fixe, meme origine).
Repere : x lateral, -y devant, z haut, metres ; z = 0 est l'appui, origine sous le bassin."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import rodeur_corps as rc
from forme import bruit, fbm, lisse, rot

V, unit = rc.V, rc.unit
X, Y, Z = np.eye(3)
IPS = 30
TRIS_CORPS, TRIS_PROIE, PAS = 10650, 1300, .0052
FLOU = .015                      # largeur du melange des poids entre deux os
K = .36                          # tete du demon des Paludes ramenee a la taille du petit
COL = np.array([(0, .20, .385), (0, .02, .490), (0, -.17, .540), (0, -.36, .525), (0, -.52, .480), (0, -.64, .475), (0, -.76, .500)])
O = COL[6]
EPAULE, COUDE, POIGNET = V(.165, -.480, .455), V(.300, -.400, .270), V(.250, -.600, .118)
HANCHE, GENOU, CHEVILLE, PLANTE, ORTEIL = V(.095, .200, .360), V(.285, -.030, .345), V(.240, .215, .130), V(.258, .070, .028), V(.268, -.045, .012)
AV = unit(V(0, -.90, -.42)); BAS = unit(V(0, .42, -.90)); LAT = np.cross(BAS, AV)     # main : vers les doigts, vers la paume, cote du pouce
DOIGTS = [(.030, .180, .35), (.002, .205, .05), (-.026, .175, -.30)]                  # ecart lateral, longueur, ouverture
GUEULE = V(0, -.62*K*1.06, -.44*K)                                                    # point de prise entre les dents, repere de la tete
CHAINE = 4; MAILLE = .080                                                             # lambeau de chair pris dans la gueule
VITESSE = 3.2                                                                         # m/s, clip File


# --- squelette
def doigts():
    """Trois longs doigts puis le pouce : trois points chacun."""
    R = []
    for l, L, o in DOIGTS: p = POIGNET+AV*.078+LAT*l; d = unit(AV+LAT*o-BAS*.10); q = p+d*L*.50; R.append([p, q, q+unit(d+BAS*.75)*L*.50])
    p = POIGNET+AV*.030+LAT*.034; q = p+unit(AV*.55+LAT*.8+BAS*.1)*.060; R.append([p, q, q+unit(AV+BAS*.55+LAT*.2)*.062]); return R


def lambeau_repos():
    return [O+GUEULE+V(0, 0, -MAILLE*j) for j in range(CHAINE+1)]


def os_repos():
    """nom -> (parent, tete, bout)"""
    B = dict(racine=(None, V(0, .30, .05), V(0, .20, .05)), bassin=('racine', COL[0], COL[1]), rein=('bassin', COL[1], COL[2]), dos=('rein', COL[2], COL[3]), cage=('dos', COL[3], COL[4]), cou=('cage', COL[4], COL[5]), nuque=('cou', COL[5], COL[6]),
             tete=('nuque', O, O+V(0, -.30, .03)), machoire=('tete', O+V(0, -.075, -.055), O+V(0, -.28, -.27)), ventre=('rein', V(0, -.02, .42), V(0, -.05, .20)))
    for c, s in (('G', 1), ('D', -1)):
        m = lambda p: p*[s, 1, 1]
        B['clavicule'+c] = ('cage', m(V(.04, -.44, .50)), m(EPAULE)); B['bras'+c] = ('clavicule'+c, m(EPAULE), m(COUDE)); B['avant'+c] = ('bras'+c, m(COUDE), m(POIGNET)); B['main'+c] = ('avant'+c, m(POIGNET), m(POIGNET+AV*.078))
        for i, P in enumerate(doigts()):
            for j in range(2): B[f'd{i}{j}{c}'] = ('main'+c if j == 0 else f'd{i}0{c}', m(P[j]), m(P[j+1]))
        B['cuisse'+c] = ('bassin', m(HANCHE), m(GENOU)); B['jambe'+c] = ('cuisse'+c, m(GENOU), m(CHEVILLE)); B['pied'+c] = ('jambe'+c, m(CHEVILLE), m(PLANTE)); B['orteils'+c] = ('pied'+c, m(PLANTE), m(ORTEIL))
    P = lambeau_repos()
    for j in range(CHAINE): B[f'lambeau{j}'] = ('racine', P[j], P[j+1])
    return B


B = os_repos()
COLONNE = ['bassin', 'rein', 'dos', 'cage', 'cou', 'nuque']


# --- volumes
COTES = 7; FIN_COTE = [2.70, 2.75, 2.75, 2.65, 2.25, 1.80, 1.40]


def cote(i, a, s):
    """Point de la cote i a l'angle a, de l'echine (0) au sternum (pi)."""
    y = -.505+.058*i; z = float(np.interp(-y, -COL[:, 1], COL[:, 2])); W = np.interp(i, [0, 2, 4, 6], [.100, .150, .168, .158]); D = np.interp(i, [0, 2, 4, 6], [.092, .125, .128, .110])
    return V(s*W*np.sin(a)**.85, y+.045*np.sin(a*.5)-.055*max(a-1.7, 0), z-.030-D*(1-np.cos(a)))


def tronc(c, e):
    t, T = np.linspace(0, 1, 7), np.linspace(0, .97, 19); P = np.stack([np.interp(T, t, COL[:, i]) for i in range(3)], 1)
    for i in range(18):
        o = COLONNE[min(int(T[i]*6), 5)]; d = unit(P[i+1]-P[i]); h = np.cross(X, d); h = h if h[2] > 0 else -h; cou = T[i] > .68; q = -.030 if cou else -.038
        c(o, P[i]+h*q, P[i+1]+h*q, .043 if cou else .047, .043 if cou else .047, .025); H = .034 if cou else .046+.010*np.sin(T[i]*9)
        c(o, P[i]-h*.01, P[i]+h*H+V(0, .016, 0), .017, .0085, .012)                       # epine de la vertebre, couchee vers l'arriere
        for s in (1, -1): c(o, P[i]-h*.010, P[i]-h*.018+V(s*.052, 0, 0), .014, .011, .015)
    # bassin decharne, coccyx en moignon
    e('bassin', (0, .20, .335), (.085, .095, .070), .03)
    for s in (1, -1): c('bassin', (s*.030, .265, .375), (s*.128, .105, .425), .026, .022, .02); c('bassin', (s*.128, .105, .425), (s*.120, .055, .375), .022, .015, .02)
    Q = [V(0, .27, .36), V(0, .325, .345), V(.006, .375, .318), V(.012, .415, .283)]
    for a, b, r0, r1 in zip(Q, Q[1:], (.030, .023, .016), (.023, .016, .007)): c('bassin', a, b, r0, r1, .014); c('bassin', a, a+V(0, .018, .032), .011, .006, .008)
    # ventre gonfle, tendu, nombril absent : une panse de bete, basse et portee en avant
    e('ventre', (0, -.045, .300), (.158, .190, .160), .035); e('ventre', (.018, .040, .255), (.125, .125, .115), .05); c('rein', (0, .04, .43), (0, -.20, .47), .075, .070, .04)
    # cage a jour
    e('dos', (0, -.27, .44), (.055, .13, .060), .03); e('cage', (0, -.42, .42), (.045, .09, .055), .03); L = {}; g = np.random.default_rng(5)
    for i in range(COTES):
        o = 'cage' if i < 3 else 'dos'
        for s in (1, -1):
            A = np.linspace(.16, FIN_COTE[i], 11); L[i, s] = Q = [cote(i, a, s) for a in A]
            for j in range(10): r = .0125+.0022*np.sin(j*2.3+i*1.7+s); c(o, Q[j], Q[j+1], r, r, .007)
            if (i, s) in ((2, 1), (4, -1)): c(o, Q[-1], Q[-1]+V(s*.02, -.012, -.045), .011, .003, .005)
            elif i < 4: c(o, Q[-1], (0, Q[-1][1], Q[-1][2]+.004), .012, .012, .012)
            for j in range(10): # peau collee entre les cotes, trouee vers le bas
                if i and A[j] < .62+.30*np.sin(i*2.1+s) and g.random() > .10: a, b = (Q[j]+L[i-1, s][j])/2, (Q[j+1]+L[i-1, s][j+1])/2; n = V(a[0], 0, a[2]-.42)*.05; c(o, a-n, b-n, .012, .012, .020)
    for i in range(3): c('cage', V(0, cote(i, 3, 1)[1], cote(i, FIN_COTE[i], 1)[2]), V(0, cote(i+1, 3, 1)[1], cote(i+1, FIN_COTE[i+1], 1)[2]), .017, .015, .014)
    # cou : tendons et trachee
    for s in (1, -1): c('cou', (s*.030, -.50, .40), (s*.052, -.68, .425), .014, .014, .014); c('nuque', (s*.052, -.68, .425), (s*.070, -.775, .455), .014, .017, .014); c('cou', (s*.095, -.46, .505), (s*.045, -.70, .505), .018, .015, .02)
    c('cou', (0, -.49, .395), (0, -.66, .405), .025, .024, .018); c('nuque', (0, -.66, .405), (0, -.77, .425), .024, .026, .02)


def membres(c, e):
    for o, s in (('G', 1), ('D', -1)):
        m = lambda p: np.asarray(p)*[s, 1, 1]; E, C, P = m(EPAULE), m(COUDE), m(POIGNET); cl, b, a, h = 'clavicule'+o, 'bras'+o, 'avant'+o, 'main'+o
        # omoplate en lame saillante, clavicule
        c(cl, m((.055, -.34, .560)), m((.150, -.46, .500)), .015, .022, .018); c(cl, m((.055, -.34, .560)), m((.070, -.45, .535)), .014, .015, .018); e(cl, m((.095, -.405, .515)), (.050, .065, .020), .02); c(cl, m((.030, -.525, .400)), m((.150, -.500, .430)), .013, .014, .012)
        d = C-E; n = unit(np.cross(d, P-C)); u = unit(np.cross(n, d)); e(b, E, (.040, .040, .042), .02); c(b, E, C, .017, .017, .01)
        for i in range(5): # muscles secs vrilles autour de l'os
            t = np.linspace(.02, .96 if i != 3 else .5, 6); g = i*2*np.pi/5+.8*t; r = .019+.019*np.sin(np.pi*np.clip(t*1.15, 0, 1))**.8; Q = [E+d*x+(np.cos(y)*u+np.sin(y)*n)*z for x, y, z in zip(t, g, r)]
            for j in range(5): c(b, Q[j], Q[j+1], .0075+.008*np.sin(np.pi*t[j]), .0075+.008*np.sin(np.pi*t[j+1]), .006)
        for q in (1, -1): e(a, C+n*q*.018, (.027, .026, .026), .012)
        c(a, C, C-unit(P-C)*.030-u*.012, .020, .010, .012); f = P-C; q = unit(np.cross(n, f))
        for w, r in ((.020, .0145), (-.019, .0130)): Q = [C+f*t+n*w*(1+.55*np.sin(np.pi*t)) for t in np.linspace(0, 1, 5)]; [c(a, Q[i], Q[i+1], r, r, .008) for i in range(4)]
        c(a, C+f*.05+q*.014, C+f*.50+q*.018, .024, .010, .012); c(a, C+f*.05-q*.012, C+f*.55-q*.014, .021, .009, .012); c(a, C, P, .013, .013, .014); e(h, P, (.029, .024, .024), .012)
        # main large, doigts plus longs que la paume, griffes
        A, K_, G = m(AV), m(BAS), m(LAT); c(h, P, P+A*.070, .026, .030, .016); D = doigts()
        for i, F in enumerate(D):
            F = [m(x) for x in F]; r = (.0150, .0158, .0145, .0165)[i]; c(h, P+A*.01, F[0], .015, .016, .012); c(h, P+A*.012-K_*.018, F[0]-K_*.013, .0062, .0062, .005)
            e(f'd{i}0{o}', F[0]-K_*.004, (r*1.25,)*3, .008); c(f'd{i}0{o}', F[0], F[1], r, r*.86, .007); e(f'd{i}1{o}', F[1]-K_*.002, (r*1.16,)*3, .006); t = unit(F[2]-F[1]); c(f'd{i}1{o}', F[1], F[2]-t*.02, r*.88, r*.72, .007); c(f'd{i}1{o}', F[2]-t*.028, F[2]+t*.026+A*.006, r*.62, .0022, .003)
        # patte arriere de bete : cuisse courte, jarret haut, pied allonge
        H, G_, T, Pl, Or = m(HANCHE), m(GENOU), m(CHEVILLE), m(PLANTE), m(ORTEIL); q_, j_, p_ = 'cuisse'+o, 'jambe'+o, 'pied'+o; d = G_-H; f = T-G_
        e(q_, H+d*.04, (.058, .058, .058), .03); c(q_, H+d*.06, G_, .046, .026, .02); c(q_, H+d*.10+V(0, .012, .024), H+d*.72+V(0, 0, .016), .040, .020, .018); c(q_, H+d*.12-V(0, 0, .030), H+d*.78-V(0, 0, .014), .036, .018, .018); e(j_, G_, (.037, .037, .035), .015); c(j_, G_-unit(f)*.01, G_+unit(d)*.022, .022, .014, .012)
        c(j_, G_, T, .0215, .0175, .012); c(j_, G_+f*.08+V(0, .024, -.004), G_+f*.62+V(0, .010, 0), .025, .010, .014); c(j_, G_+f*.40+V(0, .016, 0), T+V(0, .026, .004), .008, .010, .010); e(j_, T, (.025, .027, .026), .01); c(p_, T, T+V(0, .030, .010), .019, .010, .010)
        c(p_, T, Pl, .020, .024, .014)
        for i in range(3):
            w = V(s*(-.030+.030*i), 0, 0); k_ = Pl+w*.7+V(0, 0, .002); z = Or+w*1.5+V(0, -.012*(i == 1), 0); c(p_, T+w*.4, k_, .010, .012, .010); e('orteils'+o, k_, (.0165, .0165, .0155), .008); c('orteils'+o, k_, z, .0135, .0105, .007); c('orteils'+o, z, z+V(0, -.030, -.010), .0085, .0022, .004)


def vers_tete(p):
    """Repere de la grande tete vers la petite : museau allonge, voute du crane rabattue et tiree vers l'arriere."""
    q = np.asarray(p, float)-rc.O; h = max(q[2]-.05, 0); return O+V(q[0], q[1]*1.06+max(q[1]+.1, 0)*.22, q[2]-h*.34)*K


def tete(c, e):
    """Crane du demon des Paludes a l'echelle K, rayons minces portes a ce que la grille sait mailler."""
    mince = .0052
    rc.tete(lambda o, a, b, ra, rb, k=.08: c(o, vers_tete(a), vers_tete(b), max(ra*K, mince), max(rb*K, mince*.8), k*K), lambda o, p, r, R=None, k=.08, s=1: e(o, vers_tete(p), np.asarray(r)*K*[1, 1.08, .80 if p[2]-rc.O[2] > .1 else 1], k*K, s))
    for s in (1, -1): e('tete-', O+V(s*.128, -.035, .060), (.026, .095, .050), .045, -1)                         # tempes creuses
    for a, b in ((V(0, -.235, .115), V(0, -.13, .150)), (V(0, -.13, .150), V(0, .02, .150)), (V(0, .02, .150), V(0, .13, .110))): c('tete', O+a, O+b, .009, .008, .022)   # crete du crane
    for s in (1, 0, -1): c('nuque', O+V(s*.030, -.030, -.175), V(s*.018, -.600, .398), .016, .013, .028)               # peau du gosier, de la machoire au cou


BOUCHERIE = [(V(.052, -1.000, .300), .10), (V(-.060, -.985, .285), .13), (V(.070, -.930, .285), .07), (V(-.040, -1.030, .330), .06)]   # debris pendus a la machoire


def debris():
    """Chair arrachee restee sur la bete : (os, a, b, ra, rb)."""
    R = []; g = np.random.default_rng(12)
    for p, l in BOUCHERIE:
        for q in range(3): m = p+g.normal(0, .007, 3)+V(0, 0, -l*.33*(q+1)); R.append(('machoire', p+V(0, 0, -l*.33*q), m, .0125-.002*q, .0105-.0025*q)); p = p if q < 2 else p
    for i, a, s in ((1, 1.7, 1), (2, 2.2, -1), (3, 1.5, 1), (3, 2.0, -1), (4, 1.6, -1)):
        o = 'cage' if i < 3 else 'dos'; p = cote(i, a, s); l = g.uniform(.03, .06); R.append((o, p, p+V(s*.008, 0, -l*.6), .013, .012)); R.append((o, p+V(s*.008, 0, -l*.6), p+V(s*.004, .006, -l*1.4), .012, .004))
    return R


def volumes():
    L = []
    def c(o, a, b, ra, rb, k=.02): L.append((o, ('c', V(*a), V(*b), ra, rb, k, 1)))
    def e(o, p, r, k=.02, s=1): L.append((o, ('e', V(*p), V(*r), np.eye(3), 0, k, s)))
    tronc(c, e); membres(c, e); tete(c, e)
    for o, a, b, ra, rb in debris(): c(o, a, b, ra, rb, .004)
    return L


PLAIES = [(V(-.09, -.40, .54), .055), (V(.11, -.24, .53), .060), (V(.16, .02, .37), .050), (V(-.14, -.10, .37), .058), (V(.20, -.44, .37), .040), (V(-.19, .08, .37), .050), (V(.05, .25, .39), .042), (V(-.24, .14, .22), .035), (V(.045, -.80, .665), .045), (V(-.085, -.70, .60), .040), (V(-.06, .10, .19), .050)]


def etats(v):
    """Chair a vif (0 a 1, limite .5), sang (0 a 1), enfoncement en metres."""
    a = np.zeros(len(v)); creux = np.zeros(len(v)); bord = fbm(v, 14., 3, 14)*.45; ax = np.abs(v[:, 0]); w = v.copy(); w[:, 0] = ax
    for p, r in PLAIES: m = np.clip(.5+(r*(1+bord)-np.linalg.norm(v-p, axis=1))/.032, 0, 1); a = np.maximum(a, m); creux = np.maximum(creux, .0075*lisse(.45, .85, m)-.003*np.exp(-((m-.34)/.13)**2))
    for _, A, C, ra, rb in debris(): d = C-A; t = np.clip((v-A)@d/(d@d), 0, 1); a = np.maximum(a, np.clip(1.5-(np.linalg.norm(v-A-t[:, None]*d, axis=1)-(ra+(rb-ra)*t))/.010, 0, 1))
    t = np.clip((w-COUDE)@(POIGNET-COUDE)/((POIGNET-COUDE)@(POIGNET-COUDE)), 0, 1); bras = np.linalg.norm(w-COUDE-t[:, None]*(POIGNET-COUDE), axis=1) < .075; sang = np.where(bras, lisse(.12, .52, t+bord*.5), 0.); sang = np.where((v[:, 1] < -.56) & (v[:, 2] < .19) & (ax > .13), 1, sang)
    g = (v-O)/K; coulure = np.clip(bruit(v*[1, .16, 1], 46., 21), 0, 1)*.34; museau = lisse(.16, .50, -g[:, 1]+bord*.45+coulure-np.clip(g[:, 2]+.10, 0, 1)*2.1); sang = np.maximum(sang, np.where(ax < .16, museau, 0)); gorge = np.exp(-(np.linalg.norm((v-V(0, -.60, .40))/[.06, .14, .07], axis=1))**2*.8)*(1+bord); return a, np.clip(np.maximum(sang, gorge*.9), 0, 1), -creux


def relief(v, w, N):
    """Peau tendue, plis de l'echine, veines du ventre, en metres le long de la normale."""
    n = np.array(N); fin = np.isin(n[w.argmax(0)], ['tete', 'machoire']+[x for x in N if x[0] == 'd' and x[1].isdigit()]); panse = w[N.index('ventre')]
    veine = np.clip(1-np.abs(fbm(v*[1, .7, 1], 8.5, 3, 5))*8, 0, 1); pli = bruit(v*[.6, 3.2, .6], 17., 9)*(np.abs(v[:, 0]) < .12)*(1-panse)
    crane = lisse(O[2]+.03, O[2]+.08, v[:, 2])*lisse(-.55, -.68, v[:, 1]); suture = np.clip(1-np.abs(fbm(v*[1, .55, 1]+3, 11., 3, 23))*11, 0, 1)*crane; return suture*.0042-crane*fbm(v, 6., 3, 41)*.006+np.where(fin, .45, 1.)*(fbm(v, 8., 4, 2)*.0068*(1-.6*panse)+fbm(v, 28., 3, 8)*.0026+pli*.0028+veine*(.0028+.0030*panse))


# --- maillage
def allege(v, q, n, bouge=None, groupe=None):
    """Quads -> triangles, n au plus ; rend aussi le maillage fin. groupe(v) : part de detail a garder, 0 a 1."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update(); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    if bouge: v = bouge(v, normales(v, t))
    me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update(); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min((n-6)/(2*len(q)), 1)
    if groupe is not None:
        g = o.vertex_groups.new(name='g'); w = np.round(groupe(v), 1)
        for x in np.unique(w): g.add(np.where(w == x)[0].tolist(), float(x), 'REPLACE')
        m.vertex_group = 'g'; m.vertex_group_factor = GROUPE_FORCE; m.invert_vertex_group = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); a = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o)
    return a, dehors(a, f), v, dehors(v, t)


GROUPE_FORCE = 1.6


def dehors(v, f):
    t = v[f]; return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def normales_fines(v, f, V_, F_, arbre, rayon=2):
    """Normales du maillage fin, un peu lissees, reportees au plus proche ; replis sur la normale legere si elles s'opposent."""
    N = normales(V_, F_)
    for _ in range(rayon): # lissage par triangle
        t = N[F_].mean(1); M = np.zeros_like(N); [np.add.at(M, F_[:, i], t) for i in range(3)]; N = M/(np.linalg.norm(M, axis=1)[:, None]+1e-12)
    L = normales(v, f); R = L.copy()
    for i, p in enumerate(v):
        _, _, k, _ = arbre.find_nearest(Vector(p))
        if k is not None: n = N[F_[k]].mean(0); R[i] = n if n@L[i] > .35 else L[i]
    return R/(np.linalg.norm(R, axis=1)[:, None]+1e-12)


def occlusion(v, n, A, portee=.45, rayons=28):
    rng = np.random.default_rng(1); D = rng.normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.zeros(len(v))
    for i in range(len(v)):
        p = Vector(v[i]+n[i]*.006); k = 0
        for d in D: d = d if d@n[i] > 0 else -d; k += A.ray_cast(p, Vector(d), portee)[0] is None
        R[i] = k/rayons
    return R


def lambeau():
    """Bande de chair dechiree, coupe aplatie et vrillee : sommets, triangles, poids sur la chaine."""
    P = np.array(lambeau_repos()); n, k = 11, 6; t = np.linspace(-.06, 1.02, n); g = np.random.default_rng(8); S = []
    for i, x in enumerate(t):
        c = P[0]+(P[-1]-P[0])*x+V(.010*np.sin(x*7), .008*np.cos(x*9), 0); l = (.026+.012*np.sin(x*8+1)+g.uniform(-.004, .004))*(1-.75*lisse(.8, 1.02, x)); a = np.linspace(0, 2*np.pi, k+1)[:-1]+x*2.2; e_ = .0095+.004*np.sin(x*13); u, w = V(np.cos(x*1.9), np.sin(x*1.9), 0), V(-np.sin(x*1.9), np.cos(x*1.9), 0)
        S += [c+u*np.cos(b)*l*g.uniform(.85, 1.15)+w*np.sin(b)*e_*g.uniform(.8, 1.2) for b in a-x*2.2]
    S = np.array(S); F = [f for i in range(n-1) for j in range(k) for f in ((i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k), (i*k+j, (i+1)*k+(j+1) % k, (i+1)*k+j))]; F += [(0, j+1, j) for j in range(1, k-1)]+[((n-1)*k, (n-1)*k+j, (n-1)*k+j+1) for j in range(1, k-1)]
    W = []
    for x in np.repeat(t, k): u = np.clip(x*CHAINE-.5, 0, CHAINE-1); i = min(int(u), CHAINE-2); W.append({f'lambeau{i}': 1-(u-i), f'lambeau{i+1}': u-i})
    return S, dehors(S, np.array(F)), W


def dent(b, p, r):
    """Aiguille courbe a quatre pans : 9 sommets, 12 triangles."""
    d = p-b; x = unit(np.cross(d, V(0, .3, 1.))); y = unit(np.cross(d, x)); A = [b+d*u+y*np.linalg.norm(d)*.07*np.sin(u*np.pi)+r*e_*(np.cos(t)*x+np.sin(t)*y) for u, e_ in ((-.25, 1.), (.45, .72)) for t in np.arange(4)*np.pi/2]
    F = [t for j in range(4) for t in ((j, (j+1) % 4, 4+(j+1) % 4), (j, 4+(j+1) % 4, 4+j))]+[(4+j, 4+(j+1) % 4, 8) for j in range(4)]; A = np.array(A+[p]); return A, dehors(A, np.array(F))


def rangs():
    """Dents des deux rangs, une sur deux environ : (os, base, pointe, rayon)."""
    g = np.random.default_rng(31); D = rc.dents(np.random.default_rng(3)); R = []
    for i, (o, b, p, r) in enumerate(D):
        long = np.linalg.norm(p-b)
        if long < .075 or (i % 3 == 2 and long < .16): continue
        p = b+(p-b)*g.uniform(1.0, 1.35); R.append((o, vers_tete(b), vers_tete(p), max(r*K*1.25, .0056)))
    return R


class Lot:
    """Accumule sommets, triangles, normales, poids et genre des morceaux."""
    def __init__(self): self.v, self.f, self.n, self.w, self.c, self.ao, self.t = [], [], [], [], [], [], 0
    def __call__(self, v, f, n, w, c, ao): self.v.append(v); self.f.append(f+self.t); self.n.append(n); self.w.extend(w); self.c.append(c); self.ao.append(ao); self.t += len(v)
    def tout(self): return *map(np.concatenate, (self.v, self.f, self.n, self.c, self.ao)), self.w


def genre(v, n, bases):
    """Canaux du shader : dent, boyau, interieur, chair a vif ; puis facteur d'ombre du sang."""
    a, sang, _ = etats(v); c = np.zeros((len(v), 4)); g = (v-O)/K*[1, -1/1.06, 1]; gorge = np.exp(-(((g-[0, .36, -.44])/[.21, .42, .22])**2).sum(1)*1.1)*1.3; pres = np.abs(g).max(1) < 1.2; gencive = np.zeros(len(v))
    if len(bases): gencive[pres] = np.exp(-(np.sqrt(((v[pres][:, None]-bases[None])**2).sum(-1)).min(1)/(.05*K))**2)
    axe = np.stack([np.zeros(len(v)), v[:, 1], np.full(len(v), .415)], 1); r = v-axe; l = np.linalg.norm(r, axis=1); vers = -(n*r).sum(1)/(l+1e-6); dedans = np.where((v[:, 1] > -.56) & (v[:, 1] < -.12) & (np.abs(v[:, 0]) < .19) & (v[:, 2] > .24), np.clip(vers*1.6, 0, .8), 0)
    c[:, 2] = np.clip(np.maximum.reduce([gorge, gencive*.9, dedans]), 0, 1); noir = lisse(.30, .62, sang+.22*bruit(v, 30., 4)); c[:, 2] = np.maximum(c[:, 2], .85*noir); c[:, 3] = np.maximum(a, sang*.26); return c, 1-.74*noir   # sang noir : interieur sombre et ombre forte


def construit(h):
    L = volumes(); P = [p for _, p in L]; D, lo = rc.champ(P, h, V(-.46, -1.24, -.05), V(.46, .47, .78)); import openvdb
    g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = g.convertToQuads(0.); v = v*h+lo; q = principal(v, q.astype(np.int64)); u, q = np.unique(q, return_inverse=True); v = v[u]; q = q.reshape(-1, 4)
    def bouge(v, n): N, w = rc.poids(v, L, FLOU); return v+n*(relief(v, w, N)+etats(v)[2])[:, None]
    dents_ = rangs(); fixe = 12*len(dents_); bande = lambeau(); fixe += len(bande[1])
    garde = lambda v: np.clip(.1+.8*lisse(-.62, -.80, v[:, 1])*(v[:, 2] > .16)+.4*(np.abs(v[:, 0]) > .2)*(v[:, 2] < .15), 0, .9)   # tete et mains gardent plus de triangles
    v, f, vf, ff = allege(v, q, TRIS_CORPS-fixe, bouge, garde); arbre = BVHTree.FromPolygons(vf.tolist(), ff.tolist()); v = np.array([arbre.find_nearest(Vector(p))[0][:] for p in v]); n = normales_fines(v, f, vf, ff, arbre); N, w = rc.poids(v, L, FLOU); M = Lot()   # la reduction laisse parfois un sommet loin de la surface
    bases = np.array([b for _, b, *_ in dents_]); c, ombre = genre(v, n, bases); M(v, f, n, [{b: w[i, k] for i, b in enumerate(N) if w[i, k] > .02} for k in range(len(v))], c, occlusion(v, n, arbre)*ombre)
    for o, b, p, r in dents_: a, t = dent(b, p, r); M(a, t, normales(a, t), [{o: 1.}]*9, np.tile([1., 0, 0, 0], (9, 1)), np.repeat([.30, .60, 1.], [4, 4, 1]))
    a, t, w = bande; M(a, t, normales(a, t), w, np.tile([0, 0, 0, 1.], (len(a), 1)), .55+.3*(bruit(a, 40., 3)*.5+.5)); return M


def principal(v, q):
    """Garde les composantes de plus de 400 quads : les miettes de grille disparaissent."""
    p = np.arange(len(v))
    while True:
        m = p[q].min(1); s = p.copy(); [np.minimum.at(s, q[:, i], m) for i in range(4)]; s = s[s]
        if (s == p).all(): break
        p = s
    k = np.bincount(p[q[:, 0]], minlength=len(v)); return q[k[p[q[:, 0]]] > 400]


# --- la proie : chair du colosse mise au jour, fixe
PROIE = V(0, -.80, 0)


def proie(h=.009):
    """Tas de chair creuse par les morsures : muscles en faisceaux, boyau, deux os casses."""
    g = np.random.default_rng(17); L = []; boyaux = []; os_ = []
    c = lambda a, b, ra, rb, k: L.append(('c', np.asarray(a, float), np.asarray(b, float), ra, rb, k, 1)); L.append(('e', PROIE+V(0, -.02, -.075), V(.26, .23, .125), np.eye(3), 0, .02, 1)); L.append(('e', PROIE+V(.10, -.10, -.03), V(.15, .13, .095), np.eye(3), 0, .04, 1)); L.append(('e', PROIE+V(-.13, .02, -.04), V(.13, .15, .09), np.eye(3), 0, .04, 1))
    for i in range(15): # faisceaux dechires, dresses au bord de la plaie
        a = i*2*np.pi/15+g.normal(0, .35); r = g.uniform(.10, .22); d = V(np.cos(a), np.sin(a), 0); p = PROIE+d*r+V(0, 0, -.02); q = p+d*g.uniform(-.01, .09)+V(g.normal(0, .025), g.normal(0, .025), g.uniform(.03, .115)); c(p-d*.03, q, g.uniform(.022, .046), g.uniform(.010, .022), .014); c(q, q+d*g.uniform(.02, .05)-V(0, 0, g.uniform(.0, .03)), .013, .005, .006)
    for i in range(9): a = g.uniform(0, 6.28); d = V(np.cos(a), np.sin(a), 0); p = PROIE+d*g.uniform(.18, .27)+V(0, 0, -.02); c(p, p+d*g.uniform(.05, .11)+V(0, 0, -g.uniform(.03, .06)), g.uniform(.022, .036), .010, .015)
    t = np.linspace(0, 1, 11); Q = [PROIE+V(-.20+.20*x+.05*np.sin(x*9), -.13-.10*np.sin(x*3.1), .035+.018*np.sin(x*12)) for x in t]
    for a, b in zip(Q, Q[1:]): c(a, b, .018, .018, .003); boyaux.append((a, b, .018))
    for a, b, r in ((V(.15, -.96, -.02), V(.235, -.995, .115), .016), (V(-.21, -.70, -.02), V(-.30, -.655, .075), .013)): c(a, b, r, r*.75, .004); os_.append((a, b, r))
    L.append(('e', PROIE+V(0, 0, .075), V(.095, .095, .045), np.eye(3), 0, .03, -1)); D, lo = rc.champ(L, h, V(-.45, -1.28, -.22), V(.45, -.38, .20)); import openvdb
    G = openvdb.FloatGrid(3*h); G.copyFromArray(np.ascontiguousarray(np.clip(D, -3*h, 3*h))); v, q = G.convertToQuads(0.); v = v*h+lo; v, f, vf, ff = allege(v, q.astype(np.int64), TRIS_PROIE, lambda v, n: v+n*(fbm(v*[1, 1, .6], 9., 4, 3)*.020-np.abs(bruit(v*[1.6, .5, 1], 24., 6))*.012+.008)[:, None]); arbre = BVHTree.FromPolygons(vf.tolist(), ff.tolist()); n = normales_fines(v, f, vf, ff, arbre)
    pres = lambda S: np.min([np.linalg.norm(v-a-np.clip((v-a)@(b-a)/((b-a)@(b-a)), 0, 1)[:, None]*(b-a), axis=1)-r for a, b, r in S], 0)
    r = np.linalg.norm((v-PROIE)[:, :2], axis=1); col = np.zeros((len(v), 4)); col[:, 1] = .42*(pres(boyaux) < .008); col[:, 0] = 1.*(pres(os_) < .006); col[:, 2] = .75*np.exp(-(r/.075)**2); col[:, 3] = np.clip(1.15-lisse(.20, .30, r)*.75, 0, 1); M = Lot(); M(v, f, n, [], col, occlusion(v, n, arbre)*(1-.45*lisse(.20, .30, r))); return M


# --- mouvements
def courbe(t, cles):
    """Hermite monotone : pas de depassement entre deux cles."""
    T, Y_ = np.array([c[0] for c in cles], float), np.array([c[1] for c in cles], float).reshape(len(cles), -1); h = np.diff(T)[:, None]; d = np.diff(Y_, axis=0)/h; m = np.zeros_like(Y_)
    a, b = d[:-1], d[1:]; ok = a*b > 0; m[1:-1] = np.where(ok, 2*a*b/np.where(ok, a+b, 1), 0); t = np.clip(t, T[0], T[-1]); i = min(np.searchsorted(T, t, 'right')-1, len(T)-2); u = (t-T[i])/h[i, 0]
    r = (2*u**3-3*u**2+1)*Y_[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*Y_[i+1]+(u**3-u*u)*h[i]*m[i+1]; return r if len(r) > 1 else float(r[0])


def base(d, n):
    d = unit(d); s = unit(np.cross(d, n)); return np.stack([s, d, np.cross(s, d)], 1)


DG = np.pi/180
MORSURE = PROIE+V(0, 0, .040)                          # ou les dents prennent la chair
APPUI_MAIN, APPUI_PIED = V(.205, -.655, .100), V(.265, .085, .024)
D_RONGE, D_LEVE, D_FILE = 5., 4., .8                   # durees en secondes
RUPTURE = 2.72                                         # la chair cede


def mains_plantees():
    P = {}
    for c, s in (('G', 1), ('D', -1)): P['main'+c] = (APPUI_MAIN*[s, 1, 1], V(-s*.16, -.90, -.42), V(0, .42, -.90), V(s*.85, .35, .30)); P['flex'+c] = 16; P['pied'+c] = (APPUI_PIED*[s, 1, 1], 0., V(s*.75, -.65, .35))
    return P


def ronge(t):
    k = lambda *c: courbe(t, c); effort = k((0, 0), (1.05, 0), (1.7, .6), (RUPTURE, 1), (RUPTURE+.07, 0), (5, 0)); trem = effort*np.sin(t*41)*.006; croc = k((0, 0), (.12, 1), (.30, .1), (.45, 1), (.62, .2), (.78, 1), (1.1, 1), (5, 1))
    P = mains_plantees(); b0 = MORSURE
    P['bassin'] = V(k((0, 0), (1.2, .0), (2., .022), (RUPTURE, -.018), (3.2, -.01), (5, 0)), k((0, .105), (.9, .10), (1.6, .175), (RUPTURE, .195), (RUPTURE+.16, .215), (3.4, .15), (4.4, .13), (5, .105)), k((0, .352), (.9, .345), (1.7, .295), (RUPTURE, .272), (RUPTURE+.16, .262), (3.4, .335), (4.3, .350), (5, .352)))+V(trem*.6, trem, 0)
    P['bouche'] = courbe(t, ((0, b0), (.45, b0+V(0, 0, -.006)), (1.05, b0), (1.6, b0+V(.01, .070, .120)), (2.2, b0+V(-.015, .115, .205)), (RUPTURE, b0+V(.015, .145, .270)), (RUPTURE+.13, V(.03, -.70, .450)), (3.05, V(.02, -.745, .375)), (4.05, V(-.01, -.735, .385)), (4.30, V(0, -.725, .425)), (4.72, V(0, -.785, .19)), (5, b0)))+V(trem*1.4, 0, trem)
    mache = 0. if t < 3. else np.maximum(np.sin((t-3.)*2*np.pi*2.6), -.2)*lisse(3., 3.15, t)*lisse(4.15, 4.0, t); secousse = np.sin((t-.40)*2*np.pi*2.4)*lisse(.40, .55, t)*lisse(1.15, 1.0, t)
    P['tete'] = (k((0, -58), (1.05, -60), (1.7, -44), (RUPTURE, -26), (RUPTURE+.13, 16), (3.05, 4), (3.9, 6), (4.12, 30), (4.38, 26), (4.72, -36), (5, -58))+2.5*mache+croc*0, 15*secousse+k((0, 0), (1.05, 0), (1.7, 9), (2.2, -9), (RUPTURE, 10), (3, -4), (3.9, 6), (5, 0)), 13*secousse+k((0, 0), (1.2, 0), (1.9, -14), (2.4, 9), (RUPTURE, -8), (3.2, 9), (3.8, -7), (5, 0)))
    P['machoire'] = k((0, 4), (.12, -22), (.30, -8), (.45, -25), (.62, -10), (.78, -27), (RUPTURE, -28), (RUPTURE+.1, -24), (3.0, -27), (4.05, -27), (4.2, -14), (4.45, -27), (4.74, 12), (5, 4))+13*max(mache, 0)
    P['echine'] = k((0, 0), (1.05, 0), (RUPTURE, 1.), (RUPTURE+.16, .5), (3.4, 0), (5, 0)); P['ventre'] = .006*np.sin(t*2*np.pi*3/D_RONGE)+.010*effort-.012*np.exp(-((t-4.35)/.10)**2)
    p = lisse(3.25, 3.45, t)*lisse(3.95, 3.75, t); m, d, q, pl = P['mainD']; P['mainD'] = (m+V(-.02, .045, .11)*p, d+V(0, .1, -.55)*p, q, pl); P['flexD'] = 16+20*p; P['flexG'] = 16+9*effort; P['flexD'] += 9*effort
    P['epaules'] = effort; P['garrot'] = k((0, .400), (1.05, .395), (RUPTURE, .435), (RUPTURE+.16, .425), (3.2, .420), (4.3, .430), (5, .400)); return P


def leve(t):
    k = lambda *c: courbe(t, c); P = ronge(0.); b0 = MORSURE; haut = V(0, -.790, .535); u = lisse(.10, .30, t)*lisse(3.75, 3.35, t); flaire = sum(np.exp(-((t-c)/.055)**2) for c in (1.95, 2.17, 2.36, 2.68)); souffle = .003*np.sin(t*2*np.pi*.9)
    P['bassin'] = courbe(t, ((0, P['bassin']), (.10, P['bassin']), (.32, V(0, .155, .335)), (3.1, V(0, .150, .338)), (4, P['bassin'])))
    P['bouche'] = courbe(t, ((0, b0), (.09, b0+V(0, 0, -.01)), (.27, haut+V(0, 0, .02)), (.42, haut), (1.80, haut), (2.05, haut+V(0, -.045, .012)), (2.75, haut+V(0, -.055, .020)), (3.10, haut), (3.62, V(0, -.785, .17)), (3.82, b0), (4, b0)))+V(0, -.010, .004)*flaire+V(0, 0, souffle)*u
    P['tete'] = (k((0, -58), (.09, -58), (.27, 9), (.42, 2), (1.8, 2), (2.05, 9), (2.75, 12), (3.1, 2), (3.62, -44), (3.82, -58), (4, -58))+4.5*flaire, k((0, 0), (.27, 0), (1.9, 0), (2.3, -7), (2.9, 5), (3.3, 0), (4, 0)), k((0, 0), (.42, 0), (.95, 0), (1.30, 13), (1.9, 13), (2.4, -3), (3.2, 0), (4, 0)))
    P['garrot'] = k((0, .400), (.10, .400), (.28, .515), (3.1, .505), (3.7, .400), (4, .400)); P['machoire'] = k((0, 4), (.10, -20), (.30, -22), (.5, -17), (1.8, -17), (2.0, -24), (2.8, -24), (3.2, -20), (3.62, 12), (3.85, 4), (4, 4)); P['ventre'] = .004*np.sin(t*2*np.pi*.9)*u
    m, d, q, pl = P['mainD']; P['mainD'] = (m+V(.045, .10, .205)*u, d+V(.1, .25, -.75)*u, q, pl); P['flexD'] = 16+26*u; P['flexG'] = 16+6*u; return P


PHASES = dict(piedG=0., piedD=.13, mainG=.47, mainD=.62); APPUI = .36; CYCLE = .4


def foulee(ph, centre, leve_, v=VITESSE):
    """Position en y et z d'une patte a la phase ph : recul a la vitesse v pendant l'appui, retour en arc."""
    L = v*APPUI*CYCLE; ph = ph % 1
    if ph < APPUI: return centre-L/2+v*CYCLE*ph, 0., 0.
    u = (ph-APPUI)/(1-APPUI); m = v*CYCLE*(1-APPUI); y0, y1 = centre+L/2, centre-L/2; y = (2*u**3-3*u*u+1)*y0+(u**3-2*u*u+u)*m+(3*u*u-2*u**3)*y1+(u**3-u*u)*m
    return y, leve_*np.sin(np.pi*u)**1.3, np.sin(np.pi*u)


def file(t):
    """Fuite en demi-bond : pattes arriere puis avant, l'echine se plie et se detend ; deux foulees un peu differentes par boucle."""
    a = 2*np.pi*t/CYCLE; lent = np.sin(np.pi*t/CYCLE); P = {}; f = np.sin(a-.3)
    P['decalage'] = V(.010*lent, 0, -.055+.024*np.sin(a+2.2)); P['tangages'] = [4-13*f, 7*f, 2+8*f, -2+7*f, 6-5*f, 12-7*f]; P['lacets'] = [2.*lent]*6; P['tete'] = (6+5*np.sin(a+.6), 5*lent, 5*np.sin(a*.5+1)); P['machoire'] = -23+5*np.sin(a+1); P['ventre'] = .010*np.sin(a+3.6)
    for c, s in (('G', 1), ('D', -1)):
        y, z, h = foulee(t/CYCLE-PHASES['pied'+c], .075, .105); P['pied'+c] = (V(s*(.215-.03*h), y, APPUI_PIED[2]+z), 48*h-14*(1-h)*(y-.075)/.23+(18*lisse(.8, 1, (t/CYCLE-PHASES['pied'+c]) % 1/APPUI) if (t/CYCLE-PHASES['pied'+c]) % 1 < APPUI else 0), V(s*.55, -.8, .3))
        y, z, h = foulee(t/CYCLE-PHASES['main'+c], -.505, .125); P['main'+c] = (V(s*(.190-.02*h), y, .118+z), V(0, -.96, -.13-.80*h), V(0, .13+.80*h, -.96), V(s*.8, .55, .2)); P['flex'+c] = -9+40*h
    return P


def colonne(P, a, R, T):
    """Rotations globales de l'echine a partir des tangages a, puis de la tete."""
    l = 0.; g = 0.
    for i, n in enumerate(COLONNE): g += a[i]; l += P.get('lacets', [0]*6)[i]; p = B[n][0]; T[n] = T[p]+R[p]@(B[n][1]-B[p][1]); R[n] = rot(Z, l*DG)@rot(X, -g*DG)
    ta, ly, ro = P['tete']; T['tete'] = T['nuque']+R['nuque']@(O-B['nuque'][1]); R['tete'] = rot(Z, ly*DG)@rot(X, -ta*DG)@rot(Y, ro*DG)
    d = R['tete'][:, 1]*-1; R['nuque'] = rot(Z, ly*.6*DG)@R['nuque']; T['tete'] = T['nuque']+R['nuque']@(O-B['nuque'][1]); return T['tete']+R['tete']@GUEULE


def echine(P, R, T):
    """Place le bassin, puis plie l'echine jusqu'a ce que la gueule atteigne sa cible (moindres carres amortis)."""
    if 'tangages' in P: T['racine'] = B['racine'][1]+P['decalage']; colonne(P, P['tangages'], R, T); return
    T['racine'] = B['racine'][1]+P['bassin']-COL[0]; e = P.get('echine', 0); repos = np.array([10, -2, -8, -10, -10, -14])+e*np.array([14, 4, -6, -12, -4, 6]); x = np.zeros(6); poids_ = np.array([.6, .8, .9, .9, 1.4, 1.4]); w = .0012
    for _ in range(9):
        m = colonne(P, repos+x, R, T); r = np.r_[(m-P['bouche'])[1:], .30*(T['cou'][2]-P['garrot']), x*w/poids_]; z0 = T['cou'][2]; J = np.zeros((9, 6)); J[3:] = np.diag(w/poids_)
        for i in range(6): y = x.copy(); y[i] += .5; J[:2, i] = (colonne(P, repos+y, R, T)-m)[1:]/.5; J[2, i] = .30*(T['cou'][2]-z0)/.5
        x -= np.linalg.lstsq(J, r, rcond=None)[0]
    colonne(P, repos+x, R, T); dx = P['bouche'][0]-(T['tete']+R['tete']@GUEULE)[0]   # ecart lateral reparti le long de l'echine
    for n, f in zip(COLONNE[1:]+['tete'], (.1, .25, .45, .7, .9, 1.)): T[n] = T[n]+V(dx*f, 0, 0)


def resout(P):
    """Pose -> nom -> (rotation globale, position de tete)."""
    R, T = {'racine': np.eye(3)}, {}; echine(P, R, T)
    def suit(n, Rg=None): p = B[n][0]; T[n] = T[p]+R[p]@(B[n][1]-B[p][1]); R[n] = R[p] if Rg is None else Rg
    suit('machoire', R['tete']@rot(X, P['machoire']*DG)); suit('ventre'); T['ventre'] = T['ventre']+R['ventre']@V(0, 0, -P['ventre'])
    def deux(h, k, cible, pole):
        """Os h puis k vers une cible, pli du cote du pole."""
        H = T[h]; la, lb = np.linalg.norm(B[h][2]-B[h][1]), np.linalg.norm(B[k][2]-B[k][1]); d = cible-H; D = min(np.linalg.norm(d), (la+lb)*.992); u = unit(d); x = (la*la-lb*lb+D*D)/(2*D); v = unit(pole-(pole@u)*u); G = H+u*x+v*np.sqrt(max(la*la-x*x, 0)); F = H+u*D
        n0 = np.cross(B[h][2]-B[h][1], B[k][2]-B[k][1]); n1 = np.cross(G-H, F-G); R[h] = base(G-H, n1)@base(B[h][2]-B[h][1], n0).T; T[k] = G; R[k] = base(F-G, n1)@base(B[k][2]-B[k][1], n0).T; return F
    for c, s in (('G', 1), ('D', -1)):
        mir = V(s, 1, 1); cible, d, paume, pole = P['main'+c]; suit('clavicule'+c); E = T['clavicule'+c]+R['cage']@(B['bras'+c][1]-B['clavicule'+c][1]); w = unit(cible-E); e0 = R['cage']@unit(B['clavicule'+c][2]-B['clavicule'+c][1]); ax = np.cross(e0, w); R['clavicule'+c] = rot(unit(ax), (.22+.15*P.get('epaules', 0))*np.linalg.norm(ax))@R['cage']
        suit('bras'+c, np.eye(3)); m = 'main'+c; T[m] = deux('bras'+c, 'avant'+c, cible, pole); R[m] = base(d, paume)@base(AV*mir, BAS*mir).T
        for i in range(4):
            axe = unit(np.cross(unit(B[f'd{i}1{c}'][1]-B[f'd{i}0{c}'][1]), BAS*mir)); f = P['flex'+c]*(1+.18*np.sin(i*2.1+s))
            for j in range(2): n = f'd{i}{j}{c}'; suit(n); R[n] = R[B[n][0]]@rot(axe, f*(.6, 1.2)[j]*(.6 if i == 3 else 1)*DG)
        plante, talon, pole = P['pied'+c]; Rp = rot(X, talon*DG); suit('cuisse'+c, np.eye(3)); T['pied'+c] = deux('cuisse'+c, 'jambe'+c, plante+Rp@((CHEVILLE-PLANTE)*mir), pole); R['pied'+c] = Rp; suit('orteils'+c, rot(X, max(talon, 0)*.55*DG if talon > 25 else 0.))
    return R, T


# --- lambeau de chair : corde a pas fixe, prise par la gueule, tenue par la proie jusqu'a la rupture
class Corde:
    def __init__(self, R, T): self.q = np.array([self.gueule(R, T)+V(0, 0, -.004*j) for j in range(CHAINE+1)]); self.p = self.q.copy()
    @staticmethod
    def gueule(R, T): return T['tete']+R['tete']@(GUEULE+V(0, .025, .012))
    def avance(self, R, T, fixe, maille, dt=1/IPS, vent=V(0, 0, 0)):
        """fixe : point d'ancrage dans la chair ou None ; maille : longueur au repos d'un segment."""
        g = self.gueule(R, T); n = 6; g0 = self.q[0].copy(); h = dt/n
        for s in range(n):
            u = (s+1)/n; v = (self.q-self.p)*.985; self.p = self.q.copy(); self.q = self.q+v+(V(0, 0, -9.8)+vent)*h*h; self.q[0] = g0+(g-g0)*u
            for _ in range(8):
                self.q[0] = g0+(g-g0)*u
                if fixe is not None: self.q[-1] = fixe
                for j in range(CHAINE): d = self.q[j+1]-self.q[j]; l = np.linalg.norm(d)+1e-9; c = d*(1-maille/l)*.5 if fixe is None or l > maille else 0*d; self.q[j] = self.q[j]+c*(j > 0)*(1 if j else 0); self.q[j+1] = self.q[j+1]-c*(2 if j == 0 else 1)
            self.q[:, 2] = np.maximum(self.q[:, 2], .012 if fixe is None else -.08)
        return self.q.copy()


def suite(f, n, tours, etat):
    """Poses d'un clip et chaine du lambeau, image par image ; la chaine d'une boucle est rejouee jusqu'a se refermer."""
    P = [resout(f(j/IPS)) for j in range(n+1)]; C = Corde(*P[0]); Q = []
    for tour in range(tours):
        Q = []
        for j in range(n+1): fixe, maille, vent = etat(j/IPS); Q.append(C.avance(*P[j], fixe, maille, vent=vent))
    d = Q[0]-Q[-1]  # raccord : l'ecart restant est etale sur la fin de boucle
    return P, d, Q


ANCRE = MORSURE+V(0, 0, -.035)
def etat_ronge(t): return (ANCRE, .012, 0*Z) if t < RUPTURE else (None, courbe(t, ((RUPTURE, .070), (3.05, .066), (4.10, .020), (4.45, .006), (5, .006))), 0*Z) if t < 4.93 else (ANCRE, .012, 0*Z)
def etat_leve(t): return (ANCRE, .012, 0*Z) if t < .15 else (None, courbe(t, ((.15, .045), (.3, .062), (3.2, .055), (3.62, .010), (4, .010))), 0*Z) if t < 3.80 else (ANCRE, .012, 0*Z)
def etat_file(t): return None, .058, V(0, 16*(1+.35*np.sin(2*np.pi*t/CYCLE)), 2)


def chaine_os(Q, R, T):
    """Oriente les quatre os du lambeau le long de la corde."""
    d0 = V(0, 0, -1); avant = V(0, -1, 0)
    for j in range(CHAINE):
        d = Q[j+1]-Q[j]; d = unit(d) if np.linalg.norm(d) > .004 else unit(T['tete']-Q[0]+V(0, 0, -.4)); n = avant if abs(d@avant) < .97 else V(0, 0, 1); milieu = (Q[j]+Q[j+1])/2; R[f'lambeau{j}'] = base(d, n)@base(d0, avant).T; T[f'lambeau{j}'] = milieu-R[f'lambeau{j}']@V(0, 0, -MAILLE/2)


CLIPS = (('Ronge', ronge, D_RONGE, 3, etat_ronge), ('Leve', leve, D_LEVE, 1, etat_leve), ('File', file, D_FILE, 8, etat_file))


def cinematique():
    """nom -> liste de (rotations, positions) par image, derniere image egale a la premiere."""
    S = {}; depart = None
    for nom, f, duree, tours, etat in CLIPS:
        n = round(duree*IPS); P, _, Q = suite(f, n, tours, etat); Q = np.array(Q)
        if nom == 'Ronge': depart = Q[0] = Q[-1]
        d0 = (depart if nom == 'Leve' else Q[0])-Q[0]; Q[:4] += d0*np.linspace(1, .25, 4)[:, None, None]; d1 = (depart if nom == 'Leve' else Q[0])-Q[-1]; Q[-6:] += d1*np.linspace(0, 1, 6)[:, None, None]; Q[-1] = depart if nom == 'Leve' else Q[0]
        for j in range(n+1): chaine_os(Q[j], *P[j])
        S[nom] = P
    S['Leve'][0] = S['Leve'][-1] = S['Ronge'][0]; S['Ronge'][-1] = S['Ronge'][0]; S['File'][-1] = S['File'][0]; return S


def mesures(S):
    """Glissement des appuis, portee des bras, plus bas point des os : imprime."""
    for nom, P in S.items():
        for o, f in (('main', ronge if nom == 'Ronge' else leve if nom == 'Leve' else file), ('pied', ronge if nom == 'Ronge' else leve if nom == 'Leve' else file)):
            e = []
            for j, (R, T) in enumerate(P):
                p = f(j/IPS)
                for c, s in (('G', 1), ('D', -1)): but = p[o+c][0] if o == 'main' else p[o+c][0]+rot(X, p[o+c][1]*DG)@((CHEVILLE-PLANTE)*[s, 1, 1]); e.append(np.linalg.norm(T[o+c]-but)*100)
            print('ECART', nom, o, 'cm max', round(max(e), 2), 'moyen', round(float(np.mean(e)), 2))
        if nom != 'File': b = [np.linalg.norm(T['tete']+R['tete']@GUEULE-(ronge if nom == 'Ronge' else leve)(j/IPS)['bouche'])*100 for j, (R, T) in enumerate(P)]; print('ECART', nom, 'gueule', round(max(b), 2)); print('  bassin z', [round(T['bassin'][2], 2) for R, T in P[::15]], 'tete z', [round(T['tete'][2], 2) for R, T in P[::15]])
    T0, T1 = S['File'][1][1], S['File'][3][1]; print('pied G appui m/s', round((T1['orteilsG'][1]-T0['orteilsG'][1])*IPS/2, 3))


# --- scene
def objet(nom, M, arma=None):
    """Maillage Blender avec les couches lues par Demon.shader."""
    v, f, n, col, ao, W = M.tout(); me = bpy.data.meshes.new(nom); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); me.normals_split_custom_set_from_vertices(n.tolist()); k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    for c, U in (('repos', v[:, :2]), ('hauteur', np.stack([v[:, 2], ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=c).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', col[li].astype(np.float32).ravel()); me.materials.append(bpy.data.materials.new('demon')); ob = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(ob)
    if arma:
        ob.parent = arma; ob.modifiers.new('a', 'ARMATURE').object = arma; G = {}
        for i, d in enumerate(W):
            for o, x in d.items(): G.setdefault(o, []).append((i, x))
        for o, l in G.items():
            g = ob.vertex_groups.new(name=o)
            for i, x in l: g.add([i], float(x), 'REPLACE')
    print('MAILLAGE', nom, 'triangles', len(f), 'sommets', len(v), 'occlusion', np.percentile(ao, [5, 25, 50, 75, 95]).round(2)); return ob


def squelette():
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); bpy.context.scene.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, b) in B.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); ar.animation_data_create().action = bpy.data.actions.new('Rongeur')
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    return ar


def cles(ar, S):
    """Pose les clips bout a bout ; rend nom -> premiere image."""
    M0 = {b.name: np.array(b.matrix_local) for b in ar.data.bones}; debut = {}; fin = 1
    L = {o: np.linalg.inv(M0[p])@M0[o] if p else M0[o] for o, (p, *_) in B.items()}
    for nom, P in S.items():
        avant = {}; debut[nom] = fin
        for j, (R, T) in enumerate(P):
            M = {}
            for o in B: m = np.eye(4); m[:3, :3] = R[o]@M0[o][:3, :3]; m[:3, 3] = T[o]; M[o] = m
            for o, (p, *_) in B.items():
                mat = Matrix((np.linalg.inv(L[o])@(np.linalg.inv(M[p])@M[o] if p else M[o])).tolist()); pb = ar.pose.bones[o]; q = mat.to_quaternion()
                if o in avant and avant[o].dot(q) < 0: q.negate()
                avant[o] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=fin+j); pb.location = mat.to_translation(); pb.keyframe_insert('location', frame=fin+j)
        print('CLIP', nom, fin, fin+len(P)-1); fin += len(P)+9
    return debut


def exporte(chemin, objets, anime):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objets]; bpy.context.scene.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=anime, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=0., mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


def main():
    a = sys.argv[sys.argv.index('--')+1:]; d = a[0]; h = float(a[2]) if len(a) > 2 else PAS; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = IPS; S.frame_start = 1
    C = cinematique(); mesures(C); ar = squelette(); debut = cles(ar, C); S.frame_end = debut['File']+round(D_FILE*IPS); bete = objet('Rongeur', construit(h), ar); tas = objet('Proie', proie())
    exporte(f'{d}/Rongeur.fbx', (ar, bete), True); exporte(f'{d}/RongeurProie.fbx', (tas,), False); bpy.ops.wm.save_as_mainfile(filepath=f'{d}/tmp/rongeur.blend')


if __name__ == '__main__': main()
