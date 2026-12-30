<p align="center"><img src="docs/images/title.jpg" alt="Écran titre de Valmyr : une route de nuit vers une cité en feu, avec des silhouettes encapuchonnées qui y marchent" width="100%"></p>

<h1 align="center">Valmyr</h1>

<p align="center">Un jeu d'exploration à la première personne dans un royaume tombé, fait avec Unity 6.<br>
<a href="https://www.altaxia.fr/projets/valmyr/">Page du projet</a> · <a href="README.md">Read in English</a></p>

Le royaume est tombé il y a deux ans, et sa cathédrale brûle encore à l'horizon. Josse suit la route que sa femme et son fils ont prise avant lui, et retrouve ce qu'ils y ont laissé. Les morts marchent sur la même route, en longue file, vers la porte de la cité. Les dieux sont tombés aussi, et leurs corps font partie du paysage.

Il n'y a pas de combat. On marche, on fouille, on lit, et six morts se sont arrêtés et acceptent de parler. Ce qu'on leur répond mène à l'une des trois fins.

| | |
|---|---|
| ![Un dieu enchaîné au sommet d'une montagne, sous l'orage](docs/images/peak.jpg) | ![Un colosse tombé, une épée plantée dans le genou, devant un soleil rouge](docs/images/outskirts.jpg) |
| ![Des mains géantes au-dessus d'un cimetière, la cathédrale en feu derrière](docs/images/graveyard.jpg) | ![La grand-rue de la cité qui monte vers la cathédrale en feu](docs/images/soots.jpg) |
| ![Des silhouettes encapuchonnées qui suivent une corde dans la brume](docs/images/mist.jpg) | ![La nef du Mechanarium, bordée de chanteurs en robe](docs/images/mechanarium.jpg) |

## Dans le jeu

- Dix lieux traversés à pied, d'une auberge au bord de la route à un ossuaire sous la cathédrale, puis une dernière scène.
- 80 textes à trouver : lettres, prières, chansons, édits, inscriptions. Ils racontent comment le royaume est tombé et ce que la famille de Josse a traversé.
- Six conversations à choix, et trois fins.
- Français et anglais, y compris les écritures gravées, peintes et clouées dans le décor.
- Clavier et souris. La manette est prévue, mais elle n'a pas encore été essayée.

| Lire | Parler |
|---|---|
| ![Un texte trouvé, tenu dans les mains du joueur](docs/images/reading.jpg) | ![Une conversation avec un mort, avec les réponses possibles](docs/images/dialogue.jpg) |

## La fabrication

```mermaid
flowchart LR
  A[Scripts Python<br>terrain, bâtiments, corps] --> B[Blender Cycles<br>lumière indirecte par sommet]
  B --> C[Importeur Unity maison<br>fichiers .vmsh]
  C --> D[Scripts d'éditeur<br>construction des 11 scènes]
  D --> E[L'application se joue<br>seule pour contrôler]
```

Chaque lieu est parti d'un grand plan, avec un point de vue, une silhouette et une lumière. Le reste s'est construit autour.

- Le décor vient des scripts Python de [`Jeu/Source/decor`](Jeu/Source/decor). Ils écrivent la géométrie, Blender calcule la lumière indirecte de chaque sommet, et un script d'éditeur par lieu construit la scène Unity de zéro.
- Les créatures et la plupart des corps géants sont sculptés par le code, eux aussi. [`rodeur_corps.py`](Jeu/Source/decor/rodeur_corps.py) décrit le démon des marais en volumes, et [`rodeur.py`](Jeu/Source/decor/rodeur.py) en tire un maillage animé avec son squelette.
- Tous les sons sont synthétisés avec NumPy : pluie, tonnerre, chaînes, pas, créatures. Voir [`sons.py`](Jeu/Source/sons.py).
- [`ecritures.py`](Jeu/Source/ecritures.py) dessine les écritures à partir des fichiers de textes, dans les deux langues. Elles sont ensuite projetées comme de l'encre sur le bois, la pierre ou le papier.

### Contrôles

- À la construction d'une scène, [`Pistes.cs`](Jeu/Assets/_Project/Scripts/Editor/Pistes.cs) relève tout ce qu'un marcheur peut atteindre et trouve le chemin de chaque texte. La construction échoue si un texte est hors d'atteinte.
- [`Essais.cs`](Jeu/Assets/_Project/Scripts/Runtime/Essais.cs) fait jouer l'application toute seule avec un clavier virtuel : marcher, lire, parler, mettre en pause, changer de langue. Elle rend un compte rendu et des captures.

### Fluidité

L'objectif est de 60 images par seconde en 1080p sur une puce intégrée Intel Iris Xe. [`Finesse.cs`](Jeu/Assets/_Project/Scripts/Runtime/Finesse.cs) ajuste la définition interne d'après le temps mesuré du processeur graphique. Selon les lieux, le 95e centile de la vue la plus lente est entre 11 et 19 ms par image.

## Ouvrir le projet

1. Installer [Git LFS](https://git-lfs.com), puis cloner avec `git clone --depth 1` (l'historique complet est lourd). Un fichier de décor dépasse la taille permise par GitHub et en a besoin.
2. Ouvrir le dossier `Jeu` avec Unity 6000.0.85f2. Le premier import peut être long.
3. Ouvrir `Assets/_Project/Scenes/Auberge.unity` et lancer Play.

Pour construire l'application Windows depuis Git Bash :

```bash
bash Jeu/Source/unity.sh Valmyr.Edition.Atelier.Livrer build
```

Le résultat arrive dans `Application/Valmyr.exe`.

| Action | Clavier et souris | Manette |
|---|---|---|
| Se déplacer | ZQSD (WASD en QWERTY) ou flèches | Stick gauche |
| Regarder | Souris | Stick droit |
| Courir | Maj gauche | Clic du stick gauche |
| Lire, parler, agir | E ou clic gauche | Bouton du bas |
| Pause | Échap | Start |

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `Jeu/Assets/_Project/Scripts/Runtime` | Le jeu : joueur, file des morts, créatures, conversations, interface, son |
| `Jeu/Assets/_Project/Scripts/Editor` | Un constructeur par lieu, importeurs, matières, relevé des pistes, livraison |
| `Jeu/Assets/_Project/Shaders` | Décor, peau, eau, pluie, fumée, rayons de soleil, encre |
| `Jeu/Source/decor` | Générateurs Python du décor, des morts et des créatures, et cuisson de la lumière dans Blender |
| `TEXTES.md`, `DIALOGUES.md` | Tous les textes et les conversations, dans les deux langues. Ils dévoilent toute l'histoire. |

Les corps d'origine des morts, avec leur squelette, ne sont pas dans le dépôt, donc les scripts qui les façonnent ne peuvent pas être relancés d'ici. Les maillages finis y sont. Certains scripts de sculpture demandent `openvdb` dans le Python de Blender.

## État

Le jeu se joue du début à la fin sous Windows. Il n'est pas encore publié : les sons, la traduction et la manette restent à relire ou à essayer.

## Crédits et droits

- Jeu, textes et code : Altaxia
- Textures photographiées et rochers : [Poly Haven](https://polyhaven.com), CC0. Les autres textures sont calculées par les scripts, voir [`SOURCES.md`](Jeu/Assets/_Project/Art/Textures/SOURCES.md).
- Police : IM Fell English d'Igino Marini, SIL Open Font License

Ce dépôt n'a pas de licence libre. Le code peut être lu et le projet lancé ; pour réutiliser quelque chose, merci de demander.
