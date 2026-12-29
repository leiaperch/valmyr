"""Les morts a qui l'on parle, assis : robe, manches et voile tombes par simulation, tete baissee et tete levee.
MORT=nom choisit la fiche (soeur par defaut).
blender -b --factory-startup -P soeur.py -- dossier_art dossier_sortie [etapes : corps,robe,mancheG,mancheD,voile,ecrit]
Le fichier contient deux fois chaque objet, memes triangles : « Soeur » tete baissee, « LeveeSoeur » tete levee (« Forgeron » et « LeveeForgeron », etc.)."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import morts
from morts import ART, SORTIE, CHOIX, AV, UP, Corps, buste, rx, unit
from forme import Piece, bruit, compile_, fbm, lisse
from serapha import objet, obstacle, quads

V = lambda *a: np.array(a, float)
BASSIN = V(0, 0, .53)
NOM = os.environ.get('MORT', 'soeur')
# corps ; peau : matiere du corps ; baisse, leve : inclinaison et rotation de la tete ; mains ; tete : guimpe, voile ou nue ; haut, bas : hauteurs ou commence et finit la robe
# tissu : matiere de la robe ; voile : matiere du voile ; devant : (matiere, demi-largeur interieure, exterieure, hauteur du haut, hauteur du bas) ; pelerine : (matiere, longueur sous la nuque)
FICHES = {
    'soeur': dict(corps='EchoMage', peau='EchoMage', baisse=(.50, .16), leve=(-.34, -.05), mains='giron', tete='guimpe', haut=9, bas=0, tissu='bure', voile='capuche', devant=None, col=.012, pelerine=('bure', .27)),
    'forgeron': dict(corps='EchoRodeur', peau='Forgeron', baisse=(.62, -.22), leve=(-.30, .06), mains='giron', tete='entier', haut=.80, bas=.20, tissu='cuir', voile=None, devant=None),
    'pere': dict(corps='EchoGuerrier', peau='Pere', baisse=(.46, .10), leve=(-.26, -.10), mains='table', tete='nue', haut=9, bas=.13, tissu='laine brune', voile=None, devant=None, pelerine=('capuche', .225)),
    'passeur': dict(corps='EchoRodeur', peau='Passeur', baisse=(.34, .05), leve=(-.30, .0), mains='giron', tete='voile', haut=9, bas=0, tissu='robe passeur', voile='capuche', devant=('etole passeur', .035, .105, 1.12, .30)),
    'primas': dict(corps='EchoGuerrier', peau='Primas', baisse=(.60, .14), leve=(-.30, -.08), mains='giron', tete='nue', haut=9, bas=0, tissu='robe primas', voile=None, devant=('etole primas', .030, .115, 1.14, .12), pelerine=('etole primas', .20)),
    'souche': dict(corps='EchoMage', peau='EchoMage', baisse=(.30, -.10), leve=(-.36, .04), mains='giron', tete='voile', haut=9, bas=.08, tissu='laine brune', voile='chale', devant=('lin', -.17, .17, .80, .22)),
}
F = FICHES[NOM]; BAISSE, LEVE = F['baisse'], F['leve']; OBJET = NOM.capitalize()
OVALE = (.058, .104, .074)                  # visage degage : centre, demi-hauteur, demi-largeur au-dessus de l'os de la tete


def pose(C, tete):
    R = {}; buste(R, .24, .05, .02, tete[0], tete[1], .04); P = C.pose(R, BASSIN)
    for c, s in (('Left', 1), ('Right', -1)):
        C.jambe(R, c, P[c+'UpLeg'][:3, 3], V(s*.10, -.40-.03*s, C.H['LeftFoot'][2]), 0, unit([s*.06, -1, .5])); ep = P[c+'Arm'][:3, 3]
        l = np.linalg.norm(C.H[c+'ForeArm']-C.H[c+'Arm']); co, m, main = ep+unit([s*.30, -.22, -.95])*l, V(s*.060, -.335+.015*s, .705), None
        if F['mains'] == 'table': co, m = ep+unit([s*.26, -.5, -.86])*l, V(s*.125, -.60, .835)
        if F['mains'] == 'front' and s < 0: co, m, main = ep+unit([-.30, -.62, -.72])*l, V(-.13, -.60, 1.17), rx(.75)
        C.bras(R, c, co-ep, m-co, main)
    return C.pose(R, BASSIN)


def range_(nom, **k): np.savez(f'{SORTIE}/{NOM}_{nom}.npz', **k)
def lu(nom): return np.load(f'{SORTIE}/{NOM}_{nom}.npz')


def corps():
    X = releve(F['corps'])
    if F['corps'] != 'EchoMage' and F['tete'] != 'entier':
        # l'armure et la capuche des autres corps percent la robe : le tissu tombe sur le corps de l'Echo Mage, tete exceptee
        Y = releve('EchoMage'); nuque = {k: np.char.find(Z['c_os'].astype(str), 'Head') >= 0 for k, Z in (('x', X), ('y', Y))}; tx, ty = X['c_tri'][nuque['x'][X['c_tri']].all(1)], Y['c_tri'][~nuque['y'][Y['c_tri']].all(1)]; n = len(Y['c_v1'])
        print('CORPS ecart des mains et de la nuque', [np.linalg.norm(X['P'+q]-Y['P'+q]).round(3) for q in ('LeftHand', 'RightHand', 'Neck')])
        X.update({k: np.concatenate([Y[k], X[k]]) for k in ('c_v0', 'c_v1', 'c_os', 'c_repos')}); X['c_tri'] = np.concatenate([ty, tx+n]); X.update({k: Y[k] for k in Y if k[0] == 'P' and 'Hand' not in k})
    range_('corps', **X); print('CORPS', len(X['tri']), 'triangles')


def releve(fichier):
    C = Corps(fichier, (19000, 3500)); X = {}
    noms = [g.name[len(morts.B):] for g in C.lod[0].vertex_groups]
    for i, t in enumerate((BAISSE, LEVE)):
        P = pose(C, t); C.cle(P, 500+i*10); X[f'tete{i}'] = P['Head']@np.linalg.inv(C.M0['Head'])
    # « c_ » : corps allege, celui que le tissu touche
    for pre, o in (('', C.lod[0]), ('c_', C.lod[1])):
        md = o.modifiers.new('a', 'ARMATURE'); md.object = C.a
        for i in (0, 1):
            bpy.context.scene.frame_set(500+i*10); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles(); L = [q for q in me.loop_triangles]
            X[f'{pre}v{i}'] = np.array([x.co[:] for x in me.vertices])
            if i == 0: uv = me.uv_layers.active.data; X[pre+'tri'] = np.array([q.vertices[:] for q in L]); X[pre+'uv'] = np.array([[uv[l].uv[:] for l in q.loops] for q in L])
            e.to_mesh_clear()
        X[pre+'os'] = np.array([noms[max(x.groups, key=lambda g: g.weight).group] for x in o.data.vertices]); X[pre+'repos'] = np.array([x.co[:] for x in o.data.vertices])
    X['base'] = C.H['Head']; P = pose(C, LEVE)
    for n in ('Neck', 'Spine2', 'Spine', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightArm', 'RightForeArm', 'RightHand', 'LeftLeg', 'RightLeg', 'LeftUpLeg', 'LeftFoot'): X['P'+n] = P[n][:3, 3]
    return X


def tombe(P, tenu, obstacles, images, ferme=False, raideur=.3, P1=None, soi=False):
    """Lache la nappe sur les obstacles ; un obstacle (v, faces, v1) passe de v a v1 pendant le mouvement, comme les points tenus vers P1. Rend la nappe a chaque image demandee."""
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.frame_end = images[-1]; t0 = time.time()
    def bouge(o, v1):
        o.shape_key_add(name='a'); k = o.shape_key_add(name='b'); k.data.foreach_set('co', np.asarray(v1, float).ravel()); k.value = 0; k.keyframe_insert('value', frame=images[0]); k.value = 1; k.keyframe_insert('value', frame=images[1])
    n, m = P.shape[:2]; o = objet('nappe', P.reshape(-1, 3), quads(n, m, ferme)); g = o.vertex_groups.new(name='tenu'); w = np.broadcast_to(tenu, (n, m)).ravel()
    if P1 is not None: bouge(o, P1)
    for i, (v, q, *v1) in enumerate(obstacles):
        b = objet(f'o{i}', v, q)
        if v1: bouge(b, v1[0])
        b.modifiers.new('c', 'COLLISION'); b.collision.thickness_outer = .006; b.collision.cloth_friction = 14; b.collision.damping = .4
    for i in np.flatnonzero(w > 0): g.add([int(i)], float(w[i]), 'REPLACE')
    k = o.modifiers.new('t', 'CLOTH'); s = k.settings; s.quality = 6; s.mass = .35; s.tension_stiffness = s.compression_stiffness = 30; s.shear_stiffness = 8; s.bending_stiffness = raideur; s.air_damping = 2.; s.tension_damping = s.compression_damping = 10; s.vertex_group_mass = 'tenu'
    c = k.collision_settings; c.distance_min = .005; c.collision_quality = 3; c.use_self_collision = soi; c.self_distance_min = .005; k.point_cache.frame_end = images[-1]; R = []
    for i in range(1, images[-1]+1):
        S.frame_set(i)
        if i in images: Q = np.empty(n*m*3); o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get('co', Q); R.append(Q.reshape(P.shape))
    print('TISSU', P.shape, f'{time.time()-t0:.0f}s nan', np.isnan(R[-1]).any(), 'min', R[-1].reshape(-1, 3).min(0).round(2), 'max', R[-1].reshape(-1, 3).max(0).round(2), flush=True); return R


def sol(): return V((-1, -1.4, 0), (1, -1.4, 0), (1, 1, 0), (-1, 1, 0)), np.array([[0, 1, 2, 3]])
def siege(): a = np.linspace(0, 2*np.pi, 20, endpoint=False); return np.concatenate([np.c_[.17*np.cos(a), .02+.17*np.sin(a), 0*a+z] for z in (0, .42)]+[V((0, .02, .42))]), np.array([[i, (i+1) % 20, 20+(i+1) % 20, 20+i] for i in range(20)])


def tube(axe, demi, n, avant, plis):
    """Tube le long d'une ligne : axe (m, 3), demi-axes (m, 2), avant (m, 3) direction du devant de chaque anneau."""
    m = len(axe); a = np.linspace(0, 2*np.pi, n, endpoint=False)[:, None]; T = np.gradient(axe, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L = np.cross(T, avant); L /= np.linalg.norm(L, axis=1, keepdims=True); F = np.cross(L, T); f = 1+plis[None]*(np.sin(a*17+.9*np.sin(3*a))*.6+.5*np.sin(a*9+2))
    return axe[None]+(np.cos(a)*demi[:, 0]*f)[..., None]*L[None]+(np.sin(a)*demi[:, 1]*f)[..., None]*F[None]


def courbe(points, m):
    p = V(*points); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))]; t = np.linspace(0, s[-1], m); q = np.stack([np.interp(t, s, p[:, i]) for i in range(p.shape[1])], 1)
    for _ in range(6): q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4
    return q


