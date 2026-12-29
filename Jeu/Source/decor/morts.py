"""Les morts de la route : corps allege, vetement de voyage, marche trainante calculee, poses figees.
blender -b --factory-startup -P morts.py -- dossier_art dossier_sortie [numeros de variantes | poses]"""
import math, os, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forme import Lot, bruit, fbm, lisse, rot

ART, SORTIE, *CHOIX = sys.argv[sys.argv.index('--')+1:]
AV = np.array([0., -1., 0.]); UP = np.array([0., 0., 1.]); IPS = 30
MARCHE, ATTENTE = (1, 55), (61, 181)
VITESSE = .5
B = 'mixamorig:'
VARIANTES = [
    # nom, corps, capuche, longueur, ampleur, ballot, voussure, boite
    ('MortA', 'EchoGuerrier', 1, .24, 1.24, 0, .27, 0.),
    ('MortB', 'EchoMage', 1, .78, 1., 1, .34, .25),
    ('MortC', 'EchoRodeur', 1, .3, 1., 0, .22, .5),
    ('MortD', 'EchoMage', 1, .2, .98, 0, .3, 0.),
    ('MortE', 'EchoRodeur', 0, .62, 1.06, 1, .4, .2),
]


def unit(v): return np.asarray(v, float)/np.linalg.norm(v)


def repere(d, f):
    z = unit(d); x = unit(np.cross(f, z)); return np.stack([x, np.cross(z, x), z], 1)


def rx(a): return rot([1, 0, 0], a)
def ry(a): return rot([0, 1, 0], a)
def rz(a): return rot([0, 0, 1], a)


class Corps:
    def __init__(self, fichier, triangles):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = IPS
        bpy.ops.import_scene.fbx(filepath=f"{ART}/Morts/Sources/{fichier}_Rig.fbx")
        self.a = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); self.m = next(o for o in bpy.data.objects if o.type == 'MESH')
        self.a.animation_data_clear(); bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = self.a
        for pb in self.a.pose.bones: pb.matrix_basis.identity()
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        self.os = [b for b in self.a.data.bones]; self.M0 = {b.name[len(B):]: np.array(b.matrix_local) for b in self.os}
        self.par = {b.name[len(B):]: (b.parent.name[len(B):] if b.parent else None) for b in self.os}; self.H = {n: M[:3, 3] for n, M in self.M0.items()}
        self.bout = {b.name[len(B):]: np.array(b.tail_local) for b in self.os}
        self.lod = [self.allege(self.m, n) for n in triangles]; bpy.data.objects.remove(self.m)

    def allege(self, m, n):
        o = m.copy(); o.data = m.data.copy(); bpy.context.scene.collection.objects.link(o); [o.modifiers.remove(k) for k in list(o.modifiers)]
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = n/len(o.data.polygons); bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.ops.object.modifier_apply(modifier='d'); return o

    def pose(self, R, bassin):
        """R : rotation globale par os (heritee du parent sinon). Rend les matrices d'espace armature."""
        P, G = {}, {}
        for b in self.os:
            n = b.name[len(B):]; p = self.par[n]
            G[n] = R.get(n, G[p] if p else np.eye(3)); t = bassin if p is None else P[p][:3, 3]+G[p]@(self.H[n]-self.H[p])
            M = np.eye(4); M[:3, :3] = G[n]@self.M0[n][:3, :3]; M[:3, 3] = t; P[n] = M
        return P

    def cle(self, P, f):
        from mathutils import Matrix
        for pb in self.a.pose.bones:
            n = pb.name[len(B):]; p = self.par[n]; L0 = self.M0[n] if p is None else np.linalg.inv(self.M0[p])@self.M0[n]; Q = P[n] if p is None else np.linalg.inv(P[p])@P[n]
            pb.rotation_mode = 'QUATERNION'; pb.matrix_basis = Matrix(np.linalg.inv(L0)@Q)
            pb.keyframe_insert('rotation_quaternion', frame=f)
            if p is None: pb.keyframe_insert('location', frame=f)

    def membre(self, G, a, b, d, f0, f1): G[a] = repere(d, f1)@repere(self.H[b]-self.H[a] if b in self.H else self.bout[a]-self.H[a], f0).T

    def jambe(self, R, c, hanche, cheville, tangage, pli=AV):
        u, l, p = c+'UpLeg', c+'Leg', c+'Foot'; l1, l2 = np.linalg.norm(self.H[l]-self.H[u]), np.linalg.norm(self.H[p]-self.H[l]); d = cheville-hanche; D = min(np.linalg.norm(d), (l1+l2)*.998); d = unit(d)
        x = (l1*l1-l2*l2+D*D)/(2*D); h = math.sqrt(max(0, l1*l1-x*x)); n = unit(np.asarray(pli)-d*np.dot(pli, d)); genou = hanche+d*x+n*h
        self.membre(R, u, l, genou-hanche, AV, n); self.membre(R, l, p, cheville-genou, AV, n); R[p] = rx(tangage); R[c+'ToeBase'] = R[p]

    def bras(self, R, c, d1, d2, main=None, pli=AV):
        self.membre(R, c+'Arm', c+'ForeArm', unit(d1), UP, unit(np.cross(d1, [1, 0, 0])+1e-6)); self.membre(R, c+'ForeArm', c+'Hand', unit(d2), UP, unit(np.cross(d2, [1, 0, 0])+1e-6)); R[c+'Hand'] = R[c+'ForeArm'] if main is None else main@R[c+'ForeArm']


