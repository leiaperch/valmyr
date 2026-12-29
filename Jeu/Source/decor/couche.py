"""Le Primas porte dehors : corps couvert d'un drap, son etole posee dessus. Usage : python couche.py sortie/morts/couche.vmsh"""
import sys
import numpy as np
import faubourgs
from forme import Lot, fbm, lisse

faubourgs.hauteur = lambda x, y: 0*x
L = Lot(); faubourgs.linceul(L, 0., 0., 0., 7); drap = L.o.pop(('Linceuls', 'linge')); L.o[('Couche', 'linge')] = drap
P = drap.q[0].reshape(-1, 3)                                     # l'etole suit le relief du drap
from scipy.interpolate import griddata
s = np.linspace(-1, 1, 60); t = np.linspace(-1, 1, 9); G, T = np.meshgrid(s, t, indexing='ij')
for cote in (-1, 1):
    # du col aux genoux, les deux pans cote a cote, un peu de travers
    x = -.42+.62*(G+1)/2; y = cote*(.055+.035*(G+1)/2)+.045*T+.012*np.sin(G*5+cote); z = griddata(P[:, :2], P[:, 2], (x, y), 'linear'); q = np.stack([x, y, z+.010+.004*fbm(np.stack([x, y, 0*x], -1), 14., 2, 3)], -1)
    L('Couche', 'etole primas').grille(q, np.stack([x, y], -1)/.5)
L.ecrit(sys.argv[1], 60)
