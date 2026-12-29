"""releve_flanc.py : bord du flanc de Vorhuna a hauteur d'homme, hors carriere, depuis corps.npz vers contact.txt (lu par ossarium.py)."""
import numpy as np
v = np.load('sortie/corps_vorhuna/corps.npz')['v']; R = []
for x in np.arange(-190, 126, 2.):
    m = (abs(v[:, 0]-x) < 1.6) & (v[:, 2] < 2.4) & (v[:, 2] > -1)
    if m.any() and not 4 < x < 50: R.append((x, float(v[m, 1].min())))
R = np.array(R); k = np.convolve(np.pad(R[:, 1], 1, 'edge'), [.25, .5, .25], 'valid'); np.savetxt('sortie/corps_vorhuna/contact.txt', np.c_[R[:, 0], np.minimum(k, R[:, 1]+.25)], fmt='%.2f')