def buste(R, v, lacet=0., roulis=0., tete=.0, tete_l=0., penche=0.):
    """v : voussure totale, repartie le long de la colonne ; positif = vers l'avant."""
    T = rz(lacet)@ry(roulis); R['Hips'] = T@rx(-v*.0)
    for n, k in (('Spine', .3), ('Spine1', .7), ('Spine2', 1.)): R[n] = T@rz(-lacet*1.6*k)@ry(-roulis*1.3*k)@rx(v*k)
    R['Neck'] = R['Spine2']@rx(.25+tete*.4)@ry(penche*.5); R['Head'] = R['Spine2']@rx(.35+tete)@ry(penche)@rz(tete_l)
    for c in ('Left', 'Right'): R[c+'Shoulder'] = R['Spine2']


def marche(C, t, v, k):
    """t dans [0,1) : un cycle complet, deux pas."""
    T = (MARCHE[1]-MARCHE[0])/IPS; S = VITESSE*T; app = .66; w = 2*np.pi*t; g = np.random.default_rng(k+5); boite = VARIANTES[k][7]
    R = {}; buste(R, v+.02*np.sin(2*w), .07*np.sin(w), .035*np.cos(w)+.05*boite, .12+.04*np.sin(w+1), .1*np.sin(w+.6), .09*math.sin(k*2.1)+.03*np.sin(w))
    bas = C.H['Hips']+[.026*np.cos(w), .02, -.05+.011*np.cos(2*w+.4)-.018*boite*np.cos(w)]; P = C.pose(R, bas)
    for c, s, ph in (('Left', 1, 0.), ('Right', -1, .5)):
        q = (t+ph) % 1; a = C.H[c+'Foot'].copy(); lev = .055*(1-.55*boite*(s > 0)); a[0] = s*.085
        if q < app: y = S*app*(.5-q/app); z = 0.; tg = .42*lisse(.72, 1., q/app)-.10*lisse(.12, 0, q/app)
        else: r = (q-app)/(1-app); y = S*app*(-.5+lisse(0, 1, r)); z = lev*np.sin(np.pi*r)**1.2; tg = .42*(1-lisse(0, .55, r))-.10*lisse(.7, 1, r)
        a += AV*(y-.02)+UP*(z+max(tg, 0)*.115); C.jambe(R, c, P[c+'UpLeg'][:3, 3], a, tg, unit(AV+[s*.1, 0, 0]))
        b = .1*np.sin(w+(0 if s < 0 else np.pi)); C.bras(R, c, [s*.17, -.1-b*.8+v*.25, -1], [s*.02, -.3-b, -1])
    return C.pose(R, bas)


def attente(C, t, v, k):
    w = 2*np.pi*t; R = {}; buste(R, v+.03+.018*np.sin(w), .02*np.sin(w), .018*np.sin(w), .2+.03*np.sin(w+1), .05*np.sin(w), .1*math.sin(k*2.1))
    bas = C.H['Hips']+[.02*np.sin(w), .02, -.03]; P = C.pose(R, bas)
    for c, s in (('Left', 1), ('Right', -1)): a = C.H[c+'Foot'].copy(); a[0] = s*.095; a += AV*(.06*s); C.jambe(R, c, P[c+'UpLeg'][:3, 3], a, 0, unit(AV+[s*.15, 0, 0])); C.bras(R, c, [s*.16, -.06+v*.25+.01*np.sin(w), -1], [s*.02, -.22, -1])
    return C.pose(R, bas)


