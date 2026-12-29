using System;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Réponse du père ; vers : réplique suivante ; choix : ce que la réponse décide, vide si elle ne décide rien ; si : condition pour qu'elle soit proposée, vide si elle l'est toujours.</summary>
    [Serializable]
    public sealed class Reponse
    {
        public string texte, vers, choix, si;
    }

    [Serializable]
    public sealed class Replique
    {
        public string id, texte;
        public Reponse[] reponses;
    }

    /// <summary>Conversation avec un mort ; retour : ce qu'il dit une fois le choix fait.</summary>
    [Serializable]
    public sealed class Dialogue
    {
        public string id, qui, invite, debut, retour;
        public Replique[] repliques;

        public Replique Trouver(string replique)
        {
            foreach (Replique r in repliques) if (r.id == replique) return r;
            throw new ArgumentException("Réplique inconnue : " + id + "/" + replique);
        }
    }

    /// <summary>Conversations du jeu, lues dans Resources/dialogues.json (produit par Source/dialogues.py depuis DIALOGUES.md) ou dialogues_en.json (Source/anglais.py).</summary>
    public static class Dialogues
    {
        [Serializable] sealed class Recueil { public Dialogue[] dialogues; }

        static Dialogue[] _tous;
        static string _langue;

        static Dialogue[] Tous
        {
            get
            {
                if (_tous != null && _langue == Langue.Suffixe) return _tous;
                _langue = Langue.Suffixe;
                return _tous = JsonUtility.FromJson<Recueil>(Resources.Load<TextAsset>("dialogues" + _langue).text).dialogues;
            }
        }

        public static Dialogue Trouver(string id)
        {
            foreach (Dialogue d in Tous) if (d.id == id) return d;
            throw new ArgumentException("Conversation inconnue : " + id);
        }
    }
}
