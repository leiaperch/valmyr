# Valmyr : état au 28 décembre 2026

Aventure solitaire en première personne, application PC, dans Cinerea deux ans après sa chute. Le joueur remonte la route vers la cathédrale et découvre le monde par les lieux et par 71 textes. On joue Josse, un père déjà mort qui suit sa femme et son fils (`MONDE.md`, « L'histoire »).

## Fichiers

- `MONDE.md` : ce qui s'est passé, l'histoire du père, les dix lieux, la fin, les cachettes, les règles d'écriture.
- `TEXTES.md` : tous les textes, avec leur emplacement dans le décor.
- `DIALOGUES.md` : la règle des fins et les conversations.
- `Application/Valmyr.exe` : l'auberge, le Pic d'Uzhrael, l'Abbaye d'Ilvena, la Brume, les Paludes, les Faubourgs, le cimetière, les Suies, le Mechanarium, l'Ossarium et les champs à l'aube, enchaînés (Windows). `Valmyr_BurstDebugInformation_DoNotShip` ne se distribue pas.
- `Jeu/` : projet Unity 6000.0.85f2 en URP. `Jeu/Source/decor/` : générateurs Python et Blender du décor et des morts.
- `../dark-rp-bot/LORE.md` : lore d'origine, qui fait foi. Il ne se modifie pas depuis ce projet.

## Décidé par Léïa

- Dix lieux : auberge, Pic, Abbaye d'Ilvena, Brume, Paludes, Faubourgs, cimetière, Suies, Mechanarium, Ossarium. Les quatre zones du milieu ont été ajoutées à sa demande, avant le cimetière.
- Une histoire avec de l'émotion et de l'implication : on joue le père mort. Des conversations avec quelques morts, des choix et plusieurs fins (27 décembre 2026).
- Des formes variées, deux prières au plus par lieu.
- Voix de vieille chronique : des faits, des dates, aucune leçon, aucune phrase choc à la fin.
- Les textes passent avant la 3D.
- Chaque nouveau lieu se construit autour de grands plans cinématographiques (demande du 26 décembre), sur le modèle de l'arrivée au colosse : point de vue, silhouette et lumière composés avant le décor.
- La fin : la galerie, les champs à l'aube, la piste vers la Souche, sans retrouver les réfugiés.

## Version anglaise et sortie sur itch.io (28 décembre 2026)

Léïa sort Valmyr sur itch.io plutôt que sur Steam. Rien n'est en ligne.

- Langue : ligne dans les réglages (titre et pause), prise au premier lancement sur la langue du système. `-langue en|fr` l'impose pour un essai.
- Textes : `TEXTES.en.md`, `DIALOGUES.en.md`, puis `python Source/anglais.py` (contrôle que tout est traduit) ; phrases d'interface dans `Langue.cs` ; écritures du décor dans `Resources/Ecritures_en`, produites avec `LANGUE=en` devant `Source/ecritures.py`.
- `Captures/` : 15 plans en PNG 1920 x 1080, sans interface. À refaire avec `$env:VALMYR_TAILLE='1920x1080'` puis `Source/bureau.ps1 <dossier> -vues -photo -popupwindow -lieu X`.
- Reste pour itch.io : page FR et EN, zip sans `Valmyr_BurstDebugInformation_DoNotShip`, mention de l'IA (modèles Artlist), accord des coauteurs éventuels de la bible de Cinerea, écoute des sons au casque.

## À valider

- Les noms propres anglais : the Stump, the Soots, the Outskirts, the Fat Fields, Old Man of the Roads, Lady of Thresholds, the Great Wheel, the Great Bearer, Lord of the Pyre, the Late Dawn, the Dream King, Ashmen, Clockmakers, Ferrymen.
- Les 33 textes ajoutés pour l'histoire (quatre zones, plus un au Mechanarium et un à l'Ossarium) et la lettre du cimetière, reprise en partie.
- Le détail des autres textes : elle en a lu des extraits en conversation, pas forcément le fichier entier.
- Tout ce qui porte la mention « Ajout » dans `MONDE.md`. Quelques inventions restent sans mention : le conte de Hael, le conte du roi et de la Dame, la maison du Roi-Songe, le blé semé sur les morts, les forgerons Ferrox.
- Les textes gardés de l'ancienne écriture, plus lyrique : prières à Hael, Nerissa, Ilvena et Vorhuna, les deux lettres du couple, l'aveu du Passeur.
- Le Pic d'Uzhrael, livré le 24 décembre : rendu, pluie, éclairs, sons (jamais écoutés, ceux de l'auberge non plus).
- L'Abbaye d'Ilvena : rendu, lumière, sons. La cabane en toile et la pluie du Pic, refaites après ses retours. Les mains du père, plus transparentes de lieu en lieu.
- La Brume : rendu, sons. Détails du jeu absents de `LORE.md` : la charrette des deux sœurs et sa trace dans l'herbe, la robe d'enfant pliée.
- Les Paludes : rendu, eau, sons. Détails absents de `LORE.md` : la route noyée où marchent les morts, le berceau devant la cabane, le linge noué au pieu de l'étui, le moulin et ses noyés (tirés de la chanson de l'anguille).
- Les Faubourgs : l'armure du colosse et l'intérieur de sa poitrine, montrés et pas commentés. Sa pose et la lumière du plan d'arrivée sont validées. Détails absents de `LORE.md` : Calcidor et sa chute, le soleil couchant, la Lucerne dans sa poitrine, le neuvième texte, les linceuls et le campement au pied de la tour, la digue.
- Le démon de la faim des Paludes, premier essai de monstre. Son retour du 26 décembre : « pas de cheveux et un aspect plus horrifique ». Refait chauve, avec les noyés avalés ; second retour : « il manque un peu de texture, de bout de chair ». Chair en volume et textures ajoutées ; elle a enchaîné sur « Continue avec les autres lieux ».
- Les cinq autres présences (géant de l'auberge, démons de la rage au Pic, malade de l'Abbaye, mensonge de la Brume, rongeurs des Faubourgs) : images envoyées, avis attendu.
- Quatre détails du Pic qui viennent du jeu et pas de `LORE.md` : l'échafaudage resté devant la poitrine, le plus jeune forgeron mort assis dans la cage avec sa lanterne, les cicatrices du dieu qui s'allument à chaque éclair, la vasque.

