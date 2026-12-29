using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène de la Brume de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Brume
    {
        const float Azimut = 87f, Elevation = 10f, PlanLointain = 90f, Soulevement = 0.014f;

        static readonly string[] Solides =
        {
            "Terrain", "Poteau", "Cabane", "Plancher", "Porte", "Charrette", "Toit", "Mobilier", "Tabouret", "Paillasses_", "Couvertures_pile", "Buches", "Oreillers", "Pierre_nuit", "Ballots", "Bornes", "Planches",
            "Pierres", "Piquets", "Moutons", "Arbres", "Rochers"
        };
        static readonly string[] Respirent = { "Couche", "Dormeurs_robe" };
        // Groupes de dormeurs : position le long du chemin, écart à l'axe.
        static readonly Vector2[] Groupes = { new Vector2(-46f, 8.2f), new Vector2(-13f, -8.2f), new Vector2(-4f, 8.6f), new Vector2(12f, -14f), new Vector2(19f, 8.4f), new Vector2(31f, -8.6f), new Vector2(60f, -8.4f), new Vector2(64f, 8.6f), new Vector2(74f, -7.6f) };

        [Serializable] sealed class Plan { public Vector3 c, n, u; }

        [Serializable] sealed class Reperes
        {
            public Plan edit, gardien, berger, sannoth, nuit, foulard, robe;
            public Plan[] chanson;
            public Vector3 lampe;
            public Vector3[] axe, corde, cabane;
            public Lucerne[] lucernes;
            public Borne[] bornes;
        }

        static Reperes _r;
        static Pistes _pistes;

        [MenuItem("Valmyr/Construire la Brume")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_brume.json"));
            var scene = Ouvrir(new Lieu { Nom = "La Brume", Rang = 3, Scene = SceneBrume, Suivant = "Paludes", Solides = Solides, Axe = _r.axe, DebutAxe = -84f, Depart = -74f, Sortie = 96f, Elevation = Elevation, Azimut = Azimut });

            Transform decor = Poser("brume", Decor);
            foreach (MeshRenderer m in decor.GetComponentsInChildren<MeshRenderer>())
                if (Respirent.Any(m.name.StartsWith)) m.sharedMaterial = Matieres.Souffle(m.sharedMaterial, Soulevement);
            Physics.SyncTransforms();
            Limites();
            Lucernes(_r.lucernes);
            Light feu = Feu(Matieres.Ciel("ciel brume", 1f, 1f), new Color(0.8f, 0.68f, 0.6f), 0.35f);
            Joueur joueur = CreerJoueur(out Camera camera);
            camera.farClipPlane = PlanLointain;
            Physics.SyncTransforms();
            Vector3 d = Axe(-74f);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z), d.z));
            Debug.Log("[Valmyr] Brume : " + _pistes.Nombre + " cases atteintes à pied");
            CacherTextes();
            Mensonge(joueur, camera);
            Physics.SyncTransforms();
            FileDesMorts file = Morts(joueur);
            var cabane = new Bounds();
            cabane.SetMinMax(_r.cabane[0], _r.cabane[1]);
            Ambiance ambiance = Image(feu, camera, cabane);
            Regler(ambiance);
            Cendres(camera.transform, 5f);
            Sons sons = Interface(joueur, file, ambiance, Axe(0f) + new Vector3(400f, 20f, 20f), Vues());
            sons.Endormir(Enumerable.Range(0, 3).Select(i => Son("dormeurs_" + i)).ToArray(), Groupes.Select(g => Sol(Axe(g.x) + Vector3.right * g.y) + Vector3.up * 0.4f).ToArray());
            Fermer(scene, file);
        }

        static Vector3 PlaceMensonge => Sol(new Vector3(-8.7f, 0f, 6f));

        static Vector3 Sol(Vector3 p) => new Vector3(p.x, Hauteur(p.x, p.z), p.z);

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            a.Jour = new Color(0.1f, 0.1f, 0.11f);
            a.Penombre = new Color(0.05f, 0.046f, 0.046f);
            a.GainInterieur = 0.9f;
            a.Lampe *= 0.55f;
            Lanterne(a, _r.lampe + Vector3.down * 0.72f);
            a.Haut = new Color(0.62f, 0.65f, 0.71f);
            a.Bas = new Color(0.4f, 0.39f, 0.39f);
            a.Lueur = new Color(0.16f, 0.11f, 0.085f);
            a.Brume = new Color(0.185f, 0.196f, 0.212f);
            a.BrumeFeu = new Color(0.245f, 0.212f, 0.188f);
            a.Densite = 0.056f;
            a.Nappes = new Vector4(0.42f, 0.16f, 0.5f, 0.85f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
        }

        /// <summary>Démon du mensonge : à gauche du chemin, la femme de Josse lui fait signe. Fixée trop longtemps, elle se défait et s'enfonce dans le sol.</summary>
        static void Mensonge(Joueur joueur, Camera camera)
        {
            const float regard = 3.5f, portee = 34f;
            Vector3 pied = PlaceMensonge;
            Presence p = Creatures.Poser("Mensonge", "Mensonge", joueur, camera, pied, Quaternion.LookRotation(Vector3.ProjectOnPlane(Axe(-3f) - pied, Vector3.up)), portee, 1f, Matieres.Apparition(pied));
            p.Regler(new[]
            {
                new Presence.Etape { clip = "Appel", fin = Presence.Fin.Regard, seuil = regard, phase = 0f, son = Creatures.Son("mensonge_appel"), boucle = true },
                new Presence.Etape { clip = "Devoile", fin = Presence.Fin.Clip, taille = new AnimationCurve(new Keyframe(3.3f, 1f, 0f, 0f), new Keyframe(8.6f, 1.7f, 0f, 0f)), phase = -1f, son = Creatures.Son("mensonge_devoile") }
            }, -1, new Vector2(-34f, 40f), 1.5f, new[] { Axe(-26f), Axe(-16f), Axe(-7f) });
        }

        static void Limites()
        {
            const float largeur = 18f, bas = 6f, haut = 14f, pas = 6f, debut = -80f, fin = 98f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            Vector3 Cote(float z, float ecart)
            {
                Vector3 d = Axe(z + 1f) - Axe(z - 1f);
                return Sol(Axe(z) + new Vector3(d.z, 0f, -d.x).normalized * ecart);
            }
            foreach (int cote in new[] { -1, 1 })
                for (float z = debut; z < fin; z += pas) Cloison(racine, Cote(z, cote * largeur), Cote(Mathf.Min(z + pas, fin), cote * largeur), bas, haut);
            Cloison(racine, Cote(debut, -largeur), Cote(debut, largeur), bas, haut);
            Cloison(racine, Cote(fin, -largeur), Cote(fin, largeur), bas, haut);
        }

        static void CacherTextes()
        {
            foreach (Borne b in _r.bornes)
            {
                Encrer("appel", b.planche, b.normale, b.haut, 0.47f, 0.376f, 0.92f, 6);
                Indice("appel", b.planche, b.normale, new Vector3(0.52f, 0.42f, 0.1f), Quaternion.LookRotation(b.normale, b.haut));
            }

            Plan p = _r.edit;
            Encrer("dormir", p.c, p.n, p.u, 0.54f, 0.48f, 0.95f, 6);
            Relier(Indice("dormir", p.c, p.n, new Vector3(0.66f, 0.6f, 0.16f), Quaternion.LookRotation(p.n)));

            for (int i = 0; i < _r.chanson.Length; i++)
            {
                p = _r.chanson[i];
                Encrer("corde_" + i, p.c, p.n, p.u, 0.21f, 0.42f, 0.95f, 8);
                Trouvaille t = Indice("corde", p.c, p.n, new Vector3(0.28f, 0.6f, 0.26f), Quaternion.LookRotation(p.n));
                if (i == 0) Relier(t);
            }

            p = _r.berger;
            Billet("berger", p.c + p.n * 0.006f, p.n, Vector3.up, 0.45f).localScale = Vector3.one * 1.7f;
            Relier(Indice("berger", p.c, p.n, new Vector3(0.44f, 0.4f, 0.14f), Quaternion.LookRotation(p.n)));

            p = _r.gardien;
            Billet("gardien", p.c + p.n * 0.006f, p.n, p.u, 0.45f).localScale = Vector3.one * 1.3f;
            Relier(Indice("gardien", p.c, -p.u, new Vector3(0.4f, 0.2f, 0.36f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.u, Vector3.up))));

            Poche();
            Oreiller();

            p = _r.nuit;
            Encrer("nuit", p.c, p.n, p.u, 0.62f, 0.62f, 0.95f, 16);
            Relier(Indice("nuit", p.c, p.n, new Vector3(0.8f, 0.8f, 0.4f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.n, Vector3.up))));

            Denier();
        }

        /// <summary>Aveu glissé dans la poche de la robe nouée à la corde.</summary>
        static void Poche()
        {
            Plan p = _r.robe;
            Transform papier = Billet("confesseur", p.c - p.n * 0.2f, p.n, Vector3.up, 0.7f);
            Trouvaille t = Indice("confesseur", p.c + Vector3.up * 0.1f, p.n, new Vector3(0.44f, 0.5f, 0.3f), Quaternion.LookRotation(p.n), "papier");
            t.Cacher("Fouiller la poche de la robe", papier, p.n * 0.24f + Vector3.up * 0.1f, Vector3.zero, 1.2f);
            Relier(t);
        }

        /// <summary>Prière cachée sous le ballot de linge de la première couchette.</summary>
        static void Oreiller()
        {
            Plan p = _r.sannoth;
            Vector3 vers = Vector3.ProjectOnPlane(-p.u, Vector3.up).normalized;
            Transform papier = Billet("sannoth", p.c + p.n * 0.008f, p.n, p.u, 0.7f);
            Trouvaille t = Indice("sannoth", p.c + Vector3.up * 0.1f, vers, new Vector3(0.6f, 0.36f, 0.5f), Quaternion.LookRotation(vers), "papier");
            t.Cacher("Glisser la main sous l'oreiller", papier, vers * 0.2f + Vector3.up * 0.03f, Vector3.zero, 1.2f);
            Relier(t);
        }

        /// <summary>Le foulard tient au dernier piquet ; la lettre et le denier sont au pied, du côté du chemin.</summary>
        static void Denier()
        {
            Plan p = _r.foulard;
            Vector3 vers = Vector3.ProjectOnPlane(p.n, Vector3.up).normalized, pied = p.c + vers * 0.34f;
            Physics.Raycast(new Vector3(pied.x, pied.y + 3f, pied.z), Vector3.down, out RaycastHit choc, 8f, 1);
            Relier(Depot("foulard", choc.point, choc.normal, vers, 0.8f));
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
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage) => new Essais.Vue { nom = nom, position = Sol(Axe(z) + Vector3.right * ecart) + Vector3.up * 0.1f, lacet = Cap(z) + lacet, tangage = tangage };
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible)
            {
                var pied = new Vector3(x, Hauteur(x, z, 1.9f), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Essais.Vue Face(string nom, Plan p, float recul, Vector3 sens) => Vers(nom, p.c.x + sens.x * recul, p.c.z + sens.z * recul, p.c);
            Vector3 cote = Vector3.right;
            return new[]
            {
                Route("b01_depart", -74f, 0f, 0f, -2f), Face("b02_edit", _r.edit, 1.6f, _r.edit.n), Face("b03_piquet", _r.chanson[0], 0.9f, _r.chanson[0].n), Route("b04_corde", -40f, 0.4f, 4f, -2f),
                Vers("b05_cabane", -3f, -26f, new Vector3(-10f, 1.6f, -30f)), Vers("b06_dedans", -9.4f, -30f, new Vector3(-12.4f, 1.1f, -29.6f)), Face("b07_berger", _r.berger, 1.1f, _r.berger.n),
                Route("b08_dormeurs", -17f, -2f, -45f, 8f), Vers("b09_mensonge", Axe(-7f).x, -7f, PlaceMensonge + Vector3.up * 1.7f), Vers("b10_plus_pres", Axe(2f).x, 2f, PlaceMensonge + Vector3.up * 2f), Vers("b11_creux", -8.5f, 10f, _r.nuit.c),
                Face("b12_robe", _r.robe, 1.7f, _r.robe.n), Vers("b13_couchettes", 7f, 43.2f, new Vector3(9.4f, 0.3f, 45.4f)), Route("b13b_trace", 33.5f, 0f, 32f, 8f), Vers("b13c_tete", 8f, 46.9f, new Vector3(9.8f, 0.2f, 45.4f)), Route("b14_moutons", 26f, 3f, 40f, 6f), Route("b15_groupe", 55f, -2.5f, -50f, 10f),
                Vers("b16_foulard", _r.foulard.c.x + 1.1f, _r.foulard.c.z - 1f, _r.foulard.c - cote * 0.2f + Vector3.down * 0.2f), Route("b17_sortie", 80f, 0f, 0f, -2f), Route("b18_retour", 40f, 0f, 180f, -2f)
            };
        }
    }
}
