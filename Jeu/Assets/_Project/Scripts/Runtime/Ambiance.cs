using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Valmyr
{
    /// <summary>Couleurs du ciel, de la brume et du vent partagées par tous les shaders, et accommodation de l'œil dans l'auberge.</summary>
    [ExecuteAlways]
    public sealed class Ambiance : MonoBehaviour
    {
        const float Accommodation = 0.7f, GainDehors = 0.3f;
        static readonly int IdHaut = Shader.PropertyToID("_VHaut"), IdBas = Shader.PropertyToID("_VBas"), IdLueur = Shader.PropertyToID("_VLueur");
        static readonly int IdBrume = Shader.PropertyToID("_VBrume"), IdBrumeFeu = Shader.PropertyToID("_VBrumeFeu"), IdFeu = Shader.PropertyToID("_VFeu"), IdVent = Shader.PropertyToID("_VVent");
        static readonly int IdPuits = Shader.PropertyToID("_VPuits"), IdJour = Shader.PropertyToID("_VJour"), IdPenombre = Shader.PropertyToID("_VPenombre"), IdMin = Shader.PropertyToID("_VSalleMin"), IdMax = Shader.PropertyToID("_VSalleMax"), IdJourMin = Shader.PropertyToID("_VJourMin"), IdJourMax = Shader.PropertyToID("_VJourMax");
        static readonly int IdRoute = Shader.PropertyToID("_VRoute"), IdRenvoi = Shader.PropertyToID("_VRenvoi");
        static readonly int IdLampe = Shader.PropertyToID("_VLampe"), IdLampeCouleur = Shader.PropertyToID("_VLampeCouleur"), IdLampeOmbre = Shader.PropertyToID("_VLampeOmbre"), IdVeille = Shader.PropertyToID("_VVeille"), IdVeilleCouleur = Shader.PropertyToID("_VVeilleCouleur");
        static readonly int IdBouts = Shader.PropertyToID("_VBouts"), IdBancs = Shader.PropertyToID("_VBancs"), IdPluie = Shader.PropertyToID("_VPluie"), IdNappes = Shader.PropertyToID("_VNappes");
        static readonly int IdEclair = Shader.PropertyToID("_VEclair"), IdVersEclair = Shader.PropertyToID("_VEclairDir"), IdAbri = Shader.PropertyToID("_VAbri"), IdAbriCadre = Shader.PropertyToID("_VAbriCadre");
        static readonly int IdBrasier = Shader.PropertyToID("_VBrasier");
        const float Periode = 2.6f, Ampleur = 0.13f;

        [Tooltip("Lumière du ciel sur les faces tournées vers le haut")] [ColorUsage(false, true)] public Color Haut = new Color(0.17f, 0.19f, 0.24f);
        [Tooltip("Lumière renvoyée par le sol")] [ColorUsage(false, true)] public Color Bas = new Color(0.075f, 0.07f, 0.07f);
        [Tooltip("Lueur diffuse de l'incendie")] [ColorUsage(false, true)] public Color Lueur = new Color(0.3f, 0.115f, 0.045f);
        [ColorUsage(false, true)] public Color Brume = new Color(0.03f, 0.032f, 0.04f);
        [Tooltip("Brume en regardant vers l'incendie")] [ColorUsage(false, true)] public Color BrumeFeu = new Color(0.36f, 0.115f, 0.035f);
        [Range(0.002f, 0.08f)] public float Densite = 0.0125f;
        [Tooltip("Jour qui tombe par le trou du toit")] [ColorUsage(false, true)] public Color Jour = new Color(0.3f, 0.295f, 0.305f);
        [Tooltip("Lueur diffuse de la salle principale, là où la lampe ne porte pas")] [ColorUsage(false, true)] public Color Penombre = Color.black;
        [Tooltip("Trou du toit : position et portée")] public Vector4 Puits = new Vector4(18.6f, 3.4f, 1f, 5f);
        [Tooltip("Lumière de la route renvoyée sur la façade")] [ColorUsage(false, true)] public Color Renvoi = new Color(0.3f, 0.155f, 0.075f);
        [Tooltip("Route éclairée devant l'auberge : position et portée")] public Vector4 Route = new Vector4(1.5f, 0f, 0f, 7f);
        [Tooltip("Lumière de la lanterne pendue dans la salle")] [ColorUsage(false, true)] public Color Lampe = new Color(2.7f, 1.6f, 0.82f);
        [Tooltip("Flamme de la chandelle posée au sol")] public Vector3 Veille;
        [Tooltip("Lumière de la chandelle posée au sol ; noire, le lieu n'en a pas")] [ColorUsage(false, true)] public Color Veilleuse = Color.black;
        [Tooltip("Portée douce de la chandelle, en mètres")] public float PorteeVeilleuse = 1f;
        [Tooltip("Portée douce de la lanterne, en mètres")] public float PorteeLampe = 3.4f;
        public Vector2 Vent = new Vector2(0.8f, -0.6f);
        [Range(0f, 2f)] public float ForceVent = 1f;
        [Tooltip("Bouts du terrain noyés dans la brume, en z : sud fermé, sud ouvert, nord ouvert, nord fermé")] public Vector4 Bouts = new Vector4(-114f, -78f, 122f, 167f);
        [Tooltip("Profondeur où commencent et finissent les nappes de brume")] public Vector2 Bancs = new Vector2(45f, 118f);
        [Tooltip("Brume mouvante : ampleur, échelle, dérive en m/s, part qui reste épaisse en hauteur ; ampleur nulle, la brume est uniforme")] public Vector4 Nappes;
        [Tooltip("Façade en feu reflétée par ce qui est mouillé : est, nord, bas et haut des flammes ; haut nul, pas de reflet")] public Vector4 Brasier;
        [Range(0f, 1f)] public float Mouille;
        [Range(0f, 1f)] public float Pluie;

        [SerializeField] Light _feu;
        [SerializeField] Volume _image;
        [SerializeField] Transform _oeil;
        [SerializeField] Bounds _interieur;
        [Tooltip("Gain d'exposition une fois l'œil habitué à la salle")] public float GainInterieur = 0.35f;
        [Tooltip("Salle sans lampe, éclairée par le jour du toit ; vide, le jour tombe dans la salle principale")] public Bounds Nef;

        [SerializeField] Vector3 _flamme;
        [SerializeField] Texture2D _ombreLampe;

        [Tooltip("Hauteur du premier obstacle vu du ciel")] [SerializeField] Texture2D _abri;
        [SerializeField] Vector4 _cadreAbri;

        ColorAdjustments _couleurs;
        float _dedans;

        public float Dedans => _dedans;
        public Vector3 Oeil => _oeil.position;
        public Color Eclair { get; set; } = Color.black;
        public Vector3 VersEclair { get; set; } = Vector3.up;

        public void Preparer(Light feu, Volume image, Transform oeil, Bounds interieur)
        {
            _feu = feu;
            _image = image;
            _oeil = oeil;
            _interieur = interieur;
        }

        public void Allumer(Vector3 flamme, Texture2D ombre)
        {
            _flamme = flamme;
            _ombreLampe = ombre;
        }

        public void Abriter(Texture2D abri, Vector4 cadre) => (_abri, _cadreAbri) = (abri, cadre);

        /// <summary>Vrai quand un toit ou un rocher arrête la pluie au-dessus de ce point.</summary>
        public bool ALAbri(Vector3 p)
        {
            if (_abri == null) return false;
            return _abri.GetPixelBilinear((p.x - _cadreAbri.x) * _cadreAbri.z, (p.z - _cadreAbri.y) * _cadreAbri.w).r > p.y;
        }

        void OnEnable() => Poser();

        void Update()
        {
            Poser();
            if (!Application.isPlaying) return;
            float vise = EstDedans(_oeil.position) ? 1f : 0f;
            _dedans = Mathf.MoveTowards(_dedans, vise, Time.deltaTime * Accommodation);
            Exposer();
        }

        public bool EstDedans(Vector3 p) => _interieur.Contains(p) || Nef.Contains(p);

        public void Habituer(bool dedans)
        {
            _dedans = dedans ? 1f : 0f;
            Exposer();
        }

        void Exposer()
        {
            if (_couleurs == null && !_image.profile.TryGet(out _couleurs)) return;
            _couleurs.postExposure.Override(Mathf.SmoothStep(0f, 1f, _dedans) * GainInterieur + (Preferences.Luminosite - 5f) * 0.28f + GainDehors);
        }

        /// <summary>Deux pulsations lentes par période, comme un cœur au repos.</summary>
        static float Battement(float t)
        {
            float p = Mathf.Repeat(t, Periode), a = (p - 0.3f) / 0.13f, b = (p - 0.72f) / 0.17f;
            return 1f + Ampleur * (Mathf.Exp(-a * a) + 0.6f * Mathf.Exp(-b * b));
        }

        void Poser()
        {
            Shader.SetGlobalVector(IdHaut, Haut);
            Shader.SetGlobalVector(IdBas, Bas);
            Shader.SetGlobalVector(IdLueur, Lueur);
            Shader.SetGlobalVector(IdPuits, Puits);
            Shader.SetGlobalVector(IdJour, Jour);
            Shader.SetGlobalVector(IdPenombre, Penombre);
            Shader.SetGlobalVector(IdRoute, Route);
            Shader.SetGlobalVector(IdRenvoi, Renvoi);
            Bounds jour = Nef.size.x > 0f ? Nef : _interieur;
            Shader.SetGlobalVector(IdJourMin, jour.min);
            Shader.SetGlobalVector(IdJourMax, jour.max);
            Shader.SetGlobalVector(IdMin, _interieur.min);
            Shader.SetGlobalVector(IdMax, _interieur.max);
            Shader.SetGlobalVector(IdLampe, new Vector4(_flamme.x, _flamme.y, _flamme.z, Application.isPlaying ? Battement(Time.time) : 1f));
            Shader.SetGlobalVector(IdLampeCouleur, new Vector4(Lampe.r, Lampe.g, Lampe.b, PorteeLampe));
            Shader.SetGlobalVector(IdVeille, new Vector4(Veille.x, Veille.y, Veille.z, Application.isPlaying ? Battement(Time.time * 1.3f + 7f) : 1f));
            Shader.SetGlobalVector(IdVeilleCouleur, new Vector4(Veilleuse.r, Veilleuse.g, Veilleuse.b, PorteeVeilleuse));
            if (_ombreLampe != null) Shader.SetGlobalTexture(IdLampeOmbre, _ombreLampe);
            Shader.SetGlobalVector(IdBouts, Bouts);
            Shader.SetGlobalVector(IdBancs, Bancs);
            Shader.SetGlobalVector(IdNappes, Nappes);
            Shader.SetGlobalVector(IdBrasier, Brasier);
            Shader.SetGlobalVector(IdPluie, new Vector4(Mouille, Pluie));
            Shader.SetGlobalVector(IdEclair, Eclair);
            Shader.SetGlobalVector(IdVersEclair, VersEclair);
            if (_abri != null) Shader.SetGlobalTexture(IdAbri, _abri);
            Shader.SetGlobalVector(IdAbriCadre, _cadreAbri);
            Shader.SetGlobalVector(IdBrume, Brume);
            Shader.SetGlobalVector(IdBrumeFeu, BrumeFeu);
            Vector3 d = _feu != null ? -_feu.transform.forward : Vector3.forward;
            Shader.SetGlobalVector(IdFeu, new Vector4(d.x, d.y, d.z, Densite));
            Vector2 v = Vent.normalized;
            Shader.SetGlobalVector(IdVent, new Vector4(v.x, v.y, ForceVent, Application.isPlaying ? Time.time : 0f));
        }
    }
}
