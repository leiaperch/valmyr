using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène de l'Abbaye d'Ilvena de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Abbaye
    {
        const float Azimut = 87f, Elevation = 10.5f, DistanceVille = 520f;

        static readonly string[] Solides =
        {
            "Terrain", "Mur_", "Portail", "Arcade_", "Colonnes", "Bahut", "Sol_", "Eglise_", "Contreforts", "Volets", "Pierre_volets", "Poutres_tombees", "Gravats", "Paillasses_", "Lutrin", "Chaudron",
            "Aile_", "Four", "Hotte", "Tonneaux", "Buches", "Mobilier", "Chaire", "Etageres", "Pupitres", "Tabourets", "Puits", "Arbres", "Clotures", "Rochers", "Ardoises", "Charrette", "Ballots", "Bornes", "Planches"
        };

        [Serializable] sealed class Plan { public Vector3 c, n, u; }

        [Serializable] sealed class Reperes
        {
            public Plan edit, registre, ilvena, volets, four, part, tardive, copiste;
            public Vector3 lampe;
            public Vector3[] axe;
            public Lucerne[] lucernes;
            public Borne[] bornes;
        }

        static Reperes _r;
        static Pistes _pistes;

        [MenuItem("Valmyr/Construire l'Abbaye")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_abbaye.json"));
            var scene = Ouvrir(new Lieu { Nom = "L'Abbaye d'Ilvena", Rang = 2, Scene = SceneAbbaye, Suivant = "Brume", Solides = Solides, Axe = _r.axe, DebutAxe = -84f, Depart = -74f, Sortie = 96f, Elevation = Elevation, Azimut = Azimut });

            Poser("abbaye", Decor);
            Transform ville = Poser("ville", Decor);
            ville.SetPositionAndRotation(Quaternion.Euler(0f, Azimut, 0f) * Vector3.forward * DistanceVille + Vector3.up * 6f, Quaternion.Euler(0f, Azimut, 0f));
            Pic.Raser(ville, "Ville vue de l'Abbaye");
            Physics.SyncTransforms();
            Limites();
            Lucernes(_r.lucernes);
            Malades();
            Light feu = Feu(Matieres.Ciel("ciel abbaye", 1f), new Color(1f, 0.62f, 0.38f), 2.1f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            Vector3 d = Axe(-74f);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z), d.z));
            Debug.Log("[Valmyr] Abbaye : " + _pistes.Nombre + " cases atteintes à pied");
            CacherTextes();
            Soeur(joueur);
            Physics.SyncTransforms();
            FileDesMorts file = Morts(joueur);
            var aile = new Bounds();
            aile.SetMinMax(new Vector3(-19.1f, -0.2f, -15.7f), new Vector3(-10.2f, 7.8f, 15.7f));
            Ambiance ambiance = Image(feu, camera, aile);
            Regler(ambiance);
            Cendres(camera.transform, 14f);
            Rodeur(joueur, camera);
            Interface(joueur, file, ambiance, ville.position + Vector3.up * 20f, Vues());
            Fermer(scene, file);
        }

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            a.Jour = new Color(0.2f, 0.197f, 0.22f);
            a.Penombre = new Color(0.062f, 0.056f, 0.056f);
            a.Puits = new Vector4(23f, 7f, 0f, 11f);
            a.Nef.SetMinMax(new Vector3(9.9f, -0.2f, -6f), new Vector3(33.4f, 13f, 6f));
            a.GainInterieur = 0.85f;
            a.Lampe *= 0.75f;
            Lanterne(a, _r.lampe + new Vector3(-0.35f, 2.15f, -1f));
            Vector3 pied = _soeur.position + new Vector3(0.47f, 0f, -0.62f);
            pied.y = Hauteur(pied.x, pied.z, 1.2f);
            Chandelle(a, Tabouret(pied, 0.41f), Suif, 0.8f);
            a.Haut = new Color(0.31f, 0.33f, 0.4f);
            a.Bas = new Color(0.17f, 0.15f, 0.145f);
            a.Lueur = new Color(0.4f, 0.17f, 0.07f);
            a.Brume = new Color(0.034f, 0.037f, 0.045f);
            a.BrumeFeu = new Color(0.27f, 0.1f, 0.04f);
            a.Densite = 0.0095f;
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
        }

        static void Limites()
        {
            const float largeur = 18f, bas = 6f, haut = 14f, pas = 8f, porte = 30f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            Vector3 Cote(float z, float ecart)
            {
                Vector3 d = Axe(z + 1f) - Axe(z - 1f);
                return Axe(z) + new Vector3(d.z, 0f, -d.x).normalized * ecart;
            }
            void Ligne(IEnumerable<Vector3> points)
            {
                Vector3[] p = points.Select(q => new Vector3(q.x, Hauteur(q.x, q.z), q.z)).ToArray();
                for (int i = 0; i + 1 < p.Length; i++) Cloison(racine, p[i], p[i + 1], bas, haut);
            }
            foreach (int cote in new[] { -1, 1 })
            {
                var l = new List<Vector3>();
                for (float z = -80f; z <= -porte; z += pas) l.Add(Cote(z, cote * largeur));
                float mur = cote < 0 ? -29.4f : 37.6f;
                l.Add(new Vector3(mur, 0f, -25.4f));
                l.Add(new Vector3(mur, 0f, 25.4f));
                for (float z = porte; z < 98f; z += pas) l.Add(Cote(z, cote * largeur));
                l.Add(Cote(98f, cote * largeur));
                Ligne(l);
            }
            Ligne(new[] { Cote(-80f, -largeur), Cote(-80f, largeur) });
            Ligne(new[] { Cote(98f, -largeur), Cote(98f, largeur) });
        }

        /// <summary>Quatre malades restés couchés, la tête vers l'est, et une soeur assise au pied du choeur. Les autres paillasses sont vides.</summary>
        /// <summary>Malade mal relevé : il cherche dans la cour, près de la route, se retourne quand on arrive à sa hauteur, contourne les arcades et va se cacher contre l'église.</summary>
        static void Rodeur(Joueur joueur, Camera camera)
        {
            const float alerte = 8.5f, vitesse = 0.25f, portee = 20f, visage = 1.05f;
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            Vector3 G(float x, float z) => P(x, Hauteur(x, z, 1.9f), z);
            Presence p = Creatures.Poser("Malade", "Malade", joueur, camera, G(4.4f, 10f), Quaternion.Euler(0f, 180f, 0f), portee, 0.8f);
            var corps = p.gameObject.AddComponent<CapsuleCollider>(); // on ne le traverse pas
            (corps.radius, corps.height, corps.center) = (0.32f, 1.3f, Vector3.up * 0.7f);
            p.gameObject.AddComponent<Rigidbody>().isKinematic = true;
            var arret = new Presence.Etape { clip = "Arret", son = Creatures.Son("malade_arret"), boucle = true };
            Presence.Etape attente = arret, fin = arret;
            (attente.fin, attente.seuil, attente.phase) = (Presence.Fin.Proche, alerte, -1f);
            (fin.fin, fin.seuil) = (Presence.Fin.Proche, 0f); // aucune distance n'est plus petite : il reste là
            p.Regler(new[]
            {
                attente,
                new Presence.Etape { clip = "Tourne", fin = Presence.Fin.Clip, phase = -1f, fondu = 0.4f, son = Creatures.Son("malade_tourne") },
                new Presence.Etape { clip = "Marche", fin = Presence.Fin.Trajet, face = true, vitesse = vitesse, son = Creatures.Son("malade_marche"), boucle = true,
                    trajet = new[] { G(4.4f, 15.6f), G(6f, 16.1f), G(8.4f, 15.6f), P(9f, .141f, 13.6f), P(9f, .101f, 8.9f), P(9.6f, .137f, 8.45f), P(9.8f, -.025f, 8.45f), P(10.2f, .024f, 8.45f), P(11.4f, -.009f, 8.4f), P(13.5f, -.067f, 8.3f), P(13.5f, -.05f, 7.15f) } },
                fin
            }, -1, new Vector2(-34f, 42f), visage, new[] { G(-1.5f, -6f), G(-1.5f, 3f), G(-1.5f, 9f) });
        }

        static void Malades()
        {
            (float x, float z)[] lits = { (30.6f, 3.15f), (28.35f, -4.3f), (26.1f, 2f), (15.4f, -3.3f) };
            for (int i = 0; i < lits.Length; i++)
                Corps("Gisant", new Vector3(lits[i].x, Hauteur(lits[i].x, lits[i].z, 1.2f) - 0.03f, lits[i].z), Quaternion.Euler(0f, 90f + (i % 2 == 0 ? 4f : -6f), 0f), 0.3f);
            var assise = new Vector3(27.2f, 0f, 4.75f);
            assise.y = Hauteur(assise.x, assise.z, 1.2f);
            _soeur = Figurer("soeur", "Soeur", assise, Quaternion.identity, 0.55f);
            Poser("siege", Decor, 0.3f).position = assise;
        }

        static Transform _soeur;

        /// <summary>La sœur assise au pied du chœur, à qui l'on parle depuis la nef.</summary>
        static void Soeur(Joueur joueur) => Parler(_soeur, "soeur", joueur, new Vector3(28.6f, 0f, 0.6f), VisageAssis);

        static Transform Corps(string pose, Vector3 p, Quaternion q, float ciel) => Figurer("poses", pose, p, q, ciel);

        static void CacherTextes()
        {
            foreach (Borne b in _r.bornes)
            {
                Encrer("appel", b.planche, b.normale, b.haut, 0.47f, 0.376f, 0.92f, 6);
                Indice("appel", b.planche, b.normale, new Vector3(0.52f, 0.42f, 0.1f), Quaternion.LookRotation(b.normale, b.haut));
            }

            Plan p = _r.edit;
            Billet("edit", p.c + p.n * 0.005f, p.n, Vector3.up, 0.7f).localScale = Vector3.one * 3.1f;
            Relier(Indice("edit", p.c, p.n, new Vector3(0.6f, 0.5f, 0.16f), Quaternion.LookRotation(p.n)));

            p = _r.part;
            Relier(Depot("part", p.c, p.n, -p.u, 0.55f));

            p = _r.four;
            Encrer("four", p.c, p.n, Vector3.up, 1.5f, 1.2f, 0.85f, 24);
            Relier(Indice("four", p.c + Vector3.down * 0.15f, p.n, new Vector3(1.6f, 1.3f, 0.3f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.n, Vector3.up))));

            p = _r.tardive;
            Encrer("tardive", p.c, p.n, p.u, 0.21f, 0.144f, 0.95f, 8);
            Relier(Indice("tardive", p.c, -p.u, new Vector3(0.4f, 0.16f, 0.44f), Quaternion.identity));

            Pupitre();

            p = _r.registre;
            Billet("registre", p.c + p.n * 0.008f, p.n, p.u, 0.5f).localScale = Vector3.one * 2.5f;
            Relier(Indice("registre", p.c, -p.u, new Vector3(0.5f, 0.3f, 0.56f), Quaternion.identity));

            Fenetre();

            p = _r.volets;
            Encrer("volets", p.c, p.n, Vector3.up, 1.38f, 0.46f, 0.9f, 24);
            Relier(Indice("volets", p.c, p.n, new Vector3(1.5f, 0.5f, 0.16f), Quaternion.LookRotation(p.n)));
        }

        /// <summary>Aveu glissé sous le plateau : la main le tire du côté du copiste.</summary>
        static void Pupitre()
        {
            const float sorti = 0.46f;
            Plan p = _r.copiste;
            Transform papier = Billet("copiste", p.c + p.n * 0.012f, -p.n, -p.u, 0.4f);
            Vector3 vers = Vector3.ProjectOnPlane(p.u, Vector3.up).normalized;
            Trouvaille t = Indice("copiste", p.c + p.u * 0.3f + Vector3.up * 0.06f, vers, new Vector3(0.62f, 0.4f, 0.7f), Quaternion.identity, "papier");
            t.Cacher("Passer la main sous le plateau", papier, p.u * sorti, Vector3.zero, 1.3f);
            Relier(t);
        }

        /// <summary>Prière tenue par le maillet de la dernière sonneuse, sur l'appui de la fenêtre est.</summary>
        static void Fenetre()
        {
            Plan p = _r.ilvena;
            Billet("ilvena", p.c + p.n * 0.006f, p.n, p.u, 0.7f);
            var maillet = new GameObject("Maillet tenu").transform;
            maillet.SetParent(Indices);
            foreach (MeshRenderer r in Decor.Find("abbaye").GetComponentsInChildren<MeshRenderer>())
                if (r.name.StartsWith("Maillet")) r.transform.SetParent(maillet, true);
            if (maillet.childCount == 0) throw new InvalidOperationException("Maillet introuvable");
            Trouvaille t = Indice("ilvena", p.c, -p.u, new Vector3(0.36f, 0.22f, 0.4f), Quaternion.identity, "pierre");
            t.Cacher("Écarter le maillet", maillet, new Vector3(0f, 0f, 0.26f), Vector3.zero, 1f);
            Relier(t);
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
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage) => new Essais.Vue { nom = nom, position = Axe(z) + Vector3.right * ecart + Vector3.up * 0.1f, lacet = Cap(z) + lacet, tangage = tangage };
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible)
            {
                var pied = new Vector3(x, Hauteur(x, z, 1.9f), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            return new[]
            {
                Route("a01_depart", -74f, 0f, 0f, -3f), Route("a02_route", -52f, -1f, 22f, -4f), Route("a03_portail", -36f, 0.5f, 0f, -5f), Vers("a04_edit", 0f, -26.3f, _r.edit.c),
                Vers("a05_cloitre", -1.5f, -20f, new Vector3(6f, 2f, 0f)), Vers("a06_facade", -3f, -3f, new Vector3(10f, 6f, 0f)), Vers("a07_nef", 11.4f, 0f, new Vector3(33f, 3f, 0f)),
                Vers("a08_choeur", 24.6f, 1f, new Vector3(33f, 2.4f, 0f)), Vers("a08b_soeur", 28.6f, 0.6f, new Vector3(27.2f, 1.1f, 4.6f)), Vers("a08c_visage", 27.5f, 2.9f, new Vector3(27.2f, 1.15f, 4.5f)), Vers("a09_malades", 29.4f, 0f, new Vector3(27f, 0.8f, 4f)), Vers("a10_nef_ouest", 31.4f, 0.6f, new Vector3(10f, 4f, 0f)),
                Vers("a11_refectoire", -10.8f, -0.6f, new Vector3(-14.6f, 1f, -3f)), Vers("a12_part", -11.2f, -2.5f, _r.part.c), Vers("a13_cuisine", -11.4f, -9.8f, _r.four.c),
                Vers("a14_ecole", -11f, 5.4f, new Vector3(-17f, 1f, 8f)), Vers("a15_copistes", -11f, 13.6f, new Vector3(-16f, 1f, 12f)), Vers("a16_galerie", 7.8f, 12f, new Vector3(7.8f, 1.6f, -12f)),
                Vers("a17_puits", 1f, 11f, new Vector3(6f, 1f, 2f)), Vers("a18_fenetre", 31.3f, -0.4f, new Vector3(33f, 1.6f, 0.1f)), Route("a19_nord", 34f, 0.5f, 0f, -3f), Route("a20_retour", 52f, 0f, 160f, -3f),
                Vers("a21_malade_cour", -1.5f, 1f, new Vector3(9f, 1.2f, 10f)), Vers("a22_malade_porte", -9f, 7f, new Vector3(9f, 1.2f, 10f)), Vers("a23_malade_pres", 6.2f, 6.5f, new Vector3(9f, 1f, 10f)), Vers("a24_malade_galerie", 9f, 5.5f, new Vector3(9f, 1f, 10f)), Vers("a25_malade_route", -1.5f, 3f, new Vector3(4.4f, 1f, 10f)), Vers("a26_malade_route", -1.5f, 9f, new Vector3(4.4f, 1f, 12f))
            };
        }
    }
}
