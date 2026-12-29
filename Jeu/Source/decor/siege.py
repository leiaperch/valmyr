"""Billot de forge servant de siege, use au centre. python siege.py sortie.vmsh"""
import sys, numpy as np
from forme import Lot, bruit
L = Lot(); H = .44; T = (.6, .6, .6)
def ecorce(P):
    a = np.arctan2(P[..., 1], P[..., 0]); r = np.hypot(P[..., 0], P[..., 1]); k = np.clip((r-.17)/.06, 0, 1)
    d = 1 + k*(.05*np.cos(3*a+.7) + .025*np.cos(7*a+2) + .035*bruit(np.stack([np.cos(a)*3, np.sin(a)*3, P[..., 2]*4], -1), 2.2, 5))
    Q = P.copy(); Q[..., 0] *= d; Q[..., 1] *= d; Q[..., 2] += .012*np.sin(a*1+.4)*(P[..., 2] > .3)*r/.2; return Q
L('Billot', 'ecorce').tourne((0, 0, 0), [(.275, -.03), (.265, .02), (.24, .09), (.23, .2), (.232, .32), (.236, H-.035), (.226, H-.008)], 40, tuile=.5, bosse=ecorce, teinte=T)
L('Billot_dessus', 'bois').tourne((0, 0, 0), [(.226, H-.008), (.21, H), (.15, H-.006), (.08, H-.014), (.001, H-.017)], 40, tuile=.5, bosse=ecorce, teinte=T)
L.ecrit(sys.argv[1])
