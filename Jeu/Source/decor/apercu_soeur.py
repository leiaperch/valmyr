"""Planche de la soeur : blender -b --factory-startup -P apercu_soeur.py -- dossier_sortie dossier_art image.png"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector
D, ART, OUT = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
def mat(n, col, img=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs[0].default_value = (*col, 1); b.inputs['Roughness'].default_value = .9
    if img: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); m.node_tree.links.new(t.outputs[0], b.inputs[0])
    return m
NOM = os.environ.get('MORT', 'soeur'); OBJET = NOM.capitalize()
CORPS = {'Forgeron': 'EchoRodeur', 'Passeur': 'EchoRodeur', 'Pere': 'EchoGuerrier', 'Primas': 'EchoGuerrier'}
def peau(n): p = f'{ART}/Morts/{n}_Mort.png'; return mat('c', (1, 1, 1), p if os.path.exists(p) else f'{ART}/Morts/{CORPS.get(n, n)}_Mort.png')
M = {'cuir': mat('cu', (.10, .06, .035)), 'toile brune': mat('tb', (.13, .09, .065)), 'chale': mat('ch', (.16, .13, .10)), 'lin': mat('li', (.5, .46, .38)), 'robe passeur': mat('rp', (.30, .30, .30)), 'etole passeur': mat('ep', (.04, .04, .05)), 'robe primas': mat('rr', (.42, .37, .28)), 'etole primas': mat('eq', (.16, .025, .02)),  'linge': mat('l', (.5, .48, .43)), 'etoffe': mat('e', (.10, .085, .08)), 'bure': mat('b', (.085, .075, .075)), 'capuche': mat('v', (.05, .05, .055))}
d = open(f'{D}/{NOM}.vmsh', 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0]); X = {}
for o in json.loads(d[4:4+n])['objets']:
    p = 4+n+o['debut']; s, t = o['sommets'], o['triangles']; v = np.frombuffer(d, '<f4', s*3, p).reshape(-1, 3)[:, [0, 2, 1]]; uv = np.frombuffer(d, '<f4', s*2, p+s*24).reshape(-1, 2); i = np.frombuffer(d, '<i4', t*3, p+s*44).reshape(-1, 3)[:, [0, 2, 1]]
    me = bpy.data.meshes.new(o['nom']); me.from_pydata(v.tolist(), [], i.tolist()); u = me.uv_layers.new(); u.data.foreach_set('uv', uv[i.ravel()].ravel()); me.polygons.foreach_set('use_smooth', [True]*len(i)); ob = bpy.data.objects.new(o['nom'], me); S.collection.objects.link(ob); me.materials.append(M.get(o['matiere']) or M.setdefault(o['matiere'], peau(o['matiere'][6:]))); X.setdefault(o['nom'], []).append(ob)
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(mat('sol', (.2, .19, .18)))
l = bpy.data.lights.new('l', 'SUN'); l.energy = 3.4; l.angle = .1; lo = bpy.data.objects.new('l', l); lo.rotation_euler = (.8, .5, .6); S.collection.objects.link(lo)
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .45, .48, 1)
S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 12; S.render.resolution_x, S.render.resolution_y = 480, 560; S.view_settings.view_transform = 'AgX'; S.render.threads_mode = 'FIXED'; S.render.threads = 2
c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); S.collection.objects.link(o); S.camera = o; k = 0
for nom in (OBJET, 'Levee'+OBJET):
    for m, L in X.items(): [setattr(x, 'hide_render', m != nom) for x in L]
    for C, P, F in (((0, -.15, .62), (.0, -2.6, 1.35), 55), ((0, -.15, .62), (2.1, -1.5, 1.2), 55), ((0, -.12, 1.12), (.1, -1.35, 1.42), 70), ((0, -.1, .7), (-1.6, 2., 1.5), 50)):
        o.location = P; c.lens = F; o.rotation_euler = (Vector(C)-Vector(P)).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f'{OUT}_{k}.png'; bpy.ops.render.render(write_still=True); k += 1
