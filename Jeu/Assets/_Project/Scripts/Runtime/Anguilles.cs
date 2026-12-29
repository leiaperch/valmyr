using UnityEngine;

namespace Valmyr
{
    /// <summary>Anguilles sorties de l'eau, qui rampent sur les planches vers la cité puis retombent.</summary>
    public sealed class Anguilles : MonoBehaviour
    {
        const float Lenteur = 0.09f, Chute = 0.5f, Fond = 0.7f, Regard = 0.12f;

        [SerializeField] Transform[] _corps;
        [SerializeField] Vector3[] _chemin;
        [SerializeField] float[] _avance, _ecart;

        public void Preparer(Transform[] corps, Vector3[] chemin, float[] avance, float[] ecart) => (_corps, _chemin, _avance, _ecart) = (corps, chemin, avance, ecart);

        void Update()
        {
            float longueur = _chemin.Length - 1;
            for (int i = 0; i < _corps.Length; i++)
            {
                _avance[i] = Mathf.Repeat(_avance[i] + Lenteur * _corps[i].localScale.x * Time.deltaTime, longueur);
                Vector3 p = Place(_avance[i], out Vector3 sens), cote = new Vector3(sens.z, 0f, -sens.x);
                float bout = Mathf.Min(_avance[i], longueur - _avance[i]);
                p += cote * _ecart[i];
                if (bout < Chute) p += Vector3.down * (Fond * (1f - bout / Chute));
                float ondule = Regard * Mathf.Sin(_avance[i] * 5f + i);
                _corps[i].SetPositionAndRotation(p, Quaternion.LookRotation(Vector3.Cross(sens + cote * ondule, Vector3.up)));
            }
        }

        Vector3 Place(float avance, out Vector3 sens)
        {
            int k = Mathf.Min((int)avance, _chemin.Length - 2);
            sens = (_chemin[k + 1] - _chemin[k]).normalized;
            return Vector3.Lerp(_chemin[k], _chemin[k + 1], avance - k);
        }
    }
}