def poids(C, x, z):
    """Poids de l'etoffe a la position (x, z) du corps au repos."""
    te, cou, ep = C.H['Head'], C.H['Neck'], C.H['LeftArm']
    hd = lisse(cou[2]+.02, te[2]+.02, z); nk = lisse(ep[2]+.03, cou[2]+.05, z)*(1-hd); tr = (1-hd-nk); s2 = lisse(1.08, 1.28, z)*tr; s1 = lisse(.9, 1.12, z)*(tr-s2); re = tr-s2-s1; jb = lisse(.95, .35, z)*re*.62; cx = np.clip(x/.2, -1, 1)*.5+.5
    return {'Head': hd, 'Neck': nk, 'Spine2': s2, 'Spine1': s1, 'Hips': re-jb, 'LeftUpLeg': jb*cx, 'RightUpLeg': jb*(1-cx)}


def corps_en_mouvement(C, poses, exclus):
    """Positions du corps a chaque pose, ramenees dans le repere de l'etoffe au repos : (poses, sommets, 3)."""
    o = C.lod[0]; noms = [g.name[len(B):] for g in o.vertex_groups]; V = np.array([v.co[:] for v in o.data.vertices]); W = np.zeros((len(V), len(noms)))
    for v in o.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-6); V1 = np.c_[V, np.ones(len(V))]; gros = np.array(noms)[W.argmax(1)]; garde = ~np.isin(gros, exclus); Q = []
    for P in poses:
        S = {n: P[n]@np.linalg.inv(C.M0[n]) for n in noms if n in P}; v = np.einsum('nb,bij,nj->ni', W, np.array([S.get(n, np.eye(4)) for n in noms]), V1); q = v.copy()
        for _ in range(6): M = sum(w[:, None, None]*S[n] for n, w in poids(C, q[:, 0], q[:, 2]).items()); q = np.linalg.solve(M, v[..., None])[..., 0]
        Q.append(q[:, :3])
    return np.array(Q), garde


