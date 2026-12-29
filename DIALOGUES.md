# Valmyr : les conversations et les fins

Source des conversations du jeu. `Jeu/Source/dialogues.py` en tire `Resources/dialogues.json` et vérifie que chaque réplique existe, est atteignable et mène à un choix.

## Règle des fins

**Choisi par Léïa le 27/12/2026 :** des conversations avec quelques morts, des choix, et plusieurs fins qui dépendent à la fois de la famille, des autres morts et du Primas. La règle ci-dessous et la voix de la sœur sont validées par elle le même jour.

La famille décide où va Josse, les morts qu'il a convaincus l'accompagnent, et le Primas est le grand choix du voyage.

| Rencontre | Lieu | Ce qu'on y décide | État |
|---|---|---|---|
| Le jeune forgeron resté auprès du dieu | Pic | l'emmener ou le laisser | écrite |
| La sœur qui a vu partir la famille | Abbaye | suivre la famille ou la laisser vivre | écrite, voix validée |
| Le père qui revient devant son bol | Faubourgs | l'emmener ou le laisser | écrite |
| Le Passeur qui comptait ceux qui n'entraient pas | Cimetière | l'emmener ou le laisser | écrite |
| Le Primas | Mechanarium | le porter dehors, le laisser, ou le remettre dans la file | écrite |
| Une vieille femme de la Souche, morte pendant l'hiver sous la cité | Sortie à l'aube | la dernière question | écrite |

La vieille femme connaît la famille. Elle appelle Josse par son nom et lui dit qu'il est mort, ce que personne n'a fait avant elle. Les réponses possibles dépendent du voyage :

1. **Rentrer chez lui**, toujours possible : il prend la piste de la Souche. C'est la fin validée par Léïa.
2. **Les laisser tranquilles**, s'il l'a déjà dit une fois en route (à la sœur, ou au père attablé qui fait peur à ses enfants ; condition `dit`) : il se couche dans le blé qui a poussé, et la piste continue sans lui.
3. **Retourner chercher les autres**, s'il a laissé au moins un mort derrière lui (forgeron, père, Passeur, ou Primas laissé ou remis dans la file ; condition `reste`) : il reprend la route avec la file, et on revient à l'auberge. Ceux qui l'ont déjà suivi ne sont plus à leur place, les autres peuvent encore être convaincus.

À l'aube, les morts convaincus sont dans les champs avec lui. Le Primas est couché auprès d'eux si Josse l'a porté dehors.

Passer devant la vieille femme sans lui parler mène à la première fin. Un mort convaincu ne répond plus, et sa place est vide dès qu'on ne le regarde plus.

## Règles d'écriture

- Un mort parle comme de son vivant, en phrases entières, et dit une seule chose à la fois.
- Personne n'annonce à Josse qu'il est mort avant la vieille femme. Les autres morts parlent de leur propre mort sans y prendre garde.
- Une réponse de Josse dit ce qu'il pense. Elle ne résume pas l'effet qu'elle aura.
- Une réponse suivie de `si dit` ou `si reste` n'apparaît que si la condition est remplie.
- Le Primas ne dit pas pourquoi il a fermé la porte, comme dans les textes.
- Quitter une conversation avant le choix ne décide de rien, on peut la reprendre depuis le début.

## Conversations

### soeur

- qui : La sœur
- invite : Parler à la sœur
- debut : accueil
- retour : retour

#### accueil
> Approchez, il reste de l'eau, mais elle n'est plus très fraîche.

- Je cherche une femme et un petit garçon. → famille
- Vous êtes toute seule ici ? → seule

#### seule
> Il y avait une autre sœur, qui sonnait le matin, et je ne l'entends plus. Je me suis assise le temps de reprendre mon souffle, et je crois bien que je ne me suis pas relevée.

- Je cherche une femme et un petit garçon. → famille

#### famille
> Il en est venu une de la Souche, avec un petit qui ne lâchait pas sa jupe. Ils ont attendu le père deux jours, il devait être juste derrière eux. À chaque repas, le petit lui gardait son bol.

- C'est moi qu'ils attendaient. → pere

