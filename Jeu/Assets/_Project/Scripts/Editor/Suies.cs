using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static Valmyr.Edition.Atelier;

namespace Valmyr.Edition
{
    /// <summary>Construit la scène des Suies de zéro à partir des fichiers de Art/. À relancer après tout changement de décor.</summary>
    public static class Suies
    {
        // Même soleil que la cuisson (cuire_suies.sh). Les places sur l'axe sont en mètres parcourus depuis la porte des morts.
        const float Azimut = -24f, Elevation = 12f, Depart = 5f, Parvis = 26f;

        static readonly string[] Maisons = { "Ra1", "Ra2", "Rb1", "Rb2", "Rb3", "Rc1", "Rc2", "Rc3", "Pe", "Pn", "Po1", "Po2", "Hosp", "Go0", "Go1", "Go2", "Go3", "Go4", "Go5", "Ge0", "Ge1", "Ge2", "Ge3", "Ge4", "Ge5", "V0", "V1", "V2" };
        static readonly string[] Pieces = { "_pierre", "_torchis", "_bois", "_portes", "_volets", "_dedans", "_Plancher" };
        static readonly string[] Solides = new[]
        {
            "Fond", "Sol_", "Rempart", "Porche", "Porte_vantaux", "Porte_barres", "Morts_", "Tonneaux", "Gravats", "Voisin_mur", "Voisin_noir", "Mobilier", "Paillasses", "Fontaine", "Lucerne", "Loge", "Hospice_vantaux", "Halle_", "Pont", "Fosse",
            "Lingotieres", "Machine", "Cath_portails", "Cath_portes", "Cath_dalles", "Cath_statues", "Cath_fonds", "Tete_casque", "Tete_visage"
        }.Concat(Maisons.SelectMany(m => Pieces.Select(p => m + p))).ToArray();
        static readonly string[] Murs = { "Rempart", "Porche", "Halle_dedans", "Halle_facade", "Halle_fond", "Cath_corps", "Cath_nef", "Cath_tour" };
        static readonly Vector3 HospiceBas = new Vector3(-24f, -0.5f, 83.2f), HospiceHaut = new Vector3(-16f, 2.95f, 92f), HalleBas = new Vector3(17.8f, -2.5f, 88.2f), HalleHaut = new Vector3(41.8f, 18.4f, 107.8f);
        static readonly Vector3 Table = new Vector3(-18f, 0.812f, 85.7f), Seuil = new Vector3(0f, 9f, 209f), Brasier = new Vector3(0f, 45f, 250f);

        [Serializable] sealed class Pose { public Vector3 p, n; }
        [Serializable] sealed class Pan { public Vector3 a, b; public float h; }
        [Serializable] sealed class Faite { public Vector3 nez; public int cote; public bool brule; }

        [Serializable] sealed class Reperes
        {
            public Pose coude;
            public Vector3 brique, fontaine, loge, calcidor, chanson, sabot, sabot_n, tete, bouche, fosse;
            public Vector3[] axe, file;
            public Pan[] murs;
            public Faite[] rue;
        }

        static Reperes _r;
        static Pistes _pistes;