def manteau(C, capuche, bas, ample, graine, corps, nu=44, nv=26):
    """Etoffe taillee sur le corps en mouvement, fendue devant du col a l'ourlet ; rend sommets, uv, masque, poids, faces du corps cachees et profondeur du dos."""
    H = C.H; te, cou, ep = H['Head'], H['Neck'], H['LeftArm']; g = np.random.default_rng(graine); f = g.uniform(0, 6, 6); Q, garde = corps; K = Q[:, garde].reshape(-1, 3)
    haut = (K[:, 2].max()+.04) if capuche else ep[2]+.1
    r = [(haut, .001, .001, te[1]+.02), (haut-.03, .07, .08, te[1]+.02), (haut-.085, .115, .13, te[1]), (te[2]+.07, .12, .14, te[1]-.01), (te[2]-.02, .115, .13, te[1]-.005), (cou[2]+.03, .12, .12, cou[1]+.01), (ep[2]+.075, .17, .14, cou[1]+.012)] if capuche else [(ep[2]+.1, .085, .085, cou[1]+.005), (ep[2]+.085, .105, .105, cou[1]+.008), (ep[2]+.07, .15, .13, cou[1]+.012)]
    r += [(ep[2]+.02, .2, .15, ep[1]), (ep[2]-.12, .21, .155, ep[1]), (1.12, .22, .16, ep[1]), (.92, .23, .165, 0.), (.6, .255, .2, .01), (.2, .275, .24, .02)]
    r = np.array(r); bande = np.linspace(ep[2]-.06, haut, nv//2); zz = np.unique(np.round(np.r_[bande, np.linspace(bas, ep[2]-.06, nv-len(bande)+1)], 5))[::-1]; o = np.argsort(r[:, 0])
    A, D, Y = (np.interp(zz, r[o, 0], r[o, j]) for j in (1, 2, 3)); d = lisse(ep[2]+.02, bas, zz)[:, None]; A = A*np.where(zz < ep[2], ample, 1)
    fente = .035+.42*lisse(1.3, bas-.1, zz)
    if capuche: fente = np.maximum(np.where(zz > te[2]+.14, 0, fente), .8*np.sqrt(np.clip(1-((zz-te[2]-.04)/.12)**2, 0, 1)))
    u = np.linspace(0, 1, nu+1); t = fente[:, None]+(2*np.pi-2*fente[:, None])*u; bord = np.minimum(u, 1-u)
    # rayon exige par le corps, toutes poses confondues
    yk = np.interp(K[:, 2], zz[::-1], Y[::-1]); tk = np.arctan2(K[:, 0], yk-K[:, 1]) % (2*np.pi); rk = np.hypot(K[:, 0], K[:, 1]-yk); nom = 1/np.sqrt((np.sin(t)/A[:, None])**2+(np.cos(t)/D[:, None])**2); ex = np.zeros_like(t); pas = np.abs(np.gradient(zz))
    for i in range(1, len(zz)):
        s = np.abs(K[:, 2]-zz[i]) < max(.028, pas[i]*1.05); a, b = tk[s], rk[s]
        if len(a): e = np.abs((t[i][:, None]-a+np.pi) % (2*np.pi)-np.pi) < max(.13, 7./nu); ex[i] = np.where(e, b, 0).max(1)
    ex = np.minimum(np.where(ex > 0, ex+.018, 0), np.where(zz < .8, .37, .5)[:, None]); base = np.maximum(nom, ex); flou = base.copy()
    for _ in range(3): c = np.pad(flou, 1, mode='edge'); flou = np.maximum((c[:-2, 1:-1]+c[2:, 1:-1]+c[1:-1, :-2]+c[1:-1, 2:]+2*flou)/6, base)
    flou[0] = nom[0]
    onde = lambda n, p, q: 1-np.abs(np.sin(n*.5*t+p+q*np.sin(1.7*t+p)+.5*np.sin(zz[:, None]*4+p)))**.75
    pli = (.55*onde(9, f[0], .5)+.3*onde(16, f[1], .4)+.25*onde(5, f[2], .7))*(.012+.085*d)*np.where(zz > cou[2], .7, 1)[:, None]*lisse(haut, haut-.05, zz)[:, None]; R = flou+pli
    P = np.stack([R*np.sin(t), Y[:, None]-R*np.cos(t), np.broadcast_to(zz[:, None], t.shape)], -1)
    if capuche: # bord de la capuche avance au-dessus du visage
        P[..., 1] -= .085*np.exp(-bord*11)*(lisse(te[2]-.1, te[2]+.03, zz)*lisse(haut+.02, te[2]+.13, zz))[:, None]
    k = t[-1]; cs = np.stack([np.cos(k), np.sin(k), 0*k], -1); ourlet = np.maximum(0, bruit(cs*2.6+[0, 0, graine], 1.7))*.26+np.maximum(0, bruit(cs*9+[0, 0, graine], 1.))*.12
    P[..., 2] += ourlet*lisse(.45, 0, (zz-bas)/(haut-bas))[:, None]**2; W = poids(C, P[..., 0], P[..., 2])
    # le corps que l'etoffe couvre a toutes les poses n'est pas dessine
    z = Q[..., 2]; yq = np.interp(z, zz[::-1], Y[::-1]); aq = np.abs(np.arctan2(Q[..., 0], yq-Q[..., 1])); lim = np.interp(z, zz[::-1], fente[::-1])+.6
    cache = ((z > bas+.34) & (aq > lim) & (z < (haut if capuche else ep[2]+.03)) & garde).all(0)
    if capuche: cache |= ((z > te[2]+.175) & (z < haut)).all(0)
    dos = np.interp(1.23, zz[::-1], (Y+R[:, nu//2])[::-1])
    return P, np.stack(np.broadcast_arrays(u[None]*2.4, (haut-zz)[:, None]), -1), np.ones((len(zz)-1, nu), bool), W, cache, dos


def etoffe(C, nom, P, uv, m, W, mat):
    n, k = P.shape[:2]; i, j = np.nonzero(m); I = lambda a, b: a*k+b % k; F = np.stack([I(i, j), I(i+1, j), I(i+1, j+1), I(i, j+1)], 1)
    me = bpy.data.meshes.new(nom); me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist()); u = me.uv_layers.new(name='uv'); U = np.stack([uv[i, j], uv[i+1, j], uv[i+1, j+1], uv[i, j+1]], 1); u.data.foreach_set('uv', U.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True]*len(F)); me.materials.append(mat)
    o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o)
    for b, w in W.items():
        g = o.vertex_groups.new(name=B+b); w = w.ravel()
        for v in np.nonzero(w > .004)[0]: g.add([int(v)], float(w[v]), 'REPLACE')
    return o


def ballot(C, nom, mat, graine, dos):
    """Charge ficelee dans le dos."""
    a = np.linspace(0, 2*np.pi, 15)[:-1]; b = np.linspace(0, np.pi, 9); D = np.stack([np.sin(b)[:, None]*np.cos(a), np.sin(b)[:, None]*np.sin(a), np.broadcast_to(np.cos(b)[:, None], (9, 14))], -1); D = np.sign(D)*np.abs(D)**.72
    P = D*[.225, .135, .175]*(1+fbm(D*1.6+graine, 1.6, 3)[..., None]*.55)*(1-.2*np.exp(-(D[..., :1]/.12)**2))*(1-.16*np.exp(-((D[..., 2:]-.15)/.13)**2))+[.01, dos+.075, 1.23]
    return etoffe(C, nom, P, np.stack(np.broadcast_arrays(np.linspace(0, 1.2, 15)[None], np.linspace(0, .6, 9)[:, None]), -1), np.ones((8, 14), bool), {'Spine2': np.ones((9, 14))*.75, 'Spine1': np.ones((9, 14))*.25}, mat)


def habille(C, k, poses, exclus=()):
    nom, _, cap, bas, amp, bal, _, _ = VARIANTES[k]; mats = [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ('Chair', 'Etoffe', 'Ballot')]; res = []; corps_m = corps_en_mouvement(C, poses, [*exclus, 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase']); Vr = np.array([v.co[:] for v in C.lod[0].data.vertices])
    for i, corps in enumerate(C.lod):
        corps.data.materials.clear(); corps.data.materials.append(mats[0]); P = manteau(C, cap, bas, amp, k*7+3, corps_m, *((78, 44) if i == 0 else (34, 20))); o = [corps, etoffe(C, 'e', *P[:4], mats[1])]
        if i == 0: cache0 = P[4]
        V = np.array([v.co[:] for v in corps.data.vertices]); proche = cache0 if i == 0 else np.array([cache0[np.argmin(((Vr-p)**2).sum(1))] for p in V])
        import bmesh; bm = bmesh.new(); bm.from_mesh(corps.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(proche[v.index] for v in q.verts)], context='FACES'); bm.to_mesh(corps.data); bm.free()
        if bal: o.append(ballot(C, 'b', mats[2], k, P[5]))
        bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in o]; bpy.context.view_layer.objects.active = corps
        for x in o[1:]: x.data.uv_layers[0].name = corps.data.uv_layers[0].name
        bpy.ops.object.join(); corps.name = f'{nom}_LOD{i}'; corps.parent = C.a; md = corps.modifiers.new('a', 'ARMATURE'); md.object = C.a; res.append(corps)
    return res


def variante(k):
    nom, src, *_ , v, _b = VARIANTES[k]; C = Corps(src, (4200, 1100)); L = habille(C, k, [marche(C, i/8, v, k) for i in range(8)]+[attente(C, i/3, v, k) for i in range(3)]); act = bpy.data.actions.new('Marche'); C.a.animation_data_create().action = act
    for f in range(MARCHE[0], MARCHE[1]+1, 3): C.cle(marche(C, (f-MARCHE[0])/(MARCHE[1]-MARCHE[0]), v, k), f)
    for f in range(ATTENTE[0], ATTENTE[1]+1, 10): C.cle(attente(C, (f-ATTENTE[0])/(ATTENTE[1]-ATTENTE[0]), v, k), f)
    S = bpy.context.scene; S.frame_start, S.frame_end = MARCHE[0], ATTENTE[1]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in (C.a, *L)]
    bpy.ops.export_scene.fbx(filepath=f'{SORTIE}/{nom}.fbx', use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=.2, mesh_smooth_type='FACE', use_tspace=False, path_mode='STRIP')
    print('MORT', nom, [len(o.data.loop_triangles) or len(o.data.polygons) for o in L]); return C, L


