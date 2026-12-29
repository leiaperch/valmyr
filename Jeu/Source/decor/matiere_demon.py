"""Matieres repetables du demon : peau malade et viande a vif. python matiere_demon.py <dossier> [peau] [chair]
*_diff_1k.png = couleur ; *_arm_1k.png = pente en u, pente en v (sur +-PENTE), hauteur."""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree

N, PENTE = 1024, 1.5
rng = np.random.default_rng(12)
Y, X = np.mgrid[0:N, 0:N]/N
FX, FY = np.meshgrid(np.fft.rfftfreq(N, 1/N), np.fft.fftfreq(N, 1/N)); FR = np.hypot(FX, FY)
lisse = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
mel = lambda a, b, t: a+(b-a)*(t[..., None] if np.ndim(b) == 1 or np.ndim(a) == 3 else t)


def bruit(f, pente=1.6):
    """Bruit repetable, energie au-dela de f cycles par motif ; moyenne 0, ecart-type 1."""
    s = np.fft.rfft2(rng.normal(size=(N, N)))*np.where(FR < 1, 0, np.exp(-np.maximum(np.log(np.maximum(FR, 1)/f), 0)*pente)*np.exp(-np.maximum(np.log(f/np.maximum(FR, 1)), 0)*2.2)); a = np.fft.irfft2(s, (N, N)); return (a-a.mean())/a.std()


def plie(a, dx, dy): return map_coordinates(a, [(Y*N+dy) % N, (X*N+dx) % N], order=1, mode='grid-wrap')