Les six rencontres et les trois fins sont validées (« Oui corrige », 27 décembre).

L'auberge est validée (lampe et cité comprises). Repères de lumière tirés de ses retours : ni noire, ni claire, jamais d'extérieur surexposé vu de l'intérieur, et du volume dans les lointains.

## Remis à plus tard par Léïa

- Les couchettes des deux sœurs, dans la Brume : « pas giga réaliste », à reprendre dans une passe de réalisme. Ce qui date le plus : les corps simplifiés, les mains anguleuses, le pli trop régulier des couvertures.

## L'auberge de Hael (premier lieu)

Projet URP neuf, où seuls les modèles utiles ont été copiés. La copie de Cinder Reach en HDRP a été écartée : son HANDOFF relève 107 à 131 ms par image sur ce poste.

Fluidité dans l'application, puce Iris Xe, sur secteur, 13 vues : 12,9 ms par image au pire en 1920×1080 (médiane, échelle de rendu 0,80 à 0,85). Cible : 16,7 ms.

Les sept textes s'atteignent à pied, la file s'arrête devant le joueur et l'écarte, le morceau finit au nord de la route (z = 98).

Lumière de l'auberge : `Ambiance.cs` porte les réglages `Jour` et `Puits` (lumière du trou du toit, dans la salle seulement), `Renvoi` et `Route` (lumière de la route sur la façade). `_Rebond` dans `Decor.shader` dose la lumière cuite. La lanterne est posée par `Lanterne()` dans `Atelier.cs`, avec une carte de ses ombres calculée à la construction (elle ne suit donc pas un objet qui bouge) ; `Lampe` et `PorteeLampe` règlent sa force, `Lampe()` dans `Valmyr.hlsl` la calcule. `_gainInterieur` doit rester bas : à 1,9 il brûlait tout ce qu'on voyait par la porte et les fenêtres.

La cité à l'horizon : `Source/decor/ville.py` écrit `sortie/ville.vmsh` (maisons en terrasses, rempart, cathédrale, foyers et panneaux de fumée), à copier dans `Assets/_Project/Art/Decor/`. La lumière des foyers y est cuite dans les couleurs de sommets. Rendu par `Ville.shader`, `Fumee.shader` et `Brasier.shader` ; la brume de la plaine est dans `Bancs()` de `Valmyr.hlsl`.

## Le Pic d'Uzhrael (deuxième lieu)

Le joueur y arrive par le nord de la route de l'auberge et garde ses textes. Sept textes : stèle, fourreau de l'épée, lange, paume du dieu, chaîne, poitrine (par l'échafaudage), sommet (par le sentier). Sortie au nord, z = 96.

Fluidité, mêmes conditions que l'auberge, 22 vues : 14,3 ms au pire en médiane (devant l'échafaudage). Le 95e centile dépasse 16,7 ms dans 8 vues, jusqu'à 23 ms pendant un éclair.

- `Atelier.cs` porte ce que les deux lieux partagent (décor, lanterne, textes, file, construction), `Auberge.cs` et `Pic.cs` ce qui leur est propre. `Pic.Regler` contient toute la lumière du lieu.
- `Source/decor/pic.py` (terrain, rochers, chaînes, échafaudage) et `uzhrael.py` (le dieu) écrivent dans `sortie/pic/`, `cuire_pic.sh` cuit la lumière. `siege.py` écrit le billot du forgeron.
- `gabarit.py` vérifie que le joueur passe sur tout l'échafaudage : à relancer dès qu'une poutre bouge.
- La cité est celle de l'auberge ; `Pic.Raser` lui retire les collines que le terrain du Pic remplace.