def hors_du_corps(P, B, sauf, marge, tours, libre):
    """Repousse la nappe hors du corps, en la lissant entre deux passes ; libre : rangs lisses, 0 a 1."""
    from mathutils.bvhtree import BVHTree
    garde = ~np.array([any(s in o for s in sauf) for o in B['c_os'].astype(str)]); tri = B['c_tri'][garde[B['c_tri']].all(1)]; A = BVHTree.FromPolygons(B['c_v1'].tolist(), tri.tolist()); P = P.copy()
    for k in range(tours):
        N = normales(P); N = N*np.sign(np.einsum('ijk,ijk->', N, P-P.mean(0))) if NOM == 'soeur' else N
        for i in np.ndindex(P.shape[:2]):
            c, n, _, d = A.find_nearest(P[i].tolist(), .12)
            if c is not None and np.array(n)@N[i] > .25:
                e = (P[i]-np.array(c))@np.array(n)
                if e < marge: P[i] += np.array(n)*(marge-e)
        if k < tours-1: L = (np.roll(P, 1, 0)+np.roll(P, -1, 0))/2; L[:, 1:-1] = (L[:, 1:-1]+(P[:, 2:]+P[:, :-2])/2)/2; P += (L-P)*.5*libre[None, :, None]
    return P


def au_dessus(P, dessous, marge, tours, libre):
    """Souleve une nappe ouverte au-dessus des etoffes qu'elle recouvre, en la lissant entre deux passes ; libre : part lissee."""
    from mathutils.bvhtree import BVHTree
    A = []
    for Q, ferme in dessous: f = grille(Q, ferme)[0].reshape(-1, 3); N = normales(Q); N *= np.sign(np.einsum('ijk,ijk->ij', N, Q-Q.mean(0)).sum()); A.append((BVHTree.FromPolygons(f.tolist(), np.arange(len(f)).reshape(-1, 4).tolist()), Q.mean((0, 1)), Q.reshape(-1, 3), N.reshape(-1, 3)))
    from mathutils.kdtree import KDTree
    def arbre_de(q):
        k = KDTree(len(q))
        for i, x in enumerate(q.tolist()): k.insert(x, i)
        k.balance(); return k
    A = [(a, arbre_de(q), n) for a, _, q, n in A]; P = P.copy()
    for k in range(tours):
        for a, arbre, n in A:
            for i in np.ndindex(P.shape[:2]):
                c, _, _, d = a.find_nearest(P[i].tolist(), .14)
                if c is None: continue
                m = n[arbre.find(c)[1]]; e = (P[i]-np.array(c))@m
                if e < marge: P[i] += m*(marge-e)
        if k < tours-1: L = P.copy(); L[1:-1] = (P[:-2]+2*P[1:-1]+P[2:])/4; L[:, 1:-1] = (L[:, :-2]+2*L[:, 1:-1]+L[:, 2:])/4; P += (L-P)*.7*libre[..., None]
    return P