#### pere
> C'était donc vous. Elle vous a cherché toute une journée dans les rochers, et le dernier soir elle m'a demandé s'il fallait attendre encore. Je lui ai dit de partir. Est-ce que j'ai eu tort ?

- Vous auriez dû les garder ici, je serais arrivé. → garder [suivre]
- Vous avez bien fait, ils avaient assez attendu. → partir [laisser]

#### garder
> C'est ce que le petit disait aussi. Ils sont entrés dans la Brume en suivant la corde, et un homme seul marche plus vite qu'une femme avec un enfant.

#### partir
> Elle pleurait en s'en allant, mais elle marchait vite. Votre bol est encore sur la table, si vous voulez vous asseoir un peu.

#### retour
> Vous pouvez repasser quand vous voudrez, la porte reste ouverte.

### forgeron

- qui : Le jeune forgeron
- invite : Parler au forgeron
- debut : accueil
- retour : retour

#### accueil
> Parlez doucement, s'il vous plaît. Je crois qu'il entend encore.

- Qui est-ce qui entend ? → dieu
- Tu es resté ici tout seul ? → seul

#### dieu
> Celui dans lequel nous sommes assis. Il a gardé les yeux ouverts pendant les trois jours où on lui ouvrait la poitrine. C'est moi qui tenais la lampe.

- Et tu es resté avec lui. → seul

#### seul
> Les maîtres m'ont laissé de l'eau et des vivres, et ils ont dit qu'on viendrait s'enquérir de moi. J'ai fini les vivres avant la neige. Depuis je n'ai plus faim, alors je lui tiens compagnie.

- Tu pourrais redescendre avec moi. → descendre

#### descendre
> J'ai eu honte de ce qu'on emportait, c'est pour ça que je ne les ai pas suivis. Si je m'en vais maintenant, il n'y aura plus personne auprès de lui.

- Tu es resté plus longtemps que tous les autres. Viens. → emmener [emmener]
- Alors reste, il ne faut pas qu'il soit seul. → laisser [laisser]

#### emmener
> Je vais lui dire au revoir et je vous rattraperai sur la route. Marchez devant.

#### laisser
> Merci. Vous êtes le premier qui ne me dit pas de rentrer.

#### retour
> Faites attention en descendant, la pierre glisse quand il pleut.

### bol

- qui : Le père
- invite : Parler à l'homme attablé
- debut : accueil
- retour : retour

#### accueil
> Parlez bas, les enfants dorment derrière.

- Vous attendez quelqu'un ? → attend

#### attend
> J'attends la soupe. Ma femme m'a servi le premier soir, et depuis elle dit qu'il n'y en a plus. Je reste quand même, j'aime bien les entendre respirer.

- Vous revenez tous les soirs ? → soirs

#### soirs
> Tous les soirs. Les petits ne montent plus sur mes genoux, et les voisins voulaient mettre du sel au pas de la porte. Ma femme n'a pas voulu, à cause du froid. Est-ce que je leur fais peur ?

- Oui. Laissez-les dormir et venez avec moi. → emmener [emmener]
- Non, ils sont contents de vous avoir. → laisser [laisser]

#### emmener
> C'est ce que je me disais. Je remets le bol à sa place, pour qu'ils ne sachent pas que je suis venu, et je vous suis.

#### laisser
> Alors je reste. Comme ça je serai là quand ils se réveilleront.

#### retour
> Ne faites pas de bruit en sortant.

### passeur

- qui : Le Passeur
- invite : Parler au Passeur
- debut : accueil
- retour : retour

#### accueil
> Approchez, que je touche votre front. Vous êtes froid, c'est très bien, vous pouvez passer à droite.

- Qu'est-ce qu'il y a, à droite ? → droite
- La porte est fermée. → ferme

#### droite
> La porte de la Litanie. On m'a dit d'y envoyer ceux qui n'ont pas de fièvre, et de continuer même quand elle serait close.

- Elle est close, je l'ai vue. → ferme

#### ferme
> Je le sais depuis le troisième jour. J'ai continué parce qu'ils restaient calmes tant que je touchais des fronts. Les mères me baisaient les mains.

- Ma femme était dans cette foule, avec mon fils. → famille