## Le père

- `Mains.cs` et `Main.shader` : mains, alliance d'étain et manches du manteau, visibles quand il tient une feuille. `_Spectre` monte avec le rang du lieu et les textes lus (`Atelier.Etape`) ; l'alliance ne change pas. Essai : `essai.sh <dossier> -mains <texte> -lieu <Lieu>`.
- La pluie du Pic : `Pluie.shader` (gouttes), `Eclat.shader` (éclaboussures), `Goutte.hlsl` (lumière commune). L'abri en toile : `abri.py`, `bache.py`, `bache_sim.py` (tissu simulé par Blender).
- `ecritures.py` : `LIEUX`, `IDS` et le compte de textes (37), à étendre à chaque lieu.

## L'Abbaye d'Ilvena (troisième lieu)

- `Source/decor/abbaye.py` écrit `sortie/abbaye/`, `cuire_abbaye.sh` cuit la lumière et l'installe. `Art/Decor/reperes_abbaye.json` porte les repères des textes.
- `Abbaye.cs` construit la scène. `Pistes.cs` relève tout ce qui s'atteint à pied et trouve seul la place de lecture et le chemin de chaque texte : la construction échoue si un texte est hors d'atteinte. À reprendre pour les lieux suivants.
- Lumière intérieure (`Regler` dans `Abbaye.cs`) : `Nef` et `Jour` pour l'église au toit crevé, `Penombre` pour l'aile ouest, où la lampe du réfectoire ne porte pas, `GainInterieur` pour l'exposition. L'auberge et le Pic gardent les valeurs par défaut.
- Fluidité en 1080p, médiane de la pire vue : auberge 13,4 ms, Pic 13,5 ms, Abbaye 15,2 ms (galerie et puits du cloître). Pointes à 25 ms pendant les éclairs du Pic. Une mesure faussée par une autre charge du poste montre un temps processeur bien au-dessus du temps graphique : la refaire.

## La Brume (quatrième lieu)

- `Source/decor/brume.py` écrit `sortie/brume/` ; `cuire_brume.sh` cuit la lumière (7 minutes) et l'installe. `refaire_brume.sh` régénère le décor en gardant la dernière lumière cuite (`brume.reference.vmsh`), pour une retouche rapide.
- `Brume.cs` construit la scène. `Apparition.shader` : silhouettes dans la brume. `Nappes` dans `Valmyr.hlsl` : épaisseur de la brume. La poitrine des dormeurs se soulève (`_Souffle` dans `Decor.shader`).
- `Source/textures.py` génère les étoffes (`couverture`, `jute`, `toison`) dans `Art/Textures`. Pas de liseré sur ces matières : c'est lui qui donnait l'aspect plastique.
- Les dormeurs couverts ont une capuche et des épaules redrapées (`capuche`, `epaules`), le maillage du corps d'origine étant trop abîmé de près.

- Fluidité en 1080p, 20 vues : 11,8 ms au pire en médiane, 13,8 ms au pire au 95e centile.

## Les Paludes (cinquième lieu)

- `Source/decor/paludes.py` écrit `sortie/paludes/`, `cuire_paludes.sh` cuit la lumière et l'installe. `reporter_cuisson.py <cuit> <neuf> <sortie>` reprend la lumière cuite des objets dont le compte de sommets n'a pas changé, ce qui évite la cuisson après une retouche.
- `Paludes.cs` construit la scène. Sept textes, 49 morts dans l'eau, sortie au nord.
- `Marais.shader` : l'eau lit la couleur et la profondeur de l'écran (reflets, fond visible près du bord). `m_CopyDepthMode` de `Valmyr_Rendu.asset` a changé pour elle, ce qui vaut pour tous les lieux.
- `Herbe.shader` tourne vers l'œil les tiges qui donnent leur demi-largeur dans leurs uv (roseaux) ; l'herbe des autres lieux, sans uv, ne bouge pas.
- `Pistes.cs` arrête la construction au-delà de `LieuFerme` cases : le joueur sort alors du lieu, et le message donne le chemin. Les cloisons invisibles arrêtent les pas, pas le regard.
- Un petit objet posé sur la vase doit être clair et debout, sinon il s'y confond.
- `installer_paludes.py` relève la lumière sous l'auvent de la cabane et sur l'étui, puis copie dans Unity : passer par lui plutôt que par une copie directe.
- Fluidité en 1080p, 22 vues : 12,8 ms au pire en médiane, 15,0 ms au pire au 95e centile.
- Cinq lieux reconstruits, rejoués (recettes a, b, c) et remesurés le 25 décembre. Pire vue, médiane puis 95e centile : auberge 12,4 et 15,1 ms ; Pic 14,2 et 16,4 ; Abbaye 13,3 et 15,6 ; Brume 11,9 et 15,0. Sons jamais écoutés, manette jamais essayée.
- Sept lieux remesurés le 26 décembre avec leurs créatures. Pire vue, médiane puis 95e centile : auberge 11,8 et 14,1 ms ; Pic 14,4 et 16,7 ; Abbaye 13,8 et 16,5 ; Brume 10,9 et 13,4 ; Paludes 18,2 et 19,4 (`l23_nage`) ; Faubourgs 16,7 et 18,2 (`f06_dedans`) ; cimetière 17,6 et 18,6 (`g08_retour`). `Finesse.cs` baisse désormais la définition dès 14,6 ms au lieu de 16,2 : à remesurer.

