"""Compose les mains : tenir la feuille (repere camera : x droite, y profondeur, z haut) et s'appuyer au sol au reveil (repere du joueur)."""
import json, sys
import numpy as np
from forme import Lot, bruit, fbm, lisse, rot
D = np.load('sortie/mains/mains.npz'); V = lambda *a: np.array(a, float); U = lambda v: v/np.linalg.norm(v)


def repere(y, z): y = U(y); x = U(np.cross(y, z)); return np.stack([x, y, np.cross(x, y)], 1)


def main(L, pose, R, T, droite, bague, graine, bras=None):
    """R, T : repere de la main dans la scene ; droite : miroir en x."""
    m = V(-1 if droite else 1, 1, 1); f = lambda p: (p*m)@R.T+T
    v, t, c = f(D[pose+'_v']), D[pose+'_t'], D[pose+'_c']; t = t[:, ::-1] if droite else t; t = t[(D[pose+'_v'][t].mean(1)@U(D[pose+'_fb'])) < .10]  # l'avant-bras s'arrete dans la manche
    q = t[:, [0, 1, 2, 2]]; L('Droite' if droite else 'Gauche', 'main').quads(v[q], np.zeros((len(q), 4, 2)), c[q], 1.)
    if bague:
        o, d = D['bague_o'], D['bague_d']; x = U(np.cross(d, V(0, 0, 1))); z = np.cross(x, d); a = np.linspace(0, 2*np.pi, 40, endpoint=False); b = np.linspace(0, 2*np.pi, 12, endpoint=False)
        r = .0101+.00011*np.sin(a*3+1)[:, None]+.0011*np.cos(b)[None]+.00012*bruit(np.stack(np.broadcast_arrays(np.cos(a)[:, None]*3, np.sin(a)[:, None]*3, b[None]), -1), 2., 4); h = .0023*np.sin(b)[None]*(1+.06*np.sin(a*2)[:, None])
        P = o+(np.cos(a)[:, None]*r)[..., None]*x+(np.sin(a)[:, None]*r)[..., None]*z+h[..., None]*d; k = np.full((*P.shape[:2], 3), .27)*(1+.25*np.cos(b)[None, :, None]); k[..., 2] *= 1.03; L('Alliance', 'etain').grille(f(P), None, k, True, True, envers=not droite)
    manche(L, f, D[pose+'_fb'], graine, droite, None if bras is None else (np.asarray(bras)@R)*m)


