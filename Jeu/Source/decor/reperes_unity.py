"""Reperes du Pic (x est, y nord, z haut) vers le format lu par JsonUtility (x est, y haut, z nord). python reperes_unity.py dossier sortie.json"""
import json, sys
import numpy as np
D, S = sys.argv[1:3]; R = json.load(open(D+'/reperes.json'))
def v(p): return dict(x=round(p[0], 4), y=round(p[2], 4), z=round(p[1], 4))
def r(k, o):
    if k in ('lucernes', 'noyes'): return [dict(pied=v(q[:3]), angle=q[3]) for q in o]
    if k == 'bornes': return [dict(pied=v([q['x'], q['y'], q['z']]), angle=q['angle'], cote=q['cote'], **{a: v(q[a]) for a in ('planche', 'normale', 'haut')}) for q in o]
    if isinstance(o, dict): return {a: r(a, b) for a, b in o.items()}
    if isinstance(o, list) and o and isinstance(o[0], (int, float)): return v(o) if len(o) == 3 else [float(x) for x in o]
    if isinstance(o, list): return [r(k, b) for b in o]
    return o
import os
if os.path.exists(D+'/dieu.npz'):
    C = np.load(D+'/dieu.npz')['v']; m = np.hypot(C[:, 0]-7, C[:, 1]+2.1) < .35
    R['paume'] = [7., -2.1, float(np.median(C[m][:, 2][C[m][:, 2] > C[m][:, 2].max()-.4]))]
if os.path.basename(D) == 'faubourgs': R['lampe'] = [-3.85, -12.8, 2.35]   # pendue au moyeu de la grande roue
json.dump(r('', R), open(S, 'w', encoding='utf-8'), indent=1); print(sorted(R))
