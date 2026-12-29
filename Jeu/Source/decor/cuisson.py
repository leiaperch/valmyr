"""Lumiere indirecte rangee dans les couleurs de sommet : R = ciel visible, B = rebond du soleil. V reste la teinte.
blender -b --factory-startup -P cuisson.py -- dossier a.vmsh,b.vmsh [decor en plus,...]
SOLEIL="elevation,azimut" en degres (9,12 par defaut) ; CIEL_SANS=prefixes,... voutes ignorees par la passe du ciel. Le sol garde V et B (route et boue)."""
import bpy, json, os, sys, time
import numpy as np
from mathutils import Vector
D, CIBLES, PLUS = (sys.argv[sys.argv.index('--')+1:]+[''])[:3]; t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 96; S.cycles.max_bounces = 4; S.cycles.diffuse_bounces = 4; S.cycles.use_denoising = False
CLAIR = {'couverture': .18, 'couverture brune': .1, 'couverture claire': .25, 'jute': .16, 'capuche': .08, 'laine': .45, 'toile brune': .15, 'etoffe': .1, 'pierre': .2, 'dalle': .26, 'bois': .13, 'bardeau': .1, 'torchis': .3, 'toile': .35, 'paille': .35, 'sol': .15, 'pierre claire': .3, 'terre cuite': .22, 'lin': .4, 'litanie': .3, 'linge': .3, 'enduit': .4, 'acier': .15, 'acier sombre': .08}
def charge(f):
    d = open(f, 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0]); r = []
    for o in json.loads(d[4:4+n])['objets']:
        if o['matiere'] in ('herbe', 'ble', 'ble touffe', 'verre', 'eau', 'eau cuve', 'marais', 'anguille', 'jour', 'braise'): continue
        p = 4+n+o['debut']; s, t = o['sommets'], o['triangles']; v = np.frombuffer(d, '<f4', s*3, p).reshape(-1, 3)[:, [0, 2, 1]]; no = np.frombuffer(d, '<f4', s*3, p+s*12).reshape(-1, 3)[:, [0, 2, 1]]; i = np.frombuffer(d, '<i4', t*3, p+s*44).reshape(-1, 3)[:, [0, 2, 1]]
        me = bpy.data.meshes.new(o['nom']); me.from_pydata((v+no*.004).tolist(), [], i.tolist()); me.normals_split_custom_set_from_vertices(no.tolist()); me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); ob = bpy.data.objects.new(o['nom'], me); S.collection.objects.link(ob)
        m = bpy.data.materials.get(o['matiere']) or bpy.data.materials.new(o['matiere']); m.use_nodes = True; k = CLAIR.get(o['matiere'], .2); b = m.node_tree.nodes['Principled BSDF']; b.inputs[0].default_value = (k, k, k, 1); b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = 0; me.materials.append(m); r.append((ob, p+s*32, s, o['matiere']))
    return d, r
F = {c: charge(f'{D}/{c}') for c in CIBLES.split(',')}
for c in filter(None, PLUS.split(',')): charge(f'{D}/{c}')
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; fond = w.node_tree.nodes['Background'].inputs
l = bpy.data.lights.new('l', 'SUN'); l.angle = .05; lo = bpy.data.objects.new('l', l); S.collection.objects.link(lo); e, a = np.radians([float(x) for x in os.environ.get('SOLEIL', '9,12').split(',')]); lo.rotation_euler = Vector((-np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), -np.sin(e))).to_track_quat('-Z', 'Y').to_euler()
O = [x[0] for f in F.values() for x in f[1]]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in O]; bpy.context.view_layer.objects.active = O[0]; S.render.bake.target = 'VERTEX_COLORS'
def passe(ciel, soleil, filtre):
    fond[0].default_value = (1, 1, 1, 1); fond[1].default_value = ciel; l.energy = soleil; bpy.ops.object.bake(type='DIFFUSE', pass_filter=filtre, target='VERTEX_COLORS'); r = {}
    for o in O: x = np.empty(len(o.data.vertices)*4, 'f4'); o.data.color_attributes['c'].data.foreach_get('color', x); r[o] = x.reshape(-1, 4)[:, 0].copy()
    return r
SANS = tuple(filter(None, os.environ.get('CIEL_SANS', '').split(',')))   # voutes que la passe du ciel traverse : sous terre, elle ne donne alors que l'ombre propre du relief
def perce(oui):
    for o in O:
        if SANS and o.name.startswith(SANS): o.visible_diffuse = o.visible_shadow = o.visible_glossy = not oui
perce(True); A = passe(1., 0., {'DIRECT', 'INDIRECT'}); perce(False); B = passe(0., np.pi, {'INDIRECT'})
for c, (d, r) in F.items():
    d = bytearray(d)
    for o, p, s, mat in r: x = np.frombuffer(d, '<f4', s*3, p).reshape(-1, 3).copy(); x[:, 0] = np.clip(A[o], 0, 1); x[:, 2] = x[:, 2] if mat == 'sol' else np.clip(B[o]*4, 0, 1); d[p:p+s*12] = x.astype('<f4').tobytes(); 
    open(f'{D}/{c}'.replace('.vmsh', '.cuit.vmsh'), 'wb').write(d); print('CUIT', c, 'ciel', *[f'{o.name}:{A[o].mean():.2f}/{B[o].mean():.3f}' for o, _, _, _ in r][:9], f'{time.time()-t0:.0f}s')
