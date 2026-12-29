using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Textes trouvés, choix faits en conversation et dernier lieu atteint. Conservé dans PlayerPrefs, sauf pendant les essais.</summary>
    public static class Carnet
    {
        const string CleTextes = "valmyr.carnet", CleLieu = "valmyr.lieu", CleChoix = "valmyr.choix";
        static bool Fige => Essais.EnCours || Partie.DepartImpose != null;
        static readonly List<string> Liste = new List<string>();

        static readonly Dictionary<string, string> Decides = new Dictionary<string, string>();

        public static IReadOnlyList<string> Trouves => Liste;

        /// <summary>Choix fait dans cette conversation, null si elle n'a pas eu lieu.</summary>
        public static string Choix(string dialogue) => Decides.TryGetValue(dialogue, out string c) ? c : null;

        public static void Choisir(string dialogue, string choix)
        {
            Decides[dialogue] = choix;
            Garder();
        }

        static readonly string[] Compagnons = { "forgeron", "bol", "passeur", "primas" };

        static bool Laisse(string dialogue) => Choix(dialogue) is "laisser" or "file";

        /// <summary>Josse a dit une fois en route que la famille devait vivre sans lui.</summary>
        static bool Dit => Choix("soeur") == "laisser" || Choix("bol") == "emmener";

        /// <summary>Vrai si une réponse soumise à cette condition peut être proposée.</summary>
        public static bool Permet(string condition) => condition switch
        {
            null or "" => true,
            "dit" => Dit,
            "reste" => Compagnons.Any(Laisse),
            _ => throw new ArgumentException("Condition inconnue : " + condition),
        };

        /// <summary>Vrai si ce mort a quitté sa place.</summary>
        public static bool Parti(string dialogue) => Choix(dialogue) is "emmener" or "porter" or "file";

        /// <summary>Josse refait la route : textes et compagnons restent, ceux qu'il a laissés peuvent de nouveau être convaincus.</summary>
        public static void Repartir()
        {
            foreach (string c in Compagnons.Where(Laisse).ToArray()) Decides.Remove(c);
            Decides.Remove("souche");
            Revient = EnRoute = true;
            Garder();
        }

        /// <summary>Vrai quand Josse se réveille à l'auberge après avoir refait la route.</summary>
        public static bool Revient { get; set; }

        /// <summary>Remplace les choix par ceux d'une liste « conversation=choix » séparée par des virgules.</summary>
        public static void Poser(string choix)
        {
            Decides.Clear();
            foreach (string c in choix.Split(','))
                if (c.IndexOf('=') is var i && i > 0) Decides[c[..i]] = c[(i + 1)..];
        }

        /// <summary>Vrai quand le joueur arrive du lieu précédent : la marche commence sans écran de titre.</summary>
        public static bool EnRoute { get; set; }

        /// <summary>Scène du lieu à reprendre, vide s'il n'y en a pas.</summary>
        public static string Reprise => Fige ? "" : PlayerPrefs.GetString(CleLieu, "");

        public static void Ajouter(string id)
        {
            if (Liste.Contains(id)) return;
            Liste.Add(id);
            Garder();
        }

        public static void Vider()
        {
            Liste.Clear();
            Decides.Clear();
            if (Fige) return;
            PlayerPrefs.DeleteKey(CleLieu);
            Garder();
        }

        public static void Atteindre(string scene)
        {
            if (Fige) return;
            PlayerPrefs.SetString(CleLieu, scene);
            Garder();
        }

        public static void Charger()
        {
            Liste.Clear();
            foreach (string id in PlayerPrefs.GetString(CleTextes, "").Split(','))
                if (Textes.Existe(id)) Liste.Add(id);
            Poser(PlayerPrefs.GetString(CleChoix, ""));
        }

        static void Garder()
        {
            if (Fige) return;
            PlayerPrefs.SetString(CleTextes, string.Join(",", Liste));
            PlayerPrefs.SetString(CleChoix, string.Join(",", Decides.Select(d => d.Key + "=" + d.Value)));
            PlayerPrefs.Save();
        }
    }
}
