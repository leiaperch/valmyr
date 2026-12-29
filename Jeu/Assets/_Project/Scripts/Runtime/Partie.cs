using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Valmyr
{
    public enum Etat { Titre, Reveil, Marche, Lecture, Dialogue, Pause, Passage, Repos, Fin }

    /// <summary>Déroulé du lieu : titre, marche, lecture, conversation, pause, puis passage au lieu suivant ou l'une des trois fins.</summary>
    public sealed class Partie : MonoBehaviour
    {
        const float Portee = 2.3f, RayonVisee = 0.09f, DureeOmbre = 1.6f, DureePassage = 2.4f, DureeArrivee = 3f, CielReveil = 0.75f, DureeReplique = 0.35f, DureeRepos = 11f;

        [SerializeField] Joueur _joueur;
        [SerializeField] FileDesMorts _file;
        [SerializeField] Ecran _ecran;
        [SerializeField] Sons _sons;
        [Tooltip("Sortie du lieu : un point et la direction à franchir")] [SerializeField] Vector3 _sortie;
        [SerializeField] Vector3 _sensSortie;
        [Tooltip("Scène suivante, vide pour le dernier lieu")] [SerializeField] string _suivant;
        [Tooltip("Nom affiché à l'arrivée, vide pour le premier lieu")] [SerializeField] string _nom;
        [SerializeField] Vector3 _depart;
        [SerializeField] float _capDepart;
        [Tooltip("Place où Josse se couche dans le blé, au dernier lieu seulement")] [SerializeField] Vector3 _lit;
        [SerializeField] float _capLit;
        [Tooltip("Blé en volume, montré quand Josse se couche")] [SerializeField] GameObject[] _bleProche;
        [Tooltip("Blé dessiné qu'il remplace")] [SerializeField] GameObject[] _bleDessine;
        [SerializeField] LayerMask _visee;
        readonly Collider[] _autour = new Collider[8];

        Commandes _commandes;
        Etat _retour;
        Trouvaille _enVue, _lue;
        float _ombre, _voile, _depuis;
        Interlocuteur _voisin;
        Dialogue _dialogue;
        Replique _replique;

        /// <summary>Lieu demandé au lancement par « -depart Scene », sans rien garder dans la sauvegarde ; null sinon.</summary>
        public static string DepartImpose { get; } = Argument("-depart");
        static bool _parti;
        bool _couche;

        static string Argument(string nom)
        {
            string[] a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, nom);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }

        public Etat Etat { get; private set; }
        public IReadOnlyList<string> Trouves => Carnet.Trouves;
        public Trouvaille EnVue => _enVue;
        public Interlocuteur Voisin => _voisin;
        public Replique Replique => _replique;
        public Joueur Joueur => _joueur;

        public void Preparer(Joueur joueur, FileDesMorts file, Ecran ecran, Sons sons, Vector3 depart, float cap, LayerMask visee)
        {
            (_joueur, _file, _ecran, _sons, _depart, _capDepart, _visee) = (joueur, file, ecran, sons, depart, cap, visee);
        }

        public void Situer(string nom, Vector3 sortie, Vector3 sens, string suivant) => (_nom, _sortie, _sensSortie, _suivant) = (nom, sortie, sens, suivant);

        public void Reposer(Vector3 lit, float cap, GameObject[] bleProche, GameObject[] bleDessine) => (_lit, _capLit, _bleProche, _bleDessine) = (lit, cap, bleProche, bleDessine);

        void Awake()
        {
            Physics.IgnoreLayerCollision(Couches.Indice, Couches.Joueur);
            Physics.IgnoreLayerCollision(Couches.Indice, Couches.Mort);
            _commandes = new Commandes();
            _joueur.Commandes = _commandes;
            _file.Ecarte += Ecarte;
        }

        void Start()
        {
            _joueur.Placer(_depart, _capDepart);
            if (DepartImpose != null && !_parti)
            {
                Carnet.Poser(Argument("-choix") ?? "");
                _parti = Carnet.EnRoute = SceneManager.GetActiveScene().name != DepartImpose;
                if (_parti) { SceneManager.LoadScene(DepartImpose); return; }
            }
            var mort = FindFirstObjectByType<Interlocuteur>();
            if (DepartImpose != null && mort != null) _joueur.Placer(mort.Abord + Vector3.up * 0.1f, Quaternion.LookRotation(mort.transform.position - mort.Abord).eulerAngles.y);
            bool arrive = Carnet.EnRoute;
            Carnet.EnRoute = false;
            if (!arrive) { Passer(Etat.Titre); return; }
            _voile = 1f;
            Carnet.Atteindre(SceneManager.GetActiveScene().name);
            _ecran.Annoncer(Carnet.Revient ? "Josse a repris la route avec les autres." : _nom);
            if (Carnet.Revient)
            {
                Carnet.Revient = false;
                _joueur.Reveiller(CielReveil);
                Passer(Etat.Reveil);
                return;
            }
            Passer(Etat.Marche);
        }

        void OnDestroy()
        {
            _file.Ecarte -= Ecarte;
            _commandes.Dispose();
        }

        void OnApplicationFocus(bool actif)
        {
            if (!actif && Etat == Etat.Marche && !Essais.EnCours) Suspendre();
        }

        public void Commencer()
        {
            Carnet.Vider();
            _voile = 1f;
            _joueur.Reveiller(CielReveil);
            Passer(Etat.Reveil);
        }

        /// <summary>Reprend au dernier lieu atteint, avec les textes déjà trouvés.</summary>
        public void Retrouver()
        {
            string scene = Carnet.Reprise;
            Carnet.Charger();
            Rejoindre(scene);
        }

        void Rejoindre(string scene)
        {
            _suivant = scene;
            Passer(Etat.Passage);
        }

        public void Recommencer() => SceneManager.LoadScene(0);

        public void Suspendre()
        {
            _retour = Etat;
            Passer(Etat.Pause);
        }

        public void Reprendre() => Passer(Etat.Marche);

        /// <summary>Relit un texte déjà trouvé depuis la pause.</summary>
        public void Relire(string id)
        {
            _retour = Etat.Pause;
            _lue = null;
            _ecran.Lire(Textes.Trouver(id));
            Passer(Etat.Lecture);
        }

        public void Quitter()
        {
            PlayerPrefs.Save();
            Application.Quit();
        }

        void Passer(Etat etat)
        {
            Etat = etat;
            _joueur.Libre = etat == Etat.Marche;
            Time.timeScale = etat == Etat.Pause || (etat == Etat.Lecture && _retour == Etat.Pause) ? 0f : 1f;
            bool souris = etat == Etat.Titre || etat == Etat.Dialogue || etat == Etat.Pause || etat == Etat.Fin;
            Cursor.lockState = souris || Essais.EnCours ? CursorLockMode.None : CursorLockMode.Locked;
            Cursor.visible = souris;
            _ecran.Montrer(etat);
        }

        void Update()
        {
            _ombre = Mathf.Max(0f, _ombre - Time.deltaTime / DureeOmbre);
            bool noircit = Etat == Etat.Passage || Etat == Etat.Repos && !_couche;
            _voile = Mathf.MoveTowards(_voile, noircit ? 1f : 0f, Time.unscaledDeltaTime / (noircit ? DureePassage : DureeArrivee));
            _ecran.Assombrir(Mathf.Max(_ombre * _ombre * 0.94f, Mathf.SmoothStep(0f, 1f, _voile)));
            _sons.Taire(_voile);
            if (Etat == Etat.Passage)
            {
                if (_voile < 1f) return;
                Carnet.EnRoute = true;
                SceneManager.LoadScene(_suivant);
                return;
            }
            if (Etat == Etat.Repos) { Reposer(); return; }
            if (Etat == Etat.Reveil)
            {
                if (_commandes.Agir) _joueur.PresserLeReveil();
                if (_joueur.ALeve) Passer(Etat.Marche);
                return;
            }
            if (Etat == Etat.Lecture)
            {
                if (_commandes.Agir || _commandes.Pause) FinirLecture();
                return;
            }
            if (Etat == Etat.Dialogue) { Converser(); return; }
            if (Etat == Etat.Pause && _commandes.Pause) { Reprendre(); return; }
            if (Etat != Etat.Marche) return;
            if (_commandes.Pause) { Suspendre(); return; }
            Viser();
            if (_commandes.Agir && _enVue != null) Agir(_enVue);
            else if (_commandes.Agir && _voisin != null) Aborder(_voisin);
            if (Vector3.Dot(_joueur.transform.position - _sortie, _sensSortie) > 0f) Passer(string.IsNullOrEmpty(_suivant) ? Etat.Fin : Etat.Passage);
        }

        void Viser()
        {
            Transform o = _joueur.Yeux.transform;
            _enVue = null;
            _voisin = null;
            // SphereCast ignore les volumes qui contiennent deja son point de depart
            for (int i = Physics.OverlapSphereNonAlloc(o.position, RayonVisee, _autour, _visee, QueryTriggerInteraction.Ignore) - 1; i >= 0 && _enVue == null && _voisin == null; i--)
                Reconnaitre(_autour[i]);
            if (_enVue == null && _voisin == null && Physics.SphereCast(o.position, RayonVisee, o.forward, out RaycastHit choc, Portee, _visee, QueryTriggerInteraction.Ignore))
                Reconnaitre(choc.collider);
            bool pret = _enVue != null && !_enVue.EnMouvement;
            _ecran.Inviter(pret ? _enVue.Verbe : _voisin != null ? Dialogues.Trouver(_voisin.Id).invite : null, _commandes.ToucheAgir);
        }

        void Reconnaitre(Collider c)
        {
            if (!c.TryGetComponent(out _enVue)) c.TryGetComponent(out _voisin);
        }

        void Aborder(Interlocuteur mort)
        {
            _dialogue = Dialogues.Trouver(mort.Id);
            _joueur.Fixer(mort.Visage);
            Dire(Carnet.Choix(_dialogue.id) == null ? _dialogue.debut : _dialogue.retour);
            Passer(Etat.Dialogue);
        }

        void Dire(string replique)
        {
            _replique = _dialogue.Trouver(replique);
            _depuis = Time.unscaledTime;
            _ecran.Dire(_dialogue, _replique);
        }

        /// <summary>Un même appui ne passe pas deux répliques : la réponse n'est prise qu'après un court délai.</summary>
        void Converser()
        {
            if (_commandes.Pause) { PrendreConge(); return; }
            if (Time.unscaledTime - _depuis < DureeReplique) return;
            if (_replique.reponses.Length == 0) { if (_commandes.Agir) PrendreConge(); }
            else if (_commandes.Valider) _ecran.Valider();
        }

        /// <summary>Réponse choisie à l'écran.</summary>
        public void Repondre(Reponse r)
        {
            if (Etat != Etat.Dialogue || Time.unscaledTime - _depuis < DureeReplique) return;
            if (r.choix.Length > 0) Carnet.Choisir(_dialogue.id, r.choix);
            Dire(r.vers);
        }

        void PrendreConge()
        {
            _joueur.Fixer(null);
            _voisin = null;
            string choix = _dialogue.id == "souche" && _replique.reponses.Length == 0 ? Carnet.Choix("souche") : null;
            if (choix == "coucher") { _couche = false; Passer(Etat.Repos); }
            else if (choix == "retourner")
            {
                Carnet.Repartir();
                Rejoindre(SceneUtility.GetScenePathByBuildIndex(0));
            }
            else Passer(Etat.Marche);
        }

        /// <summary>L'image s'éteint, revient sur le ciel vu depuis le blé, puis laisse place à la fin.</summary>
        void Reposer()
        {
            if (!_couche)
            {
                if (_voile < 1f) return;
                _joueur.Etendre(_lit, _capLit);
                foreach (GameObject o in _bleProche) o.SetActive(true);
                foreach (GameObject o in _bleDessine) o.SetActive(false);
                (_couche, _depuis) = (true, Time.unscaledTime);
            }
            else if (Time.unscaledTime - _depuis > DureeRepos) Passer(Etat.Fin);
        }

        void Agir(Trouvaille t)
        {
            if (t.EnMouvement) return;
            if (!t.Ouverte)
            {
                _sons.Jouer(t.Son);
                t.Ouvrir();
                return;
            }
            Carnet.Ajouter(t.Id);
            _lue = t;
            _retour = Etat.Marche;
            _joueur.Fixer(t.Point);
            if (t.Feuille != null) _joueur.Mains.Prendre(t.Feuille, t.Ciel);
            _sons.Papier();
            _ecran.Lire(Textes.Trouver(t.Id));
            Passer(Etat.Lecture);
        }

        void FinirLecture()
        {
            if (_lue != null) _joueur.Fixer(null);
            _joueur.Mains.Lacher();
            _lue = null;
            Passer(_retour);
        }

        void Ecarte() => _ombre = 1f;
    }
}
