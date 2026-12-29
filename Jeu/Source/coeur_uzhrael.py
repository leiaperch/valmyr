"""Battement du coeur d'Uzhrael, boucle de 2,6 s calee sur le clip Bat. Usage : python coeur_uzhrael.py <sortie.wav>"""
import sys, wave, numpy as np
R, D = 44100, 2.6; n = int(R*D); g = np.random.default_rng(6); t = np.arange(n)/R


def bande(x, a, b):
    X = np.fft.rfft(x); F = np.maximum(np.fft.rfftfreq(len(x), 1/R), 1e-3); return np.fft.irfft(X/np.sqrt(1+(a/F)**6)/np.sqrt(1+(F/b)**6), len(x))


def coup(t0, f, d, v):
    """Peau tendue sur une masse : la hauteur retombe, un claquement mou l'ouvre."""
    s = (t-t0) % D; e = np.exp(-s/d)*(1-np.exp(-s/.006)); p = 2*np.pi*(f*s+f*.9*.05*(1-np.exp(-s/.05))); return v*e*(np.sin(p)+.35*np.sin(2.03*p+.4)+.16*np.sin(3.1*p))


b = bande(g.standard_normal(n), 90, 900); chair = b/np.abs(b).max()
x = coup(.06, 44, .11, .45)+coup(.42, 33, .3, 1.)+coup(.92, 52, .13, .5)
x += .16*chair*(np.exp(-((t-.44)/.05)**2)+.6*np.exp(-((t-.94)/.04)**2))+.07*bande(g.standard_normal(n), 140, 520)*np.exp(-((t-.66)/.16)**2)
q = bande(g.standard_normal(n), 1800, 6000); q[g.random(n) > .0016] = 0; x += .35*bande(q, 700, 7000)/max(1e-6, np.abs(bande(q, 700, 7000)).max())*.12  # la braise craque
x = np.tanh(1.5*x/np.abs(x).max()); x *= .7/np.abs(x).max()
with wave.open(sys.argv[1], 'wb') as w: w.setparams((1, 2, R, 0, 'NONE', '')); w.writeframes((x*32767).astype('<i2').tobytes())
print(f'{sys.argv[1]} {D} s, raccord {abs(x[0]-x[-1]):.4f}, efficace {np.sqrt((x**2).mean()):.3f}')
