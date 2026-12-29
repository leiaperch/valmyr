"""corps_ossarium.py <corps.npz> <sortie.vmsh> : range le corps de Vorhuna comme un morceau de decor, par tranches.
uv : chair a vif et braise. Couleur : ciel, os (1) ou plaie (0) autour de .5, lueur."""
import json, sys, numpy as np
D = np.load(sys.argv[1]); v, t, c, uv, m = D['v'], D['t'], np.clip(D['c'], 0, 1), D['uv'], D['m']; ao = D['ao']
N = np.zeros_like(v); f = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); [np.add.at(N, t[:, k], f) for k in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
S = [('Vorhuna_tete', -999, -112), ('Vorhuna_epaules', -112, -72), ('Vorhuna_poitrine', -72, -34), ('Vorhuna_flanc', -34, 4), ('Vorhuna_carriere', 4, 50), ('Vorhuna_hanches', 50, 999)]; x = v[t].mean(1)[:, 0]
tete, corps, pos = [], [], 0
for nom, a, b in S:
    for q, mat in ((0, 'dieu'), (1, 'linceul demon')):
        g = t[(x >= a) & (x < b) & (m == q)]
        if not len(g): continue
        u, r = np.unique(g, return_inverse=True); r = r.reshape(-1, 3)[:, [0, 2, 1]]; k = c[u]
        U = k[:, :2] if q == 0 else uv[u]; C = np.stack([ao[u], np.clip(.5+.5*k[:, 2]-.5*k[:, 3], 0, 1) if q == 0 else np.full(len(u), .5), np.zeros(len(u))], 1)
        B = [z.astype('<f4').tobytes() for z in (v[u][:, [0, 2, 1]], N[u][:, [0, 2, 1]], U, C)]+[r.astype('<i4').tobytes()]
        tete.append(dict(nom=nom+('' if q == 0 else '_etoffe'), matiere=mat, sommets=len(u), triangles=len(r), debut=pos)); corps += B; pos += sum(map(len, B)); print(tete[-1]['nom'], len(r))
h = json.dumps(dict(objets=tete)).encode(); open(sys.argv[2], 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps))
