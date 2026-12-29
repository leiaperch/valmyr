using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace Valmyr.Edition
{
    /// <summary>Crée ou met à jour les matériaux, un par nom de matière du décor.</summary>
    static class Matieres
    {
        const string Dossier = "Assets/_Project/Art/Matieres/";
        const string Textures = "Assets/_Project/Art/Textures/";
        static readonly Dictionary<string, Material> Cache = new Dictionary<string, Material>();

        const float GainChaux = 6f;
        // La copie d'écran que lit l'eau est prise après la file 2500 : une gravure noyée passe avant.
        const int AvantLEau = 2450;
        const float GainEntaille = 4f;
        static readonly Color[] Teintures = { new Color(0.48f, 0.43f, 0.40f), new Color(0.67f, 0.53f, 0.40f), new Color(0.38f, 0.40f, 0.38f), new Color(0.58f, 0.37f, 0.30f), new Color(0.64f, 0.61f, 0.54f) };

        struct Recette
        {
            public string Texture;
            public Color Teinte;
            public float Gris, Relief, Rugosite, Metal, Cendre, Lisere;
            public bool DeuxFaces;
        }

        static Recette R(string texture, float r, float v, float b, float gris = 0f, float relief = 1f, float rugosite = 1f, float metal = 0f, float cendre = 0.4f, float lisere = 0.3f, bool deuxFaces = false) =>
            new Recette { Texture = texture, Teinte = new Color(r, v, b), Gris = gris, Relief = relief, Rugosite = rugosite, Metal = metal, Cendre = cendre, Lisere = lisere, DeuxFaces = deuxFaces };

        static readonly Dictionary<string, Recette> Recettes = new Dictionary<string, Recette>
        {
            ["pierre"] = R("stone_block_wall", 4.4f, 5.2f, 5.6f, 0.6f, 1.3f),
            ["dalle"] = R("stone_floor", 0.73f, 0.8f, 0.9f, 0.5f, 1.1f, 0.9f),
            // Dalle taillée d'un bloc : le dallage photographié de « dalle » dessinerait des joints dans chaque pierre.
            ["pave"] = R("dark_rock_02", 3f, 3.05f, 3.2f, 0.6f, 0.9f, 0.85f),
            ["pierre claire"] = R("dark_rock_02", 5f, 5.2f, 5.2f, 0.6f, 1f),
            ["roche"] = R("dark_rock_02", 2.7f, 2.8f, 2.9f, 0.5f, 1.2f),
            ["gravats"] = R("gravel_ground_01", 0.7f, 0.68f, 0.66f, 0.4f, 1.2f),
            ["bois pale"] = R("weathered_planks", 2.3f, 2.2f, 2f, 0.3f, 1.2f, 0.95f),
            ["bois"] = R("weathered_planks", 1f, 0.98f, 0.92f, 0.3f, 1.2f, 0.95f),
            ["bardeau"] = R("weathered_planks", 1f, 1.05f, 1.1f, 0.7f, 1.2f, 1f, 0f, 0.6f, 0.6f),
            ["ecorce"] = R("weathered_planks", 0.75f, 0.72f, 0.7f, 0.6f, 1.4f, 1f, 0f, 0.3f, 0.8f),
            ["paille"] = R("paille", 0.73f, 0.71f, 0.73f, 0f, 1f, 1f, 0f, 0.1f, 0.6f, true),
            ["torchis"] = R("brown_mud_02", 2.6f, 2.5f, 2.4f, 0.55f, 0.9f, 1f, 0f, 0.1f),
            ["terre noire"] = R("brown_mud_02", 0.3f, 0.27f, 0.27f, 0.3f, 1.5f, 0.9f, 0f, 0f, 0.3f),
            ["terre cuite"] = R("poterie", 0.72f, 0.70f, 0.68f, 0f, 1f, 0.9f, 0f, 0.25f),
            ["cire"] = R("cire", 0.62f, 0.61f, 0.60f, 0f, 0.8f, 0.75f, 0f, 0.15f, 1f),
            ["cuir"] = R("cuir", 0.44f, 0.44f, 0.44f, 0f, 1f, 1f, 0f, 0.1f),
            ["cendre"] = R("brown_mud_02", 2f, 2f, 2f, 1f, 0.7f, 1f, 0f, 0.4f),
            ["charbon"] = R("burned_ground_01", 0.3f, 0.28f, 0.27f, 0.8f, 1.2f, 0.9f, 0f, 0.2f),
            ["fer"] = R("rusty_metal_04", 0.5f, 0.46f, 0.44f, 0.5f, 0.9f, 0.85f, 0.8f, 0.25f),
            ["laiton"] = R("rusty_metal_04", 1.1f, 0.8f, 0.42f, 0.5f, 0.6f, 0.6f, 0.9f, 0.1f),
            ["laiton vieux"] = R("rusty_metal_04", 0.95f, 0.72f, 0.42f, 0.45f, 0.9f, 0.8f, 0.8f, 0.15f, 0.4f),
            ["acier"] = R("armure", 0.62f, 0.59f, 0.56f, 0.3f, 1f, 1f, 0.75f, 0.35f, 0.4f),
            ["linge"] = R("jute", 1.75f, 1.75f, 1.8f, 0.8f, 0.45f, 1f, 0f, 0.15f, 0.8f, true),
            ["enduit"] = R("chaux", 1f, 0.97f, 0.9f, 0f, 1f, 1f, 0f, 0.1f),
            ["acier sombre"] = R("armure", 0.38f, 0.36f, 0.35f, 0.3f, 1.1f, 1.1f, 0.65f, 0.1f, 0.35f),
            ["litanie"] = R("litanie", 5.2f, 5.3f, 5.2f, 0.6f, 1f),
            ["bois brule"] = R("burned_ground_01", 0.34f, 0.31f, 0.3f, 0.8f, 1.3f, 0.9f, 0f, 0.25f),
            ["fer rouille"] = R("rusty_metal_04", 0.62f, 0.5f, 0.44f, 0.35f, 1.1f, 0.95f, 0.55f, 0f, 0.35f),
            ["fer demon"] = R("rusty_metal_04", 0.34f, 0.24f, 0.19f, 0.2f, 1.2f, 0.8f, 0.6f, 0f, 0.5f),
            ["cuivre"] = R("rusty_metal_04", 0.42f, 0.78f, 0.66f, 0.7f, 0.6f, 0.8f, 0.6f, 0.05f, 0.2f),
            ["laine"] = R("toison", 1.15f, 1.1f, 1f, 0.1f, 1f, 1f, 0f, 0.1f, 0.5f),
            ["couverture"] = R("couverture", 0.95f, 0.92f, 0.86f, 0f, 1.25f, 1f, 0f, 0.05f, 0.12f, true),
            ["couverture brune"] = R("couverture", 0.66f, 0.5f, 0.38f, 0f, 1.25f, 1f, 0f, 0.05f, 0.12f, true),
            ["couverture claire"] = R("couverture", 1.35f, 1.28f, 1.12f, 0f, 1.25f, 1f, 0f, 0.05f, 0.12f, true),
            ["capuche"] = R("poly_wool_herringbone", 0.455f, 0.38f, 0.325f, 0f, 1f, 1f, 0f, 0f, 0.1f, true),
            ["linceul demon"] = R("jute", 0.6f, 0.5f, 0.4f, 0f, 1.35f, 1f, 0f, 0.05f, 0.08f, true),
            ["jute"] = R("jute", 0.95f, 0.92f, 0.85f, 0f, 1.2f, 1f, 0f, 0f, 0.1f),
            ["robe passeur"] = R("lin", 0.5f, 0.5f, 0.54f, 0.1f, 0.9f, 1f, 0f, 0.25f, 0.6f, true),
            ["etole passeur"] = R("lin", 0.13f, 0.14f, 0.19f, 0.2f, 0.9f, 1f, 0f, 0.15f, 0.6f, true),
            ["robe primas"] = R("lin", 0.8f, 0.74f, 0.63f, 0.1f, 0.9f, 1f, 0f, 0.25f, 0.6f, true),
            ["etole primas"] = R("lin", 0.24f, 0.055f, 0.05f, 0.1f, 0.9f, 1f, 0f, 0.25f, 0.5f, true),
            ["chale"] = R("poly_wool_herringbone", 0.71f, 0.47f, 0.26f, 0f, 1f, 1f, 0f, 0.1f, 0.5f, true),
            ["lin"] = R("lin", 1.24f, 1.26f, 1.29f, 0f, 0.9f, 1f, 0f, 0.1f, 0.8f, true),
            ["poil"] = R("weathered_planks", 0.42f, 0.41f, 0.43f, 0.8f, 1.2f, 0.75f, 0f, 0f, 0.8f, true),
            ["toile"] = R("lin", 0.54f, 0.54f, 0.58f, 0.15f, 0.9f, 1f, 0f, 0.2f, 0.7f, true),
            ["toile brune"] = R("lin", 0.29f, 0.23f, 0.22f, 0f, 0.9f, 1f, 0f, 0.2f, 0.7f, true),
            ["laine brune"] = R("poly_wool_herringbone", 0.57f, 0.436f, 0.36f, 0f, 1f, 1f, 0f, 0.2f, 0.7f, true),
            ["cape"] = R("jute", 0.42f, 0.39f, 0.38f, 0.6f, 1.7f, 1f, 0f, 0.3f, 1.2f),
            ["bure"] = R("poly_wool_herringbone", 0.33f, 0.3f, 0.315f, 0f, 1f, 1f, 0f, 0.2f, 0.6f, true),
            ["etoffe"] = R("lin", 0.21f, 0.21f, 0.24f, 0.3f, 0.7f, 1f, 0f, 0.3f, 1.2f),
            ["chair morte"] = R("brown_mud_02", 2.1f, 1.95f, 1.85f, 0.55f, 0.8f, 0.68f, 0f, 0f, 0.35f),
            ["statue"] = R("chaux", 0.95f, 0.88f, 0.78f, 0.8f, 0.5f, 1f, 0f, 0.25f),
            ["statue suie"] = R("chaux", 0.36f, 0.32f, 0.29f, 0.8f, 0.7f, 1f, 0f, 0.35f),
            ["craie"] = R("chaux", 1.5f, 1.45f, 1.35f, 0.7f, 0.6f, 1f, 0f, 0f, 0f, true),
            // Panneau peint du Primas : une seule image, tuile entière sur la planche.
            ["panneau couronne"] = R("panneau_couronne", 1.9f, 1.8f, 1.65f, 0f, 1.2f, 1f, 0f, 0f, 0.2f),
            ["pain"] = R("pain", 0.47f, 0.50f, 0.49f, 0f, 0.8f, 1f, 0f, 0.15f, 0.3f),
            ["papier"] = R("parchemin", 1.23f, 1.25f, 1.31f, 0f, 0.6f, 1f, 0f, 0f)
        };

        public static Material Trouver(string nom)
        {
            if (Cache.TryGetValue(nom, out Material m) && m != null) return m;
            return Cache[nom] = Creer(nom);
        }

        static Material Creer(string nom)
        {
            switch (nom)
            {
                case "sol": return Sol("sol", false);
                case "sol pic": return Sol("sol pic", true);
                case "chair": return Chair();
                case "dieu": return Dieu(nom);
                case "demon": return Demon(nom, 2f);
                case "chemise malade": return Chemise(nom);
                case "demon malade": return Demon(nom, 1.1f);
                case "demon brule": return Demon(nom, 0.62f, 0.62f);
                case "viande demon": return Demon(nom, 0.75f);
                case "demon uzhrael": return Demon(nom, 1.35f, 0.8f, 0f, new Color(3f, 0.62f, 0.1f));
                case "demon vorhuna": return Demon(nom, 1.5f, 1.05f, 0.3f);
                case "main": return Main(nom, "dark_rock_02/dark_rock_02", 9f, 0.35f, 0.35f, 0.62f, 0f, 0.2f, 1f);
                case "manche": return Main(nom, "poly_wool_herringbone/poly_wool_herringbone", 7f, 0.3f, 0.9f, 0.95f, 0f, 0.5f, 0.8f);
                case "etain": return Main(nom, "dark_rock_02/dark_rock_02", 12f, 0.3f, 0.15f, 0.34f, 1f, 0f, 0f);
                case "eau": return Fichier(nom, "Valmyr/Eau");
                case "marais": return Marais(nom, new Vector3(1.15f, 4.6f, 5.6f), new Vector3(0.021f, 0.0055f, 0.0045f), 0.34f, 0.3f);
                case "eau cuve": return Marais(nom, new Vector3(1.6f, 9f, 11f), new Vector3(0.075f, 0.008f, 0.006f), 0.12f, 0.05f);
                case "anguille": return Fichier(nom, "Valmyr/Anguille");
                case "pluie": return Fichier(nom, "Valmyr/Pluie");
                case "eclat": return Fichier(nom, "Valmyr/Eclat");
                case "foudre": return Fichier(nom, "Valmyr/Foudre");
                case "herbe": return Fichier(nom, "Valmyr/Herbe");
                case "ble": return Ble(nom);
                case "ble epi": return Epi(nom);
                case "ble touffe": return Touffe(nom);
                case "silhouette": return Bruite(nom, "Valmyr/Ville");
                case "brasier": return Bruite(nom, "Valmyr/Brasier");
                case "braise": return Bruite(nom, "Valmyr/Braise");
                case "jour": return Jour(nom);
                case "fumee": return Fumee(nom, 80f, 5f, 0.32f, 1f);
                case "nappe": return Fumee(nom, 150f, 2f, 0.6f, 0.8f);
                case "colonne": return Fumee(nom, 210f, 9f, 0.2f, 1f);
                case "verre": return Fichier(nom, "Valmyr/Verre");
                case "flamme": return Fichier(nom, "Valmyr/Flamme");
            }
            if (nom.StartsWith("cinder ")) return Depouille(nom, nom.Substring(7));
            if (nom.StartsWith("corps ")) return Corps(nom, nom.Substring(6), true);
            if (nom.StartsWith("mort ")) return Corps(nom, nom.Substring(5), false);
            if (nom.StartsWith("etoffe mort")) return Etoffe(nom, Teintures[nom[nom.Length - 1] - 'A']);
            if (nom == "ballot mort") return Etoffe(nom, new Color(0.36f, 0.31f, 0.26f));
            return Decor(nom, Recettes[nom], true);
        }

        static Material Decor(string nom, Recette r, bool cuit)
        {
            Material m = Fichier(nom, "Valmyr/Decor");
            string t = Textures + r.Texture + "/" + r.Texture;
            m.SetTexture("_BaseMap", Image(t + "_diff_2k.jpg"));
            m.SetTexture("_Normale", Image(t + "_nor_gl_2k.jpg"));
            m.SetTexture("_Masque", Image(t + "_arm_2k.jpg"));
            m.SetVector("_Teinte", r.Teinte);
            Regler(m, r, cuit);
            m.SetFloat("_Macro", r.Texture == "armure" ? 0.8f : 0f);
            m.SetFloat("_Rouille", nom == "acier" ? 0.9f : 0f);
            return m;
        }

        /// <summary>Laine usée des marcheurs, terreuse vers le bas.</summary>
        /// <summary>Toile de malade : le sang séché est peint dans les sommets, là où le dos a cédé.</summary>
        static Material Chemise(string nom)
        {
            Material m = Decor(nom, Recettes["linceul demon"], false);
            m.SetVector("_Teinte", new Color(1.5f, 1.36f, 1.16f));
            m.SetTextureScale("_BaseMap", Vector2.one * 3f);
            m.SetFloat("_Gris", 0.45f);
            m.SetFloat("_Relief", 0.7f);
            m.SetFloat("_Sang", 1f);
            m.SetFloat("_Rebond", 0f);
            return m;
        }

        static Material Etoffe(string nom, Color teinture)
        {
            Material m = Decor(nom, Recettes["cape"], false);
            m.SetFloat("_Face", 0f); // la cape des marcheurs est une seule nappe
            m.SetVector("_Teinte", teinture);
            m.SetTextureScale("_BaseMap", Vector2.one * 2.6f);
            m.SetFloat("_Terre", 0.85f);
            m.SetFloat("_Cendre", 0.5f);
            return m;
        }

        static void Regler(Material m, Recette r, bool cuit)
        {
            m.SetFloat("_Gris", r.Gris);
            m.SetFloat("_Relief", r.Relief);
            m.SetFloat("_Rugosite", r.Rugosite);
            m.SetFloat("_Metal", r.Metal);
            m.SetFloat("_Cendre", r.Cendre);
            m.SetFloat("_Lisere", r.Lisere);
            m.SetFloat("_Cuit", cuit ? 1f : 0f);
            m.SetFloat("_Face", r.DeuxFaces ? 0f : 2f);
            m.enableInstancing = true;
            EditorUtility.SetDirty(m);
        }

        static Material Corps(string nom, string echo, bool cuit)
        {
            Material m = Fichier(nom, "Valmyr/Decor");
            m.SetTexture("_BaseMap", Image("Assets/_Project/Art/Morts/" + echo + "_Mort.png"));
            m.SetVector("_Teinte", new Color(0.62f, 0.6f, 0.58f));
            Regler(m, new Recette { Gris = 0.4f, Relief = 0f, Rugosite = 0.9f, Cendre = 0.35f, Lisere = 1.1f }, cuit);
            return m;
        }

        /// <summary>Accessoire venu de Cinder Reach, avec son masque HDRP.</summary>
        public static Material Accessoire(string nom, float r, float v, float b, float gris)
        {
            Material m = Fichier(nom, "Valmyr/Decor");
            string t = "Assets/_Project/Art/Modeles/" + nom;
            m.SetTexture("_BaseMap", Image(t + "_Color.png"));
            m.SetTexture("_Normale", Image(t + "_Normal.png"));
            m.SetTexture("_Masque", Image(t + "_Mask.png"));
            m.SetVector("_Teinte", new Color(r, v, b));
            Regler(m, new Recette { Gris = gris, Relief = 1f, Rugosite = 1f, Metal = 0.7f, Cendre = 0.35f, Lisere = 0.4f }, false);
            m.SetFloat("_HDRP", 1f);
            return m;
        }

        /// <summary>Pièce du marché ou du colosse de Cinder Reach, fondue dans un décor cuit.</summary>
        static Material Depouille(string nom, string piece)
        {
            string fichier = piece == "Stall" || piece == "Merchant" ? "StallMerchant_" + piece : piece.StartsWith("Prop") ? piece : "Colossus" + piece;
            Material m = Accessoire(fichier, 1f, 0.98f, 0.95f, 0.2f);
            m.SetFloat("_Cuit", 1f);
            return m;
        }

        /// <summary>Peau du dieu : roche fine en trois projections, sans coutures d'UV.</summary>
        /// <summary>Peau, laine et étain du père : la teinte vient des sommets.</summary>
        static Material Main(string nom, string grain, float pas, float contraste, float relief, float rugosite, float metal, float lisere, float part)
        {
            Material m = Fichier(nom, "Valmyr/Main");
            m.SetTexture("_Grain", Image(Textures + grain + "_diff_2k.jpg"));
            m.SetTexture("_GrainN", Image(Textures + grain + "_nor_gl_2k.jpg"));
            foreach ((string p, float v) in new[] { ("_Pas", pas), ("_Contraste", contraste), ("_Relief", relief), ("_Rugosite", rugosite), ("_Metal", metal), ("_Lisere", lisere), ("_Part", part) }) m.SetFloat(p, v);
            return m;
        }

        static Material Chair()
        {
            Material m = Bruite("chair", "Valmyr/Chair");
            string peau = Textures + "brown_mud_02/brown_mud_02", grain = Textures + "dark_rock_02/dark_rock_02";
            m.SetTexture("_Peau", Image(peau + "_diff_2k.jpg"));
            m.SetTexture("_PeauN", Image(peau + "_nor_gl_2k.jpg"));
            m.SetTexture("_Grain", Image(grain + "_diff_2k.jpg"));
            m.SetTexture("_GrainN", Image(grain + "_nor_gl_2k.jpg"));
            m.SetVector("_Teinte", new Color(1.75f, 1.8f, 1.95f));
            return m;
        }

        /// <summary>Peau de Vorhuna couchée dans l'Ossarium, avec la braise au fond de ses crevasses.</summary>
        static Material Dieu(string nom)
        {
            Material m = Bruite(nom, "Valmyr/Dieu");
            m.SetTexture("_Peau", Image(Textures + "demon/peau_diff_1k.png"));
            m.SetTexture("_PeauR", Image(Textures + "demon/peau_arm_1k.png"));
            m.SetTexture("_Chair", Image(Textures + "demon/chair_diff_1k.png"));
            m.SetTexture("_ChairR", Image(Textures + "demon/chair_arm_1k.png"));
            return m;
        }

        static Material Demon(string nom, float chair, float peau = 1.15f, float bouts = 1f, Color lueur = default)
        {
            Material m = Bruite(nom, "Valmyr/Demon");
            m.SetVector("_Dose", new Vector4(peau, peau * 1.83f, chair, 1.7f));
            m.SetFloat("_Bouts", bouts);
            m.SetColor("_Lueur", lueur);
            m.SetTexture("_Peau", Image(Textures + "demon/peau_diff_1k.png"));
            m.SetTexture("_PeauR", Image(Textures + "demon/peau_arm_1k.png"));
            m.SetTexture("_Chair", Image(Textures + "demon/chair_diff_1k.png"));
            m.SetTexture("_ChairR", Image(Textures + "demon/chair_arm_1k.png"));
            return m;
        }

        static Material Sol(string nom, bool pentes)
        {
            Material m = Fichier(nom, "Valmyr/Sol");
            foreach ((string p, string t) in new[] { ("_Lande", "burned_ground_01"), ("_Route", "gravel_ground_01"), ("_Boue", "brown_mud_02") })
            {
                m.SetTexture(p, Image(Textures + t + "/" + t + "_diff_2k.jpg"));
                m.SetTexture(p + "N", Image(Textures + t + "/" + t + "_nor_gl_2k.jpg"));
            }
            m.SetTexture("_Bruit", Image(Textures + "bruit_mask.png"));
            m.SetTexture("_Roc", Image(Textures + "dark_rock_02/dark_rock_02_diff_2k.jpg"));
            m.SetTexture("_RocN", Image(Textures + "dark_rock_02/dark_rock_02_nor_gl_2k.jpg"));
            m.SetFloat("_Pentes", pentes ? 1f : 0f);
            if (pentes) m.EnableKeyword("_ROC"); else m.DisableKeyword("_ROC");
            return m;
        }

        static readonly string[] Claires = { "appel", "regle", "aveu", "moissons", "anguille", "dessous", "pelles" };

        public static Material Ecriture(string id, float force)
        {
            Material m = Fichier("encre " + id, "Valmyr/Encre");
            m.SetTexture("_BaseMap", Image("Assets/_Project/Art/Ecritures/" + id + ".png"));
            m.SetFloat("_Force", force);
            m.renderQueue = id == "gue" ? AvantLEau : -1;
            bool claire = System.Array.IndexOf(Claires, id) >= 0 || id.StartsWith("corde_") || id.StartsWith("main_");
            m.SetFloat("_De", (float)(claire ? UnityEngine.Rendering.BlendMode.DstColor : UnityEngine.Rendering.BlendMode.Zero));
            m.SetFloat("_Vers", (float)(claire ? UnityEngine.Rendering.BlendMode.One : UnityEngine.Rendering.BlendMode.SrcColor));
            // Chaux sur le bois, cuivre verdi sur la stèle, fer mis à nu par la pointe, reste de dorure dans la pierre des moissons ; de l'encre partout ailleurs.
            m.SetFloat("_Gain", id == "appel" ? GainChaux : id == "stele" ? 1f : id == "regle" ? 5f : id == "dessous" ? 3.5f : id == "aveu" ? 7f : id == "moissons" ? 20f : id == "anguille" || id == "pelles" ? GainEntaille : id == "berceuse" ? 0.5f : id.StartsWith("main_") ? 4.5f : id.StartsWith("corde_") ? GainEntaille : 0f);
            m.SetVector("_Couleur", id == "stele" ? new Color(0.16f, 0.36f, 0.3f) : id == "berceuse" ? new Color(0.75f, 0.12f, 0.12f) : id == "moissons" ? new Color(1f, 0.7f, 0.3f) : id.StartsWith("corde_") ? new Color(1f, 0.85f, 0.65f) : Color.white);
            return m;
        }

        public static Material Ciel(string nom = "ciel", float couvert = 0f, float noye = 0f)
        {
            Material m = Bruite(nom, "Valmyr/Ciel");
            m.SetFloat("_Couvert", couvert);
            m.SetFloat("_Noye", noye);
            return m;
        }

        static Material Bruite(string nom, string shader)
        {
            Material m = Fichier(nom, shader);
            m.SetTexture("_Bruit", Image(Textures + "bruit_mask.png"));
            return m;
        }

        /// <summary>Jour rouge du dehors, vu par les fentes de la grande porte.</summary>
        static Material Jour(string nom)
        {
            Material m = Bruite(nom, "Valmyr/Braise");
            m.SetVector("_Coeur", new Color(1.5f, 0.3f, 0.1f));
            m.SetVector("_Croute", new Color(0.75f, 0.12f, 0.04f));
            m.SetVector("_Reglage", new Vector4(0.03f, 0.02f, 0.75f, 0f));
            return m;
        }

        /// <summary>Eau rougeâtre : rouge en couche mince, noire en profondeur, couverte par endroits d'un film gras.</summary>
        static Material Marais(string nom, Vector3 absorption, Vector3 trouble, float couvert, float rides)
        {
            Material m = Bruite(nom, "Valmyr/Marais");
            m.SetVector("_Absorption", absorption);
            m.SetVector("_Trouble", trouble);
            m.SetFloat("_Couvert", couvert);
            m.SetFloat("_Rides", rides);
            return m;
        }

        static Material Fumee(string nom, float echelle, float vitesse, float portee, float densite)
        {
            Material m = Bruite(nom, "Valmyr/Fumee");
            m.SetFloat("_Echelle", echelle);
            m.SetFloat("_Vitesse", vitesse);
            m.SetFloat("_Portee", portee);
            m.SetFloat("_Dense", densite);
            return m;
        }

        /// <summary>Copie d'une étoffe qui se soulève au rythme d'un dormeur.</summary>
        public static Material Souffle(Material etoffe, float ampleur)
        {
            Material m = Fichier(etoffe.name + " qui respire", "Valmyr/Decor");
            m.CopyPropertiesFromMaterial(etoffe);
            m.SetFloat("_Souffle", ampleur);
            return m;
        }

        /// <summary>Silhouette dans la brume, qui se défait quand on l'approche.</summary>
        public static Material Apparition(Vector3 centre)
        {
            Material m = Bruite("apparition", "Valmyr/Apparition");
            m.SetVector("_Centre", centre);
            m.SetFloat("_Pres", 6f);
            m.SetFloat("_Ombre", 0.1f);
            m.SetFloat("_Voile", 0.55f);
            m.SetFloat("_Loin", 9f);
            return m;
        }

        public static Material Lointain() => Fichier("lointain", "Valmyr/Lointain");

        /// <summary>Touffe de blé dessinée, découpée par l'alpha et traversée par la lumière du matin.</summary>
        static Material Touffe(string nom)
        {
            const string chemin = Textures + "ble_touffe.png";
            var i = (TextureImporter)AssetImporter.GetAtPath(chemin);
            if (!i.mipMapsPreserveCoverage)
            {
                i.mipMapsPreserveCoverage = true;
                i.alphaTestReferenceValue = 0.38f;
                i.wrapMode = TextureWrapMode.Clamp;
                i.anisoLevel = 4;
                i.SaveAndReimport();
            }
            Material m = Fichier(nom, "Valmyr/Touffe");
            m.SetTexture("_BaseMap", Image(chemin));
            return m;
        }

        /// <summary>Blé mûr : l'herbe des champs, dorée.</summary>
        /// <summary>Blé en volume : même couleur que les tiges, éclairé selon sa forme.</summary>
        static Material Epi(string nom)
        {
            Material m = Ble(nom);
            m.SetFloat("_Modele", 1f);
            return m;
        }

        static Material Ble(string nom)
        {
            Material m = Fichier(nom, "Valmyr/Herbe");
            m.SetVector("_Pied", new Vector4(0.085f, 0.06f, 0.03f, 1f));
            m.SetVector("_Pointe", new Vector4(0.5f, 0.35f, 0.15f, 1f));
            return m;
        }

        public static Material Rais() => Fichier("rais", "Valmyr/Rais");

        /// <summary>Rayons au bord étalé, en mètres de part et d'autre.</summary>
        public static Material Rais(float etalement, float egal = 0.035f)
        {
            Material m = Fichier("rais etale" + (egal > 0.035f ? " " + Mathf.RoundToInt(egal * 1000f) : ""), "Valmyr/Rais");
            m.SetFloat("_Flou", etalement);
            m.SetFloat("_Egal", egal);
            return m;
        }

        /// <summary>Flammes vues par dessous : leur base se défait au lieu de former une ligne.</summary>
        public static Material BrasierDeVoute()
        {
            Material m = Bruite("brasier de voute", "Valmyr/Brasier");
            m.SetFloat("_Pied", 0.5f);
            return m;
        }

        /// <summary>Incendie vu à travers les vitraux du chœur : trois rideaux de flammes s'y additionnent.</summary>
        public static Material BrasierDAbside()
        {
            Material m = Bruite("brasier d'abside", "Valmyr/Brasier");
            m.SetVector("_Coeur", new Color(0.75f, 0.24f, 0.045f));
            m.SetVector("_Bord", new Color(0.72f, 0.115f, 0.014f));
            return m;
        }

        public static Material Flocon() => Fichier("flocon", "Valmyr/Flocon");

        static Texture2D Image(string chemin)
        {
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(chemin);
            if (t == null) Debug.LogError("[Valmyr] Image absente : " + chemin);
            return t;
        }

        static Material Fichier(string nom, string shader)
        {
            string chemin = Dossier + nom + ".mat";
            var s = Shader.Find(shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(chemin);
            if (m == null)
            {
                m = new Material(s);
                AssetDatabase.CreateAsset(m, chemin);
            }
            m.shader = s;
            EditorUtility.SetDirty(m);
            return m;
        }
    }
}
