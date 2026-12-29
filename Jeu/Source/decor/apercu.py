"""Apercu Blender : blender -b --factory-startup -P apercu.py -- fichier.vmsh[,..] sortie.png x,y,z cx,cy,cz focale"""
import bpy, json, math, sys
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
COL = {'marais': (.03, .012, .01), 'eau cuve': (.12, .01, .01), 'anguille': (.05, .05, .04), 'couverture': (.2, .185, .16), 'couverture brune': (.13, .09, .065), 'couverture claire': (.27, .25, .21), 'jute': (.2, .15, .1), 'capuche': (.1, .08, .065), 'laine': (.42, .39, .33), 'lin': (.5, .48, .43), 'cuir': (.05, .04, .035), 'etoffe': (.12, .11, .1), 'corps EchoRodeur': (.3, .25, .22), 'pierre': (.2, .17, .14), 'dalle': (.26, .24, .2), 'pierre claire': (.32, .3, .27), 'bois': (.13, .09, .065), 'torchis': (.3, .25, .18), 'bardeau': (.09, .085, .085), 'fer': (.08, .05, .04), 'toile': (.35, .32, .27), 'toile brune': (.16, .11, .08), 'paille': (.4, .3, .13), 'cire': (.7, .62, .45), 'sol': (.14, .115, .09), 'herbe': (.2, .16, .09), 'roche': (.12, .11, .1), 'ecorce': (.05, .045, .04), 'terre cuite': (.35, .18, .1), 'laiton': (.5, .35, .12), 'papier': (.75, .68, .52)}
def charge(f):
    d = open(f, 'rb').read(); n = int(np.frombuffer(d, '<i4', 1)[0]); T = json.loads(d[4:4+n]); o0 = 4+n
    for o in T['objets']:
        p = o0+o['debut']; s, t = o['sommets'], o['triangles']; r = lambda c, ty='<f4': np.frombuffer(d, ty, c, p)
        v = r(s*3).reshape(-1, 3)[:, [0, 2, 1]]; p += s*12*2+s*8; c = r(s*3).reshape(-1, 3); p += s*12; i = r(t*3, '<i4').reshape(-1, 3)[:, [0, 2, 1]]
        me = bpy.data.meshes.new(o['nom']); me.from_pydata(v.tolist(), [], i.tolist()); ob = bpy.data.objects.new(o['nom'], me); S.collection.objects.link(ob)
        m = bpy.data.materials.get(o['matiere']) or bpy.data.materials.new(o['matiere']); m.diffuse_color = (*COL.get(o['matiere'], (.2, .2, .2)), 1); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs[0].default_value = m.diffuse_color; b.inputs['Roughness'].default_value = .12 if o['matiere'] in ('marais', 'eau cuve') else .85; m.use_backface_culling = True; me.materials.append(m)
        me.normals_split_custom_set_from_vertices(np.frombuffer(d, '<f4', s*3, o0+o['debut']+s*12).reshape(-1, 3)[:, [0, 2, 1]].tolist())
for f in a[0].split(','): charge(f)
P, C = (Vector(map(float, x.split(','))) for x in a[2:4]); c = bpy.data.cameras.new('c'); c.lens = float(a[4]); c.clip_end = 2000; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); o.location = P; o.rotation_euler = (C-P).to_track_quat('-Z', 'Y').to_euler(); S.camera = o
jour = len(a) > 5
l = bpy.data.lights.new('l', 'SUN'); l.energy = 3 if jour else 4; l.color = (1, 1, 1) if jour else (1, .42, .16); l.angle = .02; lo = bpy.data.objects.new('l', l); S.collection.objects.link(lo); lo.rotation_euler = (.8, .3, .6) if jour else (Vector((-.2, -1, -.15))).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.45, .47, .5, 1) if jour else (.035, .03, .04, 1)
S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 16; S.render.resolution_x, S.render.resolution_y = 1280, 720; S.view_settings.view_transform = 'AgX'; S.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
