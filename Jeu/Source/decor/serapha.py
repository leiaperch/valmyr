"""Statue colossale de Serapha, la Couronne Blanche, et autel du Mechanarium.
blender -b --factory-startup -P serapha.py -- <sortie.vmsh> <dossier_cache> [etapes separees par des virgules]
Etapes : jupe, rabat, voile (chute du tissu), visage, mains, corps, socle, cire, oeil, devant, ecrit.
Chaque etape range son resultat dans le cache ; sans liste, toutes passent dans cet ordre.
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from forme import Lot, Piece, UP, bruit, fbm, lisse, rot, vers
from uzhrael_corps import smin

V = lambda *a: np.array(a, float)
unit = lambda d: np.asarray(d, float)/np.linalg.norm(d)

# ------------------------------------------------------------------ cotes de la scene, en metres
SOL = 1.2                                   # sol du choeur
AXE_Y = 116.25                              # centre du socle
SOCLE = 5.0                                 # hauteur du socle
ECHELLE = 11.2                              # metres de statue par metre de corps humain
SOMMET = 29.                                # pointe la plus haute de la couronne
POIDS_REDUCTION = 5e-4                      # cout ajoute aux aretes des zones a preserver
TUILE = 2.6                                 # metres couverts par une tuile de pierre


def scene(P): return np.asarray(P, float)*ECHELLE+V(0, AXE_Y, SOL+SOCLE)


# ------------------------------------------------------------------ squelette, taille humaine
EPAULE_D, COUDE_D, POIGNET_D = V(-.180, .005, 1.425), V(-.298, -.150, 1.262), V(-.286, -.232, 1.500)
EPAULE_G, COUDE_G, POIGNET_G = V(.180, .005, 1.405), V(.268, .030, 1.140), V(.262, -.165, .985)
HANCHE_D, GENOU_D, CHEVILLE_D = V(-.085, 0, .90), V(-.096, -.015, .50), V(-.100, .015, .07)
HANCHE_G, GENOU_G, CHEVILLE_G = V(.085, 0, .90), V(.128, -.160, .53), V(.150, -.030, .08)
BASE_COU, NUQUE = V(0, .015, 1.42), V(0, -.012, 1.545)
# tete : unite = hauteur du menton au sommet ; x vers sa gauche, f vers l'avant, u vers le haut
HT = .262
PENCHE = np.radians(21.)
TOUR = rot(UP, np.radians(-3.))@rot([0, 1, 0], np.radians(2.5))@rot([1, 0, 0], PENCHE)
OT = V(0, -.030, 1.512)
AX = np.stack([TOUR@V(1, 0, 0), TOUR@V(0, -1, 0), TOUR@V(0, 0, 1)], 1)


def T(x, f, u): return OT+AX@V(x, f, u)*HT


# ------------------------------------------------------------------ champ de distance
class Champ:
    """Grille reguliere ; chaque volume s'y fond par union ou soustraction lisse."""

    def __init__(self, lo, hi, h):
        self.lo, self.h = np.asarray(lo, float), h
        self.ax = [np.arange(a, b, h, np.float32) for a, b in zip(lo, hi)]
        self.D = np.full([len(a) for a in self.ax], 9*h, np.float32)

    def fenetre(self, m, M, k):
        pad = k+3*self.h
        S = tuple(slice(*np.searchsorted(a, (x-pad, y+pad))) for a, x, y in zip(self.ax, m, M))
        return S, np.meshgrid(*[a[i] for a, i in zip(self.ax, S)], indexing='ij', sparse=True)

    def mele(self, S, f, k, s=1):
        f = f.astype(np.float32); k = max(k, 1e-5)
        self.D[S] = smin(self.D[S], f, k) if s > 0 else -smin(-self.D[S], f, k)

    def c(self, a, b, ra, rb, k=.02, s=1):
        """Capsule de rayon variable."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = b-a
        S, (x, y, z) = self.fenetre(np.minimum(a-ra, b-rb), np.maximum(a+ra, b+rb), k)
        if 0 in [i.stop-i.start for i in S]: return
        x, y, z = x-a[0], y-a[1], z-a[2]; t = np.clip((x*d[0]+y*d[1]+z*d[2])/(d@d), 0, 1)
        self.mele(S, np.sqrt((x-t*d[0])**2+(y-t*d[1])**2+(z-t*d[2])**2)-(ra+(rb-ra)*t), k, s)

    def e(self, o, r, R=None, k=.02, s=1):
        """Ellipsoide ; colonnes de R = ses axes."""
        o, r = np.asarray(o, float), np.asarray(r, float); R = np.eye(3) if R is None else R
        g = np.sqrt(((R*r)**2).sum(1)); S, (x, y, z) = self.fenetre(o-g, o+g, k)
        if 0 in [i.stop-i.start for i in S]: return
        x, y, z = x-o[0], y-o[1], z-o[2]; w = [(x*R[0, i]+y*R[1, i]+z*R[2, i])/r[i] for i in range(3)]
        k0 = np.sqrt(sum(a*a for a in w)); k1 = np.sqrt(sum((a/r[i])**2 for i, a in enumerate(w)))
        self.mele(S, k0*(k0-1)/np.maximum(k1, 1e-6), k, s)

    def ligne(self, P, r, k=.01, s=1):
        """Suite de capsules le long de P."""
        r = np.broadcast_to(r, len(P))
        for i in range(len(P)-1): self.c(P[i], P[i+1], r[i], r[i+1], k, s)

    def libre(self, m, M, f, k=.01, s=1):
        """Volume quelconque f(x, y, z) dans la boite m, M."""
        S, X = self.fenetre(np.asarray(m, float), np.asarray(M, float), k); self.mele(S, f(*np.broadcast_arrays(*X)), k, s)

    def tissu(self, v, q, ep, k):
        """Nappe epaissie de ep, par ensemble de niveau."""
        import openvdb
        w, f = epaissit(v, q, ep); g = openvdb.FloatGrid.createLevelSetFromPolygons(((w-self.lo)/self.h).astype(np.float32), quads=f.astype(np.uint32), halfWidth=6.)
        A = np.empty(self.D.shape, np.float32); g.copyToArray(A); self.D = smin(self.D, A*self.h, k)

    def flou(self, n=1):
        """Moyenne 1-2-1 sur les trois axes, n fois."""
        for _ in range(n):
            for a in range(3):
                D = np.moveaxis(self.D, a, 0); E = D.copy(); E[1:-1] = (D[:-2]+2*D[1:-1]+D[2:])/4; self.D = np.moveaxis(E, 0, a)
        self.D = np.ascontiguousarray(self.D)

    def maille(self, bloc=False):
        """Quads de la surface ; bloc garde le seul morceau le plus grand."""
        import openvdb
        h = self.h; g = openvdb.FloatGrid(3*h); g.copyFromArray(np.ascontiguousarray(np.clip(self.D, -3*h, 3*h))); v, q = g.convertToQuads(0.)
        q = q.astype(np.int64); return purge(v*h+self.lo, principal(len(v), q) if bloc else q)

    def lit(self, P):
        """Distance interpolee aux points P."""
        x = (np.asarray(P, float)-self.lo)/self.h; n = np.array(self.D.shape); i = np.clip(np.floor(x).astype(int), 0, n-2); u = np.clip(x-i, 0, 1); r = 0.
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): r = r+self.D[i[:, 0]+a, i[:, 1]+b, i[:, 2]+c]*(u[:, 0] if a else 1-u[:, 0])*(u[:, 1] if b else 1-u[:, 1])*(u[:, 2] if c else 1-u[:, 2])
        return r


def purge(v, q):
    """Retire les sommets sans face."""
    u, i = np.unique(q, return_inverse=True); return v[u], i.reshape(q.shape)


def morceaux(n, q):
    """Numero de morceau de chaque sommet, par propagation du plus petit indice."""
    e = np.concatenate([q[:, [i, (i+1) % q.shape[1]]] for i in range(q.shape[1])]); p = np.arange(n)
    while True:
        m = np.minimum(p[e[:, 0]], p[e[:, 1]]); r = p.copy(); np.minimum.at(r, e[:, 0], m); np.minimum.at(r, e[:, 1], m); r = r[r]; r = r[r]
        if (r == p).all(): return p
        p = r


def principal(n, q):
    p = morceaux(n, q)[q[:, 0]]; c = np.bincount(p); return q[p == c.argmax()]


def normales(v, q):
    a, b = v[q[:, 2]]-v[q[:, 0]], v[q[:, 3 if q.shape[1] == 4 else 1]]-v[q[:, 1 if q.shape[1] == 4 else 0]]
    g = np.cross(a, b)*(1 if q.shape[1] == 4 else -1); n = np.stack([np.bincount(q.ravel(), np.repeat(g[:, i], q.shape[1]), len(v)) for i in range(3)], 1)
    return n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12)


def epaissit(v, q, ep):
    """Nappe ouverte vers volume ferme : deux peaux et le chant."""
    n = normales(v, q); N = len(v); w = np.concatenate([v+n*ep/2, v-n*ep/2])
    e = np.concatenate([q[:, [i, (i+1) % 4]] for i in range(4)]); cle = np.sort(e, 1); _, prem, nb = np.unique(cle[:, 0]*N+cle[:, 1], return_index=True, return_counts=True); b = e[prem[nb == 1]]
    return w, np.concatenate([q, q[:, ::-1]+N, np.stack([b[:, 1], b[:, 0], b[:, 0]+N, b[:, 1]+N], 1)])


def allege(v, q, n, poids=None):
    """Reduit a n triangles ; poids proche de 0 = zone a preserver."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update(); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(len(q)*(2 if q.shape[1] == 4 else 1)), 1)
    if poids is not None:
        g = o.vertex_groups.new(name='p'); m.vertex_group = 'p'; m.vertex_group_factor = POIDS_REDUCTION; k = np.clip(np.round(poids*10), 1, 10).astype(int)
        for x in range(1, 11): g.add(np.flatnonzero(k == x).tolist(), x/10, 'REPLACE')
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); w = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', w); f = np.empty(len(e.loop_triangles)*3, np.int32); e.loop_triangles.foreach_get('vertices', f); bpy.data.objects.remove(o); return dehors(w.reshape(-1, 3), f.reshape(-1, 3).astype(np.int64))


