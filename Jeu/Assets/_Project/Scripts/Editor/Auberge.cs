using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène de l'auberge de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Auberge
    {
        const float SeuilSalle = 0.12f, AubergeX = 16.3f;
        static readonly Vector3 PlaceVille = new Vector3(138f, 0f, 650f);

        static readonly string[] Solides = { "Terrain", "Murs", "Chaines", "Menuiserie", "Sol", "Mobilier", "Cheminee", "Tonneaux", "Tas", "Poutres_tombees", "Ecurie", "Auge", "Ballots", "Bornes", "Planches", "Socle_statue", "Rochers", "Arbres", "Charrette", "Clotures", "Torchis" };

        [Serializable] sealed class Reperes { public Borne[] bornes; public Lucerne[] lucernes; public Vector3 statue, paume, paumeAxe, paumeNormale; public Vector3[] axe; }

        static Reperes _r;

        [MenuItem("Valmyr/Construire l'auberge")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes.json"));
            var scene = Ouvrir(new Lieu { Nom = "L'auberge de Hael", Scene = SceneAuberge, Suivant = "Pic", Solides = Solides, Axe = _r.axe, DebutAxe = -117f, Depart = -70f, EcartDepart = 1.9f, Sortie = 98f, Elevation = 9f, Azimut = 12f });

            foreach (string f in new[] { "route", "auberge", "assises" }) Poser(f, Decor);
            Poser("ville", Decor).position = PlaceVille;
            Limites();
            Physics.SyncTransforms();
            Lucernes(_r.lucernes);
            Statue();
            Light feu = Feu(Matieres.Ciel(), new Color(1f, 0.67f, 0.44f), 2.1f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            CacherTextes();
            FileDesMorts file = Morts(joueur);
            Ambiance ambiance = Image(feu, camera, new Bounds(new Vector3(AubergeX, 2.6f, 0f), new Vector3(15f, 5.2f, 8.5f)));
            Lanterne(ambiance, new Vector3(AubergeX - 1.7f, 2.12f, 0.45f));
            Cendres(camera.transform, 34f);
            Interface(joueur, file, ambiance, PlaceVille + Vector3.up * 20f, Vues());
            Geant(joueur, camera);
            Fermer(scene, file);
        }

        /// <summary>Démon de la faim qui traverse les champs devant la ville, d'est en ouest, et s'arrête pour manger.</summary>
        static void Geant(Joueur joueur, Camera camera)
        {
            const float taille = 1.5f, sol = 1.4f, entree = -62f, vitesse = 2.6f * taille, portee = 420f;
            Vector3 P(float x, float z) => new Vector3(x, sol, z);
            Vector3[] fin = { P(-80f, 238f), P(-120f, 250f), P(-170f, 262f), P(-280f, 262f) };
            Presence p = Creatures.Poser("Géant", "Geant", joueur, camera, P(100f, 205f), Quaternion.LookRotation(Vector3.left), portee, 1f, Matieres.Lointain());
            p.transform.localScale = Vector3.one * taille;
            var arret = new AnimationCurve(new Keyframe(0f, 1f, 0f, 0f), new Keyframe(2.12f, 1f, 0f, 0f), new Keyframe(4.72f, 0f, 0f, 0f), new Keyframe(9.42f, 0f, 0f, 0f), new Keyframe(12.62f, 1f, 0f, 0f));
            AudioClip pas = Creatures.Son("geant_marche");
            p.Regler(new[]
            {
                new Presence.Etape { cachee = true, fin = Presence.Fin.Nord, seuil = entree, phase = -1f },
                new Presence.Etape { clip = "Marche", fin = Presence.Fin.Trajet, trajet = new[] { P(55f, 205f), P(5f, 205f), P(-20f, 209.4f) }, vitesse = vitesse, phase = 0f, son = pas, boucle = true },
                new Presence.Etape { clip = "Halte", fin = Presence.Fin.Clip, trajet = new[] { P(-35f, 212f), P(-80f, 238f) }, vitesse = vitesse, allure = arret, phase = -1f, son = Creatures.Son("geant_halte") },
                new Presence.Etape { clip = "Marche", fin = Presence.Fin.Trajet, trajet = fin, vitesse = vitesse, phase = -1f, son = pas, boucle = true }
            }, -1, new Vector2(-1000f, 1000f), 24f * taille, new[] { Axe(-66f), Axe(-40f), Axe(-10f), Axe(20f), Axe(50f) });
        }


        static void Limites()
        {
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            const float pas = 12f;
            for (float z = -88f; z < 112f; z += pas)
            {
                Vector3 a = Axe(z), b = Axe(z + pas);
                foreach (int cote in new[] { -1, 1 }) Mur(racine, (a + b) * 0.5f + Vector3.right * (cote * (cote > 0 ? 34f : 26f)), new Vector3(1f, 16f, pas + 4f));
            }
            Mur(racine, Axe(-80f), new Vector3(90f, 16f, 1f));
            Mur(racine, Axe(106f), new Vector3(90f, 16f, 1f));
        }

        static void Statue()
        {
            var o = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Art + "Modeles/PropStatue.fbx"), Decor);
            o.name = "Statue de Hael";
            Vector3 p = _r.statue;
            o.transform.position = new Vector3(p.x, Hauteur(p.x, p.z), p.z);
            o.transform.rotation = Quaternion.Euler(0f, 90f, 0f) * o.transform.rotation;
            Material m = Matieres.Accessoire("PropStatue", 0.95f, 0.93f, 0.9f, 0.6f);
            SansNiveaux(o);
            Renderer[] r = o.GetComponentsInChildren<Renderer>().OrderBy(x => x.name).ToArray();
            foreach (Renderer x in r) x.sharedMaterials = Enumerable.Repeat(m, x.sharedMaterials.Length).ToArray();
            var g = o.AddComponent<LODGroup>();
            float[] seuils = { 0.3f, 0.12f, 0.02f };
            g.SetLODs(r.Take(3).Select((x, i) => new LOD(seuils[i], new[] { x })).ToArray());
            g.RecalculateBounds();
        }

        static void CacherTextes()
        {
            for (int i = 0; i < _r.bornes.Length; i++)
            {
                Borne b = _r.bornes[i];
                Encrer("appel", b.planche, b.normale, b.haut, 0.47f, 0.376f, 0.92f, 6);
                Trouvaille t = Indice("appel", b.planche, b.normale, new Vector3(0.52f, 0.42f, 0.1f), Quaternion.LookRotation(b.normale, b.haut));
                if (i == 2) Essayer(t, Axe(b.pied.z - 5f));
            }
            Gisant();
            Socle();
            Marche();
            Livre();
            Denier(_r.bornes[4]);
            Lampe(_r.lucernes[3]);
        }

        static void Gisant()
        {
            Vector3 versRoute = Vector3.ProjectOnPlane(Axe(_r.paume.z) - _r.paume, Vector3.up).normalized;
            Billet("nerissa", _r.paume + _r.paumeNormale * 0.012f, _r.paumeNormale, -versRoute, 0.8f);
            Trouvaille t = Indice("nerissa", _r.paume, versRoute, new Vector3(0.36f, 0.24f, 0.36f), Quaternion.identity);
            Essayer(t, Axe(_r.paume.z - 5f));
        }

        static void Socle()
        {
            var face = new Vector3(4.5f, _r.statue.y + 0.72f, _r.statue.z);
            Encrer("socle", face, Vector3.left, Vector3.up, 0.92f, 0.46f, 0.85f);
            Transform offrandes = Poser("offrandes", Indices);
            Trouvaille t = Indice("socle", face, Vector3.left, new Vector3(0.9f, 1f, 1f), Quaternion.identity, "etoffe");
            t.Cacher("Écarter les offrandes", offrandes, new Vector3(-0.12f, -0.02f, -1.15f), Vector3.zero, 1.4f);
            Essayer(t, Axe(_r.statue.z - 6f));
        }

        static void Marche()
        {
            var c = new Vector3(AubergeX + 0.5f, SeuilSalle + 1.3f, -4.25f);
            Encrer("marche", c, Vector3.forward, Vector3.up, 5.76f, 1.2f, 0.9f, 72);
            Trouvaille t = Indice("marche", c, Vector3.forward, new Vector3(5.7f, 1.2f, 0.2f), Quaternion.identity);
            Essayer(t, Sol(6.2f, -1.27f), new Vector3(10.4f, 0f, -1.27f));
        }

        static void Livre()
        {
            const float ciel = 0.45f;
            var p = new Vector3(AubergeX + 5.75f, SeuilSalle + 0.317f, -1.75f);
            Objet("objets", "Livre Pages", p, Quaternion.identity, ciel);
            const float marge = 0.012f, page = 0.142f;
            Feuille("serrure", p, Vector3.back, Vector3.right, 0.118f, 0.14f, 0.9f, 10, (q, u, v) =>
            {
                float k = (marge + u * 0.118f) / page;
                return p + new Vector3((v - 0.5f) * 0.14f, 0.0165f + 0.017f * Mathf.Sin(k * 2.6f + 0.35f) * (1f - k * 0.5f), -k * page);
            });
            Trouvaille t = Indice("serrure", p + Vector3.up * 0.02f, Vector3.left, new Vector3(0.36f, 0.2f, 0.42f), Quaternion.identity);
            Finir(t, new[] { Sol(10.4f, -1.27f), new Vector3(19.4f, 0f, -0.55f), new Vector3(21.6f, 0f, -0.3f) }, Sol(p.x, p.z + 1f));
        }

        static void Denier(Borne b)
        {
            Vector3 versRoute = Vector3.ProjectOnPlane(b.normale, Vector3.up).normalized;
            Vector3 p = b.pied + versRoute * 0.52f;
            p.y = Hauteur(p.x, p.z);
            Physics.Raycast(p + Vector3.up, Vector3.down, out RaycastHit sol, 3f, 1);
            Essayer(Depot("hael", p, sol.normal, versRoute, 0.7f), Axe(b.pied.z - 5f));
        }

        static void Lampe(Lucerne l)
        {
            Transform lampadaire = Decor.Find("Lucerne 3");
            Vector3 versRoute = Vector3.ProjectOnPlane(Axe(l.pied.z) - l.pied, Vector3.up).normalized;
            Vector3 cage = Cage(lampadaire.GetComponentInChildren<MeshFilter>());
            Quaternion r = Quaternion.LookRotation(-versRoute);
            Billet("lampe", cage - Vector3.up * 0.045f - versRoute * 0.02f, (versRoute + Vector3.up * 0.35f).normalized, Vector3.up, 0.8f);
            Transform vitre = Poser("carreau", Indices);
            vitre.SetPositionAndRotation(cage + versRoute * 0.1f + r * new Vector3(-0.075f, -0.1175f, 0f), r);
            Trouvaille t = Indice("lampe", cage, versRoute, new Vector3(0.34f, 0.4f, 0.34f), r, "verre");
            t.Cacher("Ouvrir la lampe", vitre, Vector3.zero, new Vector3(0f, 108f, 0f), 1.1f);
            Essayer(t, Axe(l.pied.z - 5f));
        }

        static Essais.Vue[] Vues()
        {
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage) => new Essais.Vue { nom = nom, position = Axe(z) + Vector3.right * ecart + Vector3.up * 0.1f, lacet = Cap(z) + lacet, tangage = tangage };
            Essais.Vue Salle(string nom, float x, float z, float lacet, float tangage) => new Essais.Vue { nom = nom, position = new Vector3(AubergeX + x, SeuilSalle + 0.08f, z), lacet = lacet, tangage = tangage };
            return new[]
            {
                Route("01_depart", -70f, 0f, 0f, 0f), Route("02_route", -44f, 1.2f, 6f, 0f), Route("03_statue", -17f, -0.6f, 38f, 0f), Route("04_auberge", -9f, -2.4f, 62f, -6f),
                Route("05_porte", -1.3f, 2.2f, 88f, 0f), Salle("06_salle", -6.6f, -1.4f, 82f, 2f), Salle("07_foyer", 1.5f, -0.6f, 90f, 8f), Salle("08_mur", 0.6f, 0.2f, 180f, 2f),
                Salle("09_sortie", 5.6f, 0.4f, 268f, 0f), Route("10_nord", 18f, 0.4f, 0f, -3f), Route("14_geant_passe", 6f, 0f, 2f, -5f), Route("15_geant_halte", 58f, 0f, -9f, -6f), Route("16_geant_loin", 84f, 0f, -14f, -6f), Route("11_file", 40f, 2.8f, -150f, 2f), Route("12_ville", 88f, 0f, 0f, -4f), Route("13_sud", -62f, 0f, 180f, 0f)
            };
        }
    }
}