def fige(C, L, P, lot, nom, k, T=(0, 0, 0), poing=None):
    """Copie la pose dans le lot de decor. poing : cote dont la main se referme."""
    C.cle(P, 500); bpy.context.scene.frame_set(500); o = L[0]; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = np.array([x.co[:] for x in me.vertices])
    if poing:
        M = P[poing+'Hand']; a = unit(M[:3, :3]@np.linalg.inv(C.M0[poing+'Hand'][:3, :3])@(C.bout[poing+'Hand']-C.H[poing+'Hand'])); g = o.vertex_groups[B+poing+'Hand'].index
        w = np.array([max([y.weight for y in x.groups if y.group == g] or [0]) for x in me.vertices]) > .6; q = v-M[:3, 3]; t = q@a; i = w & (t > .075); n = unit(np.cross(a, unit(np.cross(a, UP)+1e-6))); n = n if n[2] > 0 else -n; r = .021; th = np.minimum((t[i]-.075)/r, 3.9); h = q[i]@n; s = q[i]-np.outer(t[i], a)-np.outer(h, n)
        v[i] = M[:3, 3]+s+np.outer(.075+(r-h)*np.sin(th), a)+np.outer(r-(r-h)*np.cos(th), n); lot.paume = (M[:3, 3]+a*.088+n*.03, a, n)
    uv = me.uv_layers.active.data; noms = {'Chair': f'corps {VARIANTES[k][1]}', 'Etoffe': 'etoffe', 'Ballot': 'etoffe claire'}
    for s, mat in enumerate(o.data.materials):
        Q, U = [], []
        for p in me.polygons:
            if p.material_index != s: continue
            i = list(p.loop_indices); i = i+[i[-1]]*(4-len(i)) if len(i) < 4 else i[:4]; Q.append([v[me.loops[x].vertex_index] for x in i]); U.append([uv[x].uv[:] for x in i])
        if Q:
            lot(nom, noms[mat.name]).quads(np.array(Q)+T, np.array(U))
            if mat.name == 'Etoffe': lot(nom, 'etoffe').quads(np.array(Q)[:, ::-1]+T, np.array(U)[:, ::-1])
    e.to_mesh_clear()


