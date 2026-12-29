"""Conversations du jeu tirees de DIALOGUES.md : python dialogues.py DIALOGUES.md dossier_ressources"""
import json, re, sys

CLES = ('qui', 'invite', 'debut', 'retour')
REPONSE = re.compile(r'- (.+?) → (\w+)(?: \[(\w+)\])?(?: si (dit|reste))?$')


def lit(texte):
    r = []
    for bloc in texte.split('\n## Conversations\n', 1)[1].split('\n### ')[1:]:
        tete, *suite = bloc.split('\n#### ')
        d = dict(id=tete.split('\n', 1)[0].strip(), **{c: re.search(rf'^- {c} : (.+)$', tete, re.M)[1].strip() for c in CLES}, repliques=[])
        for s in suite:
            lignes = [l.strip() for l in s.split('\n') if l.strip()]
            reponses = [REPONSE.match(l) for l in lignes if l.startswith('- ')]
            assert all(reponses), (d['id'], lignes[0], 'reponse mal ecrite')
            parole = '\n'.join(l[2:] for l in lignes if l.startswith('> '))
            assert parole and len(lignes) == 1+len(reponses)+parole.count('\n')+1, (d['id'], lignes[0], 'ligne inconnue')
            d['repliques'].append(dict(id=lignes[0], texte=parole, reponses=[dict(texte=m[1], vers=m[2], choix=m[3] or '', si=m[4] or '') for m in reponses]))
        r.append(d)
    return r


def verifie(d):
    R = {x['id']: x for x in d['repliques']}
    assert len(R) == len(d['repliques']), (d['id'], 'replique en double')
    assert '—' not in json.dumps(d, ensure_ascii=False), (d['id'], 'tiret cadratin')
    assert not R[d['retour']]['reponses'], (d['id'], 'le retour ne pose pas de question')
    vues, chemins = {d['retour']}, []

    def suit(i, pris, faits):
        assert i not in pris, (d['id'], i, 'boucle')
        vues.add(i)
        assert not R[i]['reponses'] or any(not x['si'] for x in R[i]['reponses']), (d['id'], i, 'aucune reponse toujours possible')
        if not R[i]['reponses']: chemins.append(faits); return
        for x in R[i]['reponses']: suit(x['vers'], pris+[i], faits+[x['choix']]*(x['choix'] != ''))
    suit(d['debut'], [], [])
    assert vues == set(R), (d['id'], 'repliques jamais dites', set(R)-vues)
    assert all(len(c) == 1 for c in chemins), (d['id'], 'chaque chemin fait un choix et un seul', chemins)
    print(d['id'], len(R), 'repliques,', len(chemins), 'chemins, choix', sorted({c[0] for c in chemins}))


if __name__ == '__main__':
    D = lit(open(sys.argv[1], encoding='utf-8').read().replace('\r', ''))
    for d in D: verifie(d)
    json.dump(dict(dialogues=D), open(sys.argv[2]+'/dialogues.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
