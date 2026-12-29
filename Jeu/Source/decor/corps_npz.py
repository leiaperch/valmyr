"""Exporte sommets, uv et poids de la tete des trois corps. blender -b --factory-startup -P corps_npz.py -- dossier_art sortie"""
import sys, bpy, numpy as np
ART, SORTIE = sys.argv[sys.argv.index('--')+1:]
for f in ('EchoGuerrier', 'EchoMage', 'EchoRodeur'):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f"{ART}/Morts/Sources/{f}_Rig.fbx")
    a = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); m = next(o for o in bpy.data.objects if o.type == 'MESH'); a.animation_data_clear()
    for b in a.pose.bones: b.matrix_basis.identity()
    bpy.ops.object.select_all(action='SELECT'); bpy.context.view_layer.objects.active = a; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = m.data; me.calc_loop_triangles(); L = np.array([t.loops[:] for t in me.loop_triangles]); lv = np.array([l.vertex_index for l in me.loops]); uv = np.array([u.uv[:] for u in me.uv_layers.active.data])
    g = m.vertex_groups['mixamorig:Head'].index; w = np.array([max([x.weight for x in v.groups if x.group == g] or [0]) for v in me.vertices])
    mains = {v.index for v in m.vertex_groups if 'Hand' in v.name}; wm = np.array([sum(y.weight for y in v.groups if y.group in mains) for v in me.vertices])
    np.savez(f'{SORTIE}/{f}.npz', V=np.array([v.co[:] for v in me.vertices]), T=lv[L], U=uv[L], W=w, M=wm, tete=np.array(a.data.bones['mixamorig:Head'].head_local)); print('MORT', f, len(L), a.data.bones['mixamorig:Head'].head_local[:])
