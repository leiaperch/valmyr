"""Laisse tomber la bache preparee par bache.tomber. blender -b --factory-startup -P bache_sim.py -- entree.npz sortie.npz [images]"""
import sys
import bpy
import numpy as np
a = sys.argv[sys.argv.index('--')+1:]; D = np.load(a[0]); N = int(a[2]) if len(a) > 2 else 90
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.frame_end = N


def grille(nom, P):
    n, m = P.shape[:2]; I = np.arange(n*m).reshape(n, m); me = bpy.data.meshes.new(nom); me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4).tolist()); o = bpy.data.objects.new(nom, me); S.collection.objects.link(o); return o


def heurte(o, ep=.006): c = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = ep; o.collision.cloth_friction = 25


heurte(grille('Sol', D['sol'])); t = np.linspace(0, 2*np.pi, 15); c = D['perche']; heurte(grille('Perche', c[:, None]+.042*np.stack([0*t, np.cos(t), np.sin(t)], -1)[None]))
o = grille('Bache', D['P']); P = D['P']; w = D['w'].ravel(); mou = np.broadcast_to(D['mou'], P.shape[:2]).ravel()
g = o.vertex_groups.new(name='tenu'); g.add(np.flatnonzero(w > 0).tolist(), 1., 'REPLACE'); m = o.vertex_groups.new(name='mou'); m.add(np.flatnonzero(mou > 0).tolist(), 1., 'REPLACE')
k = o.modifiers.new('t', 'CLOTH'); s = k.settings; s.quality = 9; s.mass = .5; s.tension_stiffness = s.compression_stiffness = 45; s.shear_stiffness = 14; s.bending_stiffness = .35; s.air_damping = 1.5; s.tension_damping = s.compression_damping = 12
s.vertex_group_mass = 'tenu'; s.pin_stiffness = 1; s.shrink_min = -.008; s.shrink_max = -.045; s.vertex_group_shrink = 'mou'; k.collision_settings.distance_min = .006; k.collision_settings.collision_quality = 3; k.point_cache.frame_end = N
f = bpy.data.objects.new('vent', None); S.collection.objects.link(f); f.location = (0, -4, 1.5); f.rotation_euler = (-1.3, 0, 0)
with bpy.context.temp_override(object=f, active_object=f, selected_objects=[f]): bpy.ops.object.forcefield_toggle()
f.field.type = 'WIND'; f.field.strength = 60; f.field.noise = 3; f.field.keyframe_insert('strength', frame=1); f.field.strength = 0; f.field.keyframe_insert('strength', frame=int(N*.55))
for i in range(1, N+1): S.frame_set(i)
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); Q = np.empty(len(w)*3); e.data.vertices.foreach_get('co', Q); Q = Q.reshape(P.shape); np.savez(a[1], P=Q, na=D['na'], lest=D['lest'])
r = lambda q: np.linalg.norm(np.diff(q, axis=0), axis=-1); print('BACHE', Q.shape, 'ourlet', Q[:, 0, 2].min().round(2), 'auvent', Q[:, :int(D['na']), 2].min().round(2), 'etirement', (r(Q)/r(P)).max().round(3), 'arriere y', Q[:, -1, 1].min().round(2), Q[:, -1, 1].max().round(2), 'nan', np.isnan(Q).any())