        [MenuItem("Valmyr/Construire les Suies")]
        public static void Construire()
        {
            _r = JsonUtility.FromJson<Reperes>(File.ReadAllText(Art + "Decor/reperes_suies.json"));
            var scene = Ouvrir(new Lieu
            {
                Nom = "Les Suies", Rang = 7, Scene = SceneSuies, Suivant = "Mechanarium", Solides = Solides, Axe = _r.axe, DebutAxe = 0f, Depart = Depart, Sortie = 180f, Elevation = Elevation, Azimut = Azimut,
                Issue = new[] { Seuil + Vector3.back * 5f, Seuil }
            });

            Transform decor = Poser("suies", Decor);
            Transform tete = Poser("tete", Decor), cathedrale = Poser("cathedrale", Decor), doigts = Poser("doigts", Decor);
            Fumees(Poser("fumees_suies", Decor));
            foreach (MeshRenderer r in decor.GetComponentsInChildren<MeshRenderer>())
            {
                string nom = r.name.Split('|')[0];
                if (nom.StartsWith("Sol_") || nom.EndsWith("_Plancher")) r.gameObject.layer = Couches.Dalle;
                // La lanterne prend la place des bougies de la table.
                if (nom == "Cire" || nom == "Meches") UnityEngine.Object.DestroyImmediate(r.gameObject);
            }
            Physics.SyncTransforms();
            Limites();
            Material ciel = Matieres.Ciel("ciel suies", 0.75f);
            ciel.SetVector("_Zenith", new Vector4(0.014f, 0.0065f, 0.0105f, 1f));
            ciel.SetVector("_Horizon", new Vector4(0.12f, 0.02f, 0.014f, 1f));
            ciel.SetVector("_Braise", new Vector4(1.15f, 0.15f, 0.03f, 1f));
            EditorUtility.SetDirty(ciel);
            Light feu = Feu(ciel, new Color(1f, 0.33f, 0.14f), 2.4f);
            Joueur joueur = CreerJoueur(out Camera camera);
            Physics.SyncTransforms();
            Vector3 d = Axe(Depart);
            _pistes = new Pistes(Sol(d.x, d.z));
            Debug.Log("[Valmyr] Suies : " + _pistes.Nombre + " cases atteintes à pied");
            CacherTextes();
            Physics.SyncTransforms();
            new GameObject("Mains sous la porte").AddComponent<Doigts>().Preparer(doigts.GetComponentsInChildren<MeshRenderer>().Select(r => r.transform).ToArray());
            Sauteurs(joueur, camera);
            FileDesMorts file = Morts(joueur, _r.file);
            var hospice = new Bounds();
            hospice.SetMinMax(HospiceBas, HospiceHaut);
            Ambiance ambiance = Image(feu, camera, hospice);
            Regler(ambiance);
            // Les pierres n'ont pas de face arrière : le soleil passerait entre leurs bords. Après la lanterne, dont la carte d'ombre ne lit que les pièces en On.
            foreach (Transform t in new[] { decor, cathedrale })
                foreach (MeshRenderer r in t.GetComponentsInChildren<MeshRenderer>())
                    if (Murs.Any(r.name.StartsWith) && r.shadowCastingMode == ShadowCastingMode.On) r.shadowCastingMode = ShadowCastingMode.TwoSided;
            Cendres(camera.transform, 14f);
            Faubourgs.Couchant(camera, "ombre_suies", "Ombre des Suies");
            camera.transform.Find("Rais du soleil").GetComponent<MeshRenderer>().sharedMaterial = Matieres.Rais(1.3f);
            Sons sons = Interface(joueur, file, ambiance, Brasier, Vues());
            sons.Endormir(new[] { Son("malade_arret"), Son("dormeurs_1"), Son("chaines"), Son("feu_lointain") }, new[] { new Vector3(-3f, 0.5f, 62f), new Vector3(3.5f, 0.5f, 62f), _r.tete + Vector3.up * 5f, _r.fosse });
            Fermer(scene, file);
        }

        static void Fumees(Transform racine)
        {
            foreach (MeshRenderer r in racine.GetComponentsInChildren<MeshRenderer>()) r.shadowCastingMode = ShadowCastingMode.Off;
        }

        static void Regler(Ambiance a)
        {
            a.Renvoi = Color.black;
            // Le « jour » de la seconde salle est ici la lueur de la fosse de coulée.
            a.Nef.SetMinMax(HalleBas, HalleHaut);
            a.Puits = new Vector4(_r.fosse.x, _r.fosse.y + 1.6f, _r.fosse.z, 6f);
            a.Jour = new Color(0.75f, 0.17f, 0.045f);
            a.Penombre = new Color(0.09f, 0.072f, 0.062f);
            a.GainInterieur = 0.95f;
            a.PorteeLampe = 4f;
            Lanterne(a, Table + Vector3.forward * 0.36f, false);
            // Une chandelle sur le tonneau, au pied de l'ordonnance clouée.
            Chandelle(a, new Vector3(41.6f, Hauteur(41.6f, 85f, 1.2f), 85f), Suif * 0.75f, 1.7f);
            a.Haut = new Color(0.85f, 0.92f, 1.25f);
            a.Bas = new Color(0.8f, 0.55f, 0.52f);
            a.Lueur = new Color(1f, 0.2f, 0.08f);
            a.Brume = new Color(0.036f, 0.018f, 0.023f);
            a.BrumeFeu = new Color(0.3f, 0.043f, 0.012f);
            a.Densite = 0.004f;
            a.Nappes = new Vector4(0.4f, 0.12f, 0.4f, 0.3f);
            a.Bouts = new Vector4(-3000f, -2900f, 2900f, 3000f);
            a.Bancs = new Vector2(5000f, 6000f);
            a.Mouille = 0.7f;
            a.Brasier = new Vector4(0f, 212f, 12f, 74f);
        }

