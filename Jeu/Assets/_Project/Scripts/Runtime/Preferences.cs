using System;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Réglages du joueur, conservés dans PlayerPrefs.</summary>
    public static class Preferences
    {
        public static event Action Changees;

        public static float Sensibilite { get => Lire("sensibilite", 5f); set => Ecrire("sensibilite", value); }
        public static float Luminosite { get => Lire("luminosite", 5f); set => Ecrire("luminosite", value); }
        public static float Volume { get => Lire("volume", 8f); set => Ecrire("volume", value); }
        public static float TailleTexte { get => Lire("taille", 1f); set => Ecrire("taille", value); }
        public static bool Inverser { get => Lire("inverser", 0f) > 0f; set => Ecrire("inverser", value ? 1f : 0f); }
        public static bool Balancement { get => Lire("balancement", 1f) > 0f; set => Ecrire("balancement", value ? 1f : 0f); }
        /// <summary>Vrai pour des éclairs francs, faux pour des éclairs atténués et sans trait de foudre.</summary>
        public static bool Eclairs { get => Lire("eclairs", 1f) > 0f; set => Ecrire("eclairs", value ? 1f : 0f); }
        /// <summary>0 fluide, 1 équilibrée, 2 nette.</summary>
        public static int Qualite { get => (int)Lire("qualite", 1f); set => Ecrire("qualite", value); }

        /// <summary>Anglais par défaut, sauf sur un système en français.</summary>
        public static bool Anglais { get => Lire("anglais", Application.systemLanguage == SystemLanguage.French ? 0f : 1f) > 0f; set => Ecrire("anglais", value ? 1f : 0f); }

        static float Lire(string cle, float defaut) => PlayerPrefs.GetFloat("valmyr." + cle, defaut);

        static void Ecrire(string cle, float valeur)
        {
            PlayerPrefs.SetFloat("valmyr." + cle, valeur);
            Changees?.Invoke();
        }
    }
}