def cellules(n):
    """Distances aux deux germes les plus proches, en fraction de motif, et numero du germe."""
    p = rng.random((n, 2)); q = np.concatenate([p+[i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); d, k = cKDTree(q).query(np.stack([X, Y], -1).reshape(-1, 2), 2, workers=2); return d[:, 0].reshape(N, N), d[:, 1].reshape(N, N), (k[:, 0] % n).reshape(N, N)


def trainee(a, u, v, l):
    """Convolution de a le long du champ (u, v), l pas de chaque cote : fibres."""
    s = a.copy()
    for sens in (1, -1):
        x, y = X*N, Y*N
        for _ in range(l): i, j = y.astype(int) % N, x.astype(int) % N; x = x+sens*u[i, j]*1.5; y = y+sens*v[i, j]*1.5; s += map_coordinates(a, [y % N, x % N], order=1, mode='grid-wrap')
    return (s-s.mean())/s.std()


def ecrit(nom, coul, h, metres):
    """h en metres, motif de `metres` de cote."""
    pas = metres/N; u = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*pas); v = -(np.roll(h, -1, 0)-np.roll(h, 1, 0))/(2*pas); z = (h-h.min())/(h.max()-h.min())
    print(nom, 'pente 95e', np.percentile(np.hypot(u, v), 95).round(2), 'couleur', coul.mean((0, 1)).round(3)); o = lambda a: (np.clip(a, 0, 1)*255+.5).astype(np.uint8)
    Image.fromarray(o(np.stack([u/PENTE*.5+.5, v/PENTE*.5+.5, z], -1))).save(f'{sys.argv[1]}/{nom}_arm_1k.png'); Image.fromarray(o(np.clip(coul, 0, 1)**(1/2.2))).save(f'{sys.argv[1]}/{nom}_diff_1k.png')


def peau(metres=.70):
    a, b, c, m, fin = bruit(3, 3.4), bruit(6, 3.2), bruit(16, 2.8), bruit(34, 2.4), bruit(120, 1.6); dx, dy = bruit(7, 3.4)*13, bruit(7, 3.4)*13
    d1, d2, _ = cellules(3400); cuir = plie(lisse(0, .0060, d2-d1), dx, dy); e1, e2, _ = cellules(260); plaque = plie(lisse(0, .0075, e2-e1), dx*1.6, dy*1.6)
    veine = np.maximum(lisse(.90, 1, 1-np.abs(plie(bruit(3.2, 3.4), dx, dy))), .7*lisse(.86, 1, 1-np.abs(plie(bruit(8, 3.4), dx, dy))))*lisse(-.5, .5, a+.4*c); ride = lisse(.80, 1, 1-np.abs(plie(bruit(13, 3.2), dx*1.5, dy*1.5)))*lisse(.0, 1., -a)
    fend = (1-plaque)*lisse(.3, 1.1, b+.3*c)
    g1, _, k = cellules(420); r = (.004+.011*rng.random(420)**2)[k]*(rng.random(420) < .6)[k]*lisse(.1, .7, -a+.3*b); cloque = np.sqrt(np.clip(1-(g1/np.maximum(r, 1e-5))**2, 0, 1)); anneau = np.exp(-((g1-r)/.005)**2)*(r > .002)
    p1, _, _ = cellules(1500); pore = np.exp(-(p1/.0026)**2)
    h = .00055*cuir+.0019*veine-.0016*fend-.0011*ride+.0030*cloque-.0006*pore+.0011*c+.00030*m+.00006*fin
    coul = np.ones((N, N, 3))*[.225, .165, .110]; coul = mel(coul, np.array([.145, .110, .075]), .7*lisse(.0, 1.3, a)); coul = mel(coul, np.array([.130, .052, .062]), .85*lisse(.35, 1.25, b+.25*c)); coul = mel(coul, np.array([.40, .305, .185]), .7*lisse(.6, 1.6, -b+.3*c))
    coul = coul*(.55+.5*cuir)[..., None]*(1+.16*m+.05*fin)[..., None]; coul = mel(coul, np.array([.040, .028, .046]), .8*veine); coul = mel(coul, np.array([.11, .014, .010]), np.clip(fend*1.3, 0, 1)); coul = mel(coul, np.array([.045, .030, .022]), .7*ride); coul = mel(coul, np.array([.19, .034, .026]), .8*anneau); coul = mel(coul, np.array([.50, .40, .17]), .75*lisse(.3, .9, cloque)); coul = mel(coul, np.array([.03, .02, .015]), .75*pore)
    ecrit('peau', coul, h, metres)


def chair(metres=.50):
    t = bruit(1.4, 3.6)*.42+.9; u, v = np.cos(t), np.sin(t); w = bruit(40, .8)
    fil = trainee(bruit(200, .3), u, v, 26); cord = trainee(bruit(34, 1.2), u, v, 46); faisceau = trainee(bruit(12, 1.6), u, v, 60); a, b = bruit(4), bruit(9)
    creux = lisse(-.5, -1.6, cord); gras = lisse(1.05, 1.6, a+.35*b+.25*cord)*lisse(-.6, .2, w*.4+b); nerf = lisse(1.35, 1.9, cord+.3*faisceau)*(1-gras); caillot = lisse(.8, 1.4, -a+.5*b)
    d1, d2, _ = cellules(2600); grain = lisse(0, .007, d2-d1)
    h = .0030*faisceau*.6+.0024*cord*.6+.0007*fil-.0030*creux; h = h*(1-.75*gras)+gras*(.0045+.0020*grain)+caillot*(.0022+.0009*w)
    coul = np.ones((N, N, 3))*[.235, .028, .020]; coul = mel(coul, np.array([.40, .085, .060]), lisse(.0, 2., faisceau+.6*cord)); coul = coul*(1+.24*fil+.12*w)[..., None]; coul = mel(coul, np.array([.045, .004, .006]), .85*creux); coul = mel(coul, np.array([.50, .34, .25]), .75*nerf); coul = mel(coul, np.array([.50, .345, .13]), .9*gras*(.55+.45*grain)); coul = mel(coul, np.array([.040, .006, .008]), .9*caillot)
    ecrit('chair', coul, h*.20, metres)


for nom in sys.argv[2:] or ('peau', 'chair'): globals()[nom]()
