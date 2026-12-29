"""Balluchons affaisses, a sections fines. Remplace auberge.ballot dans les lieux qui font auberge.ballot = ballots.ballot."""
import numpy as np
from forme import Piece, UP, fbm, lisse, rot

ANNEAUX, TOUR = 30, 44


def ballot(L, c, r=.24, s=0, mat='toile'):
    """Toile nouee pleine de linge : assise plate, flancs pousses par le contenu, plis qui convergent au col, coins du noeud retombants."""
    g = np.random.default_rng(700+s); f = g.uniform(0, 6.28, 6); e = g.uniform(.82, 1.12)
    z = [(0, 0.), (.55, 0.), (.86, .03), (1.04, .17), (1.08, .36), (1., .56), (.8, .74), (.52, .88), (.27, .97), (.15, 1.03), (.13, 1.08), (.2, 1.14)]
    k = np.linspace(0, len(z)-1, ANNEAUX); R = np.interp(k, range(len(z)), [a for a, _ in z]); Z = np.interp(k, range(len(z)), [b for _, b in z])
    for _ in range(2): R[1:-1] = (R[:-2]+2*R[1:-1]+R[2:])/4; Z[1:-1] = (Z[:-2]+2*Z[1:-1]+Z[2:])/4
    a = np.linspace(0, 2*np.pi, TOUR+1); T, A = np.meshgrid(Z, a, indexing='ij'); Q = np.repeat(R[:, None], TOUR+1, 1)
    col = lisse(.45, 1., T); d = np.stack([np.cos(A), np.sin(A), T], -1)
    plis = 1-np.abs(np.sin(5.5*A+f[0]+1.6*fbm(d+f[1], .8, 2, 3))); fin = 1-np.abs(np.sin(11*A+f[2]))
    Q = Q*(1+.13*fbm(d*1.3+f[3], 1., 2, 5)*lisse(1.05, .3, T)+col*(.3*plis+.14*fin-.2)+.05*lisse(.1, .4, T)*plis)
    X = Q*np.cos(A)*(1+.12*np.cos(f[4])); Y = Q*np.sin(A)*(1-.12*np.cos(f[4])); pen = g.uniform(-.22, .22, 2)*1.
    X = X+pen[0]*T**2; Y = Y+pen[1]*T**2; W = T*e-.05*lisse(.2, .8, T)*fbm(d*2+f[5], 1., 2, 7)
    M = rot(UP, g.uniform(0, 6)); p = L('Ballots', mat)
    p.plus(Piece().grille(np.stack([X, Y, W], -1)*r, np.stack([A*r, T*r*1.6], -1)/.6).pose(M, c))
    for j in range(4):                                   # les quatre coins de la toile, noues deux a deux
        b = f[4]+j*np.pi/2+g.uniform(-.35, .35); n = 9; t = np.linspace(0, 1, n); l = g.uniform(.22, .4); h = .16*np.sin(t*np.pi*.8)-.3*t**2.2
        ax = np.array([np.cos(b), np.sin(b)]); la = np.array([-ax[1], ax[0]]); v = np.linspace(-1, 1, 7); TT, V = np.meshgrid(t, v, indexing='ij'); w = (.07+.17*np.sin(np.clip(TT, 0, 1)*np.pi*.62))*(1-TT**4*.8)
        P = np.stack([pen[0]+ax[0]*(.06+l*TT)+la[0]*V*w, pen[1]+ax[1]*(.06+l*TT)+la[1]*V*w, 1.06*e+np.interp(TT, t, h)+.05*np.cos(V*4+j)*TT], -1)*r
        p.plus(Piece().grille(P, np.stack([V*w, TT*l], -1)*r/.6, envers=j % 2 == 0).pose(M, c))
