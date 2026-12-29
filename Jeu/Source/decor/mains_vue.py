"""Vues des mains avec leurs couleurs. blender -b -P mains_vue.py -- a.vmsh sortie.png x,y,z cx,cy,cz focale [feuille]"""
import bpy, json, sys
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
d = open(a[0], 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0]); J = json.loads(d[4:4+n]); b0 = 4+n
for o in J['objets']:
    p = b0+o['debut']; s, t = o['sommets'], o['triangles']; f = lambda k, p: np.frombuffer(d, '<f4', s*k, p).reshape(-1, k); v, no, c = f(3, p)[:, [0, 2, 1]], f(3, p+s*12)[:, [0, 2, 1]], f(3, p+s*32); i = np.frombuffer(d, '<i4', t*3, p+s*44).reshape(-1, 3)[:, [0, 2, 1]]
    me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], i.tolist()); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[c, np.ones(s)].astype('f4').ravel()); me.normals_split_custom_set_from_vertices(no.tolist())
    m = bpy.data.materials.new('m'); m.use_nodes = True; m.use_backface_culling = True; N = m.node_tree.nodes; k = N.new('ShaderNodeVertexColor'); k.layer_name = 'Col'; P = N['Principled BSDF']; m.node_tree.links.new(k.outputs[0], P.inputs['Base Color']); P.inputs['Roughness'].default_value = .35 if o['matiere'] == 'etain' else .7; P.inputs['Metallic'].default_value = .8 if o['matiere'] == 'etain' else 0; me.materials.append(m); S.collection.objects.link(bpy.data.objects.new('m', me))
if len(a) > 5:
    j = json.load(open(a[5])); C, H, W, T = np.array(j['centre']), np.array(j['haut']), j['largeur']/2, j['hauteur']/2; X = np.array([1, 0, 0]); me = bpy.data.meshes.new('f'); me.from_pydata([(C+X*W*x+H*T*y).tolist() for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); S.collection.objects.link(bpy.data.objects.new('f', me))
P, C = (Vector(map(float, x.split(','))) for x in a[2:4]); c = bpy.data.cameras.new('c'); c.lens = float(a[4]); c.clip_start = .01; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = P; o.rotation_euler = (C-P).to_track_quat('-Z', 'Y').to_euler(); S.camera = o
for e, r, col in ((3., (.7, .5, .3), (1, .9, .8)), (1., (-.9, -.9, 0), (.6, .7, 1))): l = bpy.data.lights.new('l', 'SUN'); l.energy = e; l.color = col; q = bpy.data.objects.new('l', l); q.rotation_euler = r; S.collection.objects.link(q)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.25, .27, .3, 1)
S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 16; S.render.resolution_x, S.render.resolution_y = 960, 640; S.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