def normales(P):
    n = np.cross(np.gradient(np.concatenate([P[-1:], P, P[:1]]), axis=0)[1:-1], np.gradient(P, axis=1)); return n/(np.linalg.norm(n, axis=-1, keepdims=True)+1e-12)


def robe():
    """Col, buste, nappe qui passe sur les cuisses, se creuse entre elles et tombe devant les genoux en plis reguliers."""
    B = lu('corps'); c = B['PNeck']; n, m = 180, 100; a = np.linspace(0, 2*np.pi, n, endpoint=False)[:, None]; I = np.interp
    # centre x y z, demi-axes, carrure (2 = ellipse), hauteur ajoutee devant, plis
    q = courbe([(*c+V(0, .0, .06), .068, .068, 2, 0, 0), (*c+V(0, .0, .015), .080, .076, 2, 0, 0), (*c+V(0, .02, -.045), .170, .112, 2.2, 0, 0), (0, .03, .93, .212, .140, 2.4, 0, .008), (0, .025, .80, .185, .142, 2.2, 0, .022), (0, .02, .765, .172, .136, 2.1, 0, .035), (0, .0, .69, .205, .19, 2.3, 0, .03), (0, -.14, .615, .245, .30, 2.8, .0, .02), (0, -.185, .565, .262, .345, 3., .012, .025), (0, -.188, .50, .270, .352, 2.9, .0, .045), (0, -.19, .28, .285, .358, 2.6, 0, .075), (0, -.195, .012, .315, .378, 2.4, 0, .095)], m)
    co, si = np.cos(a), np.sin(a); e = 2/q[:, 5]; k = np.linspace(0, 1, m); g = np.sin(a*17+1.2*np.sin(3*a+.6)+.7*np.sin(k*4)); pli = .75*np.sign(g)*np.abs(g)**.75+.45*np.sin(a*8+2+k*1.5); f = 1+q[:, 7]*pli
    x = q[:, 0]+q[:, 3]*f*np.sign(co)*np.abs(co)**e; y = q[:, 1]-q[:, 4]*f*np.sign(si)*np.abs(si)**e; z = q[:, 2]+q[:, 6]*si
    creux = np.exp(-(x/.062)**2)*lisse(-.18, -.34, y); z = z-.050*creux*lisse(.45, .60, z); y = y+.030*creux*lisse(.63, .52, z)*lisse(-.1, .25, z)
    P = np.stack([x, y, np.maximum(z, .008)], -1); P = hors_du_corps(P, B, ('Hand', 'Arm', 'Head', 'Foot', 'Toe', 'LeftLeg', 'RightLeg'), .012, 5, lisse(.0, .15, k)*lisse(1.0, .80, k)*.8+.0)
    # buste : l'etoffe passe d'un relief a l'autre sans descendre dans les creux
    o = q[:, :2]; r0 = np.linalg.norm(P[..., :2]-o, axis=-1); r = r0.copy(); w = lisse(.78, .84, q[:, 2])*lisse(c[2]+.0, c[2]-.05, q[:, 2])
    for _ in range(40): t = (np.roll(r, 1, 0)+2*r+np.roll(r, -1, 0))/4; t[:, 1:-1] = (t[:, :-2]+2*t[:, 1:-1]+t[:, 2:])/4; r = np.maximum(r+(t-r)*w, r0)
    P[..., :2] = o+(P[..., :2]-o)*(r/np.maximum(r0, 1e-6))[..., None]
    P = P+normales(P)*((fbm(P*V(1, 1, .45), 13., 3, 4)*.007+.006*np.sin(P[..., 2]*70+7*bruit(P, 6., 2))*np.exp(-((q[:, 2]-.80)/.05)**2))*lisse(0, .2, k))[..., None]
    if NOM == 'soeur':      # genoux : le tissu creve entre deux plis se lisse
        for _ in range(9): t = (np.roll(P, 1, 0)+2*P+np.roll(P, -1, 0))/4; t[:, 1:-1] = (t[:, :-2]+2*t[:, 1:-1]+t[:, 2:])/4; P += (t-P)*(lisse(.72, .62, P[..., 2])*lisse(.22, .40, P[..., 2]))[..., None]
    P[..., 2] = np.maximum(P[..., 2], .006); haut_ = min(F['haut'], c[2]+F.get('col', 9)); j = np.flatnonzero((q[:, 2] <= haut_) & (q[:, 2] >= F['bas'])); range_('robe', robe=P[:, j[0]:j[-1]+1], z=q[j[0]:j[-1]+1, 2])