#### famille
> Alors je les ai envoyés à droite, comme tout le monde. Si je m'arrête, je vais revoir tous les visages. Qu'est-ce que vous voulez que je fasse ?

- Arrêtez-vous, et venez avec ceux que vous avez trompés. → emmener [emmener]
- Restez devant votre porte. Je ne vous pardonne pas. → laisser [laisser]

#### emmener
> Je n'ai plus rien à leur rendre, mais je viendrai. Passez devant, je marcherai derrière tout le monde.

#### laisser
> Je ne vous le demandais pas. Passez à droite, s'il vous plaît.

#### retour
> Approchez, que je touche votre front.

### primas

- qui : Le Primas
- invite : Parler au vieil homme
- debut : accueil
- retour : retour

#### accueil
> Vous avez mis longtemps à monter. Est-ce qu'on vous envoie pour me porter dehors ?

- Qui êtes-vous ? → qui
- C'est vous qui avez fait fermer la porte. → porte

#### qui
> J'étais le Primas. J'ai appelé les gens de toutes les campagnes pour chanter, et quand ils sont arrivés, j'ai fait fermer la porte.

- Et vous les avez laissés dehors. → porte

#### porte
> Ils ont chanté neuf nuits sous mes fenêtres, et j'ai défendu qu'on leur réponde. Je n'ai pas dormi une seule de ces nuits, et je n'ai pas ouvert non plus.

- Ma femme et mon fils étaient en bas. → bas

#### bas
> Alors c'est à vous de dire ce qu'on fait de moi. J'ai demandé par écrit qu'on me porte dehors, auprès d'eux, et personne n'est venu.

- Je vais vous porter. → porter [porter]
- Levez-vous, et marchez avec eux. → file [file]
- Restez où vous êtes. → laisser [laisser]

#### porter
> Posez-moi là où il y en aura d'autres, et ne dites rien sur moi, ni en bien ni en mal.

#### file
> Jusqu'à la porte, et puis encore depuis le début. Je les ai regardés faire tous les soirs. Je prendrai la dernière place.

#### laisser
> C'est ce que j'aurais fait. Fermez en sortant, s'il vous plaît.

#### retour
> Vous avez dit ce que vous aviez à me dire.

### souche

- qui : La vieille femme
- invite : Parler à la vieille femme
- debut : accueil
- retour : retour

#### accueil
> Te voilà, Josse. Arrête-toi une minute, tu as assez marché.

- Vous connaissez mon nom ? → nom
- Où sont-ils ? → partis

#### nom
> Je t'ai vu naître. C'est moi qui gardais ton petit le jour où ta femme t'a cherché dans les rochers, et il m'a parlé de toi tout l'hiver.

- Où sont-ils ? → partis

#### partis
> À la Souche. Ils ont pris cette piste au printemps, tous les deux, et ils allaient bien. Moi, je n'ai pas passé l'hiver, alors je suis sortie après eux.

- Je peux encore les rattraper. → mort

#### mort
> Tu es mort, Josse. La fièvre t'a pris au pied du pic, et on t'a trouvé assis face à la route. Ta femme le sait. Elle ne l'a pas dit au petit.

- Pourtant il m'a pris la main. → main
- Je crois que je le savais. → main

#### main
> Une nuit, devant le rempart, tu as ralenti pour marcher à son pas. Ta femme me l'a raconté dix fois. On dit que les morts ne reconnaissent personne, et elle n'a jamais voulu le croire.

- Qu'est-ce que je dois faire ? → question

#### question
> Je ne peux pas te le dire. Ils sont chez vous, ils vivent, et toi tu es arrivé jusqu'ici.

- Je rentre à la maison. → rentrer [rentrer]
- Je vais les laisser vivre, et me coucher ici. → coucher [coucher] si dit
- Il en reste d'autres sur la route. J'y retourne. → retourner [retourner] si reste

#### rentrer
> Alors va, et si le petit te voit arriver, ralentis un peu.

#### coucher
> Couche-toi, le blé est haut et il n'y a pas de vent. Je reste à côté de toi.

#### retourner
> Ils ne te suivront pas tous. Tu me trouveras ici quand tu reviendras.

#### retour
> Va, Josse, la piste est droite jusque chez vous.
