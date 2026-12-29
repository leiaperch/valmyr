using UnityEngine;

namespace Valmyr
{
    /// <summary>Vent, pluie, tonnerre, incendie au loin, salle, chaînes, pas du joueur et pieds traînants des morts les plus proches.</summary>
    public sealed class Sons : MonoBehaviour
    {
        const int VoixMorts = 4;
        const float PasDesMorts = 0.9f, PorteeMorts = 11f, PorteeChaines = 26f, Abri = 0.45f;

        [SerializeField] AudioClip _vent, _feu, _salle, _papier;
        [SerializeField] AudioClip[] _terre, _dalle, _traine;
        [SerializeField] Joueur _joueur;
        [SerializeField] FileDesMorts _file;
        [SerializeField] Ambiance _ambiance;
        [SerializeField] Vector3 _foyer;
        [Tooltip("Distances à l'incendie où il s'entend le moins et le plus")] [SerializeField] Vector2 _portee = new Vector2(780f, 568f);
        [SerializeField] AudioClip _pluie, _chaines;
        [SerializeField] AudioClip[] _tonnerre;
        [SerializeField] Vector3[] _attaches;

        readonly AudioSource[] _morts = new AudioSource[VoixMorts];
        readonly float[] _prochain = new float[VoixMorts];
        AudioSource _lieu, _air, _incendie, _gestes, _averse, _ciel;
        float _volumeAverse;
        static float _voile;

        public static bool Muet { get; set; }

        public void Preparer(AudioClip vent, AudioClip feu, AudioClip salle, AudioClip papier, AudioClip[] terre, AudioClip[] dalle, AudioClip[] traine, Joueur joueur, FileDesMorts file, Ambiance ambiance, Vector3 foyer)
        {
            (_vent, _feu, _salle, _papier, _terre, _dalle, _traine) = (vent, feu, salle, papier, terre, dalle, traine);
            (_joueur, _file, _ambiance, _foyer) = (joueur, file, ambiance, foyer);
        }

        public void Orager(AudioClip pluie, AudioClip[] tonnerre, AudioClip chaines, Vector3[] attaches, Vector2 portee)
        {
            (_pluie, _tonnerre, _chaines, _attaches, _portee) = (pluie, tonnerre, chaines, attaches, portee);
        }

        [SerializeField] AudioClip[] _dormeurs = new AudioClip[0];
        [SerializeField] Vector3[] _groupes = new Vector3[0];
        const float PorteeDormeurs = 9f, VolumeDormeurs = 0.5f;

        /// <summary>Fait respirer des dormeurs couchés par groupes, chacun à son rythme.</summary>
        public void Endormir(AudioClip[] souffles, Vector3[] groupes) => (_dormeurs, _groupes) = (souffles, groupes);

        /// <summary>Pose le clapotis de l'eau en plusieurs points de la rive.</summary>
        public void Clapoter(AudioClip eau, Vector3[] rives) => Endormir(new[] { eau }, rives);

        void Respirer()
        {
            for (int i = 0; i < _groupes.Length; i++)
            {
                AudioClip souffle = _dormeurs[i % _dormeurs.Length];
                AudioSource s = Boucle(souffle, VolumeDormeurs);
                s.transform.position = _groupes[i];
                s.spatialBlend = 1f;
                s.rolloffMode = AudioRolloffMode.Linear;
                s.maxDistance = PorteeDormeurs;
                s.time = Random.value * souffle.length;
            }
        }

        void Start()
        {
            Respirer();
            if (_pluie != null) Averser();
            _air = Boucle(_vent, 0f);
            _lieu = Boucle(_salle, 0f);
            _incendie = Boucle(_feu, 0f);
            _gestes = Source(0f);
            for (int i = 0; i < VoixMorts; i++)
            {
                _morts[i] = Source(1f);
                _morts[i].rolloffMode = AudioRolloffMode.Linear;
                _morts[i].maxDistance = PorteeMorts;
                _prochain[i] = i * PasDesMorts / VoixMorts;
            }
            _joueur.PasPose += Pas;
            Preferences.Changees += Regler;
            Regler();
        }

        void Averser()
        {
            _averse = Boucle(_pluie, 0f);
            _ciel = Source(0f);
            foreach (Vector3 p in _attaches)
            {
                AudioSource s = Boucle(_chaines, 0.4f);
                s.transform.position = p;
                s.spatialBlend = 1f;
                s.rolloffMode = AudioRolloffMode.Linear;
                s.maxDistance = PorteeChaines;
                s.time = Random.value * _chaines.length;
            }
        }