def dehors(v, f):
    """Oriente les faces vers l'exterieur d'apres le signe du volume."""
    t = v[f]; return v, (f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1])


# ------------------------------------------------------------------ volumes du corps
def tronc(F):
    """Bassin, taille, cage, epaules ; sert aussi de mannequin sous le tissu."""
    F.e((-.012, .005, .93), (.150, .105, .105), k=.04); F.c((-.006, .005, 1.0), (0, 0, 1.14), .108, .112, .05); F.e((0, .002, 1.27), (.150, .108, .175), k=.05)
    for s in (-1, 1): F.e((s*.068, -.072, 1.275), (.066, .052, .062), k=.06)
    for E in (EPAULE_D, EPAULE_G): F.c((0, .012, 1.395), E, .066, .054, .05); F.c((0, .028, 1.49), E*[.62, 1, 1]+[0, .01, .015], .045, .040, .05)


def jambes(F):
    for H, G, C, s in ((HANCHE_D, GENOU_D, CHEVILLE_D, -1), (HANCHE_G, GENOU_G, CHEVILLE_G, 1)):
        F.c(H, G, .085, .056, .04); F.c(G, C, .054, .034, .03); F.c(G+(C-G)*.12+[0, .022, 0], G+(C-G)*.5+[0, .012, 0], .045, .036, .03)
        F.c(C+[0, .02, -.04], C+[s*.022, -.135, -.045], .034, .028, .02)


def bras(F, gonfle=0.):
    for E, C, P in ((EPAULE_D, COUDE_D, POIGNET_D), (EPAULE_G, COUDE_G, POIGNET_G)): F.c(E, C, .052+gonfle, .041+gonfle, .03); F.c(C, P, .040+gonfle, .026+gonfle, .02)


def crane(F):
    F.e(T(0, -.06, .64), V(.345, .43, .36)*HT, AX, .02); F.e(T(0, .12, .38), V(.27, .26, .36)*HT, AX, .02); F.c(BASE_COU, NUQUE, .050, .044, .03)


# ------------------------------------------------------------------ chute du tissu
def objet(nom, v, q):
    me = bpy.data.meshes.new(nom); me.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o); return o


def quads(n, m, ferme=False):
    I = np.arange(n*m).reshape(n, m); I = np.concatenate([I, I[:1]]) if ferme else I
    return np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4)


def obstacle(nom, v, q, ep=.004):
    o = objet(nom, v, q); o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = ep; o.collision.cloth_friction = 12; o.collision.damping = .4; return o


def tombe(P, tenu, obstacles, images, ferme=False, raideur=.35, soi=False):
    """Lache la nappe P (n, m, 3) sur les obstacles ; tenu : poids d'epingle."""
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.frame_end = images; t0 = time.time()
    for i, (v, q) in enumerate(obstacles): obstacle(f'o{i}', v, q)
    n, m = P.shape[:2]; o = objet('nappe', P.reshape(-1, 3), quads(n, m, ferme)); g = o.vertex_groups.new(name='tenu'); w = tenu.ravel()
    for i in np.flatnonzero(w > 0): g.add([int(i)], float(w[i]), 'REPLACE')
    k = o.modifiers.new('t', 'CLOTH'); s = k.settings; s.quality = 5; s.mass = .35; s.tension_stiffness = s.compression_stiffness = 30; s.shear_stiffness = 8; s.bending_stiffness = raideur
    s.air_damping = 2.; s.tension_damping = s.compression_damping = 10; s.vertex_group_mass = 'tenu'; s.pin_stiffness = 1; c = k.collision_settings; c.distance_min = .005; c.collision_quality = 2; c.use_self_collision = soi; c.self_distance_min = .006; k.point_cache.frame_end = images
    for i in range(1, images+1): S.frame_set(i)
    Q = np.empty(n*m*3); o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get('co', Q); print('TISSU', P.shape, f'{time.time()-t0:.0f}s nan', np.isnan(Q).any(), 'min', Q.reshape(-1, 3).min(0).round(2), 'max', Q.reshape(-1, 3).max(0).round(2), flush=True); return Q.reshape(P.shape)


def fronces(a, n, s, nerf=.55):
    """Ondes de fronce irregulieres : n plis, largeur et creux variables."""
    p = V(1, 0, 0)*np.cos(a)[..., None]+V(0, 1, 0)*np.sin(a)[..., None]; ph = a*n+nerf*3.4*bruit(p, 2.3, s)
    return np.sin(ph)*(1+.45*bruit(p, 3.1, s+5))


def jupe0():
    """Robe froncee sous la poitrine, deja evasee ; 240 colonnes, 92 rangs."""
    a = np.linspace(0, 2*np.pi, 240, endpoint=False)[:, None]; t = np.linspace(0, 1, 92)[None]; z = 1.135-1.20*t
    e = t**.8; rx, ry = .128+(.265-.128)*e, .106+(.275-.106)*e; f = fronces(a+.10*np.sin(3*a)*t, 23, 3)*(.013+.019*e)
    return np.stack([(rx+f)*np.cos(a), -.004+(ry+f)*np.sin(a)-.03*e, np.maximum(z, .004+.02*t*np.abs(f)/.03) + 0*a], -1), np.broadcast_to((t < .02)*1., (240, 92))


def rabat0():
    """Rabat du peplos : tendu aux deux epaules, libre jusqu'aux hanches."""
    u = np.linspace(-1, 1, 110)[:, None]; t = np.linspace(0, 1, 78)[None]; g = np.abs(u)
    x = u*(.158+.052*np.minimum(t*3, 1)); y = -.125-.055*np.sqrt(np.clip(1-u**2, 0, 1))-.02*(t > .1)+.016*np.sin(u*24+1.6*np.sin(u*5))*lisse(.02, .3, t)+.10*lisse(.72, 1., g)
    z = 1.462-.53*t-.075*(1-g**2)*(1-t)**1.0+.012*np.sin(u*7)*t; y = y+(.10+.045*(1-g))*lisse(.2, 0, t)*g**2
    return np.stack(np.broadcast_arrays(x, y, z), -1), np.broadcast_to((g > .90)*(t < .035)*1., (110, 78))


def voile0():
    """Voile pris sous la couronne, ouvert devant ; le tour va de la tempe droite a la gauche par le dos."""
    n, m = 250, 120; u = np.linspace(-1, 1, n)[:, None]; t = np.linspace(0, 1, m)[None]; lg = 1.70*t
    a = np.radians(90)+u*np.radians(128-6*t); r = np.interp(lg, [0, .10, .30, .50, .75, 1.7], [.094, .115, .235, .345, .385, .385]); z = np.interp(lg, [0, .10, .30, .50, .75, 1.7], [0, -.085, -.215, -.325, -.55, -1.50])
    f = fronces(a, 19, 11)*np.interp(lg, [0, .1, .4, 1.7], [.007, .012, .024, .028]); c = T(0, -.045, .80); ar = np.sin(a); e = np.where(ar > 0, .80, 1.)*np.ones_like(t); dev = lisse(0, .30, lg)
    P = np.stack([c[0]*(1-dev)+(r+f)*np.cos(a), c[1]*(1-dev)+.02*dev+(r+f)*ar*(1.18*(1-dev)+e*dev), c[2]+z+0*a], -1); bord = (AX@V(0, 1, 0))[2]*(r+f)*(-ar)*1.18; P[..., 2] += bord*(1-lisse(0, .12, lg)); return P, np.broadcast_to((t < .012)*1., (n, m))


def mannequin(gonfle=0.):
    F = Champ((-.40, -.42, -.03), (.40, .30, 1.85), .016); tronc(F); jambes(F); bras(F, gonfle); crane(F); return F.maille(True)


def socle_plat(): return V((-.6, -.6, 0), (.6, -.6, 0), (.6, .6, 0), (-.6, .6, 0)), np.array([[0, 1, 2, 3]])


def coque_jupe(J):
    """Enveloppe lisse de la robe tombee, obstacle du voile."""
    P = J.reshape(-1, 3); n, m = 40, 24; a = np.arctan2(P[:, 1], P[:, 0]); r = np.hypot(P[:, 0], P[:, 1]); i = ((a/(2*np.pi) % 1)*n).astype(int) % n; Z = np.linspace(0, 1.1, m); j = np.clip((P[:, 2]/1.1*(m-1)).round().astype(int), 0, m-1); R = np.zeros((n, m)); np.maximum.at(R, (i, j), r)
    for _ in range(3): R = (np.roll(R, 1, 0)+2*R+np.roll(R, -1, 0))/4
    b = (np.arange(n)+.5)/n*2*np.pi; return np.stack([R*np.cos(b)[:, None], R*np.sin(b)[:, None], np.broadcast_to(Z, R.shape)], -1).reshape(-1, 3), quads(n, m, True)


def lu(cache, nom): return np.load(f'{cache}/{nom}.npz')


def jupe(cache): np.savez(cache+'/jupe.npz', jupe=tombe(*jupe0(), [mannequin(), socle_plat()], 45, True))


def rabat(cache): np.savez(cache+'/rabat.npz', rabat=tombe(*rabat0(), [mannequin(), coque_jupe(lu(cache, 'jupe')['jupe'])], 40))


def voile(cache): np.savez(cache+'/voile.npz', voile=tombe(*voile0(), [mannequin(.012), socle_plat(), coque_jupe(lu(cache, 'jupe')['jupe'])], 55))


