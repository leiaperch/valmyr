"""textures.py : etoffes de la Brume, raccordables. Ecrit <nom>_diff_2k, _nor_gl_2k et _arm_2k (occlusion, rugosite, metal).
Usage : python Source/textures.py Assets/_Project/Art/Textures [nom ...]"""
import sys, numpy as np
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree

N = 2048; g = np.random.default_rng(431); Y, X = np.meshgrid(np.arange(N)/N, np.arange(N)/N, indexing='ij')
FX, FY = np.meshgrid(np.fft.rfftfreq(N)*N, np.fft.fftfreq(N)*N)


def flou(f0, largeur=.5, etire=(1., 1.)):
    """Bruit periodique autour de f0 cycles par carreau, d'ecart type 1."""
    f = np.hypot(FX*etire[0], FY*etire[1])+1e-6; b = np.fft.irfft2(np.fft.rfft2(g.standard_normal((N, N)))*np.exp(-(np.log(f/f0)/largeur)**2), s=(N, N)); return (b-b.mean())/b.std()


def nuage(f0): return sum(flou(f0*2**k, .5)*.62**k for k in range(6))/1.27


def monte(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)


def tissage(fils, irr):
    """Armure toile, fils inegaux : relief 0 a 1 et indice de chaine ou de trame dessus."""
    u, v = X*fils+irr*flou(9, .6, (1, .15))*.35, Y*fils+irr*flou(9, .6, (.15, 1))*.35
    a, b = np.abs(np.sin(np.pi*u)), np.abs(np.sin(np.pi*v)); d = ((np.floor(u)+np.floor(v)) % 2) > .5
    ch = a**.7*(.55+.45*np.where(d, b, -b*.6)); tr = b**.7*(.55+.45*np.where(d, -a*.6, a)); return np.maximum(ch, tr), ch > tr


def ecrit(nom, dossier, alb, h, taille, ao, rug, moyenne):
    """h en metres, taille du carreau en metres ; albedo ramene a une moyenne lineaire donnee."""
    pas = taille/N; gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*pas); gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))/(2*pas); n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    alb = np.clip(alb*(moyenne/alb.mean((0, 1)).mean()), 0, 1); s = np.where(alb < .0031308, alb*12.92, 1.055*np.maximum(alb, 1e-6)**(1/2.4)-.055)
    d = Path(dossier)/nom; d.mkdir(parents=True, exist_ok=True); m = np.stack([ao, rug, 0*ao], -1)
    for suf, im in (('diff', s), ('nor_gl', n*.5+.5), ('arm', m)): Image.fromarray((np.clip(im, 0, 1)*255+.5).astype(np.uint8)).save(d/f'{nom}_{suf}_2k.jpg', quality=93)
    print(nom, 'pente moyenne', np.hypot(gx, gy).mean().round(2))


def froisse(f0):
    """Plis casses : aretes vives entre facettes molles."""
    a, b = flou(f0, .45), flou(f0*2.3, .45); return 1-np.minimum(np.abs(a)*.8, 1)+.4*(1-np.minimum(np.abs(b)*.8, 1))


def couverture(D):
    """Laine foulee, bandes tissees vers un bout, bouloches, taches et une reprise au fil clair. Carreau de 1,6 m."""
    w, _ = tissage(300, .8); f = froisse(9); feutre = flou(260, .5); boul = np.maximum(flou(150, .35)-2., 0); tache = monte(-.1, 2., nuage(3)); use = monte(.3, 2.2, nuage(5))
    c = np.ones((N, N, 3))*[.42, .39, .34]; c *= (1+.13*flou(60, .9, (.08, 1.))+.07*feutre)[..., None]
    bord = Y+.0009*flou(7)+.0004*flou(120)
    for y0, l, t in ((.10, .034, (.13, .085, .07)), (.155, .012, (.52, .48, .4)), (.185, .012, (.13, .085, .07)), (.80, .034, (.13, .085, .07)), (.855, .012, (.52, .48, .4))):
        k = (monte(l/2+.0025, l/2, np.abs(bord-y0))*.88)[..., None]; c = c*(1-k)+np.array(t)*(1+.15*feutre)[..., None]*k
    c *= (1-.62*tache[..., None]*[.8, .95, 1.])*(1+.3*use[..., None])*(.62+.5*w)[..., None]; c += .09*np.minimum(boul, 1)[..., None]
    h = .0007*w+.0055*f+.0004*feutre+.0012*np.minimum(boul, 1.5)
    for x, y, lx, ly in ((.33, .52, .045, .035), (.72, .30, .03, .045)):   # reprises
        k = monte(1.05, .95, np.maximum(np.abs(X-x)/lx, np.abs(Y-y)/ly)+.05*flou(40)); r = np.abs(np.sin(np.pi*X*190))*.5+np.abs(np.sin(np.pi*Y*190))*.5; c = c*(1-k[..., None])+(np.array([.36, .27, .17])*(.45+.8*r)[..., None])*k[..., None]; h += k*(.0016+.0009*r)
    ecrit('couverture', D, c, h, 1.6, np.clip(.55+.2*w+.22*(1.2-f), 0, 1), np.ones((N, N)), .19)


