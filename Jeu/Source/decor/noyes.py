"""Noyes avales par le demon : visages et bras humains, modeles une fois puis poses. Repere : y vers l'avant, z vers le haut, metres."""
import numpy as np

V = lambda *a: np.array(a, float)
I3 = np.eye(3)


def c(a, b, ra, rb=None, k=.012): return ('c', V(*a), V(*b), ra, ra if rb is None else rb, k, 1)
def e(p, r, k=.014, s=1): return ('e', V(*p), V(*r), I3, 0, k, s)


def visage(cri, nuque=(0, -.06, -.24)):
    """Tete maigre, orbites creuses ; cri = ouverture de la bouche, de 0 a 1."""
    b = .040*cri; m = -.118-.030*cri
    L = [e((0, -.010, .035), (.076, .098, .090)), e((0, .030, -.030), (.057, .060, .080), .03), c((-.040, .080, .032), (.040, .080, .032), .011, k=.02), c((0, .090, .020), (0, .110, -.020), .008, .012), c((0, -.03, -.07), nuque, .040, .045, .03)]
    for s in (1, -1): L += [c((s*.046, .068, -.014), (s*.068, .012, -.006), .011), c((s*.062, -.005, -.030), (s*.052, .010, m+.040), .013, k=.02), c((s*.052, .010, m+.040), (s*.020, .066, m), .013, k=.02), c((s*.018, -.01, -.09), (s*.030, nuque[1]+.03, nuque[2]), .012, k=.01)]
    L += [c((-.020, .066, m), (.020, .066, m), .015, k=.02)]
    for s in (1, -1): L += [e((s*.031, .094, .008), (.020, .026, .016), .010, -1), e((s*.062, .062, -.062), (.016, .034, .034), .02, -1)]
    L += [e((0, .088, -.066-b*.5), (.021+.004*cri, .050, .008+b), .008, -1)]
    t = np.linspace(0, 2*np.pi, 11); R = [(.026*np.cos(a), .086-.010*abs(np.cos(a)), -.066-b*.5+(.013+b)*np.sin(a)) for a in t]
    return L+[c(R[i], R[i+1], .0055, k=.008) for i in range(10)]


def poing(suite=((.02, -.24, -.05), (.03, -.40, -.13))):
    """Main refermee sur un barreau pose le long de x, avant-bras vers l'arriere."""
    L = [e((0, -.095, .012), (.048, .046, .024), .02), c((0, -.12, .005), suite[0], .026, .024, .02), c(*suite, .026, .034, .02)]
    for i, l in enumerate((.94, 1.05, 1., .82)):
        x = (i-1.5)*.025; P = [(x*.9, -.085, .034), (x, -.030, .034+.040*l), (x*1.05, .040, .030+.036*l), (x*1.05, .070, .010*l), (x, .056, -.034*l)]
        for j in range(4): L += [c(P[j], P[j+1], .0115-.001*j, .0105-.001*j, .006), e(P[j+1], (.0128-.001*j,)*3, .005)]
    P = [(.045, -.095, .0), (.056, -.040, -.048), (.046, .020, -.066), (.034, .052, -.052)]
    return L+[c(P[j], P[j+1], .013-.001*j, k=.008) for j in range(3)]


def bras():
    """Bras tendu vers l'avant, doigts ecartes."""
    L = [c((0, -.30, .02), (.02, .06, -.03), .034, .026, .02), e((.02, .06, -.03), (.031, .033, .031), .02), c((.02, .06, -.03), (0, .34, .02), .029, .018, .02), e((0, .40, .025), (.041, .052, .015), .02)]
    for i, (l, ec) in enumerate(((.90, -.42), (1.05, -.14), (1., .14), (.80, .42))):
        p = V((i-1.5)*.022, .435, .026); d = V(ec, 1., .22); d /= np.linalg.norm(d)
        for j, x in enumerate((.046, .031, .025)): q = p+d*x*l; L += [c(p, q, .0105-.001*j, .0095-.001*j, .006), e(q, (.0112-.001*j,)*3, .005)]; p = q; d = d+V(0, 0, -.42); d /= np.linalg.norm(d)
    P = [(.034, .365, .02), (.074, .400, .010), (.092, .436, .012)]
    return L+[c(P[j], P[j+1], .013-.002*j, k=.008) for j in range(2)]


MODELES = dict(cri=lambda: visage(1.), plainte=lambda: visage(.30), poing=poing, bras=bras, avale=lambda: visage(1., (0, -.26, -.10)), agrippe=lambda: poing(((-.08, -.17, .0), (-.29, -.15, .05))))
