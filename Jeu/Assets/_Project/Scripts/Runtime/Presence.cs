using System;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Créature d'ambiance : enchaîne des étapes selon la place du joueur. Elle ne le touche pas et ne lui barre pas la route.</summary>
    public sealed class Presence : MonoBehaviour
    {
        /// <summary>Ce qui met fin à une étape. Clip : la fin de l'animation. Trajet : le bout du chemin.</summary>
        public enum Fin { Clip, Trajet, Nord, Proche, Regard }

        [Serializable]
        public struct Etape
        {
            public string clip;
            public Fin fin;
            [Tooltip("Nord : position du joueur. Proche : distance. Regard : secondes à la fixer.")] public float seuil;
            [Tooltip("Invisible pendant l'étape")] public bool cachee;
            public Vector3[] trajet;
            [Tooltip("Pose à chaque point du trajet, pour suivre une paroi courbe ; vide : tourne vers le point suivant")] public Quaternion[] poses;
            [Tooltip("Mètres par seconde le long du trajet")] public float vitesse;
            [Tooltip("Part de la vitesse selon les secondes de l'étape ; vide : constante")] public AnimationCurve allure;
            [Tooltip("Taille selon les secondes de l'étape ; vide : inchangée")] public AnimationCurve taille;
            [Tooltip("Moment du cycle, de 0 à 1, où l'étape peut finir ; négatif : tout de suite")] public float phase;
            [Tooltip("Secondes de fondu en entrant dans l'étape")] public float fondu;
            [Tooltip("Face au trajet dès l'entrée, après un demi-tour joué par l'animation")] public bool face;
            [Tooltip("Degrés par seconde pour se tourner, en se remettant à la verticale ; 0 : lent, sur sa paroi")] public float tour;
            public AudioClip son;
            public bool boucle;
        }

        const float TourParSeconde = 50f, AngleRegard = 14f, OubliRegard = 0.5f, PorteeRegard = 17f, TropPres = 10f, Arrive = 0.05f;

        [SerializeField] Transform _joueur, _yeux;
        [SerializeField] Animator _anim;
        [SerializeField] SkinnedMeshRenderer[] _peaux;
        [SerializeField] AudioSource _voix;
        [SerializeField] Etape[] _etapes;
        [Tooltip("Étape reprise après la dernière ; négatif : elle disparaît")] [SerializeField] int _retour = -1;
        [Tooltip("Positions nord du joueur hors desquelles elle n'est ni animée ni dessinée")] [SerializeField] Vector2 _veille = new Vector2(-1000f, 1000f);
        [Tooltip("Point fixé par le regard, au-dessus de ses pieds")] [SerializeField] float _visage = 1.6f;

        [Tooltip("Trajet du joueur d'où on la voit, pour les essais")] [SerializeField] Vector3[] _guet;

        int _rang, _point;
        float _age, _regard;
        bool _visible;

        public int Rang => _rang;
        public bool Visible => _visible;
        public bool Finie { get; private set; }
        public Vector3[] Guet => _guet;
        public int Nombre => _etapes.Length;
        public Vector3 Visage => transform.position + transform.up * _visage;

        public void Preparer(Transform joueur, Transform yeux, Animator anim, SkinnedMeshRenderer[] peaux, AudioSource voix)
            => (_joueur, _yeux, _anim, _peaux, _voix) = (joueur, yeux, anim, peaux, voix);

        public void Regler(Etape[] etapes, int retour, Vector2 veille, float visage, Vector3[] guet)
            => (_etapes, _retour, _veille, _visage, _guet) = (etapes, retour, veille, visage, guet);

        /// <summary>Pose fixe pour une photo : étape, secondes dans son clip, part du trajet parcourue.</summary>
        public void Figer(int rang, float temps, float part, AnimationClip clip)
        {
            Etape e = _etapes[rang];
            if (e.trajet != null && e.trajet.Length > 1)
            {
                float f = Mathf.Clamp01(part) * (e.trajet.Length - 1);
                int k = Mathf.Min((int)f, e.trajet.Length - 2);
                transform.SetPositionAndRotation(Vector3.Lerp(e.trajet[k], e.trajet[k + 1], f - k), Suit(e) ? Quaternion.Slerp(e.poses[k], e.poses[k + 1], f - k) : Vers(e.trajet[k + 1] - e.trajet[k]));
            }
            Grandir(e, temps);
            clip.SampleAnimation(_anim.gameObject, clip.isLooping ? temps % clip.length : temps);
            foreach (SkinnedMeshRenderer p in _peaux)
            {
                p.enabled = !e.cachee;
                p.forceMatrixRecalculationPerRender = true; // hors jeu, la peau garde sinon la pose du rendu précédent
            }
        }

        public string Clip(int rang) => _etapes[rang].clip;

        void Start() => Entrer(0);

        void Entrer(int rang)
        {
            _rang = rang;
            _point = 0;
            _age = _regard = 0f;
            Etape e = _etapes[rang];
            if (e.face) transform.rotation = Vers(e.trajet[0] - transform.position);
            Montrer(!e.cachee && Eveillee);
            if (e.cachee) { _voix.Stop(); return; }
            Jouer(e, 0f);
            if (e.son == null) return;
            (_voix.clip, _voix.loop) = (e.son, e.boucle);
            if (_visible) _voix.Play();
        }

        void Jouer(Etape e, float debut)
        {
            if (!_visible) return;
            if (e.fondu > 0f && debut <= 0f) _anim.CrossFadeInFixedTime(e.clip, e.fondu, 0, 0f);
            else _anim.PlayInFixedTime(e.clip, 0, debut);
        }

        bool Eveillee => _joueur.position.z > _veille.x && _joueur.position.z < _veille.y;

        void Montrer(bool oui)
        {
            _visible = _anim.enabled = oui;
            foreach (SkinnedMeshRenderer p in _peaux) p.enabled = oui;
        }

        void Update()
        {
            if (Finie) return;
            Etape e = _etapes[_rang];
            if (!e.cachee && Eveillee != _visible) Reveiller(e);
            if (!e.cachee && !_visible) return;
            _age += Time.deltaTime;
            Grandir(e, _age);
            bool bout = Avancer(e);
            if (!Pressee(e) && (!Terminee(e, bout) || !AuPas(e))) return;
            if (_rang + 1 < _etapes.Length) Entrer(_rang + 1);
            else if (_retour >= 0) Entrer(_retour);
            else Partir();
        }

        void Grandir(Etape e, float age)
        {
            if (e.taille != null && e.taille.length > 0) transform.localScale = Vector3.one * e.taille.Evaluate(age);
        }

        void Reveiller(Etape e)
        {
            Montrer(!_visible);
            Jouer(e, _age);
            if (_visible && _voix.clip != null && _voix.loop) _voix.Play();
            else if (!_visible) _voix.Stop();
        }

        void Partir()
        {
            Finie = true;
            Montrer(false);
            _voix.Stop();
        }

        bool Terminee(Etape e, bool bout)
        {
            switch (e.fin)
            {
                case Fin.Nord: return _joueur.position.z > e.seuil;
                case Fin.Proche: return (_joueur.position - transform.position).sqrMagnitude < e.seuil * e.seuil;
                case Fin.Regard: return Fixee() > e.seuil;
                case Fin.Trajet: return bout;
                default: return _age >= Duree();
            }
        }

        float Distance => Vector3.Distance(_joueur.position, transform.position);

        // Celle qui attend un regard n'attend plus si on marche sur elle.
        bool Pressee(Etape e) => e.fin == Fin.Regard && Distance < TropPres;

        // Une boucle ne se quitte qu'à la pose où le clip suivant commence.
        bool AuPas(Etape e)
        {
            if (e.phase < 0f || e.cachee) return true;
            float duree = Duree(), avant = Mathf.Repeat((_age - Time.deltaTime) / duree - e.phase, 1f), apres = Mathf.Repeat(_age / duree - e.phase, 1f);
            return apres < avant;
        }

        float Duree()
        {
            AnimatorStateInfo etat = _anim.IsInTransition(0) ? _anim.GetNextAnimatorStateInfo(0) : _anim.GetCurrentAnimatorStateInfo(0);
            return Mathf.Max(etat.length, 0.1f);
        }

        float Fixee()
        {
            bool vue = Distance < PorteeRegard && Vector3.Angle(_yeux.forward, Visage - _yeux.position) < AngleRegard;
            _regard = Mathf.Max(0f, _regard + Time.deltaTime * (vue ? 1f : -OubliRegard));
            return _regard;
        }

        // Au bout du trajet, elle continue tout droit jusqu'à la fin de son pas.
        bool Avancer(Etape e)
        {
            if (e.trajet == null || e.trajet.Length == 0) return true;
            bool bout = _point >= e.trajet.Length;
            Vector3 sens = bout ? transform.forward : e.trajet[_point] - transform.position;
            float part = e.allure != null && e.allure.length > 0 ? e.allure.Evaluate(_age) : 1f, pas = e.vitesse * part * Time.deltaTime;
            if (Suit(e)) { if (!bout) transform.rotation = Quaternion.Slerp(transform.rotation, e.poses[_point], pas / Mathf.Max(sens.magnitude, pas + 1e-5f)); }
            else if (sens.sqrMagnitude > Arrive * Arrive) transform.rotation = Quaternion.RotateTowards(transform.rotation, e.tour > 0f ? Debout(sens) : Vers(sens), (e.tour > 0f ? e.tour : TourParSeconde) * part * Time.deltaTime);
            transform.position += bout ? sens * pas : Vector3.ClampMagnitude(sens, pas);
            if (!bout && sens.magnitude <= pas + Arrive) _point++;
            return _point >= e.trajet.Length;
        }

        static bool Suit(Etape e) => e.poses != null && e.poses.Length > 0;

        Quaternion Debout(Vector3 sens)
        {
            Vector3 plat = Vector3.ProjectOnPlane(sens, Vector3.up);
            return plat.sqrMagnitude < 1e-6f ? transform.rotation : Quaternion.LookRotation(plat);
        }

        // La verticale reste celle de sa pose : le sol pour un marcheur, la paroi pour un grimpeur.
        Quaternion Vers(Vector3 sens)
        {
            Vector3 plat = Vector3.ProjectOnPlane(sens, transform.up);
            return plat.sqrMagnitude < 1e-6f ? transform.rotation : Quaternion.LookRotation(plat, transform.up);
        }
    }
}
