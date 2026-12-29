"""Touffes de ble mur pour les champs du Levant : deux touffes d'un metre cote a cote, transparence dans l'alpha. Usage : python ble_image.py sortie.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw
K, H = 2, 1.12   # surechantillon, hauteur couverte en metres
W, T = 2048*K, 1024*K; g = np.random.default_rng(12); E = T/H
im = Image.new('RGBA', (W, T), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
def ton(c, k): return tuple(int(np.clip(v*k, 0, 255)) for v in c)+(255,)
def ruban(P, w, c):
    P = np.asarray(P); t = np.gradient(P, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]+1e-9; w = np.asarray(w)[:, None]*E/2
    for i in range(len(P)-1): d.polygon([tuple(q) for q in (P[i]-n[i]*w[i], P[i]+n[i]*w[i], P[i+1]+n[i+1]*w[i+1], P[i+1]-n[i+1]*w[i+1])], fill=c[i] if isinstance(c, list) else c)
for touffe in range(2):
    for couche in range(3):
        for k in range((22, 20, 16)[couche]):
            lum = (.5, .74, 1.)[couche]*g.uniform(.86, 1.12); paille = np.array((206, 164, 88))*g.uniform(.92, 1.06, 3); haut = g.uniform(.72, .9)-(.06*(2-couche)); x0 = g.uniform(.05, .95); lean = g.normal(0, .07); s = np.linspace(0, 1, 15)
            x = np.clip(x0+lean*s**1.8, .035, .965); P = np.stack([(touffe+x)*E*H, T-s*haut*E], 1); ruban(P, np.interp(s, (0, 1), (.0055, .0032)), [ton(paille, lum*(.36+.64*min(1, q*1.5))) for q in s])
            for _ in range(g.integers(1, 3)):                       # feuille seche, cassee vers le bas
                q = g.uniform(.25, .7); i = int(q*14); sg = g.choice([-1, 1]); l = g.uniform(.1, .22); u = np.linspace(0, 1, 9); F = P[i]+np.stack([sg*l*u*E*.75, -(l*.75*u-l*1.5*u**2)*E], 1); F[:, 0] = np.clip(F[:, 0], touffe*W/2+6, (touffe+1)*W/2-6); ruban(F, .009*np.sin(np.pi*np.clip(u*.9+.1, 0, 1))+.001, ton(paille*(.95, .93, .8), lum*g.uniform(.5, .85)))
            a = np.arctan2(P[-1][1]-P[-2][1], P[-1][0]-P[-2][0]); pen = g.choice([-1, 1])*g.uniform(.05, .9)*(1 if g.random() < .8 else 1.7); p = P[-1].copy(); n = g.integers(8, 12); L = g.uniform(.0078, .0092)*E
            for j in range(n):                                       # epi : grains en chevron et barbes
                aa = a+pen*(j/n)**1.3; v = np.array((np.cos(aa), np.sin(aa))); o = np.array((-v[1], v[0])); r = (1-.45*(j/n)**2)
                for e in (-1, 1):
                    c = p+o*e*L*.36*r; b = v*.93+o*e*.42; b /= np.linalg.norm(b); f = np.array((-b[1], b[0])); A = np.linspace(0, 2*np.pi, 11); G = c+np.outer(np.cos(A), b)*L*.82*r+np.outer(np.sin(A), f)*L*.36*r; m = lum*(1.06 if e < 0 else .8)*g.uniform(.92, 1.06)
                    ba = v+o*e*g.uniform(.12, .3); ba /= np.linalg.norm(ba); d.line([tuple(c), tuple(c+ba*g.uniform(.045, .075)*E)], fill=ton(paille*(1.05, 1.02, .95), lum*.95), width=max(2, int(.0011*E)))
                    d.polygon([tuple(q) for q in G], fill=ton(paille, m*.62)); G2 = c-f*e*L*.05+(G-c)*.74; d.polygon([tuple(q) for q in G2], fill=ton(paille*(1.08, 1.03, .92), m*1.08))
                p = p+v*L*.88
X = np.asarray(im, float); A = X[..., 3:]/255; C = X[..., :3]*A
def red(M): return M.reshape(T//K, K, W//K, K, -1).mean((1, 3))
A, C = red(A), red(C); base = C.sum((0, 1))/A.sum((0, 1)); y = np.linspace(1, 0, T//K)[:, None, None]; fond = base*(.45+.7*np.clip(y, 0, 1)); C = np.where(A > .02, C/np.maximum(A, .02), fond); Image.fromarray(np.concatenate([C, A*255], -1).clip(0, 255).astype(np.uint8)).save(sys.argv[1]); print('couverture', A.mean().round(3))
