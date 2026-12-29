"""Empreintes de main droite, a la cendre claire, et vent dans le ble. Usage : python mains_levant.py dossier_ecritures dossier_audio"""
import sys, wave
import numpy as np
from PIL import Image
sys.path.insert(0, 'decor')
from forme import fbm
N = 512
def main(nom, s, doigts, paume, angle):
    y, x = np.mgrid[0:N, 0:N]/N-.5; a = np.radians(angle); X, Y = x*np.cos(a)-y*np.sin(a), x*np.sin(a)+y*np.cos(a); p = np.stack([x, y, 0*x+s], -1); X = X+fbm(p, 9, 3, s)*.012; Y = -Y+fbm(p, 9, 3, s+1)*.012
    def os_(ax, ay, bx, by, r0, r1): d = np.array([bx-ax, by-ay]); t = np.clip(((X-ax)*d[0]+(Y-ay)*d[1])/(d@d), 0, 1); return np.hypot(X-ax-t*d[0], Y-ay-t*d[1])-(r0+(r1-r0)*t)
    D = np.minimum.reduce([os_(-.03, -.17, .06, -.17, paume*.72, paume*.72), os_(-.06, -.04, .08, -.05, paume*.62, paume*.56), os_(-.1, -.17, -.25, -.01, .055, .034)])   # main droite posee : pouce a gauche
    for (bx, by, tx, ty), r in zip(((-.085, .02, -.12, .25), (-.025, .04, -.03, .31), (.04, .03, .055, .27), (.1, -.0, .145, .17)), doigts):
        for u, v in ((0., .3), (.42, .66), (.8, 1.)): D = np.minimum(D, os_(bx+(tx-bx)*u, by+(ty-by)*u, bx+(tx-bx)*v, by+(ty-by)*v, r, r*.92))   # phalanges : la peau ne touche pas aux plis
    creux = np.exp(-((X-.01)**2+(Y+.13)**2)/.0045); g = fbm(p, 26, 3, s+2)*.5+.5; g2 = fbm(p, 90, 2, s+3)*.5+.5; A = np.clip(-D/.012, 0, 1)*np.clip(.35+.9*g-.75*creux, 0, 1)*np.clip(.4+g2, 0, 1); traine = np.clip(-(D+.0)/.05+.6, 0, 1)*.12*g
    im = np.zeros((N, N, 4), np.uint8); im[..., :3] = (196, 188, 172); im[..., 3] = (np.clip(np.maximum(A, traine*(D < .02)), 0, 1)*225).astype(np.uint8); Image.fromarray(im).save(f'{sys.argv[1]}/{nom}.png')
main('main_mere', 5, (.032, .034, .032, .027), .13, 14); main('main_petite', 9, (.036, .038, .036, .031), .145, 22)
R = 44100; g = np.random.default_rng(6); n = R*14; F = np.fft.rfftfreq(n, 1/R)+1e-6; t = np.linspace(0, 2*np.pi, n, endpoint=False)
def bande(a, b): X = np.fft.rfft(g.standard_normal(n)); y = np.fft.irfft(X/np.sqrt(1+(a/F)**4)/np.sqrt(1+(F/b)**4), n); return y/np.abs(y).max()
def lent(k): y = sum(np.cos(t*i+g.uniform(0, 6.28))/i**.5 for i in range(1, k)); return (y-y.min())/np.ptp(y)
x = bande(900, 5200)*lent(8)**2*(.5+.5*lent(60))+.35*bande(180, 700)*lent(6); x = x/np.abs(x).max()*.4
with wave.open(f'{sys.argv[2]}/ble_vent.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x*32767).astype('<i2').tobytes())
