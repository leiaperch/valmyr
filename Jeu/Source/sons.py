"""Sons du jeu, synthetises : python sons.py dossier_audio"""
import sys, wave
import numpy as np
R = 44100; rng = np.random.default_rng(4)


def filtre(x, bas, haut, pente=1.):
    """Passe-bande par spectre, pente douce."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/R)+1e-6
    return np.fft.irfft(X/np.sqrt(1+(bas/f)**4)/np.sqrt(1+(f/haut)**4)/(f/200)**(pente*.5), len(x))


def souffle(n): return rng.standard_normal(n)
def lent(n, k, a=0., b=1.):
    """Courbe lente et bouclee, k bosses."""
    t = np.linspace(0, 2*np.pi, n, endpoint=False); y = sum(np.cos(t*i+rng.uniform(0, 6.28))/i**.5 for i in range(1, k)); y = (y-y.min())/np.ptp(y); return a+(b-a)*y


def ecrit(nom, x, crete=.6):
    x = np.asarray(x); x = x/np.abs(x).max()*crete
    with wave.open(f'{sys.argv[1]}/{nom}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x*32767).astype('<i2').tobytes())


n = R*24
vent = filtre(souffle(n), 60, 420, 1.2)*lent(n, 7, .25, 1)+filtre(souffle(n), 380, 900)*lent(n, 9, 0, .35)**2; ecrit('vent', vent, .5)
n = R*16
feu = filtre(souffle(n), 25, 130, 1.5)*lent(n, 9, .5, 1); cr = np.zeros(n)
for p in rng.integers(0, n-3000, 90): d = rng.integers(300, 2500); cr[p:p+d] += filtre(souffle(d), 300, 1400)*np.exp(-np.linspace(0, 7, d))*rng.random()**2
ecrit('feu_lointain', feu/feu.std()+cr/cr.std()*.25, .5)
n = R*20; t = np.arange(n)/R
salle = filtre(souffle(n), 90, 260, 1.4)*lent(n, 6, .4, 1)
for _ in range(9):
    p = rng.integers(0, n-R*2); d = int(R*rng.uniform(.4, 1.3)); u = np.arange(d)/R; f = rng.uniform(70, 150); g = np.maximum(0, np.sin(2*np.pi*np.cumsum(f*(1+.25*np.sin(u*5)))/R))**9
    salle[p:p+d] += filtre(g*souffle(d), 200, 900)*np.sin(np.pi*np.linspace(0, 1, d))**2*salle.std()*6
ecrit('salle', salle, .4)
for sol, (b, h, q) in dict(terre=(70, 650, 9), dalle=(160, 1900, 16)).items():
    for k in range(4):
        d = int(R*.32); e = np.exp(-np.linspace(0, q, d)); x = filtre(souffle(d), b*rng.uniform(.8, 1.2), h*rng.uniform(.8, 1.2))*e*(1-np.exp(-np.linspace(0, 200, d))); g = int(R*rng.uniform(.06, .1)); x[g:] += filtre(souffle(d-g), b*2, h*1.8)*e[:d-g]*.35; ecrit(f'pas_{sol}_{k}', x, .5)
for k in range(4):
    d = int(R*.8); u = np.linspace(0, 1, d); ecrit(f'traine_{k}', filtre(souffle(d), 220, 1300, .6)*np.sin(np.pi*u**.7)**2*(.6+.4*np.sin(u*rng.uniform(30, 60)))*(1+.8*(rng.random(d) > .995)), .45)
d = int(R*.55); u = np.linspace(0, 1, d); ecrit('papier', filtre(souffle(d), 1500, 7000, .3)*(np.exp(-((u-.15)/.07)**2)+.7*np.exp(-((u-.45)/.12)**2)*(rng.random(d) > .5)+.4*np.exp(-((u-.8)/.06)**2)), .35)
d = int(R*1.3); u = np.linspace(0, 1, d); ecrit('pierre', filtre(souffle(d), 90, 700)*np.sin(np.pi*u)**.6*(.5+.5*lent(d, 40))+filtre(souffle(d), 60, 300)*np.exp(-((u-.93)/.02)**2)*3, .55)
d = int(R*.9); u = np.arange(d)/R; ecrit('verre', sum(np.sin(2*np.pi*f*u)*np.exp(-u*q)*a for f, q, a in ((1870, 9, .5), (3110, 14, .3), (4720, 20, .2)))*.4+filtre(souffle(d), 500, 2500)*np.exp(-((u-.18)/.07)**2)*.6, .35)
d = int(R*.8); u = np.linspace(0, 1, d); ecrit('etoffe', filtre(souffle(d), 250, 1700, .8)*np.sin(np.pi*u)**1.5*(.6+.4*lent(d, 18)), .4)

# Le Pic : averse, tonnerre, chaines au vent, corde du billet.
n = R*20; g = np.zeros(n)
for p, v in zip(rng.integers(0, n-900, 5200), rng.random(5200)): d = 60+int(500*v); g[p:p+d] += souffle(d)*np.exp(-np.linspace(0, 8, d))*v**3
pluie = filtre(souffle(n), 500, 5200, .7)*lent(n, 8, .7, 1); goutte = filtre(g, 700, 4200, .5); ecrit('pluie', pluie/pluie.std()+goutte/goutte.std()*.55, .5)
for k, (dur, pres) in enumerate(((7., .15), (8., .5), (6.5, .9))):
    d = int(R*dur); u = np.arange(d)/R; env = np.zeros(d)
    for _ in range(9+k*3): c = rng.uniform(0, dur*.55); env += rng.uniform(.3, 1)*np.exp(-np.maximum(u-c, 0)*rng.uniform(.9, 2.4))*(1-np.exp(-np.maximum(u-c, 0)*rng.uniform(5, 16)))
    x = filtre(souffle(d), 28, 120, 1.4); x = x/x.std()*env; cl = filtre(souffle(d), 120, 1500, 1.1); cl = cl/cl.std()*np.exp(-u*3.2)*(.4+.6*lent(d, 60))*(1-np.exp(-u*60)); ecrit(f'tonnerre_{k}', (x/np.abs(x).max()+pres*cl/np.abs(cl).max())*np.minimum(1, (dur-u)/1.2), .75)
n = R*22; ch = filtre(souffle(n), 60, 200, 1.3)*lent(n, 6, .1, .5); ch = ch/ch.std()*.05
for _ in range(26):
    p = rng.integers(0, n-R*3); d = R*3; u = np.arange(d)/R; b = rng.uniform(105, 190); ch[p:p+d] += rng.random()**1.5*(sum(a*np.sin(2*np.pi*b*m*u+rng.uniform(0, 6))*np.exp(-u*q) for m, q, a in ((1, 2.6, .5), (2.76, 4.2, .35), (5.4, 7.5, .2), (8.93, 13, .1)))+filtre(souffle(d), 300, 2400)*np.exp(-u*32)*.5)
for _ in range(5):
    p = rng.integers(0, n-R*3); d = int(R*rng.uniform(1.2, 2.4)); u = np.arange(d)/R; f = rng.uniform(38, 70); ch[p:p+d] += filtre(np.maximum(0, np.sin(2*np.pi*np.cumsum(f*(1+.3*np.sin(u*3)))/R))**11*souffle(d), 220, 1500)*np.sin(np.pi*np.linspace(0, 1, d))**2*1.6
ecrit('chaines', ch, .5)

# La Brume : trois groupes de dormeurs, chacun son rythme ; expiration plus longue que l'inspiration, un ronflement sourd par endroits.
n = R*24
for k in range(3):
    y = np.zeros(n)
    for j in range(3+k):
        c = int(rng.integers(4, 7)); T = n/c; ph = rng.random(); u = (np.arange(n)/T+ph) % 1; f = rng.uniform(260, 420); vol = rng.uniform(.4, 1)
        i = np.where(u < .36, np.sin(np.pi*u/.36)**2, 0); e = np.where((u > .44) & (u < .96), np.sin(np.pi*np.clip((u-.44)/.52, 0, 1)**.6)**1.5, 0)
        y += vol*(filtre(souffle(n), f*1.5, f*5)/40*i+filtre(souffle(n), f*.7, f*2.6)/26*e)
        if j == k: g = np.maximum(0, np.sin(2*np.pi*np.cumsum(np.full(n, 27.+4*k))/R))**7*souffle(n); y += filtre(g, 90, 420)/14*i*vol
    ecrit(f'dormeurs_{k}', y, .45)

# Les Paludes : clapotis, pas sur les planches, jambes des morts dans l'eau, bulles de vase.
n = R*18; u = np.arange(n)/R; cl = filtre(souffle(n), 180, 900, .8)*lent(n, 26, 0, 1)**3*.8+filtre(souffle(n), 70, 260)*lent(n, 13, .1, 1)*.5
for p in rng.integers(0, n-R, 46): d = int(R*rng.uniform(.05, .16)); w = np.arange(d)/R; f = rng.uniform(260, 620); cl[p:p+d] += np.sin(2*np.pi*(f*w+f*3.2*w**2))*np.exp(-w*rng.uniform(24, 44))*(1-np.exp(-w*400))*cl.std()*rng.uniform(1., 3.4)
ecrit('clapotis', cl, .45)
for k in range(4):
    d = int(R*.42); w = np.arange(d)/R; f = rng.uniform(88, 128); x = sum(np.sin(2*np.pi*f*m*w+rng.uniform(0, 6))*np.exp(-w*q)*a for m, q, a in ((1, 24, 1.), (2.3, 36, .5), (4.1, 55, .22)))+filtre(souffle(d), 160, 1500)*np.exp(-w*46)*2.2; g = int(R*rng.uniform(.07, .1)); x[g:] += .4*x[:d-g]
    if k == 3: x += filtre(np.maximum(0, np.sin(2*np.pi*np.cumsum(120+40*np.sin(w*9))/R))**9*souffle(d), 260, 1100)*np.sin(np.pi*w/w[-1])**2*2.
    ecrit(f'pas_bois_{k}', x*(1-np.exp(-w*900)), .5)
for k in range(4):
    d = int(R*1.1); w = np.linspace(0, 1, d); x = filtre(souffle(d), 170, 1500, .7)*np.sin(np.pi*w**.6)**2*(.5+.5*lent(d, 14)); [x.__setitem__(slice(p, p+m), x[p:p+m]+np.sin(2*np.pi*(f*np.arange(m)/R+f*4*(np.arange(m)/R)**2))*np.exp(-np.arange(m)/R*38)*x.std()*1.6) for p, m, f in ((int(rng.integers(d//4, d-6000)), 5000, rng.uniform(240, 520)) for _ in range(6))]; ecrit(f'patauge_{k}', x, .45)
# Mecanique qui refroidit : longues torsions de metal espacees, et un declic de cliquet.
n = R*17; x = np.zeros(n); t = np.arange(n)/R
for p, m, f in ((.8, 2.6, 71), (5.4, 3.4, 54), (10.9, 2.2, 88), (14.1, 1.8, 63)):
    d = int(m*R); u = np.arange(d)/R; w = u/m; g = f*(1+.12*np.sin(w*5)+.03*lent(d, 12)); ph = np.cumsum(2*np.pi*g/R); r = sum(np.sin(ph*k)*a for k, a in ((1, .6), (2.76, .34), (5.4, .2), (8.9, .1)))
    i = int(p*R); x[i:i+d] += r*np.sin(np.pi*w)**1.4*(.55+.45*np.sign(np.sin(ph*.23))*lent(d, 9, .3, 1))
for p in (3.9, 4.15, 9.6, 13.2, 13.4, 13.65): d = int(.25*R); u = np.arange(d)/R; i = int(p*R); x[i:i+d] += .55*(filtre(souffle(d), 900, 5200)*np.exp(-u*60)*.25+np.sin(2*np.pi*640*u)*np.exp(-u*34)*.5)
ecrit('rouage', x, .5)

# Démon de la faim : nage en boucle, puis lever calé sur l'animation « Leve » (21 s).
def gonfle(d, bas, haut, m=.35):
    """Bruit filtré qui monte en m de sa durée et retombe."""
    w = np.linspace(0, 1, d); return filtre(souffle(d), bas, haut, .8)*np.where(w < m, np.sin(np.pi/2*w/m)**2, np.cos(np.pi/2*(w-m)/(1-m))**2)
def pose(x, t, y, v): i = int(t*R); m = min(len(y), len(x)-i); x[i:i+m] += y[:m]/np.abs(y).max()*v
def gorge(d, f0, f1, rugueux):
    """Voix rauque : impulsions irrégulières passées dans trois résonances de gorge."""
    w = np.linspace(0, 1, d); f = f0+(f1-f0)*w+rugueux*lent(d, 40, -1, 1); s = np.maximum(0, np.sin(np.cumsum(2*np.pi*f/R)))**6*(1+.6*lent(d, 60, -1, 1))+.12*souffle(d)
    return sum(filtre(s, c/1.25, c*1.25)*g for c, g in ((210, 1.), (560, .8), (1350, .5), (2700, .22)))*np.sin(np.pi*w**.7)**.8
n = R*10; x = filtre(souffle(n), 60, 380)*lent(n, 9, .1, .4)
for k in range(4): pose(x, .3+2.5*k, gonfle(int(1.5*R), 140, 1500), .75+.2*(k % 2)); pose(x, 1.1+2.5*k, gonfle(int(1.1*R), 60, 420, .2), .8)
ecrit('rodeur_nage', x, .5)
n = R*21; x = np.zeros(n)
pose(x, .3, gonfle(int(3.4*R), 45, 700, .45), 1.); pose(x, .9, gonfle(int(3.2*R), 300, 2600, .4), .5)
goutte = lambda f: (lambda w: np.sin(2*np.pi*(f*w+f*3.4*w**2))*np.exp(-w*34))(np.arange(int(R*.14))/R)
for t in np.sort(np.r_[rng.uniform(2.4, 8.5, 110), rng.uniform(8.5, 16, 40)]): pose(x, t, goutte(rng.uniform(300, 900)), .05+.16*rng.random()*np.exp(-(t-2.4)/5))
pose(x, 5.9, gorge(int(1.7*R), 34, 46, 6), .42)                                   # souffle en se dressant
w = np.arange(int(.7*R))/R; pose(x, 8.43, sum(np.sin(2*np.pi*f*w)*np.exp(-w*q)*a for f, q, a in ((62, 9, 1.), (131, 16, .5), (243, 24, .3)))+filtre(souffle(len(w)), 200, 2200)*np.exp(-w*32)*1.6, .95)  # main sur les planches
pose(x, 8.8, filtre(np.maximum(0, np.sin(2*np.pi*np.cumsum(95+30*np.sin(np.arange(int(1.6*R))/R*4))/R))**9*souffle(int(1.6*R)), 240, 1300)*np.hanning(int(1.6*R)), .22)  # le bois plie
for t in (10.7, 11.25, 11.8, 12.2, 12.55): pose(x, t-.13, gonfle(int(.36*R), 700, 3600, .7), .4)
pose(x, 13.05, gorge(int(2.3*R), 58, 31, 11), .85); pose(x, 13.15, gonfle(int(2.1*R), 500, 2600, .3), .22)
pose(x, 16.3, gonfle(int(3.4*R), 50, 900, .35), .8); pose(x, 18.6, gonfle(int(2.2*R), 60, 300, .3), .5)
ecrit('rodeur_leve', x*np.minimum(1, (21-np.arange(n)/R)/.6), .75)

# Le géant de l'auberge, entendu de loin : un pas toutes les 3 s, en boucle, puis la halte où il mange (13,6 s).
def foulee(d=2.6):
    n = int(d*R); w = np.arange(n)/R; x = sum(np.sin(2*np.pi*f*w*(1-.10*w))*np.exp(-w*q)*a for f, q, a in ((27, 2.6, 1.), (41, 4.2, .7), (66, 8, .35)))
    return (x+filtre(souffle(n), 30, 170)*np.exp(-w*3.2)*3.+filtre(souffle(n), 160, 700)*np.exp(-w*7)*.9)*(1-np.exp(-w*90))
def craque(d, f=170.):
    """Os qui cède : grappe de claquements brefs."""
    n = int(d*R); x = np.zeros(n)
    for t in np.sort(rng.uniform(0, d*.7, 9)): m = int(.09*R); w = np.arange(m)/R; pose(x, t, (np.sin(2*np.pi*f*rng.uniform(.8, 2.2)*w)+filtre(souffle(m), 300, 1900)*6)*np.exp(-w*rng.uniform(45, 110)), rng.uniform(.3, 1.))
    return x
n = R*6; x = np.zeros(2*n)
for t in (0, 3): pose(x, t, foulee(), 1.); pose(x, t+1.15, craque(.8, 90.), .13)
pose(x, 1.5, gonfle(int(2.9*R), 45, 330, .4), .3)
ecrit('geant_marche', x[:n]+x[n:], .6)
n = int(R*13.6); x = np.zeros(n)
pose(x, 0, foulee(), .9); pose(x, 3.1, foulee(), .7)
pose(x, 4.4, gorge(int(1.9*R), 24, 30, 5), .4)
for t in (9.75, 10.5, 11.7): pose(x, t-.06, craque(.6), .8); pose(x, t, gonfle(int(.7*R), 90, 900, .2), .5)
pose(x, 6.1, gonfle(int(1.6*R), 60, 420, .3), .35); pose(x, 10.75, gorge(int(2.2*R), 40, 23, 8), .85)
ecrit('geant_halte', x*np.minimum(1, (13.6-np.arange(n)/R)/.4), .7)

# Le démon du mensonge : une femme qui fredonne et appelle à voix basse (6,6 s, en boucle), puis son corps qui s'étire et s'enfonce (15,6 s).
def fredon(d, notes, v=5.2):
    n = int(d*R); w = np.arange(n)/R; k = np.linspace(0, len(notes)-1e-6, n); a = np.array(notes+notes[-1:]); i = k.astype(int); q = np.clip((k-i-.72)/.28, 0, 1); f = (a[i]+(a[i+1]-a[i])*q*q*(3-2*q))*(1+.007*np.sin(2*np.pi*v*w)+.004*lent(n, 7, -1, 1))
    ph = np.cumsum(2*np.pi*f/R); s = sum(np.sin(ph*m)/m**1.5 for m in range(1, 8))+.25*souffle(n); return (filtre(s, 230, 520)+filtre(s, 800, 1250)*.22+filtre(souffle(n), 900, 3200)*.12)*np.sin(np.pi*np.linspace(0, 1, n))**.5
n = int(R*6.6); x = np.zeros(2*n)
pose(x, .3, fredon(2.5, [233., 262., 220.]), .6); pose(x, 3.1, fredon(2.9, [220., 208., 175.]), .5)
for t in (2.75, 6.05): pose(x, t, gonfle(int(.7*R), 700, 3400, .3), .13)
ecrit('mensonge_appel', x[:n]+x[n:], .4)
n = int(R*15.6); x = np.zeros(n); m = int(2.6*R)
pose(x, 1.2, fredon(2.6, [220., 196., 98.], 9.), .45)
for t in (1.7, 2.5, 3.1): pose(x, t, craque(.5, 260.), .45)
for t in np.linspace(3.5, 8., 11): pose(x, t+rng.uniform(-.15, .15), craque(.75, rng.uniform(100, 220)), rng.uniform(.35, .75))
pose(x, 3.4, gonfle(int(4.9*R), 60, 520, .8), .5); pose(x, 6.1, gorge(int(3.7*R), 33, 74, 14), .95); pose(x, 6.6, gorge(int(3.2*R), 196, 233, 30), .42)
pose(x, 10.2, gorge(int(2.3*R), 44, 28, 8), .5); pose(x, 10.4, gonfle(int(1.9*R), 400, 2200, .4), .16)
for t in np.linspace(12.3, 14.2, 7): pose(x, t, craque(.6, rng.uniform(80, 160)), rng.uniform(.3, .6))
pose(x, 12.5, gonfle(int(2.8*R), 50, 700, .5), .7)
ecrit('mensonge_devoile', x*np.minimum(1, (15.6-np.arange(n)/R)/.5), .75)

# Les rongeurs du colosse : mâchoires et chair (5 s, en boucle, la chair cède à 2,72 s), tête levée (4 s), griffes sur le métal (0,8 s, en boucle).
def machoire(d=.32): m = int(d*R); return filtre(souffle(m), 500, 2600)*np.exp(-np.arange(m)/R*22)*(.4+.6*lent(m, 18, 0, 1))+craque(d, 140.)[:m]*.5
n = int(R*5.); x = np.zeros(2*n)
for t in np.arange(.15, 2.5, .37): pose(x, t+rng.uniform(-.05, .05), machoire(), rng.uniform(.3, .55))
pose(x, 1.7, gorge(int(1.*R), 58, 82, 18), .4); pose(x, 2.62, gonfle(int(.5*R), 300, 3000, .25), .6); pose(x, 2.72, craque(.5, 240.), .8)
for t in np.arange(3.2, 4.8, .31): pose(x, t+rng.uniform(-.04, .04), machoire(.24), rng.uniform(.25, .45))
pose(x, 3.6, gorge(int(1.5*R), 62, 48, 12), .28)
ecrit('rongeur_ronge', x[:n]+x[n:], .6)
n = int(R*4.); x = np.zeros(n)
for t in (.45, .8, 1.12): pose(x, t, gonfle(int(.24*R), 700, 3200, .3), .35)
pose(x, 1.5, gorge(int(1.9*R), 64, 118, 22), .85); pose(x, 1.7, gonfle(int(1.6*R), 900, 4200, .5), .3); pose(x, 3.4, machoire(), .6)
ecrit('rongeur_leve', x*np.minimum(1, (4.-np.arange(n)/R)/.15), .6)
n = int(R*.8); x = np.zeros(2*n)
for t in np.arange(0, .8, .1): m = int(.09*R); pose(x, t+rng.uniform(0, .02), filtre(souffle(m), 1800, 6500)*np.exp(-np.arange(m)/R*70)+np.sin(2*np.pi*rng.uniform(900, 1500)*np.arange(m)/R)*np.exp(-np.arange(m)/R*60)*.4, rng.uniform(.5, .9))
ecrit('rongeur_file', x[:n]+x[n:], .5)

# Les démons de la rage : souffle serré et griffe replantée à 4 s (6 s, en boucle), grondement tourné vers le passant (5 s), griffes sur la peau du dieu (1,07 s, en boucle).
def griffe(d=.4): m = int(d*R); return filtre(souffle(m), 300, 1800)*np.exp(-np.arange(m)/R*26)+craque(d, 110.)[:m]*.6
n = int(R*6.); x = np.zeros(2*n)
for t in (.2, 2.1): pose(x, t, gonfle(int(1.5*R), 120, 900, .4), .45); pose(x, t+.1, gorge(int(1.3*R), 38, 31, 9), .3)
pose(x, 3.85, gonfle(int(.45*R), 200, 2200, .2), .5); pose(x, 4.05, griffe(), .9); pose(x, 4.3, gorge(int(1.2*R), 46, 34, 14), .5)
ecrit('rage_niche', x[:n]+x[n:], .5)
n = int(R*5.); x = np.zeros(n)
pose(x, .3, gonfle(int(1.1*R), 150, 1100, .7), .4); pose(x, 1.1, gorge(int(3.2*R), 36, 62, 22), .95); pose(x, 1.3, gorge(int(2.8*R), 92, 124, 30), .35)
for t in np.linspace(1.3, 2.4, 6): pose(x, t, craque(.35, rng.uniform(180, 320)), rng.uniform(.2, .4))
ecrit('rage_guet', x*np.minimum(1, (5.-np.arange(n)/R)/.3), .65)
n = int(R*32/30); x = np.zeros(2*n)
for t in (.05, .32, .58, .85): pose(x, t+rng.uniform(-.02, .02), griffe(), rng.uniform(.6, .9))
ecrit('rage_grimpe', x[:n]+x[n:], .55)

# Le malade de l'Abbaye : râle d'une gorge renversée et mâchoire qui claque (10,2 s, en boucle), pied traîné deux fois par cycle (2,6 s, en boucle), vertèbres qui tournent (3,4 s).
def traine(d=.9): m = int(d*R); return filtre(souffle(m), 220, 1500)*np.hanning(m)*(.4+.6*lent(m, 14, 0, 1))
n = int(R*10.2); x = np.zeros(2*n)
for t, f in ((.4, 66), (3.6, 58), (6.9, 71)): pose(x, t, gonfle(int(1.7*R), 260, 1900, .6), .4); pose(x, t+1.5, gorge(int(1.5*R), f, f-18, 16), .7)
for t in (2.45, 2.6, 5.62, 5.78, 5.9): pose(x, t, craque(.12, 420.), .35)
ecrit('malade_arret', x[:n]+x[n:], .5)
n = int(R*2.6); x = np.zeros(2*n)
for t, v in ((.1, .9), (1.45, .6)): pose(x, t, traine(), v); pose(x, t+.75, filtre(souffle(int(.18*R)), 60, 420)*np.exp(-np.arange(int(.18*R))/R*30), .8); pose(x, t+.5, craque(.3, 240.), .3)
pose(x, .7, gorge(int(1.3*R), 60, 48, 14), .35)
ecrit('malade_marche', x[:n]+x[n:], .5)
n = int(R*3.4); x = np.zeros(n)
for t in (.3, .75, 1.3, 1.9, 2.5): pose(x, t, craque(.4, rng.uniform(170, 300)), rng.uniform(.5, .9)); pose(x, t+.1, traine(.6), .35)
pose(x, .5, gorge(int(2.3*R), 52, 78, 20), .7)
ecrit('malade_tourne', x*np.minimum(1, (3.4-np.arange(n)/R)/.3), .6)

# Les mains de Vorhuna : terre qui gronde sous un corps enfoui (12 s, en boucle), doigts qui se referment (7 s), puis se rouvrent (9 s).
rng = np.random.default_rng(812)
def terre(d, haut=150): m = int(d*R); return filtre(souffle(m), 22, haut, 1.4)*np.hanning(m)*lent(m, 9, .35, 1)
def eboulis(d, k): m = int(d*R); y = np.zeros(m+R); [pose(y, t, filtre(souffle(int(.09*R)), 180, 1700)*np.exp(-np.arange(int(.09*R))/R*rng.uniform(40, 110)), rng.random()**2) for t in np.sort(rng.beta(1.3, 2.6, k))*d]; return y[:m]
n = int(R*12); x = np.zeros(2*n)
for t, d, v in ((.2, 6.4, .8), (5.4, 7.2, 1.)): pose(x, t, terre(d), v)
pose(x, 1.6, gorge(int(4.2*R), 27, 21, 4), .55); pose(x, 7.7, gorge(int(3.6*R), 24, 29, 3), .4)
for t, f in ((3.1, 95.), (8.9, 120.), (9.4, 80.)): pose(x, t, craque(.8, f), .3)
pose(x, 9.2, eboulis(2.4, 26), .16); ecrit('vorhuna_attente', x[:n]+x[n:], .55)
n = int(R*7); x = np.zeros(n+R)
pose(x, 0, terre(6.8, 190), 1.); pose(x, .5, gorge(int(5.2*R), 25, 38, 6), .8)
for t in (.6, 1.25, 1.7, 2.6, 3.1, 3.35, 4.4, 5.3): pose(x, t, craque(rng.uniform(.5, .9), rng.uniform(70, 150)), rng.uniform(.45, .85))
pose(x, 1.1, eboulis(5., 70), .3); ecrit('vorhuna_ferme', x[:n]*np.minimum(1, (7-np.arange(n)/R)/.5), .75)
n = int(R*9); x = np.zeros(n+R)
pose(x, 0, terre(8.6, 170), .9); pose(x, .8, gorge(int(6.6*R), 36, 22, 5), .7)
for t in (.9, 2.2, 3.7, 5.4, 6.8): pose(x, t, craque(rng.uniform(.6, 1.), rng.uniform(65, 120)), rng.uniform(.3, .6))
pose(x, 1.5, eboulis(6., 55), .26); ecrit('vorhuna_ouvre', x[:n]*np.minimum(1, (9-np.arange(n)/R)/.8), .65)