        static void Limites()
        {
            const float bas = 1f, haut = 9f;
            var racine = new GameObject("Limites").transform;
            racine.SetParent(Decor);
            foreach (Pan p in _r.murs) Cloison(racine, p.a, p.b, bas, haut);
            // Au ras de la façade : le feu tient la nef et les côtés des tours.
            Cloison(racine, Seuil + new Vector3(-Parvis, 0f, 2.5f), Seuil + new Vector3(Parvis, 0f, 2.5f), bas, haut);
        }

        /// <summary>Démons de la rage tapis sur les faîtes : à l'approche, ils sautent la rue devant l'incendie et passent derrière les toits.</summary>
        static void Sauteurs(Joueur joueur, Camera camera)
        {
            const float echelle = 2f, portee = 45f, volume = 0.9f, visage = 1f;
            // Bornes du vol dans le clip « Saut », en secondes.
            const float detente = 0.5f, reception = 1.22f, rampe = 0.06f, fleche = 1.5f;
            const int pas = 10;
            var allure = new AnimationCurve(new Keyframe(0f, 0f), new Keyframe(detente, 0f), new Keyframe(detente + rampe, 1f), new Keyframe(reception, 1f), new Keyframe(reception + rampe, 0f), new Keyframe(9f, 0f));
            float vol = reception - detente;

            void Saut(string nom, int de, int vers, float distance, Vector2 veille)
            {
                Vector3 a = _r.rue[de].nez, b = _r.rue[vers].nez, sens = Vector3.ProjectOnPlane(b - a, Vector3.up).normalized;
                Vector3[] arc = Enumerable.Range(1, pas).Select(i => Vector3.Lerp(a, b, i / (float)pas) + Vector3.up * (4f * fleche * (i / (float)pas) * (1f - i / (float)pas))).ToArray();
                float longueur = 0f;
                for (int i = 0; i < pas; i++) longueur += Vector3.Distance(i == 0 ? a : arc[i - 1], arc[i]);
                Vector3[] fuite = { b + sens * 1.2f + Vector3.down * 1.1f, b + sens * 5f + Vector3.down * 5.5f };
                var pente = new[] { Quaternion.LookRotation(fuite[1] - fuite[0]), Quaternion.LookRotation(fuite[1] - fuite[0]) };
                Creatures.Poser("Rage " + nom, "Rage", joueur, camera, a, Quaternion.LookRotation(sens), portee, volume).Regler(new[]
                {
                    new Presence.Etape { clip = "Niche", fin = Presence.Fin.Proche, seuil = distance, phase = -1f, son = Creatures.Son("rage_niche"), boucle = true },
                    new Presence.Etape { clip = "Saut", fin = Presence.Fin.Clip, phase = -1f, fondu = 0.15f, trajet = arc, vitesse = longueur / vol, allure = allure, tour = 50f, son = Creatures.Son("rage_guet") },
                    new Presence.Etape { clip = "Grimpe", fin = Presence.Fin.Trajet, phase = -1f, fondu = 0.2f, trajet = fuite, poses = pente, vitesse = 2.4f, son = Creatures.Son("rage_grimpe"), boucle = true }
                }, -1, veille, visage, Guet(a, distance));
                GameObject.Find("Rage " + nom).transform.localScale = Vector3.one * echelle;
            }

            // Quelques pas sur l'axe de la rue, jusqu'à la distance où le démon bondit.
            Vector3[] Guet(Vector3 perche, float distance)
            {
                const float elan = 6f, marge = 0.5f, pasGuet = 0.25f;
                float z = perche.z - distance;
                while (Vector3.Distance(new Vector3(0f, Hauteur(0f, z), z), perche) > distance) z += pasGuet;
                return new[] { new Vector3(0f, Hauteur(0f, z - elan), z - elan), new Vector3(0f, Hauteur(0f, z + marge), z + marge) };
            }

            Saut("du bas", 17, 0, 24f, new Vector2(60f, 135f));
            Saut("de la forge", 3, 20, 27f, new Vector2(60f, 145f));
            Saut("du milieu", 23, 7, 27f, new Vector2(85f, 165f));
            Saut("du haut", 28, 11, 28f, new Vector2(105f, 190f));
        }