# ------------------------------------------------------------------ visage
OEIL = V(.138, .262, .500)                   # centre du globe gauche, unites de tete
GLOBE, PAUPIERE = .066, .0745
HAUTE, BASSE = np.radians([13., -13.])       # ouverture des paupieres : regard mi-clos, tourne vers la nef
FENTE = V((.05, .43, .86), (.085, .405, .74), (.075, .40, .665), (.125, .365, .60), (.138, .34, .50), (.150, .330, .395), (.118, .355, .325), (.152, .315, .245), (.120, .315, .165), (.150, .235, .085), (.128, .13, -.02))
RAMEAUX = [V((.085, .405, .74), (-.005, .432, .705), (-.045, .43, .735)), V((.125, .365, .60), (.215, .285, .640), (.262, .20, .625)), V((.150, .330, .395), (.232, .265, .355), (.262, .19, .375)), V((.118, .355, .325), (.052, .40, .285)), V((.120, .315, .165), (.055, .375, .115), (.03, .37, .055))]


def local(x, y, z):
    """Coordonnees de tete d'un point du corps."""
    p = np.stack([x-OT[0], y-OT[1], z-OT[2]], -1)/HT; return p@AX


class Tete:
    """Volumes donnes en unites de tete, poses dans un Champ."""

    def __init__(self, F): self.F = F
    def e(self, o, r, k=.03, s=1, R=None): self.F.e(T(*o), V(*r)*HT, AX if R is None else AX@R, k*HT, s)
    def c(self, a, b, ra, rb, k=.03, s=1): self.F.c(T(*a), T(*b), ra*HT, rb*HT, k*HT, s)
    def deux(self, f):
        for s in (-1, 1): f(s)


# hauteur, demi-largeur, saillie du visage, en unites de tete
OVALE = V((-.012, .050, .30), (.02, .105, .355), (.06, .142, .378), (.10, .168, .385), (.14, .188, .376), (.20, .210, .382), (.28, .231, .383), (.35, .247, .384), (.42, .260, .386), (.50, .267, .390), (.58, .270, .400), (.66, .270, .404), (.74, .258, .390), (.82, .200, .310), (.88, .11, .19), (.91, .05, .10))


def ovale(H):
    """Visage en oeuf : section en superellipse dont largeur et saillie varient avec la hauteur."""
    from numpy import interp
    A = .04; m, M = T(0, .06, .46)-.62*HT, T(0, .06, .46)+.62*HT; u = np.linspace(OVALE[0, 0], OVALE[-1, 0], 200); L, S = (np.convolve(np.pad(interp(u, OVALE[:, 0], OVALE[:, i]), 12, 'edge'), np.hanning(27)[1:-1]/np.hanning(27).sum(), 'valid') for i in (1, 2))
    def f(x, y, z):
        q = local(x, y, z); w = interp(q[..., 2], u, L); d = np.where(q[..., 1] > A, interp(q[..., 2], u, S)-A, .30); r = ((np.abs(q[..., 0])/w)**2.25+(np.abs(q[..., 1]-A)/d)**2.25)**(1/2.25); return np.maximum((r-1)*np.minimum(w, d), np.maximum(u[0]-q[..., 2], q[..., 2]-u[-1]))*.85*HT
    H.F.libre(m, M, f, .05*HT)


def masse_tete(H):
    H.e((0, -.05, .66), (.312, .41, .34)); H.e((0, .125, .66), (.258, .275, .27), .06); ovale(H); H.e((0, .318, .070), (.062, .072, .056), .06)
    for s in (-1, 1): H.c((s*.172, .02, .215), (s*.062, .255, .058), .046, .050, .09); H.e((s*.160, .235, .418), (.070, .062, .040), .06)
    H.c((0, -.10, .22), (0, -.16, -.45), .190, .205, .07)
    for s in (-1, 1): H.c((s*.18, -.05, .22), (s*.045, .015, -.40), .042, .040, .07)


def nez_bouche(H):
    H.c((0, .366, .600), (0, .452, .350), .026, .030, .045)
    for s in (-1, 1): H.c((s*.016, .356, .560), (s*.038, .392, .345), .020, .034, .04)
    H.e((0, .456, .338), (.034, .036, .030), .03)
    for s in (-1, 1):
        H.e((s*.046, .412, .320), (.025, .040, .028), .022); H.e((s*.021, .432, .290), (.0125, .025, .013), .010, -1)
    H.e((0, .325, .205), (.118, .080, .082), .07); H.e((0, .424, .268), (.011, .018, .024), .025, -1)
    for s in (-1, 1):                          # arc de Cupidon, coins un peu tombants
        H.c((s*.018, .405, .2330), (s*.060, .387, .2270), .0180, .0155, .016); H.c((s*.060, .387, .2270), (s*.107, .346, .2070), .0155, .006, .014)
        H.c((s*.0, .403, .185), (s*.053, .386, .186), .0230, .0195, .016); H.c((s*.053, .386, .186), (s*.098, .350, .199), .0195, .006, .014)
        H.c((0, .428, .2100), (s*.057, .409, .2100), .0058, .0055, .006, -1); H.c((s*.057, .409, .2100), (s*.115, .348, .2015), .0055, .0045, .006, -1)
    H.e((0, .405, .137), (.060, .026, .016), .04, -1)


def paupieres(H, s):
    """Globe lisse, deux paupieres epaisses ouvertes entre deux plans qui se rejoignent aux coins."""
    O = V(s*OEIL[0], *OEIL[1:]); H.e(O, (GLOBE,)*3, .004)
    av = np.sqrt(PAUPIERE**2-.070**2); m = T(*O)-PAUPIERE*1.3*HT; M = T(*O)+PAUPIERE*1.3*HT
    def f(x, y, z):
        q = local(x, y, z)-O; a, b, c = q[..., 0]*s, q[..., 1]-av, q[..., 2]+.10*q[..., 0]*s*-1; r = np.linalg.norm(q, axis=-1)-PAUPIERE; vide = np.minimum(np.sin(HAUTE)*b-np.cos(HAUTE)*c, -np.sin(BASSE)*b+np.cos(BASSE)*c); return np.maximum(r, vide)*HT
    H.F.libre(m, M, f, .010*HT)
    H.c((s*.072, .325, .560), (s*.150, .318, .574), .0085, .0095, .02); H.c((s*.150, .318, .574), (s*.212, .262, .545), .0095, .006, .02)


def yeux(H):
    for s in (-1, 1):
        H.c((s*.040, .352, .600), (s*.125, .330, .628), .022, .026, .04); H.c((s*.125, .330, .628), (s*.215, .232, .600), .026, .020, .04)
        H.e((s*.142, .372, .520), (.088, .060, .062), .035, -1); H.e((s*.062, .385, .505), (.030, .040, .050), .03, -1)
    for s in (-1, 1): paupieres(H, s)


def brisee(P, n, ecart, graine):
    """Ligne cassee : chaque segment recoupe n fois avec un ecart au hasard."""
    g = np.random.default_rng(graine); R = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        for t in np.linspace(0, 1, n+1)[1:]: R.append(a+(b-a)*t+(g.normal(0, ecart, 3)*(t < 1)))
    return np.array(R)


def surface(H, P):
    """Ramene chaque point P sur la peau, le long du rayon horizontal qui part de l'axe de la tete."""
    R = []
    for p in P: d = unit(V(p[0], p[1]-.02, 0)); t = np.linspace(.62, .05, 400); Q = V(0, .02, p[2])+t[:, None]*d; k = np.argmax(H.F.lit(OT+Q@AX.T*HT) < 0); R.append(Q[k])
    return np.array(R)


def lezarde(H):
    """Fente en coin qui s'enfonce vers l'axe de la tete, et orbite videe."""
    def fend(P, r, fond):
        P = surface(H, P); r = np.asarray(r)*(1+.25*np.sin(np.arange(len(P))*2.3)); c = V(0, .02, 0); return [([T(*(p+unit((c-p)*[1, 1, 0])*k)) for p in P], r*e*HT) for k, e in ((-.012, 1.2), (.022, .9), (.058, .65), (.095, .4)) if k <= fond]
    P = brisee(FENTE, 3, .0075, 4); L = fend(P, np.interp(P[:, 2], [-.16, .1, .5, .7, .86], [.011, .015, .030, .021, .012]), .1)
    for i, R in enumerate(RAMEAUX): B = brisee(R, 3, .007, 10+i); L += fend(B, np.linspace(.0125, .004, len(B)), .03)
    for Q, r in L: H.F.ligne(Q, r, .004*HT, -1)
    O = V(.142, .30, .500); m, M = T(*O)-.24*HT, T(*O)+.24*HT
    def trou(x, y, z):
        q = local(x, y, z)-O; w = q/V(.098, .20, .080); a = np.arctan2(w[..., 2], w[..., 0]); r = np.sqrt((w**2).sum(-1)); return (r-1-.07*np.sin(3*a+1.)-.30*fbm(q+7, 11., 3, 3))*.07*HT
    H.F.libre(m, M, trou, .006*HT, -1)


def tete_pleine(fendue=True, h=.0016):
    F = Champ((-.105, -.215, 1.375), (.105, .055, 1.80), h); H = Tete(F); masse_tete(H); nez_bouche(H); yeux(H)
    if fendue: lezarde(H)
    return F


def visage(cache): F = tete_pleine(); v, q = F.maille(True); np.savez(cache+'/visage.npz', v=v, q=q)


# ------------------------------------------------------------------ mains
DOIGTS = [(.030, .088, .095, .0092, .055), (.0085, .092, .105, .0095, .012), (-.013, .088, .098, .0090, -.035), (-.033, .078, .078, .0080, -.11)]   # lateral, base, longueur, rayon, ecart
PARTS = (.45, .30, .25)
MAIN = 1.16                                  # mains un peu grandes, elles se lisent d'en bas
PRISE_N, PRISE_R = .031, .0185               # centre et rayon de la poignee dans la paume


