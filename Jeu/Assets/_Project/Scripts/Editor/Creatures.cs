using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;

namespace Valmyr.Edition
{
    /// <summary>Pose les créatures d'ambiance dans un lieu : modèle, matière, animations et voix.</summary>
    static class Creatures
    {
        const string Dossier = "Assets/_Project/Art/Demons/", Voix = "Assets/_Project/Audio/", Produits = Atelier.Produits;

        /// <summary>Bornes des clips de chaque modèle, en images : nom, début, fin, boucle.</summary>
        public static readonly Dictionary<string, (string nom, int debut, int fin, bool boucle)[]> Clips = new Dictionary<string, (string, int, int, bool)[]>
        {
            ["Rodeur"] = new[] { ("Nage", 1, 151, true), ("Leve", 161, 791, false) },
            ["Geant"] = new[] { ("Marche", 1, 181, true), ("Halte", 191, 599, false) },
            ["Mensonge"] = new[] { ("Appel", 1, 199, true), ("Devoile", 209, 677, false) },
            ["Rongeur"] = new[] { ("Ronge", 1, 151, true), ("Leve", 161, 281, false), ("File", 291, 315, true) },
            ["Rage"] = new[] { ("Niche", 1, 181, true), ("Guet", 191, 341, false), ("Grimpe", 351, 383, true), ("Saut", 393, 459, false) },
            ["Malade"] = new[] { ("Marche", 1, 79, true), ("Arret", 89, 395, true), ("Tourne", 405, 507, false) },
            ["Ouverte"] = new[] { ("Attente", 1, 361, true), ("Ferme", 371, 581, false), ("Ouvre", 591, 861, false) },
            ["Fermee"] = new[] { ("Attente", 1, 421, true) },
            ["Ignis"] = new[] { ("Bat", 1, 79, true) }
        };

        /// <summary>Démon rongeur qui lève la gueule à l'approche, puis file si on lui donne un trajet. Guet : places du joueur d'où il se voit.</summary>
        public static void Rongeur(Joueur joueur, Camera camera, string nom, Vector3 place, Vector3 normale, Vector3 tete, float taille, float alerte, Vector2 veille, Vector3[] fuite, Vector3[] guet)
        {
            const float portee = 22f, visage = 0.4f, vitesse = 3.2f, recul = 0.5f, tour = 420f;
            Quaternion pose = Quaternion.LookRotation(Vector3.ProjectOnPlane(tete, normale), normale);
            place -= pose * Vector3.forward * (taille - 1f) * recul; // la gueule reste où elle mordait
            Presence p = Poser("Rongeur " + nom, "Rongeur", joueur, camera, place, pose, portee, 0.9f);
            p.transform.localScale = Vector3.one * taille;
            Reste("RongeurProie", place, pose, taille);
            var etapes = new List<Presence.Etape>
            {
                new Presence.Etape { clip = "Ronge", fin = Presence.Fin.Proche, seuil = alerte, phase = 0f, son = Son("rongeur_ronge"), boucle = true },
                new Presence.Etape { clip = "Leve", fin = Presence.Fin.Clip, phase = -1f, son = Son("rongeur_leve") }
            };
            if (fuite != null) etapes.Add(new Presence.Etape { clip = "File", fin = Presence.Fin.Trajet, trajet = fuite, vitesse = vitesse * taille, tour = tour, fondu = 0.15f, phase = -1f, son = Son("rongeur_file"), boucle = true });
            p.Regler(etapes.ToArray(), fuite != null ? -1 : 0, veille, visage * taille, guet);
        }

        /// <summary>Matières des modèles qui en ont plusieurs, dans l'ordre du maillage. L'import ne garde pas leur nom.</summary>
        static readonly Dictionary<string, string[]> Habits = new Dictionary<string, string[]> { ["Ouverte"] = new[] { "demon vorhuna" }, ["Fermee"] = new[] { "demon vorhuna" }, ["Ignis"] = new[] { "demon uzhrael", "fer demon" }, ["Rage"] = new[] { "demon brule", "fer demon" }, ["Malade"] = new[] { "demon malade", "chemise malade" } };

        public static Presence Poser(string nom, string modele, Joueur joueur, Camera yeux, Vector3 place, Quaternion pose, float portee, float volume, Material matiere = null, Vector3? bouche = null)
        {
            (GameObject o, Animator anim, SkinnedMeshRenderer[] peaux) = Corps(nom, modele, matiere);
            o.transform.SetPositionAndRotation(place, pose);
            var presence = o.AddComponent<Presence>();
            presence.Preparer(joueur.transform, yeux.transform, anim, peaux, Source(bouche == null ? o : Bouche(o, bouche.Value), portee, volume));
            return presence;
        }

        /// <summary>Démon de la faim qui va et vient le long de la file, quand le joueur est entre deux positions nord.</summary>
        public static void Flaireur(Vector3[] ronde, Vector2 veille, float taille)
        {
            const float portee = 30f;
            (GameObject o, Animator anim, SkinnedMeshRenderer[] peaux) = Corps("Flaireur", "Rongeur", null);
            o.transform.position = ronde[^1];
            o.transform.localScale = Vector3.one * taille;
            var f = o.AddComponent<Flaireur>();
            f.Preparer(UnityEngine.Object.FindFirstObjectByType<Partie>(), anim, peaux, Source(o, portee, 1f), Son("rongeur_leve"), Son("rongeur_file"));
            f.Regler(ronde, veille, taille);
        }

