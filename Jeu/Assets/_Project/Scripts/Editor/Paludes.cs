using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène des Paludes de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Paludes
    {
        const float Azimut = 37f, Elevation = 8f, DistanceVille = 520f, DebutPonton = -62f, FinPonton = 72f, DemiPonton = 0.88f, RiveSud = -49f, RiveNord = 60f;

        static readonly string[] Solides =
        {
            "Terrain", "Plancher", "Pieux", "Cabane", "Porte", "Panneau", "Reserve", "Etageres", "Cuve", "Alambic", "Mortier", "Mobilier", "Bac", "Civieres", "Guerite", "Pupitre", "Registre_pages", "Moulin", "Arbres",
            "Barque", "Pieu_etui", "Pierre", "Bornes", "Berceau", "Perches"
        };
        // Rives où l'eau clapote : position le long du chemin, écart à l'axe.
        static readonly Vector2[] Clapots = { new Vector2(-52f, 2f), new Vector2(-34f, 4f), new Vector2(-14f, -3f), new Vector2(6f, 4f), new Vector2(27f, 6f), new Vector2(46f, -3f), new Vector2(64f, 2f) };

        [Serializable] sealed class Plan { public Vector3 c, n, u; }
        [Serializable] sealed class Tige { public Vector3 p, d; }
        [Serializable] sealed class Pan { public Vector3 a, b; public float h; }

        [Serializable] sealed class Reperes
        {
            public Plan tarif, chanson, aveu, bac, passage, gue;
            public Tige etui;
            public Vector3 lampe, cuve, pupitre;
            public Vector3[] axe, file, reserve;
            public Pan[] murs;
            public Lucerne[] lucernes, noyes;
            public Borne[] bornes;
        }

        static Reperes _r;
        static Pistes _pistes;

        [MenuItem("Valmyr/Construire les Paludes")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_paludes.json"));
            var scene = Ouvrir(new Lieu { Nom = "Les Paludes", Rang = 4, Scene = ScenePaludes, Suivant = "Faubourgs", Solides = Solides, Axe = _r.axe, DebutAxe = -84f, Depart = -74f, Sortie = 96f, Elevation = Elevation, Azimut = Azimut, Pas = "pas_bois", Traine = "patauge" });

            Poser("paludes", Decor);
            Noyes();
            Transform ville = Cite();
            Tablier();
            Physics.SyncTransforms();
            Limites();
            Lucernes(_r.lucernes);
            Light feu = Feu(Matieres.Ciel("ciel paludes", 1f), new Color(1f, 0.64f, 0.42f), 1.55f);
            Joueur joueur = CreerJoueur(out Camera camera);
            UniversalAdditionalCameraData vue = camera.GetUniversalAdditionalCameraData();
            vue.requiresColorOption = vue.requiresDepthOption = CameraOverrideOption.On; // lus par l'eau
            Physics.SyncTransforms();
            Vector3 d = Axe(-74f);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z), d.z));
            Debug.Log("[Valmyr] Paludes : " + _pistes.Nombre + " cases atteintes à pied");
            CacherTextes();
            Physics.SyncTransforms();
            FileDesMorts file = Morts(joueur, _r.file);
            var sillages = new GameObject("Sillages").AddComponent<Sillages>();
            sillages.Preparer(file, camera.transform);
            Demon(joueur, sillages);
            Anguilles();
            var reserve = new Bounds();
            reserve.SetMinMax(_r.reserve[0], _r.reserve[1]);
            Ambiance ambiance = Image(feu, camera, reserve);
            Regler(ambiance);
            Cendres(camera.transform, 5f);
            Sons sons = Interface(joueur, file, ambiance, ville.position * 1.4f, Vues());
            sons.Clapoter(Son("clapotis"), Clapots.Select(c => Axe(c.x) + Vector3.right * c.y).ToArray());
            Fermer(scene, file);
        }

        static Transform Cite()
        {
            Transform ville = Poser("ville", Decor);
            ville.SetPositionAndRotation(Quaternion.Euler(0f, Azimut, 0f) * Vector3.forward * DistanceVille + Vector3.up * 2f, Quaternion.Euler(0f, Azimut, 0f));
            Pic.Raser(ville, "Ville vue des Paludes");
            return ville;
        }

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            a.Jour = new Color(0.05f, 0.052f, 0.06f);
            a.Penombre = new Color(0.05f, 0.044f, 0.042f);
            a.GainInterieur = 0.9f;
            a.Lampe *= 0.55f;
            Lanterne(a, _r.lampe + Vector3.down * 0.72f);
            a.Haut = new Color(0.54f, 0.57f, 0.64f);
            a.Bas = new Color(0.31f, 0.29f, 0.285f);
            a.Lueur = new Color(0.24f, 0.115f, 0.06f);
            a.Brume = new Color(0.07f, 0.064f, 0.07f);
            a.BrumeFeu = new Color(0.25f, 0.13f, 0.075f);
            a.Densite = 0.019f;
            a.Nappes = new Vector4(0.45f, 0.14f, 0.4f, 0.35f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = 0.8f;
        }

        /// <summary>Sol sans rendu sous les planches manquantes : on ne tombe pas entre deux.</summary>
        static void Tablier()
        {
            const float retrait = 0.01f, berge = 0.33f;
            Vector3[] a = _r.axe.Where(p => p.z >= DebutPonton && p.z <= FinPonton).Select(p => new Vector3(p.x, Mathf.Max(p.y, berge), p.z)).ToArray();
            var sommets = new Vector3[a.Length * 2];
            var triangles = new int[(a.Length - 1) * 6];
            for (int i = 0; i < a.Length; i++)
            {
                Vector3 d = (a[Mathf.Min(i + 1, a.Length - 1)] - a[Mathf.Max(i - 1, 0)]).normalized, cote = new Vector3(d.z, 0f, -d.x) * DemiPonton;
                sommets[i * 2] = a[i] - cote + Vector3.down * retrait;
                sommets[i * 2 + 1] = a[i] + cote + Vector3.down * retrait;
                if (i == a.Length - 1) break;
                int s = i * 2, t = i * 6;
                (triangles[t], triangles[t + 1], triangles[t + 2]) = (s, s + 2, s + 1);
                (triangles[t + 3], triangles[t + 4], triangles[t + 5]) = (s + 1, s + 2, s + 3);
            }
            var m = new Mesh { vertices = sommets, triangles = triangles };
            var o = new GameObject("Tablier") { layer = Couches.Dalle };
            o.transform.SetParent(Decor);
            o.AddComponent<MeshCollider>().sharedMesh = Garder(m, "Tablier des Paludes");
        }

        static void Limites()
        {
            const float largeur = 18f, bas = 6f, haut = 14f, pas = 6f, sud = -80f, nord = 98f, sousPont = 0.6f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            foreach (Pan p in _r.murs) Cloison(racine, p.a, p.b, sousPont, p.h);
            Vector3 Cote(float z, float ecart) => new Vector3(Axe(z).x + ecart, 0.3f, z);
            foreach (int cote in new[] { -1, 1 })
                foreach ((float debut, float fin) in new[] { (sud, RiveSud), (RiveNord, nord) })
                    for (float z = debut; z < fin; z += pas) Cloison(racine, Cote(z, cote * largeur), Cote(Mathf.Min(z + pas, fin), cote * largeur), bas, haut);
            Cloison(racine, Cote(sud, -largeur), Cote(sud, largeur), bas, haut);
            Cloison(racine, Cote(nord, -largeur), Cote(nord, largeur), bas, haut);
        }

        /// <summary>Les noyés tiennent debout dans la vase autour du moulin, tournés vers la cité.</summary>
        static void Noyes()
        {
            const int poses = 3;
            for (int i = 0; i < _r.noyes.Length; i++)
            {
                Transform t = Poser("noyes", Decor);
                t.name = "Noyé " + i;
                foreach (MeshRenderer r in t.GetComponentsInChildren<MeshRenderer>().Where(r => !r.name.StartsWith("Noye" + (i % poses + 1))).ToArray()) UnityEngine.Object.DestroyImmediate(r.gameObject);
                float a = _r.noyes[i].angle;
                t.SetPositionAndRotation(_r.noyes[i].pied, Quaternion.LookRotation(-new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)))); // les corps modelés regardent vers -z
            }
        }

        /// <summary>Anguilles sur la partie abîmée du ponton.</summary>
        static void Anguilles()
        {
            const int nombre = 7;
            const float debut = 42f, fin = 61f, epaisseur = 0.012f;
            Vector3[] chemin = _r.axe.Where(p => p.z >= debut && p.z <= fin).Select(p => p + Vector3.up * epaisseur).ToArray();
            GameObject modele = Decor.GetComponentsInChildren<MeshRenderer>().First(r => r.name.StartsWith("Anguille")).gameObject;
            var racine = new GameObject("Anguilles").transform;
            racine.SetParent(Decor);
            var alea = new System.Random(77);
            var corps = new Transform[nombre];
            var avance = new float[nombre];
            var ecart = new float[nombre];
            for (int i = 0; i < nombre; i++)
            {
                corps[i] = UnityEngine.Object.Instantiate(modele, racine).transform;
                corps[i].name = "Anguille " + i;
                corps[i].localScale = Vector3.one * (0.8f + 0.45f * (float)alea.NextDouble());
                avance[i] = (i + 0.2f + 0.6f * (float)alea.NextDouble()) * (chemin.Length - 1) / nombre;
                ecart[i] = (i % 2 == 0 ? -1f : 1f) * (0.2f + 0.4f * (float)alea.NextDouble());
            }
            UnityEngine.Object.DestroyImmediate(modele);
            racine.gameObject.AddComponent<Valmyr.Anguilles>().Preparer(corps, chemin, avance, ecart);
        }

        /// <summary>Démon de la faim, dans l'eau à l'est du ponton : il suit à la nage puis se dresse plus loin.</summary>
        static void Demon(Joueur joueur, Sillages sillages)
        {
            const float bord = 3.3f, nord = 53f, apparait = 5.5f, dresse = 40f; // bord : distance du corps au bord du ponton prévue par l'animation
            var o = new GameObject("Démon de la faim");
            var corps = UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Art + "Demons/Rodeur.fbx"), o.transform);
            corps.name = "Corps";
            corps.transform.localRotation = Quaternion.Euler(0f, 180f, 0f) * corps.transform.localRotation;
            var peau = corps.GetComponentInChildren<SkinnedMeshRenderer>();
            peau.sharedMaterial = Matieres.Trouver("demon");
            peau.updateWhenOffscreen = true;
            peau.lightProbeUsage = LightProbeUsage.Off;
            AnimationClip[] clips = AssetDatabase.LoadAllAssetsAtPath(Art + "Demons/Rodeur.fbx").OfType<AnimationClip>().ToArray();
            AnimationClip nage = clips.First(c => c.name == "Nage"), leve = clips.First(c => c.name == "Leve");
            var anim = corps.GetComponent<Animator>();
            if (anim == null) anim = corps.AddComponent<Animator>();
            anim.runtimeAnimatorController = Mouvements(nage, leve);
            anim.applyRootMotion = false;
            anim.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            Transform Os(string nom) => corps.GetComponentsInChildren<Transform>().First(t => t.name == nom);
            Vector3 quai = Axe(nord), est = Vector3.right;
            var rodeur = o.AddComponent<Rodeur>();
            rodeur.Preparer(joueur.transform, anim, peau, nage, leve, Os("cou"), Os("tete"));
            var route = new[] { new Vector3(9.5f, -1.5f, 8f), new Vector3(8.4f, -0.1f, 10.5f), new Vector3(7.2f, 0f, 14f), new Vector3(6.2f, 0f, 18f), new Vector3(6f, 0f, 22f), new Vector3(5.8f, -0.25f, 25f), new Vector3(5.8f, -2.4f, 29f) };
            rodeur.Situer(route, new Vector3(quai.x + DemiPonton + bord, 0f, nord), -est, new Vector2(apparait, dresse), Enumerable.Range(0, 24).Select(i => Axe(3f + 2f * i)).ToArray(), sillages);
            rodeur.Sonner(Voix(o, "rodeur_leve", 34f, 1f, false), Voix(o, "rodeur_nage", 16f, 0.5f, true), Ruisseler(Os("cage")));
        }

        static AnimatorController Mouvements(AnimationClip nage, AnimationClip leve)
        {
            const string chemin = Produits + "Rodeur.controller";
            AssetDatabase.DeleteAsset(chemin);
            var c = AnimatorController.CreateAnimatorControllerAtPath(chemin);
            c.AddParameter("Allure", AnimatorControllerParameterType.Float);
            foreach (AnimationClip clip in new[] { nage, leve })
            {
                AnimatorState e = c.layers[0].stateMachine.AddState(clip.name);
                e.motion = clip;
                e.speedParameterActive = true;
                e.speedParameter = "Allure";
            }
            return c;
        }

        static AudioSource Voix(GameObject o, string son, float portee, float volume, bool boucle)
        {
            var s = o.AddComponent<AudioSource>();
            (s.clip, s.maxDistance, s.volume, s.loop) = (Son(son), portee, volume, boucle);
            s.playOnAwake = false;
            s.spatialBlend = 1f;
            s.dopplerLevel = 0f;
            s.minDistance = 3f;
            s.rolloffMode = AudioRolloffMode.Linear;
            return s;
        }

        /// <summary>Eau qui coule du corps quand il sort et quand il replonge.</summary>
        static ParticleSystem Ruisseler(Transform os)
        {
            var o = new GameObject("Eau qui coule");
            o.transform.SetParent(os, false);
            var p = o.AddComponent<ParticleSystem>();
            ParticleSystem.MainModule m = p.main;
            m.simulationSpace = ParticleSystemSimulationSpace.World;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.75f);
            m.startSpeed = 0.15f;
            m.startSize = new ParticleSystem.MinMaxCurve(0.008f, 0.02f);
            m.startColor = new ParticleSystem.MinMaxGradient(new Color(0.34f, 0.29f, 0.27f, 0.25f), new Color(0.5f, 0.42f, 0.38f, 0.55f));
            m.gravityModifier = 1f;
            m.maxParticles = 160;
            ParticleSystem.EmissionModule e = p.emission;
            e.rateOverTime = 0f;
            ParticleSystem.ShapeModule s = p.shape;
            s.shapeType = ParticleSystemShapeType.Box;
            s.scale = new Vector3(1.5f, 1.4f, 1.5f);
            var r = o.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = Matieres.Flocon();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.velocityScale = 0.035f;
            r.lengthScale = 1.5f;
            r.shadowCastingMode = ShadowCastingMode.Off;
            return p;
        }

        static void CacherTextes()
        {
            foreach (Borne b in _r.bornes)
            {
                Encrer("appel", b.planche, b.normale, b.haut, 0.47f, 0.376f, 0.92f, 6);
                Indice("appel", b.planche, b.normale, new Vector3(0.52f, 0.42f, 0.1f), Quaternion.LookRotation(b.normale, b.haut));
            }

            Plan p = _r.tarif;
            Encrer("tarif", p.c, p.n, p.u, 1.64f, 1.23f, 0.95f, 20);
            Relier(Indice("tarif", p.c, p.n, new Vector3(1.8f, 1.38f, 0.16f), Quaternion.LookRotation(p.n)));

            p = _r.chanson;
            Encrer("anguille", p.c, p.n, p.u, 0.78f, 1.04f, 0.95f, 14);
            Relier(Indice("anguille", p.c, p.n, new Vector3(0.86f, 1.2f, 0.16f), Quaternion.LookRotation(p.n)));

            p = _r.bac;
            Billet("bac", p.c + p.n * 0.006f, p.n, p.u, 0.7f).localScale = Vector3.one * 1.45f;
            Relier(Indice("bac", p.c, -p.u, new Vector3(0.4f, 0.24f, 0.36f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.u, Vector3.up))));

            p = _r.aveu;
            Billet("apothicaire", p.c + p.n * 0.006f, p.n, p.u, 0.45f).localScale = Vector3.one * 1.35f;
            Relier(Indice("apothicaire", p.c, -p.u, new Vector3(0.44f, 0.24f, 0.36f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.u, Vector3.up))));

            p = _r.passage;
            Billet("passage", p.c + p.n * 0.004f, p.n, p.u, 0.8f).localScale = Vector3.one * 1.3f;
            Relier(Indice("passage", p.c, -p.u, new Vector3(0.44f, 0.26f, 0.36f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.u, Vector3.up))));

            Etui();

            p = _r.gue;
            Vector3 loin = Vector3.ProjectOnPlane(p.c - Axe(p.c.z), p.n).normalized; // se lit depuis le ponton
            Encrer("gue", p.c, p.n, loin, 0.86f, 0.43f, 1f, 16);
            Relier(Indice("gue", p.c + Vector3.up * 0.2f, Axe(p.c.z) - p.c, new Vector3(1.1f, 0.5f, 1.1f), Quaternion.LookRotation(Vector3.ProjectOnPlane(p.u, Vector3.up))));
        }

        /// <summary>Prière roulée dans un étui à aiguilles planté au bord du ponton.</summary>
        static void Etui()
        {
            Tige e = _r.etui;
            Vector3 vers = Vector3.ProjectOnPlane(Axe(e.p.z) - e.p, Vector3.up).normalized;
            Transform papier = Billet("vorhuna", e.p - e.d * 0.34f, (vers + Vector3.up).normalized, Vector3.up, 0.7f);
            Trouvaille t = Indice("vorhuna", e.p + Vector3.up * 0.08f, vers, new Vector3(0.46f, 0.56f, 0.46f), Quaternion.LookRotation(vers), "papier");
            t.Cacher("Ouvrir l'étui", papier, e.d * 0.34f + Vector3.up * 0.22f + vers * 0.1f, Vector3.zero, 1.2f);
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
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage)
            {
                Vector3 p = Axe(z) + Vector3.right * ecart;
                return new Essais.Vue { nom = nom, position = new Vector3(p.x, Hauteur(p.x, p.z, 1.9f) + 0.1f, p.z), lacet = Cap(z) + lacet, tangage = tangage };
            }
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible)
            {
                var pied = new Vector3(x, Hauteur(x, z, 1.9f), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Essais.Vue Face(string nom, Plan p, float recul) => Vers(nom, p.c.x + p.n.x * recul, p.c.z + p.n.z * recul, p.c);
            Essais.Vue Table(string nom, Plan p, float recul) => Vers(nom, p.c.x - p.u.x * recul, p.c.z - p.u.z * recul, p.c);
            Vector3 moulin = _r.noyes.Aggregate(Vector3.zero, (s, n) => s + n.pied) / _r.noyes.Length, g = _r.gue.c;
            float bord = Axe(g.z).x;
            Vector3 b = new Vector3(Axe(53f).x + 3.2f, 0f, 53f);
            return new[]
            {
                Vers("l23_nage", Axe(14.5f).x, 14.5f, new Vector3(6.6f, 0.2f, 17f)), Vers("l24_leve", Axe(45.5f).x, 45.5f, b + Vector3.up * 1.5f), Vers("l25_face", Axe(51f).x - 0.3f, 51f, b + Vector3.up * 2.6f), Vers("l26_loin", Axe(40.5f).x, 40.5f, b + Vector3.up * 1.2f),
                Route("l01_depart", -74f, 0f, 0f, -2f), Face("l02_tarif", _r.tarif, 1.9f), Route("l03_ponton", -56f, 0f, 0f, 2f), Route("l04_eau", -44f, 0.3f, 50f, 24f), Route("l05_cabane", -38f, 0f, 60f, 2f),
                Face("l06_chanson", _r.chanson, 0.95f), Vers("l07_etui", Axe(-30.4f).x + 0.4f, -30.9f, _r.etui.p), Route("l08_moulin", -12f, -0.4f, -68f, 0f), Vers("l09_noyes", Axe(-3f).x - 0.6f, -3f, moulin + Vector3.up),
                Route("l10_reserve", -4f, 0f, 30f, 2f), Vers("l11_dedans", _r.reserve[0].x + 0.5f, 1.3f, new Vector3(_r.reserve[1].x - 0.4f, 1.2f, 3.4f)), Table("l12_aveu", _r.aveu, 0.75f), Vers("l13_cuve", _r.cuve.x - 1.25f, _r.cuve.z - 0.1f, _r.cuve),
                Route("l14_cite", 14f, 0f, 20f, -3f), Route("l15_bac", 23f, 0.3f, 48f, 4f), Table("l16_registre", _r.bac, 0.75f), Table("l17_passage", _r.passage, 0.8f), Route("l18_anguilles", 44f, 0f, 0f, 22f),
                Route("l19_file", 38f, -0.3f, -28f, 8f), Vers("l20_gue", bord - 0.4f, g.z - 0.3f, g), Route("l21_sortie", 76f, 0f, 0f, -2f), Route("l22_retour", 30f, 0f, 180f, 0f)
            };
        }
    }
}