class Main:
    """Repere de la main : d vers les doigts, n sort de la paume, l vers le pouce."""

    def __init__(self, F, W, d, n, gauche):
        self.F, self.W = F, W; d = unit(d); n = unit(n-d*(n@d)); self.B = np.stack([np.cross(d, n)*(-1 if gauche else 1), d, n], 1)
    def __call__(self, l, d, n): return self.W+self.B@V(l, d, n)*MAIN
    def c(self, a, b, ra, rb, k=.006, s=1): self.F.c(self(*a), self(*b), ra*MAIN, rb*MAIN, k, s)
    def e(self, o, r, k=.006, s=1): self.F.e(self(*o), V(*r)*MAIN, self.B, k, s)


def paume(M, prof=.6):
    M.e((-.002, .050, -.002), (.041, .050, .0145), .012); M.c((.014, .010, -.001), (.027, .080, -.002), .016, .0125, .014); M.c((-.012, .008, -.001), (-.029, .072, -.001), .0155, .0115, .014)
    M.c((0, -.045, -.002), (0, .012, -.002), .0245, .0225, .015); M.e((.026, .036, .009), (.0165, .031, .0125), .012); M.e((-.026, .034, .0075), (.0125, .034, .0105), .012)
    M.e((0, .052, .017), (.017, .024, .008), .014, -1)
    for l, d, *_ in DOIGTS: M.c((l*.45, .030, -.0135), (l, d-.006, -.0095), .0022, .0030, .006); M.e((l, d, -.003), (.0100, .0105, .0105), .006)


def doigt(M, P, r, ongle=None):
    """Trois phalanges effilees, pulpe cote paume, ongle cote dos."""
    for i in range(3):
        a, b = P[i], P[i+1]; ra, rb = r*(1.02-.09*i), r*(.93-.09*i); M.c(a, b, ra, rb, .0022)
        if i: M.c(a-(b-a)*.10, a+(b-a)*.10, ra*1.05, ra*1.05, .0022)
        if ongle is not None: t = unit(b-a); n = -unit(ongle-t*(ongle@t)); M.c(a+(b-a)*.32+n*ra*.20, a+(b-a)*.72+n*rb*.20, ra*.90, rb*.93, .0022)
    if ongle is not None: t = unit(P[3]-P[2]); n = unit(ongle-t*(ongle@t)); o = P[3]-t*r*.35+n*r*.50; M.c(o-t*r*.45, o+t*r*.55, r*.40, r*.42, .001)


def main_levee(M):
    """Paume ouverte vers la nef, doigts joints et droits, a peine rendus."""
    paume(M)
    for (l, d, lg, r, ec), pl in zip(DOIGTS, (.05, .03, .06, .10)):
        P = [V(l, d, -.001)]; a = pl
        for x in PARTS: P.append(P[-1]+V(np.sin(ec)*np.cos(a), np.cos(ec)*np.cos(a), np.sin(a))*lg*x); a += pl*1.6
        doigt(M, P, r, V(0, 0, -1))
    P = [V(.024, .018, .009), V(.052, .047, .014), V(.0685, .077, .0155), V(.0770, .1045, .0135)]; doigt(M, P, .0112, unit(V(.55, -.25, -.75))); M.e((.040, .034, .010), (.016, .021, .012), .012)


def main_qui_tient(M):
    """Doigts enroules autour de la poignee, pouce referme par-dessus."""
    paume(M); ce = V(0, .088, PRISE_N); R = PRISE_R+.0098
    for i, (l, d, lg, r, _) in enumerate(DOIGTS):
        a = np.radians(-84); P = []
        for x in (0,)+PARTS: a += 2*np.arcsin(min(lg*.98*x/(2*R), 1)); P.append(ce+V(l*.98, np.cos(a)*R, np.sin(a)*R))
        t = [np.arctan2(p[2]-ce[2], p[1]-ce[1]) for p in P]; doigt(M, P, r, V(0, np.cos(t[3]), np.sin(t[3])))
    P = [V(.022, .016, .012), V(.045, .042, .038), V(.0475, .068, .0615), V(.0400, .0945, .0660)]; doigt(M, P, .0112, unit(V(.35, -.1, .95))); M.e((.036, .032, .020), (.015, .021, .014), .012)


AXE_D, FACE_D = V(.05, .10, 1.), V(.10, -1., -.10)          # main droite levee
AXE_G, FACE_G = V(-.10, -1., .02), V(-1., .10, 0.)          # main gauche sur la poignee


def poigne():
    """Centre de la poignee du glaive, a hauteur de la main gauche."""
    return Main(None, POIGNET_G, AXE_G, FACE_G, True)(0, .088, PRISE_N)


def mains(cache):
    R = {}
    for nom, W, d, n, g, f in (('d', POIGNET_D, AXE_D, FACE_D, False, main_levee), ('g', POIGNET_G, AXE_G, FACE_G, True, main_qui_tient)):
        c = W+unit(d)*.085*MAIN; F = Champ(c-V(.13, .145, .145), c+V(.13, .145, .145), .00145); f(Main(F, W, d, n, g)); R[nom+'v'], R[nom+'q'] = F.maille(True)
    np.savez(cache+'/mains.npz', **R)

# ------------------------------------------------------------------ corps drape
def rayon_mini(P, z0, z1, n=90, m=70):
    """Rayon interieur d'une nappe autour de l'axe du corps ; nan la ou elle manque."""
    P = P.reshape(-1, 3); a = np.arctan2(P[:, 1], P[:, 0]) % (2*np.pi); i = (a/(2*np.pi)*n).astype(int) % n; j = np.floor((P[:, 2]-z0)/(z1-z0)*m).astype(int); k = (j >= 0) & (j < m)
    R = np.full((n, m), np.inf); np.minimum.at(R, (i[k], j[k]), np.hypot(P[k, 0], P[k, 1])); R[~np.isfinite(R)] = np.nan; return R


def remplit(F, R, z0, z1, k=.008, retrait=.004):
    """Comble l'interieur d'une nappe : r < R(angle, hauteur)."""
    n, m = R.shape
    for j in range(m):
        q = np.isfinite(R[:, j])
        if q.any() and not q.all(): x = np.flatnonzero(q); R[:, j] = np.interp(np.arange(n), np.r_[x-n, x, x+n], np.tile(R[x, j], 3))
    b = np.flatnonzero(np.isfinite(R[0])); R = np.stack([np.interp(np.arange(m), b, R[i, b]) for i in range(n)])
    def f(x, y, z):
        u = (np.arctan2(y, x) % (2*np.pi))/(2*np.pi)*n-.5; w = np.clip((z-z0)/(z1-z0)*m-.5, 0, m-1.001); i = np.floor(u).astype(int); j = w.astype(int); u = u-i; w = w-j
        r = sum(R[(i+a) % n, j+b]*(u if a else 1-u)*(w if b else 1-w) for a in (0, 1) for b in (0, 1)); return np.maximum(np.hypot(x, y)-(r-retrait), np.maximum(z0-z, z-z1))*.8
    r = np.nanmax(R); F.libre((-r, -r, z0), (r, r, z1), f, k)


def bras_nu(F, E, C, P, d):
    """Bras sculpte : deltoide, coude mince, avant-bras renfle qui entre dans le poignet de la main."""
    a = unit(C-E); W = P-unit(d)*.046; F.e(E+a*.02, (.052, .052, .060), k=.03); F.c(E, C, .047, .034, .02); m = C+(W-C)*.32+[0, .004, 0]; F.c(C, m, .031, .0395, .012); F.c(m, C+(W-C)*.75, .0395, .030, .012); F.c(C+(W-C)*.75, W, .030, .0265, .012)


def bracelet(p, P, d):
    """Jonc plat a deux filets, tourne autour du poignet, sur le raccord de la main."""
    r = V((-.021, .0255), (-.021, .0318), (-.0195, .0338), (-.0165, .0342), (-.0145, .0322), (-.0125, .0316), (0, .0322), (.0125, .0316), (.0145, .0322), (.0165, .0342), (.0195, .0338), (.021, .0318), (.021, .0255)); q = Piece().tourne((0, 0, 0), r[:, ::-1], 36, TUILE); q.pose(vers(unit(d)), P-unit(d)*.044); q.q = [scene(x) for x in q.q]; p.plus(q)


def orteils(F, s, C, d):
    d = unit(d); l = np.cross(UP, d)*-s
    for i, (e, g, r) in enumerate(((-.030, .052, .0135), (-.012, .056, .0100), (.003, .051, .0095), (.017, .043, .0090), (.030, .032, .0085))): p = C+d*(.105+g*.55)+l*e; F.c(p-d*.025+[0, 0, .008], p+[0, 0, -.004], r*1.05, r*.95, .008); F.e(p+d*.004, (r, r, r*.9), k=.003)


RESSERRE = .20                               # part de largeur que le voile perd vers l'ourlet


def champ_corps(cache, h=.0045):
    J, R, W = lu(cache, 'jupe')['jupe'], lu(cache, 'rabat')['rabat'], lu(cache, 'voile')['voile']
    x = W[..., 0]-.03; W[..., 0] = .03+x*(1-RESSERRE*lisse(1.02, .15, W[..., 2]))
    F = Champ((-.42, -.42, -.03), (.42, .40, 1.86), h); tronc(F); jambes(F); orteils(F, 1, CHEVILLE_G+[0, 0, -.055], V(.16, -1, 0))
    n, m = J.shape[:2]; F.tissu(J.reshape(-1, 3), quads(n, m, True), .013, .004); remplit(F, rayon_mini(J, .0, 1.12), .0, 1.12)
    n, m = R.shape[:2]; F.tissu(R.reshape(-1, 3), quads(n, m), .011, .005)
    n, m = W.shape[:2]; F.tissu(W.reshape(-1, 3), quads(n, m), .012, .003); r = rayon_mini(W, .06, 1.34); a = (np.arange(len(r))+.5)/len(r)*2*np.pi; dos = np.sin(a) > .25; r[~dos] = np.nan; r = np.where(dos[:, None], np.where(np.isfinite(r), r, np.nanmin(r)), .05); remplit(F, r, .06, 1.34)
    bras_nu(F, EPAULE_D, COUDE_D, POIGNET_D, AXE_D); bras_nu(F, EPAULE_G, COUDE_G, POIGNET_G, AXE_G)
    F.flou(1); z = F.ax[2]; F.D = np.maximum(F.D, (.0-z)[None, None]); return F


