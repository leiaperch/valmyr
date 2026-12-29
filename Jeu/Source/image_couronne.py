"""image_couronne.py <planche.jpg> : panneau peint de la Couronne Blanche, accroche chez le Primas (couleur, relief, masque ARM)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, sobel, zoom
W, H, K = 768, 1056, 2; g = np.random.default_rng(431)
SORTIE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../Assets/_Project/Art/Textures/panneau_couronne')


def bruit(f, o=5, s=0):
    r = np.random.default_rng(s); t = 0
    for k in range(o): n = max(2, int(f*2**k)); a = r.random((n*H//W+3, n+3)); t = t+zoom(a, (H/(a.shape[0]-2), W/(a.shape[1]-2)), order=3)[:H, :W]/2**k
    return (t-t.min())/np.ptp(t)


def masque(dessin, flou=0.):
    i = Image.new('L', (W*K, H*K)); dessin(ImageDraw.Draw(i)); i = i.resize((W, H), Image.LANCZOS)
    return np.asarray(i.filter(ImageFilter.GaussianBlur(flou)) if flou else i)/255.


P = lambda pts: [(x*W*K, y*H*K) for x, y in pts]
y, x = np.mgrid[0:H, 0:W]; u, v = x/W-.5, y/H; n1, n2 = bruit(3, 6, 1), bruit(14, 5, 2)
haut, coul = np.zeros((H, W)), np.zeros((H, W, 3))


def pose(m, c, e=0.):
    """Etale une couche de peinture c sur le masque m, avec une epaisseur e."""
    global coul, haut
    coul = coul*(1-m[..., None])+np.asarray(c)*m[..., None]; haut = haut+e*m


# Fond d'or fatigue sur bol rouge, rayons incises autour de la tete.
C = (0., .285); r = np.hypot(u, (v-C[1])*H/W); a = np.arctan2((v-C[1])*H/W, u)
ray = .5+.5*np.cos(a*48); or_ = np.stack([.62+.2*n1, .43+.15*n1, .16+.07*n1], -1)*(.8+.32*ray*np.clip((r-.2)*5, 0, 1)*np.clip(1.4-r*1.6, 0, 1))[..., None]
coul = or_; haut += .25*ray*np.clip((r-.2)*5, 0, 1)
for R0, nb in ((.245, 44), (.268, 0), (.222, 0)):                    # aureole poinconnee
    d = np.abs(r-R0)
    if nb: b = (a/(2*np.pi)*nb) % 1-.5; m = np.clip(1-np.hypot(d, b*2*np.pi*R0/nb)/.0085, 0, 1)
    else: m = np.clip(1-d/.0035, 0, 1)
    coul *= 1-.5*m[..., None]; haut -= .8*m
# Robe blanche en longs plis, raide, plus etroite aux epaules.
robe = masque(lambda d: d.polygon(P([(.41, .395), (.335, .43), (.29, .52), (.255, .75), (.2, 1.01), (.8, 1.01), (.745, .75), (.71, .52), (.665, .43), (.59, .395)]), fill=255), 1.2)
larg = np.clip((v-.39)*.52+.13, .13, .4); q = u/larg; pli = np.sin(q*17+3*np.sin(v*5+q*2)+.8*bruit(4, 3, 7))*np.clip((v-.44)*3.2, 0, 1); jour = np.clip(.62-.42*np.abs(q+.18)**1.6+.2*pli, .1, 1)
pose(robe, np.stack([.74*jour+.05, .7*jour+.045, .6*jour+.05], -1), .5); haut += robe*pli*.5
orfroi = masque(lambda d: [d.polygon(P([(.475, .42), (.525, .42), (.535, 1.01), (.465, 1.01)]), fill=255), d.polygon(P([(.21, .965), (.79, .965), (.8, 1.01), (.2, 1.01)]), fill=255)], .8); mu, mv = u/.0125, v*H/W/.0125; los = np.abs((mu+.5) % 2-1)+np.abs((mv+.5) % 2-1); motif = .62+.38*(np.abs(los-1) < .17)+.3*(los < .3)-.35*(np.abs(np.abs(u)-.0315) < .002); pose(orfroi, np.stack([.5*motif, .32*motif, .1*motif], -1), .35)
# Mains jointes, cou, visage long ; la couronne descend jusqu'aux yeux et les couvre.
peau = np.stack([.62-.25*np.abs(u)*4, .5-.22*np.abs(u)*4, .4-.2*np.abs(u)*4], -1)*(.82+.25*n1[..., None])
manche = masque(lambda d: [d.polygon(P([(.30, .6), (.40, .535), (.475, .59), (.44, .665), (.33, .74)]), fill=255), d.polygon(P([(.70, .6), (.60, .535), (.525, .59), (.56, .665), (.67, .74)]), fill=255)], 2.); pose(manche*.75, np.stack([.5*jour+.03, .46*jour+.03, .4*jour+.04], -1), .3)
mains = masque(lambda d: [d.polygon(P([(.462, .615), (.468, .535), (.485, .483), (.499, .478), (.499, .628)]), fill=255), d.polygon(P([(.538, .615), (.532, .535), (.515, .483), (.501, .478), (.501, .628)]), fill=255)], .7); pose(mains, peau*1.05, .3)
doigts = masque(lambda d: [d.line(P([(.499+s*k*.0095, .49+.012*k), (.499+s*k*.0105, .57)]), fill=255, width=3) for s in (-1, 1) for k in range(0, 4)], .5); pose(doigts*.7, (.2, .11, .07))
cou = masque(lambda d: d.polygon(P([(.462, .35), (.538, .35), (.55, .42), (.45, .42)]), fill=255), 1.); pose(cou, peau*.68)
tete = np.clip((1-np.hypot(u/.082, (v-.292)/.084))*24, 0, 1)*(v > .2); mod = np.clip(1-.55*np.clip((u+.02)/.09, -1, 1)-.35*(np.abs(u)/.08)**2, .3, 1.25)[..., None]; pose(tete, peau*mod, .35)
nez = masque(lambda d: [d.line(P([(.503, .285), (.512, .318), (.498, .323)]), fill=255, width=4), d.line(P([(.474, .345), (.5, .3415), (.526, .345)]), fill=255, width=5)], .8); pose(nez*.85, (.25, .1, .07))
voile = masque(lambda d: [d.polygon(P([(.418, .24), (.412, .33), (.385, .425), (.45, .41), (.436, .34), (.434, .25)]), fill=255), d.polygon(P([(.582, .24), (.588, .33), (.615, .425), (.55, .41), (.564, .34), (.566, .25)]), fill=255)], 1.); pose(voile, np.stack([.6*jour+.1, .56*jour+.09, .48*jour+.08], -1), .4)
pointes = [(.402, .287)]; nb = 9
for k in range(nb): c = .402+(k+.5)*.196/nb; h = .115+.055*np.cos((k-4)/4*1.4); pointes += [(c-.0095, .232), (c, .232-h), (c+.0095, .232)]
pointes += [(.598, .287), (.55, .297), (.5, .3), (.45, .297)]
cour = masque(lambda d: d.polygon(P(pointes), fill=255), .7); lum = np.clip(.95-.45*np.abs(u+.03)/.1+.2*n2, .4, 1.1)*(1-.28*(np.abs(v-.245) < .003)-.28*(np.abs(v-.277) < .003)); pose(cour, np.stack([.86*lum, .82*lum, .7*lum], -1), .8)
filet = np.clip(1-np.abs(np.maximum(np.abs(u)/.462, np.abs(v-.5)/.472)-1)*150, 0, 1); pose(filet*.9, (.27, .05, .035), .1)
# Suie montee du bas, vernis jauni, craquelures, eclats jusqu'au bol et au bois.
g1 = np.random.default_rng(5); germes = np.c_[g1.random(2300)*W, g1.random(2300)*H]
from scipy.spatial import cKDTree
px = np.c_[(x+7*(n2-.5)*4).ravel(), (y+7*(n1-.5)*4).ravel()]; d2, _ = cKDTree(germes).query(px, k=2, workers=2); fente = np.clip(1-(d2[:, 1]-d2[:, 0])/1.7, 0, 1).reshape(H, W)*(.45+.55*bruit(5, 4, 9))
coul *= (1-.72*fente)[..., None]; haut -= .55*fente
usure = bruit(6, 6, 11)+.35*np.clip(np.abs(u)*2.2-.75, 0, 1)+.35*np.clip(np.abs(v-.5)*2.2-.82, 0, 1); bol = np.clip((usure-.7)*16, 0, 1); nu = np.clip((usure-.79)*18, 0, 1); veine = .5+.5*np.sin(x*.16+5*bruit(3, 4, 13)+.004*y)
coul = coul*(1-bol[..., None]*.85)+np.array([.3, .085, .05])*bol[..., None]*.85; b = np.stack([.2+.07*veine, .13+.05*veine, .08+.03*veine], -1); coul = coul*(1-nu[..., None])+b*nu[..., None]; haut -= .7*bol+.6*nu
suie = np.clip(.3+.5*v+.45*(bruit(3, 5, 17)-.5), 0, .85); coul *= (1-.5*suie)[..., None]*np.array([1., .93, .8]); coul *= (.9+.2*bruit(60, 2, 19))[..., None]
h = gaussian_filter(haut, .8); dx, dy = sobel(h, 1)*.55, sobel(h, 0)*.55; nz = 1/np.sqrt(1+dx*dx+dy*dy); N = np.stack([-dx*nz, dy*nz, nz], -1)*.5+.5
rug = np.clip(.46+.25*bol+.3*nu+.3*suie-.1*cour, .2, 1); arm = np.stack([np.clip(1-.5*fente-.2*bol, 0, 1), rug, 0*rug], -1)
os.makedirs(SORTIE, exist_ok=True); e = lambda t, f: Image.fromarray((np.clip(t, 0, 1)*255).astype('u1')).save(f, quality=94)
e(coul, f'{SORTIE}/panneau_couronne_diff_2k.jpg'); e(N, f'{SORTIE}/panneau_couronne_nor_gl_2k.jpg'); e(arm, f'{SORTIE}/panneau_couronne_arm_2k.jpg'); e(np.concatenate([coul, N], 1), sys.argv[1])