def devant(xa, xb, haut, bas, n=26):
    """Bande posee sur le devant de la robe entre deux largeurs, bords rabattus sur l'etoffe."""
    R = lu('robe'); P, z = R['robe'], R['z']; N = normales(P); D = P[:P.shape[0]//2+1][::-1]; E = N[:P.shape[0]//2+1][::-1]; L = []; j = np.flatnonzero((z <= haut) & (z >= bas)); x = np.linspace(xa, xb, n)
    for r in j:
        o = np.argsort(D[:, r, 0]); f = lambda A: np.stack([np.interp(x, D[o, r, 0], A[o, r, i]) for i in range(3)], -1); L.append((f(D), f(E)))
    Q, M = (np.stack([a[i] for a in L], 1) for i in (0, 1)); M /= np.linalg.norm(M, axis=-1, keepdims=True); s = np.linspace(-1, 1, n); e = np.where(np.abs(s) > .97, .004, .023)[:, None]*np.where(np.arange(len(j)) >= len(j)-1, .1, 1)[None]
    for _ in range(9): Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4; Q[:, 1:-1] = (Q[:, :-2]+2*Q[:, 1:-1]+Q[:, 2:])/4
    return Q+M*(e+.0015*np.sin(np.arange(len(j))*.9+s[:, None]*3))[..., None]


def manche(c, s):
    if F['tete'] == 'entier': return
    B = lu('corps'); n, m = 64, 72; e, k, h = (B['P'+c+x] for x in ('Arm', 'ForeArm', 'Hand'))
    q = courbe([(*e+V(-s*.06, .0, .01), .050, .055, 0), (*e+V(s*.012, 0, -.045), .076, .082, .01), (*(e+k)/2+V(s*.008, 0, 0), .078, .084, .04), (*k+V(s*.004, .01, -.01), .080, .088, .07), (*(k+h)/2+V(0, 0, -.012), .070, .088, .08), (*h+unit(h-k)*.040+V(0, 0, -.016), .064, .094, .07)], m)
    for _ in range(30*(NOM == 'soeur')): q[1:-1] = (q[:-2]+2*q[1:-1]+q[2:])/4      # coude arrondi : les anneaux ne se croisent plus au creux du bras
    P = tube(q[:, :3], q[:, 3:5], n, np.broadcast_to(AV, (m, 3)), q[:, 5]*.8); t = np.linspace(0, 1, m); garde = [x for x in np.unique(B['c_os'].astype(str)) if not (x.startswith(c) and 'Arm' in x)]; P = hors_du_corps(P, B, garde, .010, 3, lisse(0, .2, t))
    if NOM == 'soeur':      # pli du coude : les anneaux croises se demelent
        for _ in range(60): L = P.copy(); L[:, 1:-1] = (P[:, :-2]+2*P[:, 1:-1]+P[:, 2:])/4; L = (np.roll(L, 1, 0)+4*L+np.roll(L, -1, 0))/6; P += (L-P)*(lisse(.36, .46, t)*lisse(.76, .66, t))[None, :, None]
    P = P+normales(P)*((.010*np.sin(t*62+5*bruit(P, 5., 3))*np.exp(-((t-.52)/.16)**2)+fbm(P, 15., 3, 7)*.006)*lisse(0, .2, t))[..., None]; range_('manche'+c, m=P)


def pelerine():
    """Courte cape posee sur la robe et les manches : contour exterieur a chaque hauteur, qui ne rentre jamais en descendant."""
    from mathutils.bvhtree import BVHTree
    B = lu('corps'); c = B['PNeck']+V(0, .01, 0); S = [lu('robe')['robe'], lu('mancheLeft')['m'], lu('mancheRight')['m']]; n, h, m = 96, 110, 40; bas = F['pelerine'][1]
    f = np.concatenate([grille(P, True)[0].reshape(-1, 3) for P in S]); A = BVHTree.FromPolygons(f.tolist(), np.arange(len(f)).reshape(-1, 4).tolist()); a = np.linspace(0, 2*np.pi, n, endpoint=False); d = np.stack([np.cos(a), -np.sin(a), 0*a], -1); z = np.linspace(.045, -bas, h); R = np.full((n, h), .070)
    for i in range(n):
        for j in range(h):
            o = c+d[i]*.7+V(0, 0, z[j]); p, *_ = A.ray_cast(o.tolist(), (-d[i]).tolist(), .7)
            if p is not None: R[i, j] = max(.070, np.hypot(*(np.array(p)-c)[:2]))
    R = np.maximum.accumulate(R, 1); L = R.copy()
    for _ in range(14): L = np.maximum((np.roll(L, 1, 0)+2*L+np.roll(L, -1, 0))/4, R)
    for _ in range(10): L[:, 1:-1] = np.maximum((L[:, :-2]+2*L[:, 1:-1]+L[:, 2:])/4, R[:, 1:-1]); L = (np.roll(L, 1, 0)+2*L+np.roll(L, -1, 0))/4
    L += .027; P = np.stack([c[0]+d[:, None, 0]*L, c[1]+d[:, None, 1]*L, np.broadcast_to(c[2]+z, L.shape)], -1); Q = np.zeros((n, m, 3))
    for i in range(n): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[i], axis=0), axis=1))]; t = np.linspace(0, s[-1], m); Q[i] = np.stack([np.interp(t, s, P[i, :, k]) for k in range(3)], -1)
    k = np.linspace(0, 1, m); pli = np.maximum(0, .6*np.sin(a*13+1.1*np.sin(a*3))+.5*np.sin(a*7+2))[:, None]*lisse(.35, 1, k)*.026; Q += d[:, None]*pli[..., None]+normales(Q)*(fbm(Q, 14., 3, 9)*.005*lisse(0, .2, k))[..., None]; Q[..., 2] += .012*np.sin(a*5+1)[:, None]*lisse(.6, 1, k); range_('pelerine', p=Q)