def corps(cache):
    F = champ_corps(cache); v, q = F.maille(True); np.savez(cache+'/corps.npz', v=v, q=q); np.savez(cache+'/champ.npz', D=F.D.astype(np.float16), lo=F.lo, h=F.h)

# ------------------------------------------------------------------ couronne et glaive
CEINT = V(0, -.045, .775)                    # centre de la base de la couronne, unites de tete
RX, RF, BANDEAU = .112, .130, .050           # demi-axes et hauteur du bandeau, taille humaine
LANCES = {0: 1., 45: .84, 90: .74, 135: .66, 180: .70}


def cercle_couronne(a, r, z):
    """Point de la couronne : a = 0 devant, r vers le dehors, z le long de l'axe de la tete."""
    q = np.stack(np.broadcast_arrays((RX+r)*np.sin(a), (RF+r)*np.cos(a), z), -1); return T(*CEINT)+q@AX.T


def lance(p, a, H, w, e):
    """Fer de lance a deux pans, collet etrangle, legerement evase."""
    t = np.r_[0, .05, .12, .20, .30, .42, .56, .70, .84, .94, 1.]; k = np.r_[.95, .62, .50, .66, .92, 1., .86, .62, .36, .15, .012]; pr = V([1, 0], [.45, .62], [0, 1], [-.45, .62], [-1, 0], [-.45, -.62], [0, -1], [.45, -.62])
    c = cercle_couronne(a, .004+.055*H*t**1.7/.3, BANDEAU-.006+H*t); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); l = cercle_couronne(a+.01, 0, 0)-cercle_couronne(a-.01, 0, 0); l = unit(l); n = np.cross(l, d)
    P = c[:, None]+pr[None, :, :1]*l*(w*k)[:, None, None]+pr[None, :, 1:]*n[:, None]*(e*np.sqrt(k))[:, None, None]; p.grille(scene(P), fv=True, tuile=TUILE)


def couronne(p, haut):
    """haut : hauteur de la lance de devant."""
    pr = V([0, 0], [.009, 0], [.0125, .004], [.0125, .010], [.0080, .0135], [.0072, .031], [.0105, .0345], [.0135, .040], [.0120, .0465], [.0060, BANDEAU], [0, BANDEAU]); a = np.linspace(0, 2*np.pi, 72, endpoint=False)
    p.grille(scene(cercle_couronne(a[:, None], pr[None, :, 0], pr[None, :, 1])), fu=True, fv=True, tuile=TUILE); g = np.random.default_rng(5)
    for b, h in LANCES.items():
        for s in ((1,) if b in (0, 180) else (1, -1)): lance(p, np.radians(b*s), haut*h*g.uniform(.985, 1.015), .0290, .0105); lance(p, np.radians((b+22.5)*s if b < 180 else 200), haut*.36*g.uniform(.94, 1.06), .0155, .0080) if b < 180 else None
    for k in range(32):
        if k % 4: c = scene(cercle_couronne(np.pi*k/16, .0085, .0225)); r = .0052*ECHELLE*(1.25 if k % 4 == 2 else .8); u = np.linspace(-1.35, 1.35, 5); p.tourne(c, np.stack([r*np.cos(u), r*np.sin(u)], 1), 8, TUILE)


def pointe_couronne(haut): p = Piece(); couronne(p, haut); return max(q[..., 2].max() for q in p.q)


def hauteur_lances():
    """Regle les lances pour que la plus haute touche SOMMET."""
    a, b = .2, .5
    for _ in range(18): m = (a+b)/2; a, b = (m, b) if pointe_couronne(m) < SOMMET else (a, m)
    return (a+b)/2


def glaive(lame, garde):
    """Glaive de juge, pointe tronquee posee au sol ; garde en disque, sans quillons."""
    o = poigne(); R = rot(UP, np.radians(-14.)); z1 = o[2]-.074
    z = np.r_[.004, .010, .03, np.linspace(.07, z1, 20)]; w = np.interp(z, [.004, .010, .05, z1], [.026, .031, .0365, .0425]); e = np.interp(z, [0, z1], [.0075, .0115]); g = .55*lisse(.16, .24, z)
    x = V(-1, -.90, -.34, -.17, 0, .17, .34, .90, 1, .90, .34, .17, 0, -.17, -.34, -.90); y = V(0, .34, 1, 1, 1, 1, 1, .34, 0, -.34, -1, -1, -1, -1, -1, -.34); creux = np.array([0, 0, 0, .6, 1, .6, 0, 0, 0, 0, 0, .6, 1, .6, 0, 0])
    X = w[:, None]*x; Y = e[:, None]*y*(1-g[:, None]*creux); br = np.clip(bruit(np.stack([z*38, 0*z, 0*z], -1), 1., 6)-.35, 0, 1)*.012; X[:, 0] += br; X[:, 8] -= np.roll(br, 7)
    P = o+np.stack([X, Y, np.broadcast_to((z-o[2])[:, None], X.shape)], -1)@R.T; lame.grille(scene(P), fv=True, tuile=1.6)
    for k, inv in ((0, 1), (-1, 0)): c = np.broadcast_to(P[k].mean(0), P[k].shape); n = np.roll(P[k], -1, 0); q = np.stack([c, P[k], n, n] if not inv else [c, n, P[k], P[k]], 1); lame.quads(scene(q), tuile=1.6)
    def tour(prof, seg, bosse=None): p = Piece().tourne((0, 0, 0), prof, seg, 1.4, bosse=bosse); p.pose(R, o); p.q = [scene(q) for q in p.q]; garde.plus(p)
    rayons = lambda P: P*(1+.035*np.cos(np.arctan2(P[..., 1], P[..., 0])*12)*(np.hypot(P[..., 0], P[..., 1]) > .03))[..., None]*[1, .72, 1]
    tour([(0, -.0855), (.030, -.0850), (.046, -.0805), (.0505, -.0755), (.046, -.0705), (.030, -.0660), (.0215, -.0640), (.0195, -.0600), (0, -.0600)], 48, rayons)
    f = [(PRISE_R*MAIN*(.96+.05*(k % 2)), -.0615+k*.0082) for k in range(17)]; tour([(0, -.0620)]+f+[(0, .0700)], 14)
    tour([(0, .0670), (.0175, .0675), (.0200, .0710), (.0165, .0745), (.0260, .0830), (.0305, .0940), (.0265, .1050), (.0150, .1125), (.0085, .1150), (.0075, .1190), (0, .1215)], 18)


# ------------------------------------------------------------------ socle
DEMI_X, DEMI_Y = 4., 3.75
PROFIL = V((0, 0), (.0, .40), (-.05, .45), (-.36, .46), (-.38, .82), (-.42, .86), (-.70, .87), (-.70, .98), (-.64, 1.03), (-.62, 1.10), (-.66, 1.17), (-.78, 1.21), (-.98, 1.30), (-1.02, 1.36), (-1.02, 3.72), (-.98, 3.78), (-.84, 3.86), (-.80, 3.94), (-.86, 4.02), (-.74, 4.14), (-.52, 4.28), (-.40, 4.36), (-.38, 4.52), (-.22, 4.58), (-.20, 4.86), (-.25, 4.93), (-.42, 5.0))     # retrait, hauteur


def contour(r, n=9):
    """Plan du socle au retrait r : rectangle aux angles rentrants arrondis."""
    a, b, c = DEMI_X+r, DEMI_Y+r, .62; P = []
    for sx, sy, d in ((1, -1, 0), (1, 1, 1), (-1, 1, 0), (-1, -1, 1)):
        t = np.linspace(0, np.pi/2, 6); X, Y = a-c*np.cos(t), b-c*np.sin(t); X, Y = (X[::-1], Y[::-1]) if d else (X, Y); P.append(np.stack([sx*X, sy*Y], 1))
    R = []
    for i in range(4): A, B = P[i], P[(i+1) % 4]; t = np.linspace(0, 1, n+1)[1:-1, None]; R += [A, A[-1]+(B[0]-A[-1])*t]
    return np.concatenate(R)


def socle_pierre(p):
    P = np.stack([np.c_[contour(r), np.full(len(contour(r)), z)] for r, z in PROFIL]); P = P+V(0, AXE_Y, SOL); n = fbm(P, 1.1, 3, 21)[..., None]; x = P-V(0, AXE_Y, 0); x[..., 2] = 0; P = P+x/np.linalg.norm(x, axis=-1, keepdims=True)*n*.018
    g = np.clip(fbm(P, 1.7, 3, 40)-.34, 0, 1)*.8*np.isin(np.arange(len(PROFIL)), [1, 2, 4, 5, 7, 8, 9, 22, 23, 24])[:, None]; P = P-(x/np.linalg.norm(x, axis=-1, keepdims=True)+UP*.6)*g[..., None]
    p.grille(P, fv=True, envers=True); h = P[-1]; c = np.broadcast_to(V(0, AXE_Y, SOL+SOCLE), h.shape); m = h*.5+c*.5
    for A, B in ((h, m), (m, c)): p.quads(np.stack([A, np.roll(A, -1, 0), np.roll(B, -1, 0), B], 1), tuile=TUILE)


