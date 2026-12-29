using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Valmyr
{
    /// <summary>Baisse ou remonte la définition interne pour tenir 60 images par seconde.</summary>
    public sealed class Finesse : MonoBehaviour
    {
        const float Trop = 13.2f, Large = 10.4f, Cran = 0.05f, Periode = 1.5f;
        static readonly float[] Plafonds = { 0.7f, 0.85f, 1f };
        const float Plancher = 0.5f;

        readonly FrameTiming[] _mesure = new FrameTiming[1];
        UniversalRenderPipelineAsset _pipeline;
        float _somme, _prochaine;
        int _nombre;

        public bool Figee { get; set; }
        public float Echelle => _pipeline.renderScale;

        void Start()
        {
            _pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            if (!Application.isEditor) _pipeline.renderScale = Mathf.Min(0.75f, Plafonds[Preferences.Qualite]);
        }

        void Update()
        {
            if (Figee || Application.isEditor) return;
            FrameTimingManager.CaptureFrameTimings();
            if (FrameTimingManager.GetLatestTimings(1, _mesure) == 1 && _mesure[0].gpuFrameTime > 0)
            {
                _somme += (float)_mesure[0].gpuFrameTime;
                _nombre++;
            }
            if (Time.unscaledTime < _prochaine || _nombre < 20) return;
            float gpu = _somme / _nombre, plafond = Plafonds[Mathf.Clamp(Preferences.Qualite, 0, 2)];
            float echelle = _pipeline.renderScale;
            if (gpu > Trop) echelle -= gpu > Trop * 1.35f ? Cran * 3f : Cran;
            else if (gpu < Large) echelle += Cran;
            echelle = Mathf.Clamp(echelle, Plancher, plafond);
            if (!Mathf.Approximately(echelle, _pipeline.renderScale)) _pipeline.renderScale = echelle;
            _somme = 0f;
            _nombre = 0;
            _prochaine = Time.unscaledTime + Periode;
        }
    }
}