def guimpe_repos(B, pre=''):
    """Coque lisse autour du crane, de la gorge et du haut du buste, visage degage ; suit le corps point par point."""
    v, h = B[pre+'repos'], B['base']; p = v-h; r = np.hypot(p[:, 0]/OVALE[2], (p[:, 2]-OVALE[0])/OVALE[1]); face = (r < 1) & (p[:, 1] < .02); haut = (p[:, 2] > (-.17 if NOM == 'soeur' else -.10)) & (np.abs(p[:, 0]) < (.135 if NOM == 'soeur' else .12))
    return face, haut, r


def coque(v, tri, garde, r, ep, tours):
    """Decale les sommets gardes vers l'exterieur et comble les creux sans repasser sous la peau."""
    n = np.zeros_like(v); f = np.cross(v[tri[:, 1]]-v[tri[:, 0]], v[tri[:, 2]]-v[tri[:, 0]])
    for i in range(3): np.add.at(n, tri[:, i], f)
    u, inv = np.unique(np.round(v*5000).astype(int), axis=0, return_inverse=True); inv = inv.ravel(); s = np.zeros((len(u), 3)); np.add.at(s, inv, n); s /= np.linalg.norm(s, axis=1, keepdims=True)+1e-12
    x0 = np.zeros((len(u), 3)); x0[inv] = v; base = x0+s*ep; x = base.copy(); a = inv[np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])]; a = a[a[:, 0] != a[:, 1]]; a = np.r_[a, a[:, ::-1]]; d = np.bincount(a[:, 0], minlength=len(u))[:, None]; bord = np.zeros(len(u)); bord[inv] = lisse(1.0, 1.25, r)
    for _ in range(tours):
        y = np.zeros_like(x); np.add.at(y, a[:, 0], x[a[:, 1]]); y /= np.maximum(d, 1); y = x+(y-x)*bord[:, None]; creux = np.einsum('ij,ij->i', y-base, s); x = y+s*np.maximum(0, -creux)[:, None]
    return x[inv]


