"""Allege le Gisant et l'enregistre par coins de triangle : blender -b --factory-startup -P dormeur.py -- poses.vmsh sortie.npz"""
import bpy, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lire
src, dst = sys.argv[sys.argv.index('--')+1:]; R = {}
for nom, mat, v, n, uv, c, t in lire.charge(src):
    if nom != 'Gisant': continue
    v, t = np.array(v)[:, [0, 2, 1]], np.array(t)[:, [0, 2, 1]]
    uv = np.array(uv)
    if mat == 'etoffe':   # l'etoffe chiffonnee ne se decime pas : ses sommets sont regroupes par mailles de 3,2 cm
        _, g = np.unique(np.floor(v/.032).astype(int), axis=0, return_inverse=True); g = g.ravel(); n = np.bincount(g); c = np.stack([np.bincount(g, v[:, k])/n for k in range(3)], 1); q = g[t]; ok = (q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2]); q, b = q[ok], t[ok]
        r = np.argmin(q, 1)[:, None]; tr = np.take_along_axis(q, (np.arange(3)+r) % 3, 1); _, un = np.unique(tr, axis=0, return_index=True); R['etoffe_p'] = c[q[un]]; R['etoffe_u'] = uv[b[un]]; print('DORMEUR', mat, len(un)); continue
    me = bpy.data.meshes.new(mat); me.from_pydata(v.tolist(), [], t.tolist()); l = me.uv_layers.new(name='u'); l.data.foreach_set('uv', np.array(uv)[t.ravel()].ravel().astype('f4'))
    ob = bpy.data.objects.new(mat, me); bpy.context.scene.collection.objects.link(ob); w = ob.modifiers.new('w', 'WELD'); w.merge_threshold = .0004; d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = .4; d.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); T = np.array([x.vertices[:] for x in e.loop_triangles]); B = np.array([x.loops[:] for x in e.loop_triangles]); V = np.array([x.co[:] for x in e.vertices]); U = np.array([x.uv[:] for x in e.uv_layers[0].data])
    k = mat.replace(' ', '_'); P, W = V[T], U[B]
    R[k+'_p'] = P; R[k+'_u'] = W; print('DORMEUR', mat, len(P))
np.savez(dst, **R)
