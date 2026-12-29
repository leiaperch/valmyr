"""Planche des morts : blender -b --factory-startup -P apercu_morts.py -- dossier art sortie.png marche|poses"""
import bpy, json, sys, os
import numpy as np
from mathutils import Vector
D, ART, OUT, MODE = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30
def mat(n, col, img=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs[0].default_value = (*col, 1); b.inputs['Roughness'].default_value = .9
    if img: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); m.node_tree.links.new(t.outputs[0], b.inputs[0])
    return m
src = {'MortA': 'EchoGuerrier', 'MortB': 'EchoMage', 'MortC': 'EchoRodeur', 'MortD': 'EchoMage', 'MortE': 'EchoRodeur'}
et = mat('et', (.09, .075, .06)); bal = mat('bal', (.2, .17, .13)); ch = {s: mat(s, (.3, .3, .3), f'{ART}/Morts/{s}_Mort.png') for s in set(src.values())}
if MODE == 'marche':
    for k, (n, s) in enumerate(src.items()):
        for j in range(2):
            av = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{D}/{n}.fbx'); nv = [o for o in bpy.data.objects if o not in av]; a = next(o for o in nv if o.type == 'ARMATURE')
            for o in nv:
                if o.type == 'MESH':
                    o.hide_render = 'LOD1' in o.name
                    for q in o.material_slots: q.material = ch[s] if q.material.name.startswith('Chair') else et if q.material.name.startswith('Etoffe') else bal
            e = bpy.data.objects.new('e', None); S.collection.objects.link(e); a.parent = e; e.location = (k*1.5-3+j*7.6, 0, 0); e.rotation_euler = (0, 0, -1.2 if j else .25)
            ac = a.animation_data.action; d = k*9
            for lay in ac.layers:
                for st in lay.strips:
                    for bag in st.channelbags:
                        for f in bag.fcurves:
                            for p in f.keyframe_points: p.co.x -= d
    S.frame_set(8); C, P, F = (3.8, 0, .9), (3.8, -15, 2.2), 43
else:
    d = open(D+'/poses.vmsh', 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0]); T = json.loads(d[4:4+n]); X = {}
    for o in T['objets']:
        p = 4+n+o['debut']; s, t = o['sommets'], o['triangles']; v = np.frombuffer(d, '<f4', s*3, p).reshape(-1, 3)[:, [0, 2, 1]]; uv = np.frombuffer(d, '<f4', s*2, p+s*24).reshape(-1, 2); i = np.frombuffer(d, '<i4', t*3, p+s*44).reshape(-1, 3)[:, [0, 2, 1]]
        me = bpy.data.meshes.new(o['nom']); me.from_pydata(v.tolist(), [], i.tolist()); u = me.uv_layers.new(); u.data.foreach_set('uv', uv[i.ravel()].ravel()); me.polygons.foreach_set('use_smooth', [True]*len(i)); ob = bpy.data.objects.new(o['nom'], me); S.collection.objects.link(ob)
        x = X.setdefault(o['nom'], len(X)); ob.location = (x*1.6-2.4, 0, 0); ob.rotation_euler = (0, 0, .6); me.materials.append(ch[o['matiere'][6:]] if o['matiere'].startswith('corps') else et)
    C, P, F = (0, 0, .6), (0, -6, 2.4), 34
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('sol', (.12, .11, .1)))
c = bpy.data.cameras.new('c'); c.lens = F; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = P; o.rotation_euler = (Vector(C)-Vector(P)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o
l = bpy.data.lights.new('l', 'SUN'); l.energy = 4; lo = bpy.data.objects.new('l', l); lo.rotation_euler = (.9, .2, .5); S.collection.objects.link(lo)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .52, 1)
S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 16; S.render.resolution_x, S.render.resolution_y = 1500, 560; S.view_settings.view_transform = 'AgX'; S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
