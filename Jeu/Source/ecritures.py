"""Textes du jeu tires de TEXTES.md, et leurs images : python ecritures.py TEXTES.md dossier_art dossier_ressources
LANGUE=en : images anglaises dans Resources/Ecritures_en, depuis le textes_en.json ecrit par anglais.py."""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, ART, RES = sys.argv[1:4]; EN = os.environ.get('LANGUE') == 'en'; SORTIE = RES+'/Ecritures_en' if EN else ART+'/Ecritures'; F = 'C:/Windows/Fonts/'; IM = ART+'/../UI/Polices/'
IDS = {'La règle de la louange': 'regle', "La louange de l'aube": 'aube', 'La Couronne et le Songe': 'couronne', 'À ma mère': 'troisieme', "L'aveu du Primas": 'primas', "Le registre de l'Ignis": 'ignis', 'La première pierre': 'moissons', 'La dernière voix': 'voix', 'Sous la dernière voix': 'reponse',
       'Le règlement des Passeurs': 'reglement', 'La comptine du Ventre': 'ventre', 'La Portée et le Bûcher': 'portee', 'Le compte des Passeurs': 'tombereaux', "À la mère de l'enfant": 'rang', 'À Maelruna': 'maelruna', 'La pierre du dessous': 'dessous', 'Ceux qui sont partis': 'partis', "Ce que l'enfant a écrit": 'josse',
       "L'ordonnance des maisons": 'ordonnance', 'La chanson des fondeurs': 'fondeurs', "La fille de l'allumeur": 'allumeur', "Le registre de l'Hospice": 'hospice', "L'aveu du voisin": 'voisin', 'À Calcidor': 'calcidor', 'Le sabot': 'sabot', 'La pierre de la fontaine': 'fontaine',
       "L'arrêt de la porte": 'arret', 'Le chant des fossoyeurs': 'pelles', 'Le roi et la Dame': 'roi', "L'aveu du Passeur": 'passeur', 'La pierre du champ': 'champ',
       'La chute du Grand': 'rouage', "L'avis aux": 'avis', 'La chanson du mur': 'mur', 'Les maçons': 'macons', 'Le compte de la rue': 'talus', 'Le signe du guetteur': 'guetteur', 'Ce que dit le petit': 'petit', 'La pierre du marché': 'valmyr',
       'Le tarif du passage': 'tarif', "La chanson de l'anguille": 'anguille', 'Le registre du bac': 'bac', "L'aveu de l'apothicaire": 'apothicaire', 'À Vorhuna': 'vorhuna', 'Le passage payé': 'passage', 'La pierre du gué': 'gue',
       'La défense de dormir': 'dormir', 'La chanson de la corde': 'corde', 'Le Roi-Songe et': 'berger', 'Le compte du gardien': 'gardien', "L'aveu du confesseur": 'confesseur', 'À Sannoth': 'sannoth', 'Le foulard': 'foulard', 'La pierre de la nuit': 'nuit',
       "L'aveu de la copiste": 'copiste', "L'édit de l'Aube": 'edit', 'Le chant du four': 'four', "Pourquoi l'Aube": 'tardive', "Le registre de l'infirmerie": 'registre', 'À Ilvena': 'ilvena', 'La part gardée': 'part', 'La pierre des volets': 'volets',
       'La stèle': 'stele', 'La berceuse': 'berceuse', "À l'aimée": 'aimee', 'À Brasmar': 'brasmar', 'À Uzhrael': 'uzhrael', "L'aveu": 'aveu', 'La pierre du sommet': 'sommet',
       "L'appel": 'appel', 'La marche du Vieux': 'marche', "Pourquoi l'auberge": 'serrure', 'À Hael': 'hael', 'À Nerissa': 'nerissa', 'À celui qui': 'lampe', 'Au pied de': 'socle'}
rng = np.random.default_rng(5); SEULS = [l for l in __import__('os').environ.get('LIEU', '').split(',') if l]     # LIEU=mechanarium,ossarium : ne refait que ces images


def passe(nom): return bool(SEULS) and T.get(nom, {}).get('lieu', 'mechanarium') not in SEULS


LIEUX = ['auberge', 'pic', 'abbaye', 'brume', 'paludes', 'faubourgs', 'cimetiere', 'suies', 'mechanarium', 'ossarium']; HOMONYMES = {('faubourgs', 'nerissa'): 'seuils', ('cimetiere', 'ilvena'): 'est', ('cimetiere', 'vorhuna'): 'racines', ('cimetiere', 'lampe'): 'guichet'}


