"""Statues debout des tombeaux Umbrava, tirees des memes corps drapes que les morts.
blender -b --factory-startup -P statues.py -- dossier_art dossier_sortie statues"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import morts
from morts import AV, Corps, VARIANTES, fige, habille, unit, buste
from forme import Lot


def debout(C, k, geste):
    R = {}; buste(R, .10, 0, 0, .34, 0, 0); bas = C.H['Hips']+[0, .01, -.01]; P = C.pose(R, bas)
    for c, s in (('Left', 1), ('Right', -1)):
        a = C.H[c+'Foot'].copy(); a[0] = s*.085; C.jambe(R, c, P[c+'UpLeg'][:3, 3], a, 0, unit(AV+[s*.1, 0, 0]))
        if geste == 'prie': C.bras(R, c, [s*.30, -.32, -.9], [-s*.52, -.62, .58])
        elif geste == 'garde': C.bras(R, c, [s*.26, -.34, -.9], [-s*.50, -.72, -.34])
        else: C.bras(R, c, [s*.24, -.16, -.95], [-s*.80, -.55, .22+.14*s])
    return C.pose(R, bas)


lot = Lot()
for nom, k, geste in (('Prie', 1, 'prie'), ('Garde', 0, 'garde'), ('Croise', 3, 'croise')):
    V = VARIANTES[k]; VARIANTES[k] = (V[0], V[1], 1, .10, 1.12, 0, *V[6:]); C = Corps(V[1], (6500,)); P = debout(C, k, geste)
    L = habille(C, k, [P], [c+m for c in ('Left', 'Right') for m in ('ForeArm', 'Hand')]); fige(C, L, P, lot, nom, k)
# une seule matiere par statue, allegee : six mille triangles suffisent a deux metres
import bpy
sortie = Lot()
for nom in ('Prie', 'Garde', 'Croise'):
    Q = [(np.concatenate(p.q), np.concatenate(p.uv)) for (n, _), p in lot.o.items() if n == nom]; q = np.concatenate([a for a, _ in Q]); uv = np.concatenate([b for _, b in Q]).reshape(-1, 2)
    v = q.reshape(-1, 3); cle, prem, inv = np.unique(np.round(v*4000).astype(np.int64), axis=0, return_index=True, return_inverse=True); inv = inv.ravel().reshape(-1, 4); vues, F, B = set(), [], []
    for i, f in enumerate(inv):
        g = list(dict.fromkeys(f.tolist())); c = tuple(sorted(g))
        if len(g) < 3 or c in vues: continue
        vues.add(c); F.append(g); B += [i*4+f.tolist().index(x) for x in g]
    me = bpy.data.meshes.new(nom); me.from_pydata(v[prem].tolist(), [], F); me.uv_layers.new(name='u'); me.uv_layers[0].data.foreach_set('uv', uv[B].ravel()); o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o)
    me.calc_loop_triangles(); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = 4200/len(me.loop_triangles); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    P = np.array([x.co[:] for x in e.vertices]); U = np.array([x.uv[:] for x in e.uv_layers[0].data]); T = [t for t in e.loop_triangles]; q = P[np.array([[*t.vertices, t.vertices[2]] for t in T])]; u = U[np.array([[*t.loops, t.loops[2]] for t in T])]
    sortie(nom, 'pierre claire').quads(q, u*.8); sortie(nom, 'pierre claire').quads(q[:, [2, 1, 0, 0]], u[:, [2, 1, 0, 0]]*.8); print('MORT', nom, len(q))
sortie.ecrit(morts.SORTIE+'/statues.vmsh', 60)
