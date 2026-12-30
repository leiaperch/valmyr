"""Pieces de Cinder Reach (lecture seule) vers un .npz : coins de triangles et uv, un niveau de detail par piece.
blender -b --factory-startup -P importer_cinder.py -- sortie.npz"""
import os, sys
import bpy
import numpy as np
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cinder/')
COLOSSE = ['Helm', 'Gorget', 'Pauldron', 'Rerebrace', 'Arm', 'Forearm', 'Fist', 'Belt', 'Mail', 'Leg', 'LegRight']
OBJETS = {'StallMerchant': 1, 'PropStallEmpty': 1, 'PropBarrels': 1, 'PropBrazier': 1, 'PropBanner': 1, 'PropKnight': 1}
R = {}
for f, n, niveau in [('Landmarks/ColossusParts/Colossus'+n, n, 1) for n in COLOSSE]+[('Props/'+n, n, k) for n, k in OBJETS.items()]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=C+f+'.fbx')
    M = [o for o in bpy.data.objects if o.type == 'MESH' and 'COL' not in o.name]; G = [o for o in M if f'LOD{niveau}' in o.name] or [o for o in M if 'LOD0' in o.name] or M
    for o in G:
        me = o.data; me.calc_loop_triangles(); W = np.array(o.matrix_world); P = np.array([v.co[:] for v in me.vertices])@W[:3, :3].T+W[:3, 3]; U = np.array([u.uv[:] for u in me.uv_layers[0].data])
        T = np.array([t.vertices[:] for t in me.loop_triangles]); K = np.array([t.loops[:] for t in me.loop_triangles]); m = np.array([t.material_index for t in me.loop_triangles])
        for i in np.unique(m):
            nom = me.materials[i].name if me.materials else n; c = n if len(np.unique(m)) < 2 else n+'_'+nom.split('_')[-1]
            c = c if c not in R else c+'_'+o.name; R[c] = np.concatenate([P[T[m == i]], U[K[m == i]]], -1).astype('f4'); q = R[c][..., :3].reshape(-1, 3); print('PIECE', c, o.name, nom, len(R[c]), q.min(0).round(1), q.max(0).round(1))
np.savez_compressed(sys.argv[-1], **R)
