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
    /// <summary>Construit la scène du Pic d'Uzhrael de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Pic
    {
        const float Azimut = 66f, Elevation = 13f, DistanceVille = 520f;
        const int Gouttes = 11000, Eclats = 1500;

        static readonly string[] Solides = { "Terrain", "Rochers", "Stele", "Buches", "Epee", "Abri", "Ballots", "Berceau", "Lange", "Pierre", "Vasque", "Echafaudage", "Arbres", "Charrette", "Bornes", "Planches", "Chaine_pg", "Chaine_ag", "Chaine_ad", "Ancres" };

        [Serializable] sealed class Plan { public Vector3 c, n, u, centre; }
        [Serializable] sealed class Fourreau { public Vector3 bouche, axe, large, n; }
        [Serializable] sealed class Attache { public Vector3 c, d; }
        [Serializable] sealed class Pied { public Vector3 p, d; }
        [Serializable] sealed class Visee { public Vector3 vise, de; }
        [Serializable] sealed class Garde { public Vector3 a, b; public float h; }
        [Serializable] sealed class Bord { public Vector3[] p; }

        [Serializable] sealed class Reperes
        {
            public Plan stele, lange, sommet;
            public Fourreau fourreau;
            public Attache priere;
            public Pied forgeron;
            public Visee aveu;
            public Vector3 paume;
            public Vector3[] axe, sentier, passage;
            public Bord[] bords;
            public Garde[] murs;
            public Lucerne[] lucernes;
            public Borne[] bornes;
        }

        static Reperes _r;

        [MenuItem("Valmyr/Construire le Pic")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_pic.json"));
            var scene = Ouvrir(new Lieu { Nom = "Le Pic d'Uzhrael", Rang = 1, Suivant = "Abbaye", Scene = ScenePic, Solides = Solides, Axe = _r.axe, DebutAxe = -84f, Depart = -74f, Sortie = 96f, Elevation = Elevation, Azimut = Azimut });

            foreach (string f in new[] { "pic", "chaines" }) Poser(f, Decor);
            foreach (MeshRenderer r in Decor.Find("pic").GetComponentsInChildren<MeshRenderer>())
                if (r.name.StartsWith("Terrain")) r.sharedMaterial = Matieres.Trouver("sol pic");
            MeshCollider peau = Colosse();
            Vector3 vers = Quaternion.Euler(0f, Azimut, 0f) * Vector3.forward;
            Transform ville = Poser("ville", Decor);
            ville.SetPositionAndRotation(vers * DistanceVille + Vector3.up * 6f, Quaternion.Euler(0f, Azimut, 0f));
            Raser(ville, "Ville vue du Pic");
            Physics.SyncTransforms();
            Limites();
            Lucernes(_r.lucernes);
            Transform forgeron = Forgeron();
            Light feu = Feu(Matieres.Ciel("ciel pic", 1f), new Color(1f, 0.64f, 0.42f), 1.9f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            CacherTextes(peau);
            Parler(forgeron, "forgeron", joueur, _r.forgeron.p + _r.forgeron.d.normalized * 1.75f, VisageAssis);
            UnityEngine.Object.DestroyImmediate(peau);
            Physics.SyncTransforms();
            FileDesMorts file = Morts(joueur);
            var cage = new Bounds();
            Accroches(joueur, camera);
            cage.SetMinMax(new Vector3(-17.6f, 9.8f, -4.4f), new Vector3(-11.4f, 14f, 1.6f));
            Ambiance ambiance = Image(feu, camera, cage);
            Regler(ambiance);
            Cendres(camera.transform, 9f);
            Orage orage = CreerOrage();
            Sons sons = Interface(joueur, file, ambiance, ville.position + Vector3.up * 20f, Vues());
            sons.Orager(Son("pluie"), Enumerable.Range(0, 3).Select(i => Son("tonnerre_" + i)).ToArray(), Son("chaines"), new[] { new Vector3(8f, 3f, 0f), new Vector3(-31f, 20f, 0f), new Vector3(-17f, 17f, 3f), new Vector3(-5f, 1f, -15f) }, new Vector2(DistanceVille + 60f, DistanceVille - 60f));
            orage.Preparer(ambiance, sons, new[] { Eclair(-24f, 760f, 11), Eclair(18f, 900f, 23), Eclair(112f, 820f, 37), Eclair(-75f, 700f, 41) });
            Pluie(ambiance);
            Fermer(scene, file);
        }

        /// <summary>Le dieu : maillage fin à l'écran, maillage simplifié pour l'ombre et les collisions. Rend la collision fine, qui ne sert qu'à poser les textes.</summary>
        static MeshCollider Colosse()
        {
            Transform dieu = Poser("dieu", Decor), choc = Poser("dieu_choc", Decor);
            foreach (MeshRenderer r in choc.GetComponentsInChildren<MeshRenderer>())
            {
                r.sharedMaterial = Matieres.Trouver("roche");
                r.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                r.gameObject.AddComponent<MeshCollider>();
            }
            return dieu.GetComponentsInChildren<MeshRenderer>().First(r => r.name.StartsWith("Dieu")).gameObject.AddComponent<MeshCollider>();
        }

        /// <summary>Démons de la rage : ils tiennent aux parois de la poitrine ouverte et regardent passer. L'un d'eux remonte vers la voûte quand on entre.</summary>
        static void Accroches(Joueur joueur, Camera camera)
        {
            Vector3 P(float x, float y, float z) => new Vector3(x, y, z);
            Quaternion Tient(Vector3 normale, Vector3 tete) => Quaternion.LookRotation(Vector3.ProjectOnPlane(tete, normale), normale);
            Presence.Etape Niche(Presence.Fin fin, float seuil) => new Presence.Etape { clip = "Niche", fin = fin, seuil = seuil, phase = fin == Presence.Fin.Clip ? -1f : 0f, son = Creatures.Son("rage_niche"), boucle = true };
            var guet = new Presence.Etape { clip = "Guet", fin = Presence.Fin.Clip, phase = -1f, son = Creatures.Son("rage_guet") };
            Vector3[] montee = _r.passage, route = { Axe(-32f), Axe(-24f), Axe(-16f) };

            Vector3[] paroi = { P(-16.75f, 13.54f, -4.50f), P(-16.87f, 13.80f, -4.21f), P(-16.85f, 14.11f, -3.95f), P(-16.71f, 14.43f, -3.75f), P(-16.50f, 14.79f, -3.65f) };
            Quaternion[] poses = { Tient(P(.75f, -.39f, .54f), P(-.33f, .49f, .81f)), Tient(P(.78f, -.52f, .35f), P(.03f, .60f, .80f)), Tient(P(.70f, -.60f, .39f), P(.26f, .72f, .65f)), Tient(P(.58f, -.74f, .34f), P(.56f, .66f, .50f)), Tient(P(.38f, -.84f, .39f), P(.80f, .51f, .32f)) };
            var grimpe = new Presence.Etape { clip = "Grimpe", fin = Presence.Fin.Trajet, trajet = paroi, poses = poses, vitesse = 0.5f, fondu = 0.2f, phase = -1f, son = Creatures.Son("rage_grimpe"), boucle = true };
            Presence.Etape repos = Niche(Presence.Fin.Clip, 0f);
            repos.fondu = 0.3f;
            Accroche("ouest", paroi[0], poses[0], 3, montee, Niche(Presence.Fin.Proche, 5.5f), guet, grimpe, repos);
            Accroche("voute", P(-14.71f, 15.77f, -2.34f), Tient(P(-.13f, -.99f, .05f), P(.96f, -.12f, .24f)), 0, montee, Niche(Presence.Fin.Proche, 6.3f), guet);
            Accroche("epaule", P(-17.48f, 15.59f, -5.60f), Tient(P(.40f, .19f, -.90f), P(.85f, .29f, .44f)), 0, route, Niche(Presence.Fin.Nord, -30f), guet);
            Accroche("bord", P(-11.02f, 14.63f, -1.81f), Tient(P(.52f, -.29f, -.81f), P(.83f, .39f, .39f)), 0, route, Niche(Presence.Fin.Nord, -20f), guet);

            void Accroche(string nom, Vector3 place, Quaternion pose, int retour, Vector3[] trajet, params Presence.Etape[] etapes)
                => Creatures.Poser("Rage " + nom, "Rage", joueur, camera, place, pose, 20f, 0.8f).Regler(etapes, retour, new Vector2(-50f, 20f), 0.6f, trajet);
        }

        /// <summary>Un forgeron resté au fond de la cage, assis contre la paroi.</summary>
        static Transform Forgeron()
        {
            Poser("siege", Decor, 0.22f).position = _r.forgeron.p;
            return Figurer("forgeron", "Forgeron", _r.forgeron.p, Tourne(_r.forgeron.d), 0.22f);
        }

        /// <summary>Retire les collines de la ville que le terrain du lieu remplace, et enterre le pied de celles qui restent.</summary>
        public static void Raser(Transform ville, string nom)
        {
            const float limite = -300f, crete = -225f, enfoui = 14f;
            MeshFilter f = ville.GetComponentsInChildren<MeshFilter>().First(m => m.name.StartsWith("Ville|"));
            Mesh copie = UnityEngine.Object.Instantiate(f.sharedMesh);
            Vector3[] v = copie.vertices;
            Color32[] c = copie.colors32;
            bool Colline(int i) => c[i].g > 217 && v[i].z < -150f;
            var garde = new List<int>();
            int[] t = copie.triangles;
            for (int i = 0; i < t.Length; i += 3)
                if (!(Colline(t[i]) && v[t[i]].z < limite)) garde.AddRange(new[] { t[i], t[i + 1], t[i + 2] });
            for (int i = 0; i < v.Length; i++)
                if (Colline(i) && v[i].z < crete) v[i].y -= enfoui;
            copie.vertices = v;
            copie.SetTriangles(garde, 0);
            copie.RecalculateBounds();
            f.sharedMesh = Garder(copie, nom);
        }

        static float Terre(Vector3 p)
        {
            foreach (RaycastHit h in Physics.RaycastAll(new Vector3(p.x, 80f, p.z), Vector3.down, 160f, 1))
                if (h.collider.name.StartsWith("Terrain")) return h.point.y;
            return 0f;
        }

        static void Limites()
        {
            const float droite = 24f, gauche = 20f, bas = 6f, haut = 14f, pas = 8f;
            const int entree = 5; // rang du bord ou le sentier quitte les abords de la route
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            Vector3 Cote(float z, float ecart)
            {
                Vector3 d = Axe(z + 1f) - Axe(z - 1f);
                return Axe(z) + new Vector3(d.z, 0f, -d.x).normalized * ecart;
            }
            void Ligne(IEnumerable<Vector3> points)
            {
                Vector3[] p = points.Select(q => new Vector3(q.x, Terre(q), q.z)).ToArray();
                for (int i = 0; i + 1 < p.Length; i++) Cloison(racine, p[i], p[i + 1], bas, haut);
            }
            var est = new List<Vector3>();
            for (float z = -80f; z <= 98f; z += pas) est.Add(Cote(z, droite));
            var sud = new List<Vector3> { Cote(-80f, droite) };
            for (float z = -80f; z <= -30f; z += pas) sud.Add(Cote(z, -gauche));
            sud.AddRange(new[] { new Vector3(-22f, 0f, -26f), new Vector3(-22f, 0f, -8f), new Vector3(-19f, 0f, -2f), new Vector3(-12f, 0f, 12f), new Vector3(-9f, 0f, 24f), _r.bords[1].p[entree] });
            var nord = new List<Vector3> { _r.bords[0].p[entree], new Vector3(-14f, 0f, 50f) };
            for (float z = 58f; z <= 98f; z += pas) nord.Add(Cote(z, -gauche));
            nord.Add(Cote(98f, droite));
            Ligne(est);
            Ligne(sud);
            Ligne(nord);

            // Sentier : parois a hauteur d'homme, qui suivent la pente.
            for (int k = 0; k < _r.bords.Length; k++)
            {
                Vector3[] p = _r.bords[k].p;
                for (int i = k < 2 ? entree : 0; i + 1 < p.Length; i++) Cloison(racine, p[i], p[i + 1], 1f, 2.6f);
            }
            foreach (Garde g in _r.murs) Cloison(racine, g.a, g.b, 0f, g.h);
        }

        static void Regler(Ambiance a)
        {
            a.Jour = a.Renvoi = Color.black;
            Vector3 sol = _r.passage[^1] + new Vector3(-0.75f, 0f, 0.35f);
            Lanterne(a, new Vector3(sol.x, Hauteur(sol.x, sol.z, sol.y + 0.6f), sol.z), false);
            Veiller(a, _r.forgeron.p, _r.forgeron.d, -1f);
            a.Haut = new Color(0.34f, 0.385f, 0.47f);
            a.Bas = new Color(0.15f, 0.142f, 0.145f);
            a.Lueur = new Color(0.26f, 0.105f, 0.045f);
            a.Brume = new Color(0.032f, 0.037f, 0.047f);
            a.BrumeFeu = new Color(0.2f, 0.088f, 0.044f);
            a.Densite = 0.0085f;
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = a.Pluie = 1f;
            a.ForceVent = 1.5f;
        }

        static void CacherTextes(MeshCollider peau)
        {
            foreach (Borne b in _r.bornes)
            {
                Encrer("appel", b.planche, b.normale, b.haut, 0.47f, 0.376f, 0.92f, 6);
                Indice("appel", b.planche, b.normale, new Vector3(0.52f, 0.42f, 0.1f), Quaternion.LookRotation(b.normale, b.haut));
            }
            Stele();
            Epee();
            Lange();
            Paume();
            Chaine();
            Cage(peau);
            Sommet();
        }

        static void Stele()
        {
            Plan s = _r.stele;
            Encrer("stele", s.c, s.n, s.u, 1.42f, 2.48f, 0.95f, 12);
            Trouvaille t = Indice("stele", s.c + Vector3.down * 0.5f, s.n, new Vector3(1.5f, 2.6f, 0.4f), Quaternion.LookRotation(s.n));
            Vector3 devant = s.c + s.n * 1.7f;
            Finir(t, new[] { Axe(s.c.z - 8f) }, new Vector3(devant.x, Hauteur(devant.x, devant.z, 3f), devant.z));
        }

        /// <summary>Papier glissé dans le fourreau de l'épée, côté route.</summary>
        static void Epee()
        {
            const float reduction = 0.62f, sorti = 0.075f;
            Fourreau f = _r.fourreau;
            Vector3 n = -f.n;
            Transform papier = Billet("brasmar", f.bouche + f.axe * 0.002f + n * 0.004f, n, f.large, 0.6f);
            papier.localScale = Vector3.one * reduction;
            Trouvaille t = Indice("brasmar", f.bouche + f.axe * 0.03f, n, new Vector3(0.3f, 0.34f, 0.3f), Quaternion.identity, "papier");
            t.Cacher("Sortir le papier", papier, f.axe * sorti, Vector3.zero, 1.2f);
            Essayer(t, Axe(f.bouche.z - 6f));
        }

        static void Lange()
        {
            Plan l = _r.lange;
            Encrer("berceuse", l.c, l.n, l.u, 0.5f, 0.5f, 0.95f, 16);
            Trouvaille t = Indice("berceuse", l.c, l.n, new Vector3(0.7f, 0.74f, 0.14f), Quaternion.LookRotation(l.n));
            Essayer(t, Axe(-6f));
        }

        static void Paume()
        {
            Vector3 p = _r.paume, versArrivee = new Vector3(0.05f, 0f, -1f).normalized;
            if (!Physics.Raycast(p + Vector3.up * 1.5f, Vector3.down, out RaycastHit h, 4f, 1)) throw new InvalidOperationException("Paume introuvable");
            Trouvaille t = Depot("aimee", h.point, h.normal, versArrivee, 0.6f);
            Vector3 place = p + versArrivee * 1.15f;
            Finir(t, new[] { new Vector3(4.4f, Hauteur(4.4f, -12f, 5f), -12f), new Vector3(6.6f, Hauteur(6.6f, -8.2f, 5f), -8.2f) }, new Vector3(place.x, Hauteur(place.x, place.z, 6f), place.z));
        }

        /// <summary>Prière nouée à un maillon, au bord du sentier.</summary>
        static void Chaine()
        {
            Vector3 c = _r.priere.c;
            Vector3 pres = _r.sentier.OrderBy(s => (s - c).sqrMagnitude).First();
            Vector3 vers = Vector3.ProjectOnPlane(pres - c, Vector3.up).normalized;
            Billet("uzhrael", c + vers * 0.09f + Vector3.down * 0.02f, (vers + Vector3.up * 0.25f).normalized, Vector3.up, 0.6f).localScale = Vector3.one * 1.5f;
            Trouvaille t = Indice("uzhrael", c, vers, new Vector3(0.42f, 0.42f, 0.42f), Quaternion.LookRotation(vers));
            Vector3[] montee = _r.sentier.TakeWhile(s => s != pres).Reverse().Take(3).Reverse().ToArray();
            Vector3 place = pres - vers * 0.7f;
            Finir(t, montee, new Vector3(place.x, Hauteur(place.x, place.z, pres.y + 2f), place.z));
        }

        /// <summary>Aveu gravé au fond de la poitrine, en haut de l'échafaudage.</summary>
        static void Cage(MeshCollider peau)
        {
            Vector3 d = (_r.aveu.vise - _r.aveu.de).normalized;
            if (!peau.Raycast(new Ray(_r.aveu.de, d), out RaycastHit h, 6f)) throw new InvalidOperationException("Fond de la cage introuvable");
            Encrer("aveu", h.point + Vector3.up * 0.12f, -d, Vector3.up, 0.95f, 0.95f, 0.95f, 32);
            Trouvaille t = Indice("aveu", h.point, -d, new Vector3(1f, 1f, 0.5f), Quaternion.LookRotation(-d));
            Vector3 fin = _r.passage[^1], bout = h.point - d * 1.5f;
            Finir(t, _r.passage, new Vector3(bout.x, Hauteur(bout.x, bout.z, fin.y + 0.8f), bout.z));
        }

        static void Sommet()
        {
            Plan s = _r.sommet;
            Encrer("sommet", s.c, s.n, s.u, 0.72f, 0.72f, 0.9f, 16);
            Trouvaille t = Indice("sommet", s.c, s.n, new Vector3(0.9f, 1.2f, 0.4f), Quaternion.LookRotation(s.n));
            Vector3 devant = s.c + Vector3.ProjectOnPlane(s.n, Vector3.up).normalized * 1.3f;
            Finir(t, _r.sentier.Skip(_r.sentier.Length - 4).ToArray(), new Vector3(devant.x, Hauteur(devant.x, devant.z, s.c.y + 1f), devant.z));
        }

        /// <summary>Trait de foudre brisé par déplacements successifs du milieu, tourné vers l'arrivée du lieu.</summary>
        static Transform Eclair(float azimut, float distance, int graine)
        {
            const float sommet = 470f, demi = 15f;
            var alea = new System.Random(graine);
            var sommets = new List<Vector3>();
            var uv = new List<Vector2>();
            var teintes = new List<Color>();
            var tri = new List<int>();
            float Hasard() => (float)alea.NextDouble() * 2f - 1f;
            void Trait(Vector2 a, Vector2 b, float force, float ecart, int rang)
            {
                var p = new List<Vector2> { a, b };
                for (int k = 0; k < 6; k++, ecart *= 0.54f)
                    for (int i = p.Count - 1; i > 0; i--) p.Insert(i, (p[i] + p[i - 1]) * 0.5f + Vector2.right * (Hasard() * ecart));
                int debut = sommets.Count;
                for (int i = 0; i < p.Count; i++)
                {
                    float t = i / (p.Count - 1f), l = demi * (rang == 0 ? 1f : 0.6f), fondu = Mathf.Clamp01(t * 6f) * (rang == 0 ? 1f : 1f - t);
                    foreach (int c in new[] { -1, 1 })
                    {
                        sommets.Add(new Vector3(p[i].x + c * l, p[i].y, 0f));
                        uv.Add(new Vector2(c, fondu));
                        teintes.Add(new Color(force, 0f, 0f));
                    }
                    if (i > 0) { int s = debut + i * 2; tri.AddRange(new[] { s - 2, s, s - 1, s - 1, s, s + 1 }); }
                }
                if (rang > 0) return;
                for (int k = 0; k < 4; k++)
                {
                    Vector2 o = p[(int)(p.Count * (0.2f + 0.16f * k))];
                    float cote = Mathf.Sign(Hasard());
                    Trait(o, o + new Vector2(cote * (50f + 60f * Mathf.Abs(Hasard())), -70f - 70f * Mathf.Abs(Hasard())), force * 0.35f, 16f, 1);
                }
            }
            Trait(new Vector2(Hasard() * 70f, sommet), new Vector2(0f, -30f), 1f, 62f, 0);
            var m = new Mesh { name = "Foudre " + graine };
            m.SetVertices(sommets);
            m.SetUVs(0, uv);
            m.SetColors(teintes);
            m.SetTriangles(tri, 0);
            m.RecalculateBounds();
            Quaternion q = Quaternion.Euler(0f, azimut, 0f);
            Transform o = Feuillet("Foudre " + graine, Garder(m, "Foudre " + graine), "foudre");
            o.SetPositionAndRotation(q * Vector3.forward * distance, q);
            return o;
        }

        static Transform Feuillet(string nom, Mesh m, string matiere)
        {
            var o = new GameObject(nom, typeof(MeshFilter), typeof(MeshRenderer));
            o.GetComponent<MeshFilter>().sharedMesh = m;
            var r = o.GetComponent<MeshRenderer>();
            r.sharedMaterial = Matieres.Trouver(matiere);
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.lightProbeUsage = LightProbeUsage.Off;
            return o.transform;
        }

        /// <summary>Un carré par graine : les quatre coins portent la même position aléatoire, que le shader déploie.</summary>
        static Mesh Semis(string nom, int nombre, int graine)
        {
            var alea = new System.Random(graine);
            var sommets = new List<Vector3>();
            var uv = new List<Vector2>();
            var tri = new List<int>();
            for (int k = 0; k < nombre; k++)
            {
                var g = new Vector3((float)alea.NextDouble(), (float)alea.NextDouble(), (float)alea.NextDouble());
                int s = sommets.Count;
                foreach (Vector2 c in new[] { Vector2.zero, Vector2.right, Vector2.up, Vector2.one }) { sommets.Add(g); uv.Add(c); }
                tri.AddRange(new[] { s, s + 2, s + 1, s + 1, s + 2, s + 3 });
            }
            var m = new Mesh { name = nom };
            m.SetVertices(sommets);
            m.SetUVs(0, uv);
            m.SetTriangles(tri, 0);
            m.bounds = new Bounds(Vector3.zero, Vector3.one * 4000f);
            return Garder(m, nom);
        }

        /// <summary>Averse autour de la caméra, et carte des abris qui l'arrêtent.</summary>
        static void Pluie(Ambiance ambiance)
        {
            const float maille = 0.3f;
            var coin = new Vector2(-54f, -90f);
            var taille = new Vector2(96f, 201f);
            int l = Mathf.RoundToInt(taille.x / maille), h = Mathf.RoundToInt(taille.y / maille);
            var hauteurs = new float[l * h];
            for (int j = 0; j < h; j++)
                for (int i = 0; i < l; i++)
                    hauteurs[j * l + i] = Physics.Raycast(new Vector3(coin.x + (i + 0.5f) * maille, 90f, coin.y + (j + 0.5f) * maille), Vector3.down, out RaycastHit c, 160f, 1) ? c.point.y + 0.03f : -50f;
            var t = new Texture2D(l, h, TextureFormat.RFloat, false, true) { name = "Abris du Pic", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            t.SetPixelData(hauteurs, 0);
            t.Apply(false, false);
            string chemin = Produits + "Abris du Pic.asset";
            AssetDatabase.DeleteAsset(chemin);
            AssetDatabase.CreateAsset(t, chemin);
            ambiance.Abriter(t, new Vector4(coin.x, coin.y, 1f / taille.x, 1f / taille.y));

            Feuillet("Pluie", Semis("Pluie", Gouttes, 77), "pluie");
            Feuillet("Eclats", Semis("Eclats", Eclats, 78), "eclat");
        }

        static Essais.Vue[] Vues()
        {
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage, bool eclair = false) => new Essais.Vue { nom = nom, position = Axe(z) + Vector3.right * ecart + Vector3.up * 0.1f, lacet = Cap(z) + lacet, tangage = tangage, eclair = eclair };
            Essais.Vue Vers(string nom, Vector3 pied, Vector3 cible)
            {
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Vector3 cage = _r.passage[^1], haut = _r.sentier[^1], mi = _r.sentier[8];
            return new[]
            {
                Route("p01_depart", -74f, 0f, 0f, -4f), Route("p02_route", -50f, -0.8f, -10f, -10f), Vers("p03_stele", Axe(-43f), _r.stele.c), Vers("p04_epee", Axe(-24f), _r.fourreau.bouche),
                Route("p05_colosse", -22f, 1.5f, -28f, -24f), Vers("p06_paume", Axe(-9f), _r.paume), Vers("p07_abri", Axe(-1.5f) + Vector3.left, _r.lange.c), Vers("p08_echafaudage", Axe(-19f), cage),
                Vers("p09_cage", cage, _r.aveu.vise), Vers("p10_forgeron", _r.passage[^2], _r.forgeron.p + Vector3.up * 0.7f), Route("p11_nord", 24f, 0.5f, 0f, -4f), Vers("p23_rage_montee", _r.passage[^4], new Vector3(-15f, 14.5f, -3.5f)), Vers("p24_rage_cage", cage, new Vector3(-16.7f, 13.9f, -4.3f)), Vers("p25_rage_voute", cage, new Vector3(-14.7f, 15.4f, -2.4f)), Vers("p26_rage_epaule", _r.passage[^5], new Vector3(-17.4f, 15.6f, -5.6f)),
                Vers("p12_dos", Axe(44f), new Vector3(-14f, 22f, 2f)),
                Route("p21_file", -30f, 1.2f, 180f, 0f), Vers("p13_sentier", mi, _r.sentier[11] + Vector3.up * 1.5f), Vers("p22_priere", _r.sentier.OrderBy(s => (s - _r.priere.c).sqrMagnitude).First(), _r.priere.c), Vers("p14_sommet", haut, _r.sommet.c), Vers("p15_vue", haut, new Vector3(434f, 60f, 193f)), Route("p16_ville", 62f, 0f, 40f, -6f), Route("p17_sortie", 84f, 0f, 0f, -4f),
                Route("p18_eclair", -58f, 0f, 0f, -12f, true), Route("p19_eclair_dieu", -20f, 1.5f, -32f, -26f, true), Route("p20_file", 6f, 2.6f, 200f, 0f)
            };
        }
    }
}