## Demandes du 26 décembre 2026

- Entrée dans la ville : Léïa trouve qu'il en manque une. Les Suies deviennent le huitième lieu, entre le cimetière et le Mechanarium. Huit textes écrits le 26 décembre, validés par Léïa. Le fil de la famille : l'enfant a calé la porte des morts avec son sabot pour que son père passe.
- Monstres et colosses : elle les trouve trop absents. Ambiance seulement pour l'instant (tableau dans `MONDE.md`). Une présence est posée dans chacun des sept lieux jouables.
- Modèles de départ possibles : `demon.glb` et `seigneur.glb` dans `Jeu/Source/modeles_depart`, peau à refaire pour les gros plans.

## Les Faubourgs (sixième lieu)

- Marché de Cinder Reach repris au pied du rempart, colosse Calcidor couché en travers, épée plantée dans le genou, soleil rouge derrière lui. Neuf textes, la ruelle passe dans sa poitrine.
- **Pose du colosse et lumière du plan de la crête validées par Léïa : ne plus y toucher.** Vue témoin : `f01c`.
- `Source/decor/faubourgs.py`, `colosse.py` et `colosse_jambe.py` écrivent `sortie/faubourgs/`. `ombres.py` calcule l'ombre du soleil (`21,24`). `FILS=3 bash cuire_faubourgs.sh` cuit la lumière sur trois fils (27 minutes en priorité basse).
- Le rempart et les tours projettent leur ombre sur leurs deux faces (`Murs` dans `Faubourgs.cs`), sans quoi le soleil passe entre les pierres.
- `installer_faubourgs.py` copie le décor cuit dans `Art/Decor` et y dégage trois passages (auvent de la cabane e5, jarres t2 et t3). Le relancer après chaque cuisson.
- Les toiles de cabane qui pendent à plus de 1,90 m ne bloquent plus le joueur (`ToileHaute` dans `Faubourgs.cs`) : il lui faut 2,10 m pour enjamber.
- `Rais.shader` : rayons du soleil dans la fumée. `_Rouille` dans `Decor.shader` : coulures de l'acier.
- 1 203 660 triangles de décor. Fluidité jamais mesurée. Au-delà de 16,7 ms, alléger d'abord les cabanes, les étals et les tonneaux.

## Le démon de la faim (Paludes)

- `Source/decor/rodeur_corps.py` (volumes) et `rodeur.py` (maillage, squelette, animation) : `blender -b --factory-startup -P rodeur.py -- <sortie.fbx> - .022`, environ une minute, puis `Paludes.Construire`. `BLENDER_USER_RESOURCES` doit désigner un dossier où openvdb est disponible.
- `Rodeur.cs` : il nage à côté du joueur, se dresse au deuxième tiers du ponton, flaire, replonge, ne revient pas. Aucun danger. `Demon.shader` : peau, plaies, dents, noyés (canal vert des sommets).
- Aucun cheveu ni filament. `noyes.py` : visages, bras et mains humains ; `captifs()` dans `rodeur_corps.py` les place derrière les côtes (`cote(i, a, s)`), dans la gorge et sur la mâchoire. 142 782 triangles avec la chair, contre 38 000 pour le premier essai : à surveiller à la mesure de fluidité.
- Photos : `VALMYR_BETE="n17,8.6,13.5"` donne les poses (nage au nord 17, secondes du lever) à `Photos.Prendre`. Essai joué : `-recette bete -lieu Paludes`.
- Un maillage extrait par openvdb peut sortir à l'envers : `dehors()` retourne les faces, sans quoi l'occlusion tombe à zéro et la peau devient noire.
- Chair et matière : `rodeur_corps.py` porte `viandes()` (morceaux sur les côtes, boyaux), `plaies()` et `ecorche()` (peau creusée), `lambeaux()` (bandes de peau pendues au bord des plaies). La part de chair à vif est rangée dans l'alpha de la couleur de sommet.
- Textures fabriquées par `Source/decor/matiere_demon.py <dossier> [peau] [chair]` vers `Art/Textures/demon/` (couleur, puis pentes et hauteur). Le modèle compte 142 782 triangles.
- Piège : `demon.mat` garde ses anciennes valeurs. Changer un défaut dans `Demon.shader` reste sans effet tant que la propriété n'est pas renommée ou posée par `Matieres.Demon()`.

## Le cimetière (septième lieu)