def suit(P, Tl, Tb, haut, bas):
    """Porte P de la tete levee a la tete baissee : la rotation du cou se fond entre les hauteurs haut et bas (repere de la tete)."""
    D = Tb@np.linalg.inv(Tl); R, d = D[:3, :3], D[:3, 3]; an = np.arccos((np.trace(R)-1)/2); ax = unit(V(R[2, 1]-R[1, 2], R[0, 2]-R[2, 0], R[1, 0]-R[0, 1])); gl = ax*(d@ax); c = np.linalg.pinv(np.eye(3)-R)@(d-gl)
    I = np.linalg.inv(Tl); z = (P@I[:3, :3].T+I[:3, 3])[..., 2]-lu('corps')['base'][2]; w = lisse(bas, haut, z)[..., None]; th = an*w; q = P-c; return c+q*np.cos(th)+np.cross(ax, q)*np.sin(th)+ax*(q@ax)[..., None]*(1-np.cos(th))+gl*w


def voile():
    if not F['voile']: return
    Pe = lu('pelerine')['p'] if F.get('pelerine') else None; B = lu('corps'); R = lu('robe')['robe']; M = {c: lu('manche'+c)['m'] for c in ('Left', 'Right')}; face, haut, r = guimpe_repos(B); G = [coque(B[f'v{i}'], B['tri'], haut, r, .007, 40) for i in (0, 1)]; cf, ch, cr = guimpe_repos(B, 'c_')
    C1 = np.where(ch[:, None] & ~cf[:, None], coque(B['c_v1'], B['c_tri'], ch, cr, .007, 12), B['c_v1']); Tb, Tl = B['tete0'], B['tete1']; h = B['base']
    n, m = 118, 72; larg, prof = 1.10, .74; s = np.linspace(-larg/2, larg/2, n)[:, None]; t = np.linspace(0, prof, m)[None]; ray = .112; q = np.pi/2*ray; g = np.abs(s)-q; I = np.interp
    a = np.clip(s/ray, -np.pi/2, np.pi/2); x = np.sign(s)*(ray*np.abs(np.sin(a))+I(g, [0, .10, .24, .40], [0, .022, .150, .190])); y = -.090+I(t, [0, .20, .30, .74], [0, .20, .27, .37])+.030*(1-np.cos(a))
    z = ray*np.cos(a)*1.12+.118-I(g, [0, .10, .24, .40], [0, .10, .165, .320])-I(t, [0, .20, .30, .74], [0, .01, .08, .50])*(1-.45*lisse(.05, .3, g)); y = y+.014*np.sin(s*42+t*5)*lisse(.12, .4, t); x = x+.008*np.sin(t*50)*lisse(.05, .2, g)*np.sign(s)
    P = np.stack(np.broadcast_arrays(x, y, z), -1)+h; P = P@Tl[:3, :3].T+Tl[:3, 3]; tenu = np.where((np.abs(s) < q*1.15) & (t < .012), 1., 0.)
    v = tombe(P, tenu, [(C1, B['c_tri']), (R[::4, ::4].reshape(-1, 3), quads(45, len(R[0, ::4]), True)), *((M[c][::4, ::4].reshape(-1, 3), quads(16, 18, True)) for c in ('Left', 'Right')), *(((Pe[::2, ::2].reshape(-1, 3), quads(48, 20, True)),) if Pe is not None else ()), sol()], (38,), raideur=1.2)[0]
    if F['tete'] == 'voile': G = [B['v0'], B['v1']]
    if NOM == 'soeur': v = au_dessus(v, [(R[:, 26:], True), (Pe, True)], .013, 26, lisse(.03, .10, t)*np.maximum(lisse(.15, .20, np.abs(s)), lisse(.20, .30, t)))      # le dessus de la tete garde la forme de la coiffe
    range_('voile', leve=v, baisse=suit(v, Tl, Tb, .0, -.17), g0=G[0], g1=G[1])


