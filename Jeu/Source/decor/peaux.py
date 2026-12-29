"""Peau des morts : orbites creusees, levres et joues assombries, chair grise et terre. Ecrit <corps>_Mort.png a cote de l'original.
python peaux.py dossier_npz dossier_morts [corps...] : un processus par corps va trois fois plus vite."""
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from forme import fbm

NPZ, MORTS = sys.argv[1:3]
# yeux et bouche en cm, x et hauteur depuis la base de la tete
TRAITS = {'EchoGuerrier': ((-2.8, 9.1), (3.2, 9.0), (.1, 2.3)), 'EchoMage': ((-2.5, 9.5), (4., 9.5), (.8, 2.2)), 'EchoRodeur': ((-3.3, 7.8), (2.5, 7.8), (-.4, .9))}
TAILLE = 2048


def cuire(T, U):
    """Position 3D de chaque texel couvert par les triangles."""
    P = np.zeros((TAILLE, TAILLE, 3), np.float32); vu = np.zeros((TAILLE, TAILLE), bool)
    for t, u in zip(T, U):
        q = np.stack([(u[:, 0] % 1)*TAILLE, (1-u[:, 1] % 1)*TAILLE], 1); a, b = np.floor(q.min(0)).astype(int)-1, np.ceil(q.max(0)).astype(int)+2
        a, b = np.maximum(a, 0), np.minimum(b, TAILLE)
        if (b-a).max() > 400 or (b <= a).any(): continue
        gx, gy = np.meshgrid(np.arange(a[0], b[0])+.5, np.arange(a[1], b[1])+.5); e1, e2 = q[1]-q[0], q[2]-q[0]; d = e1[0]*e2[1]-e1[1]*e2[0]
        if abs(d) < 1e-9: continue
        x, y = gx-q[0, 0], gy-q[0, 1]; s, r = (x*e2[1]-y*e2[0])/d, (e1[0]*y-e1[1]*x)/d; m = (s >= -.06) & (r >= -.06) & (s+r <= 1.06)
        P[a[1]:b[1], a[0]:b[0]][m] = (t[0]+s[..., None]*(t[1]-t[0])+r[..., None]*(t[2]-t[0]))[m]; vu[a[1]:b[1], a[0]:b[0]] |= m
    i = distance_transform_edt(~vu, return_distances=False, return_indices=True); d = distance_transform_edt(~vu); return P[i[0], i[1]], d < 4


if __name__ == '__main__':
    for nom, (o1, o2, bo) in TRAITS.items():
        if sys.argv[3:] and nom not in sys.argv[3:]: continue
        d = np.load(f'{NPZ}/{nom}.npz'); im = np.asarray(Image.open(f'{MORTS}/{nom}_Color.png').convert('RGB').resize((TAILLE, TAILLE)))/255.; lin = np.where(im < .04045, im/12.92, ((im+.055)/1.055)**2.4)
        V, T, U = d['V'], d['T'], d['U']; tete = d['W'][T].min(1) > .5; main = d['M'][T].min(1) > .5
        lum = lin@[.3, .59, .11]; mx, mn = im.max(-1), im.min(-1); sat = (mx-mn)/np.maximum(mx, .01); chaud = (im[..., 0] > im[..., 2]*1.12)
        for k, est in ((tete, 'tete'), (main, 'main')):
            P, m = cuire(V[T[k]], U[k]); Q = (P-d['tete'])*100
            peau = m*np.clip((sat-.1)/.12, 0, 1)*chaud*np.clip((lum-.012)/.05, 0, 1)
            if est == 'main': peau = m*np.clip((lum-.035)/.05, 0, 1)
            tache = np.clip(fbm(P[::4, ::4]*26, 1., 4)*1.5, -1, 1).repeat(4, 0).repeat(4, 1)[..., None]; terre = np.clip(fbm(P[::4, ::4]*11+7, 1., 4)*3-.1, 0, 1).repeat(4, 0).repeat(4, 1)
            g = np.clip(lum/np.maximum(.02, np.median(lum[peau > .6])), .25, 1.7)**.55; mort = g[..., None]*[.33, .335, .29]*(1+.3*tache*[1.1, .8, .9])
            if est == 'tete':
                front = Q[..., 1] < -2.
                for x, z in (o1, o2):
                    r = np.sqrt(((Q[..., 0]-x)/2.35)**2+((Q[..., 2]-z-.15)/1.75)**2); mort *= (1-.97*np.exp(-r**4*.8)*front)[..., None]; peau = np.where(front & (r < 1.15) & m, 1, peau)
                    r = ((Q[..., 0]-x*1.55)/1.6)**2+((Q[..., 2]-bo[1]-2.6)/2.4)**2; mort *= (1-.6*np.exp(-r)*front)[..., None]
                r = np.sqrt(((Q[..., 0]-bo[0])/2.6)**2+((Q[..., 2]-bo[1])/.62)**2); mort *= (1-.8*np.exp(-r**3)*front)[..., None]; peau = np.where(front & (r < 1) & m, 1, peau)
            mort = mort*(1-.6*terre[..., None])+np.array([.05, .04, .032])*.6*terre[..., None]; lin = lin*(1-peau[..., None])+mort*peau[..., None]
        s = np.where(lin < .0031308, lin*12.92, 1.055*np.maximum(lin, 1e-9)**(1/2.4)-.055); Image.fromarray((np.clip(s, 0, 1)*255+.5).astype(np.uint8)).save(f'{MORTS}/{nom}_Mort.png'); print('PEAU', nom)
