using UnityEngine;

namespace Valmyr
{
    /// <summary>Démon de la faim des Paludes : suit le joueur à la nage, se dresse devant le ponton, le flaire et replonge. Il ne touche pas les morts.</summary>
    public sealed class Rodeur : MonoBehaviour
    {
        enum Phase { Loin, Nage, Attente, Leve, Parti }

        const float Avance = 2.6f, Vitesse = 3.3f, Elan = 1.7f, Nerf = 1.1f, CycleParMetre = 0.62f, CycleMin = 0.3f;
        const float Affaisse = 0.3f, LenteurAffaisse = 0.35f, Fond = 2.4f;
        const float DebutRegard = 5.8f, FinRegard = 12.6f, AngleTete = 55f, LenteurTete = 0.7f;
        const float DebutEau = 0.7f, FinEau = 9.5f, DebutPlonge = 16.5f, FinPlonge = 20f, Gouttes = 190f;
        static readonly int Nage = Animator.StringToHash("Nage"), Leve = Animator.StringToHash("Leve"), Allure = Animator.StringToHash("Allure");

        [SerializeField] Transform _joueur;
        [SerializeField] Animator _anim;
        [SerializeField] SkinnedMeshRenderer _peau;
        [SerializeField] AnimationClip _clipNage, _clipLeve;
        [Tooltip("Trajet à la nage, du sud au nord. La hauteur est celle du corps par rapport à l'eau.")] [SerializeField] Vector3[] _route;
        [Tooltip("Où il se dresse, face au ponton")] [SerializeField] Vector3 _place, _vers;
        [Tooltip("Positions nord du joueur où il apparaît, puis où il se dresse")] [SerializeField] Vector2 _seuils;
        [Tooltip("Trajet du joueur sur le ponton, pour les essais")] [SerializeField] Vector3[] _ponton;
        [SerializeField] AudioSource _voix, _remous;
        [SerializeField] ParticleSystem _eau;
        [SerializeField] Transform _cou, _tete;
        [SerializeField] Sillages _sillages;

        Phase _phase;
        float _nord, _vitesse, _bas, _regard, _age;

        public float Age => _phase == Phase.Leve ? _age : -1f;
        public bool Visible => _peau.enabled;
        public bool Fini => _phase == Phase.Parti;
        public Vector3[] Ponton => _ponton;
        public Vector3 Tete => _tete.position;

        public void Preparer(Transform joueur, Animator anim, SkinnedMeshRenderer peau, AnimationClip nage, AnimationClip leve, Transform cou, Transform tete)
            => (_joueur, _anim, _peau, _clipNage, _clipLeve, _cou, _tete) = (joueur, anim, peau, nage, leve, cou, tete);

        public void Situer(Vector3[] route, Vector3 place, Vector3 vers, Vector2 seuils, Vector3[] ponton, Sillages sillages)
            => (_route, _place, _vers, _seuils, _ponton, _sillages) = (route, place, vers, seuils, ponton, sillages);

        public void Sonner(AudioSource voix, AudioSource remous, ParticleSystem eau) => (_voix, _remous, _eau) = (voix, remous, eau);

        /// <summary>Pose fixe pour une photo : secondes dans le lever, ou nage à cette position nord si le temps est négatif.</summary>
        public void Figer(float temps, float nord)
        {
            if (temps < 0f) Placer(nord, 0f);
            else transform.SetPositionAndRotation(_place, Quaternion.LookRotation(_vers));
            (temps < 0f ? _clipNage : _clipLeve).SampleAnimation(_anim.gameObject, temps < 0f ? nord % _clipNage.length : temps);
            _peau.enabled = true;
            _peau.forceMatrixRecalculationPerRender = true; // hors jeu, la peau garde sinon la pose du rendu précédent
        }

        void Start() => Montrer(false);

        void Montrer(bool oui)
        {
            _peau.enabled = _anim.enabled = oui;
            if (!oui) _sillages.Imposer(Vector4.zero, Vector4.zero);
        }