def jute(D):
    """Toile de sac : gros fils inegaux, brins de paille qui percent, auréoles d'humidite. Carreau de 0,8 m."""
    w, ch = tissage(150, 1.3); f = froisse(5); fil = np.where(ch, flou(130, .8, (1, .04)), flou(130, .8, (.04, 1))); humide = nuage(2.4); bord = np.exp(-((humide-.65)/.1)**2); mouille = monte(-.4, 1.9, humide)
    c = np.ones((N, N, 3))*[.40, .30, .185]; c *= (1+.2*fil)[..., None]*(.28+.95*w)[..., None]*(1-.26*mouille-.05*bord)[..., None]*(1-.12*monte(-.6, 2., nuage(8)))[..., None]; h = .0011*w+.0065*f
    paille = np.zeros((N, N))
    for _ in range(420):
        x, y, a, l = g.random(), g.random(), g.random()*np.pi, g.uniform(.012, .035); t = np.arange(-l*N, l*N, .5)
        for o in (-1.5, -.5, .5, 1.5): paille[(y*N+t*np.sin(a)+o*np.cos(a)).astype(int) % N, (x*N+t*np.cos(a)-o*np.sin(a)+3*np.sin(t/40)).astype(int) % N] = 1-.2*abs(o)
    c = c*(1-paille[..., None])+np.array([.62, .5, .27])*paille[..., None]; h += .0014*paille
    ecrit('jute', D, c, h, .8, np.clip(.4+.45*w+.12*(1.2-f), 0, 1), np.ones((N, N)), .17)


