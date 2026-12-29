"""Machine de l'Ignis, salle ronde du Mechanarium. python ignis_machine.py <s_ignis.vmsh> <r_ignis.json> [coeur.npz]
Repere de la machine : u vers la porte (est), v nord, z haut, origine a l'aplomb du coeur ; la scene est decalee de CENTRE.
Roues a developpante, module 0,18 et 0,20 ; couronne a chevilles et lanterne pour le renvoi d'angle."""
import json, sys
import numpy as np
from forme import Lot, Piece, UP, bruit, fbm, lisse, rot, vers

V = lambda *a: np.array(a, float)
unit = lambda d: d/np.linalg.norm(d)
CENTRE, HAUT = V(-39, 82, 0), 10.                     # centre de la salle, hauteur du centre du coeur
SALLE, FOSSE, FOND = 12.6, 7.9, -8.                   # salle de mechanarium.ignis_salle : rayon du mur, vide central, dallage du fond
SEUIL = 11.29                                         # la coursive s'arrete au dallage de la porte
COEUR = V([0, -1, 0], [1, 0, 0], [0, 0, 1])           # coeur (-y devant) vers machine (u devant)
VAISSEAUX = {  # repere du coeur : axe, rayon au depart et a la coupe, profondeur percee
    'aorte': ([(-.35, -.25, 1.3), (-.62, -.50, 2.35), (-.45, -.25, 3.05), (.10, .20, 3.38), (.60, .75, 3.18), (.95, 1.22, 2.88)], .70, .58, 1.0),
    'aorte1': ([(-.50, -.32, 3.2), (-.64, -.36, 3.80)], .25, .22, .4), 'aorte2': ([(-.12, .02, 3.4), (-.14, .04, 3.92)], .19, .17, .4), 'aorte3': ([(.32, .42, 3.4), (.42, .46, 3.86)], .22, .19, .4),
    'pulmonaire': ([(.32, -1.12, 1.4), (.72, -1.12, 2.10), (.98, -1.50, 2.52), (1.16, -2.05, 2.48)], .68, .62, 1.1),
    'cave_haute': ([(-1.65, .55, 2.0), (-1.76, .60, 2.75), (-1.86, .60, 3.35)], .50, .44, .6), 'cave_basse': ([(-1.75, .85, .1), (-1.86, .95, -.70), (-1.90, .95, -1.30)], .54, .48, .6),
    'veine1': ([(-1.0, 1.95, 1.55), (-1.75, 2.45, 1.70)], .32, .28, .5), 'veine2': ([(-1.0, 2.0, .80), (-1.70, 2.50, .72)], .30, .27, .5),
    'veine3': ([(2.0, 1.75, 1.15), (2.72, 2.12, 1.22)], .32, .28, .5), 'veine4': ([(1.9, 1.75, .55), (2.60, 2.15, .42)], .29, .26, .5)}
CROCS = [(-2.45, -.35, 1.98), (2.10, .58, 2.05), (.0, 2.12, 2.0)]   # la ou la chair est percee, repere du coeur
OEIL = .90                                            # hauteur de l'oeil au-dessus du point perce
ANNEAU, U_ANNEAU = 4.62, -1.80                        # rayon moyen et plan du bati
U1, U2 = -4.9, -3.4                                   # plans des deux trains de roues
U_COL, V_COL = -6.3, 4.0                              # colonnes
PLAFOND = 22.                                         # dessous des poutres maitresses
PETIT = .056                                          # rayon sous lequel un rivet se reduit a un cone
rng = np.random.default_rng(431)


def au_coeur(p): return np.atleast_2d(np.asarray(p, float))@COEUR.T+V(0, 0, HAUT)


# ------------------------------------------------------------------ outils
def catmull(P, n):
    P = np.asarray(P, float); Q = np.r_[[2*P[0]-P[1]], P, [2*P[-1]-P[-2]]]; t = np.linspace(0, len(P)-1-1e-9, n); i = t.astype(int); u = (t-i)[:, None]
    a, b, c, d = Q[i], Q[i+1], Q[i+2], Q[i+3]; return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3)


def tangentes(C):
    t = np.gradient(C, axis=0); return t/(np.linalg.norm(t, axis=1, keepdims=True)+1e-12)


def reperes(C):
    """Transport parallele : (x, y, t) par point."""
    t = tangentes(C); x = np.cross(t[0], UP if abs(t[0][2]) < .9 else V(1, 0, 0)); X = []
    for d in t: x = unit(x-d*(x@d)); X.append(x)
    X = np.array(X); return X, np.cross(t, X), t


def tube(p, C, r, k=12, bouts=True, envers=False):
    """Barre ronde balayee ; r scalaire ou par point."""
    C = np.asarray(C, float); X, Y, _ = reperes(C); r = np.broadcast_to(np.asarray(r, float), len(C)); a = np.linspace(0, 2*np.pi, k, endpoint=False); P = C[:, None]+(np.cos(a)[None, :, None]*X[:, None]+np.sin(a)[None, :, None]*Y[:, None])*r[:, None, None]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; U = np.stack(np.broadcast_arrays(np.linspace(0, 2*np.pi*r.mean(), k+1)[None], l[:, None]), -1); p.grille(P, U, fv=True, envers=envers)
    if bouts:
        for e, s in ((0, 1), (-1, -1)): n = np.roll(P[e], -1, 0)[::s]; q = P[e][::s]; c = np.broadcast_to(C[e], (k, 3)); p.quads(np.stack([c, n, q, q], 1) if s > 0 else np.stack([c, n, q, q], 1))
    return P


def tour(p, a, b, prof, seg=24):
    """Piece tournee : profil (rayon, longueur depuis a) autour de l'axe ab."""
    p.plus(Piece().tourne((0, 0, 0), prof, seg).pose(vers(np.asarray(b, float)-a), a))


def arbre(p, a, b, r, seg=16):
    l = np.linalg.norm(np.asarray(b, float)-a); c = r*.12; tour(p, a, b, [(0, 0), (r-c, 0), (r, c), (r, l-c), (r-c, l), (0, l)], seg)


def rivets(p, C, N, r=.05, k=6):
    """Tetes de rivets bombees ; sous PETIT, un simple cone lisse suffit."""
    a = np.linspace(0, 2*np.pi, k, endpoint=False); j = np.roll(np.arange(k), -1)
    for c, n in zip(np.atleast_2d(C), np.broadcast_to(np.atleast_2d(N), np.atleast_2d(C).shape)):
        R = vers(n); K = np.stack([np.cos(a), np.sin(a), 0*a], 1)@R.T; b, m, h = c+K*r-n*.012, c+K*r*.62+n*r*.5, np.repeat(c[None]+n*r*.62, k, 0)
        if r < PETIT: p.quads(np.stack([h, b, b[j], b[j]], 1)); continue
        p.quads(np.stack([b, b[j], m[j], m], 1)); p.quads(np.stack([h, m, m[j], m[j]], 1))


def boulons(p, c, n, R, k, r=.05, dep=0.):
    """Cercle de k ecrous a six pans autour de c, normale n."""
    B = vers(n)
    for q in np.arange(k)*2*np.pi/k+dep: o = c+(B[:, 0]*np.cos(q)+B[:, 1]*np.sin(q))*R; tour(p, o, o+n, [(r, -.01), (r, r*.7), (0, r*.85)], 6)


def plat(p, C, S, w, e, dec=0., tourne=None):
    """Fer plat balaye : S direction de la largeur, w largeur (par point), e epaisseur, dec decalage vers l'exterieur."""
    C = np.asarray(C, float); t = tangentes(C); S = np.broadcast_to(S, C.shape); S = S-t*(S*t).sum(1)[:, None]; S = S/np.linalg.norm(S, axis=1)[:, None]; N = np.cross(t, S)
    if tourne is not None: c, s = np.cos(tourne)[:, None], np.sin(tourne)[:, None]; S, N = S*c+N*s, N*c-S*s
    w = np.broadcast_to(np.asarray(w, float), len(C)); b = min(e*.3, .02); K = [(-1, -1, 1, 0), (1, -1, -1, 0), (1, -1, 0, 1), (1, 1, 0, -1), (1, 1, -1, 0), (-1, 1, 1, 0), (-1, 1, 0, -1), (-1, -1, 0, 1)]
    P = np.stack([C+S*(x*w/2+bx*b)[:, None]+N*(y*e/2+by*b+dec) for x, y, bx, by in K], 1); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; m = w.mean(); per = np.r_[0, np.cumsum([m, b, e, b, m, b, e, b])]
    p.grille(P, np.stack(np.broadcast_arrays(per[None], l[:, None]), -1), fv=True, envers=True)
    for i, inv in ((0, False), (-1, True)): q = P[i] if not inv else P[i][::-1]; p.quads([[q[0], q[1], q[2], q[7]], [q[7], q[2], q[3], q[6]], [q[6], q[3], q[4], q[5]]])
    return S, N


