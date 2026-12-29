"""Demon de la faim des Paludes, squelette et mouvements : blender -b -P rodeur.py -- sortie.fbx [dossier d'apercus] [pas]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import rodeur_corps as rc, noyes
from forme import rot

V, unit = rc.V, rc.unit
IPS = 30; NAGE, LEVE = 5., 21.; CORPS, TETE, PAS_TETE, PAS_NOYE = 58000, 26000, .012, .0065
B = rc.os_repos(); X = V(1, 0, 0); Z = V(0, 0, 1)
COLONNE = ['bassin', 'rein', 'dos', 'cage', 'cou', 'nuque', 'tete']
QUAI = -3.3  # bord du ponton devant la bete


# --- mouvements
def courbe(t, cles):
    """Hermite monotone : pas de depassement entre deux cles."""
    T, Y = np.array([c[0] for c in cles], float), np.array([c[1] for c in cles], float); Y = Y.reshape(len(T), -1); h = np.diff(T)[:, None]; d = np.diff(Y, axis=0)/h; m = np.zeros_like(Y)
    a, b = d[:-1], d[1:]; ok = a*b > 0; m[1:-1] = np.where(ok, 2*a*b/np.where(ok, a+b, 1), 0); t = np.clip(t, T[0], T[-1]); i = min(np.searchsorted(T, t, 'right')-1, len(T)-2); u = (t-T[i])/h[i, 0]
    r = (2*u**3-3*u**2+1)*Y[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*Y[i+1]+(u**3-u*u)*h[i]*m[i+1]; return r if len(r) > 1 else float(r[0])


def base(d, n):
    d = unit(d); s = unit(np.cross(d, n)); return np.stack([s, d, np.cross(s, d)], 1)


def nage(t):
    w = 2*np.pi*t/NAGE; P = dict(racine=V(0, 0, -.52+.05*np.sin(w*2)), roulis=4*np.sin(w), tangages=[0, 0, 0, 1, -9, -9], lacets=[7*np.sin(w-j*.75)*(1 if j < 4 else -.7) for j in range(6)], tete=(-3+2*np.sin(w*2+1), 6*np.sin(w-3.4), 0), machoire=-15+4*np.sin(w))
    for c, s, f in (('G', 1, 0.), ('D', -1, np.pi)):
        a = w+f; P['main'+c] = (V(s*(2.05+.35*np.sin(a)), -3.45+1.2*np.cos(a), -.72+.36*max(np.sin(a), 0)), V(s*-.1, -.9, -.32), V(0, .3, -.95), V(s*.75, .2, .72)); P['flex'+c] = 14+10*np.cos(a)
        P['pied'+c] = (V(s*(.95+.1*np.sin(a)), 6.35, -.75+.14*np.sin(a*1+1)), V(s*.6, 0, .2))
    return P


def leve(t):
    k = lambda *c: courbe(t, c); r = lambda x: courbe(max(x, 0), ((0, 0), (1, 1)))
    P = dict(racine=V(0, k((0, .5), (4, .0), (10, -.1), (12.5, -.25), (16, 0), (21, .9)), k((0, -1.75), (2.4, -.55), (3.2, -.42), (6, 1.02), (9, .95), (11.6, .55), (14.6, .60), (17.5, -.2), (21, -1.85))),
             roulis=k((0, 0), (4.4, -5), (6.4, 3), (8, 6), (12, 4), (15, 3), (18, -2), (21, 0)))
    tors = lambda t: courbe(t, ((0, (0, 0, 0, 0)), (2.6, (1, 1, 1, 1)), (6, (11, 13, 15, 12)), (9, (11, 13, 14, 11)), (11.6, (6, 6, 6, 1)), (14.6, (7, 7, 7, 3)), (17.5, (3, 3, 3, 2)), (21, (0, 0, 0, 0))))
    souffle = 1.3*np.sin(t*2.1); T = tors(t); P['tangages'] = [T[0], tors(t-.1)[1], tors(t-.2)[2]+souffle*.5, tors(t-.3)[3]+souffle, k((0, -9), (3, -16), (5.6, -30), (7.4, -6), (9, -8), (11.6, -16), (13.2, -4), (15, -10), (18, -14), (21, -9)), k((0, -9), (3, -14), (5.8, -30), (7.6, -8), (9.2, -8), (11.8, -12), (13.4, 2), (15, -8), (18, -12), (21, -9))]
    P['lacets'] = [k((0, 0), (5, 3), (9, -3), (12, -4), (16, 2), (21, 0))*.5]*4+[k((0, 0), (8, 0), (11.8, -6), (14.5, -4), (17, 0), (21, 0))]*2
    renifle = sum(5.5*np.exp(-((t-c)/.13)**2) for c in (10.7, 11.25, 11.8, 12.2, 12.55))
    P['tete'] = (k((0, -6), (3.2, -34), (5.8, -62), (7.7, -6), (9.4, -10), (11.6, -8), (13.3, 14), (14.6, -4), (17, -22), (21, -6))+renifle, k((0, 0), (8, 0), (11.8, -5), (14, 3), (17, 8), (21, 0)), k((0, 0), (5.6, 9), (8.2, 0), (10, -4), (12.2, -17), (14.4, -8), (17, 0), (21, 0)))
    P['machoire'] = k((0, -22), (3, -18), (5.6, 2), (7.6, -21), (10, -22), (12.6, -18), (13.5, 17), (14.1, 15), (15, -23), (21, -23))+renifle*-.4
    y0 = -.15*P['racine'][1]; appui = V(1.95, -2.35, -.62); nageur = V(2.0, -3.1, -1.9)
    P['mainG'] = (courbe(t, ((0, nageur), (2.6, V(2.1, -2.9, -.7)), (3.4, appui), (16.4, appui), (18, V(1.9, -2.4, -1.)), (21, nageur))), V(.12, -.96, -.18), V(0, .16, -.98), V(.85, .25, .45)); P['flexG'] = 8
    D = [(0, nageur), (2.6, V(2.1, -2.9, -.7)), (3.4, appui), (6.6, appui), (7.5, V(1.75, -2.5, 1.95)), (8.2, V(1.42, -2.85, 1.35)), (8.45, V(1.36, -2.86, .735)), (15.3, V(1.36, -2.86, .735)), (16.1, V(1.42, -2.55, .75)), (17.2, V(1.6, -2.2, -.4)), (21, nageur)]
    pose_ = k((0, 0), (6.7, 0), (7.5, 1.), (8.45, 0), (21, 0)); q = k((0, 0), (6.7, 0), (8.3, 1), (15.2, 1), (16.4, 0), (21, 0)); P['mainD'] = (courbe(t, [(a, b*[-1, 1, 1]) for a, b in D]), V(.10*q-.12*(1-q), -.97, -.12-.55*pose_-.10*q), V(0, .14+.5*pose_, -.98), V(-.9, .3, .55))
    P['flexD'] = k((0, 8), (6.8, 14), (7.6, -12), (8.35, -10), (8.5, 6), (9.3, 13), (12, 13), (13.6, 26), (15, 20), (16.2, 34), (18, 10), (21, 8)); P['quai'] = q
    z = P['racine'][2]; h = np.clip((z+.5)/1.5, 0, 1)
    for c, s in (('G', 1), ('D', -1)): P['pied'+c] = (V(s*(.95+.15*h), 6.35-1.75*h, -.78+min(z+.5, 0)), V(s*.6, -.7*h, .2-.9*h))
    return P


def resout(P):
    """Pose -> nom -> (rotation globale, position de tete)."""
    R, T = {}, {}; dg = np.pi/180
    def suit(n, Rg=None): p = B[n][0]; T[n] = T[p]+R[p]@(B[n][1]-B[p][1]); R[n] = R[p] if Rg is None else Rg
    R['racine'] = np.eye(3); T['racine'] = B['racine'][1]+P['racine']; a = l = 0.
    for i, n in enumerate(COLONNE[:-1]): a += P['tangages'][i]; l += P['lacets'][i]; suit(n, rot(Z, l*dg)@rot(X, -a*dg)@rot(V(0, 1, 0), P['roulis']*(1-.13*i)*dg))
    ta, ly, ro = P['tete']; suit('tete', rot(Z, (l*.35+ly)*dg)@rot(X, -ta*dg)@rot(V(0, 1, 0), ro*dg)); suit('machoire', R['tete']@rot(X, P['machoire']*dg))
    for c, s in (('G', 1), ('D', -1)):
        def deux(h, k, cible, pole):
            """Os h puis k vers une cible, pli du cote du pole."""
            H = T[h]; la, lb = np.linalg.norm(B[h][2]-B[h][1]), np.linalg.norm(B[k][2]-B[k][1]); d = cible-H; D = min(np.linalg.norm(d), (la+lb)*.992); u = unit(d); x = (la*la-lb*lb+D*D)/(2*D); v = unit(pole-(pole@u)*u); K = H+u*x+v*np.sqrt(max(la*la-x*x, 0)); F = H+u*D
            n0 = np.cross(B[h][2]-B[h][1], B[k][2]-B[k][1]); n1 = np.cross(K-H, F-K); R[h] = base(K-H, n1)@base(B[h][2]-B[h][1], n0).T; T[k] = K; R[k] = base(F-K, n1)@base(B[k][2]-B[k][1], n0).T; return F
        cible, d, paume, pole = P['main'+c]; suit('clavicule'+c); E = T['clavicule'+c]+R['cage']@(B['bras'+c][1]-B['clavicule'+c][1]); w = unit(cible-E); e0 = R['cage']@unit(B['clavicule'+c][2]-B['clavicule'+c][1]); ax = np.cross(e0, w); R['clavicule'+c] = rot(unit(ax), .16*np.linalg.norm(ax))@R['cage']
        suit('bras'+c, np.eye(3)); F = deux('bras'+c, 'avant'+c, cible, pole); m = 'main'+c; T[m] = F; mir = V(s, 1, 1); R[m] = base(d, paume)@base(rc.AV*mir, rc.BAS*mir).T
        for i in range(5):
            axe = np.cross(unit(B[f'd{i}1{c}'][1]-B[f'd{i}0{c}'][1]), rc.BAS*mir); axe = unit(axe)
            for j in range(3): n = f'd{i}{j}{c}'; f = P['flex'+c]*((.4, 1.1, .9)[j] if i < 4 else .5)*(1+.18*np.sin(i*2.1)); suit(n); R[n] = R[B[n][0]]@rot(axe, f*dg)
        cible, pole = P['pied'+c]; suit('cuisse'+c, np.eye(3)); F = deux('cuisse'+c, 'jambe'+c, cible, pole); T['pied'+c] = F; R['pied'+c] = R['jambe'+c]
    return R, T


# --- maillage
def allege(v, q, n, bouge=None):
    """Quads -> triangles, n au plus ; bouge(v, normales) deplace les sommets avant la reduction."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update()
    if bouge: a = np.zeros(len(v)*3); me.vertices.foreach_get('normal', a); me.vertices.foreach_set('co', bouge(v, a.reshape(-1, 3)).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, dehors(v, f)


def dehors(v, f):
    """Faces vers l'exterieur (volume signe positif)."""
    t = v[f]; return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def construit(h):
    """Sommets, triangles, poids, genre (dent, noye, chair a vif) et part de ciel ; corps, tete, dents puis noyes."""
    L = rc.volumes(); T = ('tete', 'tete-', 'machoire'); vs, fs, W, cols, aos = [], [], [], [], []; n0 = 0
    def ajoute(v, f, w, col, ao): nonlocal n0; vs.append(v); fs.append(f+n0); W.extend(w); cols.append(col if col.shape[1] == 4 else np.c_[col, np.zeros(len(v))]); aos.append(ao); n0 += len(v)
    def bouge(v, n): N, w = rc.poids(v, L); return v+n*(rc.relief(v, n, w, N)+rc.ecorche(v)[2])[:, None]
    peau = [allege(*rc.maillage([x for x in L if x[0] not in T], h), CORPS, bouge), allege(*rc.maillage([x for x in L if x[0] in T], PAS_TETE, rc.O+V(-.7, -1.2, -1.1), rc.O+V(.7, .8, .8)), TETE, bouge)]
    rng = np.random.default_rng(3); D = rc.dents(rng); bases = np.array([b for _, b, *_ in D]); tout_v = np.r_[peau[0][0], peau[1][0]]; tout_f = np.r_[peau[0][1], peau[1][1]+len(peau[0][0])]; A = BVHTree.FromPolygons(tout_v.tolist(), tout_f.tolist())
    for v, f in peau:
        N, w = rc.poids(v, L); g = (v-rc.O)*[1, -1, 1]; col = np.zeros((len(v), 3)); gorge = np.exp(-(((g-[0, .36, -.44])/[.21, .42, .22])**2).sum(1)*1.1)*1.3; pres = abs(g).max(1) < 1.2; gencive = np.zeros(len(v)); gencive[pres] = np.exp(-(np.sqrt(((v[pres][:, None]-bases[None])**2).sum(-1)).min(1)/.045)**2)
        dedans = np.zeros(len(v))
        for i in np.where((v[:, 1] > -1.35) & (v[:, 1] < .7) & (abs(v[:, 0]) < .85))[0]: y = min(max((v[i, 1]+1.10)/.222, 0), 7); r = rc.cote(y, 1.6, 1); dedans[i] = 1.
        n = normales(v, f); axe = np.stack([np.zeros(len(v)), v[:, 1], np.interp(-v[:, 1], -rc.COL[:, 1], rc.COL[:, 2])-.55], 1); r = v-axe; vers = -(n*r).sum(1)/(np.linalg.norm(r, axis=1)+1e-6)
        col[:, 2] = np.clip(np.maximum.reduce([gorge, gencive*.9, dedans*np.clip(vers*1.6, 0, .8)]), 0, 1)
        pl, bo, _ = rc.ecorche(v); col[:, 1] = .42*(bo > .5); poids = [{b: w[i, k] for i, b in enumerate(N) if w[i, k] > .02} for k in range(len(v))]
        ajoute(v, f, poids, np.c_[col, np.maximum(pl, bo)], occlusion(v, n, A))
        for a_, f_, w_, dessous in rc.lambeaux(v, n, poids, pl, rng, 85 if len(v) > 20000 else 26): ajoute(a_, f_, [w_]*len(a_), np.c_[np.zeros((len(a_), 3)), dessous], np.full(len(a_), .5))
    for os_, b, p, r in D:
        d = p-b; x = unit(np.cross(d, V(0, .3, 1.))); y = unit(np.cross(d, x)); A_ = []; courb = y*np.linalg.norm(d)*.10*rng.normal()
        for u, e_ in ((-.25, 1.), (.35, .80), (.75, .42)): A_ += [b+d*u+courb*np.sin(u*np.pi)+r*e_*(np.cos(t)*x*.8+np.sin(t)*y) for t in np.linspace(0, 2*np.pi, 7)[:-1]]
        A_ = np.array(A_+[p]); F = [t for i in range(2) for j in range(6) for t in ((i*6+j, i*6+(j+1) % 6, (i+1)*6+(j+1) % 6), (i*6+j, (i+1)*6+(j+1) % 6, (i+1)*6+j))]+[(12+j, 12+(j+1) % 6, 18) for j in range(6)]
        ajoute(A_, dehors(A_, np.array(F)), [{os_: 1.}]*19, np.tile([1., 0, 0], (19, 1)), np.repeat([.45, .7, .85, 1.], [6, 6, 6, 1]))
    M = {}
    for nom, f_ in noyes.MODELES.items():
        l = [('x', q) for q in f_()]; v, f = allege(*rc.maillage(l, PAS_NOYE, V(-.36, -.46, -.32), V(.16, .56, .20)), 3400 if nom in ('cri', 'plainte', 'avale') else 2000); M[nom] = v, f, .25+.75*occlusion(v, normales(v, f), BVHTree.FromPolygons(v.tolist(), f.tolist()), .3)
    for nom, w, R, p, k in rc.captifs():
        v, f, ao = M[nom]; assert np.linalg.det(R) > .9, nom; ajoute(v@R.T*k+p, f, [w]*len(v), np.tile([0, 1., 0], (len(v), 1)), ao)
    return np.concatenate(vs), np.concatenate(fs), W, np.concatenate(cols), np.concatenate(aos)


def occlusion(v, n, A, portee=1.6, rayons=20):
    rng = np.random.default_rng(1); D = rng.normal(size=(rayons, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; R = np.zeros(len(v)); e = min(.02, portee*.02)
    for i in range(len(v)):
        p = Vector(v[i]+n[i]*e); k = 0
        for d in D: d = d if d@n[i] > 0 else -d; k += A.ray_cast(p, Vector(d), portee)[0] is None
        R[i] = k/rayons
    return R


def main():
    a = sys.argv[sys.argv.index('--')+1:]; h = float(a[2]) if len(a) > 2 else .028; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = IPS
    v, f, W, col, ao = construit(h); print('triangles', len(f), 'sommets', len(v), 'occlusion', np.percentile(ao, [5, 25, 50, 75, 95]).round(2))
    me = bpy.data.meshes.new('Rodeur'); me.from_pydata(v.tolist(), [], f.tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); x = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('normal', x); n = x.reshape(-1, 3)
    k = np.abs(n)**4+1e-6; k /= k.sum(1)[:, None]; li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
    for nom, U in (('repos', v[:, :2]), ('hauteur', np.stack([v[:, 2], ao], 1)), ('plans', k[:, :2])): me.uv_layers.new(name=nom).data.foreach_set('uv', U[li].astype(np.float32).ravel())
    c = me.color_attributes.new('genre', 'BYTE_COLOR', 'CORNER'); c.data.foreach_set('color_srgb', col[li].astype(np.float32).ravel())
    # squelette
    ad = bpy.data.armatures.new('os'); ar = bpy.data.objects.new('Squelette', ad); S.collection.objects.link(ar); bpy.context.view_layer.objects.active = ar; bpy.ops.object.mode_set(mode='EDIT')
    for o, (p, t, b) in B.items(): e = ad.edit_bones.new(o); e.head, e.tail = t, b; e.parent = ad.edit_bones[p] if p else None
    bpy.ops.object.mode_set(mode='OBJECT'); M0 = {b.name: np.array(b.matrix_local) for b in ad.bones}
    ob = bpy.data.objects.new('Rodeur', me); S.collection.objects.link(ob); ob.parent = ar; md = ob.modifiers.new('a', 'ARMATURE'); md.object = ar; G = {}
    for i, d in enumerate(W):
        for o, x in d.items(): G.setdefault(o, []).append((i, x))
    for o, l in G.items():
        g = ob.vertex_groups.new(name=o)
        for i, x in l: g.add([i], float(x), 'REPLACE')
    # cles
    ar.animation_data_create().action = bpy.data.actions.new('Rodeur')
    for b in ar.pose.bones: b.rotation_mode = 'QUATERNION'
    def cle(R, T, image, avant):
        M = {}
        for o in B: m = np.eye(4); m[:3, :3] = R[o]@M0[o][:3, :3]; m[:3, 3] = T[o]; M[o] = m
        for o, (p, *_) in B.items():
            L_ = np.linalg.inv(M0[p])@M0[o] if p else M0[o]; Q = np.linalg.inv(M[p])@M[o] if p else M[o]; mat = Matrix((np.linalg.inv(L_)@Q).tolist()); pb = ar.pose.bones[o]; q = mat.to_quaternion()
            if o in avant and avant[o].dot(q) < 0: q.negate()
            avant[o] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=image)
            pb.location = mat.to_translation(); pb.keyframe_insert('location', frame=image)
    fin = 1
    for nom, f_, duree, tours in (('Nage', nage, NAGE, 2), ('Leve', leve, LEVE, 1)):
        n = int(duree*IPS); avant = {}
        for j in list(range(0, n, 2))+[n]: cle(*resout(f_(j/IPS % duree if tours > 1 else j/IPS)), fin+j, avant)
        print('CLIP', nom, fin, fin+n); fin += n+10
    S.frame_start, S.frame_end = 1, fin-10
    if len(a) > 1 and a[1] != '-': apercus(S, a[1])
    bpy.ops.object.select_all(action='DESELECT'); ar.select_set(True); ob.select_set(True); S.frame_set(1)
    bpy.ops.export_scene.fbx(filepath=a[0], use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_step=2, bake_anim_simplify_factor=.1, mesh_smooth_type='OFF', use_tspace=False, colors_type='LINEAR', path_mode='STRIP')


def apercus(S, d):
    S.render.engine = 'BLENDER_WORKBENCH'; sh = S.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.color_type = 'OBJECT'; S.render.resolution_x, S.render.resolution_y = 800, 500
    def boite(nom, a, b, c): m = bpy.data.meshes.new(nom); x = [(i, j, k) for i in (a[0], b[0]) for j in (a[1], b[1]) for k in (a[2], b[2])]; m.from_pydata(x, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o = bpy.data.objects.new(nom, m); o.color = c; S.collection.objects.link(o)
    boite('eau', (-30, -30, -.02), (30, 30, 0), (.10, .07, .07, 1)); boite('quai', (-9, QUAI-1.72, .45), (9, QUAI, .55), (.30, .24, .18, 1)); boite('homme', (.75, QUAI-1.1, .55), (1.15, QUAI-.75, 2.3), (.2, .4, .7, 1)); bpy.data.objects['Rodeur'].color = (.55, .5, .46, 1)
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
    l0 = int(NAGE*IPS)+11
    for nom, im, p, cible, f in [('n0', 1, (7, -6, 2.6), (0, .5, 0), 32), ('n1', 76, (7, -6, 2.6), (0, .5, 0), 32)]+[(f't{t:04.1f}', l0+int(t*IPS), (6.5, -6.8, 2.6), (0, -1, 1.7), 26) for t in (2.6, 4.4, 5.8, 7.5, 8.6, 11.6, 13.5, 16.2)]+[(f'y{t:04.1f}', l0+int(t*IPS), (.9, QUAI-.9, 2.17), (-.1, -1.2, 2.8), 21) for t in (5.8, 8.6, 11.9, 13.5)]:
        S.frame_set(im); co.location = p; co.rotation_euler = (Vector(cible)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = f; bpy.data.objects['homme'].hide_render = nom[0] == 'y'; S.render.filepath = f'{d}/{nom}.png'; bpy.ops.render.render(write_still=True)


main()