def manche(L, f, fb, s, miroir, bras=None):
    """Manche de laine : ourlet epais, plis en biais qui se tassent vers le poignet."""
    k_ = np.linspace(0, .5, 201); dir_ = U(fb)+(U(bras if bras is not None else fb)-U(fb))*lisse(.05, .24, k_)[:, None]; dir_ /= np.linalg.norm(dir_, axis=1)[:, None]; ecart = np.cumsum(dir_-U(fb), 0)*(k_[1]-k_[0])
    y = -U(fb); x = U(np.cross(y, V(0, 0, 1))); z = np.cross(x, y); n = 128; a = np.linspace(0, 2*np.pi, n, endpoint=False)[:, None]; e = np.r_[np.linspace(.016, .0, 7), np.linspace(.004, 1, 74)**1.05*.40][None]
    ca, sa = np.cos(a), np.sin(a); p3 = np.stack(np.broadcast_arrays(ca*.05, sa*.05, e), -1)
    r = .0365+.034*e+.008*lisse(0., .10, e); pl = np.zeros(np.broadcast(a, e).shape)
    for k, (w, ph, am, tw) in enumerate(((46., .3, .0042, 1.3), (71., 1.7, .0030, -1.7), (28., 2.6, .0050, .8))): pl = pl+am*(1-np.abs(np.sin(e*w+tw*np.sin(a+ph+s)+ph*2+s+1.5*bruit(p3, 14., 40+k+s))))**1.6*(.35+.65*np.exp(-e/.16))*(.55+.45*np.sin(a*2+ph+s))
    r = r+pl+.0014*bruit(p3, 90., 50+s)+.0012*bruit(p3, 34., 51+s); r = r+.0024*np.exp(-((e-.010)/.004)**2)-.0013*np.exp(-((e-.0165)/.0016)**2)
    bord = .0012*bruit(np.stack(np.broadcast_arrays(ca*4, sa*4, ca*0), -1), 3., 60+s)+.0022*np.sin(a*2+s); P = lambda r, e: (ca*r*1.06)[..., None]*x+(sa*r*.94-.0045*(1-lisse(0, .2, e)))[..., None]*z-(e+.018+bord)[..., None]*y
    ds, de = 7, e[:, 7:]; ext, inte = P(r[:, ds:], de), P(r[:, :ds]-.0042-.004*e[:, :ds]/.016, e[:, :ds]); Q = np.concatenate([inte, ext], 1); e_ = np.concatenate([e[:, :ds], de], 1)[0]; Q = Q+np.stack([np.interp(e_, k_, ecart[:, i]) for i in range(3)], -1)[None]; q3 = Q*1.
    t = (1+.35*bruit(q3, 26., 71)+.25*bruit(q3, 90., 72)); boue = lisse(.10, .0, np.r_[e[0, :ds], e[0, ds:]])[None]*.6+.35*lisse(.1, .5, bruit(q3, 17., 73)); boue = np.clip(boue, 0, .85)[..., None]
    creux = 1-.45*np.clip(1-np.concatenate([pl[:, :ds], pl[:, ds:]], 1)/.006, 0, 1); c = V(.098, .074, .056)*t[..., None]; c = (c*(1-boue)+V(.085, .062, .044)*boue)*creux[..., None]; c[:, :ds-1] *= .45
    L('Manche', 'manche').grille(f(Q), None, np.clip(c, .004, 1), True, False, envers=miroir)


def feuille(): return U(D['feuille_u']), U(D['feuille_n']), D['feuille_o']


# lecture : la feuille fait face, basculee ; la main droite la pince en bas a droite, la gauche la tient a plat en bas a gauche
L = Lot(); r = np.radians; basc = r(28); FH = V(0, np.sin(basc), np.cos(basc)); FN = V(0, -np.cos(basc), np.sin(basc)); FD = V(1, 0, 0); C = V(0, .36, 0); W, HT = .205, .1435  # largeur, hauteur de la feuille
u, n, o = feuille(); m = V(-1, 1, 1); u, n, o = u*m, n*m, o*m; A = np.stack([u, n, np.cross(u, n)], 1); tour = r(24); u2 = FH*np.cos(tour)-FD*np.sin(tour); B = np.stack([u2, FN, np.cross(u2, FN)], 1); R = B@A.T; T = C+FD*W*.43-FH*HT*.40+FN*.0006-R@o
main(L, 'pince', R, T, True, False, 3, V(.42, -.34, -.84))
tour = r(-27); y = FH*np.cos(tour)-FD*np.sin(tour); R = repere(y, FN); T = C-FD*W*.44-FH*(HT*.5+.112)+FN*.021; main(L, 'posee', R, T, False, True, 1, V(-.38, -.30, -.87))
L.ecrit('sortie/mains/mains_lecture.vmsh', 70.)
# reveil : les deux mains a plat dans la boue, devant les yeux
L = Lot(); Z = V(0, 0, 1)
for dr, x, y, a in ((False, -.125, .37, 14), (True, .15, .31, -12)):
    d = V(np.sin(r(a)), 1, 0); main(L, 'posee', repere(d, Z), V(x, y, .0215), dr, not dr, 5+dr, V((.45 if dr else -.45), -.88, .10))
L.ecrit('sortie/mains/mains_reveil.vmsh', 70.)
json.dump(dict(centre=C.tolist(), haut=FH.tolist(), normale=FN.tolist(), largeur=W, hauteur=HT), open('sortie/mains/mains.json', 'w'))