def naissance(z):
    """Rayon interieur de la voute de la salle a la hauteur z ; l'epaisseur de .5 cache un bout de poutre."""
    return SALLE-(SALLE-2.8)*(1-np.sqrt(1-((z-20)/7.5)**2))


def poutrelle(p, riv, a, b, h, w, h2=None):
    """Poutre en I rivee, ame verticale ; h2 hauteur au bout b."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b-a); d = (b-a)/L; s = unit(np.cross(UP, d)); n = max(2, int(L/1.5)+1); t = np.linspace(0, 1, n)[:, None]; C = a+(b-a)*t; H = (h+((h2 or h)-h)*t[:, 0]**1.6); z = V(0, 0, 1)
    for sg in (-1, 1): plat(p, C+z*(sg*H/2)[:, None], s, w, .05)
    for i in range(n-1): q = [C[i]-z*H[i]/2, C[i+1]-z*H[i+1]/2, C[i+1]+z*H[i+1]/2, C[i]+z*H[i]/2]; p.quads([[x-s*.025 for x in q], [x+s*.025 for x in q[::-1]]])
    m = int(L/.62)+1; u = (np.arange(m)+.5)/m; c = a+(b-a)*u[:, None]; hh = np.interp(u, t[:, 0], H)
    for sg in (-1, 1):
        for q in (-1, 1): rivets(riv, c+z*(sg*(hh/2-.10))[:, None]+s*q*.026, s*q, .032, 5)


# ------------------------------------------------------------------ roues
def developpante(z, m, jeu=.035):
    """Contour ferme d'une roue de z dents : (rayon, angle), dent centree a l'angle 0."""
    R = m*z/2; al = np.radians(20); rb = R*np.cos(al); inv = lambda x: np.tan(x)-x; r = np.array([max(rb, R-1.22*m), R-.1*m, R+.5*m, R+.95*m])
    psi = np.pi/(2*z)*(1-jeu*2)+inv(al)-inv(np.arccos(np.clip(rb/r, -1, 1))); pied = (R-1.22*m, psi[0]+.06*np.pi/z); fl = [pied]+list(zip(r, psi)); D = [(q, -a) for q, a in fl]+[(q, a) for q, a in fl[::-1]]
    return np.array([(q, a+k*2*np.pi/z) for k in range(z) for q, a in D])


class Roue:
    """Roue dentee d'axe u : centre (v, z), plan, phase d'une dent."""
    def __init__(self, nom, u, c, z, m, phase=0.): self.nom, self.u, self.c, self.z, self.m, self.phase, self.R = nom, u, V(*c), z, m, phase, z*m/2

    def engrene(self, nom, z, v, bas=True):
        """Roue voisine dont l'axe est a l'abscisse v ; phase calee dent dans creux."""
        d = self.R+z*self.m/2; h = np.sqrt(d*d-(v-self.c[0])**2); c = V(v, self.c[1]+(-h if bas else h)); e = c-self.c; b = np.arctan2(e[1], e[0]); p = 2*np.pi/self.z; s = self.R*((self.phase-b+p/2) % p-p/2); r = z*self.m/2
        return Roue(nom, self.u, c, z, self.m, b+np.pi-(s+np.pi*self.m/2)/r)

    def contour(self, a=0.): q = developpante(self.z, self.m); return self.c+q[:, :1]*np.stack([np.cos(q[:, 1]+self.phase+a), np.sin(q[:, 1]+self.phase+a)], 1)
    def au(self, r, a, u=0.): return np.stack(np.broadcast_arrays(self.u+u, self.c[0]+r*np.cos(a), self.c[1]+r*np.sin(a)), -1)


def couronne(p, W, ep, ri):
    """Jante dentee : dents a developpante, aretes abattues, alesage."""
    q = developpante(W.z, W.m); r, a = q[:, 0], q[:, 1]+W.phase; b = .05*ep; rc = np.where(r > W.R, r-b, r); A = [(0*r+ri, -ep/2), (rc, -ep/2), (r, -ep/2+b), (r, ep/2-b), (rc, ep/2), (0*r+ri, ep/2)]
    P = np.stack([W.au(x, a, y) for x, y in A], 1); C = np.r_[P[:, 2], P[:1, 2]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]*.6; h = W.R-ri; s = np.array([0, h, h+b, h+ep, h+ep+b, 2*h+ep, 2*h+2*ep]); p.grille(P, np.stack(np.broadcast_arrays(l[:, None], s[None, :-1]), -1), fu=True)


def rayons(p, W, n, r0, r1, l0, l1, ep, galbe=.22, dep=.2):
    """Rayons de fonte a nervure, galbes, larges au moyeu."""
    for k in range(n):
        t = np.linspace(0, 1, 7); r = r0+(r1-r0)*t; a = k*2*np.pi/n+dep+galbe*np.sin(np.pi*t); C = W.au(r, a); w = (l0+(l1-l0)*t)*(1-.30*np.sin(np.pi*t)); plat(p, C, tangentes(C)@rot((1, 0, 0), np.pi/2).T, w, ep*.42); plat(p, C, V(1, 0, 0), ep*(1.05-.25*np.sin(np.pi*t)), w.mean()*.26)


def roue(L, W, ep, nr, dents, corps, jante=.13, moyeu=.17, galbe=.22, manque=()):
    """Grande roue : couronne dentee rapportee sur un corps de fonte, boulons au joint, moyeu frette."""
    o = f'Ignis_roue_{W.nom}'; d, c = L(o+'_dents', dents), L(o+'_corps', corps); ri = W.R-1.22*W.m-jante*W.R*.45; couronne(d, W, ep, ri); X = V(1, 0, 0); m0 = W.au(0, 0)
    rj = ri-jante*W.R*.55; n = max(32, int(W.R*16)); a = np.linspace(0, 2*np.pi, n, endpoint=False); e = ep*.34; A = [(rj, -ep*.62), (rj+.07*W.R**.5, -ep*.62), (rj+.09*W.R**.5, -e), (ri+.10, -e-.0), (ri+.10, e), (rj+.09*W.R**.5, e), (rj+.07*W.R**.5, ep*.62), (rj, ep*.62)]
    E = [(x, np.sign(y)*(ep/2+.03) if x > ri else y) for x, y in A]; P = np.stack([W.au(np.full(n, x), a, y) for x, y in E], 1); K = np.array(E+E[:1]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; c.grille(P, np.stack(np.broadcast_arrays((np.arange(n+1)*2*np.pi*W.R/n)[:, None], s[None]), -1), fu=True, fv=True)
    k = max(10, int(W.R*7)); q = (np.arange(k)+.5)*2*np.pi/k; r = min(.055, .022*W.R**.5+.012)
    for sg in (-1, 1): rivets(d, W.au(np.full(k, ri+.052), q, sg*(ep/2+.03)), X*sg, r)
    if nr: rayons(c, W, nr, W.R*moyeu*.8, rj+.03, .42*W.R**.5*.62, .30*W.R**.5*.55, ep, galbe)
    else: tour(c, m0-X*ep*.18, m0+X*ep*.18, [(0, 0), (rj+.02, 0), (rj+.02, ep*.36), (0, ep*.36)], 40)
    h = W.R*moyeu; l = ep*1.7; tour(c, m0-X*l/2, m0+X*l/2, [(0, 0), (h*.72, 0), (h*.80, .03), (h*.80, l*.16), (h, l*.22), (h, l*.78), (h*.80, l*.84), (h*.80, l-.03), (h*.72, l), (0, l)], 24)
    if nr: B = [m0+X*sg*l*.28 for sg in (-1, 1)]; [boulons(d, b, X*sg, h*.62, 6, .045) for b, sg in ((m0+X*(l/2), 1),)]


def train():
    """Les sept roues ; chaque phase decoule de la precedente."""
    I = Roue('relais', U1, (0, 16.6), 30, .18, np.pi/2); g1 = I.engrene('grande', 50, -6.0); g2 = I.engrene('nord', 40, 5.6); g3 = g2.engrene('nord_basse', 30, 7.2); g4 = g1.engrene('pignon', 17, -7.8)
    g5 = Roue('sud', U2, g4.c, 30, .20, .05); g6 = g5.engrene('fosse', 45, -1.5); g7 = g6.engrene('manivelle', 22, 4.7, False); return dict(I=I, G1=g1, G2=g2, G3=g3, G4=g4, G5=g5, G6=g6, G7=g7)


def palier(L, u, v, z, r):
    """Palier a chapeau : semelle, corps, chapeau boulonne, coussinet de laiton ; pose sur z - 2,2 r."""
    f, la = L('Ignis_paliers', 'fer'), L('Ignis_coussinets', 'laiton vieux'); X = V(1, 0, 0); c = V(u, v, z); e = .34; a = np.linspace(0, np.pi, 11); R = r*1.75; h = 2.2*r
    O = np.r_[[(-2.9*r, -h), (2.9*r, -h), (2.9*r, -h*.62), (R*1.02, -h*.46), (R*1.02, 0)], np.stack([R*np.cos(a), R*np.sin(a)], 1)[1:-1], [(-R*1.02, 0), (-R*1.02, -h*.46), (-2.9*r, -h*.62)]]; b = .025
    P = np.stack([np.c_[np.full(len(O), u+x), v+O[:, 0]*k, z+O[:, 1]*k] for x, k in ((-e/2, 1-b), (-e/2+b, 1), (e/2-b, 1), (e/2, 1-b))], 1); f.grille(P, fu=True)
    for i, s in ((0, -1), (3, 1)): q = P[:, i]; j = np.roll(np.arange(len(q)), -1); m = np.repeat(c[None]+X*s*e/2, len(q), 0); f.quads(np.stack([m, q, q[j], q[j]] if s > 0 else [m, q[j], q, q], 1))
    tour(la, c-X*(e/2+.05), c+X*(e/2+.05), [(r*1.02, 0), (r*1.34, 0), (r*1.34, e+.10), (r*1.02, e+.10)], 24)
    for s in (-1, 1): o = c+V(0, s*2.35*r, -h*.62); boulons(f, o, UP, 0, 1, .06); o = c+V(0, s*R*.80, R*.52); boulons(f, o, UP, 0, 1, .05)


def lanterne(L, T):
    """Renvoi d'angle : la roue de relais mene une lanterne, qui pousse les chevilles d'une couronne d'axe vertical."""
    f, la = L('Ignis_lanterne', 'fer'), L('Ignis_lanterne', 'laiton vieux'); c = V(-R_COUR, 0, T['I'].c[1]); X = V(1, 0, 0); r = R_COUR*FUSEAUX/CHEVILLES
    for s in (-1, 1): o = c+X*s*.46; tour(f, o-X*.05, o+X*.05, [(0, 0), (r+.13, 0), (r+.15, .02), (r+.15, .08), (r+.13, .10), (0, .10)], 36)
    for k in range(FUSEAUX): a = np.pi/2+(k+.5)*2*np.pi/FUSEAUX; o = c+V(0, np.cos(a), np.sin(a))*r; arbre(la, o-X*.50, o+X*.50, .085, 10)


