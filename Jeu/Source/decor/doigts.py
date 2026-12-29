"""Mains des morts passees sous la grande porte, vues du dedans : blender -b --factory-startup -P doigts.py -- sortie.vmsh
Cinq groupes (Doigts_0 a 4) que le jeu fait avancer et reculer separement."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, bpy, numpy as np
import noyes, rodeur_corps as rc
from forme import rot, fbm, UP
V = lambda *a: np.array(a, float)
PORTE_Y, BAS = 60.88, .34          # face sud du vantail et hauteur du jour
FACES = 760


def allege(v, q, n, bouge=None):
    """Quads -> triangles, n au plus ; bouge(v, normales) deplace les sommets avant la reduction."""
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], q.tolist()); me.update()
    if bouge: a = np.zeros(len(v)*3); me.vertices.foreach_get('normal', a); me.vertices.foreach_set('co', bouge(v, a.reshape(-1, 3)).astype(np.float32).ravel()); me.update()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(n/(2*len(q)), 1); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles(); v = np.array([x.co[:] for x in e.vertices]); f = np.array([x.vertices[:] for x in e.loop_triangles]); bpy.data.objects.remove(o); return v, dehors(v, f)


def dehors(v, f):
    """Faces vers l'exterieur (volume signe positif)."""
    t = v[f]; return f if np.einsum('ij,ij->', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 else f[:, ::-1]


def normales(v, f):
    n = np.zeros_like(v); g = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], g)
    return n/(np.linalg.norm(n, axis=1)[:, None]+1e-12)


def ecrit(chemin, objets):
    tete, corps, pos = [], [], 0
    for nom, mat, v, n, uv, c, t in objets:
        blocs = [np.ascontiguousarray(a).astype(k).tobytes() for a, k in ((v[:, [0, 2, 1]], '<f4'), (n[:, [0, 2, 1]], '<f4'), (uv, '<f4'), (c, '<f4'), (t[:, [0, 2, 1]], '<i4'))]
        tete.append(dict(nom=nom, matiere=mat, sommets=len(v), triangles=len(t), debut=pos)); corps += blocs; pos += sum(map(len, blocs))
    h = json.dumps(dict(objets=tete)).encode(); open(chemin, 'wb').write(np.array([len(h)], '<i4').tobytes()+h+b''.join(corps)); print('DOIGTS', sum(o['triangles'] for o in tete), 'triangles')


def modeles():
    """Main ecartee, main crispee sur le pave, main qui serre le bas du bois."""
    c, e = noyes.c, noyes.e; M = {}
    def main(ecart, plis, avant=1.):
        L = [c((0, -.62, .06), (0, -.28, .03), .042, .034, .02), c((0, -.30, .03), (.01, .06, .0), .034, .025, .02), e((.01, .06, 0), (.031, .034, .029), .02), c((.01, .06, 0), (0, .16, .012), .027, .03, .02), e((0, .20, .012), (.043, .056, .0165), .02)]
        for i, (l, ec) in enumerate(zip((.92, 1.08, 1.02, .82), ecart)):
            p = V((i-1.5)*.0235, .235, .016); d = V(ec, 1., .28); d /= np.linalg.norm(d); L.append(e(p, (.0135, .0135, .0125), .006))
            for j, x in enumerate((.050, .034, .027)):
                q = p+d*x*l*avant; L += [c(p, q, .0108-.0012*j, .0092-.001*j, .005), e(q, (.0116-.0013*j,)*3, .004)]; p = q; d = d+V(0, 0, plis[j]); d /= np.linalg.norm(d)
            L.append(e(p+d*.004, (.0062, .0125, .0042), .002))        # ongle long
        P = [(.036, .150, .006), (.080, .188, -.002), (.098, .228, -.008), (.100, .252, -.016)]
        return L+[c(P[j], P[j+1], .0145-.0018*j, k=.007) for j in range(3)]
    for nom, L in (('ecartee', main((-.46, -.15, .13, .44), (-.42, -.34, -.2))), ('crispee', main((-.34, -.10, .12, .36), (-.95, -.9, -.35))), ('longue', main((-.30, -.10, .09, .30), (-.16, -.20, -.16), 1.12))):
        v, q = rc.maillage([('x', x) for x in L], .0042, V(-.17, -.70, -.14), V(.18, .48, .16)); M[nom] = allege(v, q, FACES)
    return M


def fait(sortie):
    bpy.ops.wm.read_factory_settings(use_empty=True); M = modeles(); g = np.random.default_rng(17); noms = list(M); G = {k: ([], [], [], [], []) for k in range(5)}; pris = []
    for k in range(58):
        for _ in range(60):
            x = g.uniform(-5.9, 5.9); etage = g.random() < .28
            if all(abs(x-a) > (.17 if b == etage else .10) for a, b in pris): break
        else: continue
        pris.append((x, etage)); nom = noms[int(g.integers(3))]; v, f = M[nom]; dessus = g.random() < .2; s = -1 if g.random() < .5 else 1
        v = v*[s, 1, 1]*(g.uniform(.94, 1.2)); f = f[:, ::-1] if s < 0 else f
        R = rot(UP, g.normal(0, .30))@rot([1, 0, 0], g.uniform(-.02, .10) if not etage else g.uniform(.06, .16))@rot([0, 1, 0], np.pi+g.normal(0, .2) if dessus else g.normal(0, .22)); v = v@R.T
        av = g.uniform(.06, .44); v = v+V(x, PORTE_Y+av-.16, 0); v[:, 2] += .028-v[v[:, 1] > PORTE_Y+.05][:, 2].min()+(.085 if etage else 0); trop = v[(v[:, 1] < PORTE_Y+.3)][:, 2].max()-BAS
        if trop > 0: v[:, 2] -= trop
        n = normales(v, f); b = min(int((x+5.9)/11.8*5), 4); L = G[b]; base = sum(map(len, L[0])); a = np.abs(n).argmax(1); uv = np.where((a == 2)[:, None], v[:, :2], np.where((a == 0)[:, None], v[:, 1:], v[:, [0, 2]]))*3.1; t = np.full(len(v), g.uniform(.5, 1.05)); L[0].append(v); L[1].append(n); L[2].append(uv+g.random(2)); L[3].append(np.stack([np.ones(len(v)), t, 0*t], 1)); L[4].append(f+base)
    ecrit(sortie, [(f'Doigts_{k}', 'chair morte', *(np.concatenate(a) for a in L)) for k, L in G.items()]); print('mains', len(pris))


if __name__ == '__main__': fait(sys.argv[sys.argv.index('--')+1])
