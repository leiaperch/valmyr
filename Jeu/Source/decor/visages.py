"""Visages des morts a qui l'on parle, tires des trois corps : cheveux, barbe, suie et rides. Ecrit Forgeron, Pere, Passeur et Primas (_Mort.png).
python visages.py dossier_npz dossier_morts [noms...]"""
import sys
import numpy as np
from PIL import Image
from forme import fbm
from peaux import MORTS, NPZ, TRAITS, cuire

# corps, couleur du poil (lineaire), part de poil blanc aux tempes, suie, rides, eclat de la peau
VISAGES = {
    'Forgeron': ('EchoRodeur', (.040, .017, .009), 0., .75, 0., .92),
    'Pere': ('EchoGuerrier', (.030, .019, .012), .45, .12, .45, 1.),
    'Passeur': ('EchoRodeur', (.022, .021, .021), .25, 0., .55, 1.12),
    'Primas': ('EchoGuerrier', (.165, .16, .148), 1., 0., 1., 1.10),
}


def lineaire(f): im = np.asarray(Image.open(f).convert('RGB').resize((2048, 2048)))/255.; return np.where(im < .04045, im/12.92, ((im+.055)/1.055)**2.4)


def lisse(a, b, x): x = np.clip((x-a)/(b-a), 0, 1); return x*x*(3-2*x)


for nom, (corps, poil, tempes, suie, rides, eclat) in VISAGES.items():
    if sys.argv[3:] and nom not in sys.argv[3:]: continue
    d = np.load(f'{NPZ}/{corps}.npz'); V, T, U = d['V'], d['T'], d['U']; vif, lin = lineaire(f'{MORTS}/{corps}_Color.png'), lineaire(f'{MORTS}/{corps}_Mort.png')
    P, m = cuire(V[T[d['W'][T].min(1) > .5]], U[d['W'][T].min(1) > .5]); Q = (P-d['tete'])*100; x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]; o1, o2, bo = TRAITS[corps]; front = y < -2.
    lum = vif@[.3, .59, .11]; ic = lisse(.115, .045, lum)*m
    for a, b, rx, rz in ((*o1, 2.5, 1.9), (*o2, 2.5, 1.9), (*bo, 2.5, .7)): ic *= np.where(front, lisse(.8, 1.25, np.sqrt(((x-a)/rx)**2+((z-b)/rz)**2)), 1)
    ic *= lisse(-6., -4., z)*np.where(front & (z < max(o1[1], o2[1])+2.2) & (z > bo[1]+2.1), lisse(4.2, 5.4, np.abs(x)), 1); med = np.median(lum[ic > .7]); trame = np.clip(lum/med, .3, 2.4)**.75
    blanc = np.clip(tempes*(lisse(3.4, 5.6, np.abs(x))*lisse(12, 7, z)+.35*lisse(.1, .5, fbm(P[::4, ::4]*60, 1., 3).repeat(4, 0).repeat(4, 1))), 0, 1)[..., None] if tempes < 1 else 0
    teinte = np.array(poil)*(1-blanc)+np.array([.115, .11, .10])*blanc; lin = lin*(1-ic[..., None])+teinte*trame[..., None]*ic[..., None]
    peau = m*(1-ic)*lisse(-9, -6, z); n = lambda f, g, o=3: fbm(P[::2, ::2]*f+g, 1., o).repeat(2, 0).repeat(2, 1)
    lin = lin*(1+(eclat-1)*peau[..., None])
    if suie: k = suie*peau*np.clip(.45+1.5*n(13, 3)+.5*lisse(9, 2, z), 0, 1); lin = lin*(1-.72*k[..., None])+np.array([.012, .010, .009])*k[..., None]
    if rides:
        # plis du front, pattes d'oie et sillons du nez, dessines dans le repere de la face
        g = .35*n(30, 9, 2); h = max(o1[1], o2[1]); cx = (o1[0]+o2[0])/2; r = np.zeros_like(x)
        for k in range(4): r += np.exp(-((z-h-2.6-1.05*k-.05*(x-cx)**2*(.4-.1*k)+g)/.16)**2)*lisse(5., 3., np.abs(x-cx))
        for s, o in ((-1, o1), (1, o2)):
            u, w = s*(x-o[0])-2.5, z-o[1]
            for k in (-.5, .1, .7): r += .8*np.exp(-((w-k*u-.15+g*.5)/.14)**2)*lisse(-.2, .4, u)*lisse(2.2, 1.2, u)
            t = np.clip((o[1]-3.4-z)/3.6, 0, 1); r += 1.3*np.exp(-((s*(x-cx)-1.5-1.5*t+g*.4)/.24)**2)*(z < o[1]-3.2)*(z > o[1]-7.4)
        lin *= (1-.62*rides*np.clip(r, 0, 1)*front*peau)[..., None]
    if corps == 'EchoGuerrier':
        # la main droite de ce corps porte un gant : elle reprend la couleur de la gauche
        g = np.load(f'{NPZ}/{nom.lower()}_corps.npz'); os_ = g['os'].astype(str); mains = []
        for c in ('LeftHand', 'RightHand'): q = np.char.startswith(os_, c)[g['tri']].all(1); mains.append(cuire(g['v0'][g['tri'][q]], g['uv'][q])[1] > .5)
        l = lin@[.3, .59, .11]; a, b = (np.median(lin[k], 0) for k in mains); print('MAINS', nom, a.round(3), b.round(3)); k = mains[1]; lin[k] = a*np.clip(l[k]/np.median(l[k]), .45, 1.7)[:, None]**.6
    s = np.where(lin < .0031308, lin*12.92, 1.055*np.maximum(lin, 1e-9)**(1/2.4)-.055); Image.fromarray((np.clip(s, 0, 1)*255+.5).astype(np.uint8)).save(f'{MORTS}/{nom}_Mort.png'); print('VISAGE', nom, 'poil', (ic > .5).mean().round(4))
