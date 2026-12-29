using System.Linq;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Les mains du père : elles prennent les feuilles qu'il lit, s'appuient au sol au réveil, et deviennent spectrales de lieu en lieu.</summary>
    public sealed class Mains : MonoBehaviour
    {
        const float DureePrise = 0.7f, DureeRepos = 0.45f, Descente = 0.2f;
        static readonly int IdCiel = Shader.PropertyToID("_Ciel"), IdSpectre = Shader.PropertyToID("_Spectre");

        [SerializeField] Transform _lecture;
        [SerializeField] Transform _sol;
        [SerializeField] Vector3 _place;
        [SerializeField] Vector3 _centre;
        [SerializeField] Quaternion _pose = Quaternion.identity;
        [SerializeField] float _grossir = 1f;
        [Tooltip("Avancée vers le spectre à l'entrée du lieu, puis une fois tous ses textes trouvés")] [SerializeField] Vector2 _spectre;

        Transform _feuille;
        Vector3 _p, _e;
        Quaternion _r;
        float _k;
        bool _tenue;
        MaterialPropertyBlock _bloc;
        Trouvaille[] _textes;

        /// <summary>Valeur imposée par les essais, négative en jeu.</summary>
        public static float Impose { get; set; } = -1f;

        public bool Tient => _tenue && _k > 0.99f;

        public void Preparer(Transform lecture, Transform sol, Vector3 centre, Quaternion pose, float grossir, Vector2 spectre)
        {
            (_lecture, _sol, _centre, _pose, _grossir) = (lecture, sol, centre, pose, grossir);
            _place = lecture.localPosition;
            _spectre = spectre;
        }

        void Awake()
        {
            _bloc = new MaterialPropertyBlock();
            _textes = FindObjectsByType<Trouvaille>(FindObjectsSortMode.None);
            _lecture.gameObject.SetActive(false);
            if (_sol != null) _sol.gameObject.SetActive(false);
        }

        /// <summary>Prend la feuille là où elle est posée ; ciel : part de ciel visible à cet endroit.</summary>
        public void Prendre(Transform feuille, float ciel)
        {
            if (_feuille != null) Reposer();
            (_feuille, _p, _r, _e) = (feuille, feuille.position, feuille.rotation, feuille.localScale);
            Eclairer(_lecture, ciel);
            _lecture.gameObject.SetActive(true);
            _k = 0f;
            _tenue = true;
        }

        public void Lacher() => _tenue = false;

        /// <summary>Pose les mains au sol devant le joueur, le temps du réveil.</summary>
        public Transform Appuyer(Vector3 point, Quaternion rotation, float ciel)
        {
            _sol.SetParent(null);
            _sol.SetPositionAndRotation(point, rotation);
            Eclairer(_sol, ciel);
            _sol.gameObject.SetActive(true);
            return _sol;
        }

        float Spectre()
        {
            if (Impose >= 0f) return Impose;
            int lus = 0;
            foreach (Trouvaille t in _textes) if (Carnet.Trouves.Contains(t.Id)) lus++;
            return Mathf.Lerp(_spectre.x, _spectre.y, lus / (float)Mathf.Max(1, _textes.Length));
        }

        void Eclairer(Transform groupe, float ciel)
        {
            _bloc.SetFloat(IdCiel, ciel);
            _bloc.SetFloat(IdSpectre, Spectre());
            foreach (Renderer r in groupe.GetComponentsInChildren<Renderer>(true)) r.SetPropertyBlock(_bloc);
        }

        void LateUpdate()
        {
            if (_feuille == null) return;
            _k = Mathf.MoveTowards(_k, _tenue ? 1f : 0f, Time.unscaledDeltaTime / (_tenue ? DureePrise : DureeRepos));
            float s = Mathf.SmoothStep(0f, 1f, _k);
            _lecture.localPosition = _place + new Vector3(0f, -Descente * (1f - s), -0.4f * Descente * (1f - s));
            Vector3 tenue = _lecture.TransformPoint(_centre);
            _feuille.SetPositionAndRotation(Vector3.Lerp(_p, tenue, s), Quaternion.Slerp(_r, _lecture.rotation * _pose, s));
            _feuille.localScale = Vector3.Lerp(_e, Vector3.one * (_grossir * _lecture.localScale.x), s);
            if (_k <= 0f) Reposer();
        }

        void Reposer()
        {
            _feuille.SetPositionAndRotation(_p, _r);
            _feuille.localScale = _e;
            _feuille = null;
            _tenue = false;
            _lecture.gameObject.SetActive(false);
        }
    }
}
