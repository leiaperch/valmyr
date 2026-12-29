using UnityEngine;

namespace Valmyr
{
    /// <summary>Démon de la faim qui remonte la file en flairant les morts, sans toucher personne. Il s'arrête sentir le joueur au passage, puis repart.</summary>
    public sealed class Flaireur : MonoBehaviour
    {
        public enum Humeur { Dort, Trotte, Flaire }

        const float VitesseRonde = 2.3f, VitesseClip = 3.2f, Tour = 300f, TourFlair = 140f, EntreHaltes = 13f, DureeFlair = 4f, PresFile = 3.4f, Regard = 10f;

        [SerializeField] Partie _partie;
        [SerializeField] Animator _anim;
        [SerializeField] SkinnedMeshRenderer[] _peaux;
        [SerializeField] AudioSource _voix;
        [SerializeField] AudioClip _flair, _course;
        [Tooltip("Ronde du démon, à côté de la file, du plus près de l'entrée au plus loin")] [SerializeField] Vector3[] _ronde;
        [Tooltip("Positions nord du joueur entre lesquelles il est dehors")] [SerializeField] Vector2 _veille;
        [SerializeField] float _taille = 1.8f;

        Transform _joueur;
        float _u, _age, _halte;
        int _sens = -1;
        bool _aFlaire;

        public Humeur Etat { get; private set; }

        public void Preparer(Partie partie, Animator anim, SkinnedMeshRenderer[] peaux, AudioSource voix, AudioClip flair, AudioClip course) => (_partie, _anim, _peaux, _voix, _flair, _course) = (partie, anim, peaux, voix, flair, course);

        public void Regler(Vector3[] ronde, Vector2 veille, float taille) => (_ronde, _veille, _taille) = (ronde, veille, taille);

        void Start()
        {
            _joueur = _partie.Joueur.transform;
            Coucher();
        }

        void Update()
        {
            float dt = Time.deltaTime;
            if (dt <= 0f) return;
            if (Etat == Humeur.Dort) { if (Dedans(0f)) Eveiller(); }
            else if (!Dedans(6f)) Coucher();
            _age += dt;
            if (Etat == Humeur.Trotte) Trotter(dt);
            else if (Etat == Humeur.Flaire) Flairer(dt);
        }

        bool Dedans(float marge) => _joueur.position.z > _veille.x - marge && _joueur.position.z < _veille.y + marge;

        void Eveiller()
        {
            Montrer(true);
            // Il arrive par le bout de la rue le plus éloigné du joueur.
            bool fin = (_joueur.position - _ronde[^1]).sqrMagnitude > (_joueur.position - _ronde[0]).sqrMagnitude;
            _u = fin ? _ronde.Length - 1.01f : 0f;
            _sens = fin ? -1 : 1;
            _halte = 0f;
            _aFlaire = false;
            transform.position = Rond(_u);
            Tourner(Rond(_u + _sens) - transform.position, 360f, 1f);
            Entrer(Humeur.Trotte);
        }

        void Coucher()
        {
            Montrer(false);
            _voix.Stop();
            Etat = Humeur.Dort;
        }

        void Montrer(bool oui)
        {
            _anim.enabled = oui;
            foreach (SkinnedMeshRenderer p in _peaux) p.enabled = oui;
        }

        void Entrer(Humeur h)
        {
            Etat = h;
            _age = 0f;
            bool va = h == Humeur.Trotte;
            _anim.speed = va ? VitesseRonde / (VitesseClip * _taille) : 1f;
            _anim.CrossFadeInFixedTime(va ? "File" : "Leve", 0.2f, 0, 0f);
            _voix.pitch = va ? 0.65f : 1f;
            (_voix.clip, _voix.loop) = (va ? _course : _flair, va);
            _voix.Play();
        }

        Vector3 Rond(float u)
        {
            u = Mathf.Clamp(u, 0f, _ronde.Length - 1.001f);
            return Vector3.Lerp(_ronde[(int)u], _ronde[(int)u + 1], u - (int)u);
        }

        void Tourner(Vector3 sens, float tour, float dt)
        {
            sens.y = 0f;
            if (sens.sqrMagnitude > 1e-5f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(sens), tour * dt);
        }

        Vector3 VersJoueur => _joueur.position - transform.position;

        void Trotter(float dt)
        {
            _u += _sens * VitesseRonde * dt;
            _halte += VitesseRonde * dt;
            bool bout = _u <= 0f || _u >= _ronde.Length - 1.01f;
            if (bout) { _u = Mathf.Clamp(_u, 0f, _ronde.Length - 1.01f); _sens = -_sens; }
            Vector3 p = Rond(_u);
            Tourner(Rond(_u + _sens) - p, Tour, dt);
            transform.position = p;
            float d = VersJoueur.magnitude;
            if (d > PresFile * 2f) _aFlaire = false;
            bool croise = d < PresFile && !_aFlaire;
            if (!croise && !bout && _halte <= EntreHaltes) return;
            _aFlaire |= croise;
            _halte = 0f;
            Entrer(Humeur.Flaire);
        }

        void Flairer(float dt)
        {
            if (VersJoueur.magnitude < Regard) Tourner(VersJoueur, TourFlair, dt);
            if (_age >= DureeFlair) Entrer(Humeur.Trotte);
        }
    }
}
