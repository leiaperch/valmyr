using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène des Faubourgs de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Faubourgs
    {
        const float Azimut = 24f, Elevation = 21f, AzimutVille = 7f, DistanceVille = 420f, Sud = -115f, Nord = 99.5f;

        const float ToileHaute = 1.9f;

        static readonly string[] Solides =
        {
            "Terrain", "Colosse", "Rempart", "Tour", "Contrefort", "Eboulis", "Cabane", "Porte", "Etage", "Etal", "Marchand", "Chevalier", "Tonneaux", "Brasero", "Banniere", "Four", "Dalles", "Pierre", "Bornes",
            "Digue", "Avis_enduit", "Futs", "Jarres", "Tables", "Charrette", "Mobilier", "Seuil", "Auvents_mats"
        };
        // La poitrine du colosse, entre les deux ouvertures.
        static readonly Vector3 PoitrineBas = new Vector3(-6f, -1f, -26f), PoitrineHaut = new Vector3(6f, 9f, -2f);

        [Serializable] sealed class Plan { public Vector3 c, n, u; }
        [Serializable] sealed class Pose { public Vector3 p, n; }
        [Serializable] sealed class Cabane { public Vector3 p, n, attable, interieur; }
        [Serializable] sealed class Logis { public Vector3 porte, n, seuil, lettre; }
        [Serializable] sealed class Pan { public Vector3 a, b; public float h; }

        [Serializable] sealed class Reperes
        {
            public Plan rouage, avis, four, marelle, pierre;
            public Pose guetteur, macons;
            public Cabane nerissa;
            public Logis petit;
            public Vector3 lampe;
            public Vector3[] axe, file;
            public Pan[] murs;
        }

        static Reperes _r;
        static Pistes _pistes;

        static readonly string[] Murs = { "Rempart", "Tour_", "Contrefort" };

        [MenuItem("Valmyr/Construire les Faubourgs")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_faubourgs.json"));
            var scene = Ouvrir(new Lieu { Nom = "Les Faubourgs", Rang = 5, Scene = SceneFaubourgs, Suivant = "Cimetiere", Solides = Solides, Axe = _r.axe, DebutAxe = -118f, Depart = -110f, Sortie = 94f, Elevation = Elevation, Azimut = Azimut });

            Transform decor = Poser("faubourgs", Decor);
            // Une toile qui pend entre la taille du joueur et sa taille plus une marche le coince : il passe dessous.
            foreach (MeshCollider c in decor.GetComponentsInChildren<MeshCollider>().Where(c => c.name.StartsWith("Cabane") && c.name.Contains("toile") && c.bounds.min.y > ToileHaute).ToArray()) UnityEngine.Object.DestroyImmediate(c);
            // Les pierres n'ont pas de face arrière : le soleil, derrière le mur, passerait entre leurs bords.
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
                if (Murs.Any(r.name.StartsWith) && r.shadowCastingMode == UnityEngine.Rendering.ShadowCastingMode.On) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.TwoSided;
            // Le père du décor laisse sa place, sur le même banc, à celui qui parle.
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>().Where(r => r.name.StartsWith("Mort_attable")).ToArray()) UnityEngine.Object.DestroyImmediate(r.gameObject);
            Vector3 dehors = _r.nerissa.n.normalized;
            Transform pere = Figurer("pere", "Pere", _r.nerissa.attable - dehors * 0.06f, Tourne(dehors), 0.3f);
            Transform ville = Cite();
            Physics.SyncTransforms();
            Limites();
            Material ciel = Matieres.Ciel("ciel faubourgs", 0.75f);
            ciel.SetVector("_Zenith", new Vector4(0.02f, 0.0065f, 0.0085f, 1f));
            ciel.SetVector("_Horizon", new Vector4(0.13f, 0.024f, 0.014f, 1f));
            ciel.SetVector("_Braise", new Vector4(1.1f, 0.16f, 0.035f, 1f));
            EditorUtility.SetDirty(ciel);
            Light feu = Feu(ciel, new Color(1f, 0.35f, 0.16f), 2.3f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            Vector3 d = Axe(-110f);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z), d.z));
            Debug.Log("[Valmyr] Faubourgs : " + _pistes.Nombre + " cases atteintes à pied");
            CacherTextes();
            Parler(pere, "bol", joueur, _r.nerissa.attable + dehors * 2.05f, VisageAssis);
            Rongeurs(joueur, camera);
            Physics.SyncTransforms();
            FileDesMorts file = Morts(joueur, _r.file);
            var poitrine = new Bounds();
            poitrine.SetMinMax(PoitrineBas, PoitrineHaut);
            Ambiance ambiance = Image(feu, camera, poitrine);
            Regler(ambiance);
            Cendres(camera.transform, 7f);
            Couchant(camera, "ombre_faubourgs", "Ombre des Faubourgs");
            Sons sons = Interface(joueur, file, ambiance, ville.position, Vues());
            sons.Endormir(new[] { Son("rouage") }, new[] { new Vector3(-4.5f, 2f, -10f), new Vector3(4.5f, 3f, -18f) });
            Creatures.Flaireur(Ronde(file), new Vector2(-6f, 90f), TailleFlaireur);
            Fermer(scene, file);
        }

        const float TailleFlaireur = 1.8f;

        /// <summary>Un point par mètre le long de la rue, à côté de la file, là où le démon passe sans toucher les étals.</summary>
        static Vector3[] Ronde(FileDesMorts file)
        {
            const float debut = 6f, fin = 84f, large = 0.6f, haut = 1.3f, pas = 0.1f, virage = 0.25f;
            const int masque = 1 | 1 << 2 | 1 << Couches.Dalle, crans = 17;
            float a = file.Situer(new Vector3(4f, 0f, debut), out _), b = file.Situer(new Vector3(5f, 0f, fin), out _);
            int n = (int)(b - a);
            Physics.SyncTransforms();
            float Ecart(int c) => 1.4f + c * pas;
            bool Libre(int k, float e)
            {
                Vector3 p = file.Point(a + k, e, out Vector3 sens);
                p.y = Hauteur(p.x, p.z, p.y + 1.6f);
                for (int d = -1; d <= 1; d++)
                {
                    Vector3 q = p + sens * (d * 0.7f);
                    if (Physics.CheckCapsule(q + Vector3.up * (large + 0.3f), q + Vector3.up * haut, large, masque)) return false;
                }
                return true;
            }

            // Chemin le moins coûteux d'un bout à l'autre : ni étal, ni écart brusque, près de 1,9 m de la file.
            (float cout, float[] trace, int serres) Tracer(float cote)
            {
                var cout = new float[n, crans];
                var venu = new int[n, crans];
                var bloque = new bool[n, crans];
                for (int k = 0; k < n; k++)
                    for (int c = 0; c < crans; c++)
                    {
                        bloque[k, c] = !Libre(k, Ecart(c) * cote);
                        float ici = (bloque[k, c] ? 100f : 0f) + Mathf.Abs(Ecart(c) - 1.9f), mieux = k == 0 ? 0f : float.MaxValue;
                        for (int q = 0; k > 0 && q < crans; q++)
                        {
                            float saut = Mathf.Abs(q - c) * pas, v = cout[k - 1, q] + saut * 2f + (saut > virage ? 40f : 0f);
                            if (v < mieux) (mieux, venu[k, c]) = (v, q);
                        }
                        cout[k, c] = ici + mieux;
                    }
                int bas = Enumerable.Range(0, crans).OrderBy(c => cout[n - 1, c]).First(), serres = 0;
                float total = cout[n - 1, bas];
                var trace = new float[n];
                for (int k = n - 1; k >= 0; bas = venu[k--, bas])
                {
                    trace[k] = Ecart(bas) * cote;
                    if (bloque[k, bas]) serres++;
                }
                return (total, trace, serres);
            }
            (float cout, float[] trace, int serres) gauche = Tracer(-1f), droite = Tracer(1f), choix = gauche.cout <= droite.cout ? gauche : droite;
            Debug.Log("[Valmyr] ronde du flaireur : " + n + " m, serrés à gauche " + gauche.serres + ", à droite " + droite.serres + ", écarts " + string.Join(" ", choix.trace.Select(e => e.ToString("F1"))));
            float[] doux = choix.trace;
            return doux.Select((e, k) =>
            {
                Vector3 p = file.Point(a + k, e, out Vector3 _);
                p.y = Hauteur(p.x, p.z, p.y + 1.6f);
                return p;
            }).ToArray();
        }

        static Transform Cite()
        {
            Transform ville = Poser("ville", Decor);
            ville.SetPositionAndRotation(Quaternion.Euler(0f, AzimutVille, 0f) * Vector3.forward * DistanceVille + Vector3.up * 2f, Quaternion.Euler(0f, AzimutVille, 0f));
            Pic.Raser(ville, "Ville vue des Faubourgs");
            return ville;
        }

        /// <summary>Soleil rouge derrière un géant : disque, ombre lointaine et rayons dans la fumée.</summary>
        internal static void Couchant(Camera camera, string fichier, string nom)
        {
            byte[] b = File.ReadAllBytes(Art + "Decor/" + fichier + ".bytes");
            int l = System.BitConverter.ToInt32(b, 0), h = System.BitConverter.ToInt32(b, 4);
            float x = System.BitConverter.ToSingle(b, 8), z = System.BitConverter.ToSingle(b, 12), pas = System.BitConverter.ToSingle(b, 16);
            var t = new Texture2D(l, h, TextureFormat.RHalf, false, true) { name = nom, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            t.SetPixelData(b, 0, 20);
            t.Apply(false, false);
            string chemin = Produits + nom + ".asset";
            AssetDatabase.DeleteAsset(chemin);
            AssetDatabase.CreateAsset(t, chemin);
            var o = new GameObject("Soleil");
            o.SetActive(false);
            o.AddComponent<Soleil>().Preparer(t, new Vector4(x, z, 1f / (l * pas), 1f / (h * pas)));
            o.SetActive(true);

            var m = new Mesh { name = "Rais", vertices = new[] { new Vector3(-1f, -1f), new Vector3(3f, -1f), new Vector3(-1f, 3f) }, triangles = new[] { 0, 1, 2 }, bounds = new Bounds(Vector3.zero, Vector3.one * 4000f) };
            var rais = new GameObject("Rais du soleil");
            rais.transform.SetParent(camera.transform, false);
            Mesh plein = Garder(m, "Rais");
            plein.bounds = new Bounds(Vector3.zero, Vector3.one * 4000f); // plein écran : jamais écarté par le champ de la caméra
            EditorUtility.SetDirty(plein);
            rais.AddComponent<MeshFilter>().sharedMesh = plein;
            var r = rais.AddComponent<MeshRenderer>();
            r.sharedMaterial = Matieres.Rais();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            camera.GetComponent<UnityEngine.Rendering.Universal.UniversalAdditionalCameraData>().requiresDepthTexture = true;
        }

        static void Regler(Ambiance a)
        {
            // Sur la table de Nerissa, entre le père et la chandelle éteinte.
            Chandelle(a, new Vector3(-0.12f, Hauteur(-0.12f, 70.73f, 1.1f), 70.73f), Suif, 0.8f);
            a.Renvoi = Color.black;
            a.Jour = new Color(0.05f, 0.05f, 0.057f);
            a.Penombre = new Color(0.1f, 0.085f, 0.077f);
            a.GainInterieur = 0.95f;
            a.Lampe *= 1.1f;
            a.PorteeLampe = 5.5f; // la poitrine fait seize metres de haut
            Lanterne(a, _r.lampe);
            a.Haut = new Color(0.56f, 0.6f, 0.76f);
            a.Bas = new Color(0.46f, 0.32f, 0.3f);
            a.Lueur = new Color(0.6f, 0.11f, 0.045f);
            a.Brume = new Color(0.045f, 0.02f, 0.022f);
            a.BrumeFeu = new Color(0.3f, 0.045f, 0.013f);
            a.Densite = 0.005f;
            a.Nappes = new Vector4(0.3f, 0.1f, 0.4f, 0.3f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = 0.35f;
        }

        static void Limites()
        {
            const float bas = 1f, haut = 9f, ecart = 4f, ouest = 1.5f, est = 14f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            foreach (Pan p in _r.murs) Cloison(racine, p.a, p.b, bas, haut);
            float axe = Axe(Sud).x;
            void Mur(float ax, float az, float bx, float bz) => Cloison(racine, new Vector3(ax, 0f, az), new Vector3(bx, 0f, bz), bas, haut);
            Mur(axe - ecart, Sud, axe + ecart, Sud);
            Mur(ouest, Nord, est, Nord);
        }

        static void CacherTextes()
        {
            Plan p = _r.rouage;
            Affiche("rouage", p.c, p.n, 0.5f);

            p = _r.avis;
            Encrer("avis", p.c, p.n, p.u, 2.4f, 1.92f, 0.95f, 30);
            Relier(Indice("avis", p.c, p.n, new Vector3(2.5f, 2f, 0.3f), Quaternion.LookRotation(p.n)));

            p = _r.four;
            Encrer("talus", p.c, p.n, Vector3.up, 0.62f, 0.62f, 1f, 14);
            Relier(Indice("talus", p.c, p.n, new Vector3(0.7f, 0.7f, 0.2f), Quaternion.LookRotation(p.n)));

            p = _r.marelle;
            Encrer("mur", p.c, p.n, p.u, 4.2f, 3.36f, 0.95f, 44);
            Relier(Indice("mur", p.c + Vector3.up * 0.1f, -p.u, new Vector3(3.6f, 0.3f, 2.8f), Quaternion.LookRotation(p.u)));

            p = _r.pierre;
            Encrer("valmyr", p.c, p.n, p.u, 1.56f, 0.65f, 1f, 18);
            Relier(Indice("valmyr", p.c + Vector3.up * 0.05f, -p.u, new Vector3(1.6f, 0.24f, 0.76f), Quaternion.LookRotation(p.u)));

            Affiche("macons", _r.macons.p, _r.macons.n, 0.45f);

            APlat("guetteur", _r.guetteur.p, Vector3.left, 0.75f);
            APlat("seuils", _r.nerissa.p, _r.nerissa.n, 0.75f);

            Logis l = _r.petit;
            Encrer("initiale", l.porte + l.n * 0.03f + Vector3.up * 0.1f, l.n, Vector3.up, 0.72f, 0.9f, 1f, 16);
            APlat("petit", l.lettre, l.n, 0.8f);
        }

        /// <summary>Feuille à la verticale contre une paroi.</summary>
        static void Affiche(string id, Vector3 p, Vector3 n, float ciel)
        {
            Billet(id, p + n * 0.008f, n, Vector3.up, ciel).localScale = Vector3.one * 1.4f;
            Relier(Indice(id, p, n, new Vector3(0.46f, 0.36f, 0.24f), Quaternion.LookRotation(n)));
        }

        /// <summary>Feuille posée au sol ou sur un seuil, tournée vers celui qui arrive.</summary>
        static void APlat(string id, Vector3 p, Vector3 versLecteur, float ciel)
        {
            Billet(id, p + Vector3.up * 0.005f, Vector3.up, -versLecteur, ciel).localScale = Vector3.one * 1.25f;
            Relier(Indice(id, p, versLecteur, new Vector3(0.44f, 0.24f, 0.4f), Quaternion.LookRotation(-versLecteur)));
        }

        static void Relier(Trouvaille t)
        {
            Physics.SyncTransforms();
            Vector3 place = _pistes.Lecture(t);
            Vector3[] chemin = _pistes.Vers(place, 26f);
            Finir(t, chemin, place);
            Debug.Log("[Valmyr] " + t.Id + " : lu depuis " + place.ToString("F1") + ", " + chemin.Length + " virages");
        }

        /// <summary>Démons de la faim : ils rongent ce qui reste du dieu, dans la poitrine et sur l'armure. Aucun ne se voit depuis la crête.</summary>
        static void Rongeurs(Joueur joueur, Camera camera)
        {
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            Vector3[] versBarillet = { P(4f, .31f, -15.8f), P(3.8f, .18f, -17.2f), P(3.9f, .14f, -17.9f), P(5.6f, .27f, -19.4f), P(6.6f, .37f, -19.5f), P(7.2f, .47f, -19f), P(7.4f, .6f, -18.2f), P(7.2f, .55f, -17.4f), P(6.8f, .49f, -17.2f) };
            Vector3[] versFond = { P(6.6f, .2f, -8.4f), P(7.2f, .08f, -11.6f), P(7.4f, .55f, -13.4f), P(6.8f, .71f, -14.2f) };
            Rongeur("roue", P(4.072f, .33f, -15.874f), P(-.424f, .905f, .016f), P(.128f, .077f, -.989f), 1.5f, 7.5f, new Vector2(-60f, 12f), versBarillet);
            Rongeur("engrenage", P(6.867f, .342f, -8.433f), P(-.478f, .877f, -.038f), P(-.253f, -.096f, .963f), 1.5f, 8f, new Vector2(-35f, 20f), versFond);
            Rongeur("cotes", P(-5.135f, .325f, -25.789f), P(-.072f, .975f, .209f), P(.617f, .208f, -.759f), 1.5f, 7f, new Vector2(-45f, 12f), null);
            Rongeur("barillet", P(4.987f, 6.763f, -18.003f), P(-.011f, .802f, -.598f), P(-.581f, .481f, .656f), 1.3f, 11f, new Vector2(-60f, 8f), null);
            Rongeur("bras", P(-11.259f, 7.655f, 7.92f), P(.846f, .503f, .177f), P(-.248f, .078f, .966f), 2.4f, 17f, new Vector2(-30f, 45f), null);

            void Rongeur(string nom, Vector3 place, Vector3 normale, Vector3 tete, float taille, float alerte, Vector2 veille, Vector3[] fuite)
            {
                const float avant = 9f;
                Creatures.Rongeur(joueur, camera, nom, place, normale, tete, taille, alerte, veille, fuite, new[] { Axe(place.z - 2f * avant), Axe(place.z - avant), Axe(place.z - 1f) });
            }
        }

        static Essais.Vue[] Vues()
        {
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage)
            {
                Vector3 p = Axe(z) + Vector3.right * ecart;
                return new Essais.Vue { nom = nom, position = new Vector3(p.x, Hauteur(p.x, p.z, z < -62f ? 60f : 1.9f) + 0.1f, p.z), lacet = Cap(z) + lacet, tangage = tangage };
            }
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible)
            {
                var pied = new Vector3(x, Hauteur(x, z, 1.9f), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Essais.Vue Devant(string nom, Vector3 c, Vector3 n, float recul) => Vers(nom, c.x + n.x * recul, c.z + n.z * recul, c);
            Essais.Vue Rongeur(string nom, float z, Vector3 cible) => Vers(nom, Axe(z).x, z, cible);
            Logis l = _r.petit;
            return new[]
            {
                Route("f01_depart", -110f, 0f, 0f, -4f), Route("f01b_montee", -98f, 0f, 0f, -6f), Route("f01c_crete", -90.5f, 1.9f, 2f, -8f), Route("f01d_revelation", -86f, 1.7f, 0f, -8f), Route("f01e_descente", -74f, 0f, -14f, 0f), Route("f02_marche", -56f, 0f, 0f, -8f), Route("f02b_jambe", -50f, 0f, 52f, -16f), Route("f03_etals", -44f, 0f, 48f, 0f), Route("f04_casque", -34f, 1.5f, -58f, -4f), Route("f05_poitrine", -27.5f, 0f, 0f, -6f),
                Route("f06_dedans", -20f, 0f, 0f, -12f), Devant("f07_rouage", _r.rouage.c, _r.rouage.n, 1.7f), Route("f08_sortie_poitrine", -7f, 0f, 0f, 0f), Route("f09_place", 3f, 0f, 14f, -5f), Route("f10_retour_colosse", 20f, 0f, 180f, -7f),
                Devant("f11_avis", _r.avis.c, _r.avis.n, 2.6f), Route("f12_ruelle", 30f, 0f, 0f, 0f), Devant("f13_pierre", _r.pierre.c, Vector3.right, 1.3f), Vers("f14_marelle", -0.9f, 39f, _r.marelle.c), Devant("f15_talus", _r.four.c, _r.four.n, 1f),
                Route("f16_ruelle_milieu", 52f, 0f, 0f, 2f), Devant("f17_macons", _r.macons.p, _r.macons.n, 1f), Devant("f18_seuil", _r.nerissa.p, _r.nerissa.n, 1.4f), Vers("f19_attable", _r.nerissa.p.x + 0.9f, _r.nerissa.p.z - 0.4f, _r.nerissa.attable + Vector3.up * 0.9f),
                Devant("f20_guetteur", _r.guetteur.p, Vector3.left, 1f), Devant("f21_petit", l.porte, l.n, 1.9f), Route("f22_sortie", 86f, 0f, 0f, -2f), Route("f23_retour", 60f, 0f, 180f, 0f),
                Rongeur("f24_roue", -20f, new Vector3(4.07f, 0.6f, -15.9f)), Rongeur("f25_cotes", -25f, new Vector3(-5.1f, 0.6f, -25.8f)), Rongeur("f26_barillet", -27f, new Vector3(5f, 7f, -18f)), Rongeur("f27_bras", 12f, new Vector3(-11.2f, 8f, 7.9f)),
                Rongeur("f28_engrenage", -14f, new Vector3(6.9f, 0.6f, -8.4f))
            };
        }
    }
}
