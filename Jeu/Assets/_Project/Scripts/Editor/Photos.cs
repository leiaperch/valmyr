using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Valmyr.Edition
{
    /// <summary>Vues d'un lieu rendues hors écran, sans fenêtre. Variables : VALMYR_LIEU, VALMYR_VUES (débuts de noms, séparés par des virgules), VALMYR_SORTIE.</summary>
    public static class Photos
    {
        static readonly int Hauteur = int.TryParse(Environment.GetEnvironmentVariable("VALMYR_HAUT"), out int h) ? h : 900, Largeur = Hauteur * 16 / 9;
        const float Oeil = 1.62f;

        public static void Prendre()
        {
            string lieu = Environment.GetEnvironmentVariable("VALMYR_LIEU"), sortie = Environment.GetEnvironmentVariable("VALMYR_SORTIE");
            string[] debuts = (Environment.GetEnvironmentVariable("VALMYR_VUES") ?? "").Split(',');
            EditorSceneManager.OpenScene("Assets/_Project/Scenes/" + lieu + ".unity");
            Directory.CreateDirectory(sortie);
            var camera = GameObject.FindWithTag("MainCamera").GetComponent<Camera>();
            SerializedProperty vues = new SerializedObject(UnityEngine.Object.FindFirstObjectByType<Essais>(FindObjectsInactive.Include)).FindProperty("_vues");
            var cible = new RenderTexture(Largeur, Hauteur, 32, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var image = new Texture2D(Largeur, Hauteur, TextureFormat.RGB24, false);
            camera.targetTexture = cible;
            foreach (Mains m in UnityEngine.Object.FindObjectsByType<Mains>(FindObjectsInactive.Include, FindObjectsSortMode.None)) foreach (Transform t in m.transform) if (t.name.StartsWith("mains_")) t.gameObject.SetActive(false);
            // VALMYR_PRESENCE : poses des créatures d'ambiance, « nom:étape:secondes:part du trajet », séparées par des virgules.
            foreach (string pose in (Environment.GetEnvironmentVariable("VALMYR_PRESENCE") ?? "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries)) Creatures.Figer(pose);
            // VALMYR_BETE : poses du démon séparées par des virgules ; secondes dans son lever, ou « n » suivi d'une position nord pour la nage.
            foreach (string bete in (Environment.GetEnvironmentVariable("VALMYR_BETE") ?? "").Split(','))
            {
                if (bete != "")
                {
                    bool nage = bete[0] == 'n';
                    float t = float.Parse(nage ? bete.Substring(1) : bete, System.Globalization.CultureInfo.InvariantCulture);
                    UnityEngine.Object.FindFirstObjectByType<Rodeur>().Figer(nage ? -1f : t, t);
                }
                Serie(vues, debuts, camera, cible, image, Path.Combine(sortie, "{0}" + bete + ".png"));
            }
            // VALMYR_GROS : gros plans, « nom:x:y:z:distance:azimut:plongée », séparés par des points-virgules ; la caméra regarde le point donné.
            foreach (string gros in (Environment.GetEnvironmentVariable("VALMYR_GROS") ?? "").Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
            {
                string[] q = gros.Split(':');
                float F(int i) => float.Parse(q[i], System.Globalization.CultureInfo.InvariantCulture);
                Quaternion vers = Quaternion.Euler(F(6), F(5), 0f);
                camera.transform.SetPositionAndRotation(new Vector3(F(1), F(2), F(3)) - vers * Vector3.forward * F(4), vers);
                Tirer(camera, cible, image, Path.Combine(sortie, q[0] + ".png"));
            }
            // VALMYR_FACE : celui qui parle, vu de la place d'abord, de trois quarts, puis de près la tête relevée.
            var mort = UnityEngine.Object.FindFirstObjectByType<Interlocuteur>();
            if (Environment.GetEnvironmentVariable("VALMYR_FACE") != null && mort != null)
            {
                void Cadrer(string nom, float recul, float cote, float haut)
                {
                    Vector3 v = mort.Visage.position, d = Quaternion.Euler(0f, cote, 0f) * Vector3.ProjectOnPlane(mort.Abord - v, Vector3.up).normalized;
                    Vector3 oeil = v + d * recul + Vector3.up * haut;
                    camera.transform.SetPositionAndRotation(oeil, Quaternion.LookRotation(v + Vector3.down * recul * 0.12f - oeil));
                    Tirer(camera, cible, image, Path.Combine(sortie, "mort_" + nom + ".png"));
                }
                Cadrer("1_abord", 1.75f, 0f, 0.4f);
                Cadrer("2_large", 3.3f, 28f, 0.45f);
                foreach (SkinnedMeshRenderer r in mort.transform.root.GetComponentsInChildren<SkinnedMeshRenderer>())
                    if (r.sharedMesh.blendShapeCount == 1 && r.transform.IsChildOf(mort.transform.parent))
                    {
                        // Hors du jeu, une forme changée n'est pas redessinée : on photographie une copie figée.
                        Mesh fige = UnityEngine.Object.Instantiate(r.sharedMesh);
                        Vector3[] p = fige.vertices, n = fige.normals, dp = new Vector3[p.Length], dn = new Vector3[p.Length];
                        fige.GetBlendShapeFrameVertices(0, 0, dp, dn, null);
                        for (int i = 0; i < p.Length; i++) (p[i], n[i]) = (p[i] + dp[i], (n[i] + dn[i]).normalized);
                        fige.ClearBlendShapes();
                        (fige.vertices, fige.normals) = (p, n);
                        var o = new GameObject("Figé", typeof(MeshFilter), typeof(MeshRenderer));
                        o.transform.SetParent(r.transform, false);
                        o.GetComponent<MeshFilter>().sharedMesh = fige;
                        o.GetComponent<MeshRenderer>().sharedMaterial = r.sharedMaterial;
                        r.enabled = false;
                    }
                Cadrer("3_leve", 0.85f, -14f, 0.08f);
            }
            camera.targetTexture = null;
            RenderTexture.active = null;
        }

        static void Serie(SerializedProperty vues, string[] debuts, Camera camera, RenderTexture cible, Texture2D image, string chemin)
        {
            for (int i = 0; i < vues.arraySize; i++)
            {
                SerializedProperty v = vues.GetArrayElementAtIndex(i);
                string nom = v.FindPropertyRelative("nom").stringValue;
                if (!Array.Exists(debuts, nom.StartsWith)) continue;
                camera.transform.SetPositionAndRotation(v.FindPropertyRelative("position").vector3Value + Vector3.up * Oeil, Quaternion.Euler(v.FindPropertyRelative("tangage").floatValue, v.FindPropertyRelative("lacet").floatValue, 0f));
                Tirer(camera, cible, image, string.Format(chemin, nom));
                Debug.Log("[Valmyr] Photo " + nom);
            }
        }

        static void Tirer(Camera camera, RenderTexture cible, Texture2D image, string fichier)
        {
            camera.Render(); // rendu à blanc : les textures ne sont pas toutes chargées au premier
            camera.Render();
            RenderTexture.active = cible;
            image.ReadPixels(new Rect(0, 0, Largeur, Hauteur), 0, 0);
            File.WriteAllBytes(fichier, image.EncodeToPNG());
        }
    }
}
