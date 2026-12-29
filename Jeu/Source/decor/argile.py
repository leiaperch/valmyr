"""Planche d'argile : blender -b -P argile.py -- a.npz[,b.npz] dossier vue=x,y,z>cx,cy,cz@focale ..."""
import bpy, os, sys
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
for f in a[0].split(','):
    d = np.load(f); v, q = d['v'], d['q']; me = bpy.data.meshes.new('m'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype('f4').ravel())
    me.loops.add(len(q)*4); me.loops.foreach_set('vertex_index', q.ravel().astype('i4')); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(len(q), dtype='i4')*4); me.update(calc_edges=True); me.shade_smooth()
    if 'c' in d:
        at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[d['c'], np.ones(len(v))].astype('f4').ravel())
    S.collection.objects.link(bpy.data.objects.new('m', me))
c = bpy.data.cameras.new('c'); c.clip_end = 2000; o = bpy.data.objects.new('c', c); S.collection.objects.link(o); S.camera = o
S.render.engine = 'BLENDER_WORKBENCH'; s = S.display.shading; s.light = 'STUDIO'; s.show_cavity = True; s.cavity_type = 'BOTH'; s.show_shadows = True; s.color_type = 'VERTEX' if len(a) > 2 and 'c' in np.load(a[0].split(',')[0]) else 'SINGLE'; s.single_color = (.5, .47, .43)
S.render.resolution_x, S.render.resolution_y = 800, 600; S.view_settings.view_transform = 'Standard'
for w in a[2:]:
    n, r = w.split('='); r, foc = r.split('@'); p, t = (Vector(map(float, x.split(','))) for x in r.split('>')); c.lens = float(foc); o.location = p; o.rotation_euler = (t-p).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = os.path.abspath(f'{a[1]}/{n}.png'); bpy.ops.render.render(write_still=True)
