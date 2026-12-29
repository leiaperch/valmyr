using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Valmyr.Edition
{
    /// <summary>Réglages d'import par convention de nom : normales, masques linéaires, modèles sans matériau ni animation parasite.</summary>
    public sealed class Imports : AssetPostprocessor
    {
        const string Racine = "Assets/_Project/Art/";
        const string Interface = "Assets/_Project/UI/", Anglaises = "Assets/_Project/Resources/Ecritures_en/";
        const int TailleDecor = 1024;

        public override uint GetVersion() => 6;

        void OnPreprocessTexture()
        {
            var importeur = (TextureImporter)assetImporter;
            string nom = assetPath.ToLowerInvariant();
            if (assetPath.StartsWith(Interface)) { Ecriture(importeur); return; }
            if (assetPath.StartsWith(Anglaises))
            {
                Ecriture(importeur);
                importeur.npotScale = TextureImporterNPOTScale.ToLarger; // Unity ne compresse une image avec mipmaps que si ses côtés sont des puissances de deux
                importeur.textureCompression = TextureImporterCompression.CompressedHQ;
                return;
            }
            if (!assetPath.StartsWith(Racine)) return;
            bool normale = nom.Contains("_nor_gl") || nom.EndsWith("_normal.png");
            if (nom.Contains("/ecritures/")) { Ecriture(importeur); return; }
            bool masque = nom.Contains("_arm_") || nom.EndsWith("_mask.png");
            importeur.textureType = normale ? TextureImporterType.NormalMap : TextureImporterType.Default;
            importeur.sRGBTexture = !normale && !masque;
            importeur.mipmapEnabled = true;
            importeur.streamingMipmaps = false;
            importeur.anisoLevel = nom.Contains("/textures/") ? 4 : 1;
            importeur.wrapMode = TextureWrapMode.Repeat;
            importeur.maxTextureSize = TailleDecor;
            importeur.textureCompression = TextureImporterCompression.CompressedHQ;
        }

        static void Ecriture(TextureImporter importeur)
        {
            importeur.alphaIsTransparency = true;
            importeur.wrapMode = TextureWrapMode.Clamp;
            importeur.anisoLevel = 8;
            importeur.npotScale = TextureImporterNPOTScale.None;
            importeur.maxTextureSize = 4096;
        }

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Racine) || assetPath.Contains("/Animations/") || assetPath.Contains("/Sources/")) return;
            var importeur = (ModelImporter)assetImporter;
            importeur.materialImportMode = ModelImporterMaterialImportMode.None;
            importeur.importBlendShapes = false;
            importeur.importCameras = false;
            importeur.importLights = false;
            importeur.bakeAxisConversion = true;
            if (assetPath.Contains("/Morts/")) { Mort(importeur); return; }
            if (assetPath.Contains("/Demons/")) { Demon(importeur); return; }
            importeur.animationType = ModelImporterAnimationType.None;
            importeur.importAnimation = false;
            importeur.isReadable = true;
        }

        static void Mort(ModelImporter importeur)
        {
            importeur.animationType = ModelImporterAnimationType.Generic;
            importeur.importAnimation = true;
            importeur.skinWeights = ModelImporterSkinWeights.Custom;
            importeur.maxBonesPerVertex = 2;
            importeur.animationCompression = ModelImporterAnimationCompression.Optimal;
            importeur.clipAnimations = new[] { Clip("Marche", 1, 55), Clip("Attente", 61, 181) };
        }

        static void Demon(ModelImporter importeur)
        {
            string modele = System.IO.Path.GetFileNameWithoutExtension(importeur.assetPath);
            bool anime = Creatures.Clips.ContainsKey(modele);
            importeur.importAnimation = anime;
            importeur.animationType = anime ? ModelImporterAnimationType.Generic : ModelImporterAnimationType.None;
            if (!anime) return;
            importeur.skinWeights = ModelImporterSkinWeights.Standard;
            importeur.animationCompression = ModelImporterAnimationCompression.Optimal;
            importeur.clipAnimations = Creatures.Clips[modele].Select(c => Clip(c.nom, c.debut, c.fin, modele, c.boucle)).ToArray();
        }

        static ModelImporterClipAnimation Clip(string nom, int debut, int fin, string prise = "Marche", bool boucle = true) => new ModelImporterClipAnimation
        {
            name = nom, takeName = prise, firstFrame = debut, lastFrame = fin, loopTime = boucle
        };
    }
}