        static void CacherTextes()
        {
            // L'ordonnance est clouée sur une planche de la porte condamnée : placard d'imprimeur.
            Vector3 n = _r.coude.n, p = Plaquer(_r.coude.p + Vector3.up * 1.42f, n);
            Billet("ordonnance", p + n * 0.012f, n, Vector3.up, 0.4f).localScale = new Vector3(2.7f, 2.7f, 3.05f);
            Relier(Indice("ordonnance", p, n, new Vector3(0.5f, 0.42f, 0.24f), Quaternion.LookRotation(n)));

            n = Vector3.forward;
            p = Plaquer(_r.chanson + Vector3.up * 0.3f, n);
            Encrer("fondeurs", p, n, Vector3.up, 1.2f, 1.6f, 1f, 18);
            Relier(Indice("fondeurs", p + Vector3.down * 0.25f, n, new Vector3(1.2f, 1.2f, 0.24f), Quaternion.LookRotation(n)));

            APlat("allumeur", Abattre(_r.loge), Vector3.back, 0.45f);

            // Le registre reste ouvert à la dernière page, sous la lanterne.
            Objet("objets", "Livre Pages", Table, Quaternion.LookRotation(Vector3.left), 0.6f).localScale = new Vector3(1.5f, 1f, 1.25f);
            APlat("hospice", Table + Vector3.up * 0.026f, Vector3.right, 0.6f);

            Voisin();

            n = Vector3.forward;
            p = Plaquer(_r.calcidor, n);
            Billet("calcidor", p + n * 0.012f, n, new Vector3(0.2f, 1f, 0f), 0.4f).localScale = Vector3.one * 1.25f;
            Relier(Indice("calcidor", p, n, new Vector3(0.42f, 0.4f, 0.24f), Quaternion.LookRotation(n)));

            Relier(Depot("sabot", Abattre(_r.sabot + Vector3.left * 0.04f), Vector3.up, _r.sabot_n, 0.55f));

            // Gravé sur une pierre renversée contre la colonne : on se penche par-dessus la margelle.
            const float tour = -0.5f, pente = 0.5f;
            var haut = new Vector3(-Mathf.Cos(tour), 0f, -Mathf.Sin(tour));
            p = Abattre(_r.fontaine);
            Encrer("fontaine", p, Vector3.up * Mathf.Cos(pente) - haut * Mathf.Sin(pente), haut * Mathf.Cos(pente) + Vector3.up * Mathf.Sin(pente), 0.84f, 0.35f, 1f, 14);
            Relier(Indice("fontaine", p - haut * 0.15f + Vector3.up * 0.3f, -haut, new Vector3(0.9f, 0.5f, 0.7f), Quaternion.LookRotation(haut)));
        }

        /// <summary>L'aveu du voisin, dans un trou du mur fermé par une pierre, avec ses deux sous.</summary>
        static void Voisin()
        {
            const float duree = 1.1f, retrait = 0.045f;
            Vector3 n = Vector3.right, fond = Plaquer(_r.brique, n), front = fond + n * 0.09f;
            Billet("voisin", fond + n * 0.014f, n, Vector3.up, 0.35f);
            foreach (float e in new[] { -0.09f, 0.1f }) Objet("objets", "Denier", new Vector3(fond.x + 0.04f, 1.113f, fond.z + e), Quaternion.Euler(0f, e * 900f, 0f), 0.4f);
            var charniere = new GameObject("Pierre descellée").transform;
            charniere.SetParent(Indices);
            charniere.position = front - n * retrait;
            Transform pierre = Objet("objets", "Dalle_cachette", charniere.position, Quaternion.LookRotation(Vector3.up, n), 0.45f);
            pierre.localScale = new Vector3(0.9f, 1.3f, 0.66f);
            pierre.SetParent(charniere, true);
            Trouvaille t = Indice("voisin", front, n, new Vector3(0.4f, 0.34f, 0.3f), Quaternion.LookRotation(n), "pierre");
            t.Cacher("Ôter la pierre", charniere, new Vector3(0.34f, -1.02f, 0f), new Vector3(0f, 0f, -76f), duree);
            Relier(t);
        }