# hauteur relative aux epaules, demi-largeur, avancee, recul du manteau d'un penitent
MANTEAU = V((0, .285, .43, .35), (.10, .275, .40, .335), (.24, .250, .27, .315), (.40, .222, .175, .270), (.60, .212, .145, .200), (.80, .215, .125, .150), (.93, .190, .100, .115), (1.02, .120, .070, .080))


def manteau(F, S, graine):
    """Etoffe lourde des epaules au sol : cretes rondes, creux vifs, plis plus larges vers le bas."""
    H = S[2]+.05
    def f(x, y, z):
        t = z/H; w, av, re = (np.interp(t, MANTEAU[:, 0], MANTEAU[:, i]) for i in (1, 2, 3)); y = y-S[1]*np.clip((t-.12)/.75, 0, 1)**1.3; d = np.where(y < 0, av, re); a = np.arctan2(x/w, -y/d); r = (np.abs(x/w)**2.2+np.abs(y/d)**2.2)**(1/2.2)
        q = np.stack([np.cos(a)*1.6, np.sin(a)*1.6, t*1.1], -1); g = bruit(q, 1., graine); m = a*5.5+3.2*g+.9*np.sin(2*a+graine); pli = np.sqrt(np.sin(m)**2+.02)-.55; fin = np.sqrt(np.sin(a*11+4*g+1.7*t)**2+.04)-.6
        A = np.interp(t, [0, .25, .6, .9, 1], [.044, .040, .022, .010, .004])*(1+.5*g); return np.maximum((r-1)*np.minimum(w, d)-A*pli-.28*A*fin, np.maximum(-z-.02, z-H))*.7
    F.libre((-.40, -.64, -.02), (.40, .42, H), f, .03)


def capuche(F, S, genre):
    """Capuche tombante, ouverture creusee vers le bas, visage maigre au fond."""
    b = (.62, .85, 1.0)[genre]; d = V(0, -np.cos(b), -np.sin(b)); h = V(0, -np.sin(b), np.cos(b)); t = S+V(0, -.10, (.10, .06, .01)[genre]); R = np.stack([V(1, 0, 0), -d, h], 1)
    F.c(S+[0, .05, -.02], t+h*.02, .105, .100, .05); F.e(t+h*.012, (.103, .130, .128), R, .03); F.c(t+h*.105-d*.03, t+h*.120-d*.085, .035, .018, .05)
    for s in (-1, 1): F.c(t+d*.085+h*.075+[s*.055, 0, 0], t+d*.055-h*.105+[s*.078, 0, 0], .024, .026, .02)
    F.e(t+d*.125-h*.022, (.070, .100, .096), R, .010, -1); F.e(t+d*.022-h*.012, (.052, .055, .074), R, .006); F.c(t+d*.076+h*.018, t+d*.088-h*.018, .009, .013, .008)
    for s in (-1, 1): F.e(t+d*.082+h*.020+[s*.022, 0, 0], (.013, .014, .010), R, .006, -1)


def manche_large(F, E, C, P):
    """Manche ouverte au poignet, poche d'etoffe sous l'avant-bras, main en moufle."""
    d = unit(P-C); F.c(E, C, .066, .060, .03); F.c(C, P, .058, .066, .03); F.ligne([C+[0, 0, -.02], C+(P-C)*.55+[0, .01, -.075], P+[0, .005, -.055]], [.042, .040, .026], .035); F.e(P+d*.045, (.052, .052, .052), k=.008, s=-1); F.c(P-d*.02, P+d*.045, .024, .022, .004)
    return P+d*.045, d


def penitent(genre, h=.0165):
    """Homme a genoux sous un manteau ; genre 0 mains jointes, 1 mains sur la nuque, 2 mains au sol."""
    F = Champ((-.46, -.80, -.02), (.46, .46, 1.12), h); av = (.02, .07, .18)[genre]; S = V(0, -.17-av, (.79, .74, .60)[genre]); manteau(F, S, genre+3); capuche(F, S, genre)
    for s in (-1, 1): F.c((s*.13, -.20, .10), (s*.15, -.36, .085), .10, .085, .07)
    for s in (-1, 1):
        E = S+V(s*.165, .02, -.02); C, P = ((V(s*.225, S[1]-.13, S[2]-.27), V(s*.060, -.45, .56)), (S+V(s*.265, -.20, .00), S+V(s*.085, -.06, .235)), (S+V(s*.215, -.15, -.24), V(s*.17, -.58, .10)))[genre]
        m, d = manche_large(F, E, C, P); u = (unit(V(-s*.15, -.35, 1)), unit(V(-s*1., .25, -.25)), unit(V(0, -1, -.15)))[genre]; F.c(m, m+u*.045, .026, .024, .012); F.c(m+u*.045, m+u*.115, .021, .012, .010); F.c(m+u*.01, m+u*.055+V(0, -.03, .0), .012, .009, .008)
    F.D = np.maximum(F.D, (-F.ax[2])[None, None]); return F.maille(True)


RECUL, TAILLE = .42, 1.95                    # enfoncement dans le de et taille des penitents


def figures():
    """(genre, miroir, position au socle, angle, echelle, faces)"""
    R = []; o = DEMI_X-1.02; q = DEMI_Y-1.02; g = np.random.default_rng(12)
    for i, x in enumerate(np.linspace(-1, 1, 5)*(o-.72)): R.append(((0, 1, 2, 1, 0)[i], (1, 1, -1, -1, -1)[i], V(x, -q+RECUL, 1.30), g.normal(0, .06), TAILLE*g.uniform(.97, 1.02), 1750))
    for s in (-1, 1):
        for i, y in enumerate(np.linspace(-1, 1, 4)*(q-.72)): R.append(((1, 0, 2, 0)[(i+(s > 0)) % 4], -s, V(s*(o-RECUL), y, 1.30), s*np.pi/2+g.normal(0, .06), TAILLE*g.uniform(.97, 1.02), 1000))
    return R


def socle(cache):
    M = [penitent(k) for k in range(3)]; O = {}
    for i, (k, s, c, a, e, n) in enumerate(figures()):
        v, f = allege(*M[k], n); v = v*[s, 1, 1]; f = f[:, ::-1] if s < 0 else f; v = v+fbm(v*3+i*7, 1.2, 2, i)[:, None]*.02; v = (v*e)@rot(UP, a).T+c; dedans = (np.abs(v[:, 0]) < DEMI_X-1.06) & (np.abs(v[:, 1]) < DEMI_Y-1.06); v, f = purge(v, f[~dedans[f].all(1)]); O[f'{i}_v'] = v+V(0, AXE_Y, SOL); O[f'{i}_f'] = f
    np.savez(cache+'/figures.npz', **O)

# ------------------------------------------------------------------ cire, ex-voto, debris
def coulures(F, x0, x1, y, z0, z1, n, g, sens=-1):
    """Cire figee qui deborde d'une arete : filets de longueurs inegales."""
    for x in g.uniform(x0, x1, n):
        L = (z1-z0)*g.uniform(.25, 1.05)**1.3; r = g.uniform(.016, .034); P = [V(x, y-sens*.05, z1+.004), V(x+g.normal(0, .01), y+sens*r*.5, z1-.005), V(x+g.normal(0, .015), y+sens*r*.62, z1-L*.6), V(x+g.normal(0, .02), y+sens*r*.6, z1-L)]; F.ligne(P, [r, r*.9, r*.7, r*1.05], .02)


def cierge(F, o, r, H, g):
    """Cierge entame : bord creuse, coulures sur le fut, flaque au pied."""
    o = V(*o); q = o+V(g.normal(0, .02)*H, g.normal(0, .02)*H, H); F.c(o, q, r*1.03, r, .006); F.e(q+[0, 0, r*.95], (r*.72, r*.72, r*.55), k=.01, s=-1); F.e(o+[0, 0, .003], (r*g.uniform(1.8, 2.8), r*g.uniform(1.6, 2.3), .022), k=.03)
    for a in g.uniform(0, 2*np.pi, 3): d = V(np.cos(a), np.sin(a), 0)*r; L = H*g.uniform(.3, .95); F.ligne([q+d*.85, q+d*1.05-[0, 0, L*.4], q+d*1.08-[0, 0, L]], [r*.16, r*.2, r*.27], .012)


def rangee(F, g, n, x, y, z, r=(.026, .062), H=(.05, .42), vide=0.):
    """Cierges serres sans chevauchement ; vide : demi-largeur laissee libre au milieu."""
    pris = []
    for _ in range(n*12):
        if len(pris) >= n: break
        R = g.uniform(*r); a, b = g.uniform(*x), g.uniform(*y)
        if abs(a) < vide+R or any(np.hypot(a-u, b-w) < R+q+.012 for u, w, q in pris): continue
        pris.append((a, b, R)); cierge(F, (a, b, z), R, H[0]+(H[1]-H[0])*g.random()**1.8, g)


