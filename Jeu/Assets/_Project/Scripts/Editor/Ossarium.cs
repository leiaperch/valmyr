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
    /// <summary>Construit l'Ossarium, la caverne où Vorhuna est couchée, à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Ossarium
    {
        // Le « soleil » est la lueur de la cité en feu, qui tombe droit par la Fosse (cuire_ossarium.sh).
        const float Azimut = 20f, Elevation = 87f, Depart = 1f, Palier = 44f, Repos = 22f;

        static readonly string[] Solides =
        {
            "Terrain_", "Dalles_marelle", "Roche_", "Galerie", "Eboulis_", "Escalier_", "Couloir", "Porte_", "Reglement", "Bureau_murs", "Bureau_ossature", "Bureau_seuil", "Pelles", "Mobilier", "Charrette", "Tonneaux", "Linceuls",
            "Racines_", "Echelles", "Pierre_dessous", "Paillasses_", "Vaisselle", "Abri_bois", "Drap_conte", "Toiles_abri", "Foyers", "Mur_levant", "Mur_enduit", "Mur_chaux", "Jarre", "Fondations_", "Vorhuna_"
        };
        static readonly string[] Marches = { "Escalier_marches", "Couloir_sol", "Dalles_marelle", "Bureau_seuil" };
        static readonly string[] Murs = { "Voute", "Roche_", "Couloir", "Porte_", "Bureau_murs", "Bureau_toit", "Escalier_", "Vorhuna_", "Galerie", "Mur_levant" };
        static readonly Vector3 BureauBas = new Vector3(-70.2f, -0.2f, 9.3f), BureauHaut = new Vector3(-63.8f, 3.4f, 12.95f), Visage = new Vector3(-124f, 52f, 34f), Ventre = new Vector3(4f, 30f, 70f), Sortie = new Vector3(102.4f, 1.2f, 25f);

        [Serializable] sealed class Pose { public Vector3 p, n; }

        [Serializable] sealed class Reperes
        {
            public Pose registre, ventre, maelruna, dessous, portee, partis, josse, reglement;
            public Vector3 frere, jarre;
            public Vector3[] axe, file, escalier;
        }

        static Reperes _r;
        static Pistes _pistes;

        [MenuItem("Valmyr/Construire l'Ossarium")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_ossarium.json"));
            var scene = Ouvrir(new Lieu
            {
                Nom = "L'Ossarium", Rang = 9, Scene = SceneOssarium, Suivant = "Levant", Solides = Solides, Axe = _r.axe, DebutAxe = 0f, Depart = Depart, Sortie = _r.axe.Length - 2f, Elevation = Elevation, Azimut = Azimut, Plafond = Palier + 1.9f,
                Issue = new[] { new Vector3(98f, 1.2f, 25f), Sortie }
            });

            Transform decor = Poser("ossarium", Decor);
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
                if (Marches.Any(r.name.StartsWith)) r.gameObject.layer = Couches.Dalle;
            Limites();
            Physics.SyncTransforms();
            Material ciel = Matieres.Ciel("ciel ossarium", 0.85f);
            ciel.SetVector("_Zenith", new Vector4(0.22f, 0.045f, 0.016f, 1f));
            ciel.SetVector("_Horizon", new Vector4(0.004f, 0.003f, 0.004f, 1f));
            ciel.SetVector("_Braise", new Vector4(0.3f, 0.06f, 0.015f, 1f));
            EditorUtility.SetDirty(ciel);
            Light feu = Feu(ciel, new Color(1f, 0.42f, 0.17f), 2.2f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            Vector3 d = Axe(Depart);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z, Palier + 1.9f), d.z));
            Debug.Log("[Valmyr] Ossarium : " + _pistes.Nombre + " cases atteintes à pied");
            Mechanarium.Corps("Gisant", new Vector3(_r.frere.x, Hauteur(_r.frere.x, _r.frere.z, Repos + 1.5f) - 0.02f, _r.frere.z), Quaternion.Euler(0f, -84f, 0f), 0.3f);
            Physics.SyncTransforms();
            CacherTextes();
            Physics.SyncTransforms();
            Demons(joueur, camera);
            FileDesMorts file = Morts(joueur, _r.file);
            var bureau = new Bounds();
            bureau.SetMinMax(BureauBas, BureauHaut);
            Ambiance ambiance = Image(feu, camera, bureau);
            Regler(ambiance);
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
                if (Murs.Any(r.name.StartsWith)) r.shadowCastingMode = ShadowCastingMode.TwoSided;
            Cendres(camera.transform, 9f);
            Faubourgs.Couchant(camera, "ombre_ossarium", "Ombre de l'Ossarium");
            camera.transform.Find("Rais du soleil").GetComponent<MeshRenderer>().sharedMaterial = Matieres.Rais(1.6f, 0.3f);
            Sons sons = Interface(joueur, file, ambiance, new Vector3(-38f, 70f, 17f), Vues());
            sons.Endormir(new[] { Son("vorhuna_attente"), Son("dormeurs_1"), Son("clapotis"), Son("vent") }, new[] { Ventre, new Vector3(-120f, 30f, 50f), new Vector3(-20f, 1f, 45f), new Vector3(92f, 1.5f, 25f) });
            Fermer(scene, file);
        }

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            // Les braises du visage éclairent toute la caverne de loin.
            a.Nef.SetMinMax(new Vector3(-206f, -4f, -9f), new Vector3(88f, 96f, 152f));
            a.Puits = new Vector4(Visage.x, Visage.y, Visage.z, 34f);
            a.Jour = new Color(3.4f, 0.8f, 0.2f);
            a.Penombre = new Color(0.19f, 0.165f, 0.17f);
            a.GainInterieur = 2.8f;
            a.PorteeLampe = 4f;
            Lanterne(a, Mechanarium.Abattre(_r.registre.p + new Vector3(0.55f, 0f, 0.1f)), false);
            a.Haut = new Color(0.95f, 0.84f, 0.92f);
            a.Bas = new Color(0.62f, 0.47f, 0.45f);
            a.Lueur = new Color(0.4f, 0.12f, 0.05f);
            a.Brume = new Color(0.02f, 0.0095f, 0.009f);
            a.BrumeFeu = new Color(0.2f, 0.046f, 0.014f);
            a.Densite = 0.0062f;
            a.Nappes = new Vector4(0.9f, 0.25f, 0.3f, 0.3f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = 0.25f;
        }

        /// <summary>Le sol praticable va de l'escalier à la galerie, le long du flanc : au-delà, la caverne se regarde.</summary>
        static void Limites()
        {
            const float bas = 1f, haut = 6f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            Cloison(racine, P(-88f, 0f, -9f), P(-88f, 0f, 62f), bas, haut);
            Cloison(racine, P(64f, 0f, 50f), P(88f, 0f, 50f), bas, haut);
            Cloison(racine, P(13.6f, Palier, -20.7f), P(18.4f, Palier, -20.7f), bas, haut);
            Cloison(racine, P(103.6f, 0f, 22f), P(103.6f, 0f, 28f), bas, haut);
        }

        static void CacherTextes()
        {
            Pose r = _r.reglement;
            Encrer("reglement", r.p, r.n, Vector3.up, 3.2f, 1.2f, 1f, 24);
            Relier(Indice("reglement", new Vector3(r.p.x, Palier + 2.5f, r.p.z - 0.2f), r.n, new Vector3(3.2f, 4.6f, 0.4f), Quaternion.identity));

            Mur("ventre", _r.ventre, 1f, 1f);
            Mur("portee", _r.portee, 1.35f, 1.08f);
            Mur("dessous", _r.dessous, 1.9f, 0.76f);
            Mur("partis", _r.partis, 2.1f, 1.2f);
            Mur("josse", _r.josse, 1.05f, 0.7f);

            Relier(Mechanarium.Glisser("tombereaux", Mechanarium.Abattre(_r.registre.p), _r.registre.n, 0.4f));
            Relier(Mechanarium.Glisser("rang", Mechanarium.Abattre(_r.frere + new Vector3(0.35f, 0.3f, 0.62f)), Vector3.forward, 0.4f));

            Vector3 m = _r.maelruna.p;
            Billet("maelruna", m + _r.maelruna.n * 0.02f, _r.maelruna.n, Vector3.up, 0.4f).localScale = Vector3.one * 1.3f;
            Relier(Indice("maelruna", m, _r.maelruna.n, new Vector3(0.5f, 0.5f, 0.4f), Quaternion.LookRotation(-_r.maelruna.n)));
        }

        /// <summary>Texte tracé droit sur une paroi.</summary>
        static void Mur(string id, Pose p, float large, float haute)
        {
            Encrer(id, p.p, p.n, Vector3.up, large, haute, 1f, 20);
            Relier(Indice(id, p.p + p.n * 0.1f, p.n, new Vector3(large, haute, 0.3f), Quaternion.LookRotation(-p.n)));
        }

        /// <summary>Ce qui mange encore la déesse : des rongeurs dans la carrière, un démon de la rage sur son ventre.</summary>
        static void Demons(Joueur joueur, Camera camera)
        {
            var veille = new Vector2(-30f, 90f);
            void Mord(string nom, Vector3 devant, float taille, float alerte)
            {
                if (!Physics.Raycast(devant, Vector3.forward, out RaycastHit h, 40f, 1)) throw new InvalidOperationException("Rien à ronger pour " + nom);
                Vector3 pied = new Vector3(devant.x, 0f, h.point.z - alerte - 3f);
                Creatures.Rongeur(joueur, camera, nom, h.point, h.normal, Vector3.up + Vector3.right * 0.4f, taille, alerte, veille, null, new[] { pied + Vector3.back * 6f, pied, pied + Vector3.forward * 2f });
            }
            Mord("de la carrière", new Vector3(18f, 4.4f, 44f), 2.3f, 13f);
            Mord("du gradin", new Vector3(37f, 7.6f, 44f), 1.8f, 15f);
            Mord("du flanc", new Vector3(-21f, 3f, 34f), 1.6f, 9f);
        }

        static void Relier(Trouvaille t)
        {
            Physics.SyncTransforms();
            Vector3 place = _pistes.Lecture(t);
            Vector3[] chemin = _pistes.Vers(place, 26f);
            Finir(t, chemin, place);
            Debug.Log("[Valmyr] " + t.Id + " : lu depuis " + place.ToString("F1") + ", " + chemin.Length + " virages");
        }

        static Essais.Vue[] Vues()
        {
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible, float sol = 0f)
            {
                var pied = new Vector3(x, Hauteur(x, z, sol + 1.9f), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            return new[]
            {
                Vers("o01_porte", 16f, -14f, P(16f, 47f, -7f), Palier), Vers("o02_seuil", 15.4f, -3f, P(-60f, 26f, 60f), Palier), Vers("o03_visage", -10f, -2.6f, P(-140f, 30f, 66f), 33f), Vers("o04_ventre", -10f, -2.6f, P(20f, 40f, 80f), 33f),
                Vers("o05_palier", -29.7f, -2f, P(-130f, 28f, 62f), Repos), Vers("o06_pied", -76f, 1f, P(-130f, 26f, 60f)), Vers("o07_bureau", -66.6f, 7.4f, _r.registre.p), Vers("o08_fosse", -56f, 8f, P(-38f, 10f, 17f)), Vers("o09_marelle", -38f, 3.4f, _r.ventre.p),
                Vers("o10_racines", -9f, 29f, _r.maelruna.p), Vers("o11_flanc", -16f, 37f, P(-60f, 14f, 52f)), Vers("o12_dessous", -1.2f, 42.6f, _r.dessous.p), Vers("o13_carriere", 20f, 26f, P(26f, 14f, 60f)), Vers("o14_carriere_pres", 30f, 45f, P(22f, 9f, 56f)),
                Vers("o15_abri", 58f, 34f, P(66f, 1.6f, 44f)), Vers("o16_drap", 65.5f, 39.4f, _r.portee.p), Vers("o17_levant", 79f, 30f, P(86f, 1.6f, 29f)), Vers("o18_josse", 83.9f, 30.4f, _r.josse.p), Vers("o19_galerie", 82f, 25.2f, P(100f, 1.4f, 25f)), Vers("o20_retour", 78f, 24f, P(-30f, 34f, 70f))
            };
        }
    }
}
