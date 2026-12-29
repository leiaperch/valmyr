using UnityEngine;

namespace Valmyr
{
    /// <summary>Un mort de la file : marche, s'arrête devant un obstacle, tourne la tête vers lui.</summary>
    public sealed class Mort : MonoBehaviour
    {
        const float Contact = 0.85f, Degage = 1.5f, Retenue = 5f;
        const float Fondu = 0.6f, AngleTete = 68f, VitesseTete = 1.1f;
        static readonly int Marche = Animator.StringToHash("Marche");
        static readonly int Attente = Animator.StringToHash("Attente");

        [SerializeField] Animator _anim;
        [SerializeField] Transform _tete;
        [SerializeField] int _voie;
        [SerializeField] float _avance;
        [SerializeField] float _ecart;

        float _attention, _colle;
        Collider _corps;

        public int Voie => _voie;
        public float Avance { get => _avance; set => _avance = value; }
        public float Ecart => _ecart;
        public float Allure { get; private set; } = 1f;
        public float Bloque { get; set; }
        public bool Arrete { get; private set; }
        public bool Traverse => !_corps.enabled;

        public void Preparer(Animator anim, Transform tete, int voie, float avance, float ecart)
        {
            _anim = anim;
            _tete = tete;
            _voie = voie;
            _avance = avance;
            _ecart = ecart;
        }

        void Awake() => _corps = GetComponentInChildren<Collider>();

        /// <summary>Un mort resté collé au joueur se laisse traverser jusqu'à ce qu'ils se séparent.</summary>
        public void Ceder(float distance, float dt)
        {
            _colle = distance < Contact ? _colle + dt : 0f;
            if (_corps.enabled ? _colle > Retenue : distance > Degage) _corps.enabled = !_corps.enabled;
        }

        void Start()
        {
            _anim.Play(Marche, 0, Mathf.Repeat(_avance * 0.37f, 1f));
        }

        public void Marcher(bool avance, float dt)
        {
            Allure = Mathf.MoveTowards(Allure, avance ? 1f : 0f, dt / Fondu);
            if (avance == !Arrete) return;
            Arrete = !avance;
            _anim.CrossFadeInFixedTime(avance ? Marche : Attente, Fondu, 0);
        }

        /// <summary>À appeler après l'animation. regarde vaut vrai quand le joueur barre la route.</summary>
        public void TournerTete(Vector3 yeux, bool regarde, float dt)
        {
            _attention = Mathf.MoveTowards(_attention, regarde ? 1f : 0f, dt * VitesseTete);
            if (_attention <= 0f) return;
            Vector3 vers = yeux - _tete.position;
            Quaternion ecart = Quaternion.FromToRotation(Vector3.ProjectOnPlane(transform.forward, Vector3.up), vers);
            ecart = Quaternion.RotateTowards(Quaternion.identity, ecart, AngleTete);
            // la tete pend vers l'avant : elle se releve d'abord a l'horizontale
            _tete.rotation = Quaternion.Slerp(Quaternion.identity, ecart * Quaternion.AngleAxis(-24f, transform.right), Mathf.SmoothStep(0f, 1f, _attention)) * _tete.rotation;
        }
    }
}
