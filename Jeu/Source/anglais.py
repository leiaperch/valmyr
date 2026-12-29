"""Version anglaise des textes et des conversations : python anglais.py dossier_valmyr
Lit TEXTES.en.md et DIALOGUES.en.md, les compare a la version francaise, ecrit textes_en.json et dialogues_en.json."""
import glob, json, re, sys
from dialogues import lit, verifie

RACINE = sys.argv[1]; RES = RACINE+'/Jeu/Assets/_Project/Resources'
GENRES = {'proclamation': 'proclamation', 'chanson': 'song', 'conte': 'tale', 'prière': 'prayer', 'lettre': 'letter', 'inscription': 'inscription',
          'monument': 'monument', 'confession': 'confession', 'chronique': 'chronicle'}
ouvre = lambda f: open(f, encoding='utf-8').read().replace('\r', '')


def textes(source):
    r = []
    for partie in source.split('\n## ')[1:]:
        tete, *blocs = partie.split('\n### '); lieu = re.match(r'\d+\. (.+)', tete)[1]
        for b in blocs:
            titre, reste = b.split('\n', 1); m = re.fullmatch(r'(\w+) \| (.+) \((\w+)\)', titre); assert m, titre
            corps = '\n'.join(l[2:] for l in reste.split('\n') if l.startswith('>')).strip()
            r.append(dict(id=m[1], lieu=lieu, titre=m[2], genre=m[3], corps=corps))
    return r


def squelette(d):
    return [(x['id'], x['debut'], x['retour'], [(p['id'], [(q['vers'], q['choix'], q['si']) for q in p['reponses']]) for p in x['repliques']]) for x in d]


F, A = json.load(open(RES+'/textes.json', encoding='utf-8'))['textes'], textes(ouvre(RACINE+'/TEXTES.en.md'))
assert [t['id'] for t in F] == [t['id'] for t in A], 'ids ou ordre differents'
lieux = {}
for f, a in zip(F, A):
    assert lieux.setdefault(f['lieu'], a['lieu']) == a['lieu'], (a['id'], 'lieu')
    assert GENRES[f['genre'].split(',')[0]] == a['genre'], (a['id'], f['genre'], a['genre'])
    assert a['corps'] and '—' not in a['corps']+a['titre'], (a['id'], 'vide ou tiret cadratin')
    assert f['corps'].count('\n') == a['corps'].count('\n'), (a['id'], 'nombre de lignes')
    chiffres = [sorted(re.findall(r'\d+', t['corps'])) for t in (f, a)]
    assert chiffres[0] == chiffres[1], (a['id'], 'chiffres', chiffres)
    rapport = len(a['corps'])/len(f['corps'])
    if not .75 < rapport < 1.2: print('longueur', a['id'], round(rapport, 2))
DF, DA = (lit(ouvre(f'{RACINE}/DIALOGUES{s}.md')) for s in ('', '.en'))
assert squelette(DF) == squelette(DA), 'conversations construites autrement'
for d in DA: verifie(d)
for nom, valeur in (('textes', A), ('dialogues', DA)):
    json.dump({nom: valeur}, open(f'{RES}/{nom}_en.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# L'interface : chaque phrase passee a Traduire, chaque geste et chaque lieu des scenes a sa traduction dans Langue.cs.
CS = RACINE+'/Jeu/Assets/_Project/Scripts/Runtime/'
mots = {json.loads(f'"{k}"') for k in re.findall(r'\["((?:[^"\\]|\\.)+)"\] = "', ouvre(CS+'Langue.cs'))}
ecran = ouvre(CS+'Ecran.cs'); dits = {json.loads(f'"{k}"') for l in (ecran+ouvre(CS+'Trouvaille.cs')).split('\n') if 'Traduire(' in l for k in re.findall(r'"((?:[^"\\]|\\.)+)"', l.split('Traduire(', 1)[1])}
dits |= {json.loads(f'"{k}"') for k in re.findall(r'\] = "(Reprendre [^"]+)"', ecran)}
for scene in glob.glob(RACINE+'/Jeu/Assets/_Project/**/*.unity', recursive=True):
    for v in re.findall(r'^  (?:_geste|_nom): (.+)$', ouvre(scene), re.M): dits.add(re.sub(r'\\x([0-9A-F]{2})', lambda m: chr(int(m[1], 16)), v.strip().strip('"')))
morceaux = {' : ', ' ? ', 'souche', 'coucher', '0', ' %', 'inversé', 'normal', 'oui', 'non', 'francs', 'atténués', 'Image : ', 'Regard vertical : ', 'Balancement de la marche : ', 'Éclairs : ', ''}
assert not dits-mots-morceaux, ('sans traduction', dits-mots-morceaux)
print(len(mots), 'phrases d\'interface')
print(len(A), 'textes et', len(DA), 'conversations en anglais')
