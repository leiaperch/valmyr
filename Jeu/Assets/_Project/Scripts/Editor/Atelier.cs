using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace Valmyr.Edition
{
    /// <summary>Fonctions communes aux constructeurs de lieux : décor, lumière, textes cachés, morts, interface et livraison.</summary>
    static class Atelier
    {
        public const string Art = "Assets/_Project/Art/", Produits = "Assets/_Project/Art/Produits/";
        public const string SceneAuberge = "Assets/_Project/Scenes/Auberge.unity", SceneOssarium = "Assets/_Project/Scenes/Ossarium.unity", SceneLevant = "Assets/_Project/Scenes/Levant.unity", ScenePic = "Assets/_Project/Scenes/Pic.unity", SceneAbbaye = "Assets/_Project/Scenes/Abbaye.unity", SceneBrume = "Assets/_Project/Scenes/Brume.unity", ScenePaludes = "Assets/_Project/Scenes/Paludes.unity", SceneFaubourgs = "Assets/_Project/Scenes/Faubourgs.unity", SceneCimetiere = "Assets/_Project/Scenes/Cimetiere.unity", SceneSuies = "Assets/_Project/Scenes/Suies.unity", SceneMechanarium = "Assets/_Project/Scenes/Mechanarium.unity";

        static readonly string[] SansOmbre = { "Terrain", "Herbe", "Clous", "Meches", "Cire", "Vaisselle", "Ville", "Pages", "Papier", "Denier", "Cendre", "Paille", "Vasque_eau", "Dieu", "Cheveux", "Stele_cuivre", "Cordes", "Ardoises_cadre", "Bardeaux_tombes", "Corde_", "Tetes", "Eau", "Roseaux", "Cuve_eau", "Anguille" };

        [Serializable] public sealed class Borne { public Vector3 pied, planche, normale, haut; public int cote; public float angle; }
        [Serializable] public sealed class Lucerne { public Vector3 pied; public int cote; public float angle; }

        /// <summary>Ce qui distingue un lieu d'un autre pour les fonctions communes.</summary>
        public sealed class Lieu
        {
            public string Nom, Scene, Suivant = "";
            [Tooltip("Pas du joueur sur la couche Dalle, pas des morts")] public string Pas = "pas_dalle", Traine = "traine";
            [Tooltip("Place dans la route, de 0 à 10 : fixe l'avancée des mains vers le spectre")] public int Rang;
            public string[] Solides;
            public Vector3[] Axe;
            public float DebutAxe, Depart, Sortie, Elevation, Azimut, Foyer, EcartDepart;
            public Vector2 PorteeFoyer;
            [Tooltip("Hauteur d'où l'on cherche le sol du départ, sous un éventuel plafond")] public float Plafond = 60f;
            [Tooltip("Sortie hors de l'axe : un point du chemin, puis le seuil à franchir")] public Vector3[] Issue;
        }

        static Lieu _lieu;
        static int _numero;

        public static Transform Decor { get; private set; }
        public static Transform Indices { get; private set; }
        static readonly Dictionary<string, (Transform feuille, float ciel)> Billets = new Dictionary<string, (Transform, float)>();
        public static List<Trouvaille> Trouvailles { get; } = new List<Trouvaille>();
        static readonly List<Essais.Chemin> Chemins = new List<Essais.Chemin>();

        /// <summary>Ouvre une scène vide pour ce lieu.</summary>
        public static UnityEngine.SceneManagement.Scene Ouvrir(Lieu lieu)
        {
            _lieu = lieu;
            _numero = 0;
            _orage = null;
            Trouvailles.Clear();
            Billets.Clear();
            Chemins.Clear();
            Directory.CreateDirectory(Produits);
            NommerCouches();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            Decor = new GameObject("Décor").transform;
            Indices = new GameObject("Textes").transform;
            return scene;
        }

        public static void Fermer(UnityEngine.SceneManagement.Scene scene, FileDesMorts file)
        {
            foreach (Trouvaille t in Indices.GetComponentsInChildren<Trouvaille>()) if (Billets.TryGetValue(t.Id, out var b)) t.Joindre(b.feuille, b.ciel);
            foreach (MeshFilter f in UnityEngine.Object.FindObjectsByType<MeshFilter>(FindObjectsInactive.Include, FindObjectsSortMode.None)) if (f.sharedMesh == null || !AssetDatabase.Contains(f.sharedMesh)) throw new InvalidOperationException("Maillage perdu : " + f.name + " sous " + f.transform.root.name);
            EditorSceneManager.SaveScene(scene, _lieu.Scene);
            AssetDatabase.SaveAssets();
            Debug.Log("[Valmyr] " + _lieu.Nom + " : " + Trouvailles.Count + " textes, " + file.Morts.Length + " morts, " + Decor.GetComponentsInChildren<MeshFilter>().Sum(m => m.sharedMesh.triangles.Length / 3) + " triangles de décor");
        }

        public static void ConstruireEtLivrer()
        {
            Auberge.Construire();
            Pic.Construire();
            Abbaye.Construire();
            Brume.Construire();
            Paludes.Construire();
            Faubourgs.Construire();
            Cimetiere.Construire();
            Suies.Construire();
            Mechanarium.Construire();
            Ossarium.Construire();
            Levant.Construire();
            Livrer();
        }

        public static void Livrer()
        {
            string[] scenes = { SceneAuberge, ScenePic, SceneAbbaye, SceneBrume, ScenePaludes, SceneFaubourgs, SceneCimetiere, SceneSuies, SceneMechanarium, SceneOssarium, SceneLevant };
            EditorBuildSettings.scenes = scenes.Select(s => new EditorBuildSettingsScene(s, true)).ToArray();
            string sortie = Path.GetFullPath(Path.Combine(Application.dataPath, "../../Application/Valmyr.exe"));
            Directory.CreateDirectory(Path.GetDirectoryName(sortie));
            BuildReport rapport = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = scenes, locationPathName = sortie, target = BuildTarget.StandaloneWindows64 });
            Debug.Log("[Valmyr] Application : " + rapport.summary.result + ", " + rapport.summary.totalErrors + " erreurs, " + rapport.summary.totalSize / 1048576 + " Mo");
            if (rapport.summary.result != BuildResult.Succeeded) throw new InvalidOperationException("Application non construite");
        }

        static void NommerCouches()
        {
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/TagManager.asset")[0]);
            SerializedProperty couches = so.FindProperty("layers");
            foreach ((int i, string nom) in new[] { (Couches.Dalle, "Dalle"), (Couches.Indice, "Indice"), (Couches.Mort, "Mort"), (Couches.Joueur, "Joueur") }) couches.GetArrayElementAtIndex(i).stringValue = nom;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        public static Transform Poser(string fichier, Transform parent, float ciel = -1f)
        {
            var modele = AssetDatabase.LoadAssetAtPath<GameObject>(Art + "Decor/" + fichier + ".vmsh");
            GameObject o = UnityEngine.Object.Instantiate(modele, parent);
            o.name = fichier;
            foreach (MeshRenderer r in o.GetComponentsInChildren<MeshRenderer>()) Habiller(r, ciel);
            return o.transform;
        }

        public static void Habiller(MeshRenderer r, float ciel)
        {
            string[] nom = r.name.Split('|');
            r.sharedMaterial = Matieres.Trouver(nom[1]);
            r.shadowCastingMode = SansOmbre.Any(nom[0].StartsWith) ? ShadowCastingMode.Off : ShadowCastingMode.On;
            r.lightProbeUsage = LightProbeUsage.Off;
            r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            if (nom[0] == "Sol" || nom[0].StartsWith("Plancher")) r.gameObject.layer = Couches.Dalle;
            if (_lieu.Solides.Any(nom[0].StartsWith)) r.gameObject.AddComponent<MeshCollider>();
            if (ciel >= 0f) r.GetComponent<MeshFilter>().sharedMesh = Ombrer(r.GetComponent<MeshFilter>().sharedMesh, ciel, r.transform.root.name);
        }

        /// <summary>Copie d'un maillage avec une part de ciel visible imposée, pour un objet posé après la cuisson.</summary>
        static readonly Dictionary<string, Mesh> Ombres = new Dictionary<string, Mesh>();

        public static Mesh Ombrer(Mesh source, float ciel, string prefixe)
        {
            string nom = source.name.Replace("|", " ") + " ciel " + Mathf.RoundToInt(ciel * 100f);
            if (Ombres.TryGetValue(nom, out Mesh fait) && fait != null) return fait;
            Mesh m = UnityEngine.Object.Instantiate(source);
            m.SetColors(Enumerable.Repeat(new Color(ciel, 0.5f, 0f, 1f), m.vertexCount).ToArray());
            return Ombres[nom] = Garder(m, nom);
        }

        public static Mesh Garder(Mesh m, string nom)
        {
            string chemin = Produits + nom + ".asset";
            AssetDatabase.DeleteAsset(chemin);
            AssetDatabase.CreateAsset(m, chemin);
            return m;
        }

        public static void Mur(Transform parent, Vector3 p, Vector3 taille)
        {
            var o = new GameObject("Limite") { layer = 2 };
            o.transform.SetParent(parent);
            o.transform.position = p;
            o.AddComponent<BoxCollider>().size = taille;
        }

        /// <summary>Paroi invisible entre deux points du sol.</summary>
        public static void Cloison(Transform parent, Vector3 a, Vector3 b, float bas, float haut)
        {
            Vector3 d = Vector3.ProjectOnPlane(b - a, Vector3.up);
            if (d.magnitude < 0.05f) return;
            float sol = Mathf.Min(a.y, b.y) - bas, sommet = Mathf.Max(a.y, b.y) + haut;
            var o = new GameObject("Cloison") { layer = 2 };
            o.transform.SetParent(parent);
            o.transform.SetPositionAndRotation(new Vector3((a.x + b.x) * 0.5f, (sol + sommet) * 0.5f, (a.z + b.z) * 0.5f), Quaternion.LookRotation(d));
            o.AddComponent<BoxCollider>().size = new Vector3(0.2f, sommet - sol, d.magnitude + 0.2f);
        }

        public static Vector3 Axe(float z)
        {
            float u = Mathf.Clamp(z - _lieu.DebutAxe, 0f, _lieu.Axe.Length - 1.001f);
            return Vector3.Lerp(_lieu.Axe[(int)u], _lieu.Axe[(int)u + 1], u - (int)u);
        }

        public static float Hauteur(float x, float z, float depuis = 60f)
        {
            return Physics.Raycast(new Vector3(x, depuis, z), Vector3.down, out RaycastHit choc, 120f, 1 | 1 << Couches.Dalle) ? choc.point.y : 0f;
        }

        public static Vector3 Sol(float x, float z) => new Vector3(x, Hauteur(x, z, 1.9f), z);

        public static void Lucernes(Lucerne[] lucernes)
        {
            Material laiton = Matieres.Accessoire("RoadLamp", 0.75f, 0.68f, 0.6f, 0.45f);
            for (int i = 0; i < lucernes.Length; i++)
            {
                Lucerne l = lucernes[i];
                var o = new GameObject("Lucerne " + i);
                o.transform.SetParent(Decor);
                o.transform.position = l.pied;
                Renderer pres = Modele("RoadLamp", o.transform, laiton), loin = Modele("RoadLampLod1", o.transform, laiton);
                Orienter(o.transform, Axe(l.pied.z) - l.pied, pres);
                Niveaux(o, 0.28f, 0.03f, new[] { pres }, new[] { loin });
                var c = o.AddComponent<CapsuleCollider>();
                c.radius = 0.16f;
                c.height = 2.4f;
                c.center = Vector3.up * 1.2f;
            }
        }

        /// <summary>Chandelle de suif collée dans une coupelle, posée au sol, seule source de l'ambiance après la lanterne.</summary>
        public static void Chandelle(Ambiance ambiance, Vector3 pied, Color couleur, float portee)
        {
            var racine = new GameObject("Chandelle").transform;
            racine.SetParent(Decor);
            racine.position = pied;
            void Piece(string nom, params Vector2[] profil)
            {
                var o = new GameObject(nom, typeof(MeshFilter), typeof(MeshRenderer));
                o.transform.SetParent(racine, false);
                o.GetComponent<MeshFilter>().sharedMesh = Garder(Tourner(profil, 28), "Chandelle " + nom.Split('|')[0] + " " + _lieu.Nom);
                Habiller(o.GetComponent<MeshRenderer>(), 0.4f);
            }
            Piece("Coupelle|fer", new Vector2(0f, 0.004f), new Vector2(0.05f, 0.004f), new Vector2(0.078f, 0.02f), new Vector2(0.082f, 0.021f), new Vector2(0.08f, 0.015f), new Vector2(0.052f, 0f));
            Piece("Suif|cire", new Vector2(0f, 0.121f), new Vector2(0.012f, 0.122f), new Vector2(0.019f, 0.128f), new Vector2(0.023f, 0.122f), new Vector2(0.023f, 0.07f), new Vector2(0.027f, 0.03f), new Vector2(0.036f, 0.012f), new Vector2(0.056f, 0.005f));
            var feu = GameObject.CreatePrimitive(PrimitiveType.Quad);
            UnityEngine.Object.DestroyImmediate(feu.GetComponent<Collider>());
            feu.name = "Flamme";
            feu.transform.SetParent(racine, false);
            feu.transform.localPosition = Vector3.up * 0.15f;
            var rendu = feu.GetComponent<MeshRenderer>();
            rendu.sharedMaterial = Matieres.Trouver("flamme");
            rendu.shadowCastingMode = ShadowCastingMode.Off;
            (ambiance.Veille, ambiance.Veilleuse, ambiance.PorteeVeilleuse) = (pied + Vector3.up * 0.2f, couleur, portee);
        }

        /// <summary>Tabouret à trois pieds écartés ; rend le dessus de l'assise.</summary>
        public static Vector3 Tabouret(Vector3 pied, float hauteur)
        {
            var racine = new GameObject("Tabouret").transform;
            racine.SetParent(Decor);
            racine.position = pied;
            void Piece(string nom, Vector3 p, Quaternion q, params Vector2[] profil)
            {
                var o = new GameObject(nom, typeof(MeshFilter), typeof(MeshRenderer));
                o.transform.SetParent(racine, false);
                o.transform.SetLocalPositionAndRotation(p, q);
                o.GetComponent<MeshFilter>().sharedMesh = Garder(Tourner(profil, 24), "Tabouret " + nom.Split('|')[0] + " " + _lieu.Nom);
                Habiller(o.GetComponent<MeshRenderer>(), 0.4f);
            }
            Piece("Assise|bois", Vector3.up * (hauteur - 0.045f), Quaternion.Euler(0f, 40f, 0f), new Vector2(0f, 0.043f), new Vector2(0.09f, 0.041f), new Vector2(0.142f, 0.045f), new Vector2(0.152f, 0.036f), new Vector2(0.15f, 0.01f), new Vector2(0.138f, 0f), new Vector2(0f, 0f));
            for (int i = 0; i < 3; i++)
            {
                Quaternion tour = Quaternion.Euler(0f, 25f + i * 120f, 0f);
                Piece("Pied" + i + "|bois", tour * new Vector3(0.155f, 0f, 0f), tour * Quaternion.Euler(0f, 0f, 11f), new Vector2(0f, hauteur - 0.03f), new Vector2(0.019f, hauteur - 0.03f), new Vector2(0.022f, hauteur * 0.45f), new Vector2(0.015f, 0f), new Vector2(0f, 0f));
            }
            return pied + Vector3.up * hauteur;
        }

        /// <summary>Surface de révolution autour de la verticale, à bord irrégulier ; profil de haut en bas, x rayon, y hauteur.</summary>
        static Mesh Tourner(Vector2[] profil, int cotes)
        {
            int m = profil.Length;
            var p = new Vector3[(cotes + 1) * m];
            var uv = new Vector2[p.Length];
            var t = new List<int>();
            for (int i = 0; i <= cotes; i++)
            for (int j = 0; j < m; j++)
            {
                float a = i % cotes * Mathf.PI * 2f / cotes, r = profil[j].x * (1f + 0.07f * Mathf.Sin(a * 3f + j) + 0.04f * Mathf.Sin(a * 7f + j * 2f));
                p[i * m + j] = new Vector3(Mathf.Cos(a) * r, profil[j].y, Mathf.Sin(a) * r);
                uv[i * m + j] = new Vector2(i * 0.2f / cotes, j * 0.02f);
                if (i == cotes || j == m - 1) continue;
                int k = i * m + j;
                t.AddRange(new[] { k, k + m, k + 1, k + 1, k + m, k + m + 1 });
            }
            var mesh = new Mesh { vertices = p, uv = uv, triangles = t.ToArray() };
            mesh.RecalculateNormals();
            mesh.RecalculateTangents();
            mesh.RecalculateBounds();
            return mesh;
        }

        /// <summary>Lanterne pendue à l'entrait, au-dessus de la grande table, et carte de ses ombres.</summary>
        public static void Lanterne(Ambiance ambiance, Vector3 pied, bool pendue = true)
        {
            const float porte = 16f, haut = 0.59f, hauteurFlamme = 0.24f;
            const int ombre = 30;
            var racine = new GameObject("Lanterne").transform;
            racine.SetParent(Decor);
            racine.position = pied;
            Vector3 flamme = pied + Vector3.up * hauteurFlamme;

            var obstacles = new GameObject("Obstacles").transform;
            foreach (MeshRenderer r in Decor.GetComponentsInChildren<MeshRenderer>())
            {
                bool peau = r.name.StartsWith("Dieu") && r.enabled && r.shadowCastingMode == ShadowCastingMode.Off;
                if ((r.shadowCastingMode != ShadowCastingMode.On && !peau) || r.bounds.SqrDistance(flamme) > porte * porte) continue;
                var o = new GameObject(r.name) { layer = ombre };
                o.transform.SetParent(obstacles);
                o.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
                o.transform.localScale = r.transform.lossyScale;
                o.AddComponent<MeshCollider>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh;
            }
            Physics.SyncTransforms();
            if (!Physics.Raycast(flamme, Vector3.up, out RaycastHit poutre, 9f, 1 << ombre) && pendue) throw new InvalidOperationException("Aucune poutre au-dessus de la lanterne");
            string support = pendue ? poutre.collider.name : "posée";
            ambiance.Allumer(flamme, CarteOmbre(flamme, porte, 1 << ombre));
            UnityEngine.Object.DestroyImmediate(obstacles.gameObject);

            Renderer corps = Modele("EchoLantern", racine, Matieres.Accessoire("RoadLamp", 0.75f, 0.68f, 0.6f, 0.45f));
            corps.shadowCastingMode = ShadowCastingMode.Off;
            if (pendue)
            {
            var chaine = new GameObject("Chaîne", typeof(MeshFilter), typeof(MeshRenderer));
            chaine.transform.SetParent(racine, false);
            chaine.transform.localPosition = Vector3.up * (haut - 0.05f);
            chaine.GetComponent<MeshFilter>().sharedMesh = Garder(Maillons(poutre.point.y + 0.03f - pied.y - haut + 0.05f), "Chaine de la lanterne " + _lieu.Nom);
            chaine.GetComponent<MeshRenderer>().sharedMaterial = Matieres.Trouver("fer");
            }
            var feu = GameObject.CreatePrimitive(PrimitiveType.Quad);
            UnityEngine.Object.DestroyImmediate(feu.GetComponent<Collider>());
            feu.name = "Flamme";
            feu.transform.SetParent(racine, false);
            feu.transform.localPosition = Vector3.up * hauteurFlamme;
            var rendu = feu.GetComponent<MeshRenderer>();
            rendu.sharedMaterial = Matieres.Trouver("flamme");
            rendu.shadowCastingMode = ShadowCastingMode.Off;
            Debug.Log("[Valmyr] Lanterne : flamme " + flamme.ToString("F2") + ", poutre à " + poutre.point.y.ToString("F2") + " m (" + support + ")");
        }

        /// <summary>Distance au premier obstacle dans chaque direction, en projection octaédrique centrée vers le bas (voir Octaedre dans Valmyr.hlsl).</summary>
        public static Texture2D CarteOmbre(Vector3 source, float porte, int couche)
        {
            const int n = 512;
            var tirs = new Unity.Collections.NativeArray<RaycastCommand>(n * n, Unity.Collections.Allocator.TempJob);
            var chocs = new Unity.Collections.NativeArray<RaycastHit>(n * n, Unity.Collections.Allocator.TempJob);
            var regle = new QueryParameters(couche, false, QueryTriggerInteraction.Ignore, true);
            for (int i = 0; i < n * n; i++)
            {
                float x = (i % n + 0.5f) / n * 2f - 1f, z = (i / n + 0.5f) / n * 2f - 1f, y = Mathf.Abs(x) + Mathf.Abs(z) - 1f;
                if (y > 0f) (x, z) = ((1f - Mathf.Abs(z)) * (x >= 0f ? 1f : -1f), (1f - Mathf.Abs(x)) * (z >= 0f ? 1f : -1f));
                tirs[i] = new RaycastCommand(source, new Vector3(x, y, z).normalized, regle, porte + 1f);
            }
            RaycastCommand.ScheduleBatch(tirs, chocs, 1024).Complete();
            var t = new Texture2D(n, n, TextureFormat.RHalf, false, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            t.SetPixels(chocs.Select(c => new Color(c.colliderInstanceID != 0 ? c.distance : 60f, 0f, 0f)).ToArray());
            t.Apply(false);
            tirs.Dispose();
            chocs.Dispose();
            string chemin = Produits + "Ombre de la lanterne " + _lieu.Nom + ".asset";
            AssetDatabase.DeleteAsset(chemin);
            AssetDatabase.CreateAsset(t, chemin);
            return t;
        }

        /// <summary>Chaîne droite : maillons oblongs balayés d'une section ronde, un sur deux tourné d'un quart de tour.</summary>
        public static Mesh Maillons(float longueur)
        {
            const float pas = 0.041f, demiDroit = 0.014f, rayon = 0.0115f, fil = 0.0036f;
            const int tour = 16, section = 6;
            int nombre = Mathf.CeilToInt(longueur / pas);
            var p = new List<Vector3>();
            var n = new List<Vector3>();
            var uv = new List<Vector2>();
            var f = new List<int>();
            for (int k = 0; k < nombre; k++)
            {
                Quaternion q = Quaternion.Euler(0f, k * 90f + 7f * Mathf.Sin(k * 2.3f), 0f);
                int depart = p.Count;
                for (int i = 0; i <= tour; i++)
                {
                    float a = i * Mathf.PI * 2f / tour;
                    var dehors = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f);
                    Vector3 c = dehors * rayon + Vector3.up * (Mathf.Abs(dehors.y) < 0.01f ? 0f : Mathf.Sign(dehors.y) * demiDroit);
                    for (int j = 0; j <= section; j++)
                    {
                        float b = j * Mathf.PI * 2f / section;
                        Vector3 m = dehors * Mathf.Cos(b) + Vector3.forward * Mathf.Sin(b);
                        p.Add(q * (c + m * fil) + Vector3.up * (k + 0.5f) * pas);
                        n.Add(q * m);
                        uv.Add(new Vector2(i / (float)tour, j / (float)section) * 0.1f);
                    }
                }
                for (int i = 0; i < tour; i++)
                    for (int j = 0; j < section; j++)
                    {
                        int a = depart + i * (section + 1) + j, b = a + section + 1;
                        f.AddRange(new[] { a, b, a + 1, a + 1, b, b + 1 });
                    }
            }
            var mesh = new Mesh();
            mesh.SetVertices(p);
            mesh.SetNormals(n);
            mesh.SetUVs(0, uv);
            mesh.SetColors(Enumerable.Repeat(new Color(0.06f, 0.5f, 0f, 1f), p.Count).ToArray());
            mesh.SetTriangles(f, 0);
            mesh.RecalculateBounds();
            return mesh;
        }

        public static Renderer Modele(string nom, Transform parent, Material matiere)
        {
            var o = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Art + "Modeles/" + nom + ".fbx"), parent);
            o.name = nom;
            Renderer r = o.GetComponentInChildren<Renderer>();
            r.sharedMaterials = Enumerable.Repeat(matiere, r.sharedMaterials.Length).ToArray();
            return r;
        }

        /// <summary>Tourne un lampadaire pour que sa lanterne, déportée du pied, penche vers la route.</summary>
        public static void Orienter(Transform t, Vector3 vers, Renderer r)
        {
            Vector3 porte = r.bounds.center - t.position;
            float ecart = Vector3.SignedAngle(Vector3.ProjectOnPlane(porte, Vector3.up), Vector3.ProjectOnPlane(vers, Vector3.up), Vector3.up);
            t.rotation = Quaternion.Euler(0f, ecart, 0f) * t.rotation;
        }

        /// <summary>Retire le LODGroup que l'import ajoute seul aux maillages nommés _LOD0, _LOD1.</summary>
        public static void SansNiveaux(GameObject o)
        {
            foreach (LODGroup g in o.GetComponentsInChildren<LODGroup>()) UnityEngine.Object.DestroyImmediate(g);
        }

        public static void Niveaux(GameObject o, float premier, float dernier, Renderer[] pres, Renderer[] loin)
        {
            var g = o.AddComponent<LODGroup>();
            g.SetLODs(new[] { new LOD(premier, pres), new LOD(dernier, loin) });
            g.RecalculateBounds();
        }

        public static Light Feu(Material ciel, Color couleur, float intensite)
        {
            var o = new GameObject("Incendie");
            o.transform.rotation = Quaternion.LookRotation(-VersFeu());
            var l = o.AddComponent<Light>();
            l.type = LightType.Directional;
            l.color = couleur;
            l.intensity = intensite;
            l.shadows = LightShadows.Soft;
            l.shadowStrength = 1f;
            RenderSettings.sun = l;
            RenderSettings.skybox = ciel;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = Color.black;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.fog = false;
            return l;
        }

        public static Vector3 VersFeu()
        {
            float e = _lieu.Elevation * Mathf.Deg2Rad, a = _lieu.Azimut * Mathf.Deg2Rad;
            return new Vector3(Mathf.Sin(a) * Mathf.Cos(e), Mathf.Sin(e), Mathf.Cos(a) * Mathf.Cos(e));
        }

        /// <summary>Mains du père : à demi-échelle et deux fois plus près, pour ne jamais entrer dans un mur.</summary>
        static Mains Mains(Transform yeux)
        {
            const float Echelle = 0.55f, LargeurBillet = 0.15f;
            Transform lecture = Poser("mains_lecture", yeux), sol = Poser("mains_reveil", yeux);
            foreach (Transform t in new[] { lecture, sol }) foreach (MeshRenderer r in t.GetComponentsInChildren<MeshRenderer>()) r.shadowCastingMode = ShadowCastingMode.Off;
            lecture.localScale = Vector3.one * Echelle;
            lecture.localPosition = new Vector3(-0.078f, -0.012f, 0.03f);
            var m = yeux.gameObject.AddComponent<Mains>();
            const float Etape = 0.105f;
            m.Preparer(lecture, sol, new Vector3(0.00000f, 0.00000f, 0.36000f), Quaternion.LookRotation(new Vector3(0.00000f, 0.88295f, 0.46947f), new Vector3(0.00000f, 0.46947f, -0.88295f)), 0.2050f / LargeurBillet, new Vector2(_lieu.Rang, _lieu.Rang + 1f) * Etape);
            return m;
        }

        public static Joueur CreerJoueur(out Camera camera)
        {
            var o = new GameObject("Joueur") { layer = Couches.Joueur };
            var c = o.AddComponent<CharacterController>();
            c.radius = 0.28f;
            c.height = 1.76f;
            c.center = new Vector3(0f, 0.92f, 0f);
            c.stepOffset = 0.34f;
            c.slopeLimit = 48f;
            c.skinWidth = 0.03f;
            var y = new GameObject("Yeux") { tag = "MainCamera" };
            y.transform.SetParent(o.transform, false);
            y.transform.localPosition = Vector3.up * 1.62f;
            camera = y.AddComponent<Camera>();
            camera.nearClipPlane = 0.03f;
            camera.farClipPlane = 1500f;
            camera.fieldOfView = 60f;
            y.AddComponent<AudioListener>();
            UniversalAdditionalCameraData d = camera.GetUniversalAdditionalCameraData();
            d.renderPostProcessing = true;
            d.antialiasing = AntialiasingMode.FastApproximateAntialiasing;
            var j = o.AddComponent<Joueur>();
            Champ(j, "_yeux", camera);
            Champ(j, "_mains", Mains(camera.transform));
            o.transform.position = Axe(_lieu.Depart) + Vector3.up * 0.1f;
            return j;
        }

        public static void Champ(UnityEngine.Object cible, string nom, UnityEngine.Object valeur)
        {
            var so = new SerializedObject(cible);
            so.FindProperty(nom).objectReferenceValue = valeur;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        public static AudioClip Son(string nom) => AssetDatabase.LoadAssetAtPath<AudioClip>("Assets/_Project/Audio/" + nom + ".wav");

        /// <summary>Feuille d'encre posée sur le décor : chaque sommet est projeté sur la surface derrière lui.</summary>
        public static GameObject Encrer(string id, Vector3 centre, Vector3 normale, Vector3 haut, float largeur, float hauteur, float force, int pas = 24)
        {
            Vector3 droite = Vector3.Cross(haut, -normale).normalized;
            return Feuille(id, centre, droite, haut, largeur, hauteur, force, pas, (p, u, v) =>
                Physics.Raycast(p + normale * 0.5f, -normale, out RaycastHit choc, 0.9f, 1) ? choc.point + normale * 0.006f : p);
        }

        public static GameObject Feuille(string id, Vector3 centre, Vector3 droite, Vector3 haut, float largeur, float hauteur, float force, int pas, Func<Vector3, float, float, Vector3> placer)
        {
            var sommets = new List<Vector3>();
            var uv = new List<Vector2>();
            var tri = new List<int>();
            for (int j = 0; j <= pas; j++)
                for (int i = 0; i <= pas; i++)
                {
                    float u = i / (float)pas, v = j / (float)pas;
                    sommets.Add(placer(centre + droite * ((u - 0.5f) * largeur) + haut * ((v - 0.5f) * hauteur), u, v) - centre);
                    uv.Add(new Vector2(u, v));
                    if (i == pas || j == pas) continue;
                    int a = j * (pas + 1) + i, b = a + pas + 1;
                    tri.AddRange(new[] { a, b, a + 1, a + 1, b, b + 1 });
                }
            var m = new Mesh { name = id };
            m.SetVertices(sommets);
            m.SetUVs(0, uv);
            m.SetTriangles(tri, 0);
            m.RecalculateBounds();
            Garder(m, "encre " + id + " " + _numero++);
            var o = new GameObject("Encre " + id, typeof(MeshFilter), typeof(MeshRenderer));
            o.transform.SetParent(Indices);
            o.transform.position = centre;
            o.GetComponent<MeshFilter>().sharedMesh = m;
            var r = o.GetComponent<MeshRenderer>();
            r.sharedMaterial = Matieres.Ecriture(id, force);
            r.shadowCastingMode = ShadowCastingMode.Off;
            return o;
        }

        public static Trouvaille Indice(string id, Vector3 centre, Vector3 vers, Vector3 taille, Quaternion rotation, string son = null)
        {
            var o = new GameObject("Texte " + id) { layer = Couches.Indice };
            o.transform.SetParent(Indices);
            o.transform.SetPositionAndRotation(centre, rotation);
            o.AddComponent<BoxCollider>().size = taille;
            var p = new GameObject("Point").transform;
            p.SetParent(o.transform);
            p.SetPositionAndRotation(centre, Quaternion.LookRotation(Vector3.ProjectOnPlane(vers, Vector3.up)));
            var t = o.AddComponent<Trouvaille>();
            t.Preparer(id, p, son != null ? Son(son) : null);
            return t;
        }

        /// <summary>Pose un des corps d'un fichier, tête baissée, avec sa seconde pose pour <see cref="Parler"/> ; ou tête levée seulement.</summary>
        public static Transform Figurer(string fichier, string pose, Vector3 p, Quaternion q, float ciel, bool levee = false)
        {
            Transform t = Poser(fichier, Decor);
            string voulue = levee ? PoseLevee + pose : pose;
            foreach (MeshRenderer r in t.GetComponentsInChildren<MeshRenderer>())
            {
                if (!levee && r.name.StartsWith(PoseLevee + pose)) continue;
                if (!r.name.StartsWith(voulue)) { UnityEngine.Object.DestroyImmediate(r.gameObject); continue; }
                r.GetComponent<MeshFilter>().sharedMesh = Ombrer(r.GetComponent<MeshFilter>().sharedMesh, ciel, "");
            }
            t.name = pose;
            t.SetPositionAndRotation(p, q);
            return t;
        }

        /// <summary>Tabouret et chandelle devant un corps assis, à sa gauche (1) ou à sa droite (-1), pour que son visage se lise.</summary>
        public static void Veiller(Ambiance a, Vector3 place, Vector3 regard, float cote)
        {
            regard = regard.normalized;
            Vector3 pied = place + regard * 0.62f + Vector3.Cross(regard, Vector3.up) * 0.47f * cote;
            pied.y = Hauteur(pied.x, pied.z, place.y + 0.6f);
            Chandelle(a, Tabouret(pied, 0.41f), Suif, 0.8f);
        }

        /// <summary>Lumière d'une chandelle de suif, pour <see cref="Chandelle"/>.</summary>
        public static readonly Color Suif = new Color(3f, 1.62f, 0.74f);

        /// <summary>Corps assis tourné vers cette direction ; les corps regardent vers -Z dans leur repère.</summary>
        public static Quaternion Tourne(Vector3 regard) => Quaternion.LookRotation(-regard);

        /// <summary>Place d'où l'on voit les yeux des corps assis, dans leur repère.</summary>
        public static readonly Vector3 VisageAssis = new Vector3(0f, 1.14f, -0.26f);

        /// <summary>Fait d'un corps assis (pose « Assis3 ») un mort à qui l'on parle : il relève la tête, et on l'aborde depuis cette place.</summary>
        public static Interlocuteur Parler(Transform corps, string id, Joueur joueur, Vector3 abord, Vector3 face)
        {
            const float releve = 30f;
            var nuque = new Vector3(0f, 0.95f, -0.2f);
            corps.SetParent(Indices);
            MeshRenderer[] tous = corps.GetComponentsInChildren<MeshRenderer>();
            Dictionary<string, Mesh> levees = tous.Where(r => r.name.StartsWith(PoseLevee)).ToDictionary(r => r.name.Substring(PoseLevee.Length), r => r.GetComponent<MeshFilter>().sharedMesh);
            foreach (MeshRenderer r in tous.Where(r => r.name.StartsWith(PoseLevee))) UnityEngine.Object.DestroyImmediate(r.gameObject);
            SkinnedMeshRenderer[] peaux = corps.GetComponentsInChildren<MeshRenderer>().Select(r =>
            {
                GameObject o = r.gameObject;
                Mesh baissee = o.GetComponent<MeshFilter>().sharedMesh;
                Mesh m = levees.TryGetValue(r.name, out Mesh levee) ? Former(baissee, levee, id + " " + r.name) : Relever(baissee, nuque, releve, id);
                Material matiere = r.sharedMaterial;
                UnityEngine.Object.DestroyImmediate(r);
                UnityEngine.Object.DestroyImmediate(o.GetComponent<MeshFilter>());
                var p = o.AddComponent<SkinnedMeshRenderer>();
                (p.sharedMesh, p.sharedMaterial, p.lightProbeUsage, p.reflectionProbeUsage) = (m, matiere, LightProbeUsage.Off, ReflectionProbeUsage.Off);
                Bounds b = m.bounds;
                b.Expand(0.3f);
                p.localBounds = b;
                return p;
            }).ToArray();
            var volume = new GameObject("Parole " + id) { layer = Couches.Indice };
            volume.transform.SetParent(corps, false);
            var c = volume.AddComponent<BoxCollider>();
            (c.center, c.size) = (new Vector3(0f, 0.7f, -0.15f), new Vector3(0.8f, 1.2f, 0.75f));
            var visage = new GameObject("Visage").transform;
            visage.SetParent(corps, false);
            visage.localPosition = face;
            abord.y = Hauteur(abord.x, abord.z, corps.position.y + 1.2f);
            var mort = volume.AddComponent<Interlocuteur>();
            mort.Preparer(id, visage, joueur.transform, peaux, abord);
            return mort;
        }

        /// <summary>Préfixe des objets qui portent la seconde pose, tête levée, sur les mêmes sommets que la première.</summary>
        public const string PoseLevee = "Levee";

        /// <summary>Copie du maillage dont la forme « Tete » mène exactement à la seconde pose.</summary>
        static Mesh Former(Mesh baissee, Mesh levee, string nom)
        {
            Vector2[] a = baissee.uv, b = levee.uv;
            if (a.Length != b.Length || Enumerable.Range(0, a.Length).Any(i => a[i] != b[i]) || !baissee.triangles.SequenceEqual(levee.triangles)) throw new InvalidOperationException("Poses de sommets différents : " + nom);
            Mesh m = UnityEngine.Object.Instantiate(baissee);
            Vector3[] p = m.vertices, n = m.normals;
            m.AddBlendShapeFrame("Tete", 100f, levee.vertices.Select((v, i) => v - p[i]).ToArray(), levee.normals.Select((v, i) => v - n[i]).ToArray(), null);
            return Garder(m, nom.Replace("|", " "));
        }

        /// <summary>Copie du maillage avec une forme « tête relevée » : tout ce qui est devant et au-dessus de la nuque tourne autour d'elle.</summary>
        static Mesh Relever(Mesh source, Vector3 nuque, float angle, string id)
        {
            Mesh m = UnityEngine.Object.Instantiate(source);
            Vector3[] p = m.vertices, n = m.normals, dp = new Vector3[p.Length], dn = new Vector3[p.Length];
            for (int i = 0; i < p.Length; i++)
            {
                float k = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.02f, -0.2f, p[i].z)) * Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.84f, 0.97f, p[i].y));
                Quaternion q = Quaternion.AngleAxis(angle * k, Vector3.right);
                (dp[i], dn[i]) = (nuque + q * (p[i] - nuque) - p[i], q * n[i] - n[i]);
            }
            m.AddBlendShapeFrame("Tete", 100f, dp, dn, null);
            return Garder(m, id + " " + source.name.Replace("|", " "));
        }

        /// <summary>Ajoute un texte et le parcours à pied qui y mène ; la place de lecture est déduite du texte.</summary>
        public static void Essayer(Trouvaille t, params Vector3[] chemin)
        {
            Vector3 p = t.Point.position, devant = p + t.Point.forward * 1.25f;
            Finir(t, chemin, new Vector3(devant.x, Hauteur(devant.x, devant.z, p.y + 0.3f), devant.z));
        }

        public static void Finir(Trouvaille t, Vector3[] chemin, Vector3 place)
        {
            Trouvailles.Add(t);
            Chemins.Add(new Essais.Chemin { points = chemin.Append(place).ToArray() });
        }

        public static Transform Objet(string fichier, string nom, Vector3 p, Quaternion r, float ciel)
        {
            Transform t = Poser(fichier, Indices, ciel);
            foreach (MeshRenderer m in t.GetComponentsInChildren<MeshRenderer>())
                if (!nom.Split(' ').Contains(m.name.Split('|')[0])) UnityEngine.Object.DestroyImmediate(m.gameObject);
            t.name = nom;
            t.SetPositionAndRotation(p, r);
            return t;
        }

        /// <summary>Papier plié de 15 × 10 cm : x le long des lignes, z vers le haut du texte.</summary>
        public static Transform Billet(string id, Vector3 p, Vector3 normale, Vector3 hautTexte, float ciel, float force = 0.9f)
        {
            Quaternion r = Quaternion.LookRotation(Vector3.ProjectOnPlane(hautTexte, normale), normale);
            Transform t = Objet("objets", "Papier", p, r, ciel);
            GameObject e = Feuille(id, p, r * Vector3.right, r * Vector3.forward, 0.15f, 0.105f, force, 10, (q, u, v) =>
                q + r * Vector3.up * (0.006f * Mathf.Cos((u - 0.5f) * 9f) * Mathf.Sin((v - 0.5f) * 5f + 1f) + 0.0052f));
            e.transform.SetParent(t);
            Billets[id] = (t, ciel);
            return t;
        }

        /// <summary>Feuille laissée en vue, tenue par un denier : le signe de la famille.</summary>
        public static Trouvaille Depot(string id, Vector3 p, Vector3 n, Vector3 versLecteur, float ciel)
        {
            Quaternion r = Quaternion.LookRotation(Vector3.ProjectOnPlane(versLecteur, n), n);
            Billet(id, p + n * 0.006f, n, -versLecteur, ciel);
            Objet("objets", "Denier", p + r * new Vector3(0.05f, 0.0135f, -0.036f), r, ciel + 0.15f);
            return Indice(id, p, versLecteur, new Vector3(0.42f, 0.2f, 0.38f), r);
        }

        /// <summary>Billet sous une dalle plate, à soulever.</summary>
        public static Trouvaille Cachette(string id, Vector3 p, Vector3 n, Vector3 versRoute, float ciel, bool denier)
        {
            Quaternion r = Quaternion.LookRotation(Vector3.ProjectOnPlane(versRoute, n), n);
            Billet(id, p + n * 0.006f, n, -versRoute, ciel);
            if (denier) Objet("objets", "Denier", p + Vector3.Cross(n, versRoute) * 0.1f + n * 0.012f, r, ciel + 0.1f);
            var charniere = new GameObject("Dalle à soulever").transform;
            charniere.SetParent(Indices);
            charniere.SetPositionAndRotation(p - versRoute * 0.16f + n * 0.01f, r);
            Transform dalle = Objet("objets", "Dalle_cachette", p + n * 0.01f, charniere.rotation, ciel + 0.2f);
            dalle.SetParent(charniere);
            Trouvaille t = Indice(id, p, versRoute, new Vector3(0.42f, 0.2f, 0.38f), r, "pierre");
            t.Cacher("Soulever la pierre", charniere, Vector3.zero, new Vector3(-104f, 0f, 0f), 1.5f);
            return t;
        }

        /// <summary>Centre de la lanterne : milieu des sommets éloignés du mât, dans la tranche qui porte la cage.</summary>
        public static Vector3 Cage(MeshFilter f)
        {
            Transform t = f.transform;
            Vector3 pied = t.root == t ? t.position : f.GetComponentInParent<LODGroup>().transform.position;
            Bounds b = default;
            bool vide = true;
            foreach (Vector3 v in f.sharedMesh.vertices)
            {
                Vector3 w = t.TransformPoint(v);
                float h = w.y - pied.y, d = Vector2.Distance(new Vector2(w.x, w.z), new Vector2(pied.x, pied.z));
                if (h < 1.62f || h > 1.88f || d < 0.2f) continue;
                if (vide) { b = new Bounds(w, Vector3.zero); vide = false; } else b.Encapsulate(w);
            }
            Debug.Log("[Valmyr] Cage de la lucerne : centre " + (b.center - pied).ToString("F3") + ", taille " + b.size.ToString("F3"));
            return b.center;
        }

        /// <summary>Range les morts en deux voies le long de leur chemin, qui est celui du joueur par défaut.</summary>
        public static FileDesMorts Morts(Joueur joueur, Vector3[] chemin = null)
        {
            chemin ??= _lieu.Axe;
            var racine = new GameObject("File des morts").transform;
            var file = racine.gameObject.AddComponent<FileDesMorts>();
            string[] lettres = { "A", "B", "C", "D", "E" }, echos = { "EchoGuerrier", "EchoMage", "EchoRodeur", "EchoMage", "EchoRodeur" };
            var controleurs = lettres.Select(Controleur).ToArray();
            var alea = new System.Random(431);
            var morts = new List<Mort>();
            var suivant = new List<int>();
            float longueur = chemin.Length - 1;
            int precedent = -1;
            for (int voie = 0; voie < 2; voie++)
            {
                int premier = morts.Count;
                float a = voie * 4.3f + 2f;
                while (a < longueur - 3f)
                {
                    int groupe = 2 + alea.Next(4);
                    for (int k = 0; k < groupe && a < longueur - 3f; k++)
                    {
                        int v = alea.Next(5);
                        if (v == precedent) v = (v + 1 + alea.Next(3)) % 5;
                        precedent = v;
                        morts.Add(CreerMort(lettres[v], echos[v], controleurs[v], racine, voie, a, (voie * 2 - 1) * (0.62f + 0.36f * (float)alea.NextDouble()), 0.95f + 0.09f * (float)alea.NextDouble()));
                        a += 1.7f + 1.5f * (float)alea.NextDouble();
                    }
                    a += 11f + 12f * (float)alea.NextDouble();
                }
                for (int i = premier; i < morts.Count; i++) suivant.Add(i + 1 < morts.Count ? i + 1 : premier);
            }
            file.Preparer(chemin, morts.ToArray(), suivant.ToArray(), joueur);
            foreach (Mort m in morts) file.Poser(m);
            return file;
        }

        static AnimatorController Controleur(string lettre)
        {
            string chemin = Produits + "Mort" + lettre + ".controller";
            AnimationClip[] clips = AssetDatabase.LoadAllAssetsAtPath(Art + "Morts/Mort" + lettre + ".fbx").OfType<AnimationClip>().Where(c => !c.name.StartsWith("__")).ToArray();
            AssetDatabase.DeleteAsset(chemin);
            var c = AnimatorController.CreateAnimatorControllerAtPath(chemin);
            foreach (string nom in new[] { "Marche", "Attente" })
            {
                AnimationClip clip = clips.FirstOrDefault(x => x.name == nom);
                if (clip == null) throw new InvalidOperationException("Animation " + nom + " absente de Mort" + lettre + " : " + string.Join(", ", clips.Select(x => x.name)));
                c.layers[0].stateMachine.AddState(nom).motion = clip;
            }
            return c;
        }

        static Mort CreerMort(string lettre, string echo, AnimatorController controleur, Transform racine, int voie, float avance, float ecart, float taille)
        {
            var o = new GameObject("Mort " + lettre) { layer = Couches.Mort };
            o.transform.SetParent(racine);
            o.transform.localScale = Vector3.one * taille;
            var corps = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Art + "Morts/Mort" + lettre + ".fbx"), o.transform);
            corps.name = "Corps";
            corps.transform.localRotation = Quaternion.Euler(0f, 180f, 0f) * corps.transform.localRotation; // le modele regarde vers -Z
            SansNiveaux(corps);
            Material[] m = { Matieres.Trouver("mort " + echo), Matieres.Trouver("etoffe mort " + lettre), Matieres.Trouver("ballot mort") };
            SkinnedMeshRenderer[] r = corps.GetComponentsInChildren<SkinnedMeshRenderer>().OrderBy(x => x.name).ToArray();
            foreach (SkinnedMeshRenderer s in r)
            {
                s.sharedMaterials = m.Take(s.sharedMesh.subMeshCount).ToArray();
                s.updateWhenOffscreen = false;
                s.lightProbeUsage = LightProbeUsage.Off;
            }
            Niveaux(o, 0.17f, 0.012f, new Renderer[] { r[0] }, new Renderer[] { r[1] });
            var a = corps.GetComponent<Animator>();
            if (a == null) a = corps.AddComponent<Animator>();
            a.runtimeAnimatorController = controleur;
            a.applyRootMotion = false;
            a.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            var c = o.AddComponent<CapsuleCollider>();
            c.radius = 0.24f;
            c.height = 1.7f;
            c.center = Vector3.up * 0.88f;
            o.AddComponent<Rigidbody>().isKinematic = true;
            Transform tete = corps.GetComponentsInChildren<Transform>().First(t => t.name.EndsWith("Head"));
            var mort = o.AddComponent<Mort>();
            mort.Preparer(a, tete, voie, avance, ecart);
            return mort;
        }

        public static Ambiance Image(Light feu, Camera camera, Bounds interieur)
        {
            string chemin = "Assets/_Project/Reglages/Image.asset";
            var profil = AssetDatabase.LoadAssetAtPath<VolumeProfile>(chemin);
            if (profil == null)
            {
                profil = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profil, chemin);
            }
            var ton = Effet<Tonemapping>(profil);
            ton.mode.Override(TonemappingMode.ACES);
            var couleurs = Effet<ColorAdjustments>(profil);
            couleurs.postExposure.Override(0f);
            couleurs.contrast.Override(6f);
            couleurs.saturation.Override(-6f);
            var vignette = Effet<Vignette>(profil);
            vignette.intensity.Override(0.24f);
            vignette.smoothness.Override(0.5f);
            EditorUtility.SetDirty(profil);
            var o = new GameObject("Ambiance");
            var v = o.AddComponent<Volume>();
            v.sharedProfile = profil;
            v.isGlobal = true;
            var a = o.AddComponent<Ambiance>();
            a.Preparer(feu, v, camera.transform, interieur);
            return a;
        }

        static T Effet<T>(VolumeProfile p) where T : VolumeComponent
        {
            if (p.TryGet(out T e)) return e;
            e = p.Add<T>(true);
            AssetDatabase.AddObjectToAsset(e, p);
            return e;
        }

        public static void Cendres(Transform yeux, float debit)
        {
            var o = new GameObject("Cendres volantes");
            o.transform.SetParent(yeux, false);
            var p = o.AddComponent<ParticleSystem>();
            ParticleSystem.MainModule m = p.main;
            m.simulationSpace = ParticleSystemSimulationSpace.World;
            m.startLifetime = new ParticleSystem.MinMaxCurve(5f, 9f);
            m.startSpeed = 0f;
            m.startSize = new ParticleSystem.MinMaxCurve(0.006f, 0.02f);
            m.startColor = new ParticleSystem.MinMaxGradient(new Color(0.5f, 0.48f, 0.46f, 0.35f), new Color(0.8f, 0.76f, 0.72f, 0.75f));
            m.maxParticles = 260;
            m.prewarm = true;
            ParticleSystem.EmissionModule e = p.emission;
            e.rateOverTime = debit;
            ParticleSystem.ShapeModule s = p.shape;
            s.shapeType = ParticleSystemShapeType.Box;
            s.scale = new Vector3(18f, 7f, 18f);
            ParticleSystem.VelocityOverLifetimeModule v = p.velocityOverLifetime;
            v.enabled = true;
            v.space = ParticleSystemSimulationSpace.World;
            v.x = new ParticleSystem.MinMaxCurve(0.25f, 0.75f);
            v.y = new ParticleSystem.MinMaxCurve(-0.38f, -0.12f);
            v.z = new ParticleSystem.MinMaxCurve(-0.6f, -0.15f);
            ParticleSystem.NoiseModule n = p.noise;
            n.enabled = true;
            n.strength = 0.25f;
            n.frequency = 0.3f;
            var r = o.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = Matieres.Flocon();
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.maxParticleSize = 0.005f;
        }

        public static Sons Interface(Joueur joueur, FileDesMorts file, Ambiance ambiance, Vector3 foyer, Essais.Vue[] vues)
        {
            var canevas = new GameObject("Interface") { layer = 5 };
            var c = canevas.AddComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            var e = canevas.AddComponent<CanvasScaler>();
            e.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            e.referenceResolution = new Vector2(1920f, 1080f);
            e.matchWidthOrHeight = 1f;
            canevas.AddComponent<GraphicRaycaster>();
            var ecran = canevas.AddComponent<Ecran>();
            new GameObject("Entrées", typeof(EventSystem), typeof(InputSystemUIInputModule));

            var sons = new GameObject("Sons").AddComponent<Sons>();
            sons.Preparer(Son("vent"), Son("feu_lointain"), Son("salle"), Son("papier"), Serie("pas_terre"), Serie(_lieu.Pas), Serie(_lieu.Traine), joueur, file, ambiance, foyer);

            var jeu = new GameObject("Partie");
            var partie = jeu.AddComponent<Partie>();
            var finesse = jeu.AddComponent<Finesse>();
            Vector3 depart = Axe(_lieu.Depart) + Quaternion.Euler(0f, Cap(_lieu.Depart), 0f) * Vector3.right * _lieu.EcartDepart;
            depart.y = Hauteur(depart.x, depart.z, _lieu.Plafond) + 0.1f;
            partie.Preparer(joueur, file, ecran, sons, depart, Cap(_lieu.Depart), 1 | 1 << Couches.Dalle | 1 << Couches.Indice);
            Vector3 avant = _lieu.Issue != null ? _lieu.Issue[0] : Axe(_lieu.Sortie - 6f), sortie = _lieu.Issue != null ? _lieu.Issue[1] : Axe(_lieu.Sortie);
            Vector3 sens = (sortie - (_lieu.Issue != null ? avant : Axe(_lieu.Sortie - 3f))).normalized;
            partie.Situer(_lieu.Nom, sortie, sens, _lieu.Suivant);
            ecran.Preparer(Police("IMFellEnglish"), Police("IMFellEnglishSC"), partie, AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/_Project/UI/degrade.png"));
            jeu.AddComponent<Essais>().Preparer(partie, file, ecran, finesse, ambiance, vues, Trouvailles.ToArray(), Chemins.ToArray(), new[] { avant, sortie + sens * 1.5f }, _orage);
            return sons;
        }

        static Orage _orage;

        /// <summary>L'orage se crée avant l'interface, qui le passe aux essais.</summary>
        public static Orage CreerOrage() => _orage = new GameObject("Orage").AddComponent<Orage>();

        public static AudioClip[] Serie(string nom) => Enumerable.Range(0, 4).Select(i => Son(nom + "_" + i)).ToArray();

        public static Font Police(string nom) => AssetDatabase.LoadAssetAtPath<Font>("Assets/_Project/UI/Polices/" + nom + ".ttf");

        public static float Cap(float z)
        {
            Vector3 d = Axe(z + 6f) - Axe(z);
            return Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
        }
    }
}