        /// <summary>Tonnerre d'un éclair tombé à cette distance, plus sourd quand il est loin.</summary>
        public void Tonner(float distance)
        {
            _ciel.pitch = Random.Range(0.88f, 1.04f);
            _ciel.PlayOneShot(_tonnerre[Random.Range(0, _tonnerre.Length)], Mathf.Lerp(0.85f, 0.4f, Mathf.InverseLerp(300f, 1100f, distance)));
        }

        /// <summary>Baisse tous les sons pendant un fondu au noir.</summary>
        public void Taire(float voile)
        {
            if (Mathf.Approximately(voile, _voile)) return;
            _voile = voile;
            Regler();
        }

        void OnDestroy()
        {
            _joueur.PasPose -= Pas;
            Preferences.Changees -= Regler;
        }

        static void Regler() => AudioListener.volume = Muet ? 0f : Preferences.Volume / 10f * (1f - _voile);

        public void Jouer(AudioClip clip, float volume = 0.7f)
        {
            if (clip != null) _gestes.PlayOneShot(clip, volume);
        }

        public void Papier() => Jouer(_papier, 0.5f);

        void Pas(bool dalle)
        {
            AudioClip[] c = dalle ? _dalle : _terre;
            _gestes.pitch = Random.Range(0.93f, 1.06f);
            _gestes.PlayOneShot(c[Random.Range(0, c.Length)], Random.Range(0.32f, 0.44f));
        }

        void Update()
        {
            float dedans = _ambiance.Dedans;
            _air.volume = Mathf.Lerp(0.55f, 0.16f, dedans);
            _lieu.volume = 0.5f * dedans;
            float proche = Mathf.InverseLerp(_portee.x, _portee.y, Vector3.Distance(_foyer, _joueur.transform.position));
            _incendie.volume = Mathf.Lerp(0.12f, 0.34f, proche) * Mathf.Lerp(1f, 0.45f, dedans);
            Vector3 cote = _joueur.Yeux.transform.InverseTransformDirection((_foyer - _joueur.transform.position).normalized);
            _incendie.panStereo = Mathf.Clamp(cote.x, -1f, 1f) * 0.7f;
            if (_averse != null)
            {
                _volumeAverse = Mathf.MoveTowards(_volumeAverse, _ambiance.ALAbri(_joueur.Yeux.transform.position) ? Abri : 1f, Time.deltaTime * 1.6f);
                _averse.volume = 0.5f * _volumeAverse;
            }
            for (int i = 0; i < VoixMorts; i++)
            {
                _prochain[i] -= Time.deltaTime;
                if (_prochain[i] > 0f) continue;
                _prochain[i] = PasDesMorts * Random.Range(0.9f, 1.15f);
                Mort m = Proche(i);
                if (m == null || m.Arrete) continue;
                _morts[i].transform.position = m.transform.position;
                _morts[i].pitch = Random.Range(0.85f, 1.08f);
                _morts[i].PlayOneShot(_traine[Random.Range(0, _traine.Length)], 0.55f);
            }
        }

        /// <summary>Le mort de rang donné parmi les plus proches, ou null hors de portée.</summary>
        Mort Proche(int rang)
        {
            Vector3 p = _joueur.transform.position;
            float seuil = -1f;
            Mort choisi = null;
            for (int r = 0; r <= rang; r++)
            {
                float meilleur = PorteeMorts * PorteeMorts;
                choisi = null;
                foreach (Mort m in _file.Morts)
                {
                    float d = (m.transform.position - p).sqrMagnitude;
                    if (d > seuil && d < meilleur) { meilleur = d; choisi = m; }
                }
                if (choisi == null) return null;
                seuil = meilleur;
            }
            return choisi;
        }

        AudioSource Boucle(AudioClip clip, float volume)
        {
            AudioSource s = Source(0f);
            s.clip = clip;
            s.loop = true;
            s.volume = volume;
            s.Play();
            return s;
        }

        AudioSource Source(float espace)
        {
            var o = new GameObject("Source");
            o.transform.SetParent(transform, false);
            var s = o.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.spatialBlend = espace;
            s.dopplerLevel = 0f;
            return s;
        }
    }
}