def toison(D):
    """Laine sur pied : meches bouclees serrees, suint sombre au fond, brins de foin. Carreau de 0,6 m."""
    k = 21; i, j = np.meshgrid(np.arange(k), np.arange(k)); P = (np.stack([i.ravel()+.5, j.ravel()+.5], 1)+g.uniform(-.42, .42, (k*k, 2)))/k; T = np.concatenate([P+[a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    u, v = X+.006*flou(26), Y+.006*flou(26); d, q = cKDTree(T).query(np.stack([u.ravel(), v.ravel()], 1), k=2, workers=-1); d = d.reshape(N, N, 2)*k; q = q[:, 0].reshape(N, N); s = q % (k*k); ang = np.arctan2(v-T[q, 1], u-T[q, 0])
    ph = g.uniform(0, 6.28, k*k)[s]; sens = g.choice([-1, 1], k*k)[s]; bord = monte(0, .42, d[..., 1]-d[..., 0]); bouc = .5+.5*np.sin(sens*ang+ph+d[..., 0]*21+.5*flou(70)); fibre = flou(330, .4); ton = g.uniform(.72, 1.12, k*k)[s]
    c = np.array([.55, .49, .38])*(ton*(.42+.58*bord)*(.66+.42*bouc)*(1+.09*fibre))[..., None]; c = c*(1-.45*monte(0, 2., nuage(3))[..., None]*[.8, .95, 1.1])
    h = .007*bord*(1-.45*np.minimum(d[..., 0], 1))+.0026*bouc*bord+.0003*fibre
    ecrit('toison', D, c, h, .6, np.clip(.25+.55*bord+.2*bouc*bord, 0, 1), np.ones((N, N)), .24)


def armure(D):
    """Acier noirci, piqures et rouille en semis regulier : rien de plus large qu'un sixieme de carreau, la repetition ne se voit pas. Carreau de 2,6 m."""
    global g
    g = np.random.default_rng(1207); grain = flou(300, .5); voile = nuage(9); rou = nuage(8); r = monte(.75, 1.5, rou+.18*flou(90)); lisere = np.exp(-((rou+.18*flou(90)-.7)/.16)**2); piq = monte(1.7, 2.5, flou(120, .35)); martel = flou(26, .35)
    ray = np.zeros((N, N))
    for _ in range(520):
        x, y, a, l = g.random(), g.random(), g.normal(.5, .5), g.exponential(.03)+.006; t = np.arange(-l*N, l*N, .5); f = (1-np.abs(t)/(l*N))*g.uniform(.3, 1); ray[(y*N+t*np.sin(a)).astype(int) % N, (x*N+t*np.cos(a)).astype(int) % N] = f
    c = np.array([.115, .118, .125])*(1+.22*voile+.08*grain+.08*martel)[..., None]; c = c*(1-ray[..., None])+np.array([.34, .34, .35])*ray[..., None]
    c = c*(1-.55*lisere)[..., None]; c = c*(1-r[..., None])+np.array([.17, .075, .032])*(1+.28*grain+.2*voile)[..., None]*r[..., None]; c *= (1-.6*piq)[..., None]
    h = .0035*martel*.5+.0009*r*(1+.5*grain)-.0016*piq-.0006*ray
    ecrit('armure', D, np.maximum(c, .004), h, 2.6, np.clip(1-.45*piq-.2*lisere, 0, 1), np.clip(.46+.1*voile+.42*r+.2*piq-.15*ray, .2, 1), .115)
    p = Path(D)/'armure'/'armure_arm_2k.jpg'; m = np.asarray(Image.open(p)).copy(); m[..., 2] = (np.clip(1-.9*r-.3*piq, 0, 1)*255).astype(np.uint8); Image.fromarray(m).save(p, quality=93)


def chaux(D):
    """Lait de chaux passe a la brosse, eraille et coule par la pluie. Carreau de 1,6 m."""
    global g
    g = np.random.default_rng(88); brosse = flou(60, .6, (.12, 1)); grain = flou(420, .5); use = monte(1.1, 1.9, nuage(7)); coule = monte(.4, 2.2, flou(14, .7, (1, .12))); fente = np.exp(-(np.abs(flou(5, .5))/.012)**1.2)
    c = np.array([.42, .4, .355])*(1+.05*brosse+.035*grain-.24*coule)[..., None]; c = c*(1-.55*use)[..., None]*(1-.5*fente)[..., None]
    ecrit('chaux', D, c, .0006*brosse+.0002*grain-.0014*use-.0012*fente, 1.6, 1-.3*fente-.15*use, np.ones((N, N)), .34)


def cellules(k, vague, larg=1.):
    """Voronoi raccordable de k x k cellules : distance au joint (en cellules) et ton propre a chaque cellule."""
    i, j = np.meshgrid(np.arange(k), np.arange(k)); P = (np.stack([i.ravel()+.5, j.ravel()+.5], 1)+g.uniform(-.45, .45, (k*k, 2)))/k; T = np.concatenate([P+[a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    u, v = X+vague*flou(k*.5), Y+vague*flou(k*.5); d, q = cKDTree(T).query(np.stack([u.ravel(), v.ravel()], 1), k=2, workers=2); d = d.reshape(N, N, 2)*k; return d[..., 1]-d[..., 0], g.uniform(0, 1, k*k)[q[:, 0].reshape(N, N) % (k*k)]


def graine(s):
    global g
    g = np.random.default_rng(s)


def cire(D):
    """Suif jauni : coulures dans la hauteur, bulles, poussiere collee et noir de fumee. Carreau de 0,3 m."""
    graine(611); coule = flou(2.2, .5, (.1, 1)); fin = flou(9, .5, (.12, 1)); gras = nuage(4); suie = .7*monte(.6, 2.8, nuage(3)); poudre = monte(1.5, 2.4, flou(170, .4)); bulle = monte(2.1, 2.8, flou(75, .3)); ride = 1-np.minimum(np.abs(coule)*1.5, 1)
    c = np.array([.60, .50, .31])*(1+.07*gras+.05*coule)[..., None]; c = c*(1-.30*ride[..., None]*[.6, .85, 1.1]); c = c*(1-suie[..., None])+np.array([.17, .125, .08])*suie[..., None]; c *= (1-.55*poudre-.25*bulle)[..., None]
    ecrit('cire', D, np.maximum(c, .01), 0.0007*np.tanh(coule)+.0001*fin-.0006*bulle+.0002*gras, .3, np.clip(1-.35*ride-.2*bulle, 0, 1), np.clip(.40+.06*gras+.45*suie+.3*poudre, .25, 1), .36)


def poterie(D):
    """Terre cuite montee au tour : stries horizontales des doigts, gros grain, coup de feu noir, email ecaille, eclats clairs. Carreau de 0,5 m."""
    graine(612); strie = flou(3, .45, (1, .06)); fine = flou(9, .5, (1, .045)); grain = flou(420, .5); pierre = monte(2., 2.7, flou(200, .35)); feu = monte(-.1, 1.5, nuage(3)); eclat = monte(1.95, 2.05, nuage(7)); email = monte(-.10, .10, nuage(2.6)+.12*flou(20, .5, (.35, 1))); trait = np.exp(-((nuage(2.2))/.02)**2)
    c = np.array([.265, .195, .145])*(1+.018*strie+.012*fine+.13*grain)[..., None]; c = c*(1-.24*email[..., None]*[.62, .8, 1.]); c = c*(1-.5*feu)[..., None]; c = c*(1-pierre[..., None])+np.array([.42, .36, .29])*pierre[..., None]; c = c*(1-eclat[..., None])+np.array([.46, .27, .17])*(1+.15*grain)[..., None]*eclat[..., None]
    h = .00022*strie+.00005*fine+.00014*grain*(1-.5*email)-.0011*eclat+.0002*pierre
    ecrit('poterie', D, np.maximum(c, .008), h, .5, np.clip(1-.3*eclat-.12*np.maximum(-strie, 0), 0, 1), np.clip(.92-.22*email*(1-eclat)+.05*grain, .28, 1), .13)


def cuir(D):
    """Cuir tanne a l'ecorce : grain de peau, plis d'usage, aretes blanchies, taches d'eau. Carreau de 0,6 m."""
    graine(613); b1, t1 = cellules(170, .0009); b2, _ = cellules(46, .004); grain = monte(0, .30, b1); gros = monte(0, .16, b2); pli = froisse(4); use = monte(.55, 1.25, pli+.18*nuage(9)); tache = nuage(2.6); eau = np.exp(-((tache-.8)/.09)**2); ray = monte(2.1, 2.9, flou(8, .4, (.05, 1))+.8*flou(8, .4, (1, .05)))
    c = np.array([.20, .105, .055])*((.55+.45*grain)*(.78+.22*gros)*(.88+.24*t1))[..., None]; c = c*(1+.18*nuage(5)-.35*eau-.32*monte(.7, 1.1, tache))[..., None]; k = (.34*use*grain+.4*ray)[..., None]; c = c*(1-k)+np.array([.36, .235, .15])*k
    ecrit('cuir', D, np.maximum(c, .006), .00033*grain+.0005*gros+.0022*pli-.0003*ray, .6, np.clip(.45+.35*grain+.2*gros, 0, 1), np.clip(.70-.16*use+.12*(1-grain)+.05*tache, .35, 1), .10)


def paille(D):
    """Tiges couchees dans la longueur : cannelures, noeuds, pourriture grise. Carreau de 0,5 m, tiges de 5 mm."""
    graine(614); n = 100; x = X*n+.22*flou(4, .5, (.3, 1)); k = np.floor(x).astype(int) % n; f = x-np.floor(x); rond = np.sqrt(np.clip(1-(2*f-1)**2, 0, 1)); ton = g.uniform(.5, 1.18, n)[k]; gris = g.uniform(0, 1, n)[k]**2; canne = flou(40, .5, (.05, 1)); dy = np.abs((Y+g.uniform(0, 1, n)[k]) % (1/3)-1/6); noeud = np.exp(-(dy/.006)**2); casse = np.exp(-(np.abs(dy-.09)/.0025)**2)*(gris > .45); moisi = monte(.5, 1.7, nuage(6))
    c = np.array([.56, .43, .20])*ton[..., None]*(1-gris[..., None]*.5)+np.array([.26, .235, .19])*(gris*.5)[..., None]; c = c*((.30+.70*rond)*(1+.12*canne)*(1-.45*noeud-.5*casse))[..., None]; c = c*(1-.55*moisi[..., None]*[.75, .85, 1.])
    ecrit('paille', D, np.maximum(c, .01), .0022*rond+.00012*canne+.0005*noeud-.0006*casse, .5, np.clip(.35+.65*rond, 0, 1), np.clip(.62+.25*moisi+.1*gris, 0, 1), .20)


def lin(D):
    """Toile de lin filee main : fils inegaux et boutons, plis ecrases, jaunissure, taches rousses. Carreau de 0,6 m."""
    graine(615); w, ch = tissage(210, 1.0); fil = np.where(ch, flou(60, .7, (.02, 1)), flou(60, .7, (1, .02))); bouton = np.maximum(monte(2.2, 3., flou(12, .4, (.05, 1))), monte(2.2, 3., flou(12, .4, (1, .05)))); f = froisse(4); jaune = monte(-1.2, 2.2, nuage(2)); t = nuage(2.2); roux = monte(1.55, 2.1, t); bord = np.exp(-((t-1.5)/.06)**2); gris = monte(-.6, 3., nuage(3))
    c = np.array([.60, .555, .46])*(1+.12*fil)[..., None]*(.50+.62*w)[..., None]; c = c*(1-jaune[..., None]*[.07, .13, .25]); c = c*(1-(.16*roux+.22*bord)[..., None]*[.65, 1., 1.25]); c = c*(1-.24*gris)[..., None]; c = c*(1+.12*bouton)[..., None]
    ecrit('lin', D, np.maximum(c, .01), .0005*w+.0004*bouton+.0026*f, .6, np.clip(.55+.3*w+.15*(1.2-f), 0, 1), np.ones((N, N)), .33)


def pain(D):
    """Croute de miche noire : craquelures, farine dans les creux, brulures, moisissure. Carreau de 0,5 m."""
    graine(616); b1, t1 = cellules(17, .012); b2, _ = cellules(60, .003); fente = np.exp(-(b1/.07)**2)*monte(-.3, .7, nuage(4)); craq = np.exp(-(b2/.14)**2); farine = monte(.1, 1.5, nuage(5)+.4*flou(150)); brule = .7*monte(0, 2.4, nuage(3)); grain = flou(260, .5); moisi = .5*monte(1.7, 2.6, nuage(6))
    c = np.array([.36, .20, .095])*(1+.10*grain+.25*(t1-.5))[..., None]; c = c*(1-.62*brule-.22*craq)[..., None]; c = c*(1-.85*fente[..., None])+np.array([.52, .39, .235])*(.75*fente)[..., None]; k = (.42*farine*(1-.5*brule))[..., None]; c = c*(1-k)+np.array([.60, .56, .49])*k; k = (.7*moisi)[..., None]; c = c*(1-k)+np.array([.27, .33, .27])*k
    ecrit('pain', D, np.maximum(c, .01), -.0022*fente-.0004*craq+.0004*grain+.0012*nuage(8), .5, np.clip(1-.5*fente-.25*craq, 0, 1), np.clip(.8+.15*farine-.2*brule, .5, 1), .17)


def parchemin(D):
    """Peau grattee : veines, pores, cocarde rousse d'humidite, crasse des doigts. Carreau de 0,4 m."""
    graine(617); veine = np.exp(-(np.abs(flou(5, .45))/.05)**1.2); pore = monte(1.7, 2.6, flou(230, .35)); t = nuage(2.8); humide = np.exp(-((t-.9)/.06)**2); pique = monte(1.75, 2.1, nuage(14)); grasse = monte(0, 2., nuage(4)); fibre = flou(30, .5, (.1, 1)); plis = froisse(3)
    c = np.array([.62, .53, .36])*(1+.05*nuage(6)+.03*fibre)[..., None]; c = c*(1-.16*veine[..., None]*[.5, .8, 1.2]); c = c*(1-(.34*humide+.16*monte(.9, 1.1, t))[..., None]*[.55, .95, 1.3]); c = c*(1-.5*pique[..., None]*[.6, .95, 1.2]); c = c*(1-.30*grasse-.18*pore)[..., None]
    ecrit('parchemin', D, np.maximum(c, .01), .0003*veine+.00012*fibre+.0024*plis-.0001*pore, .4, np.clip(1-.2*pore, 0, 1), np.clip(.80-.2*grasse, .5, 1), .42)


for f in (couverture, jute, toison, armure, chaux, cire, poterie, cuir, paille, lin, pain, parchemin):
    if len(sys.argv) < 3 or f.__name__ in sys.argv[2:]: f(sys.argv[1])