def grille(P, ferme, pas=1., ep=0.):
    """Quadrilateres et coordonnees d'etoffe, en metres de tissu."""
    n, m = P.shape[:2]; Q = np.concatenate([P, P[:1]]) if ferme else P; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0))]; k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=-1).mean(1))]; U = np.stack(np.meshgrid(k, l, indexing='ij'), -1)*pas
    f = lambda X: np.stack([X[:-1, :-1], X[1:, :-1], X[1:, 1:], X[:-1, 1:]], 2).reshape(-1, 4, X.shape[-1]); return f(Q), f(U)


def ecrit():
    B, Rb = lu('corps'), lu('robe'); Vo = lu('voile') if F['voile'] else None; Mn = {} if F['tete'] == 'entier' else {c: lu('manche'+c)['m'] for c in ('Left', 'Right')}; face, haut, r = guimpe_repos(B); tri, os_ = B['tri'], B['os']; O = []
    main = np.char.find(os_.astype(str), 'Hand') >= 0; poignet = np.array([x in ('LeftForeArm', 'RightForeArm') for x in os_]); pied = np.array(['Foot' in x or 'Toe' in x for x in os_])
    p = B['repos']-B['base']; crane = np.array([x in ('Head', 'HeadTop_End') for x in os_]) | ((os_ == 'Neck') & (np.hypot(p[:, 0], p[:, 1]+.01) < .078)); tibia = np.array([x in ('LeftLeg', 'RightLeg') for x in os_]); cuisse = np.array(['UpLeg' in x for x in os_])
    garde = {'guimpe': main | pied | ((r < 1.22) & haut & (B['repos'][:, 1] < B['base'][1]+.03)), 'voile': main | pied | crane, 'nue': main | pied | crane | (tibia & (F['bas'] > .1)), 'entier': ~cuisse}[F['tete']]
    vu = garde[tri].any(1) if F['tete'] != 'entier' else garde[tri].all(1); peau, uvp = tri[vu], B['uv'][vu]; q4 = lambda X: X[:, [0, 1, 2, 2]]
    O.append(('corps '+F['peau'], q4(B['v0'][peau]), q4(B['v1'][peau]), q4(uvp)))
    gt = tri[(haut & (r > 1.0) | (haut & (B['repos'][:, 1] > B['base'][1]+.02)))[tri].all(1)]; p = B['repos']-B['base']; an = np.arctan2(p[:, 0], -p[:, 1]); ug = np.stack([an*.11, p[:, 2]], -1)[gt]; saut = np.ptp(ug[..., 0], axis=1) > .3; ug[saut, :, 0] = np.where(ug[saut, :, 0] < 0, ug[saut, :, 0]+2*np.pi*.11, ug[saut, :, 0])
    if F['tete'] == 'guimpe': O.append(('linge', q4(Vo['g0'][gt]), q4(Vo['g1'][gt]), q4(ug)*1.))
    d = F['devant']; cotes = () if not d else ((d[1], d[2]),) if d[1] < 0 else ((d[1], d[2]), (-d[2], -d[1]))
    for mat, a, b, ferme in ((F['tissu'], Rb['robe'], None, True), *((F['tissu'], Mn[c], None, True) for c in Mn), *(((F['voile'], Vo['baisse'], Vo['leve'], False),) if Vo else ()), *((F['devant'][0], devant(*x, *F['devant'][3:]), None, False) for x in cotes), *(((F['pelerine'][0], lu('pelerine')['p'], None, True),) if F.get('pelerine') else ())):
        for envers in ((0, 1) if ferme and len(a) < 100 else (0,)):
            f, u = grille(a, ferme); g = f if b is None else grille(b, ferme)[0]; k = np.arange(len(f)) % (a.shape[1]-1) >= (a.shape[1]-10)*envers; f, g, u = f[k], g[k], u[k]; O.append((mat, f, g, u) if not envers else (mat, f[:, ::-1], g[:, ::-1], u[:, ::-1]))
    tete, corps_, pos = [], [], 0; import collections; D = collections.OrderedDict()
    for mat, f, g, u in O: D.setdefault(mat, []).append((f, g, u))
    for mat, L in D.items():
        f, g, u = (np.concatenate([x[i] for x in L]) for i in range(3)); c = Piece(); c.quads(f, u); v, n, uv, col, t = compile_(c, np.cos(np.radians(75)))
        cle = lambda x: np.round(x*2000).astype(np.int64); FP = f.reshape(-1, 3); G_ = g.reshape(-1, 3); k = {tuple(a): i for i, a in enumerate(np.c_[cle(FP), cle(u.reshape(-1, 2))])}; idx = np.array([k[tuple(a)] for a in np.c_[cle(v), cle(uv)]]); v1 = G_[idx]
        w = np.cross(v1[t[:, 1]]-v1[t[:, 0]], v1[t[:, 2]]-v1[t[:, 0]]); w0 = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); _, pt = np.unique(cle(v), axis=0, return_inverse=True); pt = pt.ravel()
        def lisses(w): s = np.zeros((pt.max()+1, 3)); [np.add.at(s, pt[t[:, i]], w) for i in range(3)]; return s[pt]/(np.linalg.norm(s[pt], axis=1, keepdims=True)+1e-12)
        a0, a1 = lisses(w0), lisses(w); s = np.sign(np.einsum('ij,ij->i', a0, n))[:, None]; n1 = n+(a1-a0)*s; n1 /= np.linalg.norm(n1, axis=1, keepdims=True)+1e-12
        for nom, x, y in ((OBJET, v, n), ('Levee'+OBJET, v1, n1)):
            bl = [a.astype(ty).tobytes() for a, ty in ((x[:, [0, 2, 1]], '<f4'), (y[:, [0, 2, 1]], '<f4'), (uv, '<f4'), (col, '<f4'), (t[:, [0, 2, 1]], '<i4'))]; tete.append(dict(nom=nom, matiere=mat, sommets=len(x), triangles=len(t), debut=pos)); corps_ += bl; pos += sum(map(len, bl))
        print('MORT', NOM, mat, len(t), 'triangles')
    h = json.dumps(dict(objets=tete)).encode()
    with open(f'{SORTIE}/{NOM}.vmsh', 'wb') as fi: fi.write(np.array([len(h)], '<i4').tobytes()); fi.write(h); [fi.write(b) for b in corps_]


ETAPES = {'corps': corps, 'robe': robe, 'mancheG': lambda: manche('Left', 1), 'mancheD': lambda: manche('Right', -1), 'voile': voile, 'pelerine': lambda: pelerine() if F.get('pelerine') else None, 'ecrit': ecrit}
if __name__ == '__main__':
    for e in (CHOIX[0].split(',') if CHOIX else ETAPES): t0 = time.time(); ETAPES[e](); print('ETAPE', e, f'{time.time()-t0:.0f}s', flush=True)
