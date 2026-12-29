"""assemble_suies.py <dossier> <sortie.vmsh> : reunit les parties des Suies ; une piece par maison et par matiere pour limiter les appels de dessin."""
import json, re, sys, numpy as np
import lire
FAMILLE = {'fond': 'pierre', 'cheminee': 'pierre', 'seuils': 'pierre', 'dessous': 'bois', 'solives': 'bois', 'voliges': 'comble', 'chevrons': 'comble', 'planches': 'volets'}
MAISON = re.compile(r'([A-Z][a-z]?\d+|Pe|Pn|Hosp)_(\w+)$'); G = {}
for p in ('sols', 'ruelle', 'place', 'fonderie', 'rue_o', 'rue_e', 'parvis'):
    for nom, mat, v, n, uv, c, t in lire.charge(f'{sys.argv[1]}/s_{p}.vmsh'):
        m = MAISON.match(nom)
        if m: nom = f'{m[1]}_{FAMILLE.get(m[2], m[2])}'+('_brule' if mat == 'bois brule' else '')
        if m and m[2] in ('fer', 'craie'): nom = f'{p.capitalize()}_{m[2]}'
        if any(k[0] == nom and k[1] != mat for k in G): nom += '_'+mat.split()[-1]
        G.setdefault((nom, mat), []).append((v, n, uv, c, t))
tete, corps, pos = [], [], 0
for (nom, mat), L in G.items():
    b = np.cumsum([0]+[len(x[0]) for x in L]); A = [np.concatenate([x[k] for x in L]).astype('<f4') for k in range(4)]+[np.concatenate([x[4]+b[i] for i, x in enumerate(L)]).astype('<i4')]
    tete.append(dict(nom=nom, matiere=mat, sommets=int(b[-1]), triangles=len(A[4]), debut=pos)); D = [a.tobytes() for a in A]; corps += D; pos += sum(map(len, D))
assert len({o['nom'] for o in tete}) == len(tete)
h = json.dumps(dict(objets=tete)).encode(); open(sys.argv[2], 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps)); print('ASSEMBLE', len(tete), 'objets', sum(o['triangles'] for o in tete), 'triangles', sum(o['sommets'] for o in tete), 'sommets')
