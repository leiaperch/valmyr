"""Ombre lointaine du soleil : pour chaque rayon, hauteur du dernier obstacle. Usage : python ombres.py decor.vmsh sortie.bytes hauteur,azimut [decor en plus...] ; CADRE=x0,y0 deplace la carte"""
import os, struct, sys
import numpy as np
import lire

SANS = ('brasier', 'braise', 'fumee', 'colonne', 'nappe')   # flammes et fumees : sans ombre
PAS, NX, NY, VIDE = .2, 1100, 1100, -100.; X0, Y0 = map(float, os.environ.get('CADRE', '-110,-150').split(','))   # coin sud-ouest de la carte


def carte(objets, el, az):
    el, az = np.radians([el, az]); k = np.array([np.sin(az), np.cos(az)])/np.tan(el); M = np.full((NY, NX), VIDE, np.float32)
    for o in objets:
        if o[0].startswith(('Herbe', 'Ble', 'Loin')) or o[1] in SANS: continue
        P = np.asarray(o[2], float); q = np.stack([(P[:, 0]-k[0]*P[:, 1]-X0)/PAS, (P[:, 2]-k[1]*P[:, 1]-Y0)/PAS, P[:, 1]], -1)[np.asarray(o[6]).reshape(-1, 3)]
        b, h = q[:, :, :2].min(1), q[:, :, :2].max(1); q = q[(h[:, 0] > -1) & (h[:, 1] > -1) & (b[:, 0] < NX) & (b[:, 1] < NY)]
        if not len(q): continue
        cote = np.maximum(np.linalg.norm(q[:, 1, :2]-q[:, 0, :2], axis=1), np.linalg.norm(q[:, 2, :2]-q[:, 0, :2], axis=1)); n = np.clip(1.25**np.ceil(np.log(np.maximum(cote*1.15, 1))/np.log(1.25)), 1, 512).round().astype(int)
        for m in np.unique(n):
            i, j = np.meshgrid(np.arange(m+1), np.arange(m+1)); g = i+j <= m; u, v = i[g]/m, j[g]/m; T = q[n == m]
            for a in range(0, len(T), max(1, 2000000//len(u))):
                t = T[a:a+max(1, 2000000//len(u))]; p = (t[:, None, 0]*(1-u-v)[None, :, None]+t[:, None, 1]*u[None, :, None]+t[:, None, 2]*v[None, :, None]).reshape(-1, 3)
                x, y = np.round(p[:, 0]).astype(int), np.round(p[:, 1]).astype(int); d = (x >= 0) & (y >= 0) & (x < NX) & (y < NY); np.maximum.at(M, (y[d], x[d]), p[d, 2])
    return M


if __name__ == '__main__':
    el, az = map(float, sys.argv[3].split(',')); M = carte([o for f in sys.argv[1:2]+sys.argv[4:] for o in lire.charge(f)], el, az)
    with open(sys.argv[2], 'wb') as f: f.write(struct.pack('<ii3f', NX, NY, X0, Y0, PAS)); f.write(M.astype('<f2').tobytes())
    print('ombre', M.shape, 'couverte', round(float((M > VIDE).mean()), 2), 'max', M.max().round(1))
