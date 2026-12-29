using System;
using System.Collections.Generic;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Langue du jeu. Les phrases de l'interface sont écrites en français dans le code et les scènes, puis traduites à l'affichage.</summary>
    public static class Langue
    {
        const string PrefixeEncre = "encre ", DossierAnglais = "Ecritures_en/";
        static readonly int BaseMap = Shader.PropertyToID("_BaseMap");
        static readonly string Imposee = Lancement();
        static readonly List<Texture> Feuilles = new List<Texture>();

        /// <summary>« -langue en » ou « -langue fr » au lancement l'emporte sur le réglage, sans le modifier.</summary>
        public static bool Anglais => Imposee != null ? Imposee == "en" : Preferences.Anglais;

        public static string Suffixe => Anglais ? "_en" : "";

        static readonly Dictionary<string, string> Mots = new Dictionary<string, string>
        {
            ["L'auberge de Hael"] = "Hael's Inn",
            ["Le Pic d'Uzhrael"] = "Uzhrael's Peak",
            ["L'Abbaye d'Ilvena"] = "Ilvena's Abbey",
            ["La Brume"] = "The Mist",
            ["Les Paludes"] = "The Paludes",
            ["Les Faubourgs"] = "The Outskirts",
            ["Le cimetière"] = "The Graveyard",
            ["Les Suies"] = "The Soots",
            ["Le Mechanarium"] = "The Mechanarium",
            ["L'Ossarium"] = "The Ossarium",
            ["Les Champs Gras"] = "The Fat Fields",
            ["Reprendre au Pic d'Uzhrael"] = "Continue at Uzhrael's Peak",
            ["Reprendre à l'Abbaye d'Ilvena"] = "Continue at Ilvena's Abbey",
            ["Reprendre dans la Brume"] = "Continue in the Mist",
            ["Reprendre dans les Paludes"] = "Continue in the Paludes",
            ["Reprendre dans les Faubourgs"] = "Continue in the Outskirts",
            ["Reprendre au cimetière"] = "Continue in the graveyard",
            ["Reprendre dans les Suies"] = "Continue in the Soots",
            ["Reprendre au Mechanarium"] = "Continue in the Mechanarium",
            ["Reprendre dans l'Ossarium"] = "Continue in the Ossarium",
            ["Reprendre dans la galerie du levant"] = "Continue in the eastern gallery",
            ["Recommencer depuis l'auberge"] = "Start again from the inn",
            ["Prendre la route"] = "Take to the road",
            ["Réglages"] = "Settings",
            ["Quitter"] = "Quit",
            ["Z Q S D pour marcher, Maj pour presser le pas.\nE pour lire, Échap pour s'arrêter.\nManette : sticks, A et Start."] = "W A S D to walk, Shift to walk faster.\nE to read, Esc to stop.\nController: sticks, A and Start.",
            ["E pour reprendre la route"] = "E to take to the road again",
            ["Halte"] = "Halt",
            ["Reprendre la route"] = "Back to the road",
            ["Relire les textes trouvés"] = "Read the texts you found",
            ["Sensibilité du regard"] = "Look sensitivity",
            ["Luminosité"] = "Brightness",
            ["Volume"] = "Volume",
            ["Taille des textes"] = "Text size",
            ["Image : fluide"] = "Graphics: smooth",
            ["Image : équilibrée"] = "Graphics: balanced",
            ["Image : nette"] = "Graphics: sharp",
            ["Regard vertical : inversé"] = "Vertical look: inverted",
            ["Regard vertical : normal"] = "Vertical look: normal",
            ["Balancement de la marche : oui"] = "Walking sway: on",
            ["Balancement de la marche : non"] = "Walking sway: off",
            ["Éclairs : francs"] = "Lightning: full",
            ["Éclairs : atténués"] = "Lightning: softened",
            ["Language : français"] = "Langue : English",
            ["Retour"] = "Back",
            ["Textes trouvés"] = "Texts found",
            ["Aucun pour l'instant."] = "None yet.",
            ["Recommencer"] = "Start again",
            ["Josse s'est couché dans le blé."] = "Josse lay down in the wheat.",
            ["La piste continue vers la Souche."] = "The track goes on towards the Stump.",
            ["Josse a repris la route avec les autres."] = "Josse took to the road again with the others.",
            ["Vous n'avez lu aucun des {1} textes."] = "You have read none of the {1} texts.",
            ["Vous avez lu les {1} textes."] = "You have read all {1} texts.",
            ["Vous avez lu {0} texte sur {1}."] = "You have read {0} text out of {1}.",
            ["Vous avez lu {0} textes sur {1}."] = "You have read {0} texts out of {1}.",
            ["Lire"] = "Read",
            ["Fouiller la poche de la robe"] = "Search the pocket of the robe",
            ["Glisser la main sous l'oreiller"] = "Slip a hand under the pillow",
            ["Ouvrir l'étui"] = "Open the case",
            ["Ouvrir la lampe"] = "Open the lamp",
            ["Ouvrir le tronc"] = "Open the alms box",
            ["Passer la main sous le plateau"] = "Feel under the desk top",
            ["Sortir le papier"] = "Take out the paper",
            ["Soulever la bande"] = "Lift the strip",
            ["Écarter l'image"] = "Move the picture aside",
            ["Écarter le maillet"] = "Move the mallet aside",
            ["Écarter les offrandes"] = "Move the offerings aside",
            ["Ôter la pierre"] = "Take away the stone",
        };

        /// <summary>Phrase française rendue dans la langue du jeu ; une phrase sans traduction est signalée et reste en français.</summary>
        public static string Traduire(string phrase)
        {
            if (!Anglais || string.IsNullOrEmpty(phrase)) return phrase;
            if (Mots.TryGetValue(phrase, out string mot)) return mot;
            Debug.LogError("Phrase sans traduction : " + phrase);
            return phrase;
        }

        /// <summary>Pose sur les feuilles, les murs et les pierres de la scène l'image écrite dans la langue du jeu.</summary>
        public static void Ecrire()
        {
            Feuilles.Clear(); // garde les images en mémoire tant que la scène les montre
            var bloc = new MaterialPropertyBlock();
            foreach (Renderer r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                Material[] matieres = r.sharedMaterials;
                for (int i = 0; i < matieres.Length; i++)
                {
                    if (matieres[i] == null || !matieres[i].name.StartsWith(PrefixeEncre, StringComparison.Ordinal)) continue;
                    var image = Anglais ? Resources.Load<Texture2D>(DossierAnglais + matieres[i].name.Substring(PrefixeEncre.Length)) : null;
                    if (image == null) { r.SetPropertyBlock(null, i); continue; }
                    bloc.SetTexture(BaseMap, image);
                    r.SetPropertyBlock(bloc, i);
                    Feuilles.Add(image);
                }
            }
        }

        static string Lancement()
        {
            string[] a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, "-langue");
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }
    }
}
