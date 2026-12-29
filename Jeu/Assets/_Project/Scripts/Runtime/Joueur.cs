using System;
using UnityEngine;

namespace Valmyr
{
    /// <summary>Marche et regard en première personne.</summary>
    [RequireComponent(typeof(CharacterController))]
    public sealed class Joueur : MonoBehaviour
    {
        const float VitesseMarche = 2.5f, VitesseCourse = 4.4f, Reactivite = 9f, Gravite = 20f, Collage = 2f;
        const float DegresParPixel = 0.022f, DegresManche = 26f, LimiteVerticale = 82f;
        const float DureeReveil = 8.5f, HauteurCouche = 0.30f, HauteurBle = 0.67f, TangageEtendu = -30f, RoulisEtendu = 5f, HauteurGenoux = 0.86f;
        const float Pas = 0.78f, AmplitudePas = 0.021f, ChampMarche = 60f, ChampLecture = 40f, DecalageLecture = 13f, DureeFixe = 0.7f;

        [SerializeField] Camera _yeux;
        [SerializeField] float _hauteurYeux = 1.62f;
        [SerializeField] Mains _mains;

        CharacterController _corps;
        Vector3 _vitesse, _poussee;
        float _lacet, _tangage, _chute, _parcouru, _fixe, _reveil = -1f, _presse = 1f;
        Transform _appui;
        bool _etendu;
        Transform _cible;

        public event Action<bool> PasPose;

        public Commandes Commandes { get; set; }
        public bool Libre { get; set; }
        public Camera Yeux => _yeux;
        public Mains Mains => _mains;
        public bool ALeve => _reveil < 0f;
        public bool SurDalle { get; private set; }

        void Awake()
        {
            _corps = GetComponent<CharacterController>();
            Orienter(transform.eulerAngles.y, 0f);
        }

        public void Placer(Vector3 position, float lacet)
        {
            _corps.enabled = false;
            transform.position = position;
            _corps.enabled = true;
            _vitesse = _poussee = Vector3.zero;
            Orienter(lacet, 0f);
        }

        public void Orienter(float lacet, float tangage)
        {
            _lacet = lacet;
            _tangage = tangage;
        }

        /// <summary>Tourne le regard vers un point ; null rend la main au joueur.</summary>
        public void Fixer(Transform cible) => _cible = cible;

        /// <summary>Étendu au bord de la route, le père voit ses mains, s'agenouille puis se met debout.</summary>
        public void Reveiller(float ciel)
        {
            _reveil = 0f;
            _presse = 1f;
            Vector3 p = transform.position;
            Vector3 n = Vector3.up;
            if (Physics.Raycast(p + transform.forward * 0.45f + Vector3.up, Vector3.down, out RaycastHit h, 3f, 1 | 1 << Couches.Dalle)) (p.y, n) = (h.point.y, h.normal);
            _appui = _mains.Appuyer(new Vector3(p.x, p.y, p.z), Quaternion.FromToRotation(Vector3.up, n) * Quaternion.Euler(0f, _lacet, 0f), ciel);
        }

        public void PresserLeReveil() => _presse = 4f;

