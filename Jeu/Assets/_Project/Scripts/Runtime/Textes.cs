using System;
using System.Collections.Generic;
using UnityEngine;

namespace Valmyr
{
    [Serializable]
    public sealed class Texte
    {
        public string lieu, id, titre, genre, corps;
    }

    /// <summary>Textes de tous les lieux, lus dans Resources/textes.json (produit par Source/ecritures.py depuis TEXTES.md) ou textes_en.json (Source/anglais.py).</summary>
    public static class Textes
    {
        [Serializable] sealed class Recueil { public Texte[] textes; }

        static Texte[] _tous;
        static string _langue;

        public static IReadOnlyList<Texte> Tous
        {
            get
            {
                if (_tous != null && _langue == Langue.Suffixe) return _tous;
                _langue = Langue.Suffixe;
                return _tous = JsonUtility.FromJson<Recueil>(Resources.Load<TextAsset>("textes" + _langue).text).textes;
            }
        }

        public static bool Existe(string id)
        {
            foreach (Texte t in Tous) if (t.id == id) return true;
            return false;
        }

        public static Texte Trouver(string id)
        {
            foreach (Texte t in Tous) if (t.id == id) return t;
            throw new ArgumentException("Texte inconnu : " + id);
        }
    }
}
