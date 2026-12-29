"""Mains du pere par champ de distance. blender -b -P mains.py -- sortie.npz
Repere d'une main gauche a plat : poignet a l'origine, doigts vers +y, dos vers +z, pouce vers +x. Metres."""
import bpy, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forme import bruit
from uzhrael_corps import champ, base
from mathutils import kdtree
V = lambda *a: np.array(a, float)
H = .00095
MCP = [V(.029, .096, .003), V(.0075, .100, .006), V(-.0135, .095, .004), V(-.032, .085, -.002)]
OS = [(.044, .025, .0165), (.049, .029, .0175), (.046, .0275, .0175), (.035, .020, .016)]
RAY = [(.0098, .0090, .0092, .0076, .0067), (.0100, .0091, .0094, .0078, .0068), (.0094, .0085, .0088, .0073, .0064), (.0083, .0074, .0077, .0064, .0056)]


def chaine(o, lg, plis, ecart):
    """Articulations d'un doigt : flexion cumulee vers la paume, ecart lateral constant."""
    P = [o]; D = []; a = 0
    for l, f in zip(lg, plis):
        a += f; d = V(np.sin(ecart)*np.cos(a), np.cos(ecart)*np.cos(a), -np.sin(a)); P.append(P[-1]+d*l); D.append(d)
    return P, D


def main(plis, ecarts, pouce, poignet):
    """plis : trois flexions par doigt ; pouce : base, articulation, pointe et dos ; poignet : direction de l'avant-bras."""
    L, N = [], []
    def c(a, b, ra, rb, k=.004): L.append(('c', a, b, ra, rb, k, 1))
    def e(o, r, R=None, k=.004, s=1): L.append(('e', o, V(*r), np.eye(3) if R is None else R, 0, k, s))
    fb = poignet/np.linalg.norm(poignet)
    e(V(0, .052, -.001), (.036, .052, .0125), None, .008); e(V(-.004, .082, .001), (.036, .024, .0115), None, .008)
    e(V(-.026, .042, -.007), (.014, .036, .0125), None, .008); e(V(.018, .036, -.008), (.017, .030, .0135), base(V(0, 0, 1), V(.9, -.35, 0)), .008)
    c(V(0, .012, 0), fb*.05, .0185, .0205, .012); e(fb*.018+V(-.021, 0, .009), (.0085, .010, .008), None, .007); e(fb*.03, (.0275, .05, .0195), base(V(0, 0, 1), V(1, 0, 0)), .010); c(fb*.05, fb*.16, .024, .031, .012)
    doigts = []
    for i, (o, lg, r) in enumerate(zip(MCP, OS, RAY)):
        P, D = chaine(o, lg, plis[i], ecarts[i]); doigts.append((P, D, r))
        x = V(np.cos(ecarts[i]), -np.sin(ecarts[i]), 0)
        c(V(o[0]*.45, .020, .004), o+V(0, -.004, .0015), .0062, .0088, .006)                      # metacarpien
        c(V(o[0]*.30, .012, .0135), o+V(0, -.004, .0098), .0016, .0021, .0035)                     # tendon
        e(o+V(0, 0, .0022), (.0098, .0115, .0098), None, .005)                                    # jointure
        for j in range(3):
            c(P[j], P[j+1], r[[0, 2, 3][j]]*(.98 if j else 1.02), r[[1, 3, 4][j]]*.93, .0045)
            m = (P[j]+P[j+1])/2; n = np.cross(x, D[j]); e(m-n*r[1]*.36, (r[1]*.86, lg[j]*.40, r[1]*.70), np.stack([x, D[j], n], 1), .004)  # pulpe
            if j: e(P[j]+n*.0012, (r[2 if j == 1 else 3]*1.06, .0072, r[2 if j == 1 else 3]*1.02), np.stack([x, D[j], n], 1), .003)
        n = np.cross(x, D[2]); R = np.stack([x, D[2], n], 1); q = P[3]+n*r[4]*.80-D[2]*.0022; l = r[4]*.86; e(q, (l, .0080, .0022), R, .0007); N.append((q, R, l, .0080))
    A, B, C, dos = pouce; x = np.cross(C-B, dos); x /= np.linalg.norm(x)
    c(V(.012, .014, -.006), A, .0115, .0120, .008); e(A, (.0118, .0118, .0112), None, .005); c(A, B, .0108, .0098, .006); e(B, (.0112, .0112, .0106), None, .004); c(B, C, .0104, .0086, .005)
    d = (C-B)/np.linalg.norm(C-B); n = np.cross(x, d); e((B+C)/2-n*.0035+d*.004, (.0098, .0135, .0076), np.stack([x, d, n], 1), .004)
    R = np.stack([x, d, n], 1); q = C+n*.0066-d*.0015; e(q, (.0080, .0098, .0024), R, .0007); N.append((q, R, .0080, .0098)); doigts.append(([A, B, C], [(B-A)/np.linalg.norm(B-A), d], (.0108,)*5))
    c(A, V(.030, .080, -.004), .0052, .0050, .012)                                                 # peau entre pouce et index
    for a, b, g in ((V(-.022, .070, .0125), V(-.012, .040, .0150), .0013), (V(-.012, .040, .0150), V(-.004, .010, .0165), .0014), (V(.004, .074, .0150), V(-.012, .040, .0150), .0011), (V(.016, .060, .0135), V(.010, .022, .0160), .0012)): c(a, b, g, g, .003)  # veines
    pts = np.array([p for P, _, _ in doigts for p in P]+[V(0, 0, 0), fb*.16]); lo, hi = pts.min(0)-.034, pts.max(0)+.034
    import openvdb
    S, lo = champ([(k, *[np.asarray(t, float) if np.ndim(t) else t for t in r]) for k, *r in L], H, lo, hi)
    g = openvdb.FloatGrid(3*H); g.copyFromArray(np.ascontiguousarray(np.clip(S, -3*H, 3*H))); v, q = g.convertToQuads(0.)
    return v*H+lo, q.astype(np.int64), doigts, N, fb


