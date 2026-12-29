using UnityEngine;

namespace Valmyr
{
    /// <summary>Mains passées sous la grande porte : chaque groupe racle la pierre, se retire, puis revient.</summary>
    public sealed class Doigts : MonoBehaviour
    {
        const float Recul = 0.09f, Leve = 0.012f, Glisse = 0.025f, Periode = 7.3f, Raclement = 0.18f;

        [SerializeField] Transform[] _mains;

        public void Preparer(Transform[] mains) => _mains = mains;

        void Update()
        {
            for (int i = 0; i < _mains.Length; i++)
            {
                float t = Mathf.Repeat(Time.time / (Periode + i * 0.9f) + i * 0.37f, 1f);
                // Sortie lente, retrait bref : la main traîne vers la rue puis se dérobe.
                float dehors = Mathf.SmoothStep(0f, 1f, t / 0.75f) - Mathf.SmoothStep(0f, 1f, (t - 0.85f) / 0.15f);
                float racle = Mathf.Sin(Time.time * 5.1f + i * 1.7f) * Raclement * dehors;
                _mains[i].localPosition = new Vector3(Glisse * racle, Leve * Mathf.Max(0f, racle), -Recul * (1f - dehors));
            }
        }
    }
}