        static (GameObject, Animator, SkinnedMeshRenderer[]) Corps(string nom, string modele, Material matiere)
        {
            string chemin = Dossier + modele + ".fbx";
            var o = new GameObject(nom);
            var corps = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(chemin), o.transform);
            corps.name = "Corps";
            corps.transform.localRotation = Quaternion.Euler(0f, 180f, 0f) * corps.transform.localRotation;
            SkinnedMeshRenderer[] peaux = corps.GetComponentsInChildren<SkinnedMeshRenderer>();
            foreach (SkinnedMeshRenderer p in peaux) Habiller(modele, p, matiere);
            Animator anim = corps.GetComponent<Animator>();
            if (anim == null) anim = corps.AddComponent<Animator>();
            anim.runtimeAnimatorController = Mouvements(modele, chemin);
            anim.applyRootMotion = false;
            anim.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            return (o, anim, peaux);
        }

        /// <summary>Morceau fixe posé avec la créature, même place et même pose qu'elle.</summary>
        public static void Reste(string modele, Vector3 place, Quaternion pose, float taille)
        {
            var o = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Dossier + modele + ".fbx"));
            o.name = modele;
            o.transform.SetPositionAndRotation(place, pose * Quaternion.Euler(0f, 180f, 0f) * o.transform.localRotation);
            o.transform.localScale *= taille;
            foreach (MeshRenderer r in o.GetComponentsInChildren<MeshRenderer>()) r.sharedMaterials = r.sharedMaterials.Select(_ => Matieres.Trouver("viande demon")).ToArray();
        }

        static void Habiller(string modele, SkinnedMeshRenderer p, Material matiere)
        {
            p.sharedMaterials = p.sharedMaterials.Select((_, i) => matiere != null ? matiere : Matieres.Trouver(Habits.TryGetValue(modele, out string[] habit) ? habit[i] : "demon")).ToArray();
            p.updateWhenOffscreen = true;
            p.lightProbeUsage = LightProbeUsage.Off;
            if (matiere != null) p.shadowCastingMode = ShadowCastingMode.Off;
        }

        /// <summary>Point d'où vient le son quand l'origine du modèle est loin de son corps.</summary>
        static GameObject Bouche(GameObject o, Vector3 place)
        {
            var b = new GameObject("Voix");
            b.transform.position = place;
            b.transform.SetParent(o.transform, true);
            return b;
        }

        static AudioSource Source(GameObject o, float portee, float volume)
        {
            var s = o.AddComponent<AudioSource>();
            (s.maxDistance, s.volume, s.minDistance) = (portee, volume, portee * 0.1f);
            s.playOnAwake = false;
            s.spatialBlend = 1f;
            s.dopplerLevel = 0f;
            s.rolloffMode = AudioRolloffMode.Linear;
            return s;
        }

        static readonly HashSet<string> Produites = new HashSet<string>();

        // Plusieurs créatures du même modèle partagent leur contrôleur : le recréer laisserait les premières sans animation.
        static AnimatorController Mouvements(string modele, string chemin)
        {
            string produit = Produits + modele + ".controller";
            if (!Produites.Add(modele)) return AssetDatabase.LoadAssetAtPath<AnimatorController>(produit);
            AssetDatabase.DeleteAsset(produit);
            var c = AnimatorController.CreateAnimatorControllerAtPath(produit);
            foreach (AnimationClip clip in Animations(chemin)) c.layers[0].stateMachine.AddState(clip.name).motion = clip;
            return c;
        }

        static IEnumerable<AnimationClip> Animations(string chemin)
            => AssetDatabase.LoadAllAssetsAtPath(chemin).OfType<AnimationClip>().Where(a => !a.name.StartsWith("__"));

        public static AudioClip Son(string nom)
        {
            var son = AssetDatabase.LoadAssetAtPath<AudioClip>(Voix + nom + ".wav");
            if (son == null) throw new FileNotFoundException(Voix + nom + ".wav");
            return son;
        }

        /// <summary>Pose pour une photo, « nom:étape:secondes:part du trajet ».</summary>
        public static void Figer(string pose)
        {
            string[] m = pose.Split(':');
            float Lire(int i) => m.Length > i ? float.Parse(m[i], System.Globalization.CultureInfo.InvariantCulture) : 0f;
            foreach (Presence p in UnityEngine.Object.FindObjectsByType<Presence>(FindObjectsSortMode.None).Where(p => p.name.StartsWith(m[0], StringComparison.Ordinal)))
            {
                int rang = (int)Lire(1);
                var controleur = (AnimatorController)p.GetComponentInChildren<Animator>().runtimeAnimatorController;
                p.Figer(rang, Lire(2), Lire(3), controleur.animationClips.First(c => c.name == p.Clip(rang)));
            }
        }
    }
}