        /// <summary>Point du mur le plus avancé derrière une feuille, pour qu'aucune planche ne la traverse.</summary>
        static Vector3 Plaquer(Vector3 p, Vector3 n)
        {
            const float recul = 1f, portee = 1.4f, demi = 0.06f;
            Vector3 cote = Vector3.Cross(Vector3.up, n) * demi, avance = Vector3.zero;
            float pres = float.MaxValue;
            foreach (Vector3 e in new[] { Vector3.zero, cote, -cote, Vector3.up * demi, Vector3.down * demi })
                if (Physics.Raycast(p + e + n * recul, -n, out RaycastHit choc, portee, 1) && choc.distance < pres) (pres, avance) = (choc.distance, p + n * (recul - choc.distance));
            if (pres > portee) throw new InvalidOperationException("Aucun mur derrière " + p.ToString("F2"));
            return avance;
        }

        static Vector3 Abattre(Vector3 p)
        {
            if (!Physics.Raycast(p + Vector3.up * 0.25f, Vector3.down, out RaycastHit choc, 0.6f, 1)) throw new InvalidOperationException("Aucun support sous " + p.ToString("F2"));
            return choc.point;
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
            Essais.Vue Vers(string nom, float x, float z, Vector3 cible, float depuis = 11f)
            {
                var pied = new Vector3(x, Hauteur(x, z, depuis), z);
                Vector3 a = Quaternion.LookRotation(cible - pied - Vector3.up * 1.62f).eulerAngles;
                return new Essais.Vue { nom = nom, position = pied + Vector3.up * 0.1f, lacet = a.y, tangage = a.x > 180f ? a.x - 360f : a.x };
            }
            const float ras = 1.9f;
            return new[]
            {
                Vers("h01_ruelle", 44f, 71.6f, new Vector3(43.6f, 2.6f, 86f), ras), Vers("h02_poterne", 43.6f, 75f, new Vector3(44.1f, 1.7f, 66f), ras), Vers("h03_fente", 36f, 84f, new Vector3(10f, 5f, 84.5f), ras), Vers("h04_porte", 1.5f, 85f, new Vector3(-0.4f, 5.4f, 61f), ras),
                Vers("h05_doigts", 1.2f, 64.4f, new Vector3(0.2f, 0.2f, 61.4f), ras), Vers("h06_grand_rue", 0.4f, 83f, new Vector3(0f, 25f, 170f), ras), Vers("h07_pied", 0f, 98f, new Vector3(0f, 22f, 150f)), Vers("h08_milieu", 0.6f, 132f, new Vector3(0f, 30f, 200f)), Vers("h09_haut", 0f, 168f, new Vector3(0f, 34f, 215f)),
                Vers("h10_parvis", 1f, 193f, new Vector3(0f, 32f, 215f)), Vers("h11_retour", 0f, 187f, new Vector3(0f, 9f, 61f)), Vers("h12_halle", 13.5f, 97f, new Vector3(30f, 6.6f, 98f), ras), Vers("h13_tete", 22f, 101f, _r.tete + Vector3.up * 0.6f, ras), Vers("h14_visage", 21.5f, 96.5f, new Vector3(29f, 5.6f, 98f), ras),
                Vers("h15_place", 11f, 84f, new Vector3(-6f, 2f, 82f), ras), Vers("h16_loge", -9.4f, 91f, new Vector3(-10.6f, 1.6f, 96f), ras), Vers("h17_hospice", -17f, 90f, new Vector3(-18.6f, 1f, 85.4f), ras), Vers("h18_hospice_rue", -11f, 87.6f, new Vector3(-17f, 1.6f, 87f), ras), Vers("h19_voisin", 30.5f, 80.6f, _r.brique, ras),
                Vers("h26_sabot_porte", 43.6f, 68.9f, new Vector3(44.7f, 0.3f, 67.6f), ras), Vers("h20_sabot", 3.7f, 157.4f, _r.sabot), Vers("h21_fontaine", -2.6f, 80.4f, _r.fontaine, ras), Vers("h22_chanson", 22.6f, 90.4f, _r.chanson, ras), Vers("h23_ordonnance", 42.2f, 84f, _r.coude.p + Vector3.up * 1.4f, ras), Vers("h24_calcidor", 37.2f, 94.2f, _r.calcidor, ras), Vers("h25_ruelle_b", 26f, 84.6f, new Vector3(44f, 1.8f, 83f), ras)
            };
        }
    }
}