Construit dans Unity (`Editor/Cimetiere.cs`, scène `Cimetiere`), relié aux Faubourgs. Huit textes, 57 morts, 1,06 million de triangles.

- Plan d'arrivée : soleil rouge derrière la main ouverte de Vorhuna, cathédrale en feu dans l'axe, main fermée au-dessus des tentes. Les cinq plans et leurs critères sont construits dans `Source/decor/cimetiere.py`.
- Mains : `Source/decor/presence_vorhuna.py` les sculpte, `Art/Demons/Ouverte.fbx` et `Fermee.fbx` les portent, matière `demon vorhuna`. `mains_decor.py` les ajoute à la cuisson et aux solides.
- Lumière : `cuire_cimetiere.sh` (environ 7 min). `installer_cimetiere.py` pose les parts de ciel minimales et les lueurs de cierges sans recuire ; c'est là qu'on règle une vue de près trop sombre.
- Pièges : la carte d'ombre de la lanterne ne lit que les pièces dont l'ombre est `On`, donc le passage des murs en `TwoSided` vient après `Regler`. Une chaîne modélisée jusqu'à la flamme bouche toute la lumière. Deux toiles au même endroit se battent en profondeur : `toile_double` les écarte de 12 mm.
- Main levée : c'est une main droite, paume vers le joueur. Des tendons sculptés côté paume la faisaient lire comme un dos, donc le pouce à l'envers. `coussins` et `plis_paume` donnent la masse du pouce, les pulpes et les plis ; les trous des plaies ne traversent plus la paume.
- `SolidesDesMains` passe avant le relevé des pistes, sinon les chemins traversent les doigts. Le tronc de la chapelle a un volume de visée plus haut que son couvercle fermé.
- Stèles en forme de petites portes, signe de la Dame des Seuils, jamais de croix.

## Les Suies (huitième lieu)

Entrée dans la ville (`Editor/Suies.cs`, scène `Suies`), reliée au cimetière. Huit textes validés par Léïa, 52 morts, 1,21 million de triangles.

- Plans : la grand-rue en marches vers la cathédrale en feu, le revers de la porte avec les doigts, la fonderie et la tête de colosse, la ruelle clouée, le passage des morts calé par le sabot.
- Décor : `Source/decor/suies.sh [parties]`, puis `assemble_suies.py`, `cuire_suies.sh` et `installer_suies.py`, qui pose les lueurs d'incendie (`FEUX`) et les parts de ciel sans recuire. `reporter.py` remplace quelques petits objets dans le fichier déjà cuit.
- Reflet d'incendie sur les sols mouillés : `_VBrasier` dans `Valmyr.hlsl`, champ `Brasier` d'`Ambiance.cs`, nul donc sans effet dans les autres lieux.
- Le vantail du passage des morts reste grand ouvert : à demi fermé, la file le traverse.

## Le Mechanarium (neuvième lieu)

`Editor/Mechanarium.cs`, scène `Mechanarium`, reliée aux Suies. Neuf textes. L'incendie est en haut, le bas reste sombre et chaud.

- Décor : `Source/decor/mechanarium.sh [nef croisee choeur feu rangs salles coeur]`, puis `assemble_mechanarium.py sortie/mechanarium` (réunit aussi la statue `serapha.py`, la machine `ignis_machine.py` et les `chanteurs.py` ; `RATES` écarte un modèle manqué, `adoucit` fond les facettes des robes), `cuire_mechanarium.sh`, `installer_mechanarium.py`, et `ombres.py` (`62,4`) vers `Art/Decor/ombre_mechanarium.bytes`.
- Cœur d'Uzhrael : `presence_ignis.py` sculpte et anime (`Art/Demons/Ignis.fbx`), `Battre()` le pose, `Source/coeur_uzhrael.py` écrit le battement. `_Lueur` dans `Demon.shader` allume le fond des crevasses, nulle pour les autres démons.
- Encre claire : `Matieres.Ecriture` éclaircit le support pour les ids de `Claires`, `corde_*` et `main_*` (`_De`, `_Vers`). Une écriture claire sans ce réglage sort noire.
- `bourg.nappe` ne sait pas orienter une grille fermée sur un tour complet : passer par `grille(..., envers=)`.

## L'Ossarium (dixième lieu) et le Levant (la fin)

`Editor/Ossarium.cs` et `Editor/Levant.cs`. L'Ossarium a neuf textes et mène au Levant (galerie, champs à l'aube), une scène sans texte où le jeu finit.

