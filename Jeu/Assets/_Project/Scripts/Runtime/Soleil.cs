using UnityEngine;

namespace Valmyr
{
    /// <summary>Soleil bas d'un lieu : disque dans le ciel et carte de son ombre lointaine, lus par les shaders.</summary>
    [ExecuteAlways]
    public sealed class Soleil : MonoBehaviour
    {
        static readonly int IdSoleil = Shader.PropertyToID("_VSoleil"), IdOmbre = Shader.PropertyToID("_VOmbre"), IdCadre = Shader.PropertyToID("_VOmbreCadre"), IdVoile = Shader.PropertyToID("_VVoile");

        [Tooltip("Couleur du disque, au-delà de 1 pour l'éblouissement")] [ColorUsage(false, true)] public Color Couleur = new Color(3.6f, 0.42f, 0.05f);
        [Tooltip("Rayon apparent en degrés")] public float Rayon = 5f;
        [Tooltip("Fumée éclairée au-delà du plan, noire sans voile")] [ColorUsage(false, true)] public Color Voile = new Color(0.85f, 0.13f, 0.03f);
        [Tooltip("Position nord du plan où commence la fumée")] public float PlanVoile = -4f;
        [SerializeField] Texture2D _ombre;
        [SerializeField] Vector4 _cadre;

        public void Preparer(Texture2D ombre, Vector4 cadre) => (_ombre, _cadre) = (ombre, cadre);

        void OnEnable() => Poser();

        void OnValidate() => Poser();

        void Poser()
        {
            if (_ombre == null) return;
            Shader.SetGlobalVector(IdSoleil, new Vector4(Couleur.r, Couleur.g, Couleur.b, Rayon));
            Shader.SetGlobalVector(IdVoile, new Vector4(Voile.r, Voile.g, Voile.b, PlanVoile));
            Shader.SetGlobalTexture(IdOmbre, _ombre);
            Shader.SetGlobalVector(IdCadre, _cadre);
        }

        void OnDisable()
        {
            Shader.SetGlobalVector(IdSoleil, Vector4.zero);
            Shader.SetGlobalVector(IdCadre, Vector4.zero);
            Shader.SetGlobalVector(IdVoile, Vector4.zero);
        }
    }
}
