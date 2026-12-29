"""Demon de la rage du Pic, corps, os et mouvements : blender -b -P presence_rage.py -- sortie.fbx [dossier d'apercus|-] [vues]
Repere : z = 0 est la paroi ou il s'accroche, z sort de la paroi, -y est la direction de la tete, metres ; origine sous le bassin."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import rodeur_corps as rc
from forme import bruit, fbm, lisse, rot

V, unit = rc.V, rc.unit
X, Z = V(1, 0, 0), V(0, 0, 1)
IPS, PAS_CORPS, PAS_TETE = 30, .0105, .0062
TRI_CORPS, TRI_TETE = 9300, 2900
FLOU = .020  # largeur du fondu entre os, en metres
CREVASSE, MAILLE_PEAU = .0075, .19  # demi-largeur des fentes, taille des plaques de peau
NICHE, GUET, GRIMPE, SAUT = 6., 5., 32/IPS, 2.2
APPUI, FOULEE = .75, .40  # part du cycle ou le membre tient la paroi, course du corps pendant cet appui
VITESSE = FOULEE/(APPUI*GRIMPE)
COTES = (('G', 1), ('D', -1))

# articulations du cote x > 0
COL = np.array([(0, .05, .28), (0, -.14, .34), (0, -.36, .40), (0, -.62, .45), (0, -.84, .45), (0, -.93, .385)])
EPAULE, COUDE, POIGNET = V(.37, -.76, .40), V(.80, -.55, .44), V(.68, -1.04, .10)
HANCHE, GENOU, CHEVILLE = V(.18, .07, .26), V(.55, -.07, .38), V(.46, .29, .125)
AXE_MAIN, AXE_PIED = unit(V(.12, -.99, 0)), unit(V(.34, -.94, 0))
O = COL[5]


def sur_membre(origine, axe, l, f, n):
    """Point d'une main ou d'un pied : lateral, avant, hauteur."""
    return origine+axe*f+np.cross(axe, Z)*-l+Z*n


def doigts():
    """Trois doigts puis le pouce : base, milieu, bout, pointe de griffe."""
    m = lambda *a: sur_membre(POIGNET, AXE_MAIN, *a)
    R = [[m(l*.9, .085, .0), m(l*1.35, .085+.070*L, .034), m(l*1.62, .085+.120*L, .004), m(l*1.75, .085+.245*L, -.135)] for l, L in ((.070, 1.), (.004, 1.12), (-.062, .94))]
    return R+[[m(-.060, .005, -.01), m(-.118, .030, .016), m(-.150, .062, -.012), m(-.185, .150, -.130)]]


def orteils():
    m = lambda *a: sur_membre(CHEVILLE, AXE_PIED, *a)
    return [[m(l, .085, -.045), m(l*1.3, .085+.07*L, -.030), m(l*1.45, .085+.12*L, -.060), m(l*1.6, .085+.215*L, -.160)] for l, L in ((.050, .95), (0, 1.1), (-.050, .9))]


# eclats de fer : base, direction, longueur, demi-largeur, os porteur
ECLATS = [(V(.27, -.66, .62), V(.34, .42, .82), .36, .027, 'cage'), (V(.44, -.84, .51), V(.70, -.22, .66), .24, .021, 'brasG'), (V(.19, -.48, .58), V(.12, .55, .82), .16, .024, 'cage'),
          (V(-.25, -.80, .60), V(-.42, .10, .90), .24, .030, 'cage'), (V(-.14, -.34, .53), V(-.22, .55, .80), .30, .020, 'dos'), (V(.09, -.10, .45), V(.22, .66, .70), .13, .020, 'rein'),
          (V(-.74, -.64, .50), V(-.55, .42, .72), .17, .015, 'avantD'), (V(.118, -.93, .42), V(.72, .30, .62), .12, .012, 'tete')]


def os_repos():
    """nom -> (parent, tete, bout)."""
    B = dict(racine=(None, V(0, .19, .25), COL[0]), bassin=('racine', COL[0], COL[1]), rein=('bassin', COL[1], COL[2]), dos=('rein', COL[2], COL[3]), cage=('dos', COL[3], COL[4]),
             cou=('cage', COL[4], O), tete=('cou', O, O+V(0, -.28, 0)), machoire=('tete', O+V(0, -.03, -.06), O+V(0, -.26, -.13)))
    for c, s in COTES:
        m = lambda p: p*[s, 1, 1]
        B['flanc'+c] = ('dos', m(V(.12, -.38, .34)), m(V(.30, -.38, .32))); B['clavicule'+c] = ('cage', m(V(.06, -.74, .44)), m(EPAULE)); B['bras'+c] = ('clavicule'+c, m(EPAULE), m(COUDE)); B['avant'+c] = ('bras'+c, m(COUDE), m(POIGNET)); B['main'+c] = ('avant'+c, m(POIGNET), m(POIGNET+AXE_MAIN*.11))
        for i, P in enumerate(doigts()):
            for j in range(2): B[f'd{i}{j}{c}'] = ('main'+c if j == 0 else f'd{i}0{c}', m(P[j]), m(P[j+1]))
        B['cuisse'+c] = ('bassin', m(HANCHE), m(GENOU)); B['jambe'+c] = ('cuisse'+c, m(GENOU), m(CHEVILLE)); B['pied'+c] = ('jambe'+c, m(CHEVILLE), m(CHEVILLE+AXE_PIED*.10-Z*.04))
    for i, (p, d, l, _, o) in enumerate(ECLATS): B[f'eclat{i}'] = (o, p, p+unit(d)*l)
    return B


B = os_repos()


# --- volumes
class Chair:
    """Accumule les volumes (os, primitive) et retient ceux qui montrent l'os nu."""
    def __init__(s): s.L, s.nus = [], []
    def c(s, o, a, b, ra, rb, k=.02, nu=False): P = ('c', V(*a), V(*b), ra, rb, k, 1); s.L.append((o, P)); s.nus += [P]*nu
    def e(s, o, p, r, k=.03, R=None, signe=1, nu=False): P = ('e', V(*p), V(*r), np.eye(3) if R is None else R, 0, k, signe); s.L.append((o, P)); s.nus += [P]*nu
    def cordes(s, o, P0, P1, Q0, Q1, n, r, bombe, dehors, k=.010, rompus=(), partage=None):
        """Faisceau de n fibres entre deux lignes d'attache ; les rompues s'arretent en route, bout effiloche."""
        P0, P1, Q0, Q1 = map(lambda q: V(*q), (P0, P1, Q0, Q1)); D = unit(V(*dehors))
        for i in range(n):
            u = i/max(n-1, 1); a, b = P0+(P1-P0)*u, Q0+(Q1-Q0)*u; fin = .52 if i in rompus else 1.; T = np.linspace(0, fin, 6)
            W = [a+(b-a)*t+D*bombe*np.sin(np.pi*t)*(1+.18*np.sin(i*2.7)) for t in T]; q = [r*(.42+.75*np.sin(np.pi*min(t*.92+.05, 1))**.8)*(1+.14*np.sin(i*4.1+t*3)) for t in T]
            if fin < 1: W[-1] = W[-1]+D*.028; q[-1] = r*.30
            for j in range(5): s.c(o if partage is None or T[j] < partage[1] else partage[0], W[j], W[j+1], q[j], q[j+1], k)


