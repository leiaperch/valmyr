using UnityEngine;

namespace Valmyr
{
    /// <summary>Éclairs espacés, un seul éclat à la fois avec une reprise faible, puis le tonnerre après son délai.</summary>
    public sealed class Orage : MonoBehaviour
    {
        const float Duree = 0.95f, Son = 340f, ForceAttenuee = 0.22f, Premier = 7f;

        [SerializeField] Ambiance _ambiance;
        [SerializeField] Sons _sons;
        [SerializeField] Transform[] _traits;
        [Tooltip("Lumière au plus fort de l'éclair")] [ColorUsage(false, true)] [SerializeField] Color _couleur = new Color(1.15f, 1.35f, 1.75f);
        [Tooltip("Temps entre deux éclairs, en secondes")] [SerializeField] Vector2 _intervalle = new Vector2(10f, 22f);

        float _prochain = Premier, _depuis = Duree, _gronde = -1f, _distance;
        bool _fige;

        public void Preparer(Ambiance ambiance, Sons sons, Transform[] traits)
        {
            _ambiance = ambiance;
            _sons = sons;
            _traits = traits;
            Montrer(-1);
        }

        void Update()
        {
            if (_fige) return;
            float dt = Time.deltaTime;
            if (!Essais.EnCours) _prochain -= dt;
            if (_prochain <= 0f)
            {
                _prochain = Random.Range(_intervalle.x, _intervalle.y);
                Frapper(Random.Range(0, _traits.Length));
            }
            _depuis += dt;
            _ambiance.Eclair = _couleur * (Force(_depuis) * (Preferences.Eclairs ? 1f : ForceAttenuee));
            if (_depuis > Duree) Montrer(-1);
            if (_gronde < 0f) return;
            _gronde -= dt;
            if (_gronde < 0f) _sons.Tonner(_distance);
        }

        void Frapper(int i)
        {
            _depuis = 0f;
            Montrer(Preferences.Eclairs ? i : -1);
            Vector3 vers = _traits[i].position - _ambiance.Oeil;
            _distance = new Vector2(vers.x, vers.z).magnitude;
            _gronde = _distance / Son;
            _ambiance.VersEclair = (vers.normalized + Vector3.up * 0.55f).normalized;
        }

        /// <summary>Tient un éclair allumé pour une capture ; -1 l'éteint.</summary>
        public void Figer(int i)
        {
            _fige = i >= 0;
            if (_fige) Frapper(i);
            _gronde = -1f;
            _depuis = Duree;
            _ambiance.Eclair = _fige ? _couleur * 0.8f : Color.black;
            if (!_fige) Montrer(-1);
        }

        static float Force(float t)
        {
            float reprise = (t - 0.3f) / 0.09f;
            return t >= Duree ? 0f : Mathf.Clamp01(t / 0.04f) * (Mathf.Exp(-t / 0.11f) + 0.3f * Mathf.Exp(-reprise * reprise)) * Mathf.Clamp01((Duree - t) / 0.3f);
        }

        void Montrer(int i)
        {
            for (int k = 0; k < _traits.Length; k++)
                if (_traits[k].gameObject.activeSelf != (k == i)) _traits[k].gameObject.SetActive(k == i);
        }
    }
}
