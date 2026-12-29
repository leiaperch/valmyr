using UnityEngine;

namespace Valmyr
{
    /// <summary>Mort arrêté au bord de la route, à qui l'on peut parler. Il relève la tête quand le joueur approche ; convaincu, il se tait et quitte sa place dès qu'on ne le regarde plus.</summary>
    public sealed class Interlocuteur : MonoBehaviour
    {
        const float Pres = 4.5f, Loin = 6.5f, DureeTete = 2.6f, HorsDeVue = 0.2f, Lointain = 40f;

        [SerializeField] string _id;
        [SerializeField] Transform _visage;
        [SerializeField] Transform _joueur;
        [Tooltip("Corps et étoffe, avec la tête relevée en première forme")] [SerializeField] SkinnedMeshRenderer[] _peaux;
        [Tooltip("Place du joueur quand le jeu est lancé directement ici")] [SerializeField] Vector3 _abord;

        bool _leve;
        Collider _parole;
        float _tete;

        public string Id => _id;
        public Transform Visage => _visage;
        public Vector3 Abord => _abord;
        public float Tete => _tete;

        public void Preparer(string id, Transform visage, Transform joueur, SkinnedMeshRenderer[] peaux, Vector3 abord) => (_id, _visage, _joueur, _peaux, _abord) = (id, visage, joueur, peaux, abord);

        void Awake() => _parole = GetComponent<Collider>();

        void Start()
        {
            if (Carnet.Parti(_id)) Partir();
        }

        void Partir() => transform.parent.gameObject.SetActive(false);

        /// <summary>Vrai si le corps est nettement en dehors du regard du joueur, ou trop loin pour qu'on le voie disparaître.</summary>
        bool HorsRegard()
        {
            Transform yeux = Camera.main.transform;
            Vector3 v = _visage.position - yeux.position;
            return v.magnitude > Lointain || Vector3.Dot(v.normalized, yeux.forward) < HorsDeVue;
        }

        void Update()
        {
            bool parti = Carnet.Parti(_id);
            _parole.enabled = !parti;
            if (parti && HorsRegard()) { Partir(); return; }
            float d = (_joueur.position - transform.position).magnitude;
            _leve = d < (_leve ? Loin : Pres);
            float but = _leve ? 1f : 0f;
            if (_tete == but) return;
            _tete = Mathf.MoveTowards(_tete, but, Time.deltaTime / DureeTete);
            foreach (SkinnedMeshRenderer p in _peaux) p.SetBlendShapeWeight(0, 100f * Mathf.SmoothStep(0f, 1f, _tete));
        }
    }
}
