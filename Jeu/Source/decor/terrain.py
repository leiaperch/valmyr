"""Relief de la vallee et axe de la route. Partage par tous les generateurs."""
import numpy as np
from forme import fbm, lisse

SUD, NORD, DEMI = -118., 170., 96.
SOCLE = (16.3, 0.)
SEUIL = .12


def axe(y):
    """Abscisse de la route : elle serpente au sud, file droit devant l'auberge, puis tourne avant l'horizon."""
    y = np.asarray(y, float)
    return 7*np.sin((y+14)/24)*lisse(-16, -44, y)+9*(1-np.cos((y-30)/38))*.5*lisse(30, 60, y)


def pente(y): return .018*np.asarray(y, float)-1.5*lisse(40, 150, np.asarray(y, float))


def hauteur(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); p = np.stack([x, y, 0*x], -1); d = x-axe(y); a = np.abs(d)
    route = .05*np.cos(np.clip(d/2.7, -1, 1)*np.pi/2)-.075*np.exp(-((a-.82)/.2)**2)*(1+.5*fbm(p, .35, 2, 3))+.018*fbm(p, 1.7, 3, 4)
    fosse = -.36*np.exp(-((a-3.7)/.55)**2)
    talus = .95*lisse(4.2, 8.5, a)*(1+.5*fbm(p, .12, 3, 8))+.16*lisse(3, 6, a)*fbm(p, .55, 4, 5)
    colline = lisse(24, 88, a)*(15+7*fbm(p, .025, 3, 11))*(1-.55*lisse(30, 160, y))
    h = route+(fosse+talus)*lisse(2.5, 4., a)+colline
    cour = lisse(1., 0., np.maximum(np.maximum((3.2-x)/3., (x-26.5)/6), np.maximum((-17-y)/6, (y-7.5)/5)))
    plat = .035*fbm(p, .8, 3, 21)-.02
    return pente(y)*(1-cour)+cour*pente(0)+h*(1-cour)+cour*plat


def melange(x, y):
    """Vert : route foulee. Bleu : boue et ornieres."""
    p = np.stack([x, y, 0*x], -1); a = np.abs(x-axe(y))+fbm(p, .7, 3, 31)*.8
    cour = np.exp(-(((x-6.5)/6)**2+((y+6)/8)**2)**2)*.8
    v = np.clip(lisse(3.3, 2., a)+cour*(.6+.6*fbm(p, .5, 3, 33)), 0, 1)
    b = np.clip(np.exp(-((np.abs(x-axe(y))-.82)/.3)**2)*.9+lisse(.12, .5, fbm(p, .3, 3, 35))*.6+np.exp(-((a-3.7)/.6)**2)*.6, 0, 1)
    return v, b