R_COUR, CHEVILLES, FUSEAUX = 3.9, 48, 10
Z_COUR = 17.95                                        # milieu de la couronne


def roue_couronne(L):
    """Roue horizontale a chevilles, bois cercle de fer, au-dessus du coeur."""
    b, f, la = L('Ignis_couronne', 'bois'), L('Ignis_couronne', 'fer'), L('Ignis_couronne', 'laiton vieux'); n = 72; a = np.linspace(0, 2*np.pi, n, endpoint=False); cs = np.stack([np.cos(a), np.sin(a), 0*a], 1); a2 = np.linspace(0, 2*np.pi, 13)[:-1]
    def anneau(p, r0, r1, z0, z1, c=.025): A = [(r0, z0+c), (r0+c, z0), (r1-c, z0), (r1, z0+c), (r1, z1-c), (r1-c, z1), (r0+c, z1), (r0, z1-c)]; P = np.stack([cs*r+UP*(Z_COUR+z) for r, z in A], 1); K = np.array(A+A[:1]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; p.grille(P, np.stack(np.broadcast_arrays(s[None], (np.arange(n+1)*2*np.pi*r1/n)[:, None]), -1), fu=True, fv=True, envers=True)
    anneau(b, 3.55, 4.18, -.20, .20); anneau(f, 4.19, 4.25, -.14, .14); anneau(f, 3.47, 3.54, -.14, .14)
    for k in range(CHEVILLES): q = np.pi+k*2*np.pi/CHEVILLES; o = V(R_COUR*np.cos(q), R_COUR*np.sin(q), Z_COUR); tour(la, o+UP*.24, o-UP*.80, [(.085, .20), (.085, .44), (.115, .46), (.115, .95), (0, 1.04)], 8)
    for k in range(7):
        q = k*2*np.pi/7+.24; t = np.linspace(.42, 3.52, 7); C = V(np.cos(q), np.sin(q), 0)*t[:, None]+UP*(Z_COUR+.02+.10*np.sin((t-.42)/3.1*np.pi))[:, None]; s = V(-np.sin(q), np.cos(q), 0); plat(b, C, s, np.linspace(.34, .24, 7), .20); plat(f, C+UP*.115, s, .10, .03); rivets(f, C[1:-1]+UP*.13, UP, .035)
    tour(f, V(0, 0, Z_COUR-.42), V(0, 0, Z_COUR+1), [(.12, 0), (.34, 0), (.38, .04), (.38, .16), (.58, .22), (.58, .62), (.38, .68), (.38, .80), (.30, .84), (.16, .84)], 32); arbre(f, V(0, 0, Z_COUR-.30), V(0, 0, PLAFOND+.3), .16, 18)
    tour(f, V(0, 0, PLAFOND-.42), V(0, 0, PLAFOND), [(.17, 0), (.40, 0), (.44, .04), (.44, .26), (.62, .30), (.62, .40), (0, .40)], 24); boulons(f, V(0, 0, PLAFOND-.12), -UP, .53, 6, .045)


def axes(L, T):
    """Arbres horizontaux : un palier sur les poutres du plan des colonnes, un autre scelle dans le mur."""
    f = L('Ignis_arbres', 'acier sombre')
    for noms, av, r in ((('I',), -3.30, .22), (('G1',), U1+.62, .30), (('G2',), U1+.55, .24), (('G3',), U1+.50, .20), (('G4', 'G5'), U2+.55, .26), (('G6',), U2+.62, .30), (('G7',), U2+.40, .20)):
        c = T[noms[0]].c; mur = -np.sqrt(SALLE**2-c[0]**2); arbre(f, V(mur-.1, *c), V(av, *c), r, 20); palier(L, U_COL, *c, r); X = V(1, 0, 0); m = V(mur, *c)
        tour(L('Ignis_paliers', 'fer'), m-X*.25, m+X*.3, [(r*3, 0), (r*3, .30), (r*2.85, .36), (r*1.9, .40), (r*1.75, .62), (r*1.05, .66)], 24); boulons(L('Ignis_paliers', 'fer'), m+X*.11, X, r*2.45, 6, .05, .3)
    return f


# ------------------------------------------------------------------ bati
def colonne(p, u, v, z0, z1):
    """Colonne de fonte cannelee, base et chapiteau tournes, bagues aux assemblages."""
    n = 48; a = np.linspace(0, 2*np.pi, n, endpoint=False); Z = np.r_[z0+.75, np.arange(z0+3, z1-1, 2.4), z1-.62]; r = np.interp(Z, [z0, z1], [.37, .30]); c = 1-.075*(np.cos(a*12) < -.2); P = np.stack([np.outer(r, np.cos(a)*c)+u, np.outer(r, np.sin(a)*c)+v, np.repeat(Z[:, None], n, 1)], -1); p.grille(P, np.stack(np.broadcast_arrays(np.linspace(0, 2.2, n+1)[None], Z[:, None]), -1), fv=True, envers=True)
    p.tourne((u, v, z0), [(.72, 0), (.72, .22), (.66, .28), (.58, .32), (.62, .42), (.60, .50), (.48, .58), (.44, .70), (.36, .78)], 28); p.tourne((u, v, z1-.70), [(.30, 0), (.36, .05), (.36, .12), (.31, .17), (.36, .34), (.52, .52), (.56, .56), (.56, .70), (0, .70)], 28)
    for z in Z[1:-1]: p.tourne((u, v, z), [(.33, -.14), (.42, -.12), (.44, -.05), (.44, .05), (.42, .12), (.33, .14)], 24)


def charpente(L, T):
    """Deux colonnes, poutres rivees qui portent les paliers, plafond et longerons du bati."""
    p, r = L('Ignis_bati', 'acier sombre'), L('Ignis_bati_rivets', 'fer'); H = .55; mur = np.sqrt(SALLE**2-U_COL**2)+.15
    for s in (-1, 1): colonne(p, U_COL, s*V_COL, FOND, PLAFOND+.28)
    for nom, a, b, rr in (('I', -V_COL, V_COL, .22), ('G1', -mur, -V_COL, .30), ('G2', V_COL, mur, .24), ('G3', V_COL, mur, .20), ('G4', -mur, -V_COL, .26), ('G6', -V_COL, V_COL, .30), ('G7', V_COL, V_COL+1.7, .20)):
        z = T[nom].c[1]-2.2*rr-H/2-.025; poutrelle(p, r, V(U_COL, a, z), V(U_COL, b, z), H, .34)
        for v, s in ((a, 1), (b, -1)):
            if abs(abs(v)-V_COL) < .01: g = V(U_COL, v+s*.30, z); t = np.linspace(0, 1, 5); plat(p, g+np.stack([0*t, s*.75*t, -.95*(1-t)**1.3-.26], 1), V(1, 0, 0), .26, .06)
    z = PLAFOND+.28+.325; mur = np.sqrt(naissance(z-.13)**2-V_COL**2)
    for s in (-1, 1): poutrelle(p, r, V(-mur, s*V_COL, z), V(mur, s*V_COL, z), .60, .40)
    poutrelle(p, r, V(0, -naissance(PLAFOND-.2), PLAFOND+.02), V(0, naissance(PLAFOND-.2), PLAFOND+.02), .50, .40)


def anneau(L):
    """Couronne du bati en fonte : section en caisson nervure, huit joints boulonnes, tourillons et longerons au mur."""
    p, r = L('Ignis_anneau', 'fer'), L('Ignis_anneau_rivets', 'acier sombre'); n = 104; a = np.linspace(0, 2*np.pi, n, endpoint=False); d = np.stack([0*a, np.cos(a), np.sin(a)], 1); X = V(1, 0, 0); O = V(U_ANNEAU, 0, HAUT)
    A = [(-.24, -.26), (-.20, -.30), (.20, -.30), (.24, -.26), (.24, -.17), (.13, -.13), (.13, .13), (.24, .17), (.24, .26), (.20, .30), (-.20, .30), (-.24, .26), (-.24, .17), (-.13, .13), (-.13, -.13), (-.24, -.17)]
    P = np.stack([O+d*(ANNEAU+y)+X*x for x, y in A], 1); K = np.array(A+A[:1]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; p.grille(P, np.stack(np.broadcast_arrays((np.arange(n+1)*2*np.pi*ANNEAU/n)[:, None], s[None]), -1), fu=True, fv=True, envers=False)
    for q in np.radians(np.arange(22.5, 360, 45)): e = V(0, np.cos(q), np.sin(q)); t = V(0, -np.sin(q), np.cos(q)); p.bloc(O+e*ANNEAU, (.58, .74, .16), np.stack([X, e, t], 1), b=.03); boulons(r, O+e*(ANNEAU+.0)+X*.24+t*.12, X, .0, 1, .06); boulons(r, O+e*ANNEAU+X*.24-t*.12, X, 0, 1, .06)
    q = np.radians(np.arange(4, 360, 7.5)); q = q[np.abs((np.degrees(q) % 45)-22.5) > 4]; e = np.stack([0*q, np.cos(q), np.sin(q)], 1)
    for y in (-.215, .215): rivets(r, O+e*(ANNEAU+y)+X*.24, X, .042)
    b, rv = L('Ignis_bati', 'acier sombre'), L('Ignis_bati_rivets', 'fer'); m = np.sqrt(SALLE**2-U_ANNEAU**2)+.15
    for s in (-1, 1): poutrelle(b, rv, V(U_ANNEAU, s*(ANNEAU+.62), HAUT), V(U_ANNEAU, s*m, HAUT), .62, .40, 1.5); o = V(U_ANNEAU, s*(ANNEAU+.20), HAUT); Y = V(0, s, 0); tour(p, o, o+Y, [(0, 0), (.40, 0), (.40, .14), (.30, .18), (.30, .36), (.46, .38), (.46, .46), (0, .46)], 28); boulons(r, o+Y*.44, Y, .38, 8, .045); w = V(U_ANNEAU, s*(m-.33), HAUT); p.bloc(w, (.95, .16, 2.1), b=.03); [boulons(r, w-Y*.08+V(x, 0, z), -Y, 0, 1, .07) for x in (-.36, .36) for z in (-.88, -.3, .3, .88)]


# ------------------------------------------------------------------ brides
FERMEE = [(0, 0), (-.12, 1.55), (-.82, 3.0), (-2.1, 4.05), (-3.45, 4.55), (-4.35, 4.62)]   # (vers le dehors, vers la porte) depuis la charniere
BRIDES = {  # azimut du dehors, ouverture, devers, torsion au bout, courbure de rupture ; en degres
    'nord_haute': dict(az=45, ouvre=88, devers=0, torsion=0, casse=0), 'sud_basse': dict(az=225, ouvre=104, devers=0, torsion=0, casse=0),
    'sud_haute': dict(az=135, ouvre=122, devers=13, torsion=78, casse=-34), 'nord_basse': dict(az=315, ouvre=66, devers=19, torsion=-96, casse=40)}


def ligne_bride(B, n=40):
    """Fibre moyenne de la bride ouverte, direction de sa largeur, torsion."""
    q = np.radians(B['az']); e, s, X = V(0, np.cos(q), np.sin(q)), V(0, -np.sin(q), np.cos(q)), V(1, 0, 0); O = V(U_ANNEAU+.42, 0, HAUT)+e*(ANNEAU+.30); F = catmull(FERMEE, n); t = np.linspace(0, 1, n); D = np.diff(np.c_[F, 0*t], axis=0); C = [V(0, 0, 0)]
    for i, d in enumerate(D):
        k = lisse(.30, .62, t[i]); a = np.radians(B['ouvre']+B['casse']*k); w = d[0]*e+d[1]*X; w = rot(s, -a if np.cross(s, X)@e < 0 else a)@w; w = rot(e, np.radians(B['devers'])*lisse(.0, .5, t[i]))@w; C.append(C[-1]+w)
    return O+np.array(C), s, np.radians(B['torsion'])*lisse(.22, .92, t)


def bride(L, nom, B):
    """Machoire rivee : deux semelles et une ame, patins a crampons cote coeur, oeil de verrouillage ; tordue, elle perd son bout."""
    o = f'Ignis_bride_{nom}'; f, r, a_ = L(o, 'fer'), L(o+'_rivets', 'acier sombre'), L(o+'_patins', 'acier'); C, s, tw = ligne_bride(B); n = len(C); t = np.linspace(0, 1, n); forcee = B['torsion'] != 0; w = .66-.30*t; h = .46-.22*t
    if forcee: fin = int(n*.90); C, tw, w, h, t = C[:fin], tw[:fin], w[:fin], h[:fin], t[:fin]; w = w*(1-.45*lisse(.86, .90, t))
    S, N = plat(f, C, s, w, .075, 0, tw); S, N = np.array(S), np.array(N); inn = -1. if (N[len(C)//2]@(C[0]+C[-1]-2*C[len(C)//2])) < 0 else 1.   # cote creux de l'arc
    def rubon(dec, larg, ep, i0=0, i1=None): c = (C+N*(inn*dec)[:, None])[i0:i1]; W = S[i0:i1]; plat(f, c, W, larg[i0:i1], ep)
    rubon(h, w*.72, .06, 0, len(C)-3); plat(f, C+N*(inn*h/2)[:, None], N, h, .07)
    k = np.arange(1, len(C)-1, 1); [rivets(r, (C+S*(q*(w/2-.07))[:, None])[k]-N[k]*inn*.038, -N[k]*inn, .036) for q in (-1, 1)]
    for u in (.40, .58, .76):
        i = int(u*n); c = C[i]+N[i]*inn*(h[i]+.10); T = np.cross(S[i], N[i]); R = np.stack([S[i], T*inn, N[i]*inn], 1)
        if forcee and u == .58: continue
        g, y = np.meshgrid(np.linspace(-1, 1, 7), np.linspace(-1, 1, 5), indexing='ij'); P = np.stack([g*.52, y*.30, .10*g*g+.03*y*y], -1); a_.plus(Piece().grille(P, tuile=1.).grille(P-V(0, 0, .06), tuile=1., envers=True).pose(R, c)); b = [P[0, ::-1], P[-1], P[:, 0], P[::-1, -1]]
        for e in b: q = e@R.T+c; d = (e-V(0, 0, .06))@R.T+c; a_.quads(np.stack([d[:-1], d[1:], q[1:], q[:-1]], 1))
        for x, z in ((-.36, -.15), (-.36, .15), (0, -.17), (0, .17), (.36, -.15), (.36, .15)): p0 = c+R@V(x, z, .10*(x/.52)**2+.01); tour(a_, p0, p0+R[:, 2], [(.05, 0), (.042, .05), (.012, .13), (0, .135)], 6)
        arbre(f, c-R[:, 2]*.12, c+R[:, 2]*.03, .10, 10)
    charniere(L, o, C, s, forcee); m = C[-1]
    if not forcee: e = unit(C[-1]-C[-3]); c = m+e*.17; tour(f, c-s*.17, c+s*.17, [(.085, 0), (.20, 0), (.215, .015), (.215, .325), (.20, .34), (.085, .34), (.085, 0)], 20)
    return C


def charniere(L, o, C, s, forcee):
    """Charniere : deux joues sur le bati, tourillon ; goupille retiree sur les brides ouvertes a la main, cisaillee sur les autres."""
    f, p = L(o, 'fer'), L('Ignis_anneau', 'fer'); c = C[0]; X = V(1, 0, 0); e = unit(V(0, c[1], c[2]-HAUT))
    for q in (-1, 1):
        if forcee and q > 0: d = rot(e, .5)@X; w = c+s*q*.50+X*.05
        else: d, w = X, c+s*q*.44
        P = [w-d*.52-e*.52, w-d*.52+e*.16, w-d*.10+e*.27, w+d*.20+e*.20, w+d*.27-e*.02, w+d*.10-e*.26, w-d*.10-e*.52]; g = np.array(P); n = unit(np.cross(d, e)); m = g.mean(0); j = np.roll(np.arange(7), -1); A, B = g+n*.05, g-n*.05
        p.quads(np.stack([np.repeat(m[None]+n*.05, 7, 0), A[j], A, A], 1)); p.quads(np.stack([np.repeat(m[None]-n*.05, 7, 0), B, B[j], B[j]], 1)); p.quads(np.stack([A, A[j], B[j], B], 1))
    tour(f, c-s*.35, c+s*.35, [(0, 0), (.17, 0), (.19, .02), (.19, .68), (.17, .70), (0, .70)], 20); arbre(f, c-s*.60, c+s*.60, .085, 12)


def goupille(p, c, d, l=.62, r=.055, casse=False):
    """Goupille a anneau, couchee en c dans la direction d ; cassee, une moitie au bout cisaille."""
    d = unit(V(*d)); c = V(*c); t = np.linspace(0, 1, 9); C = c+d*(t*l*(.52 if casse else 1))[:, None]
    if casse: C = C+np.cross(UP, d)*(.09*t**2.5)[:, None]
    tube(p, C, np.r_[np.full(8, r), r*(.45 if casse else .7)], 10); a = np.linspace(0, 2*np.pi, 15); s = np.cross(UP, d); tube(p, c-d*.10+(np.cos(a)[:, None]*d+np.sin(a)[:, None]*s)*.105, .022, 6, False); tour(p, c, c+d, [(0, 0), (r*1.6, 0), (r*1.6, .05), (0, .05)], 12)


def verrou(L, c):
    """Moyeu ou les quatre brides se rejoignaient : plateau et quatre anneaux vides, pendu a sa chaine."""
    f = L('Ignis_verrou', 'fer'); b = np.linspace(0, 2*np.pi, 13); X = rot((0, 1, 0), .30)@rot(UP, .25)@V(1, 0, 0); R = vers(X); tour(f, c-X*.14, c+X*.14, [(0, 0), (.52, 0), (.56, .03), (.56, .22), (.52, .26), (.30, .26), (.26, .34), (0, .36)], 32); boulons(f, c+X*.12, X, .42, 9, .035)
    for k in range(4):
        q = np.pi/4+k*np.pi/2; e, t = R[:, 0]*np.cos(q)+R[:, 1]*np.sin(q), R[:, 1]*np.cos(q)-R[:, 0]*np.sin(q)
        o = c+e*.64; tube(f, o+(np.cos(b)[:, None]*e+np.sin(b)[:, None]*X)*.13, .038, 6, False)
    return c+UP*.52


# ------------------------------------------------------------------ chaines
def chaine(p, C, pas=.30, fil=.042, seg=8, k=4):
    """Maillons ovales enfiles le long de C, un quart de tour de l'un a l'autre."""
    C = np.asarray(C, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = max(2, int(l[-1]/pas)); s = (np.arange(n)+.5)*l[-1]/n; P = np.stack([np.interp(s, l, C[:, i]) for i in range(3)], 1); T = tangentes(P); x = np.cross(T[0], V(.31, .2, 1)); a = np.linspace(0, 2*np.pi, seg, endpoint=False); b = np.linspace(0, 2*np.pi, k, endpoint=False); lo, la = pas*.5+fil*.95, pas*.36
    for i in range(n):
        x = unit(x-T[i]*(x@T[i])); y = np.cross(T[i], x); h = rot(T[i], rng.normal(0, .12))@(x if i % 2 else y); w = np.cross(T[i], h); O = np.stack([np.sign(np.cos(a))*np.abs(np.cos(a))**.8*lo, np.sign(np.sin(a))*np.abs(np.sin(a))**.8*la], 1); N = np.stack([np.cos(a), np.sin(a)], 1); G = P[i]+(O[:, None, :]+N[:, None, :]*(np.cos(b)*fil)[None, :, None])@np.stack([T[i], h])+np.sin(b)[None, :, None]*fil*w
        p.grille(G, fu=True, fv=True, tuile=1.)


def pendue(a, b, mou, n=40):
    """Chainette entre deux points : parabole de fleche mou."""
    t = np.linspace(0, 1, n)[:, None]; a, b = np.asarray(a, float), np.asarray(b, float); return a+(b-a)*t-UP*mou*4*t*(1-t)


def poulie(L, c, axe, r=.42):
    """Poulie a gorge, chape et crochet sous la poutre."""
    f, la = L('Ignis_poulies', 'fer'), L('Ignis_poulies', 'laiton vieux'); d = unit(V(*axe)); tour(la, c-d*.13, c+d*.13, [(0, 0), (r+.09, 0), (r+.09, .03), (r, .09), (r, .17), (r+.09, .23), (r+.09, .26), (0, .26)], 30); arbre(f, c-d*.24, c+d*.24, .07, 12)
    for s in (-1, 1): plat(f, c+d*s*.19+UP*np.linspace(-.18, PLAFOND-.24-c[2], 5)[:, None], np.cross(d, UP), np.array([.16, .22, .20, .18, .18]), .05)


def chaines(L, C, crochet):
    """Suspension du coeur, treuil de la bride nord haute, chaine rompue de la bride sud haute, chaine du verrou."""
    f = L('Ignis_chaines', 'fer'); q = V(0, 0, Z_PAL)
    for p in CROCS: e = au_coeur(p)[0]+UP*OEIL; d = unit(V(e[0], e[1], 0)); chaine(f, pendue(e+UP*.10, q+d*.86-UP*.16, 0), .40, .062, 10, 5)
    A = C['nord_haute'][-1]+unit(C['nord_haute'][-1]-C['nord_haute'][-3])*.17; o = V(0, 8.1, 20.9); w = unit(V(3, -.6, 0)); ax = np.cross(UP, w); poulie(L, o, ax); a = np.linspace(-.25, 1.02, 7)*np.pi; g = o+(np.cos(a)[:, None]*w+np.sin(a)[:, None]*UP)*.46
    t0, t1 = g[0], g[-1]; TR = V(TREUIL[0], TREUIL[1], 1.0); chaine(f, np.r_[pendue(A+UP*.12, t0 if (t0-A)@w > 0 and False else t0, .0, 12)[:-1], g[1:-1], pendue(t1, TR+V(-.22, 0, .25), .55, 60)], .30, .042)
    o = V(0, -8.1, 20.9); poulie(L, o, ax*V(1, -1, 1)); chaine(f, np.r_[[o+V(.46, .05, -1.1)], [o+V(.46, .05, 0)], o+(np.cos(a)[:, None]*V(1, 0, 0)+np.sin(a)[:, None]*UP)[1:-1]*.46, [o+V(-.46, 0, 0)], [o+V(-.46, 0, -2.7)]], .30, .042); return ax


Z_PAL = 16.05
TREUIL = 7.45*np.cos(np.radians(37)), 7.45*np.sin(np.radians(37))


def palonnier(L):
    """Plateau d'acier pendu a l'arbre creux par un emerillon : le coeur ne tourne pas avec la roue."""
    f = L('Ignis_palonnier', 'fer'); c = V(0, 0, Z_PAL); arbre(f, c, V(0, 0, Z_COUR-.2), .11, 14); f.tourne(c, [(0, -.12), (.34, -.12), (.40, -.06), (.40, .06), (.34, .12), (.20, .16), (.20, .42), (.14, .46), (.14, .52)], 24)
    for p in CROCS: d = au_coeur(p)[0]*V(1, 1, 0); d = unit(d); s = np.cross(UP, d); plat(f, c+d*np.linspace(.3, .98, 5)[:, None], UP, np.array([.30, .28, .24, .20, .16]), .10); a = np.linspace(0, 2*np.pi, 15); tube(f, c+d*.86-UP*.10+(np.cos(a)[:, None]*d+np.sin(a)[:, None]*UP)*.13, .045, 7, False)


# ------------------------------------------------------------------ conduites
def raccord(p, b, c, d, r):
    """Paire de brides boulonnees a l'axe d."""
    for s in (-1, 1): tour(p, c+d*s*.012, c+d*s, [(r*.9, 0), (r+.13, 0), (r+.13, .07), (r+.03, .09), (r+.02, .16)], 18)
    boulons(b, c+d*.075, d, r+.082, 8, .030); boulons(b, c-d*.075, -d, r+.082, 8, .030)


def conduite(L, nom, C, r, joints=(), ouvert=False):
    """Conduite de laiton ; ouverte, elle finit en tole dechiree dont on voit l'interieur."""
    p, b = L(f'Ignis_conduite_{nom}', 'laiton'), L('Ignis_conduites_boulons', 'fer'); C = np.asarray(C, float); T = tangentes(C); n = len(C); r_ = r*(1+.012*np.sin(np.arange(n)*1.9))
    if ouvert:
        k = 26; X, Y, t = reperes(C); a = np.linspace(0, 2*np.pi, k, endpoint=False); O = np.cos(a)[None, :, None]*X[:, None]+np.sin(a)[None, :, None]*Y[:, None]; e = np.linspace(0, 1, n); ev = 1+.32*np.clip((e-.93)/.07, 0, 1)[:, None]**2*(.6+.8*np.abs(np.sin(a*2.5+1)))[None]; R = r_[:, None]*ev; R = R*(1-.16*np.clip((e-.8)/.2, 0, 1)[:, None]*(np.cos(a-1)**2)[None]); P = C[:, None]+O*R[..., None]
        P[-1] += t[-1]*(r*(.55*np.abs(np.sin(a*3.5+.4))**1.5+.25*rng.random(k)))[:, None]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; U = np.stack(np.broadcast_arrays(np.linspace(0, 2*np.pi*r, k+1)[None], l[:, None]), -1); p.grille(P, U, fv=True); i = max(0, n-10); Q = P[i:]-O[i:]*.035; p.grille(Q, U[i:], fv=True, envers=True); j = np.roll(np.arange(k), -1); p.quads(np.stack([P[-1], P[-1][j], Q[-1][j], Q[-1]], 1)[:, ::-1])
    else: tube(p, C, r_, 16, False)
    for j in joints: i = int(j*(n-1)); raccord(p, b, C[i], T[i], r)
    return C


def collier(L, nom):
    """Frette de fer serree sur l'artere, deux boulons d'oreille ; renvoie le bout de l'artere et son axe, repere de la machine."""
    P, r0, r1, _ = VAISSEAUX[nom]; c = catmull(P, 14); d = unit(c[-1]-c[-2]); e, d = au_coeur(c[-1])[0], COEUR@d; f = L('Ignis_colliers', 'fer'); o = e-d*.20; R = r1+.035; tour(f, o-d*.11, o+d, [(R, 0), (R+.06, 0), (R+.075, .02), (R+.075, .20), (R+.06, .22), (R, .22), (R, 0)], 32); B = vers(d)
    for s in (-1, 1): f.bloc(o+B[:, 0]*(R+.15)+B[:, 1]*s*.055, (.20, .045, .20), np.stack([B[:, 0], B[:, 1], d], 1), b=.012)
    arbre(f, o+B[:, 0]*(R+.17)-B[:, 1]*.17, o+B[:, 0]*(R+.17)+B[:, 1]*.17, .032, 8); return e, d, r1-min(.17, r1*.36)


def conduites(L, cyl):
    """Aorte et veine cave basse encore raccordees ; pulmonaire et cave haute arrachees, leurs tuyaux pendent du mur sud."""
    e, d, r = collier(L, 'aorte'); r = min(r, .38); conduite(L, 'aorte', catmull([e-d*.35, e+d*.25, V(-1.72, 2.05, 12.92), V(-1.25, 3.15, 12.05), V(-.82, 4.45, 11.2), V(-.72, 5.35, 9.7), V(-.75, 5.55, 7.), V(-.80, 5.55, 3.), V(-.85, 5.55, -3.4), V(-1.15, 5.4, -5.1), cyl+V(.82, .35, 0)], 56), r, (.10, .335, .60, .80))
    e, d, r = collier(L, 'cave_basse'); conduite(L, 'cave_basse', catmull([e-d*.35, e+d*.30, V(-.62, -2.0, 7.6), V(-.30, -2.1, 6.2), V(-.22, -2.1, 3.), V(-.25, -2.1, -2.), V(-.3, -2.2, FOND-.1)], 36), min(r, .32), (.13, .42, .74)); o = V(-.3, -2.2, FOND); tour(L('Ignis_conduite_cave_basse', 'laiton'), o, o+UP, [(.62, 0), (.62, .07), (.56, .10), (.40, .12), (.36, .30), (.33, .32)], 20); boulons(L('Ignis_conduites_boulons', 'fer'), o+UP*.08, UP, .50, 8, .04)
    e, d, r = collier(L, 'cave_haute'); conduite(L, 'cave_haute_moignon', catmull([e-d*.35, e+d*.2, e+d*.6+V(.02, -.10, .04), e+d*.85+V(.10, -.28, .02)], 22), r, (.46,), True)
    conduite(L, 'pulmonaire', catmull([V(1.5, -SALLE-.05, 17.6), V(1.6, -10.4, 17.7), V(2.2, -8.6, 17.45), V(2.9, -7.0, 16.6), V(3.3, -5.9, 15.2), V(3.6, -5.35, 13.7)], 46), .42, (.03, .30, .62), True)
    conduite(L, 'cave_haute', catmull([V(-1.7, -SALLE-.05, 19.6), V(-2.0, -10.4, 19.9), V(-2.5, -7.9, 19.8), V(-2.5, -6.6, 19.0), V(-2.3, -5.9, 17.9)], 40), .32, (.03, .42, .74), True)


# ------------------------------------------------------------------ pompe
BIELLE, RAYON_M = 3.5, .95


def pompe(L, T):
    """Cylindre au fond de la fosse, tige, crosse guidee, bielle sur le maneton de la roue de manivelle."""
    f, la, a_ = L('Ignis_pompe', 'fer'), L('Ignis_pompe', 'laiton vieux'), L('Ignis_pompe', 'acier'); g = T['G7'].c; q = np.radians(-62); m = g+RAYON_M*V(np.cos(q), np.sin(q)); zc = m[1]-np.sqrt(BIELLE**2-(m[0]-g[0])**2); u, v = U2+.68, g[0]; X = V(1, 0, 0); c = V(u, v, 0); haut = FOND+4.1
    tour(la, V(u, v, FOND+.25), V(u, v, haut), [(.92, 0), (.92, .14), (.80, .18), (.76, .30), (.76, 1.0), (.82, 1.04), (.82, 1.14), (.76, 1.18), (.76, 2.0), (.82, 2.04), (.82, 2.14), (.76, 2.18), (.76, 3.35), (.92, 3.45), (.92, 3.60), (.55, 3.66), (.30, 3.72), (.26, 4.02), (.10, 4.05)], 36); boulons(f, V(u, v, FOND+.25+3.60), UP, .84, 12, .05); f.tourne((u, v, FOND), [(1.15, 0), (1.15, .18), (1.05, .26), (.7, .26)], 32)
    arbre(a_, V(u, v, FOND+4.), V(u, v, zc), .095, 14); f.bloc(V(u, v, zc), (.40, .62, .44), b=.04)
    for s in (-1, 1): f.balaye([V(u, v+s*.40, haut-.25), V(u, v+s*.40, .6), V(u, v+s*.40, 3.05)], [(-.07, -.055), (.07, -.055), (.07, .055), (-.07, .055)], haut=(1, 0, 0)); L('Ignis_pompe', 'fer').bloc(V(u, v+s*.52, haut-.05), (.30, .30, .22), b=.03)
    f.bloc(V(u, v, 3.05), (.22, 1.0, .16), b=.03); P0, P1 = V(u+.0, v, zc), V(u, m[0], m[1]); t = np.linspace(0, 1, 9); C = P0+(P1-P0)*t[:, None]; C = C+X*.29; e = unit(P1-P0); plat(f, C[0:]+0, np.cross(X, e), .17+.10*np.sin(np.pi*t), .11)
    for w, r in ((P0, .19), (P1, .25)): tour(la, w+X*.20, w+X*.38, [(0, 0), (r, 0), (r+.02, .02), (r+.02, .16), (r, .18), (0, .18)], 24)
    arbre(a_, P0-X*.1, P0+X*.44, .08, 12); arbre(a_, V(U2+.12, *m), V(u+.44, *m), .11, 14); tour(f, V(U2+.16, *g), V(U2+.34, *g), [(0, 0), (1.22, 0), (1.25, .03), (1.25, .15), (1.22, .18), (0, .18)], 40)
    return V(u, v, FOND+2.6), dict(maneton=[float(x) for x in m], crosse=float(zc))


def chaise(L, T):
    """Chevalet de fonte qui soutient l'avant de l'arbre de la roue de fosse."""
    f = L('Ignis_bati', 'acier sombre'); c = T['G6'].c; r = .30; u = U1+.42; z = c[1]-2.2*r-.06
    for s in (-1, 1): t = np.linspace(0, 1, 7); C = np.stack([0*t+u, c[0]+s*(.42+1.15*t**1.5), z-(z-FOND)*t], 1); plat(f, C, V(1, 0, 0), .34, .16); f.bloc(V(u, C[-1, 1], FOND+.10), (.62, .62, .20), b=.03)
    plat(f, V(u, c[0], z)+V(0, 1, 0)*np.linspace(-.72, .72, 3)[:, None], V(1, 0, 0), .40, .12)
    for h in (.35, .7): w = .42+1.15*h**1.5; plat(f, V(u, c[0], z-(z-FOND)*h)+V(0, 1, 0)*np.linspace(-w, w, 3)[:, None], V(0, 0, 1), .22, .08)
    palier(L, u, *c, r)


# ------------------------------------------------------------------ sol, garde-corps, pupitre
def passerelle(L):
    """Coursive de toles larmees boulonnees, z = 0 ; margelle de la fosse."""
    p, r = L('Ignis_passerelle', 'acier sombre'), L('Ignis_passerelle_boulons', 'fer'); R = [8.12, 9.42, 10.9, SALLE-.06]; n = 28; borne = lambda r, a: np.minimum(r, SEUIL/np.maximum(np.cos(a), .1))
    for i in range(3):
        for k in range(n):
            a0, a1 = (k+.5*(i % 2))*2*np.pi/n, (k+1+.5*(i % 2))*2*np.pi/n; j = .012; g = j/R[i]; a = np.linspace(a0+g, a1-g, 4); z = rng.uniform(-.006, 0)-.010*(rng.random() < .12); q = np.array([R[i]+j, R[i]+j+.02, R[i+1]-j-.02, R[i+1]-j]); h = np.array([-.03, 0, 0, -.03])+z; q = np.minimum(borne(q[:, None], a[None]), q[:, None]); P = np.stack([q*np.cos(a), q*np.sin(a), np.repeat(h[:, None], 4, 1)], -1); p.grille(P)
            c = [(rr, aa) for ex in (0, 1) for aa in (a0+.12/R[i], (a0+a1)/2, a1-.12/R[i]) for rr in (borne(R[i+1], aa)-.12 if ex else R[i]+.12,)]; C = np.array([(x*np.cos(y), x*np.sin(y), z) for x, y in c]); rivets(r, C, UP, .028, 5)
    a = np.linspace(0, 2*np.pi, 96, endpoint=False); A = [(FOSSE, -.55), (8.13, -.55), (8.13, .07), (8.10, .10), (7.93, .10), (FOSSE, .07)]; P = np.stack([np.stack([x*np.cos(a), x*np.sin(a), 0*a+z], 1) for x, z in A], 1); s = np.array([0, .23, .85, .89, 1.06, 1.1, 1.72]); r.grille(P, np.stack(np.broadcast_arrays((np.arange(97)*2*np.pi*8/96)[:, None], s[None]), -1), fu=True, fv=True, envers=True)
    P = np.stack([np.stack([borne(x, a)*np.cos(a), borne(x, a)*np.sin(a), 0*a+z], 1) for x, z in ((8.1, -.05), (SALLE+.05, -.05))], 1); L('Ignis_passerelle_fond', 'fer rouille').grille(P, fu=True, envers=True)


def consoles(L):
    """Consoles de fonte scellees au mur, qui portent la coursive au-dessus du vide ; raccord de tole le long du mur de la porte."""
    f = L('Ignis_consoles', 'acier sombre'); t = np.linspace(0, 1, 5)
    for q in (np.arange(20)+.5)*2*np.pi/20:
        d = V(np.cos(q), np.sin(q), 0); s = np.cross(UP, d); R = min(SALLE, 11.5/max(d[0], .1))+.05; plat(f, d*np.linspace(8.15, R, 3)[:, None]-UP*.24, UP, np.array([.20, .30, .36]), .12); plat(f, d*(R-(R-8.5)*t**.8)[:, None]-UP*(.40+2.3*(1-t)**1.7)[:, None], s, np.array([.20, .16, .14, .14, .16]), .16)
    for s in (-1, 1): f.bloc(V(SEUIL+.16, s*3.65, -.032), (.46, 3.3, .05), b=.008)


def garde_corps(L):
    """Montants forges et trois lisses ; une travee au sud-est a ete enfoncee par la bride qui a cede."""
    f, m = L('Ignis_garde_corps', 'fer'), L('Ignis_main_courante', 'laiton vieux'); n = 36; a = np.arange(n)*2*np.pi/n; G = 8.02; enf = lambda x: np.exp(-((np.degrees(x)-332)/8.5)**2)
    def pt(x, z): e = enf(x); r = G+.34*e*(z/1.08)**1.5; return np.stack([r*np.cos(x), r*np.sin(x), z-.10*e*(z/1.08)**2], -1)
    for x in a: z = np.linspace(.08, 1.06, 4); C = np.stack([pt(x, h) for h in z]); tube(f, C, np.array([.034, .026, .031, .028]), 6, False); f.tourne(tuple(pt(x, .09)), [(.075, 0), (.075, .025), (.045, .05), (.03, .08)], 6); f.tourne(tuple(pt(x, .56)), [(.03, -.05), (.052, 0), (.03, .05)], 6)
    x = np.linspace(0, 2*np.pi, 121)
    for p, z, r in ((m, 1.09, .040), (f, .78, .018), (f, .34, .018)): tube(p, pt(x, z)[:-1][np.r_[0:120, 0]], r, 7 if r > .03 else 5, False)


PUPITRE = V(8., 3.5, 0)
TABLETTE, PENTE, H_TAB = (.45, .60), np.radians(24), 1.12


def pupitre(L):
    """Pupitre du gardien : pied tourne, tablette inclinee, rebord bas du cote du lecteur, qui lit face au coeur. Cadran de pression a cote."""
    f, b, la, pa = L('Ignis_pupitre', 'fer'), L('Ignis_pupitre', 'bois'), L('Ignis_pupitre', 'laiton vieux'), L('Ignis_pupitre', 'craie'); c = PUPITRE; d = unit(c); s = np.cross(UP, d); f.tourne(c, [(.30, 0), (.30, .04), (.26, .07), (.12, .12), (.07, .20), (.055, .40), (.075, .46), (.075, .52), (.05, .58), (.045, .92), (.07, .98), (.10, 1.02)], 24)
    n = UP*np.cos(PENTE)+d*np.sin(PENTE); e = np.cross(s, n); R = np.stack([e, s, n], 1); o = c+UP*H_TAB; b.bloc(o-n*.02, (TABLETTE[0], TABLETTE[1], .04), R, b=.006, use=.002, fil=1); bas = 1. if (o+e)[2] < o[2] else -1.; b.bloc(o+e*bas*(TABLETTE[0]/2+.015)+n*.012, (.03, TABLETTE[1], .075), R, b=.006, fil=1)
    for q in (-1, 1): plat(f, np.array([c+UP*.94, c+UP*1.00+s*q*.12, o+s*q*.24-n*.045]), e, .05, .014)
    m = V(8.02*np.cos(.62), 8.02*np.sin(.62), 0); dd = unit(m); arbre(f, m+UP*.1, m+UP*1.42, .035, 10); o2 = m+UP*1.58; tour(la, o2-dd*.05, o2+dd*.07, [(0, 0), (.17, 0), (.20, .02), (.20, .10), (.185, .12), (.17, .12), (.165, .095), (0, .095)], 32); tour(pa, o2+dd*.0465, o2+dd, [(.163, 0), (0, .001)], 28); t = np.cross(UP, dd); q = np.radians(128); g = t*np.cos(q)+UP*np.sin(q); plat(f, o2+dd*.056+g*np.linspace(-.04, .14, 3)[:, None], np.cross(dd, g), np.array([.022, .014, .004]), .006)
    for h in np.radians(np.arange(-40, 221, 20)): g = t*np.cos(h)+UP*np.sin(h); plat(f, o2+dd*.050+g*np.linspace(.125, .152, 2)[:, None], np.cross(dd, g), .007, .004)
    return dict(p=[float(x) for x in o+n*.001+CENTRE], n=[float(x) for x in n], largeur=[float(x) for x in s])


def treuil(L):
    """Treuil du gardien, porte par la margelle cote fosse : tambour, roue a rochet, cliquet, manivelle au-dessus de la lisse."""
    f, la = L('Ignis_treuil', 'fer'), L('Ignis_treuil', 'laiton vieux'); c = V(TREUIL[0], TREUIL[1], .95); d = unit(c*V(1, 1, 0)); s = np.cross(UP, d)
    for q in (-1, 1): w = c+s*q*.42; plat(f, np.array([w+d*.46-UP*1.15, w+d*.30-UP*.75, w+d*.02-UP*.1, w+UP*.12]), d, np.array([.30, .26, .24, .20]), .06)
    tour(f, c-s*.38, c+s*.38, [(0, 0), (.30, 0), (.30, .04), (.17, .07), (.17, .60), (.30, .63), (.30, .67), (0, .67)], 26); arbre(f, c-s*.48, c+s*.68, .045, 12); C = lambda a, h: c+(np.cos(a)[:, None]*d+np.sin(a)[:, None]*UP)*.21+s*h[:, None]; a = np.linspace(0, 11*np.pi, 90); tube(L('Ignis_chaines', 'fer'), C(a, np.linspace(-.27, .24, 90)), .045, 6)
    k = np.arange(16)*2*np.pi/16; r = np.stack([np.full(16, .29), np.full(16, .235)], 1).ravel(); a = np.stack([k, k+.05], 1).ravel(); Q = np.stack([np.cos(a), np.sin(a)], 1)*r[:, None]; A = [c+s*h+Q[:, :1]*d+Q[:, 1:]*UP for h in (.45, .50)]; j = np.roll(np.arange(32), -1); la.quads(np.stack([A[0], A[0][j], A[1][j], A[1]], 1)); la.quads(np.stack([np.repeat((c+s*.50)[None], 32, 0), A[1], A[1][j], A[1][j]], 1)); la.quads(np.stack([np.repeat((c+s*.45)[None], 32, 0), A[0][j], A[0], A[0]], 1))
    e = c+s*.66; g = unit(d*.4+UP*.9); plat(f, e+g*np.linspace(-.04, .40, 4)[:, None], np.cross(s, g), .055, .03); arbre(la, e+g*.38, e+g*.38+s*.22, .024, 10)


def au_sol(L):
    """Les deux goupilles otees a la main, rangees pres du pupitre ; les deux cisaillees, la ou elles sont tombees ; chaine tombee."""
    g = L('Ignis_goupilles', 'acier'); goupille(g, (8.62, 4.62, .058), (-.42, .9, 0)); goupille(g, (8.80, 4.71, .058), (-.36, .93, 0)); goupille(g, (9.35, -3.05, .058), (.7, .45, 0), casse=True); goupille(g, (8.75, -5.6, .058), (-.3, .8, 0), casse=True)
    q = np.radians(np.linspace(222, 252, 40)); r = 8.62+.20*np.sin(q*26)+.10*np.sin(q*11); chaine(L('Ignis_chaines', 'fer'), np.stack([r*np.cos(q), r*np.sin(q), 0*q+.05+.02*np.sin(q*60)], 1), .30, .042)


# ------------------------------------------------------------------ verifications et sortie
def dedans(P, Q):
    """Points P a l'interieur du polygone Q."""
    x, y = P[:, :1], P[:, 1:]; a, b = Q, np.roll(Q, -1, 0); m = (a[None, :, 1] > y) != (b[None, :, 1] > y); d = np.where(b[:, 1] == a[:, 1], 1, b[:, 1]-a[:, 1]); return (m & (x < (b[:, 0]-a[:, 0])*(y-a[None, :, 1])/d+a[None, :, 0])).sum(1) % 2 == 1


def verifie_engrenements(T):
    """Fait tourner chaque couple d'un pas denture : aucun sommet d'une dent n'entre dans l'autre roue."""
    for a, b in (('I', 'G1'), ('I', 'G2'), ('G2', 'G3'), ('G1', 'G4'), ('G5', 'G6'), ('G6', 'G7')):
        A, B = T[a], T[b]; n = 0; e = np.linalg.norm(B.c-A.c)-A.R-B.R
        for k in np.linspace(0, 1, 13): P, Q = A.contour(k*2*np.pi/A.z), B.contour(-k*2*np.pi/B.z); m = (P+B.c*0); pp = P[np.linalg.norm(P-B.c, axis=1) < B.R+B.m]; qq = Q[np.linalg.norm(Q-A.c, axis=1) < A.R+A.m]; n += dedans(pp, Q).sum()+dedans(qq, P).sum()
        print(f'ENGRENEMENT {a}-{b} : {A.z}/{B.z} dents, entraxe a {e*1000:.1f} mm pres, {n} sommets en collision sur un pas')


def echantillons(q, dens=260.):
    """Points repartis sur les faces, dens au metre carre."""
    q = q.reshape(-1, 4, 3); g = np.random.default_rng(2); T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); a = np.linalg.norm(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]), axis=1)/2; i = np.repeat(np.arange(len(T)), g.poisson(a*dens)); r = g.random((len(i), 2)); r = np.where(r.sum(1, keepdims=True) > 1, 1-r, r); return np.r_[T[i, 0]+(T[i, 1]-T[i, 0])*r[:, :1]+(T[i, 2]-T[i, 0])*r[:, 1:], q.reshape(-1, 3)]


def verifie_jeux(L, coeur):
    """Distances entre ensembles independants, et entre machine et coeur au repos ou contracte."""
    from scipy.spatial import cKDTree
    G = {}
    for (n, _), p in L.o.items(): G.setdefault('_'.join(n.split('_')[1:3]) if n.split('_')[1] in ('roue', 'bride', 'conduite') and n.split('_')[1] != 'x' else n.split('_')[1], []).append(np.concatenate(p.q))
    S = {k: echantillons(np.concatenate(v)) for k, v in G.items()}; K = {k: cKDTree(s) for k, s in S.items()}; N = sorted(S); R = []
    for i, a in enumerate(N):
        for b in N[i+1:]: d, _ = K[a].query(S[b], distance_upper_bound=.06); m = np.isfinite(d); R += [(a, b, float(d.min()), S[b][m].mean(0).round(1).tolist(), int(m.sum()))] if m.any() else []
    print('CONTACTS a moins de 6 cm :'); [print('  %-22s %-22s %.3f m vers %s (%d)' % r) for r in R]
    P = np.concatenate([s for s in S.values()]); r = np.hypot(P[:, 0], P[:, 1]); m = (r > 8.45) & (r < 11.8) & (P[:, 2] > .15) & (P[:, 2] < 2.35); print('COURSIVE obstacles', {k: x for k, s in S.items() if (x := int(((q := np.hypot(s[:, 0], s[:, 1])) > 8.45)[(s[:, 2] > .15) & (s[:, 2] < 2.35) & (q < 11.8)].sum()))}, 'hors pupitre', (m & (np.linalg.norm(P[:, :2]-PUPITRE[:2], axis=1) > .55)).sum()); print('HORS SALLE', (r > SALLE+.35).sum())
    if coeur:
        D = np.load(coeur); chair = ~D['fer']; W = np.unique(D['f'][chair])
        for nom in ('v', 'contracte', 'oreillettes'):
            H = cKDTree(au_coeur(D[nom][W]))
            for k, s in S.items(): d, i = H.query(s, distance_upper_bound=.25); m = np.isfinite(d); print('  COEUR', nom, k, 'a %.3f m' % d.min(), s[d.argmin()].round(2)) if m.any() else None


def teinte(L):
    """Ciel 1, teinte .5 +- : nuance lente dans l'espace, et propre a chaque nappe de faces."""
    for p in L.o.values():
        p.c = [np.stack([np.ones(q.shape[:2]), np.clip(.5+.13*fbm(q, .45, 3, 3)+(rng.uniform(-.05, .05)), .2, .8), np.zeros(q.shape[:2])], -1) for q in p.q]


def construit():
    L = Lot(); T = train(); verifie_engrenements(T); f = 'fer'
    for k, ep, nr, dents, corps, g in (('G1', .46, 7, 'laiton vieux', f, .20), ('G2', .42, 6, f, 'acier sombre', .24), ('G3', .40, 5, 'laiton vieux', 'fer rouille', .20), ('G4', .56, 0, 'acier', f, 0), ('G5', .44, 6, 'laiton vieux', f, .22), ('G6', .50, 8, 'laiton vieux', f, .16), ('G7', .44, 5, 'acier', f, .2), ('I', .44, 5, 'acier', f, .24)): roue(L, T[k], ep, nr, dents, corps, galbe=g)
    lanterne(L, T); roue_couronne(L); axes(L, T); charpente(L, T); anneau(L); C = {k: bride(L, k, B) for k, B in BRIDES.items()}; palonnier(L); cyl, P = pompe(L, T); chaise(L, T); conduites(L, cyl)
    v = verrou(L, V(1.15, .95, 3.25)); chaine(L('Ignis_chaines', f), pendue(V(U_ANNEAU+.30, .95, HAUT-ANNEAU*np.cos(np.arcsin(.95/ANNEAU))-.28), v, .25, 14), .24, .034); chaines(L, C, None); passerelle(L); consoles(L); garde_corps(L); R = pupitre(L); treuil(L); au_sol(L); return L, T, R, P


def main():
    sortie, rep, *c = sys.argv[1:]; L, T, R, P = construit(); verifie_jeux(L, c[0] if c else None); teinte(L)
    for p in L.o.values(): p.q = [q+CENTRE for q in p.q]
    H = L.ecrit(sortie); tot = {}
    for o in H: tot[o['nom']] = tot.get(o['nom'], 0)+o['triangles']
    print('  '+', '.join(f"{k[6:]} {v}" for k, v in sorted(tot.items(), key=lambda x: -x[1])[:26])); W = {}
    w = dict(I=1.); [w.__setitem__(b, w[a]*-T[a].z/T[b].z if a != '=' else 0) for a, b in (('I', 'G1'), ('I', 'G2'), ('G2', 'G3'), ('G1', 'G4'))]; w['G5'] = w['G4']; w['G6'] = -w['G5']*T['G5'].z/T['G6'].z; w['G7'] = -w['G6']*T['G6'].z/T['G7'].z
    J = dict(coeur=dict(p=(CENTRE+UP*HAUT).tolist(), face='est'), registre=R, roues={k: dict(objet=f'Ignis_roue_{r.nom}', centre=[r.u+CENTRE[0], r.c[0]+CENTRE[1], r.c[1]], axe=[1, 0, 0], rapport=round(w[k], 4)) for k, r in T.items()}, pompe=P, fosse=dict(rayon=FOSSE, fond=FOND)); json.dump(J, open(rep, 'w'), indent=1)


if __name__ == '__main__': main()