def assis(C, v, k, table=True):
    R = {}; buste(R, v, .06*k, .05*math.sin(k*3), .32+.1*(k % 2), .2*math.sin(k*5), .16*math.sin(k*2)); bas = np.array([0, .0, .53]); P = C.pose(R, bas)
    for c, s in (('Left', 1), ('Right', -1)):
        C.jambe(R, c, P[c+'UpLeg'][:3, 3], np.array([s*.14, -.43-.06*s, C.H['LeftFoot'][2]]), 0, unit([s*.12, -1, .5])); ep = P[c+'Arm'][:3, 3]
        co = ep+unit([s*.26, -.5, -.86])*np.linalg.norm(C.H[c+'ForeArm']-C.H[c+'Arm']); m = np.array([s*.09, -.6, .82]) if table else np.array([s*.12, -.4, .56]); C.bras(R, c, co-ep, m-co)
    return C.pose(R, bas)


def gisant(C, k):
    """Couche sur le dos, un bras tendu vers la route."""
    R0 = rx(-np.pi/2)@rz(0); R = {}; T = ry(.0); G = {}
    buste(G, .1, 0, .1, .1, .75, .15); R = {n: R0@M for n, M in G.items()}; bas = np.array([0, 0, .145]); P = C.pose(R, bas)
    for c, s, g in (('Left', 1, .16), ('Right', -1, .02)):
        h = P[c+'UpLeg'][:3, 3]; cible = h+np.array([s*g+.02*s, -.74 if s > 0 else -.83, .0]); cible[2] = .09; d = {}; C.jambe(d, c, h, cible, 0, unit([s*.7, 0, .7])); d[c+'Foot'] = ry(s*.5)@R0; d[c+'ToeBase'] = d[c+'Foot']; R.update(d)
    C.bras(R, 'Left', [1., .1, -.06], [.98, -.32, -.02]); C.bras(R, 'Right', [-.5, -.85, .0], [.62, -.62, .3]); R['LeftHand'] = R['LeftForeArm']
    return C.pose(R, bas)


def signe(C):
    """Debout, un bras leve qui appelle, l'autre main fermee sur un baton de marche."""
    R = {}; buste(R, .1, .06, .03, -.12, .1, .1); bas = C.H['Hips']+[.02, .02, -.03]; P = C.pose(R, bas)
    for c, s in (('Left', 1), ('Right', -1)): a = C.H[c+'Foot'].copy(); a[0] = s*.1; a += AV*(.07*s); C.jambe(R, c, P[c+'UpLeg'][:3, 3], a, 0, unit(AV+[s*.15, 0, 0]))
    C.bras(R, 'Left', [.72, -.3, .42], [.18, -.22, 1.]); C.bras(R, 'Right', [-.42, -.3, -1], [-.12, -1., .28])
    return C.pose(R, bas)