        /// <summary>Trois temps : couché, à genoux, debout ; rend la hauteur des yeux et incline le regard.</summary>
        float SeLever(ref Quaternion regard)
        {
            _reveil += Time.deltaTime * _presse / DureeReveil;
            float genoux = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.36f, 0.60f, _reveil)), debout = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.66f, 1f, _reveil));
            float tangage = Mathf.Lerp(Mathf.Lerp(33f, 52f, genoux), 2f, debout), roulis = Mathf.Lerp(Mathf.Lerp(11f, -4f, genoux), 0f, debout);
            regard = Quaternion.Euler(tangage + Mathf.Sin(Time.time * 1.3f) * 0.5f, _lacet + Mathf.Lerp(-7f, 0f, genoux), roulis);
            if (_appui != null)
            {
                float retrait = Mathf.InverseLerp(0.62f, 0.78f, _reveil);
                if (retrait > 0f) _appui.position += (transform.forward * -0.9f + Vector3.up * 0.35f) * (Time.deltaTime * _presse * retrait);
                if (retrait >= 1f) { _appui.gameObject.SetActive(false); _appui = null; }
            }
            if (_reveil >= 1f) _reveil = -1f;
            return Mathf.Lerp(Mathf.Lerp(HauteurCouche, HauteurGenoux, genoux), _hauteurYeux, debout);
        }

        /// <summary>Étendu sur le dos, le regard au ras des blés.</summary>
        public void Etendre(Vector3 position, float lacet)
        {
            Placer(position, lacet);
            Orienter(lacet, TangageEtendu);
            _etendu = true;
        }

        public void Pousser(Vector3 vitesse) => _poussee = vitesse;

        void Update()
        {
            float dt = Time.deltaTime;
            if (Commandes != null && Libre) Regarder(dt);
            Avancer(Commandes != null && Libre ? Commandes.Bouger : Vector2.zero, dt);
        }

        void LateUpdate()
        {
            _fixe = Mathf.MoveTowards(_fixe, _cible != null ? 1f : 0f, Time.unscaledDeltaTime / DureeFixe);
            float f = Mathf.SmoothStep(0f, 1f, _fixe);
            transform.rotation = Quaternion.Euler(0f, _lacet, 0f);
            Quaternion regard = Quaternion.Euler(_tangage, _lacet, 0f);
            float bal = Preferences.Balancement ? AmplitudePas * Mathf.Clamp01(_vitesse.magnitude / VitesseMarche) : 0f;
            float phase = _parcouru / Pas * Mathf.PI;
            var tete = new Vector3(Mathf.Sin(phase) * bal * 0.6f, _hauteurYeux - Mathf.Abs(Mathf.Cos(phase)) * bal, 0f);
            if (_reveil >= 0f) tete.y = SeLever(ref regard);
            if (_etendu)
            {
                tete.y = HauteurBle;
                regard = Quaternion.Euler(_tangage + Mathf.Sin(Time.time * 0.9f) * 0.4f, _lacet, RoulisEtendu);
            }
            _yeux.transform.localPosition = tete;
            if (_cible != null) _derniere = Quaternion.LookRotation(_cible.position - _yeux.transform.position) * Quaternion.Euler(0f, DecalageLecture, 0f);
            _yeux.transform.rotation = Quaternion.Slerp(regard, _derniere, f);
            _yeux.fieldOfView = Mathf.Lerp(ChampMarche, ChampLecture, f);
        }

        Quaternion _derniere = Quaternion.identity;

        void Regarder(float dt)
        {
            float s = Preferences.Sensibilite;
            Vector2 d = Commandes.Souris * (DegresParPixel * s) + Commandes.Manche * (DegresManche * s * dt);
            _lacet += d.x;
            _tangage = Mathf.Clamp(_tangage + (Preferences.Inverser ? d.y : -d.y), -LimiteVerticale, LimiteVerticale);
        }

        void Avancer(Vector2 entree, float dt)
        {
            entree = Vector2.ClampMagnitude(entree, 1f);
            bool court = Commandes != null && Libre && Commandes.Courir && entree.y > 0.1f;
            Vector3 voulue = Quaternion.Euler(0f, _lacet, 0f) * new Vector3(entree.x, 0f, entree.y) * (court ? VitesseCourse : VitesseMarche);
            _vitesse = Vector3.Lerp(_vitesse, voulue, 1f - Mathf.Exp(-Reactivite * dt));
            _poussee = Vector3.Lerp(_poussee, Vector3.zero, 1f - Mathf.Exp(-3f * dt));
            _chute = _corps.isGrounded ? -Collage : _chute - Gravite * dt;
            Vector3 avant = transform.position;
            _corps.Move((_vitesse + _poussee + Vector3.up * _chute) * dt);
            Vector3 fait = transform.position - avant;
            fait.y = 0f;
            int pas = Mathf.FloorToInt(_parcouru / Pas);
            _parcouru += fait.magnitude;
            if (Mathf.FloorToInt(_parcouru / Pas) != pas && _corps.isGrounded) PasPose?.Invoke(SurDalle);
        }

        void OnControllerColliderHit(ControllerColliderHit choc)
        {
            if (choc.normal.y > 0.5f) SurDalle = choc.collider.gameObject.layer == Couches.Dalle;
        }
    }

    public static class Couches
    {
        public const int Dalle = 6, Indice = 7, Mort = 8, Joueur = 9;
    }
}