        void Update()
        {
            float z = _joueur.position.z;
            switch (_phase)
            {
                case Phase.Loin:
                    if (z > _seuils.y) { _phase = Phase.Attente; break; }
                    if (z < _seuils.x) break;
                    _phase = Phase.Nage;
                    _nord = _route[0].z;
                    Montrer(true);
                    _anim.Play(Nage);
                    _remous.Play();
                    break;
                case Phase.Nage:
                    Nager(z);
                    break;
                case Phase.Attente:
                    if (z < _seuils.y || z > _place.z + Avance) break;
                    _phase = Phase.Leve;
                    _age = 0f;
                    transform.SetPositionAndRotation(_place, Quaternion.LookRotation(_vers));
                    Montrer(true);
                    _anim.SetFloat(Allure, 1f);
                    _anim.Play(Leve, 0, 0f);
                    _voix.Play();
                    break;
                case Phase.Leve:
                    Dresser();
                    break;
            }
        }

        void Nager(float joueur)
        {
            float dt = Time.deltaTime;
            _vitesse = Mathf.MoveTowards(_vitesse, Mathf.Clamp((joueur + Avance - _nord) * Nerf, 0f, Vitesse), Elan * dt);
            _nord += _vitesse * dt;
            _bas = Mathf.MoveTowards(_bas, _vitesse < 0.3f ? Affaisse : 0f, LenteurAffaisse * dt);
            _anim.SetFloat(Allure, Mathf.Max(CycleMin, _vitesse * CycleParMetre));
            _remous.volume = Mathf.Lerp(0.12f, 0.6f, _vitesse / Vitesse);
            Placer(_nord, _bas);
            float force = Mathf.Clamp01(1f + transform.position.y) * Mathf.Lerp(0.3f, 1f, _vitesse / Vitesse);
            Vector3 p = transform.position, devant = p + transform.forward * 1.7f;
            _sillages.Imposer(new Vector4(devant.x, devant.z, force), new Vector4(p.x, p.z, force));
            if (_nord < _route[_route.Length - 1].z) return;
            _phase = Phase.Attente;
            _remous.Stop();
            Montrer(false);
        }

        void Dresser()
        {
            _age += Time.deltaTime;
            float monte = Mathf.InverseLerp(DebutEau, DebutEau + 1.5f, _age) * (1f - Mathf.InverseLerp(FinPlonge, _clipLeve.length, _age));
            Vector3 devant = _place + _vers * 0.8f;
            _sillages.Imposer(new Vector4(devant.x, devant.z, monte), new Vector4(_place.x, _place.z, monte));
            ParticleSystem.EmissionModule e = _eau.emission;
            bool plonge = _age > DebutPlonge && _age < FinPlonge;
            e.rateOverTime = _age < DebutEau || (_age > FinEau && !plonge) ? 0f : plonge ? Gouttes : Gouttes * (1f - Mathf.InverseLerp(DebutEau + 3f, FinEau, _age));
            if (_age < _clipLeve.length) return;
            _phase = Phase.Parti;
            Montrer(false);
        }

        void Placer(float nord, float bas)
        {
            int k = 0;
            while (k < _route.Length - 2 && _route[k + 1].z < nord) k++;
            Vector3 a = _route[k], b = _route[k + 1], avant = _route[Mathf.Max(k - 1, 0)], apres = _route[Mathf.Min(k + 2, _route.Length - 1)];
            float t = Mathf.InverseLerp(a.z, b.z, nord);
            Vector3 p = Vector3.Lerp(a, b, Mathf.SmoothStep(0f, 1f, t));
            p.z = nord;
            Vector3 sens = Vector3.ProjectOnPlane(Vector3.Lerp(b - avant, apres - a, t), Vector3.up);
            transform.SetPositionAndRotation(p + Vector3.down * bas, Quaternion.LookRotation(sens));
        }

        // Après l'animation : la tête cherche le joueur pendant qu'il le flaire.
        void LateUpdate()
        {
            if (_phase != Phase.Leve) return;
            _regard = Mathf.MoveTowards(_regard, _age > DebutRegard && _age < FinRegard ? 1f : 0f, LenteurTete * Time.deltaTime);
            if (_regard <= 0f) return;
            Vector3 vers = Vector3.ProjectOnPlane(_joueur.position - _tete.position, Vector3.up);
            float angle = Mathf.Clamp(Vector3.SignedAngle(transform.forward, vers, Vector3.up), -AngleTete, AngleTete) * Mathf.SmoothStep(0f, 1f, _regard) * 0.5f;
            Quaternion tour = Quaternion.AngleAxis(angle, Vector3.up);
            _cou.rotation = tour * _cou.rotation;
            _tete.rotation = tour * _tete.rotation;
        }
    }
}
