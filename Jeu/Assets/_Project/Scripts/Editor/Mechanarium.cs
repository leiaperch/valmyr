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
    /// <summary>Construit la cathédrale du Mechanarium de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Mechanarium
    {
        // Le « soleil » est l'incendie des combles, qui tombe du nord par les voûtes crevées (cuire_mechanarium.sh).
        const float Azimut = 4f, Elevation = 62f, Depart = 1f, SolChoeur = 1.2f, SolPrimas = 5f;

        static readonly string[] Solides =
        {
            "Nef", "Sud_", "Regle_plaque", "Sol_", "Croix_", "Lutrin", "Livre", "Rouages", "Choeur_", "Abside_", "Tremie_", "Gradins", "Barres", "Dortoir_", "Passages", "Paillasses", "Mobilier", "Sacristie_", "Robe_enfant", "Primas_",
            "Gravats", "Eboulis", "Poutres_chute", "Coeur_", "Ignis_", "Autel_", "Serapha_"
        };
        static readonly string[] Marches = { "Sol_", "Tremie_marches", "Primas_marches", "Gradins" };
        static readonly string[] Murs = { "Nef", "Sud_mur", "Croix_", "Choeur_", "Abside_", "Dortoir_murs", "Sacristie_murs", "Primas_murs", "Coeur_mur", "Dortoir_plafond", "Sacristie_plafond", "Primas_plafond", "Comble" };
        static readonly Vector3 PrimasBas = new Vector3(17.4f, 4.9f, 56f), PrimasHaut = new Vector3(31f, 9.4f, 70f), CoeurBas = new Vector3(-52.5f, -9f, 68.5f), CoeurHaut = new Vector3(-26f, 24f, 95.5f);
        static readonly Vector3 Bougie = new Vector3(25.1f, 5.8f, 66.7f), Coeur = new Vector3(-39f, 10f, 82f), Seuil = new Vector3(0f, -4.7f, 114.4f), Brasier = new Vector3(0f, 36f, 60f), Autel = new Vector3(0f, 2.35f, 103f);

        [Serializable] sealed class Pose { public Vector3 p, n; }

        [Serializable] sealed class Reperes
        {
            public Pose regle, livre, pierre, oreiller, manche, image, corps, fenetre;
            public Vector3 haut, bas;
            public Vector3[] axe, file, foyers, chanteurs;
        }

        static Reperes _r;
        static Pistes _pistes;
        static bool _ignis, _autel;

        [MenuItem("Valmyr/Construire le Mechanarium")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_mechanarium.json"));
            var scene = Ouvrir(new Lieu
            {
                Nom = "Le Mechanarium", Rang = 8, Scene = SceneMechanarium, Suivant = "Ossarium", Solides = Solides, Axe = _r.axe, DebutAxe = 0f, Depart = Depart, Sortie = 90f, Elevation = Elevation, Azimut = Azimut,
                Issue = new[] { Seuil + new Vector3(0f, 2.98f, -4.86f), Seuil }
            });

            Transform decor = Poser("mechanarium", Decor);
            foreach (MeshRenderer r in Poser("mechanarium_feu", Decor).GetComponentsInChildren<MeshRenderer>())
            {
                r.shadowCastingMode = ShadowCastingMode.Off;
                if (r.name.StartsWith("Feu_haut") || r.name.StartsWith("Feu_levres")) r.sharedMaterial = Matieres.BrasierDeVoute();
                if (r.name.StartsWith("Feu_abside")) r.sharedMaterial = Matieres.BrasierDAbside();
            }
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
            {
                string nom = r.name.Split('|')[0];
                if (Marches.Any(nom.StartsWith)) r.gameObject.layer = Couches.Dalle;
                _ignis |= nom.StartsWith("Ignis_");
                _autel |= nom.StartsWith("Autel_");
            }
            Chanteurs();
            Physics.SyncTransforms();
            Limites();
            Material ciel = Matieres.Ciel("ciel mechanarium", 0.85f);
            ciel.SetVector("_Zenith", new Vector4(0.05f, 0.012f, 0.008f, 1f));
            ciel.SetVector("_Horizon", new Vector4(0.2f, 0.035f, 0.015f, 1f));
            ciel.SetVector("_Braise", new Vector4(1.5f, 0.24f, 0.05f, 1f));
            EditorUtility.SetDirty(ciel);
            Light feu = Feu(ciel, new Color(1f, 0.4f, 0.17f), 3.6f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            Vector3 d = Axe(Depart);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z, 1.9f), d.z));
            Debug.Log("[Valmyr] Mechanarium : " + _pistes.Nombre + " cases atteintes à pied");
            Freres(joueur);
            CacherTextes();
            Physics.SyncTransforms();
            Grimpeurs(joueur, camera);
            if (_ignis) Battre(joueur, camera);
            FileDesMorts file = Morts(joueur, _r.file);
            var chambre = new Bounds();
            chambre.SetMinMax(PrimasBas, PrimasHaut);
            Ambiance ambiance = Image(feu, camera, chambre);
            Regler(ambiance);
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
                if (Murs.Any(r.name.StartsWith) && r.shadowCastingMode == ShadowCastingMode.On) r.shadowCastingMode = ShadowCastingMode.TwoSided;
            Cendres(camera.transform, 26f);
            Faubourgs.Couchant(camera, "ombre_mechanarium", "Ombre du Mechanarium");
            camera.transform.Find("Rais du soleil").GetComponent<MeshRenderer>().sharedMaterial = Matieres.Rais(1.3f, 0.3f);
            Sons sons = Interface(joueur, file, ambiance, Brasier, Vues());
            sons.Endormir(new[] { Son("rouage"), Son("feu_lointain"), Son("chaines"), Son("dormeurs_2") }, new[] { Coeur, new Vector3(0f, 22f, 98f), new Vector3(0f, 18f, 78f), new Vector3(-24f, 1f, 36f) });
            Fermer(scene, file);
        }

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            // Le « jour » de la seconde salle est la lueur du cœur.
            a.Nef.SetMinMax(CoeurBas, CoeurHaut);
            a.Puits = new Vector4(Coeur.x, Coeur.y, Coeur.z, 7f);
            a.Jour = new Color(1.1f, 0.24f, 0.06f);
            a.Penombre = new Color(0.085f, 0.068f, 0.06f);
            a.GainInterieur = 0.95f;
            a.PorteeLampe = 4.5f;
            Lanterne(a, Bougie + new Vector3(-0.35f, 0f, 0.05f), false);
            a.Haut = new Color(0.72f, 0.4f, 0.36f);
            a.Bas = new Color(0.42f, 0.3f, 0.32f);
            a.Lueur = new Color(1f, 0.24f, 0.09f);
            a.Brume = new Color(0.03f, 0.013f, 0.015f);
            a.BrumeFeu = new Color(0.2f, 0.034f, 0.01f);
            a.Densite = 0.0045f;
            a.Nappes = new Vector4(0.5f, 0.1f, 0.3f, 0.35f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = 0.3f;
            a.Brasier = new Vector4(0f, 128f, 12f, 34f);
        }

        /// <summary>Un cylindre par chanteur : on longe les rangs sans traverser personne.</summary>
        static void Chanteurs()
        {
            var racine = new GameObject("Chanteurs").transform;
            racine.SetParent(Decor);
            foreach (Vector3 p in _r.chanteurs)
            {
                var o = new GameObject("Chanteur") { layer = 2 };
                o.transform.SetParent(racine);
                o.transform.position = p;
                var c = o.AddComponent<CapsuleCollider>();
                c.radius = 0.27f;
                c.height = 1.75f;
                c.center = Vector3.up * 0.88f;
            }
        }

        static void Limites()
        {
            const float bas = 1f, haut = 6f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            Cloison(racine, P(-2.3f, 0f, -0.75f), P(2.3f, 0f, -0.75f), bas, haut);
            // Derrière la statue il n'y a rien à voir, et l'escalier passe dessous.
            foreach (int c in new[] { -1, 1 }) Cloison(racine, P(c * 1.45f, SolChoeur, 113.6f), P(c * 13f, SolChoeur, 113.6f), 0.4f, haut);
            // On ne marche pas sur les lits du dortoir : les textes s'y lisent depuis l'allée.
            foreach (float x in new[] { -29.8f, -18.7f })
                for (float z = 27.6f; z < 45f; z += 2.25f)
                    if (x < -20f || Mathf.Abs(z - 36f) >= 1.6f) Cloison(racine, P(x - 0.9f, 0f, z), P(x + 0.9f, 0f, z), 0f, 1f);
            if (!_ignis) Cloison(racine, P(-27.6f, 0f, 79.6f), P(-27.6f, 0f, 84.4f), bas, haut);
        }

        /// <summary>Le dernier frère au pied de l'autel, et le Primas assis près de l'image, face à la chambre.</summary>
        static void Freres(Joueur joueur)
        {
            Corps("Gisant", new Vector3(-1.75f, Hauteur(-1.75f, 101.75f, 3f) - 0.02f, 101.75f), Quaternion.Euler(0f, 92f, 0f), 0.34f);
            var siege = new Vector3(30.62f, SolPrimas, 62.75f);
            Parler(Figurer("primas", "Primas", siege, Tourne(Vector3.left), 0.3f), "primas", joueur, siege + Vector3.left * 1.9f, VisageAssis);
        }

        internal static void Corps(string pose, Vector3 p, Quaternion q, float ciel)
        {
            Transform t = Poser("poses", Decor);
            foreach (MeshRenderer r in t.GetComponentsInChildren<MeshRenderer>())
            {
                if (!r.name.StartsWith(pose)) { UnityEngine.Object.DestroyImmediate(r.gameObject); continue; }
                r.GetComponent<MeshFilter>().sharedMesh = Ombrer(r.GetComponent<MeshFilter>().sharedMesh, ciel, "");
            }
            t.name = pose;
            t.SetPositionAndRotation(p, q);
        }

        /// <summary>Démons de la rage collés aux piles : ils se retournent vers celui qui approche puis montent dans la fumée.</summary>
        static void Grimpeurs(Joueur joueur, Camera camera)
        {
            const float echelle = 1.7f, portee = 40f, volume = 0.9f, visage = 1f, vitesse = 1.9f;
            Quaternion Tient(Vector3 normale, Vector3 tete) => Quaternion.LookRotation(Vector3.ProjectOnPlane(tete, normale), normale);

            void Grimpe(string nom, int cote, float vers, float bas, float haut, float distance)
            {
                float z = Pile(cote, vers, bas);
                var places = new List<Vector3>();
                var poses = new List<Quaternion>();
                for (float y = bas; y <= haut; y += 0.6f)
                    if (Physics.Raycast(new Vector3(0f, y, z), Vector3.right * cote, out RaycastHit h, 12f, 1))
                    {
                        places.Add(h.point);
                        poses.Add(Tient(Vector3.right * -cote, Vector3.up));
                    }
                Creatures.Poser("Rage " + nom, "Rage", joueur, camera, places[0], poses[0], portee, volume).Regler(new[]
                {
                    new Presence.Etape { clip = "Niche", fin = Presence.Fin.Proche, seuil = distance, phase = -1f, son = Creatures.Son("rage_niche"), boucle = true },
                    new Presence.Etape { clip = "Guet", fin = Presence.Fin.Clip, phase = -1f, fondu = 0.2f, son = Creatures.Son("rage_guet") },
                    new Presence.Etape { clip = "Grimpe", fin = Presence.Fin.Trajet, phase = -1f, fondu = 0.2f, trajet = places.ToArray(), poses = poses.ToArray(), vitesse = vitesse, son = Creatures.Son("rage_grimpe"), boucle = true }
                }, -1, new Vector2(z - 60f, z + 12f), visage, new[] { Pied(z - distance - 5f), Pied(z - distance * 0.6f) });
                GameObject.Find("Rage " + nom).transform.localScale = Vector3.one * echelle;
            }

            Vector3 Pied(float z) => new Vector3(0f, Hauteur(0f, z, 1.9f), z);

            // Cote de la pile la plus avancée dans l'allée autour d'une distance.
            float Pile(int cote, float vers, float y)
            {
                float mieux = vers, pres = float.MaxValue;
                for (float z = vers - 5f; z <= vers + 5f; z += 0.25f)
                    if (Physics.Raycast(new Vector3(0f, y, z), Vector3.right * cote, out RaycastHit h, 14f, 1) && h.distance < pres - 0.02f) (pres, mieux) = (h.distance, z);
                return mieux;
            }

            Grimpe("de la nef", -1, 36f, 7.5f, 19f, 15f);
            Grimpe("de la croisée", 1, 60f, 9f, 19.5f, 17f);
        }

        static void CacherTextes()
        {
            Vector3 n = Vector3.forward;
            Encrer("regle", _r.regle.p, n, Vector3.up, 5f, 1.87f, 1f, 24);
            Relier(Indice("regle", new Vector3(0f, 2.4f, 1.1f), n, new Vector3(3.6f, 4.4f, 0.4f), Quaternion.identity));

            Livre();

            // Le coin de la feuille dépasse de l'oreiller.
            Relier(Glisser("couronne", Abattre(_r.oreiller.p + new Vector3(0.42f, 0f, 0f)), Vector3.right, 0.45f));
            Relier(Glisser("troisieme", Abattre(_r.manche.p), Vector3.right, 0.5f));

            Aveu();

            if (_ignis) APlat("ignis", Abattre(new Vector3(-31f, 1.5f, 85.5f)), Vector3.right, 0.5f);

            Vector3 p = _r.pierre.p;
            Encrer("moissons", p, _r.pierre.n, Vector3.up, 1.9f, 0.79f, 1f, 16);
            Relier(Indice("moissons", p + Vector3.back * 0.1f, Vector3.back, new Vector3(1.9f, 0.9f, 0.3f), Quaternion.identity));

            if (!_autel) return;
            APlat("voix", Abattre(Autel + new Vector3(-0.42f, 0f, -0.36f)), Vector3.back, 0.5f);
            Relier(Depot("reponse", Abattre(Autel + new Vector3(0.42f, 0f, -0.4f)), Vector3.up, Vector3.back, 0.5f));
        }

        /// <summary>Le grand livre du chœur : la bande collée sur le nom se soulève.</summary>
        static void Livre()
        {
            const float large = 0.86f, haute = 0.69f, ligne = 0.27f;
            Vector3 n = _r.livre.n.normalized, haut = Vector3.ProjectOnPlane(Vector3.up, n).normalized, p = _r.livre.p;
            Encrer("aube", p, n, haut, large, haute, 1f, 20);
            var charniere = new GameObject("Bande collée").transform;
            charniere.SetParent(Indices);
            charniere.position = p + haut * (ligne + 0.05f) + n * 0.012f;
            charniere.rotation = Quaternion.LookRotation(-n, haut);
            Transform bande = Billet("bande", p + haut * ligne + n * 0.012f, n, haut, 0.5f);
            bande.localScale = new Vector3(1.75f, 1f, 0.5f);
            bande.SetParent(charniere, true);
            Trouvaille t = Indice("aube", p, -Vector3.forward, new Vector3(1f, 0.8f, 0.4f), Quaternion.LookRotation(n, haut), "papier");
            t.Cacher("Soulever la bande", charniere, Vector3.zero, new Vector3(-118f, 0f, 0f), 0.9f);
            Relier(t);
        }

        /// <summary>L'aveu du Primas, derrière l'image qui pivote sur son bord.</summary>
        static void Aveu()
        {
            Vector3 n = _r.image.n, p = _r.image.p + Vector3.right * 0.09f;
            Billet("primas", p + n * 0.012f, n, Vector3.up, 0.35f).localScale = Vector3.one * 1.4f;
            var charniere = new GameObject("Image de la Couronne").transform;
            charniere.SetParent(Indices);
            charniere.position = new Vector3(30.95f, 6.15f, 64.95f);
            foreach (MeshRenderer r in Decor.GetComponentsInChildren<MeshRenderer>().Where(r => r.name.StartsWith("Primas_image") || r.name.StartsWith("Primas_toile")).ToArray()) r.transform.SetParent(charniere, true);
            Trouvaille t = Indice("primas", _r.image.p, n, new Vector3(1.1f, 1.5f, 0.3f), Quaternion.LookRotation(n), "pas_bois_1");
            t.Cacher("Écarter l'image", charniere, Vector3.zero, new Vector3(0f, 104f, 0f), 1.3f);
            Relier(t);
        }

        /// <summary>Le cœur d'Uzhrael bat encore, brides ôtées. Le son suit son animation, de même durée.</summary>
        static void Battre(Joueur joueur, Camera camera)
        {
            const float portee = 34f;
            Presence p = Creatures.Poser("Coeur d'Uzhrael", "Ignis", joueur, camera, Coeur, Quaternion.Euler(0f, 90f, 0f), portee, 1f, null, Coeur);
            p.Regler(new[] { new Presence.Etape { clip = "Bat", fin = Presence.Fin.Nord, seuil = 1000f, phase = -1f, son = Creatures.Son("coeur"), boucle = true } }, 0, new Vector2(40f, 112f), 0f, new[] { new Vector3(-22f, 0f, 82f), new Vector3(-28.6f, 0f, 82f) });
        }

        internal static Vector3 Abattre(Vector3 p)
        {
            if (!Physics.Raycast(p + Vector3.up * 0.35f, Vector3.down, out RaycastHit choc, 0.8f, 1 | 1 << Couches.Dalle)) throw new InvalidOperationException("Aucun support sous " + p.ToString("F2"));
            return choc.point;
        }

        static void APlat(string id, Vector3 p, Vector3 versLecteur, float ciel) => Relier(Glisser(id, p, versLecteur, ciel));

        /// <summary>Feuille posée à plat, tournée vers celui qui arrive.</summary>
        internal static Trouvaille Glisser(string id, Vector3 p, Vector3 versLecteur, float ciel)
        {
            Billet(id, p + Vector3.up * 0.006f, Vector3.up, -versLecteur, ciel).localScale = Vector3.one * 1.25f;
            return Indice(id, p, versLecteur, new Vector3(0.44f, 0.24f, 0.4f), Quaternion.LookRotation(-versLecteur));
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
            var vues = new List<Essais.Vue>
            {
                Vers("k01_nef", 0f, 5f, P(0f, 13f, 80f)), Vers("k02_rangs", 0.4f, 24f, P(-5f, 3f, 34f)), Vers("k03_milieu", 0f, 46f, P(0f, 16f, 100f)), Vers("k04_voute", 0f, 40f, P(0f, 30f, 62f)), Vers("k05_croisee", 0f, 71f, P(0f, 18f, 114f)),
                Vers("k06_couronne", 0f, 90.6f, P(0f, 21f, 115f), SolChoeur), Vers("k07_retour", 0f, 98f, P(0f, 9f, 0f), SolChoeur), Vers("k08_portail", 0f, 13f, P(0f, 5.4f, 0f)), Vers("k09_bas_cote", -12.4f, 8f, P(-12f, 4f, 40f)),
                Vers("k10_livre", 0f, 75.6f, _r.livre.p), Vers("k11_dortoir", -18.6f, 36f, P(-28f, 1f, 34f)), Vers("k12_sacristie", 18.6f, 40.4f, P(25f, 1.2f, 39f)), Vers("k13_primas", 23f, 62.6f, _r.image.p, SolPrimas), Vers("k14_tribune", 28f, 60f, _r.fenetre.p, SolPrimas),
                Vers("k15_autel", 0f, 100.6f, Autel, SolChoeur), Vers("k16_escalier", 0.9f, 103.95f + 0.4f, P(0f, -5f, 115f), SolChoeur), Vers("k17_pierre", 0f, 107.6f, _r.pierre.p, -0.6f), Vers("k18_coeur_porte", -22f, 82f, Coeur + Vector3.down)
            };
            if (_ignis) vues.AddRange(new[] { Vers("k19_coeur", -28.6f, 82f, Coeur), Vers("k20_registre", -29.6f, 85.4f, P(-31f, 1.1f, 85.5f)) });
            return vues.ToArray();
        }
    }
}