def tronc(K):
    """Tonneau ramasse : bosse des trapezes plus haute que la tete, reins courts ; vertebres percant la peau."""
    K.e('cage', (0, -.60, .33), (.33, .28, .225), .05); K.e('dos', (0, -.36, .32), (.26, .23, .185), .05); K.e('rein', (0, -.13, .295), (.205, .20, .140), .05); K.e('bassin', (0, .05, .275), (.19, .165, .140), .05); K.e('bassin', (0, .17, .24), (.10, .08, .085), .04)
    K.e('cage', (.02, -.66, .53), (.235, .20, .125), .05); K.e('cou', (0, -.83, .455), (.215, .14, .145), .05)
    for _, s in COTES: K.e('bassin', (s*.16, .01, .285), (.15, .15, .115), .04); K.e('rein', (s*.175, -.16, .300), (.105, .17, .110), .035)
    for i in range(11): # apophyses : os nu, inclinees vers l'arriere, inegales
        y = .05-.080*i; z = float(np.interp(-y, -COL[:, 1], COL[:, 2])); bosse = .075*np.exp(-((y+.66)/.22)**2); haut = .165+bosse+.028*np.sin(i*1.9); d = V(.012*np.sin(i*2.3), .30, 1); o = ('bassin', 'rein', 'dos', 'cage')[int(np.clip((i+1)//3, 0, 3))]
        K.c(o, V(0, y, z), V(0, y, z)+d*haut, .050, .015, .014, nu=i % 4 != 1)
    for o, s in COTES:
        m = lambda x, y, z: (s*x, y, z); g = 1.10 if s > 0 else 1.
        K.cordes('cage', m(.050, -.85, .515), m(.05, -.34, .55), m(.33*g, -.88, .49), m(.30*g, -.60, .52), 6, .040, .075, (s*.20, 0, 1), k=.006, rompus=(3,) if s < 0 else (5,))  # trapeze en eventail
        K.cordes('dos', m(.060, -.32, .50), m(.07, .02, .39), m(.33, -.62, .40), m(.31, -.56, .26), 5, .040, .032, (s*.6, 0, .8), k=.008, rompus=(2,) if s > 0 else (1, 3))   # grand dorsal
        for a, b, o_ in (((.05, .10, .39), (.055, -.18, .465), 'rein'), ((.055, -.18, .465), (.065, -.48, .55), 'dos')): K.c(o_, m(*a), m(*b), .048, .050, .012)
        for i in range(5): # cotes tendues sous la peau du flanc
            A = np.linspace(.5, 2.3, 7); W, H = .290-.024*abs(i-2.6), .20-.010*i; P = [V(s*W*np.sin(a), -.60+.098*i+.05*a, .315+H*np.cos(a)) for a in A]
            for j in range(6): K.c('flanc'+o, P[j], P[j+1], .022, .022, .008, nu=(i, s) in ((2, 1), (3, -1)) and 1 <= j <= 2)
        K.cordes('cage', m(.05, -.80, .17), m(.04, -.46, .155), m(.35, -.80, .32), m(.37, -.72, .30), 4, .040, .03, (0, 0, -1), k=.016)   # pectoral, cote paroi
        K.cordes('bassin', m(.05, .17, .32), m(.06, -.06, .41), m(.29, .05, .37), m(.31, -.01, .39), 3, .052, .022, (s*.4, .5, .8), k=.010, partage=('cuisse'+o, .55))
        for h in (0, 1): K.c('cou', m(.09+.06*h, -.76, .56-.08*h), m(.075+.04*h, -.99, .49-.07*h), .048, .038, .008)


def bras(K, o, s):
    """Deltoide en faisceaux, avant-bras plus epais que le bras."""
    m = lambda p: p*V(s, 1, 1); E, C, P = m(EPAULE), m(COUDE), m(POIGNET); g = 1.12 if s > 0 else 1.; b, a = 'bras'+o, 'avant'+o; d, f = C-E, P-C; n = unit(np.cross(d, f)); n = n if n[2] > 0 else -n; u = unit(np.cross(n, d)); q = unit(np.cross(n, f))
    K.e(b, E+V(s*.02, 0, .01), V(.115, .12, .11)*g, .03); K.c(b, E, C, .082*g, .066, .02); K.c(a, C, P, .080, .046, .02)
    for i, t in enumerate(np.linspace(-1.9, 1.9, 6)): # deltoide
        r_ = np.cos(t)*n+np.sin(t)*u; K.cordes(b, E+r_*.075*g-d*.10, E+r_*.075*g-d*.10, E+d*.62+r_*.055, E+d*.62+r_*.055, 1, .054*g, .072*g, r_, .006, rompus=(0,) if i == (2 if s > 0 else 3) else ())
    for i in range(5): t = i*np.pi*.4+.3; r_ = np.cos(t)*n+np.sin(t)*u; K.cordes(b, E+d*.30+r_*.05, E+d*.30+r_*.05, C+r_*.042, C+r_*.042, 1, .040, .045, r_, .006)
    K.c(b, C-unit(f)*.01, C-unit(f)*.075+unit(d)*.03, .050, .022, .012, nu=True)  # olecrane a nu
    for i in range(6):
        t = i*np.pi/3+.2; r_ = np.cos(t)*n+np.sin(t)*q; w = r_*.030; K.cordes(a, C+f*.02+r_*.045, C+f*.02+r_*.045, P-f*.02+w, P-f*.02+w, 1, .047, .058*(1.15 if np.cos(t) > 0 else .8), r_, .006, rompus=(0,) if i == (1 if s > 0 else 5) else ())
    h = 'main'+o; w = lambda l, av, z: m(sur_membre(POIGNET, AXE_MAIN, l, av, z)); K.e(a, P, (.052, .052, .044), .02); K.c(h, w(.02, .0, 0), w(.03, .085, .005), .046, .046, .02); K.c(h, w(-.02, .0, 0), w(-.03, .085, .005), .044, .042, .02)
    for i, D in enumerate(doigts()):
        D = [m(x) for x in D]; r = (.030, .032, .029, .033)[i]; K.c(h, w(0, .02, .02), D[0]+Z*.008, .022, .024, .010); K.e(f'd{i}0{o}', D[0]+Z*.010, (r*1.10,)*3, .010)
        K.c(f'd{i}0{o}', D[0], D[1], r*.92, r*.84, .010); K.e(f'd{i}1{o}', D[1]+Z*.006, (r*1.02,)*3, .008); K.c(f'd{i}1{o}', D[1], D[2], r*.86, r*.74, .008)


def jambe(K, o, s):
    m = lambda p: p*V(s, 1, 1); H, G, A = m(HANCHE), m(GENOU), m(CHEVILLE); q, j, p = 'cuisse'+o, 'jambe'+o, 'pied'+o; d, f = G-H, A-G; n = unit(np.cross(d, f)); n = n if n[2] > 0 else -n; u = unit(np.cross(n, d)); l = unit(np.cross(n, f))
    K.e(q, H+d*.15, (.13, .13, .12), .04); K.c(q, H, G, .10, .066, .02); K.c(j, G, A, .060, .038, .02)
    for i in range(6): t = i*np.pi/3+.2; r_ = np.cos(t)*n+np.sin(t)*u; K.cordes(q, H+r_*.08, H+r_*.08, G+r_*.036-d*.04, G+r_*.036-d*.04, 1, .052, .055, r_, .006, rompus=(0,) if i == (1 if s < 0 else 0) else ())
    K.e(q, G+n*.015-unit(f)*.02, (.056, .056, .050), .012, nu=s > 0)
    for i in range(5): t = i*np.pi*.4; r_ = np.cos(t)*n+np.sin(t)*l; K.cordes(j, G+f*.04+r_*.034, G+f*.04+r_*.034, A+r_*.018, A+r_*.018, 1, .036, .046, r_, .006)
    K.e(p, A, (.050, .056, .046), .02); K.c(p, A, A-m(AXE_PIED)*.055-Z*.035, .036, .026, .016)
    for D in orteils(): D = [m(x) for x in D]; K.c(p, A-Z*.01, D[0], .030, .028, .012); K.c(p, D[0], D[1], .027, .024, .010); K.e(p, D[1], (.027,)*3, .008); K.c(p, D[1], D[2], .023, .019, .008)


ARC = [(.105, .055), (.098, .125), (.078, .195), (.044, .240), (0, .252)]  # arcade dentaire, cote x > 0
DENT_HAUT, DENT_BAS = -.052, -.132
CHUTE = -3.2  # abaissement des commissures, en x carre


def tr(x, av, h): return O+V(x, -av, h)


def tete(K):
    """Crane bas et large, plaque frontale fendue, masseters noues, levres retirees sur des dents serrees."""
    e = lambda o, p, r, k=.02, **a: K.e(o, tr(*p), r, k, **a); c = lambda o, a, b, ra, rb, k=.015, **q: K.c(o, tr(*a), tr(*b), ra, rb, k, **q)
    e('tete', (0, .05, .035), (.120, .145, .100), .03); e('tete', (0, .150, .0), (.098, .105, .070), .03); e('tete', (0, .185, -.030), (.080, .075, .040), .02); c('cou', (0, -.12, .0), (0, .02, -.01), .115, .115, .04); e('tete', (0, .0, -.075), (.100, .115, .085), .03); e('machoire', (0, .110, -.158), (.092, .115, .026), .02)
    for s in (1, -1):
        e('tete', (s*.070, .195, .046), (.052, .040, .020), .010, R=rot(V(0, 1, 0), s*.50))
        c('tete', (s*.125, .070, .000), (s*.108, .165, -.012), .020, .019, .012); c('tete', (s*.108, .165, -.012), (s*.055, .225, -.022), .019, .016, .012)   # pommette
        for q in range(4): c('tete', (s*(.118-.004*q), .00+.030*q, .075-.008*q), (s*.128, .045+.018*q, -.005), .017, .015, .007)   # temporal
        for q in range(4): c('machoire', (s*(.128-.004*q), .035+.030*q, -.010), (s*(.128-.006*q), .010+.026*q, -.150), .025, .022, .008)   # masseter
        c('machoire', (s*.112, .010, -.150), (s*.100, .130, -.172), .030, .026, .012); c('machoire', (s*.100, .130, -.172), (s*.050, .228, -.172), .026, .024, .012); c('machoire', (s*.050, .228, -.172), (0, .238, -.170), .024, .026, .012)
        for q in range(3): c('machoire', (s*(.118-.004*q), .070+.030*q, -.030-.012*q), (s*(.114-.006*q), .062+.034*q, -.150), .020, .020, .007)   # joue tendue par-dessus les molaires
        e('tete-', (s*.060, .232, .006), (.034, .050, .013), .008, signe=-1, R=rot(V(0, 1, 0), -s*.42)); e('tete-', (s*.016, .272, -.018), (.008, .030, .016), .006, signe=-1)
        e('tete', (s*.058, .196, .006), (.019, .019, .019), .003)
    L = [(-x, y) for x, y in ARC]+ARC[-2::-1]
    for (x0, y0), (x1, y1) in zip(L, L[1:]): c('tete', (x0*.98, y0-.004, DENT_HAUT+.010+CHUTE*x0*x0), (x1*.98, y1-.004, DENT_HAUT+.010+CHUTE*x1*x1), .017, .017, .010); c('machoire', (x0*.96, y0-.006, DENT_BAS-.008+CHUTE*x0*x0), (x1*.96, y1-.006, DENT_BAS-.008+CHUTE*x1*x1), .018, .018, .010)
    e('tete-', (0, .170, -.091), (.150, .130, .027), .010, signe=-1); e('tete', (0, .120, -.09), (.080, .080, .050), .006)


def volumes():
    K = Chair(); tronc(K)
    for o, s in COTES: bras(K, o, s); jambe(K, o, s)
    for p, d, _, r, o in ECLATS: K.e(o, p-unit(d)*.010, (r*1.9,)*3, .018)   # bourrelet autour du fer
    tete(K); return K


# --- peau
PLAIES = [(V(.27, -.74, .62), .100), (V(-.18, -.52, .60), .088), (V(-.44, -.74, .50), .080), (V(.18, -.24, .48), .072), (V(.77, -.72, .42), .068), (V(-.82, -.54, .46), .068), (V(.40, .0, .43), .068), (V(-.34, .05, .37), .080), (V(-.54, .09, .34), .060), (V(-.115, -1.09, .32), .040)]


def crevasses(v):
    """Distance au bord de plaque : cellules de Voronoi etirees par le bruit."""
    p = (v+np.stack([bruit(v, 9., s) for s in (41, 42, 43)], 1)*.022)/MAILLE_PEAU; i = np.floor(p).astype(np.int64); d1 = np.full(len(v), 9.); d2 = d1.copy()
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                g = i+[a, b, c]; q = g+.5+.42*np.stack([bruit(g+.01, 1., 50+s) for s in range(3)], 1); d = np.linalg.norm(p-q, axis=1); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return (d2-d1)*MAILLE_PEAU*.5


def ecorche(v):
    """Part de chair a vif (limite a .5) et deplacement en metres le long de la normale."""
    a = np.zeros(len(v)); bord = fbm(v, 14., 3, 14)*.45
    for p, r in PLAIES+[(p, .036) for p, *_ in ECLATS]: a = np.maximum(a, np.clip(.5+(r*(1+bord)-np.linalg.norm(v-p, axis=1))/.045, 0, 1))
    fente = crevasses(v); large = CREVASSE*(.55+.75*lisse(-.35, .5, fbm(v, 3.2, 2, 77))); f = np.clip(1.1-fente/large*.62, 0, 1); f *= .4+.6*lisse(.02, .07, v[:, 2])
    ourlet = np.exp(-((fente-large*1.25)/.010)**2); return np.maximum(a, f), -.010*lisse(.4, .85, a)-.011*lisse(.35, 1, f)*(1-a)+.005*ourlet*(1-a)


def relief(v):
    """Fibres et grain, plus forts sur le dos que dans les mains."""
    fin = lisse(.0, .16, v[:, 2])*(.35+.65*lisse(-.98, -.88, v[:, 1])); return fin*(fbm(v, 6., 3, 2)*.007)


# --- maillage
def allege(v, q, n, bouge, dessous=False):
    """Quads -> triangles, n au plus ; bouge(v, normales) deplace les sommets avant la reduction."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update(); a = np.zeros(len(v)*3); me.vertices.foreach_get('normal', a); a = a.reshape(-1, 3); c = v.mean(0); a *= np.sign(((v-c)*a).sum())
    me.vertices.foreach_set('co', bouge(v, a).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); cache(o, m, a) if dessous else None; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, dehors(v, f)


def cache(o, m, n):
    """Reduit davantage la face tournee vers la paroi."""
    g = o.vertex_groups.new(name='dessous'); w = .42+.58*lisse(.1, -.6, n[:, 2]); m.vertex_group = 'dessous'; m.vertex_group_factor = 1.
    for k in range(1, 9): g.add(np.where((w*8).round() == k)[0].tolist(), k/8, 'REPLACE')


def dehors(v, f):
    """Faces vers l'exterieur (volume signe positif)."""
    t = v[f]-v.mean(0); return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def poids(v, L):
    """Quatre os au plus par sommet, fondus selon la distance aux volumes."""
    D = {}
    for o, P in L:
        if P[-1] > 0: D[o] = np.minimum(D.get(o, 9.), rc.distance(P, v))
    N = list(D); D = np.stack([D[n] for n in N]); w = np.exp(-np.clip(D-D.min(0), 0, 1)/FLOU); w[w < np.sort(w, 0)[-min(4, len(N))]] = 0; return N, w/w.sum(0)


def principal(v, f):
    """Retire les ilots internes laisses par les soustractions."""
    p = np.arange(len(v))
    while True:
        m = p[f].min(1); q = p.copy(); [np.minimum.at(q, f[:, i], m) for i in range(3)]; q = q[q]
        if (q == p).all(): break
        p = q
    g = p[f[:, 0]]; k, n = np.unique(g, return_counts=True); f = f[np.isin(g, k[n > .02*len(f)])]; u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(-1, 3)


def occlusion(v, n, A, portee=.5, rayons=24):
    rng = np.random.default_rng(1); D = rng.normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.zeros(len(v))
    for i in range(len(v)):
        p = Vector(v[i]+n[i]*.006)
        for d in D: R[i] += A.ray_cast(p, Vector(d if d@n[i] > 0 else -d), portee)[0] is None
    return R/rayons


def balaye(P, R, n, aplati=1., torsion=0., ferme=False):
    """Profil de n cotes le long d'une courbe, transport parallele, bout pointu si le dernier rayon est nul : (sommets, triangles, uv en metres par coin)."""
    P = [V(*p) for p in P]; m = len(P); t = [unit(P[(i+1) % m]-P[i-1]) if ferme else unit(P[min(i+1, m-1)]-P[max(i-1, 0)]) for i in range(m)]; x = unit(np.cross(t[0], V(.3, .2, .9))); A = []
    for i in range(m): x = unit(x-t[i]*(x@t[i])); y = np.cross(t[i], x); w = np.linspace(0, 2*np.pi, n+1)[:-1]+torsion*i; A += [P[i]+R[i]*(np.cos(a)*x+np.sin(a)*y*aplati) for a in w]
    s = np.r_[0, np.cumsum([np.linalg.norm(P[(i+1) % m]-P[i]) for i in range(m)])]; F, U = [], []
    for i in range(m if ferme else m-1):
        k = (i+1) % m; tour = 2*np.pi*max(max(R), .004)
        for j in range(n): a, b = i*n+j, i*n+(j+1) % n; c, d = k*n+j, k*n+(j+1) % n; q = [(j/n*tour, s[i]), ((j+1)/n*tour, s[i]), ((j+1)/n*tour, s[i+1]), (j/n*tour, s[i+1])]; F += [(a, b, d), (a, d, c)]; U += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    if not ferme: k = (m-1)*n; F += [(k, k+j, k+j+1) for j in range(1, n-1)]; U += [((0, 0), (.01, 0), (.01, .01))]*(n-2)
    return np.array(A), np.array(F), np.array(U)


class Corps:
    """Morceaux empiles : sommets, triangles, poids, genre, ciel, matiere, uv des morceaux de fer."""
    def __init__(s): s.v, s.f, s.w, s.g, s.ao, s.fer, s.uv, s.n = [], [], [], [], [], [], [], 0
    def ajoute(s, v, f, w, g, ao, uv=None): s.v.append(v); s.f.append(f+s.n); s.w += w; s.g.append(np.broadcast_to(g, (len(v), 4))); s.ao.append(np.broadcast_to(ao, len(v))); s.fer.append(np.full(len(f), uv is not None)); s.uv.append(v[f][:, :, :2] if uv is None else uv); s.n += len(v)
    def fini(s): return [np.concatenate(x) for x in (s.v, s.f, s.g, s.ao, s.fer, s.uv)]+[s.w]


def peau(C, K):
    """Corps puis tete : rend le BVH commun."""
    T = ('tete', 'tete-', 'machoire'); L = K.L; bouge = lambda v, n: v+n*(relief(v)+ecorche(v)[1]*(.3+.7*lisse(-1.0, -.90, v[:, 1])))[:, None]; dent = np.array([b for _, b, *_ in dents()])
    M = [principal(*allege(*rc.maillage([x for x in L if x[0] not in T], PAS_CORPS, V(-1.1, -1.55, -.12), V(1.1, .62, .86)), TRI_CORPS, bouge, True)), principal(*allege(*rc.maillage([x for x in L if x[0] in T or x[0] == 'cou' and x[1][4] == .115], PAS_TETE, O+V(-.22, -.34, -.26), O+V(.22, .26, .24)), TRI_TETE, bouge))]
    tv = np.r_[M[0][0], M[1][0]]; A = BVHTree.FromPolygons(tv.tolist(), np.r_[M[0][1], M[1][1]+len(M[0][0])].tolist())
    for k, (v, f) in enumerate(M):
        N, w = poids(v, L if k == 0 else [x for x in L if x[0] in T]); n = normales(v, f); a = ecorche(v)[0]; nu = lisse(.012, .002, np.min([rc.distance(P, v) for P in K.nus], 0))*lisse(-.3, .2, n[:, 2]+.4*(k == 1)); g = np.zeros((len(v), 4)); t = (v-O)*[1, -1, 1]
        if k: gencive = np.exp(-(np.sqrt(((v[:, None]-dent[None])**2).sum(-1)).min(1)/.016)**2); g[:, 2] = np.clip(np.maximum(gencive*.55, lisse(.030, .018, abs(t[:, 2]+.092))*lisse(.262, .235, t[:, 1]+2.2*t[:, 0]**2)), 0, 1); oeil = np.linalg.norm(abs(t)-[.058, .196, .006], axis=1) < .0225; g[:, 1] = oeil; nu[oeil] = 0; a = np.maximum(a*.8, gencive*.8); a[oeil] = 0
        g[:, 0] = nu; g[:, 3] = a*(1-nu); C.ajoute(v, f, [{b: w[i, j] for i, b in enumerate(N) if w[i, j] > .02} for j in range(len(v))], g, occlusion(v, n, A))
        if k == 0: ecailles(C, v, n, a, N, w)
    return A


def ecailles(C, v, n, a, N, w, nombre=15):
    """Plaques de peau brulee decollees du bord des plaies, recourbees : grille 4 x 4 a deux faces."""
    rng = np.random.default_rng(8); pris = []; J = np.linspace(0, 1, 4)
    for i in rng.permutation(np.where((a > .3) & (a < .6) & (v[:, 2] > .30) & (v[:, 1] > -.9))[0]):
        if len(pris) >= nombre: break
        if pris and np.linalg.norm(v[pris]-v[i], axis=1).min() < .085: continue
        pris.append(i); d = unit(np.cross(n[i], rng.normal(size=3))); l, g = rng.uniform(.045, .095), rng.uniform(.035, .070); c_ = np.cross(n[i], d); enroule = rng.uniform(.7, 1.7); G = []
        for t in J:
            q = v[i]-n[i]*.006+(d*np.sin(enroule*t)+n[i]*(1-np.cos(enroule*t)))*l/enroule
            for u in J-.5: G.append(q+c_*g*u*2*.5*(1-.35*t+.3*rng.normal(0, .5)*t)+n[i]*.012*(u*2)**2*t+d*rng.normal(0, .006)*t)
        G = np.array(G); nn = np.cross(G[4]-G[0], G[1]-G[0]); ep = unit(nn)*.0035; F = [t for y in range(3) for x in range(3) for b in (y*4+x,) for t in ((b, b+4, b+1), (b+1, b+4, b+5))]; F = np.array(F+[(p+16, r+16, q+16) for p, q, r in F]); W = {b: w[k, i] for k, b in enumerate(N) if w[k, i] > .02}
        face = np.r_[np.ones(16), np.zeros(16)] if ep@n[i] < 0 else np.r_[np.zeros(16), np.ones(16)]; C.ajoute(np.r_[G+ep, G-ep], F, [W]*32, np.c_[np.zeros((32, 3)), face*.9], .55+.3*np.tile(np.repeat(J, 4), 2))
    print('ecailles', len(pris))


def dents():
    """Deux rangs de coins emousses qui se croisent, serres jusqu'a se fendre : (os, base, pointe, rayon)."""
    rng = np.random.default_rng(12); Q = np.array([(-x, y) for x, y in ARC]+ARC[-2::-1]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; R = []
    for o, n, z0, sens in (('tete', 14, DENT_HAUT, -1), ('machoire', 13, DENT_BAS, 1)):
        for t in np.linspace(.15, .85, n)+rng.uniform(-.008, .008, n)+(.35/n if sens > 0 else 0):
            t = min(t, .98); b = np.array([np.interp(t*s[-1], s, Q[:, i]) for i in range(2)]); sort = unit(b-[0, .10]); h = rng.uniform(.040, .058)*(1.18 if .12 < abs(t-.5) < .2 else 1); casse = rng.random() < .2; h *= .55 if casse else 1
            for u in ((-.004, .004) if rng.random() < .25 else (0,)): R.append((o, tr(*(b+sort*.002+u*np.array([sort[1], -sort[0]])), z0+CHUTE*b[0]**2+sens*.002), tr(*(b+sort*rng.uniform(-.002, .010)+u*2.4*np.array([sort[1], -sort[0]])), z0+CHUTE*b[0]**2+sens*h), rng.uniform(.0125, .0155)*(.62 if u else 1)))
    return R


def fer(C, A):
    """Griffes, eclats et maillons, dans l'emplacement de matiere fer."""
    NU = [1., 0, 0, 0]
    for c, s in COTES:
        for i, D in enumerate(doigts()+orteils()):
            o = f'd{i}1{c}' if i < 4 else 'pied'+c; D = [p*[s, 1, 1] for p in D]; r = .0200 if i < 4 else .0165; d = unit(D[2]-D[1]); b = D[2]-d*.022+Z*.004; P = [b, D[2]+d*.018+Z*.006, D[2]*.48+D[3]*.52+Z*.022, D[3]]; v, f, u = balaye(P, [r*1.05, r, r*.66, r*.10], 6, .72); C.ajoute(v, dehors(v, f), [{o: 1.}]*len(v), NU, .8, u)
    rng = np.random.default_rng(4)
    for i, (p, d, l, r, _) in enumerate(ECLATS):
        d = unit(d); c_ = unit(np.cross(d, V(*rng.normal(size=3)))); lame = i % 3 != 1; k = r if lame else r*.62; P = [p-d*.05, p+d*l*.40+c_*l*.012, p+d*l*.78-c_*l*rng.uniform(0, .05), p+d*l]
        v, f, u = balaye(P, [k*rng.uniform(.85, 1.), k*rng.uniform(.95, 1.25), k*rng.uniform(.75, 1.), k*rng.uniform(.45, .85)], 5, .28 if lame else .9, rng.uniform(-.12, .12)); x = (v[-5:]-P[-1])@c_; v[-5:] += d*(x*rng.uniform(1.6, 2.6)+rng.uniform(-.008, .008, 5))[:, None]; C.ajoute(v, dehors(v, f), [{f'eclat{i}': 1.}]*len(v), NU, .9, u)
    chaine(C, A, NU)


CHAINE = [(V(-.33, -.66), 'cage'), (V(-.25, -.58), 'cage'), (V(-.165, -.505), 'cage'), (V(-.075, -.43), 'dos'), (V(.02, -.37), 'dos'), (V(.115, -.31), 'dos'), (V(.20, -.245), 'dos')]


FRONT = [[(.010, .258), (.034, .276), (.062, .258), (.110, .238), (.116, .196), (.140, .160), (.118, .096), (.134, .030), (.104, -.016), (.098, -.074), (.050, -.066), (.034, -.108), (.007, -.062), (.026, -.012), (.004, .044), (.026, .098), (.004, .150), (.022, .206)],
         [(-.010, .258), (.006, .204), (-.012, .152), (.006, .100), (-.014, .070), (-.052, .048), (-.078, .064), (-.127, .078), (-.122, .118), (-.143, .150), (-.114, .186), (-.118, .226), (-.066, .246), (-.040, .272)], [(-.022, .038), (-.012, -.008), (-.030, -.060), (-.058, -.050), (-.092, -.086), (-.104, -.020), (-.132, .004), (-.112, .046), (-.078, .034)]]
POSE_FRONT = [(0., 0., .004), (.05, -.07, .000), (-.16, .10, .009)]  # bascule laterale, bascule avant, hauteur


def front(C, A):
    """Plaque frontale en trois eclats : coque d'ellipsoide au contour brise, bord biseaute."""
    rng = np.random.default_rng(6); coque = lambda q, h: np.c_[q, (.116+h)*np.maximum(1-(q[:, 0]/.168)**2-((q[:, 1]-.070)/.218)**2, .02)**.40+.012*np.exp(-(q[:, 0]/.030)**2)+.018*fbm(np.c_[q, 0*q[:, 0]], 13., 2, 5)+.018]
    for Q, (la, av, haut) in zip(FRONT, POSE_FRONT):
        Q = np.array(Q); g = Q.mean(0); m = len(Q); an = lambda k, h, b=0.: coque(g+(Q-g)*k, h)+rng.normal(0, b, (m, 3)); P = np.r_[an(1.02, -.026), an(1., .004), an(.91, .0150, .0022), an(.52, .014, .0055), coque(g[None], .013)]; c = P[-1].copy(); P = (P-c)@(rot(V(0, 1, 0), la)@rot(X, av)).T+c+Z*haut
        F = [t for a in range(3) for j in range(m) for t in ((a*m+j, a*m+(j+1) % m, (a+1)*m+(j+1) % m), (a*m+j, (a+1)*m+(j+1) % m, (a+1)*m+j))]+[(3*m+j, 3*m+(j+1) % m, 4*m) for j in range(m)]; v = O+P*[1, -1, 1]; F = np.array(F); t = v[F]; F = F if np.cross(t[-1, 1]-t[-1, 0], t[-1, 2]-t[-1, 0])[2] > 0 else F[:, ::-1]
        C.ajoute(v, F, [{'tete': 1.}]*len(v), [1., 0, 0, 0], np.r_[np.full(m, .15), np.full(m, .5), np.full(m, .95), np.full(m+1, .85)])


def chaine(C, A, NU, demi=.030, large=.028, fil=.0105):
    """Bout de chaine avale par le dos : maillons droits aux bouts ronds, un sur deux de chant, a moitie noyes."""
    S = [V(*A.ray_cast(Vector((*q, 1.2)), Vector((0, 0, -1)))[0]) for q, _ in CHAINE]
    for i, (_, o) in enumerate(CHAINE):
        n = V(*A.ray_cast(Vector((*S[i][:2], 1.2)), Vector((0, 0, -1)))[1]); t = unit(S[min(i+1, len(S)-1)]-S[max(i-1, 0)]); n = unit(n-t*(n@t)); l = np.cross(n, t); e = l if i % 2 else unit(n+l*.35); c = S[i]+n*(.004 if i % 2 else -.004)
        P = [c+t*(np.sign(np.cos(a))*demi+large*np.cos(a))+e*large*np.sin(a) for a in np.linspace(0, 2*np.pi, 11)[:-1]+.314]; v, f, u = balaye(P, [fil]*10, 5, ferme=True); C.ajoute(v, dehors(v, f), [{o: 1.}]*len(v), NU, .75, u)


def construit():
    K = volumes(); C = Corps(); A = peau(C, K)
    for o, b, p, r in dents(): d = p-b; v, f, _ = balaye([b-d*.25, b+d*.45, p], [r, r*1.02, r*.74], 5, .75, .1); C.ajoute(v, dehors(v, f), [{o: 1.}]*len(v), [1., 0, 0, 0], np.repeat([.40, .75, .95], 5))
    front(C, A); fer(C, A); return C.fini()


# --- mouvements
def courbe(t, cles):
    """Hermite monotone : pas de depassement entre deux cles."""
    T, Y = np.array([c[0] for c in cles], float), np.array([c[1] for c in cles], float); Y = Y.reshape(len(T), -1); h = np.diff(T)[:, None]; d = np.diff(Y, axis=0)/h; m = np.zeros_like(Y)
    a, b = d[:-1], d[1:]; ok = a*b > 0; m[1:-1] = np.where(ok, 2*a*b/np.where(ok, a+b, 1), 0); t = np.clip(t, T[0], T[-1]); i = min(np.searchsorted(T, t, 'right')-1, len(T)-2); u = (t-T[i])/h[i, 0]
    r = (2*u**3-3*u**2+1)*Y[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*Y[i+1]+(u**3-u*u)*h[i]*m[i+1]; return r if len(r) > 1 else float(r[0])


PRISES = dict(mainG=(V(.55, -1.27, .10), V(.02, -1, 0)), mainD=(V(-.75, -.89, .10), V(-.40, -.92, 0)), piedG=(V(.54, .17, .125), V(.46, -.88, 0)), piedD=(V(-.40, .54, .125), V(-.22, -.97, 0)))


def niche(t):
    """Accroche, souffle fort toutes les deux secondes ; a 4 s un spasme, la main droite lache et replante ses griffes."""
    w = np.pi*t; s = .5-.5*np.cos(w+.45*np.sin(w)); e = np.exp(-((t-4)/.20)**2); x = e*np.sin(2*np.pi*5*(t-4)); r = courbe(t, ((0, 0), (4.0, 0), (4.17, 1), (4.27, .85), (4.36, 0), (6, 0)))
    P = dict(racine=V(.008*x, 0, -.035+.010*s), roulis=3-3*x, tangages=[0, -1.5*s, 1.5*s, 3*s+4*e, -4+2*s-9*e], lacets=[-5, 4, 4+2*x, 4+4*x, -4+6*x], tete=(-16+3*s-12*e+3*x, 6+13*x, 5+9*x), machoire=.8*s-1.2*e, flanc=.024*s-.012*e, hausse=.008*s+.030*e, herisse=.10*s+.75*e, flexG=0, flexD=-26*r, **PRISES)
    P['mainD'] = (PRISES['mainD'][0]+V(-.01, .02, .085)*r, PRISES['mainD'][1]); return P


def guet(t):
    """Il cesse de respirer, retourne la tete par-dessus l'epaule droite, se herisse, tient la pose, puis s'en detourne."""
    P = niche(0); k = lambda *c: courbe(t, c); g = k((0, 0), (.22, -.12), (.62, 1.06), (.9, 1), (3.45, 1), (4.5, .05), (5, 0)); h = k((0, 0), (.62, .05), (.88, 1.2), (1.2, 1), (3.5, 1), (4.3, .1), (5, 0)); f = h*(.6*np.sin(t*41)+.4*np.sin(t*57+1)); p = k((0, 0), (2.1, 0), (2.42, 1), (3.3, 1), (3.8, 0), (5, 0)); s = k((0, 0), (3.7, 0), (4.35, 1), (5, 0))
    P['racine'] = P['racine']+V(-.02*g, .02*g, .035*g); P['roulis'] += -7*g; P['tangages'] = np.array(P['tangages'])+np.array([1, 3, 6, 8, 17])*g+[0, 0, .2*f, .3*f, .3*f]; P['lacets'] = np.array(P['lacets'])+np.array([-2, -4, -5, -5, -12])*g
    a, l, r = P['tete']; P['tete'] = (a+(46+5*p)*g+.6*f, l-(24+9*p)*g+.5*f, r-(8+13*p)*g); P['machoire'] = 2.4*h*(1-.5*p)+.4*f; P['flanc'] = .020*h+.018*s; P['hausse'] = .045*h+.006*s; P['herisse'] = h; return P


DECALAGE = dict(piedG=0., mainG=.25, piedD=.5, mainD=.75)


def grimpe(t):
    """Reptation, un seul membre leve a la fois ; la paroi recule de VITESSE metres par seconde."""
    c = lambda n: 2*np.pi*(t/GRIMPE+DECALAGE[n]); lb, lc = -7*np.cos(c('piedG')-.5), -8*np.cos(c('mainG')-.5); w = 2*np.pi*t/GRIMPE
    P = dict(racine=V(.018*np.sin(c('piedG')), 0, -.030+.010*np.cos(2*w)), roulis=5*np.sin(c('mainG')), tangages=[0, 0, 0, 2, -2+2*np.sin(2*w)], lacets=[lb]+[(lc-lb)/3]*3+[-lc*.6], tete=(-8+3*np.sin(2*w+1), -lc*.5, 4*np.sin(w)), machoire=0, flanc=.010+.010*np.sin(2*w), hausse=.006, herisse=.25+.12*np.sin(2*w))
    for n, x, y, d in (('main', .61, -1.00, V(.10, -1, 0)), ('pied', .48, .25, V(.34, -.94, 0))):
        for o, s in COTES:
            f = (t/GRIMPE+DECALAGE[n+o]) % 1; u = max(f-APPUI, 0)/(1-APPUI); av = f/APPUI-.5 if f < APPUI else .5-lisse(0, 1, u); lev = np.sin(np.pi*u)**.8
            P[n+o] = (V(s*(x+.03*lev), y+FOULEE*av, (.10 if n == 'main' else .125)+.085*lev), d*[s, 1, 1]); P['flex'+o] = -24*lev if n == 'main' else P.get('flex'+o, 0)
    return P


def saut(t):
    """D'un toit a l'autre : il se tasse, se detend a .5 s, vole allonge, se recoit a 1.4 s et reprend prise. Le trajet en arc est donne par le jeu."""
    k = lambda *c: courbe(t, c); P = niche(0)
    tas = k((0, 0), (.34, 1), (.46, 1), (.56, 0), (1.36, 0), (1.50, 1), (1.72, .8), (2.2, 0)); vol = k((0, 0), (.44, 0), (.64, 1), (1.12, 1), (1.38, 0), (2.2, 0)); prend = k((0, 0), (.95, 0), (1.30, 1), (1.42, 0), (2.2, 0)); f = tas*np.sin(t*47)
    P['racine'] = P['racine']+V(0, .16*tas-.02*vol, -.075*tas+.10*vol); P['roulis'] *= 1-vol; P['tangages'] = np.array(P['tangages'])*(1-vol)+np.array([2, 3, 4, 4, 9])*vol+np.array([0, -2, -3, -4, 9])*tas; P['lacets'] = np.array(P['lacets'])*(1-vol)
    a, l, r = P['tete']; P['tete'] = (a+22*vol+14*tas+1.2*f, l*(1-vol), r*(1-vol)+7*vol); P['machoire'] = 24*vol+5*tas; P['flanc'] = .024*tas-.010*vol; P['hausse'] = .045*vol; P['herisse'] = .3*tas+1.0*vol; P['flexG'] = P['flexD'] = -30*vol+16*tas
    for c, s in COTES:
        m, d = P['main'+c]; pi, e = P['pied'+c]
        air = V(s*.50, -1.60-(.05 if s > 0 else 0), .46); q = V(s*.58, -1.42, .20)
        P['main'+c] = ((m*(1-vol)+air*vol)*(1-prend)+q*prend+V(0, .05*tas, 0), unit(d*(1-vol)+V(s*.22, -.95, .10)*vol))
        lache = V(s*(.30 if s > 0 else .24), .86 if s > 0 else .74, .30 if s > 0 else .20); ram = V(s*.50, .16, .14)
        P['pied'+c] = ((pi*(1-vol)+lache*vol)*(1-prend)+ram*prend, unit(e*(1-vol)+V(s*.20, -.30, -.62)*vol))
    return P


def base(d, n):
    d = unit(d); s = unit(np.cross(d, n)); return np.stack([s, d, np.cross(s, d)], 1)


def resout(P):
    """Pose -> nom -> (rotation globale, position de tete)."""
    R, T = {}, {}; dg = np.pi/180
    def suit(n, Rg=None): p = B[n][0]; T[n] = T[p]+R[p]@(B[n][1]-B[p][1]); R[n] = R[p] if Rg is None else Rg
    R['racine'] = np.eye(3); T['racine'] = B['racine'][1]+P['racine']; a = l = 0.
    for i, n in enumerate(('bassin', 'rein', 'dos', 'cage', 'cou')): a += P['tangages'][i]; l += P['lacets'][i]; suit(n, rot(Z, l*dg)@rot(X, -a*dg)@rot(V(0, 1, 0), P['roulis']*(1-.12*i)*dg))
    ta, ly, ro = P['tete']; suit('tete', R['cou']@rot(Z, ly*dg)@rot(X, -ta*dg)@rot(V(0, 1, 0), ro*dg)); suit('machoire', R['tete']@rot(X, P['machoire']*dg))
    def deux(h, k, cible, pole):
        """Os h puis k vers une cible, pli du cote du pole."""
        H = T[h]; la, lb = np.linalg.norm(B[h][2]-B[h][1]), np.linalg.norm(B[k][2]-B[k][1]); d = cible-H; assert np.linalg.norm(d) < .985*(la+lb), (h, np.linalg.norm(d)); D = np.linalg.norm(d); u = d/D; x = (la*la-lb*lb+D*D)/(2*D); v = unit(pole-(pole@u)*u); K = H+u*x+v*np.sqrt(max(la*la-x*x, 0))
        n0 = np.cross(B[h][2]-B[h][1], B[k][2]-B[k][1]); n1 = np.cross(K-H, cible-K); R[h] = base(K-H, n1)@base(B[h][2]-B[h][1], n0).T; T[k] = K; R[k] = base(cible-K, n1)@base(B[k][2]-B[k][1], n0).T
    for c, s in COTES:
        mir = V(s, 1, 1); suit('flanc'+c); T['flanc'+c] += R['dos']@V(s*.8, 0, .6)*P['flanc']; suit('clavicule'+c); T['clavicule'+c] += R['cage']@V(0, -.2, 1)*P['hausse']
        for h, k, bout, axe, pole in (('bras', 'avant', 'main', AXE_MAIN, V(s*.8, .60, .42)), ('cuisse', 'jambe', 'pied', AXE_PIED, V(s*.75, -.55, .55))): suit(h+c); cible, d = P[bout+c]; deux(h+c, k+c, cible, pole); T[bout+c] = cible; R[bout+c] = base(d, -Z)@base(axe*mir, -Z).T
        for i in range(4):
            axe = unit(np.cross(B[f'd{i}1{c}'][1]-B[f'd{i}0{c}'][1], -Z))
            for j in range(2): n = f'd{i}{j}{c}'; suit(n); R[n] = R[B[n][0]]@rot(axe, P['flex'+c]*(.8, 1.)[j]*dg)
    for i, (_, d, *_) in enumerate(ECLATS): n = f'eclat{i}'; d = unit(d); suit(n); T[n] += R[n]@d*.030*P['herisse']; R[n] = R[n]@rot(unit(np.cross(d, Z)), .42*P['herisse'])
    return R, T


# --- Blender
CLIPS = (('Niche', niche, NICHE), ('Guet', guet, GUET), ('Grimpe', grimpe, GRIMPE), ('Saut', saut, SAUT))


def objet(S, v, f, g, ao, est_fer, uv, W):
    """Maillage a deux matieres, trois jeux d'uv, couleur genre et poids."""
    g = g.copy(); m = np.unique(f[est_fer]); g[m] = np.c_[np.clip(ao[m], 0, 1)**(1/2.2), np.full((len(m), 3), (.73, 0, 1.))]   # le fer suit la matiere des decors : ciel, clarte, rebond, hauteur
    me = bpy.data.meshes.new('Rage'); me.from_pydata(v.tolist(), [], f.tolist()); [me.materials.append(bpy.data.materials.new(n)) for n in ('demon', 'fer')]; me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.polygons.foreach_set('material_index', est_fer.astype(np.int32)); me.update()
    x = np.zeros(len(v)*3); me.vertices.foreach_get('normal', x); n = x.reshape(-1, 3); k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = f.reshape(-1); assert len(me.loops) == len(li)
    for nom, U in (('repos', uv.reshape(-1, 2)), ('hauteur', np.stack([v[:, 2], ao], 1)[li]), ('plans', k[li, :2])): me.uv_layers.new(name=nom).data.foreach_set('uv', U.astype(np.float32).ravel())
    me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER').data.foreach_set('color_srgb', g[li].astype(np.float32).ravel()); ob = bpy.data.objects.new('Rage', me); S.collection.objects.link(ob); G = {}
    for i, d in enumerate(W):
        for o, x in d.items(): G.setdefault(o, []).append((i, x))
    for o, l in G.items():
        q = ob.vertex_groups.new(name=o)
        for i, x in l: q.add([i], float(x), 'REPLACE')
    return ob


def squelette(S):
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); S.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, b) in B.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); ar.animation_data_create().action = bpy.data.actions.new('Rage')
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    return ar, {b.name: np.array(b.matrix_local) for b in ad.bones}


def cle(ar, M0, R, T, image, avant):
    M = {}
    for o in B: m = np.eye(4); m[:3, :3] = R[o]@M0[o][:3, :3]; m[:3, 3] = T[o]; M[o] = m
    for o, (p, *_) in B.items():
        L = np.linalg.inv(M0[p])@M0[o] if p else M0[o]; Q = np.linalg.inv(M[p])@M[o] if p else M[o]; mat = Matrix((np.linalg.inv(L)@Q).tolist()); pb = ar.pose.bones[o]; q = mat.to_quaternion()
        if o in avant and avant[o].dot(q) < 0: q.negate()
        avant[o] = q; pb.rotation_quaternion = q; pb.location = mat.to_translation(); pb.keyframe_insert('rotation_quaternion', frame=image); pb.keyframe_insert('location', frame=image)


def anime(ar, M0):
    debut, D = 1, {}
    for nom, f, duree in CLIPS:
        n = round(duree*IPS); avant = {}; boucle = f not in (guet, saut)
        for j in range(n+1): cle(ar, M0, *resout(f(j/IPS % duree if boucle else j/IPS)), debut+j, avant)
        print('CLIP', nom, debut, debut+n); D[nom] = debut; debut += n+10
    return D, debut-10


def instantanes(S, ob, D, chemin):
    """Sommets deformes a quelques images, pour les mesures contre le decor."""
    R = {}
    for nom, im in (('niche', D['Niche']), ('spasme', D['Niche']+123), ('guet', D['Guet']+30), ('guet2', D['Guet']+80), *((f'grimpe{k}', D['Grimpe']+k) for k in range(0, 33, 4)), *((f'n{k}', D['Niche']+k) for k in range(0, 180, 20)), *((f'g{k}', D['Guet']+k) for k in range(10, 150, 10))):
        S.frame_set(im); e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co', q); R[nom] = q.reshape(-1, 3)
    np.savez_compressed(chemin, tri=np.array([t.vertices[:] for t in ob.data.polygons]), **R)


def main():
    a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = IPS; v, f, g, ao, est_fer, uv, W = construit()
    print('triangles', len(f), 'dont fer', est_fer.sum(), 'sommets', len(v), 'etendue', v.min(0).round(2), v.max(0).round(2), 'ciel', np.percentile(ao, [5, 50, 95]).round(2), 'a vif', (g[:, 3] > .5).mean().round(2))
    ob = objet(S, v, f, g, ao, est_fer, uv, W); ar, M0 = squelette(S); ob.parent = ar; ob.modifiers.new('a', 'ARMATURE').object = ar; D, S.frame_end = anime(ar, M0); S.frame_start = 1; print('vitesse', round(VITESSE, 3), 'm/s, os', len(B))
    if len(a) > 3: instantanes(S, ob, D, a[3])
    S.frame_set(1); ob.select_set(True); ar.select_set(True); bpy.context.view_layer.objects.active = ar
    if a[0] != '-': bpy.ops.export_scene.fbx(filepath=a[0], use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')
    if len(a) > 1 and a[1] != '-': import presence_rage_vues; presence_rage_vues.vues(S, ob, g, ao, est_fer, v, D, a[1], a[2] if len(a) > 2 else '')


if __name__ == '__main__': main()
