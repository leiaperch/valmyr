using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Valmyr.Edition
{
    /// <summary>Pipeline URP, qualité unique et identité de l'application. Rejouable : les assets existants sont mis à jour.</summary>
    public static class Reglages
    {
        const string Dossier = "Assets/_Project/Reglages";
        const string CheminPipeline = Dossier + "/Valmyr_URP.asset";
        const string CheminRendu = Dossier + "/Valmyr_Rendu.asset";
        public const float EchelleDepart = 0.75f;

        public static void Appliquer()
        {
            UniversalRenderPipelineAsset pipeline = Pipeline();
            GraphicsSettings.defaultRenderPipeline = pipeline;
            for (int i = QualitySettings.names.Length - 1; i >= 0; i--)
            {
                QualitySettings.SetQualityLevel(i, false);
                QualitySettings.renderPipeline = pipeline;
                QualitySettings.vSyncCount = 1;
                QualitySettings.skinWeights = SkinWeights.TwoBones;
                QualitySettings.lodBias = 1.5f;
            }
            PlayerSettings.companyName = "Altaxia";
            PlayerSettings.productName = "Valmyr";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.runInBackground = true;
            PlayerSettings.enableFrameTimingStats = true;
            PlayerSettings.SplashScreen.show = false;
            EntreesNouvelles();
            AssetDatabase.SaveAssets();
            Debug.Log("[Valmyr] Réglages appliqués, pipeline " + GraphicsSettings.currentRenderPipeline);
        }

        static UniversalRenderPipelineAsset Pipeline()
        {
            var rendu = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(CheminRendu);
            if (rendu == null)
            {
                rendu = ScriptableObject.CreateInstance<UniversalRendererData>();
                AssetDatabase.CreateAsset(rendu, CheminRendu);
                ResourceReloader.ReloadAllNullIn(rendu, UniversalRenderPipelineAsset.packagePath);
                rendu.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>("Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            }
            rendu.renderingMode = RenderingMode.Forward;
            EditorUtility.SetDirty(rendu);

            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(CheminPipeline);
            if (pipeline == null)
            {
                pipeline = UniversalRenderPipelineAsset.Create(rendu);
                AssetDatabase.CreateAsset(pipeline, CheminPipeline);
            }
            pipeline.supportsHDR = true;
            pipeline.msaaSampleCount = 1;
            pipeline.renderScale = EchelleDepart;
            pipeline.upscalingFilter = UpscalingFilterSelection.FSR;
            pipeline.supportsCameraDepthTexture = false;
            pipeline.supportsCameraOpaqueTexture = false;
            pipeline.shadowDistance = 42f;
            pipeline.shadowCascadeCount = 2;
            pipeline.cascade2Split = 0.3f;
            pipeline.maxAdditionalLightsCount = 4;
            var so = new SerializedObject(pipeline);
            Ecrire(so, "m_MainLightShadowmapResolution", 2048);
            Ecrire(so, "m_AdditionalLightsRenderingMode", (int)LightRenderingMode.PerPixel);
            Ecrire(so, "m_AdditionalLightShadowsSupported", 1);
            Ecrire(so, "m_AdditionalLightsShadowmapResolution", 1024);
            Ecrire(so, "m_SoftShadowsSupported", 1);
            Ecrire(so, "m_SupportsLightLayers", 1);
            so.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(pipeline);
            return pipeline;
        }

        static void Ecrire(SerializedObject so, string champ, int valeur)
        {
            SerializedProperty p = so.FindProperty(champ);
            if (p == null) { Debug.LogError("[Valmyr] Champ URP absent : " + champ); return; }
            if (p.propertyType == SerializedPropertyType.Boolean) p.boolValue = valeur != 0;
            else p.intValue = valeur;
        }

        /// <summary>1 = nouveau système d'entrées seul.</summary>
        static void EntreesNouvelles()
        {
            var so = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset")[0]);
            SerializedProperty p = so.FindProperty("activeInputHandler");
            if (p.intValue == 1) return;
            p.intValue = 1;
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