def lit(k):
    """Textes du lieu k, section k+1 du document."""
    t = open(SRC, encoding='utf-8').read().replace('\r', ''); d, f = t.index(f"## {k+1}. "), t.find(f"## {k+2}. "); lieu = t[d:f if f > 0 else len(t)]; r = []
    for b in lieu.split('\n### ')[1:]:
        titre, reste = b.split('\n', 1); m = re.match(r'(.*?) \(([^()]*)\)$', titre); q = [l[2:] if l.startswith('> ') else '' for l in reste.split('\n') if l.startswith('>')]
        i = next(v for d, v in IDS.items() if titre.startswith(d)); r.append(dict(id=HOMONYMES.get((LIEUX[k], i), i), lieu=LIEUX[k], titre=m[1], genre=m[2], corps='\n'.join(q).strip()))
    return r


def coupe(d, t, f, w):
    L = []
    for p in t.split('\n'):
        l = ''
        for m in p.split(' '):
            if l and d.textlength(l+' '+m, f) > w: L.append(l); l = m
            else: l = (l+' '+m).strip()
        L.append(l)
    return L


def use(a, force, grain=3):
    """Ronge une encre : manques et bavures."""
    h, w = a.shape; b = np.asarray(Image.fromarray((rng.random((h//grain+1, w//grain+1))*255).astype('u1')).resize((w, h), 3), float)/255; c = np.asarray(Image.fromarray((rng.random((h//60+2, w//60+2))*255).astype('u1')).resize((w, h), 3), float)/255
    return a*np.clip(1.25-force*(b*.8+c*.7), 0, 1)


def image(nom, masque, coul):
    m = np.clip(masque, 0, 255).astype('u1'); a = np.zeros((*m.shape, 4), 'u1'); a[..., :3] = coul; a[..., 3] = m; Image.fromarray(a).save(f'{SORTIE}/{nom}.png')


def ajuste(texte, police, taille, inter, large, haut):
    """En anglais, reduit la lettre jusqu'a ce que le texte tienne sur le support."""
    d = ImageDraw.Draw(Image.new('L', (8, 8))); t = taille
    while EN and inter*t/taille*len([l for p in texte.split('\n') for l in coupe(d, p, ImageFont.truetype(police, t), large)]) > haut: t -= 1
    return t, inter*t/taille


def page(nom, texte, police, taille, w, h, marge, inter, coul, force=.5, centre=False, lignes=None):
    if passe(nom): return
    if not lignes: taille, inter = ajuste(texte, police, taille, inter, w-2*marge, h-marge)
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); f = ImageFont.truetype(police, taille); y = marge
    for l in lignes or coupe(d, texte, f, w-2*marge): d.text((w/2 if centre else marge+rng.normal(0, 2), y), l, 255, f, anchor='ma' if centre else 'la'); y += inter
    assert y <= h, (nom, y, h); print(nom, 'bas', y, 'sur', h); image(nom, use(np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), float), force), coul)


T = {t['id']: t for k in range(len(LIEUX)) for t in lit(k)}; assert len(T) == 80, T.keys()
os.makedirs(SORTIE, exist_ok=True); os.makedirs(RES, exist_ok=True)
if EN: T = {t['id']: dict(t, lieu=T[t['id']]['lieu']) for t in json.load(open(RES+'/textes_en.json', encoding='utf-8'))['textes']}; assert len(T) == 80
else: json.dump(dict(textes=list(T.values())), open(RES+'/textes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
page('appel', T['appel']['corps'], IM+'IMFellEnglish.ttf', 50, 1024, 820, 70, 56, (22, 15, 10), .7)
page('hael', T['hael']['corps'], F+'segoesc.ttf', 34, 1024, 716, 60, 52, (45, 28, 18), .4)
page('nerissa', T['nerissa']['corps'], F+'LHANDW.TTF', 40, 1024, 716, 60, 56, (38, 26, 22), .45)
page('lampe', T['lampe']['corps'], F+'FRSCRIPT.TTF', 44, 1024, 716, 50, 50, (30, 20, 18), .4)
page('serrure', T['serrure']['corps'], IM+'IMFellEnglish.ttf', 40, 1024, 1150, 90, 50, (30, 22, 18), .4)
SOCLE = ['To the Old Man of the Roads,', 'from the people of Valmyr,', 'that none may lose', 'the way home.'] if EN else ['Au Vieux des Routes,', 'ceux de Valmyr,', 'pour que nul ne se perde', 'en rentrant.']; assert T['socle']['corps'].startswith(' '.join(SOCLE).rstrip('.')), SOCLE
page('socle', '', IM+'IMFellEnglishSC.ttf', 64 if EN else 74, 1024, 512, 90, 100, (12, 10, 9), .75, True, SOCLE)
# le mur : trois couplets, trois mains, au charbon
W, H = 3072, 640; mur = np.zeros((H, W)); C = T['marche']['corps'].split('\n\n'); assert len(C) == 3
for k, (c, pol, t, inter, inc) in enumerate(zip(C, ('BRADHITC.TTF', 'Inkfree.ttf', 'segoepr.ttf'), (98, 92, 74), (124, 112, 118), (-1.2, .8, -2.))):
    im = Image.new('L', (W//3, H)); d = ImageDraw.Draw(im); f = ImageFont.truetype(F+pol, t); y = 60+14*k; L = c.split('\n'); t2 = t
    while max(d.textlength(l, f) for l in L) > W/3-110: t2 -= 2; f = ImageFont.truetype(F+pol, t2)
    for l in L: d.text((56+rng.normal(0, 14), y+rng.normal(0, 5)), l, 255, f, stroke_width=2 if k != 2 else 1, stroke_fill=255); y += inter
    mur[:, k*W//3:(k+1)*W//3] = np.maximum(mur[:, k*W//3:(k+1)*W//3], np.asarray(im.rotate(inc, 3).filter(ImageFilter.GaussianBlur(1.)), float))
image('marche', use(mur, .95, 4), (13, 11, 10))


# Le Pic. Les supports sont, dans l'ordre : cuivre incruste, broderie, trois papiers, metal grave a la pointe, pierre usee.
def grave(nom, texte, police, taille, w, h, marge, inter, coul, force, flou=0., tremble=0.):
    """Lettres centrees, hauteur calculee pour remplir la page."""
    if passe(nom): return
    taille, inter = ajuste(texte, police, taille, inter, w-2*marge, h-marge)
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); f = ImageFont.truetype(police, taille); L = [l for p in texte.split('\n') for l in (coupe(d, p, f, w-2*marge) if p else [''])]; y = (h-inter*len(L))/2; assert y > marge*.4, (nom, y)
    for l in L: d.text((w/2+rng.normal(0, tremble), y+rng.normal(0, tremble*.4)), l, 255, f, anchor='ma'); y += inter
    print(nom, 'lignes', len(L), 'bas', round(y), 'sur', h); image(nom, use(np.asarray(im.filter(ImageFilter.GaussianBlur(.6+flou)), float), force), coul)


grave('stele', T['stele']['corps'], IM+'IMFellEnglishSC.ttf', 76, 1024, 1792, 70, 100, (255, 255, 255), .35)
grave('berceuse', T['berceuse']['corps'], F+'segoesc.ttf', 46, 1024, 1024, 70, 82, (120, 30, 34), .25)
page('aimee', T['aimee']['corps'], F+'LHANDW.TTF', 38, 1024, 716, 46, 51, (40, 28, 20), .4)
page('brasmar', T['brasmar']['corps'], F+'FRSCRIPT.TTF', 54, 1024, 716, 60, 62, (30, 20, 18), .4)
page('uzhrael', T['uzhrael']['corps'], F+'segoesc.ttf', 33, 1024, 716, 56, 57, (38, 30, 34), .5)
grave('aveu', T['aveu']['corps'], F+'Inkfree.ttf', 58, 1024, 1024, 60, 66, (255, 255, 255), .5, 0., 6.)
grave('sommet', T['sommet']['corps'], IM+'IMFellEnglishSC.ttf', 84, 1024, 1024, 90, 104, (14, 13, 13), 1.0, 1.6, 2.)


# L'Abbaye : affiche d'imprimeur, peinture sur chaux, craie, registre, trois papiers, pierre gravee.
page('edit', T['edit']['corps'], IM+'IMFellEnglish.ttf', 38, 1024, 716, 60, 45, (24, 16, 12), .5)
grave('four', T['four']['corps'], F+'segoepr.ttf', 56, 1280, 1024, 60, 92, (96, 30, 22), .75, .4, 3.)
grave('tardive', "The Dawn\nwho came\nlate" if EN else "L'Aube\nqui arriva\nen retard", F+'segoesc.ttf', 128, 1024, 700, 50, 190, (225, 222, 210), .8, .8, 5.)
page('registre', T['registre']['corps'], F+'LHANDW.TTF', 33, 1024, 716, 60, 47, (32, 22, 18), .4)
page('copiste', T['copiste']['corps'], F+'FRSCRIPT.TTF', 42, 1024, 716, 46, 49, (34, 24, 20), .4)
page('ilvena', T['ilvena']['corps'], F+'segoesc.ttf', 34, 1024, 716, 50, 53, (40, 26, 26), .45)
page('part', T['part']['corps'], F+'LHANDW.TTF', 36, 1024, 716, 40, 48, (40, 28, 20), .4)
grave('volets', T['volets']['corps'], IM+'IMFellEnglishSC.ttf', 88, 1536, 512, 70, 120, (12, 11, 10), .8, .5, 1.)


# La Brume : affiche d'imprimeur, quatre piquets entailles, page d'almanach, trois papiers, pierre gravee.
page('dormir', T['dormir']['corps'], IM+'IMFellEnglish.ttf', 66, 1024, 910, 84, 82, (24, 16, 12), .75)
V = [l for l in T['corde']['corps'].split('\n') if l]; assert len(V) == 8
for k in range(4): grave(f'corde_{k}', '\n'.join(V[2*k:2*k+2]), F+'Inkfree.ttf', 84, 512, 1024, 26, 104, (196, 164, 122), .15, .5, 5.)
page('berger', T['berger']['corps'], IM+'IMFellEnglish.ttf', 52, 1024, 1024, 90, 68, (32, 23, 18), .5)
page('gardien', T['gardien']['corps'], F+'LHANDW.TTF', 39, 1024, 716, 44, 53, (32, 24, 22), .45)
page('confesseur', T['confesseur']['corps'], F+'FRSCRIPT.TTF', 56, 1024, 716, 44, 62, (28, 20, 22), .4)
page('sannoth', T['sannoth']['corps'], F+'segoesc.ttf', 38, 1024, 716, 50, 60, (40, 28, 28), .45)
page('foulard', T['foulard']['corps'], F+'LHANDW.TTF', 39, 1024, 716, 40, 52, (40, 28, 20), .4)
grave('nuit', T['nuit']['corps'], IM+'IMFellEnglishSC.ttf', 86, 1024, 1024, 90, 108, (12, 12, 11), .8, 1.0, 2.)


# Les Paludes : tarif peint, chanson au couteau, registre, trois papiers, pierre gravee sous l'eau.
grave('tarif', T['tarif']['corps'], IM+'IMFellEnglishSC.ttf', 62, 1280, 960, 60, 84, (20, 14, 12), .7, .6, 2.)
grave('anguille', T['anguille']['corps'].replace('\n\n', '\n'), F+'Inkfree.ttf', 46, 768, 1024, 30, 100, (196, 164, 122), .2, .5, 4.)
page('bac', T['bac']['corps'], F+'LHANDW.TTF', 35, 1024, 716, 42, 48, (30, 22, 20), .45)
page('apothicaire', T['apothicaire']['corps'], F+'FRSCRIPT.TTF', 43, 1024, 716, 42, 50, (30, 20, 20), .4)
page('vorhuna', T['vorhuna']['corps'], F+'segoesc.ttf', 35, 1024, 716, 46, 56, (42, 26, 24), .5)
page('passage', T['passage']['corps'], F+'LHANDW.TTF', 35, 1024, 716, 38, 47, (40, 28, 20), .4)
grave('gue', T['gue']['corps'], IM+'IMFellEnglishSC.ttf', 92, 1536, 768, 90, 130, (12, 11, 11), .6, .6, 1.)


# Les Faubourgs : chronique, avis a la chaux sur le rempart, craie au sol et sur les portes, trois papiers, pierre remployee.
CRAIE = (222, 219, 208)
page('rouage', T['rouage']['corps'], F+'LHANDW.TTF', 38, 1024, 716, 50, 54, (34, 24, 18), .45)
grave('avis', T['avis']['corps'], IM+'IMFellEnglishSC.ttf', 58, 1280, 1024, 50, 74, (214, 207, 190), .7, .8, 2.)
grave('talus', T['talus']['corps'], F+'segoepr.ttf', 40, 1024, 1024, 34, 62, CRAIE, .55, .5, 3.)
page('macons', T['macons']['corps'], F+'FRSCRIPT.TTF', 41, 1024, 716, 44, 51, (34, 24, 20), .4)
page('guetteur', T['guetteur']['corps'], F+'segoesc.ttf', 31, 1024, 716, 44, 50, (38, 28, 26), .5)
page('seuils', T['seuils']['corps'], F+'LHANDW.TTF', 36, 1024, 716, 44, 52, (40, 26, 22), .45)
page('petit', T['petit']['corps'], F+'LHANDW.TTF', 36, 1024, 716, 44, 52, (40, 28, 20), .4)
grave('valmyr', T['valmyr']['corps'], IM+'IMFellEnglishSC.ttf', 74, 1536, 640, 80, 104, (12, 11, 10), .8, .8, 1.)
im = Image.new('L', (1920, 1536)); d = ImageDraw.Draw(im); f = ImageFont.truetype(F+'segoepr.ttf', 30 if EN else 39); g = ImageFont.truetype(F+'segoepr.ttf', 120)
def trait(*p): q = [(x+rng.normal(0, 3), y+rng.normal(0, 3)) for x, y in p]; d.line(q, 235, 11, 'curve')
c = 190; y0 = 1440
for k, (n, large) in enumerate([('1', 0), ('2', 0), ('3', 1), ('5', 0), ('6', 1)]):
    y = y0-c*(k+1); xs = [960-c, 960, 960+c] if large else [960-c/2, 960+c/2]
    for a, b in zip(xs[:-1], xs[1:]): trait((a, y), (b, y), (b, y+c), (a, y+c), (a, y)); d.text(((a+b)/2, y+c/2), str(int(n)+xs.index(a)), 220, g, anchor='mm')
d.arc((960-c, y0-c*5-210, 960+c, y0-c*5+210), 180, 360, 235, 11)
V = T['mur']['corps'].split('\n\n'); assert len(V) == 2
for x, v in zip((370, 1550), V):
    for k, l in enumerate(v.split('\n')): d.text((x+rng.normal(0, 6), 480+150*k+rng.normal(0, 6)), l, 255, f, anchor='mm', stroke_width=2, stroke_fill=255)
    assert max(d.textlength(l, f) for l in v.split('\n')) < 730
image('mur', use(np.asarray(im.filter(ImageFilter.GaussianBlur(1.)), float), .7, 4), CRAIE)
im = Image.new('L', (512, 640)); d = ImageDraw.Draw(im); q = np.array([(170, 90), (330, 84), (250, 88), (246, 300), (250, 470), (290, 545), (360, 540), (400, 470)]); d.line([tuple(p+rng.normal(0, 5, 2)) for p in q], 255, 34, 'curve')
image('initiale', use(np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)), float), .8, 5), CRAIE)



# Bandeaux graves du rempart : une priere repetee, raccord en largeur.
W, H = 4096, 512; im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); f = ImageFont.truetype(IM+'IMFellEnglishSC.ttf', 170)
for y, l in ((60, "Veille l'Aube sur la cité \u00b7 que nul ne se taise \u00b7"), (280, "Et que la louange demeure \u00b7 jusqu'au matin \u00b7")):
    m = l.split(' '); w = [d.textlength(t, f) for t in m]; e = (W-sum(w))/len(m); assert 20 < e < 200, e; x = e/2
    for t, u in zip(m, w): d.text((x, y), t, 255, f); x += u+e
creux = np.asarray(im.filter(ImageFilter.GaussianBlur(3.)), float)/255; roc = Image.open(ART+'/Textures/dark_rock_02/dark_rock_02_diff_2k.jpg').convert('RGB').resize((512, 512)); roc = np.tile(np.asarray(roc, float), (1, 8, 1)); rel = np.asarray(Image.open(ART+'/Textures/dark_rock_02/dark_rock_02_nor_gl_2k.jpg').convert('RGB').resize((512, 512)), float); rel = np.tile(rel, (1, 8, 1))/127.5-1
u = np.asarray(Image.fromarray((rng.random((9, 65))*255).astype('u1')).resize((W, H), 3), float)/255; creux = creux*np.clip(1.5-u, .35, 1)
gx = (np.roll(creux, -1, 1)-np.roll(creux, 1, 1))*7; gy = (np.roll(creux, -1, 0)-np.roll(creux, 1, 0))*7; n = np.stack([rel[..., 0]*.6+gx, rel[..., 1]*.6-gy, rel[..., 2]], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
os.makedirs(ART+'/Textures/litanie', exist_ok=True); ecrit = lambda a, s: EN or Image.fromarray(np.clip(a, 0, 255).astype('u1')).save(f'{ART}/Textures/litanie/litanie_{s}_2k.jpg', quality=93)
ecrit(roc*(1-.72*creux[..., None]), 'diff'); ecrit((n+1)*127.5, 'nor_gl'); ecrit(np.stack([255*(1-.6*creux), 0*creux+228, 0*creux], -1), 'arm')


# Le cimetiere : arret d'imprimeur, chanson au couteau, page de livre, quatre papiers, pierre gravee.
rng = np.random.default_rng(431)
page('arret', T['arret']['corps'], IM+'IMFellEnglish.ttf', 56, 1024, 820, 66, 66, (24, 16, 12), .6)
grave('pelles', T['pelles']['corps'], F+'Inkfree.ttf', 43, 768, 1024, 20, 100, (196, 164, 122), .2, .5, 4.)
page('roi', T['roi']['corps'], IM+'IMFellEnglish.ttf', 46, 1024, 716, 50, 57, (32, 23, 18), .45)
page('est', T['est']['corps'], F+'segoesc.ttf', 44, 1024, 716, 48, 70, (44, 28, 24), .45)
page('racines', T['racines']['corps'], F+'FRSCRIPT.TTF', 62, 1024, 716, 40, 66, (36, 24, 20), .5)
page('guichet', T['guichet']['corps'], F+'LHANDW.TTF', 38, 1024, 716, 38, 53, (40, 28, 20), .4)
page('passeur', T['passeur']['corps'], F+'segoesc.ttf', 37, 1024, 716, 36, 56, (34, 26, 28), .45)
grave('champ', T['champ']['corps'], IM+'IMFellEnglishSC.ttf', 72, 1536, 640, 80, 106, (12, 11, 10), .75, .9, 1.)


# Les Suies : ordonnance d'imprimeur, chanson au goudron, page de livre, registre, trois papiers, pierre gravee.
rng = np.random.default_rng(828)
page('ordonnance', T['ordonnance']['corps'], IM+'IMFellEnglish.ttf', 55, 1024, 820, 62, 66, (24, 16, 12), .6)
grave('fondeurs', T['fondeurs']['corps'], F+'segoepr.ttf', 56, 1152, 1536, 30, 98, (10, 8, 7), .3, .5, 5.)
page('allumeur', T['allumeur']['corps'], IM+'IMFellEnglish.ttf', 41, 1024, 716, 50, 50, (32, 23, 18), .45)
page('hospice', T['hospice']['corps'], F+'LHANDW.TTF', 37, 1024, 716, 44, 52, (32, 22, 20), .4)
page('voisin', T['voisin']['corps'], F+'FRSCRIPT.TTF', 47, 1024, 716, 42, 54, (30, 20, 18), .45)
page('calcidor', T['calcidor']['corps'], F+'segoesc.ttf', 35, 1024, 716, 42, 54, (40, 28, 24), .45)
page('sabot', T['sabot']['corps'], F+'LHANDW.TTF', 36, 1024, 716, 40, 50, (40, 28, 20), .4)
grave('fontaine', T['fontaine']['corps'], IM+'IMFellEnglishSC.ttf', 82, 1536, 640, 90, 118, (12, 11, 10), .75, .8, 1.)


# Le Mechanarium : lettres d'or, livre de choeur et sa bande collee, trois mains, pierre ancienne, le dernier feuillet a deux mains.
rng = np.random.default_rng(929)
C = T['aube']['corps']; COURONNE, AUBE = ('White Crown,', 'Late Dawn,') if EN else ('Couronne Blanche,', 'Aube Tardive,'); assert C.startswith(COURONNE)
grave('regle', T['regle']['corps'], IM+'IMFellEnglishSC.ttf', 82, 2048, 768, 50, 98, (214, 158, 62), .3)
page('aube', '', IM+'IMFellEnglish.ttf', 52, 1024, 820, 64, 76, (30, 20, 14), .4, True, [AUBE+C[len(COURONNE):].split('\n')[0]]+C.split('\n')[1:])
page('bande', '', IM+'IMFellEnglish.ttf', 118, 1024, 200, 24, 120, (30, 20, 14), .3, True, [COURONNE])
page('couronne', T['couronne']['corps'], IM+'IMFellEnglish.ttf', 44, 1024, 716, 50, 55, (32, 23, 18), .45)
page('troisieme', T['troisieme']['corps'], F+'BRADHITC.TTF', 47, 1024, 716, 42, 57, (36, 26, 22), .4)
page('primas', T['primas']['corps'], F+'FRSCRIPT.TTF', 48, 1024, 716, 42, 56, (30, 20, 18), .4)
page('ignis', T['ignis']['corps'], F+'segoepr.ttf', 36, 1024, 716, 42, 57, (30, 22, 18), .4)
grave('moissons', T['moissons']['corps'], IM+'IMFellEnglishSC.ttf', 82, 1536, 640, 90, 116, (12, 11, 10), .75, .8, 1.)
page('voix', T['voix']['corps'], F+'segoesc.ttf', 36, 1024, 716, 36, 56, (34, 24, 20), .4)
page('reponse', T['reponse']['corps'], F+'LHANDW.TTF', 35, 1024, 716, 34, 51, (40, 28, 20), .4)

# L'Ossarium : reglement grave, charbon de l'enfant, drap, registre, deux billets, pierre ancienne, mur de l'abri.
rng = np.random.default_rng(1010)
grave('reglement', T['reglement']['corps'], IM+'IMFellEnglishSC.ttf', 86, 2048, 768, 60, 108, (12, 11, 10), .6, .6)
grave('ventre', T['ventre']['corps'], F+'segoepr.ttf', 58, 1152, 1152, 30, 96, (10, 8, 7), .3, .5, 5.)
grave('portee', T['portee']['corps'], F+'segoesc.ttf', 45, 1280, 1024, 60, 76, (34, 20, 16), .45, .3, 2.)
page('tombereaux', T['tombereaux']['corps'], F+'FRSCRIPT.TTF', 56, 1024, 716, 44, 66, (30, 20, 18), .4)
page('rang', T['rang']['corps'], F+'BRADHITC.TTF', 47, 1024, 716, 42, 57, (36, 26, 22), .4)
page('maelruna', T['maelruna']['corps'], F+'segoesc.ttf', 34, 1024, 716, 42, 54, (44, 28, 24), .4)
grave('dessous', T['dessous']['corps'], IM+'IMFellEnglishSC.ttf', 76, 1536, 640, 90, 108, (12, 11, 10), .75, .8, 1.)
grave('partis', T['partis']['corps'], F+'LHANDW.TTF', 58, 1792, 1024, 60, 78, (12, 10, 9), .3, .5, 3.)
im = Image.new('L', (1536, 1024)); d = ImageDraw.Draw(im)
for k in range(6):      # JOSSE six fois : la lettre se redresse a chaque essai
    x = 70+(k % 3)*490; y = 40+(k//3)*170; mal = (1-k/5)**1.2
    for i, c in enumerate('JOSSE'):
        t = int(118+rng.normal(0, 34)*mal); g = Image.new('L', (220, 220)); ImageDraw.Draw(g).text((110, 110), c, 255, ImageFont.truetype(F+'Inkfree.ttf', t), anchor='mm', stroke_width=3, stroke_fill=255)
        if c == 'S' and k < 2 and i == 3: g = g.transpose(Image.FLIP_LEFT_RIGHT)
        g = g.rotate(rng.normal(0, 17)*mal); im.paste(255, (int(x+i*80-60+rng.normal(0, 7)*mal), int(y-30+rng.normal(0, 24)*mal)), g)
f = ImageFont.truetype(F+'Inkfree.ttf', 88); y = 430
for l in coupe(d, T['josse']['corps'], f, 1390): d.text((70+rng.normal(0, 10), y+rng.normal(0, 7)), l, 255, f, stroke_width=2, stroke_fill=255); y += 118
assert y < 1024, y; image('josse', use(np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float), .3, 4), (10, 8, 7))
