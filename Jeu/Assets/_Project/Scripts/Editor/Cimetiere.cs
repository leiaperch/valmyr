using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène du cimetière de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Cimetiere
    {
        // Le soleil touche l'horizon derrière la main ouverte : l'ombre des doigts traverse les tombes jusqu'à la crête.
        const float Azimut = -13f, Elevation = 12f, DistanceVille = 330f, Debut = -108f, Depart = -104f, Crete = -62f;

        static readonly string[] Solides =
        {
            "Terrain", "Rempart", "Tour_", "Tour", "Chatelet", "Contreforts", "Porte_vantaux", "Porte_guichet", "Dalles", "Passage", "Poterne", "Chapelle_murs", "Chapelle_assises", "Chapelle_debris", "Tombeaux", "Statue", "Autel", "Mobilier", "Tronc", "Livre",
            "Remise", "Charrette", "Tentes_toile", "Tentes_bois", "Steles", "Tertres", "Pierre", "Bornes", "Fosse_planches", "Foyers", "Linceuls"
        };
        static readonly string[] Murs = { "Rempart", "Tour", "Chatelet", "Contreforts", "Chapelle" };
        static readonly Vector3 ChapelleBas = new Vector3(-23f, -1f, 9.5f), ChapelleHaut = new Vector3(-13f, 7f, 16.5f);

        [Serializable] sealed class Plan { public Vector3 c, n, u; }
        [Serializable] sealed class Pose { public Vector3 p, n; }
        [Serializable] sealed class Abris { public Vector3[] lampes; public Plan ilvena; }
        [Serializable] sealed class Pan { public Vector3 a, b; public float h; }

        [Serializable] sealed class Reperes
        {
            public Pose arret, guichet, conte, aveu, chant, vorhuna;
            public Plan champ;
            public Abris tentes;
            public Vector3 denier, lampe, charniere;
            public Vector3[] axe, file;
            public Pan[] murs;
        }

        [Serializable] sealed class Os { public Vector3 a, b; public float r; }
        [Serializable] sealed class SolidesMains { public Os[] os; }

        // Le joueur a passé la chapelle du regard et voit la main entière quand elle se referme.
        const float SeuilMain = -22f;
        static readonly Quaternion Demi = Quaternion.Euler(0f, 180f, 0f);
        static readonly Vector2 Toujours = new Vector2(-1000f, 1000f);

        static Reperes _r;
        static Pistes _pistes;

        [MenuItem("Valmyr/Construire le cimetière")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_cimetiere.json"));
            Vector3 seuil = _r.file[_r.file.Length - 3];
            var scene = Ouvrir(new Lieu
            {
                Nom = "Le cimetière", Rang = 6, Scene = SceneCimetiere, Suivant = "Suies", Solides = Solides, Axe = _r.axe, DebutAxe = Debut, Depart = Depart, Sortie = 50f, Elevation = Elevation, Azimut = Azimut,
                Issue = new[] { seuil + Vector3.back * 5f, seuil }
            });

            Transform decor = Poser("cimetiere", Decor);
            Transform ville = Cite();
            Physics.SyncTransforms();
            Limites();
            SolidesDesMains();
            Material ciel = Matieres.Ciel("ciel cimetiere", 0.75f);
            ciel.SetVector("_Zenith", new Vector4(0.014f, 0.0065f, 0.0105f, 1f));
            ciel.SetVector("_Horizon", new Vector4(0.12f, 0.02f, 0.014f, 1f));
            ciel.SetVector("_Braise", new Vector4(1.15f, 0.15f, 0.03f, 1f));
            EditorUtility.SetDirty(ciel);
            Light feu = Feu(ciel, new Color(1f, 0.33f, 0.14f), 2.4f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            Vector3 d = Axe(Depart);
            _pistes = new Pistes(new Vector3(d.x, Hauteur(d.x, d.z), d.z));
            Debug.Log("[Valmyr] Cimetière : " + _pistes.Nombre + " cases atteintes à pied");
            CacherTextes(decor);
            Passeur(joueur);
            Physics.SyncTransforms();
            Mains(joueur, camera);
            FileDesMorts file = Morts(joueur, _r.file);
            var chapelle = new Bounds();
            chapelle.SetMinMax(ChapelleBas, ChapelleHaut);
            Ambiance ambiance = Image(feu, camera, chapelle);
            Regler(ambiance);
            // Les pierres n'ont pas de face arrière : le soleil, derrière le mur, passerait entre leurs bords. Après la lanterne, dont la carte d'ombre ne lit que les pièces en On.
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
                if (Murs.Any(r.name.StartsWith) && r.shadowCastingMode == ShadowCastingMode.On) r.shadowCastingMode = ShadowCastingMode.TwoSided;
            Cendres(camera.transform, 5f);
            Faubourgs.Couchant(camera, "ombre_cimetiere", "Ombre du cimetière");
            camera.transform.Find("Rais du soleil").GetComponent<MeshRenderer>().sharedMaterial = Matieres.Rais(1.3f);
            Sons sons = Interface(joueur, file, ambiance, ville.position, Vues());
            sons.Endormir(new[] { Son("dormeurs_0"), Son("dormeurs_1"), Son("dormeurs_2") }, _r.tentes.lampes);
            Fermer(scene, file);
        }

        static readonly Vector3 PlacePasseur = new Vector3(4.75f, 0f, 58.9f), RegardPasseur = new Vector3(-0.45f, 0f, -1f).normalized;

        /// <summary>Le Passeur qui comptait les entrées, assis à droite du guichet, face à ceux qui arrivent.</summary>
        static void Passeur(Joueur joueur)
        {
            Vector3 place = PlacePasseur, regard = RegardPasseur;
            place.y = Hauteur(place.x, place.z, _r.arret.p.y + 0.4f);
            Poser("siege", Decor, 0.5f).position = place;
            Parler(Figurer("passeur", "Passeur", place, Tourne(regard), 0.5f), "passeur", joueur, place + regard * 1.9f, VisageAssis);
        }

        static Transform Cite()
        {
            Transform ville = Poser("ville", Decor);
            ville.SetPositionAndRotation(Vector3.forward * DistanceVille + Vector3.up * 2f, Quaternion.identity);
            ville.localScale = new Vector3(0.8f, 0.95f, 0.8f);
            Pic.Raser(ville, "Ville vue du cimetière");
            return ville;
        }

        static void Regler(Ambiance a)
        {
            Veiller(a, PlacePasseur, RegardPasseur, -1f);
            a.Renvoi = Color.black;
            a.Jour = new Color(0.05f, 0.05f, 0.057f);
            a.Penombre = new Color(0.1f, 0.085f, 0.077f);
            a.GainInterieur = 0.95f;
            a.PorteeLampe = 4f;
            Lanterne(a, _r.lampe);
            a.Haut = new Color(0.72f, 0.78f, 1.02f);
            a.Bas = new Color(0.6f, 0.44f, 0.43f);
            a.Lueur = new Color(0.58f, 0.1f, 0.04f);
            a.Brume = new Color(0.036f, 0.018f, 0.023f);
            a.BrumeFeu = new Color(0.3f, 0.043f, 0.012f);
            a.Densite = 0.0045f;
            a.Nappes = new Vector4(0.4f, 0.12f, 0.4f, 0.3f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = 0.3f;
        }

        /// <summary>Les deux mains de Vorhuna. Leurs modèles sont déjà dans le repère du lieu.</summary>
        static void Mains(Joueur joueur, Camera camera)
        {
            Vector3 ouverte = new Vector3(-24f, 4f, 33f), fermee = new Vector3(24f, 6f, 12f);
            Presence.Etape Attente(float nord) => new Presence.Etape { clip = "Attente", fin = Presence.Fin.Nord, seuil = nord, phase = -1f, fondu = 1.2f, son = Creatures.Son("vorhuna_attente"), boucle = true };
            var serre = new Presence.Etape { clip = "Ferme", fin = Presence.Fin.Clip, phase = -1f, fondu = 1.2f, son = Creatures.Son("vorhuna_ferme") };
            var relache = new Presence.Etape { clip = "Ouvre", fin = Presence.Fin.Clip, phase = -1f, fondu = 0.3f, son = Creatures.Son("vorhuna_ouvre") };
            Vector3[] route = { Axe(-40f), Axe(-24f), Axe(-8f) };
            Creatures.Poser("Ouverte", "Ouverte", joueur, camera, Vector3.zero, Demi, 95f, 0.9f, null, ouverte).Regler(new[] { Attente(SeuilMain), serre, relache, Attente(1000f) }, 0, Toujours, 24f, route);
            Creatures.Poser("Fermee", "Fermee", joueur, camera, Vector3.zero, Demi, 40f, 0.7f, null, fermee).Regler(new[] { Attente(1000f) }, 0, Toujours, 18f, route);
        }

        /// <summary>Doigts et poignets arrêtent les pas ; posés avant le relevé des pistes, qui les contourne.</summary>
        static void SolidesDesMains()
        {
            var solides = JsonUtility.FromJson<SolidesMains>(File.ReadAllText(Art + "Decor/solides_mains.json"));
            foreach (Os s in solides.os)
            {
                var o = new GameObject("Main") { layer = 2 };
                o.transform.SetParent(Decor);
                o.transform.SetPositionAndRotation((s.a + s.b) * 0.5f, Quaternion.FromToRotation(Vector3.up, s.b - s.a));
                var c = o.AddComponent<CapsuleCollider>();
                (c.radius, c.height) = (s.r, Vector3.Distance(s.a, s.b) + 2f * s.r);
            }
        }

        static void Limites()
        {
            const float bas = 1f, haut = 9f, ecart = 1.6f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            foreach (Pan p in _r.murs) Cloison(racine, p.a, p.b, bas, haut);
            Vector3 fin = _r.file[_r.file.Length - 1];
            Cloison(racine, fin + Vector3.left * ecart, fin + Vector3.right * ecart, bas, haut);
        }

        static void CacherTextes(Transform decor)
        {
            // L'arrêt est un placard d'imprimeur : plus grand et moins allongé qu'une lettre.
            Billet("arret", _r.arret.p + _r.arret.n * 0.008f, _r.arret.n, Vector3.up, 0.4f).localScale = new Vector3(2.7f, 2.7f, 3.05f);
            Relier(Indice("arret", _r.arret.p, _r.arret.n, new Vector3(0.5f, 0.42f, 0.24f), Quaternion.LookRotation(_r.arret.n)));

            Encrer("pelles", _r.chant.p, _r.chant.n, Vector3.up, 0.72f, 0.96f, 1f, 18);
            Relier(Indice("pelles", _r.chant.p, _r.chant.n, new Vector3(0.8f, 1f, 0.2f), Quaternion.LookRotation(_r.chant.n)));

            APlat("roi", _r.conte.p, _r.conte.n, 0.5f);

            Plan t = _r.tentes.ilvena;
            Billet("est", t.c + t.n * 0.012f, t.n, -t.u, 0.6f).localScale = Vector3.one * 1.3f;
            Relier(Indice("est", t.c, t.n, new Vector3(0.44f, 0.34f, 0.24f), Quaternion.LookRotation(t.n)));

            APlat("racines", _r.vorhuna.p, _r.vorhuna.n, 0.5f);

            Billet("guichet", _r.guichet.p + _r.guichet.n * 0.02f, _r.guichet.n, new Vector3(0.12f, 1f, 0f), 0.45f).localScale = Vector3.one * 1.4f;
            Objet("objets", "Denier", _r.denier, Quaternion.identity, 0.6f);
            Relier(Indice("guichet", _r.guichet.p, _r.guichet.n, new Vector3(0.46f, 0.4f, 0.24f), Quaternion.LookRotation(_r.guichet.n)));

            Aveu(decor);

            t = _r.champ;
            Encrer("champ", t.c, t.n, t.u, 1.56f, 0.65f, 1f, 18);
            Relier(Indice("champ", t.c + Vector3.up * 0.05f, -t.u, new Vector3(1.6f, 0.24f, 0.8f), Quaternion.LookRotation(t.u)));
        }

        /// <summary>L'aveu dort au fond du tronc, sous les pièces : le couvercle se lève d'abord.</summary>
        static void Aveu(Transform decor)
        {
            const float ouverture = -102f, duree = 1.4f;
            Pose a = _r.aveu;
            Vector3 vers = Vector3.ProjectOnPlane(a.n, Vector3.up).normalized;
            Billet("passeur", a.p + Vector3.up * 0.005f, Vector3.up, -vers, 0.5f).localScale = Vector3.one * 1.25f;
            foreach (Vector2 e in new[] { new Vector2(0.13f, 0.09f), new Vector2(-0.15f, -0.08f), new Vector2(0.1f, -0.1f) })
                Objet("objets", "Denier", a.p + new Vector3(e.x, 0.017f, e.y), Quaternion.Euler(0f, e.x * 900f, 0f), 0.6f);
            var charniere = new GameObject("Couvercle du tronc").transform;
            charniere.SetParent(Indices);
            charniere.SetPositionAndRotation(_r.charniere, Quaternion.LookRotation(vers));
            foreach (MeshRenderer m in decor.GetComponentsInChildren<MeshRenderer>().Where(m => m.name.StartsWith("Couvercle")).ToArray()) m.transform.SetParent(charniere, true);
            Physics.SyncTransforms();
            Trouvaille t = Indice("passeur", a.p, vers, new Vector3(0.7f, 0.6f, 0.6f), Quaternion.LookRotation(-vers));
            t.Cacher("Ouvrir le tronc", charniere, Vector3.zero, new Vector3(ouverture, 0f, 0f), duree);
            Relier(t);
        }

        /// <summary>Feuille posée à plat, tournée vers celui qui arrive.</summary>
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

        static Essais.Vue[] Vues()
        {
            float Pied(float x, float z) => Hauteur(x, z, z < Crete + 30f ? 60f : 1.9f);
            Essais.Vue Route(string nom, float z, float ecart, float lacet, float tangage)
            {
                Vector3 p = Axe(z) + Vector3.right * ecart;
                return new Essais.Vue { nom = nom, position = new Vector3(p.x, Pied(p.x, p.z) + 0.1f, p.z), lacet = Cap(z) + lacet, tangage = tangage };
            }
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible)
            {
                var pied = new Vector3(x, Pied(x, z), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            Essais.Vue Devant(string nom, Vector3 c, Vector3 n, float recul) => Vers(nom, c.x + n.x * recul, c.z + n.z * recul, c);
            Vector3 poterne = _r.file[_r.file.Length - 10] + Vector3.up * 1.4f, tente = _r.tentes.lampes[3];
            return new[]
            {
                Route("g01_creux", Depart, 0f, 0f, -4f), Vers("g01b_arrivee", 1.4f, -80f, new Vector3(1f, 17f, 40f)), Route("g02_descente", Crete, 1f, 0f, -4f), Vers("g03_mains", 1f, -14f, new Vector3(-3f, 17f, 40f)), Vers("g04_sous_la_main", 9f, -9f, new Vector3(25f, 9f, 24f)),
                Vers("g05_tentes", 22f, 4f, tente), Vers("g06_porte", 2.6f, 43f, new Vector3(-0.6f, 9.5f, 61f)), Vers("g07_poterne", 24f, 47f, poterne + Vector3.up * 1.8f), Vers("g08_retour", 12f, 46f, new Vector3(-10f, 8f, 10f)), Vers("g09_chapelle", -6f, 8f, new Vector3(-16f, 3f, 13f)),
                Vers("g10_dedans", -14f, 12.6f, new Vector3(-21f, 1.6f, 13.4f)), Devant("g11_arret", _r.arret.p, _r.arret.n, 1.2f), Devant("g12_guichet", _r.guichet.p, _r.guichet.n, 1.2f), Devant("g13_remise", _r.chant.p, _r.chant.n, 1.6f), Devant("g14_est", _r.tentes.ilvena.c, _r.tentes.ilvena.n, 1.3f),
                Vers("g15_fosse", _r.vorhuna.p.x, 33f, _r.vorhuna.p), Devant("g16_pierre", _r.champ.c, -_r.champ.u, 1.5f), Vers("g17_seuil", 44f, 53f, poterne)
            };
        }
    }
}
