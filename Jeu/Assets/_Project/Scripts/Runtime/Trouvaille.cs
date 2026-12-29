using System.Collections;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Un texte à découvrir, avec au besoin un geste qui le met au jour (dalle levée, vitre ouverte, offrandes écartées).</summary>
    public sealed class Trouvaille : MonoBehaviour
    {
        [SerializeField] string _id;
        [SerializeField] Transform _point;
        [SerializeField] string _geste;
        [SerializeField] Transform _mobile;
        [SerializeField] Vector3 _deplacement;
        [SerializeField] Vector3 _rotation;
        [SerializeField] float _duree = 1.1f;
        [SerializeField] AudioClip _son;
        [SerializeField] Transform _feuille;
        [SerializeField] float _ciel;

        public string Id => _id;
        public Transform Point => _point;
        public bool Ouverte { get; private set; }
        public bool EnMouvement { get; private set; }
        public AudioClip Son => _son;
        public Transform Feuille => _feuille;
        public float Ciel => _ciel;
        public string Verbe => Langue.Traduire(Ouverte ? "Lire" : _geste);

        void Awake() => Ouverte = _mobile == null;

        public void Preparer(string id, Transform point, AudioClip son)
        {
            _id = id;
            _point = point;
            _son = son;
        }

        /// <summary>Feuille volante que le joueur prend en main pour la lire.</summary>
        public void Joindre(Transform feuille, float ciel) => (_feuille, _ciel) = (feuille, ciel);

        public void Cacher(string geste, Transform mobile, Vector3 deplacement, Vector3 rotation, float duree)
        {
            _geste = geste;
            _mobile = mobile;
            _deplacement = deplacement;
            _rotation = rotation;
            _duree = duree;
        }

        public void Ouvrir()
        {
            if (!Ouverte && !EnMouvement) StartCoroutine(Bouger());
        }

        IEnumerator Bouger()
        {
            EnMouvement = true;
            Vector3 p = _mobile.localPosition;
            Quaternion r = _mobile.localRotation;
            for (float t = 0f; t < 1f;)
            {
                t = Mathf.Min(1f, t + Time.deltaTime / _duree);
                float k = Mathf.SmoothStep(0f, 1f, t);
                _mobile.localPosition = p + _deplacement * k;
                _mobile.localRotation = r * Quaternion.Euler(_rotation * k);
                yield return null;
            }
            EnMouvement = false;
            Ouverte = true;
        }
    }
}
