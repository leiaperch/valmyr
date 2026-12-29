"""controle_sol.py <vmsh> x,z,depuis ... : ce qu'un rayon tombant de « depuis » rencontre (reperes Unity), avec le sens des faces."""
import sys, lire, numpy as np
O = lire.charge(sys.argv[1])
for a in sys.argv[2:]:
    x, z, y0 = map(float, a.split(',')); S = []
    for o in O:
        P, T = o[2], np.asarray(o[6]).reshape(-1, 3); A, B, C = (P[T[:, k]][:, [0, 2]]-(x, z) for k in range(3)); c = lambda p, q: p[:, 0]*q[:, 1]-p[:, 1]*q[:, 0]
        u, v, w = c(B, C), c(C, A), c(A, B); s = u+v+w; m = (abs(s) > 1e-9) & (((u >= 0) & (v >= 0) & (w >= 0)) | ((u <= 0) & (v <= 0) & (w <= 0)))
        for i in np.where(m)[0]:
            y = (u[i]*P[T[i, 0], 1]+v[i]*P[T[i, 1], 1]+w[i]*P[T[i, 2], 1])/s[i]; n = np.cross(P[T[i, 1]]-P[T[i, 0]], P[T[i, 2]]-P[T[i, 0]])
            if y < y0: S.append((y, o[0], 'dessus' if n[1] > 0 else 'dessous'))
    print(a, [(round(float(y), 2), n, s) for y, n, s in sorted(S, reverse=True)[:5]])
