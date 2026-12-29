using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la sortie du jeu : la galerie du levant dans le noir, puis les Champs Gras à l'aube.</summary>
    public static class Levant
    {
        // Même soleil que cuire_levant.sh et que la carte d'ombre.
        const float Azimut = 86f, Elevation = 6.5f, Depart = 1f, Bouche = 58f, SortieAxe = 133f;

        static readonly string[] Solides = { "Terrain_", "Sol_galerie", "Galerie", "Etais", "Bouche", "Linteau", "Charrette", "Terre_noire", "Borne", "Dalle_borne", "Arbres|" };
        static readonly string[] Murs = { "Galerie", "Bouche", "Linteau", "Terrain_" };

        [Serializable] sealed class Pose { public Vector3 p, n; }

        [Serializable] sealed class Reperes
        {
            public Vector3 denier;
            public Vector3[] axe;
            public Pose[] mains;
        }

        [MenuItem("Valmyr/Construire le Levant")]
        public static void Construire()
        {
            Reperes r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_levant.json"));
            var scene = Ouvrir(new Lieu { Nom = "Les Champs Gras", Rang = 9, Scene = SceneLevant, Pas = "pas_terre", Solides = Solides, Axe = r.axe, DebutAxe = 0f, Depart = Depart, Sortie = SortieAxe, Elevation = Elevation, Azimut = Azimut, Plafond = 1.9f });
            Transform decor = Poser("levant", Decor);
            Limites();
            Physics.SyncTransforms();
            Material ciel = Matieres.Ciel("ciel levant", 0.1f);
            ciel.SetVector("_Zenith", new Vector4(0.1f, 0.15f, 0.25f, 1f));
            ciel.SetVector("_Horizon", new Vector4(0.44f, 0.36f, 0.32f, 1f));
            ciel.SetVector("_Braise", new Vector4(0.5f, 0.27f, 0.12f, 1f));
            EditorUtility.SetDirty(ciel);
            Light soleil = Feu(ciel, new Color(1f, 0.74f, 0.46f), 2.6f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();

            for (int i = 0; i < r.mains.Length; i++)
            {
                bool petite = r.mains[i].p.y - Axe(r.mains[i].p.x).y < 1f;
                Encrer(petite ? "main_petite" : "main_mere", r.mains[i].p, r.mains[i].n, Vector3.up, petite ? 0.15f : 0.22f, petite ? 0.15f : 0.22f, 1f, 6);
            }
            Objet("objets", "Denier", r.denier + Vector3.up * 0.006f, Quaternion.Euler(0f, 40f, 0f), 0.6f);

            Souche(joueur);
            Compagnons();

            var file = new GameObject("File des morts").AddComponent<FileDesMorts>();
            file.Preparer(r.axe, new Mort[0], new int[0], joueur); // aucun mort ne prend cette galerie
            var galerie = new Bounds();
            galerie.SetMinMax(new Vector3(-3f, -1f, -4f), new Vector3(Bouche - 0.5f, 5.6f, 4f));
            Ambiance ambiance = Image(soleil, camera, galerie);
            Regler(ambiance);
            foreach (MeshRenderer m in decor.GetComponentsInChildren<MeshRenderer>())
                if (Murs.Any(m.name.StartsWith)) m.shadowCastingMode = ShadowCastingMode.TwoSided;
                else if (m.name.StartsWith("Ble_")) m.shadowCastingMode = ShadowCastingMode.Off;
            Faubourgs.Couchant(camera, "ombre_levant", "Ombre du levant");
            var astre = UnityEngine.Object.FindFirstObjectByType<Soleil>();
            astre.Couleur = new Color(3.4f, 2f, 0.95f);
            astre.Rayon = 1.5f;
            astre.Voile = new Color(0.2f, 0.125f, 0.07f);
            camera.transform.Find("Rais du soleil").GetComponent<MeshRenderer>().sharedMaterial = Matieres.Rais(1.2f, 0.12f);

            Sons sons = Interface(joueur, file, ambiance, new Vector3(-400f, 40f, 0f), Vues());
            // Creux du champ d'où le soleil se lève juste au-dessus des épis.
            var couche = new Vector3(131f, Axe(131f).y, -4f);
            couche.y = Hauteur(couche.x, couche.z, couche.y + 3f);
            GameObject[] Ble(string debut) => decor.GetComponentsInChildren<MeshRenderer>(true).Where(m => m.name.StartsWith(debut)).Select(m => m.gameObject).ToArray();
            GameObject[] proche = Ble("Ble_lit_epis"), dessine = Ble("Ble_lit_ble");
            UnityEngine.Object.FindFirstObjectByType<Partie>().Reposer(couche, 84f, proche, dessine);
            foreach (GameObject o in proche) o.SetActive(false);
            sons.Endormir(new[] { Son("ble_vent") }, new[] { new Vector3(66f, 3f, 5f), new Vector3(84f, 3f, -6f), new Vector3(102f, 3f, 6f), new Vector3(122f, 3f, -5f) });
            Fermer(scene, file);
        }

        /// <summary>Corps assis sur un billot, au sol, tourné vers cette direction.</summary>
        static Transform Asseoir(string fichier, string pose, float x, float z, Vector3 regard, bool levee)
        {
            var p = new Vector3(x, Hauteur(x, z, 6f), z);
            Transform t = Figurer(fichier, pose, p, Tourne(regard.normalized), 1f, levee);
            Poser("siege", levee ? t : Decor, 1f).position = p;
            return t;
        }

        /// <summary>La vieille femme de la Souche, assise près de la borne, sur le vieux chemin.</summary>
        static void Souche(Joueur joueur)
        {
            const float x = 125.5f;
            // De biais vers le soleil : le joueur, sur la piste, voit son visage éclairé.
            Vector3 regard = new Vector3(0.45f, 0f, -1f).normalized;
            Transform t = Asseoir("souche", "Souche", x, Axe(x).z + 1.75f, regard, false);
            Parler(t, "souche", joueur, t.position + regard * 1.9f, VisageAssis);
        }

        /// <summary>Ceux que Josse a convaincus, assis sur le vieux chemin face au soleil, et le Primas couché près d'eux.</summary>
        static void Compagnons()
        {
            void Venir(Transform t, string id, string choix) => t.gameObject.AddComponent<Compagnon>().Preparer(id, choix);
            Venir(Asseoir("forgeron", "Forgeron", 126.5f, 3.9f, new Vector3(1f, 0f, -0.25f), true), "forgeron", "emmener");
            Venir(Asseoir("pere", "Pere", 126.7f, -5.3f, new Vector3(1f, 0f, 0.3f), true), "bol", "emmener");
            Venir(Asseoir("passeur", "Passeur", 126.4f, -8.1f, new Vector3(1f, 0f, 0.1f), true), "passeur", "emmener");
            Transform couche = Poser("couche", Decor, 1f);
            var p = new Vector3(125.3f, 0f, -6.6f);
            p.y = Hauteur(p.x, p.z, 6f);
            couche.SetPositionAndRotation(p, Quaternion.Euler(0f, 78f, 0f));
            Venir(couche, "primas", "porter");
        }

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            a.Lampe = Color.black;
            a.Puits = new Vector4(Bouche + 1.2f, 3.9f, 0f, 7f);
            a.Jour = new Color(0.5f, 0.42f, 0.36f);
            a.Penombre = new Color(0.036f, 0.038f, 0.046f);
            a.GainInterieur = 1f;
            a.Haut = new Color(0.36f, 0.42f, 0.54f);
            a.Bas = new Color(0.2f, 0.16f, 0.11f);
            a.Lueur = new Color(0.3f, 0.19f, 0.1f);
            a.Brume = new Color(0.2f, 0.21f, 0.25f);
            a.BrumeFeu = new Color(0.62f, 0.4f, 0.23f);
            a.Densite = 0.0052f;
            a.Nappes = new Vector4(0.8f, 0.05f, 0.25f, 0.2f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Vent = new Vector2(-0.9f, 0.35f);
        }

        /// <summary>Le blé se traverse un peu ; au-delà d'une dizaine de mètres, on revient vers la piste.</summary>
        static void Limites()
        {
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            Vector3 P(float x, float z) => new Vector3(x, 2f, z);
            Cloison(racine, P(57.5f, -6f), P(64f, -14f), 2f, 7f);
            Cloison(racine, P(64f, -14f), P(139f, -14f), 2f, 7f);
            Cloison(racine, P(57.5f, 6f), P(64f, 14f), 2f, 7f);
            Cloison(racine, P(64f, 14f), P(139f, 14f), 2f, 7f);
            Cloison(racine, P(139f, -14f), P(139f, 14f), 2f, 7f);
        }

        static Essais.Vue[] Vues()
        {
            Essais.Vue Vers(string nom, float x, float ecart, Vector3 cible)
            {
                Vector3 c = Axe(x);
                var pied = new Vector3(x, Hauteur(x, c.z + ecart, c.y + 1.6f), c.z + ecart);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            return new[]
            {
                Vers("v01_noir", 3f, 0f, P(9f, 1.4f, 0f)), Vers("v02_mains", 31.6f, 0.5f, P(34.2f, 1.25f, Axe(34.2f).z - 1.3f)), Vers("v03_lueur", 42f, 0f, P(58f, 3.6f, 0f)), Vers("v04_bouche", 54.4f, 0f, P(70f, 4.2f, 1f)),
                Vers("v05_aube", 61.5f, 0f, P(120f, 7.5f, 5f)), Vers("v06_champs", 72f, 0f, P(120f, 5f, 40f)), Vers("v07_tombereau", 80f, 0f, P(85.4f, 2.6f, -6f)), Vers("v08_epis", 96f, 0.6f, P(99f, 3.4f, 4f)),
                Vers("v09_retour", 92f, 0f, P(50f, 6f, 0f)), Vers("v10_borne", 121.4f, 0.4f, P(124f, 2.8f, Axe(124f).z + 1.6f)), Vers("v11_piste", 121f, 0f, P(200f, 8f, 14f)),
                Vers("v12_souche", 122.6f, 0f, P(125.5f, 3.2f, Axe(125.5f).z + 1.75f)), Vers("v13_compagnons", 122.8f, 0.2f, P(126.6f, 3f, -6.6f)), Vers("v14_forgeron", 124.4f, 0.9f, P(126.5f, 3.2f, 3.9f))
            };
        }
    }
}