def noye(C, k):
    """Debout dans l'eau, la tete tombee, les bras un peu ecartes du corps par l'eau."""
    R = {}; buste(R, (.34, .22, .46)[k], (.05, -.12, .08)[k], (.05, -.06, .02)[k], (.55, .2, .75)[k], (.2, -.25, .05)[k], (.08, -.1, .02)[k]); bas = C.H['Hips']+[.01, .02, -.03]; P = C.pose(R, bas)
    for c, s in (('Left', 1), ('Right', -1)): a = C.H[c+'Foot'].copy(); a[0] = s*.12; a += AV*(.05*s); C.jambe(R, c, P[c+'UpLeg'][:3, 3], a, 0, unit(AV+[s*.15, 0, 0])); C.bras(R, c, [s*(.42, .22, .5)[k], -.1-.12*s*k, -1], [s*(.34, .1, .55)[k], -.3, -1])
    return C.pose(R, bas)


def fait():
    if 'noyes' in CHOIX:
        lot = Lot()
        for j, k in enumerate((1, 4, 0)): VARIANTES[k] = (*VARIANTES[k][:3], (.62, .95, .5)[j], (1., .95, 1.08)[j], 0, *VARIANTES[k][6:]); C = Corps(VARIANTES[k][1], (4200,)); P = noye(C, j); L = habille(C, k, [P], [c+m for c in ('Left', 'Right') for m in ('ForeArm', 'Hand')]); fige(C, L, P, lot, f'Noye{j+1}', k)
        lot.ecrit(SORTIE+'/noyes.vmsh', 60); print('MORT noyes'); return
    if 'signe' in CHOIX:
        lot = Lot(); k = 2; VARIANTES[k] = (*VARIANTES[k][:3], .34, 1.05, 0, *VARIANTES[k][6:]); C = Corps(VARIANTES[k][1], (5200,)); P = signe(C); L = habille(C, k, [P], ['LeftArm', 'LeftForeArm', 'LeftHand', 'RightForeArm', 'RightHand']); fige(C, L, P, lot, 'Signe', k, poing='Right')
        m = lot.paume[0]; h = np.linspace(0, 1, 12)[:, None]; ch = np.array([m[0]-.03, m[1]-.05, 0])*(1-h)+np.array([m[0]+.02, m[1]+.03, 1.72])*h+np.c_[.012*np.sin(h*9), .01*np.sin(h*7+1), 0*h]
        lot('Signe', 'bois').balaye(ch, np.c_[np.cos(np.linspace(0, 2*np.pi, 9)), np.sin(np.linspace(0, 2*np.pi, 9))]*.017, tuile=.4); lot.ecrit(SORTIE+'/signe.vmsh', 60); print('MORT signe', m.round(2)); return
    for k in range(len(VARIANTES)):
        if not CHOIX or str(k) in CHOIX: variante(k)
    if CHOIX and 'poses' not in CHOIX: return
    lot = Lot()
    for nom, k, table in (('Assis1', 1, True), ('Assis2', 4, True), ('Assis3', 2, False)):
        C = Corps(VARIANTES[k][1], (5200,)); VARIANTES[k] = (*VARIANTES[k][:3], .86, .97, 0, *VARIANTES[k][6:]); P = assis(C, .42 if table else .55, k, table); L = habille(C, k, [P], [c+m for c in ('Left', 'Right') for m in ('ForeArm', 'Hand', 'UpLeg', 'Leg')]); fige(C, L, P, lot, nom, k)
    k = 2; VARIANTES[k] = (*VARIANTES[k][:3], .95, .92, 0, *VARIANTES[k][6:]); C = Corps(VARIANTES[k][1], (7000,)); P = gisant(C, k); L = habille(C, k, [P], ['LeftArm', 'LeftForeArm', 'LeftHand']); fige(C, L, P, lot, 'Gisant', k, poing='Left')
    lot.ecrit(SORTIE+'/poses.vmsh', 60); import json; json.dump(dict(paume=[x.tolist() for x in lot.paume]), open(SORTIE+'/poses.json', 'w'))


if __name__ == '__main__': fait()