def cire(cache):
    """Marches du socle, puis bouts de la table d'autel ; bras et pied de cire parmi les cierges."""
    R = {}; Y0 = AXE_Y-DEMI_Y; g = np.random.default_rng(8); F = Champ((-3.5, Y0-.16, SOL-.02), (3.5, Y0+.76, SOL+1.75), .0145)
    rangee(F, g, 34, (-3.1, 3.1), (Y0+.10, Y0+.31), SOL+.458); rangee(F, g, 24, (-2.95, 2.95), (Y0+.47, Y0+.63), SOL+.868, H=(.05, .55))
    for x0, x1, n in ((-2.9, -1.7, 13), (-1.1, .5, 17), (1.2, 2.7, 15)): coulures(F, x0, x1, Y0+.03, SOL+.05, SOL+.45, n, g); coulures(F, x0+.2, x1-.1, Y0+.41, SOL+.47, SOL+.86, n-4, g); F.e(((x0+x1)/2, Y0+.2, SOL+.452), ((x1-x0)*.5, .15, .035), k=.03); F.e(((x0+x1)/2, Y0+.55, SOL+.862), ((x1-x0)*.45, .10, .03), k=.03); F.e(((x0+x1)/2, Y0-.02, SOL), ((x1-x0)*.4, .13, .03), k=.04)
    F.D = np.maximum(F.D, (SOL-F.ax[2])[None, None]); v, q = F.maille(); R['s_v'], R['s_f'] = allege(v, q, 9500)
    h = SOL+1.15; F = Champ((-2.2, 102.0, SOL+.35), (2.2, 103.9, h+.55), .0125); g = np.random.default_rng(19)
    for a, b, n in ((-1.95, -1.0, 9), (1.05, 1.95, 7)): rangee(F, g, n, (a, b), (102.45, 103.55), h, (.028, .055), (.04, .36), .95); F.e(((a+b)/2, 102.74, h-.012), (.44, .56, .030), k=.03); coulures(F, a+.12, b-.12, 102.20, h-.27, h, 11, g)
    v, q = F.maille(); R['a_v'], R['a_f'] = allege(v, q, 3200); np.savez(cache+'/cire.npz', **R)


VOTIFS = dict(                                # contours dans un carre unite
    oeil=V((-.5, 0), (-.32, .16), (-.12, .24), (.12, .24), (.32, .16), (.5, 0), (.32, -.16), (.12, -.24), (-.12, -.24), (-.32, -.16)),
    coeur=V((0, -.5), (.22, -.24), (.42, .02), (.46, .24), (.34, .42), (.16, .42), (0, .26), (-.16, .42), (-.34, .42), (-.46, .24), (-.42, .02), (-.22, -.24)),
    jambe=V((-.12, .5), (.14, .5), (.15, .1), (.10, -.28), (.34, -.40), (.36, -.5), (-.10, -.5), (-.08, -.28), (-.15, .1)),
    main=V((-.16, -.5), (.16, -.5), (.18, -.16), (.36, .06), (.30, .14), (.17, .05), (.17, .40), (.10, .42), (.06, .10), (.04, .49), (-.03, .50), (-.05, .10), (-.09, .45), (-.16, .43), (-.14, .06), (-.21, .28), (-.27, .25), (-.22, -.14)),
    lange=V((-.10, .5), (.10, .5), (.17, .40), (.15, .28), (.21, .12), (.18, -.22), (.08, -.5), (-.08, -.5), (-.18, -.22), (-.21, .12), (-.15, .28), (-.17, .40)))


def votif(p, nom, o, n, taille, roulis):
    """Plaque de laiton repoussee, clouee sur la pierre."""
    C = VOTIFS[nom]; D = np.roll(C, -1, 0); C = C if (C[:, 0]*D[:, 1]-C[:, 1]*D[:, 0]).sum() < 0 else C[::-1]; B = vers(n)@rot(UP, roulis); K = [(1., 0), (1.0, .014), (.86, .034), (.45, .050)]; M = C.mean(0); P = np.stack([V(*o)+(np.c_[(C-M)*k*taille, np.full(len(C), z)])@B.T for k, z in K]); p.grille(P, fv=True, tuile=.8); t = P[-1]; c = np.broadcast_to(t.mean(0)+B[:, 2]*.006, t.shape); u = np.roll(t, -1, 0); p.quads(np.stack([t, u, c, c], 1), tuile=.8)


def ex_voto(p):
    """Plaques sur les contremarches et entre les penitents, plus serrees au milieu."""
    g = np.random.default_rng(23); N = list(VOTIFS); Y0 = AXE_Y-DEMI_Y; pris = []
    for k in range(400):
        if len(pris) >= 34: break
        x = g.normal(0, 1.5); z, y = ((SOL+2.45+g.uniform(-.85, .95), Y0+1.02) if g.random() < .55 else (SOL+.65, Y0+.37)); e = g.uniform(.20, .33)
        if abs(x) > 2.75 or any(np.hypot(x-a, z-b) < (e+f)*.56 for a, b, f in pris): continue
        entre = min(abs(x-c[0]) for *_, c, a, _, _ in figures() if abs(a) < .5)
        if z > SOL+1.3 and entre < .40: continue
        pris.append((x, z, e)); votif(p, N[int(g.integers(5))], (x, y-.004, z), V(0, -1, 0), e, g.normal(0, .10))


def bloc_casse(g, r, seg=9):
    """Eclat de pierre a pans, sans face dessous repetee."""
    from forme import rocher
    return rocher(g, r, seg)


def debris(p):
    """Morceaux au pied du socle, hors de la tremie et du passage."""
    g = np.random.default_rng(41)
    for x, y, r in ((-2.25, 111.75, .34), (-2.75, 112.05, .20), (-1.95, 112.15, .13), (-3.3, 111.5, .16), (3.05, 111.95, .24), (3.45, 111.35, .15), (1.75, 112.2, .12), (2.95, 111.2, .11), (3.7, 112.3, .30), (-3.75, 112.4, .18), (-2.5, 110.9, .09), (2.2, 110.7, .08)):
        q = bloc_casse(g, r, 7 if r < .2 else 10); b = min(a[..., 2].min() for a in q.q); p.plus(q.pose(rot(UP, g.uniform(0, 6)), (x, y, SOL-b*.82)))


def morceau_oeil(cache):
    """Le morceau tombe du visage : l'oeil gauche entier, taille dans la tete intacte et pose a terre."""
    F = tete_pleine(False); o = V(OEIL[0]+.004, .30, .505); g = np.random.default_rng(3); N = g.normal(size=(18, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); d = g.uniform(.78, 1.02, 18); L = 1e9
    x, y, z = np.meshgrid(*F.ax, indexing='ij', sparse=True); q = [((x-T(*o)[0])*AX[0, i]+(y-T(*o)[1])*AX[1, i]+(z-T(*o)[2])*AX[2, i])/HT for i in range(3)]; r = (.108, .10, .090)
    f = np.max(np.stack([sum(q[i]/r[i]*n[i] for i in range(3))-e for n, e in zip(N, d)]), 0)*.09*HT; F.D = np.maximum(F.D, f.astype(np.float32)); v, t = F.maille(True); v = ((v-T(*o))@AX)*ECHELLE    # x lateral, y avant, z haut
    M = rot([1, 0, 0], np.radians(-62))@V([-1, 0, 0], [0, -1, 0], [0, 0, 1]); v = v@(rot(UP, np.radians(-20))@V([1, 0, 0], [0, 0, -1], [0, 1, 0])@rot([1, 0, 0], np.radians(14))).T
    v[:, 2] -= v[:, 2].min()+.03; np.savez(cache+'/oeil.npz', v=v+V(2.35, 111.65, SOL), q=t)


# ------------------------------------------------------------------ autel
A_X, A_Y, A_H = 2.1, .8, 1.15                # demi-emprises et hauteur de la table
A_PROFIL = V((-.16, 0), (-.16, .10), (-.19, .13), (-.24, .15), (-.27, .19), (-.27, .80), (-.25, .83), (-.17, .87), (-.12, .92), (-.05, .945), (0, .955), (.0, 1.12), (-.018, 1.145), (-.045, A_H))


def rectangle(r, nx=15, ny=5):
    a, b = A_X+r, A_Y+r; X = np.linspace(-a, a, nx); Y = np.linspace(-b, b, ny); return np.concatenate([np.c_[X[:-1], 0*X[:-1]-b], np.c_[0*Y[:-1]+a, Y[:-1]], np.c_[X[::-1][:-1], 0*X[:-1]+b], np.c_[0*Y[:-1]-a, Y[::-1][:-1]]])


def autel_pierre(p):
    """Corps mouluré et table d'un seul tenant, aretes ecornees."""
    P = np.stack([np.c_[rectangle(r), np.full(len(rectangle(r)), z)] for r, z in A_PROFIL])+V(0, 103, SOL); x = (P-V(0, 103, 0))*[1, 1, 0]; x /= np.linalg.norm(x, axis=-1, keepdims=True); P = P+x*(fbm(P, 1.9, 3, 51)*.010-np.clip(fbm(P, 2.6, 3, 52)-.36, 0, 1)*.16*np.isin(np.arange(len(P)), [10, 11, 12])[:, None])[..., None]
    p.grille(P, fv=True, envers=True)
    nx, ny = 15, 5; h = P[-1]; G = np.zeros((nx, ny, 3)); u, w = np.linspace(-1, 1, nx), np.linspace(-1, 1, ny); G[..., 0] = u[:, None]*(A_X-.045); G[..., 1] = 103+w*(A_Y-.045); G[..., 2] = SOL+A_H
    k = nx+ny-2; G[:, 0] = h[:nx]; G[-1] = h[nx-1:nx-1+ny]; G[::-1, -1] = h[k:k+nx]; G[0, ::-1] = np.r_[h[k+nx-1:], h[:1]]; p.grille(G, tuile=1.6)


def devant(cache):
    """Relief du devant : huit penitents tournes vers la couronne ; les dos restent dans la dalle."""
    M = [penitent(k, .02) for k in range(3)]; O = {}; y0 = 103-A_Y+.27
    for i in range(8):
        s = 1 if i < 4 else -1; j = i % 4; x = -s*(.62+.31*j); k = (0, 2, 0, 1)[(j+(s > 0)) % 4]; v, f = M[k]; w = v@rot(UP, s*np.radians(72)).T; w = w*[.50, .27, .52]*(1+.05*bruit(V(i*3.1, .2, 0), 1.))+V(x, y0+.012, SOL+.205); q = f[w[f][..., 1].min(1) < y0+.004]; w, q = purge(w, q); O[f'{i}_v'], O[f'{i}_f'] = allege_ouvert(w, q, 640)
    np.savez(cache+'/devant.npz', **O)


def allege_ouvert(v, q, n):
    """Comme allege, sans test de volume : la surface est ouverte."""
    g = normales(v, q); w, f = allege(v, q, n); m = np.cross(w[f[:, 1]]-w[f[:, 0]], w[f[:, 2]]-w[f[:, 0]]); i = np.array([np.argmin(((v-c)**2).sum(1)) for c in w[f[::7]].mean(1)]); return (w, f if np.einsum('ij,ij->', m[::7], g[i]) > 0 else f[:, ::-1])


def couronne_autel(p):
    """La couronne en faible relief, au centre du devant, entre deux filets."""
    y = 103-A_Y+.27; q = Piece()
    for a, H, w in ((0, .40, .034), (-.42, .34, .032), (.42, .34, .032), (-.82, .28, .026), (.82, .28, .026), (-.21, .15, .018), (.21, .15, .018), (-.62, .13, .016), (.62, .13, .016)):
        t = V(0, .08, .2, .34, .52, .72, .9, 1); k = V(.8, .52, .62, .98, .9, .52, .16, .01); c = np.stack([np.sin(a)*(.27+.05*t), y-.012-.055*np.cos(a)*(1-.5*t), SOL+.31+H*t], 1); q.grille(np.stack([c+np.outer(w*k, [d, 0, 0])+np.outer(.03-(1-abs(d))*(.03+.032*np.sqrt(k)), [0, 1, 0]) for d in (-1, 0, 1)], 1), tuile=TUILE, envers=True)
    b = np.linspace(-1.15, 1.15, 19); pr = V((.02, 0), (-.012, .004), (-.018, .02), (-.008, .032), (-.008, .062), (-.020, .070), (-.018, .088), (.02, .092)); q.grille(np.stack([np.stack([np.sin(b)*.285, y-.062*np.cos(b)+d, np.full(19, SOL+.235+z)], 1) for d, z in pr], 1), tuile=TUILE); p.plus(q)

# ------------------------------------------------------------------ assemblage
MATIERES = ('pierre claire', 'pave', 'roche')          # meme texture, trois degres de suie
SEUILS = (0, .40, .72, 1.05)


def lisse_normales(v, f, n=5):
    """Normales moyennees de proche en proche, pour choisir l'axe de projection sans mouchetis."""
    m = normales(v, f); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    for _ in range(n): g = m.copy(); [np.add.at(g, e[:, a], m[e[:, b]]) for a, b in ((0, 1), (1, 0))]; m = g/(np.linalg.norm(g, axis=1, keepdims=True)+1e-9)
    return m


def suie(P, n, creux):
    """Part de suie : monte du bas en langues, s'accroche aux creux et aux dessous."""
    h = np.clip((P[:, 2]-SOL)/15.5, 0, 2); langue = fbm(P*[1, 1, .16], .55, 4, 61)*.42+fbm(P, 1.5, 3, 62)*.13
    return np.clip(1.02-1.05*h+langue*(1-.45*h)+.30*creux*(h < 1.4)-.14*n[:, 2], 0, 1.04)


def creusement(v, f):
    """Courbure moyenne signee : positive dans les plis, a deux echelles."""
    n = normales(v, f); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); k = np.bincount(e[:, 0], minlength=len(v))[:, None]+1e-9; s = v
    for _ in range(4): g = np.zeros_like(v); np.add.at(g, e[:, 0], s[e[:, 1]]); s = g/k
    return np.clip(np.einsum('ij,ij->i', s-v, n)*4.5, -1, 1)