def normales(v, q):
    f = np.cross(v[q[:, 2]]-v[q[:, 0]], v[q[:, 3]]-v[q[:, 1]]); n = np.zeros_like(v)
    for k in range(4): np.add.at(n, q[:, k], f)
    return n/np.linalg.norm(n, axis=1, keepdims=True).clip(1e-12)


def pas(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


def peau(v, q, doigts, N, fb):
    """Plis des jointures, rides, puis couleur de peau morte, bouts livides, terre dans les creux."""
    n = normales(v, q); d = np.zeros(len(v)); livide = np.zeros(len(v)); pli = np.zeros(len(v))
    for i, (P, D, r) in enumerate(doigts):
        for j in range(1, len(P)-1):
            o, a = P[j], D[j]+D[j-1]; a = a/np.linalg.norm(a); w = v-o; t = w@a; pr = np.exp(-(np.linalg.norm(w, axis=1)/.0135)**4); up = n@np.cross(np.cross(a, V(0, 0, 1)) if abs(a[2]) < .95 else V(1, 0, 0), a); dos = pas(.15, .65, up); ps = pas(.2, .7, -up)
            on = t+.0011*bruit(v, 180., 5+i)
            s = np.zeros(len(v))
            for z, f in ((-.0046, .6), (-.0018, 1.), (.0010, .95), (.0040, .55)): s += f*np.exp(-((on-z)/.00062)**2)*dos
            for z, f in ((-.0008, 1.), (.0014, .6)): s += f*np.exp(-((on-z)/.00060)**2)*ps
            d -= .00062*s*pr; pli = np.maximum(pli, s*pr)
        w = v-P[-1]; livide = np.maximum(livide, 1-pas(.004, .034, np.linalg.norm(w, axis=1)))
    fin = bruit(v, 520., 11)*.00010+bruit(v, 1100., 12)*.00006; tr = np.abs(bruit(v*V(1, 1, 1), 260., 13)); rides = np.exp(-(tr/.07)**2); d -= .00016*rides*pas(.0, .4, n[:, 2]); d += fin
    ongle = np.zeros(len(v)); bord = np.zeros(len(v))
    for o, R, l, g in N:
        w = (v-o)@R; e = np.sqrt((w[:, 0]/l)**2+(w[:, 1]/g)**2); u = (w[:, 2] > -.0008) & (w[:, 2] < .004); m = pas(1.0, .90, e)*u; ongle = np.maximum(ongle, m); bord = np.maximum(bord, np.exp(-((e-1.02)/.10)**2)*u); d = d*(1-m)+m*(.00010*np.sin(w[:, 0]/l*22))
    v = v+n*d[:, None]; g1, g2, g3 = bruit(v, 38., 21), bruit(v, 95., 22), bruit(v, 240., 23)
    c = V(.37, .32, .275)*(1+.13*g1+.10*g2+.08*g3)[:, None]
    marbre = pas(.0, .12, .07-np.abs(bruit(v, 42., 31)))*pas(-.3, .6, g1); c = c*(1-.30*marbre[:, None])+V(.20, .15, .19)*(.30*marbre[:, None])
    c = c*(1-.70*livide[:, None])+V(.150, .125, .150)*(.70*livide[:, None])
    terre = np.clip(.95*np.minimum(pli, 1)+.55*rides*pas(-.3, .5, g1)+.30*pas(-.1, .7, g2+.4*g1+.5*g3), 0, 1)*.8; c = c*(1-terre[:, None])+V(.075, .052, .036)*terre[:, None]
    c = c*(1-ongle[:, None])+(V(.27, .225, .165)*(1+.25*g3)[:, None])*ongle[:, None]; b = np.clip(bord, 0, 1)*.85; c = c*(1-b[:, None])+V(.045, .032, .025)*b[:, None]
    return v, np.clip(c, .01, .8)


def allege(v, q, c, faces):
    me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = faces/(2*len(q)); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    w = np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co', w); w = w.reshape(-1, 3); t = np.zeros(len(e.loop_triangles)*3, 'i4'); e.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
    n = normales(v, q); k = kdtree.KDTree(len(v)); [k.insert(p, i) for i, p in enumerate(v)]; k.balance(); i = np.array([k.find(p)[1] for p in w]); return w, t, c[i], n[i]


def ik(A0, C, l1, l2, plie):
    """Coude d'une chaine de deux os, plie du cote donne."""
    d = C-A0; L = min(np.linalg.norm(d), (l1+l2)*.9995); u = d/np.linalg.norm(d); x = (l1*l1-l2*l2+L*L)/(2*L); h = np.sqrt(max(l1*l1-x*x, 0)); p = plie-u*(plie@u); return A0+u*x+p/np.linalg.norm(p)*h


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--')+1]; r = np.radians; res = {}
    # posee : doigts detendus, legerement ecartes ; l'avant-bras remonte vers le corps
    A = V(.044, .052, -.012); B = V(.0585, .080, -.0145); C = V(.064, .101, -.0165)
    posee = main([r([7, 14, 7]), r([6, 13, 7]), r([7, 15, 8]), r([9, 17, 9])], r([7, 1.5, -5, -14]), (A, B, C, V(.45, -.1, .9)), V(.02, -.88, .46))
    # pince : la feuille passe entre le pouce et les phalanges moyennes
    n0 = V(0, -np.sin(r(68)), -np.cos(r(68)))  # normale de la feuille, du cote de la paume
    def pli(i, ec, but):
        """Flexions qui posent la phalange moyenne du doigt i sur le plan de la feuille."""
        f = min(np.linspace(6, 60, 217), key=lambda f: abs((lambda P: ((P[1]+P[2])/2+n0*RAY[i][2])@n0)(chaine(MCP[i], OS[i], r([f, 68-f, 12]), ec)[0])-but)); return r([f, 68-f, -7])
    ec = r([3, 0, -3, -7]); P, _ = chaine(MCP[0], OS[0], r([32, 36, 14]), ec[0]); but = ((P[1]+P[2])/2+n0*RAY[0][2])@n0-.0012; pl = [pli(i, ec[i], but) for i in range(4)]; print('MAIN flexions', np.degrees([p[0] for p in pl]).round(1))
    P, D = chaine(MCP[0], OS[0], pl[0], ec[0]); P2, D2 = chaine(MCP[1], OS[1], pl[1], 0.)
    u = D[1]; n = np.cross(V(1, 0, 0), u); contact = (P[1]+P[2])/2*.62+(P2[1]+P2[2])/2*.38-n*.0098; C = contact-n*.0088-u*.004; O = V(.026, .030, -.012); A = O+(C-O)*.0; A = ik(O, C-(C-O)/np.linalg.norm(C-O)*.024, .044, .034, V(.8, 0, -.35)); B = ik(A, C, .034, .0245, V(.6, 0, -.5))
    pince = main(pl, r([3, 0, -3, -7]), (A, B, C, -n), V(.10, -.98, .10))
    for nom, m, f in (('posee', posee, 26000), ('pince', pince, 24000)):
        v, q, doigts, N, fb = m; v, c = peau(v, q, doigts, N, fb); w, t, k, no = allege(v, q, c, f); print('MAIN', nom, len(q), '->', len(t), w.min(0).round(3), w.max(0).round(3))
        res |= {nom+'_v': w, nom+'_t': t, nom+'_c': k, nom+'_n': no, nom+'_fb': fb}
    P, D = chaine(MCP[2], OS[2], r([7, 15, 8]), r(-5)); res |= dict(bague_o=P[0]*.42+P[1]*.58, bague_d=D[0], feuille_o=contact, feuille_u=u, feuille_n=-n, bouts=np.array(C)); np.savez(out, **res)
