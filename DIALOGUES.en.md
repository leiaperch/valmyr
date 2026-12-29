# Conversations, English version

Same ids, links, choices and conditions as `DIALOGUES.md`. `Jeu/Source/anglais.py` turns this file into `dialogues_en.json`.

## Conversations

### soeur

- qui : The Sister
- invite : Speak to the sister
- debut : accueil
- retour : retour

#### accueil
> Come closer, there is some water left, but it's no longer very fresh.

- I'm looking for a woman and a little boy. → famille
- Are you all alone here? → seule

#### seule
> There was another sister, who rang in the morning, and I don't hear her any more. I sat down for a moment to catch my breath, and I do believe I never got up again.

- I'm looking for a woman and a little boy. → famille

#### famille
> There was one who came from the Stump, with a little one who wouldn't let go of her skirt. They waited two days for the father, he was supposed to be just behind them. At every meal, the little one kept his bowl for him.

- I'm the one they were waiting for. → pere

#### pere
> So it was you. She looked for you a whole day among the rocks, and on the last evening she asked me if she should wait any longer. I told her to go. Was I wrong?

- You should have kept them here, I would have come. → garder [suivre]
- You did right, they had waited long enough. → partir [laisser]

#### garder
> That's what the little one said too. They went into the Mist, following the rope, and a man alone walks faster than a woman with a child.

#### partir
> She was crying when she left, but she walked fast. Your bowl is still on the table, if you'd like to sit down for a while.

#### retour
> You can come by again whenever you like, the door stays open.

### forgeron

- qui : The Young Smith
- invite : Speak to the smith
- debut : accueil
- retour : retour

#### accueil
> Speak softly, please. I think he can still hear.

- Who can hear? → dieu
- You stayed here all alone? → seul

#### dieu
> The one we're sitting in. He kept his eyes open for the three days it took to open his chest. I was the one holding the lamp.

- And you stayed with him. → seul

#### seul
> The masters left me water and food, and they said someone would come and ask after me. I finished the food before the snow. I haven't been hungry since, so I keep him company.

- You could come back down with me. → descendre

#### descendre
> I was ashamed of what they were carrying off, that's why I didn't follow them. If I leave now, there will be no one left beside him.

- You stayed longer than all the others. Come. → emmener [emmener]
- Then stay, he shouldn't be alone. → laisser [laisser]

#### emmener
> I'll say goodbye to him and catch up with you on the road. Go on ahead.

#### laisser
> Thank you. You're the first who hasn't told me to go home.

#### retour
> Take care going down, the stone is slippery when it rains.

### bol

- qui : The Father
- invite : Speak to the man at the table
- debut : accueil
- retour : retour

#### accueil
> Keep your voice down, the children are asleep in the back.

- Are you waiting for someone? → attend

#### attend
> I'm waiting for the soup. My wife served me the first evening, and since then she says there is none left. I stay all the same, I like to hear them breathing.

- Do you come back every evening? → soirs

#### soirs
> Every evening. The little ones don't climb on my knees any more, and the neighbours wanted to put salt on the doorstep. My wife wouldn't have it, because of the cold. Do I frighten them?

- Yes. Let them sleep and come with me. → emmener [emmener]
- No, they're glad to have you. → laisser [laisser]

#### emmener
> That's what I was thinking. I'll put the bowl back in its place, so they won't know I came, and I'll follow you.

#### laisser
> Then I'll stay. That way I'll be here when they wake up.

#### retour
> Don't make any noise on your way out.

### passeur

- qui : The Ferryman
- invite : Speak to the Ferryman
- debut : accueil
- retour : retour

#### accueil
> Come closer, let me touch your forehead. You're cold, that's very good, you may go to the right.

- What is there, on the right? → droite
- The gate is closed. → ferme

#### droite
> The gate of the Litany. I was told to send there those who have no fever, and to go on doing it even once it was closed.

- It is closed, I've seen it. → ferme

#### ferme
> I've known that since the third day. I went on because they stayed calm as long as I was touching foreheads. The mothers kissed my hands.

- My wife was in that crowd, with my son. → famille

#### famille
> Then I sent them to the right, like everyone else. If I stop, I'll see all the faces again. What do you want me to do?

- Stop, and come with the people you deceived. → emmener [emmener]
- Stay in front of your gate. I don't forgive you. → laisser [laisser]

#### emmener
> I have nothing left to give back to them, but I'll come. You go first, I'll walk behind everyone.

#### laisser
> I wasn't asking you to. Go to the right, please.

#### retour
> Come closer, let me touch your forehead.

### primas

- qui : The Primas
- invite : Speak to the old man
- debut : accueil
- retour : retour

#### accueil
> You took a long time to come up. Have you been sent to carry me outside?

- Who are you? → qui
- You're the one who had the gate closed. → porte

#### qui
> I was the Primas. I called people from every part of the country to sing, and when they arrived, I had the gate closed.

- And you left them outside. → porte

#### porte
> They sang for nine nights beneath my windows, and I forbade anyone to answer them. I did not sleep on a single one of those nights, and I did not open either.

- My wife and my son were down there. → bas

#### bas
> Then it is for you to say what is done with me. I asked in writing to be carried outside, among them, and no one came.

- I'll carry you. → porter [porter]
- Get up, and walk with them. → file [file]
- Stay where you are. → laisser [laisser]

#### porter
> Put me down where there are others, and say nothing over me, neither good nor bad.

#### file
> As far as the gate, and then again from the beginning. I watched them do it every evening. I will take the last place.

#### laisser
> It is what I would have done. Close the door as you leave, please.

#### retour
> You have said what you had to say to me.

### souche

- qui : The Old Woman
- invite : Speak to the old woman
- debut : accueil
- retour : retour

#### accueil
> There you are, Josse. Stop a minute, you've walked enough.

- You know my name? → nom
- Where are they? → partis

#### nom
> I saw you born. I was the one minding your little boy the day your wife looked for you among the rocks, and he talked to me about you all winter.

- Where are they? → partis

#### partis
> At the Stump. They took this track in the spring, the two of them, and they were well. As for me, I didn't last the winter, so I came out after them.

- I can still catch up with them. → mort

#### mort
> You're dead, Josse. The fever took you at the foot of the peak, and they found you sitting facing the road. Your wife knows. She hasn't told the little one.

- But he took my hand. → main
- I think I knew. → main

#### main
> One night, in front of the rampart, you slowed down to walk at his pace. Your wife told me about it ten times. They say the dead don't know anyone, and she never would believe it.

- What should I do? → question

#### question
> I can't tell you that. They're at home, they're alive, and you, you've come this far.

- I'm going home. → rentrer [rentrer]
- I'll let them live, and lie down here. → coucher [coucher] si dit
- There are others left on the road. I'm going back. → retourner [retourner] si reste

#### rentrer
> Go on, then, and if the little one sees you coming, slow down a bit.

#### coucher
> Lie down, the wheat is high and there is no wind. I'll stay here beside you.

#### retourner
> They won't all follow you. You'll find me here when you come back.

#### retour
> Go on, Josse, the track runs straight to your door.