def pierre(L, nom, v, f, propre=0., doux=None, tuile=TUILE):
    """Range un maillage triangule par degre de suie, teinte continue d'une matiere a l'autre."""
    c = creusement(v, f); m = lisse_normales(v, f); S = np.clip(suie(v, m, c)-propre, 0, 1.04); t = S[f].mean(1); axe = np.abs(m[f].sum(1)).argmax(1); W = V([1, 2], [0, 2], [0, 1]).astype(int)[axe]; q = v[f][:, [0, 1, 2, 2]]; uv = np.take_along_axis(q, np.repeat(W[:, None], 4, 1), 2)/tuile
    for i, mat in enumerate(MATIERES):
        k = (t >= SEUILS[i]) & (t < SEUILS[i+1]) if i else t < SEUILS[1]
        if not k.any(): continue
        g = 1-(S-SEUILS[i])/(SEUILS[i+1]-SEUILS[i]); g = np.clip(g-.35*np.clip(c, 0, 1)+.30*np.clip(-c, 0, 1)+.10*fbm(v, 2.2, 2, 9), 0, 1); C = np.stack([1+0*g, g, 0*g], 1); L(f"{nom}_{('clair', 'suie', 'noir')[i]}", mat).quads(q[k], uv[k], C[f][:, [0, 1, 2, 2]][k])


def triangles(p):
    """Quads d'une Piece vers un maillage triangule soude."""
    q = np.concatenate(p.q); v, i = np.unique(np.round(q.reshape(-1, 3), 4), axis=0, return_inverse=True); i = i.ravel().reshape(-1, 4); f = np.concatenate([i[:, [0, 1, 2]], i[:, [0, 2, 3]]]); return v, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]


def hors(v, f, F, marge):
    """Retire les faces noyees dans le corps de plus de marge."""
    d = F.lit(v); return purge(v, f[d[f].max(1) > -marge])


def charge_champ(cache):
    Z = lu(cache, 'champ'); F = Champ.__new__(Champ); F.D = Z['D'].astype(np.float32); F.lo = Z['lo']; F.h = float(Z['h']); return F


def finit(p, teinte, ecart=.12):
    """Range les quads pinces en triangles et pose la teinte ; les pieces hors pierre passent ici."""
    for i, q in enumerate(p.q):
        for k in (0, 1, 3): m = np.linalg.norm(q[:, k]-q[:, (k+1) % 4], axis=1) < 1e-6; d = (k+2) % 4; q[m] = np.roll(q[m], -d, 1); p.uv[i][m] = np.roll(p.uv[i][m], -d, 1)
        m = np.linalg.norm(q[:, 2]-q[:, 3], axis=1) < 1e-6; q[m, 3] = q[m, 2]; p.uv[i][m, 3] = p.uv[i][m, 2]
        C = np.zeros(q.shape); C[..., 0] = 1; C[..., 1] = np.clip(teinte+ecart*2*fbm(q, 1.7, 3, 77), 0, 1); p.c[i] = C


BUDGET = dict(corps=68000, visage=17000, main=5200)


def ecrit(cache):
    L = Lot(); F = charge_champ(cache); Z = lu(cache, 'corps'); v, q = Z['v'], Z['q']; dos = lisse(.02, .16, v[:, 1]); v, f = allege(v, q, BUDGET['corps'], .25+.75*dos); pierre(L, 'Serapha_corps', scene(v), f)
    Z = lu(cache, 'visage'); v = Z['v']; loin = 1-lisse(.0, .055, (v-OT)@AX[:, 1]); v, f = allege(v, Z['q'], BUDGET['visage'], .15+.85*loin); v, f = hors(v, f, F, .004); pierre(L, 'Serapha_visage', scene(v), f, .12)
    Z = lu(cache, 'mains')
    for c in 'dg': v, f = allege(Z[c+'v'], Z[c+'q'], BUDGET['main']); v, f = hors(v, f, F, .003); pierre(L, 'Serapha_main_'+c, scene(v), f)
    for P, d in ((POIGNET_D, AXE_D), (POIGNET_G, AXE_G)): p = Piece(); bracelet(p, P, d); pierre(L, 'Serapha_bracelets', *triangles(p))
    couronne(L('Serapha_couronne', 'craie'), hauteur_lances()); glaive(L('Serapha_glaive', 'acier sombre'), L('Serapha_garde', 'laiton vieux'))
    p = Piece(); socle_pierre(p); pierre(L, 'Serapha_socle', *triangles(p)); Z = lu(cache, 'figures')
    for i in range(len(Z.files)//2): pierre(L, 'Serapha_penitents', Z[f'{i}_v'], Z[f'{i}_f'])
    Z = lu(cache, 'cire'); L('Serapha_cire', 'cire').quads(Z['s_v'][Z['s_f']][:, [0, 1, 2, 2]]); L('Autel_cire', 'cire').quads(Z['a_v'][Z['a_f']][:, [0, 1, 2, 2]]); ex_voto(L('Serapha_exvoto', 'laiton vieux'))
    p = Piece(); debris(p); pierre(L, 'Serapha_debris', *triangles(p), .25); Z = lu(cache, 'oeil'); pierre(L, 'Serapha_debris', *allege(Z['v'], Z['q'], 2200), .6)
    p = Piece(); autel_pierre(p); couronne_autel(p); pierre(L, 'Autel_pierre', *triangles(p), .45, tuile=1.6); Z = lu(cache, 'devant')
    for i in range(len(Z.files)//2): pierre(L, 'Autel_relief', Z[f'{i}_v'], Z[f'{i}_f'], .45, tuile=1.6)
    for (nom, mat), p in L.o.items():
        if mat not in MATIERES: finit(p, .85 if mat == 'craie' else .5, .07 if mat == 'craie' else .14)
    os.makedirs(os.path.dirname(SORTIE) or '.', exist_ok=True); T_ = L.ecrit(SORTIE, 46.); [print(f"{o['nom']:26s} {o['matiere']:14s} {o['triangles']:6d}") for o in T_]


ETAPES = {'jupe': jupe, 'rabat': rabat, 'voile': voile, 'visage': visage, 'mains': mains, 'corps': corps, 'socle': socle, 'cire': cire, 'oeil': morceau_oeil, 'devant': devant, 'ecrit': ecrit}
if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--')+1:]; SORTIE, CACHE = A[:2]
    for nom in (A[2].split(',') if len(A) > 2 else ETAPES): t0 = time.time(); ETAPES[nom](CACHE); print('ETAPE', nom, f'{time.time()-t0:.0f}s', flush=True)
