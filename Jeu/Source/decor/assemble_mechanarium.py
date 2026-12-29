"""assemble_mechanarium.py <dossier> : reunit les parties en mechanarium.vmsh (a cuire) et mechanarium_feu.vmsh (flammes), et range les chanteurs morts a leur place."""
import json, os, re, sys, numpy as np
import lire
D = sys.argv[1]; G, FEU = {}, {}; R = json.load(open(f'{D}/reperes.json')); RATES = {12}   # main passee sous la robe


def ajoute(nom, mat, *g):
    d = FEU if mat == 'brasier' else G
    if any(k[0] == nom and k[1] != mat for k in d): nom += '_'+mat.split()[-1]
    d.setdefault((nom, mat), []).append(g)


def adoucit(v, n, uv, c, t, tours):
    """Normales fondues entre sommets voisins, bords de tissu compris : efface les facettes d'un maillage leger."""
    t = np.asarray(t).reshape(-1, 3); _, i = np.unique(np.round(v, 4), axis=0, return_inverse=True); i = i.ravel(); T = i[t]; f = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); N = np.zeros((i.max()+1, 3))
    for k in range(3): np.add.at(N, T[:, k], f)
    for _ in range(tours):
        N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-9; M = N*1.5
        for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(M, T[:, a], N[T[:, b]]*.5); np.add.at(M, T[:, b], N[T[:, a]]*.5)
        N = M
    N /= np.linalg.norm(N, axis=1, keepdims=True)+1e-9; w = N[i]; w[(w*n).sum(1) < 0] *= -1; return v, w.astype(np.float32), uv, c, t


for f in ['m_'+p for p in ('nef', 'croisee', 'choeur', 'feu', 'rangs', 'salles', 'coeur')]+['s_ignis', 's_serapha']:
    if os.path.exists(f'{D}/{f}.vmsh'):
        for nom, mat, *g in lire.charge(f'{D}/{f}.vmsh'): ajoute(nom, mat, *g)
    else: print('MANQUE', f)
if os.path.exists(f'{D}/chanteurs.vmsh'):
    # Chaque personnage est fait a l'origine, tourne vers le nord ; ici il regarde l'allee, de part et d'autre.
    C = {}
    for nom, mat, *g in lire.charge(f'{D}/chanteurs.vmsh'):
        if nom.endswith(('robe', 'chair')): g = adoucit(*g, 3 if nom.endswith('robe') else 2)
        C.setdefault(int(re.search(r'_(\d+)_', nom)[1]), []).append((nom.rsplit('_', 1)[1], mat, g))
    M = json.load(open(f'{D}/chanteurs.json')) if os.path.exists(f'{D}/chanteurs.json') else {}
    paires = [tuple(p) for p in M.get('paires', [])]; enfants = set(M.get('enfants', [])); seuls = [k for k in C if k not in enfants and k not in RATES and not any(k in p for p in paires)]; g_ = np.random.default_rng(77); dernier = []

    def pose(k, x, y, z, sg, lacet):
        d = np.array([-sg*np.cos(lacet), np.sin(lacet)]); r = np.array([d[1], -d[0]])
        for q, mat, (v, n, uv, c, t) in C[k]:
            tourne = lambda w: np.stack([w[:, 0]*r[0]+w[:, 2]*d[0], w[:, 1], w[:, 0]*r[1]+w[:, 2]*d[1]], 1)
            ajoute(f'Chanteurs{"OE"[sg > 0]}{int((y-14)//11)}_{q}', mat, tourne(v)+np.array([x, z, y]), tourne(n), uv, c, t)

    for x, y, z, sg in R['chanteurs']:
        if paires and g_.random() < .13:
            a, b = paires[g_.integers(len(paires))]; s = sg*.31; pose(a, x, y-s, z, sg, 0.); pose(b, x, y+s, z, sg, 0.); continue
        lot = [k for k in (list(enfants) if abs(x) < 4 and g_.random() < .22 else seuls) if k not in dernier[-5:]] or seuls
        k = lot[g_.integers(len(lot))]; dernier.append(k); pose(k, x, y, z, sg, g_.normal(0, .05))
else: print('MANQUE chanteurs')
for d, f in ((G, 'mechanarium'), (FEU, 'mechanarium_feu')):
    tete, corps, pos = [], [], 0
    for (nom, mat), L in d.items():
        b = np.cumsum([0]+[len(x[0]) for x in L]); A = [np.concatenate([x[k] for x in L]).astype('<f4') for k in range(4)]+[np.concatenate([np.asarray(x[4]).reshape(-1, 3)+b[i] for i, x in enumerate(L)]).astype('<i4')]
        tete.append(dict(nom=nom, matiere=mat, sommets=int(b[-1]), triangles=len(A[4]), debut=pos)); B = [a.tobytes() for a in A]; corps += B; pos += sum(map(len, B))
    h = json.dumps(dict(objets=tete)).encode(); open(f'{D}/{f}.vmsh', 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps)); print('ASSEMBLE', f, len(tete), 'objets', sum(o['triangles'] for o in tete), 'triangles')