- Corps de Vorhuna : `Source/decor/vorhuna_corps.py`, livré dans `sortie/corps_vorhuna/`. `corps_ossarium.py` le range en morceaux de décor, matière `dieu` (`Dieu.shader`). `contact.txt` donne le bord du flanc à hauteur d'homme : l'abri et les tombes s'y adossent, à relever de nouveau avec `releve_flanc.py` si le corps change.
- `pose_ossarium.sh` refait le décor, reporte la lumière déjà cuite et installe le lieu en moins d'une minute, sans recuire. À lancer après toute retouche de `ossarium.py` ou `installer_ossarium.py`.
- Lumière réglée le 27 décembre : `Ossarium.Regler` (pénombre, gain intérieur), `installer_ossarium.py` (`BRAISES` éclaire la carrière, `fissures` y ouvre des filets de braise), `Dieu.shader`. Le visage reste le point le plus lumineux.
- `controle_sol.py <vmsh> x,z,depuis` dit sur quelle surface tombe un point du sol, quand un départ ou un texte se bloque.
- `ossarium.py <dossier> <reperes>`, `assembler.py` avec le corps, `cuire_ossarium.sh`, `installer_ossarium.py`, `ombres.py` (`87,20`).
- `levant.py`, `cuire_levant.sh` (cuit, installe et calcule l'ombre), `mains_levant.py` (empreintes de cendre, vent dans le blé).
- Blé autour de l'endroit où Josse se couche : épis en volume (`epis.py`, 306 000 triangles, matière `ble epi`), affichés seulement à la fin « coucher » par `Partie.cs`, à la place du blé dessiné (`Ble_lit_ble*`). Après un changement du blé seul, `python semer.py <neuf> <installé>` le remplace sans refaire la lumière.
- Vêtements des morts en laine tissée : matières `capuche`, `chale`, `laine brune`. `toile brune` reste en lin pour les ballots et le linge.
- `reporter_tout.py <neuf> <cuit> <sortie>` reprend la lumière du décor cuit le plus proche après une retouche, sans recuire.
- `Lieu.Plafond` borne le relevé du sol dans un lieu couvert.

## Les présences des autres lieux

- `Source/decor/presence_<geant|rage|malade|mensonge|rongeur>.py` sculptent et animent ; l'usage est en tête de chaque fichier. Les modèles sont dans `Art/Demons/`.
- `Presence.cs` enchaîne des étapes (clip, condition de fin, trajet, son). `Creatures.cs` range les clips et les matières de chaque créature et la pose dans un lieu. Chaque lieu règle la sienne dans son propre script. Les Paludes gardent leur `Rodeur.cs`.
- Le dos du malade est cassé vers l'arrière : il s'éloigne en regardant le joueur, la tête à l'envers. C'est voulu.
- `_Sang` dans `Decor.shader` : sang séché lu dans l'alpha des sommets, à 0 pour toutes les autres matières.
- Essai joué : `-recette presence -lieu <Lieu>` va à la rencontre de chaque créature et vérifie que le joueur n'a rien. « Visible » ne dit pas si un mur ou un mort la cache : regarder les images.

## Commandes (depuis `Jeu/`)

- Reconstruire un seul lieu et l'application : `bash Source/lieu.sh Brume` (2 à 3 minutes)
- Textes : `python Source/ecritures.py ../TEXTES.md Assets/_Project/Art Assets/_Project/Resources`
- Reconstruire toutes les scènes et l'application : `bash Source/unity.sh Valmyr.Edition.Atelier.ConstruireEtLivrer app 20` (quelques minutes)
- Essais : `bash Source/essai.sh <dossier> -recette a|b|c`, `-vues`, `-mesure fixe|adapte`, avec `-lieu Pic`, `Abbaye`, `Brume`, `Paludes` ou `Faubourgs`. Deux recettes tiennent en parallèle ; une mesure se lance seule.
- Essai sans fenêtre visible (PowerShell) : `Source/bureau.ps1 <dossier> -recette a -lieu Faubourgs`. L'application tourne sur un bureau Windows séparé, en priorité basse ; le compte rendu est dans `rapport.txt`. Le message d'Unity sur la souris, absente de ce bureau, est ignoré par `Essais.cs`. Ne sert pas à mesurer la fluidité.
- Morts : `bash Source/decor/morts.sh <dossier>` (marcheurs et poses), puis `python place.py sortie` et `bash cuire.sh` dans `Source/decor` (environ 2 min 30).
- Peau des morts : `python peaux.py sortie/morts ../../Assets/_Project/Art/Morts` (`corps_npz.py` avant, si les corps changent).

## Pièges

- Une construction demande environ 1,5 Go libre sur C:. Deux essais lancés à la même seconde se gênent (« bureau refuse, erreur 5 ») : les espacer de 5 secondes.
- Une image avec mipmaps dont les côtés ne sont pas des puissances de deux n'est pas compressée par Unity (règle dans `Imports.cs`).
- `Mort.Ceder` : un mort resté collé cinq secondes au joueur se laisse traverser jusqu'à ce qu'ils se séparent. Sans cela, la file pouvait coincer le joueur contre un obstacle (Faubourgs).
- Deux textes posés à moins de 60 cm se gênent à la visée : on ramasse le plus proche. Les lits du dortoir du Mechanarium ont des cloisons invisibles (`Limites`).
- Une matière déjà créée garde ses valeurs : après un changement des valeurs par défaut d'un shader, supprimer le `.mat` généré dans `Art/Matieres` avant de reconstruire.
- Une seule instance d'Unity à la fois sur le projet.
- L'encre se projette sur les objets solides : une surface à écrire doit figurer dans `Solides` (`Auberge.cs` ou `Pic.cs`).
- L'étoffe des poses figées est écrite en deux faces, celle des marcheurs en une seule nappe : leurs matières diffèrent sur `_Face`.
- Les textes du jeu sont dans `Assets/_Project/Resources/textes.json`, à garder identiques à `TEXTES.md`.

## Les conversations, les choix et les fins

Choix de Léïa le 27 décembre 2026 : parler à quelques morts, faire des choix, et plusieurs fins qui dépendent de la famille, des autres morts et du Primas. Un essai d'infiltration (se cacher des démons dans la file) a été codé puis retiré le même jour : Josse est mort, aucun démon n'a de raison de l'attaquer.

- `DIALOGUES.md` : règle des fins (validée par Léïa le 27 décembre 2026) et texte des six conversations : `soeur`, `forgeron`, `bol`, `passeur`, `primas`, `souche`. `python Source/dialogues.py ../DIALOGUES.md Assets/_Project/Resources` (depuis `Jeu/`) produit `dialogues.json` et vérifie que chaque chemin fait un choix et un seul.
- `Atelier.Figurer(fichier, pose, …)` pose un corps, `Atelier.Parler(corps, id, joueur, abord, face)` en fait un interlocuteur, avec une forme qui relève la tête (`Runtime/Interlocuteur.cs`). Les corps assis regardent vers -Z : passer par `Tourne(regard)`.
- Places : la sœur à l'Abbaye, le forgeron dans la cage du Pic, le père (`bol`) à la table de Nerissa aux Faubourgs, le Passeur à droite du guichet au cimetière, le Primas dans sa chambre au Mechanarium, la vieille femme (`souche`) près de la borne au Levant.
- Un mort convaincu quitte sa place dès que le joueur ne le regarde plus, et on le retrouve à l'aube (`Runtime/Compagnon.cs`, `Levant.Compagnons`). Le Primas porté dehors y est couché sous un drap (`Source/decor/couche.py`).
- Fins : `rentrer` (la marche reprend jusqu'à la Souche, aussi si on ne parle pas à la vieille femme), `coucher` (condition `dit`, `Etat.Repos`), `retourner` (condition `reste`, retour à l'auberge, les convaincus le restent). Conditions dans `Carnet.Permet`.
- Rejouer une fin directement : `Valmyr.exe -depart Levant -choix soeur=laisser,forgeron=emmener,bol=laisser,passeur=laisser,primas=porter`. Recettes `fin_rentrer`, `fin_coucher`, `fin_retourner` au Levant.
- `Partie` : `Etat.Dialogue`, `Aborder`, `Dire`, `Repondre`. Les choix sont gardés dans `Carnet.Choix(id)` et la sauvegarde (`valmyr.choix`). Échap quitte sans rien décider.
- Essai direct : `Essai de la sœur (Abbaye).lnk`, soit `Valmyr.exe -depart Abbaye`, sans toucher à la sauvegarde. `-depart` place le joueur devant le premier interlocuteur du lieu.
- Les six corps sortent de `Source/decor/soeur.py`, une fiche par personne (`MORT=pere bash soeur.sh <dossier> [étapes]`), puis se copient dans `Art/Decor/` ; leurs visages viennent de `visages.py`. Près de la sœur, une chandelle posée sur un tabouret (`Atelier.Chandelle`, `Atelier.Tabouret`) l'éclaire par la fonction `Veilleuse` de `Valmyr.hlsl`, réglée dans `Ambiance.cs`.
- Recette `parole` : parcourt toutes les réponses au clavier.
- Le démon des Faubourgs (`Runtime/Flaireur.cs`) remonte la rue, flaire la file et le joueur, et repart. Il ne fait rien d'autre.
- Pas encore vérifié : la manette et la souris en conversation, la fluidité de la rue avec le démon.

- Lumière des visages : une seule chandelle par lieu éclaire (`_VVeille`). `Atelier.Veiller` pose tabouret et chandelle devant un corps assis (forgeron, Passeur) ; aux Faubourgs, elle est sur la table. Ni le Primas ni la vieille femme n'en ont besoin.
- `Mains` est porté par l'objet de la caméra : le désactiver éteint l'image.
- Fin « coucher » : lit en (131, -4), regard 84°, 30° vers le haut, yeux à 0,67 m (`Joueur.HauteurBle`). Les places voisines mettent une feuille ou un épi devant l'objectif : refaire une photo avant de la bouger.
- `Photos.cs` : hors du jeu, une forme changée par `SetBlendShapeWeight` n'est pas redessinée, la photo de la tête relevée passe par une copie figée.

## Les petits objets

Demande de Léïa le 27 décembre 2026 : textures et réalisme des petits éléments.

- Sept matières faites maison dans `Source/textures.py` (cire, poterie, cuir, paille, lin, pain, parchemin) : `python textures.py <dossier> <nom…>`. Avant, plusieurs objets partageaient une photo de boue ou de planches.
- Formes refaites dans `Source/decor/auberge.py` (`vaisselle`, `chandelle`, `drap`, `oreiller`, `miche`) et `abbaye.py` (`paillasse`). Tous les lieux s'en servent. `drap(..., dessous=f)` fait épouser le support à la couverture.
- `python remplacer.py <neuf.vmsh> <installé.vmsh> <débuts de noms…>` met de nouveaux objets dans un décor déjà cuit, en reprenant la lumière la plus proche. Pas de nouvelle cuisson à faire.
- Gros plans de contrôle : variable `VALMYR_GROS` de `Editor/Photos.cs`, `nom:x:y:z:distance:azimut:plongée`, séparés par des points-virgules.
- Les onze décors ont reçu les nouveaux objets et ont été regardés de près, sauf une couchette des Faubourgs, les couvertures du cimetière et les Paludes. Le Levant n'en contient pas.
- Application livrée le 27/12/2026 à 12 h 38 avec ces objets ; 45 parcours sur 45 réussis (`presence` ne contrôle rien aux Paludes ni au Levant).

## Les défauts d'image repris le 27 décembre 2026

- Suies : ruelle éclaircie dans la lumière cuite (`ruelle_claire.py`, passé une seule fois), chandelle au pied de l'ordonnance, chanson remontée au-dessus des tabliers. La place n'a pas bougé.
- Sœur de l'Abbaye (`soeur.py`) : pèlerine ajoutée, voile reposé au-dessus des étoffes (`au_dessus`), coudes démêlés, tissu `bure`. Il reste une petite encoche au bord du voile, d'un côté du visage, visible de très près. Le code sert aussi aux cinq autres personnages ; ces changements sont réservés à `soeur`.
- Tentes du cimetière (`cimetiere.py`, fonction `pan`) : plis tirés depuis les piquets, trois laizes, ourlet. Ordre à suivre : générer `tentes.vmsh`, `remplacer.py`, puis `creuser.py <décor> 45 .13 Tentes_toile` une seule fois (il assombrit le creux des plis), puis reporter `ilvena` dans `reperes_cimetiere.json`.
- Dortoir du Mechanarium : fonction `garnir` (coffres, sabots, couvertures, robes d'enfants, deux tablées). `ajouter.py <pièce> <installé> <préfixe> <x0 x1 y0 y1>` pose des objets neufs dans un décor cuit en prenant la lumière voisine ; il se rejoue sans doublon.
- Application livrée le 27/12/2026 à 16 h 03 ; 19 parcours sur 19 réussis aux Suies, au cimetière, au Mechanarium et à l'Abbaye. Les autres lieux n'ont pas été rejoués après cette livraison : leurs fichiers n'ont pas changé.
- Fluidité non remesurée au cimetière (76 000 triangles de plus) et au dortoir (89 000 de plus).

## Fluidité

Mesure au calme du 27 décembre 2026 en 1080p, pire 95e centile en ms (cible 16,7), avant l'ajout du démon des Faubourgs : auberge 10,9 ; Abbaye 11,9 ; Pic 13,4 ; Brume 16,1 ; Faubourgs 16,3 ; Paludes 16,7 ; cimetière 17,0 ; Mechanarium 17,2 (hors échauffement du lancement) ; Suies 17,6 ; Ossarium 18,5. Remesuré à 15 h avec les objets, les morts et le blé en volume : Levant 18,9 au pire (médianes de 9 à 15 ; quatre vues entre 17,3 et 18,9, galerie noire à 10,9), Abbaye 18,5 (deux vues au-dessus de 16,7). Les 56 ms relevés plus tôt au Levant venaient d'une mesure perturbée : rien n'y a été allégé. Faubourgs à 15 h 38 : médianes de 9,5 à 14,7, arrivée sur le colosse à 14,3 au pire au 95e centile ; six vues entre 17,0 et 28,5, à des endroits différents de la mesure de 15 h 09 (pics à 44 ms), donc des à-coups passagers. La finesse y descend à 0,50 près de la poitrine du colosse. `Finesse.cs` baisse la finesse au-dessus de 13,2 ms et la remonte sous 10,4 ms.

## Prochaine étape

Avis de Léïa sur les défauts d'image repris, la tunique et les blés. Mesurer la fluidité du cimetière, du Mechanarium, de l'Abbaye et des Suies. Toute mesure de fluidité se fait poste libre (fenêtre visible ; vérifier qu'aucun jeu ne tourne). Ne jamais alléger le colosse ni sa lumière. Plus tard, les couchettes et les dormeurs de la Brume. `CinderReach` et `CathedraleDieuxMorts` ont été supprimés le 29 décembre 2026 ; les pièces reprises sont dans `Jeu/Source/decor/cinder`.
