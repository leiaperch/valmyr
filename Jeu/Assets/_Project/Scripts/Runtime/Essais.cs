using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Valmyr
{
    /// <summary>
    /// Essais lancés en ligne de commande dans l'application livrée : -mesure fixe|adapte (fluidité), -vues (captures), -recette a|b|c (parcours joué au clavier : quatre premiers textes, trois derniers, puis relecture de tous, file, menus et sortie du lieu). -lieu <scène> choisit le lieu, le premier par défaut.
    /// Le son est coupé et le résultat est écrit dans le dossier donné par -sortie.
    /// </summary>
    public sealed class Essais : MonoBehaviour
    {
        [Serializable] public struct Vue { public string nom; public Vector3 position; public float lacet, tangage; public bool eclair; }
        /// <summary>Points au sol qui mènent à un texte : le premier est le départ, le dernier la place d'où on le lit.</summary>
        [Serializable] public struct Chemin { public Vector3[] points; }

        const float AttenteVue = 1.4f, DelaiMarche = 45f, Arrivee = 0.45f, Virage = 0.25f;
        const int PremierTextes = 4;

        [SerializeField] Partie _partie;
        [SerializeField] FileDesMorts _file;
        [SerializeField] Ecran _ecran;
        [SerializeField] Finesse _finesse;
        [SerializeField] Ambiance _ambiance;
        [SerializeField] Vue[] _vues;
        [SerializeField] Trouvaille[] _textes;
        [SerializeField] Chemin[] _chemins;
        [Tooltip("Deux points de part et d'autre de la sortie du lieu")] [SerializeField] Vector3[] _bout;
        [SerializeField] Orage _orage;

        // Statiques : le compte rendu suit le joueur d'un lieu à l'autre.
        static readonly StringBuilder _rapport = new StringBuilder();
        static string _sortie;
        static int _echecs;
        static bool _passage, _refait;
        static int _attendu, _gardes;
        static Keyboard _clavier;
        const int ImagesDoux = 30;
        const float EchellePhoto = 2f;
        const int LigneLangue = 8; // rang du réglage de langue, après quatre curseurs et quatre bascules
        const string SansSouris = "Failed to get first mouse position!";

        public static bool EnCours { get; } = new[] { "-mesure", "-isole", "-vues", "-recette", "-mains" }.Any(Environment.GetCommandLineArgs().Contains);

        public void Preparer(Partie partie, FileDesMorts file, Ecran ecran, Finesse finesse, Ambiance ambiance, Vue[] vues, Trouvaille[] textes, Chemin[] chemins, Vector3[] bout, Orage orage)
        {
            (_partie, _file, _ecran, _finesse, _ambiance, _vues, _textes, _chemins, _bout, _orage) = (partie, file, ecran, finesse, ambiance, vues, textes, chemins, bout, orage);
        }

        /// <summary>« -photo » avec « -vues » : images PNG sans interface, calculées en double définition.</summary>
        static bool Photo { get; } = Environment.GetCommandLineArgs().Contains("-photo");

        void Awake()
        {
            string[] a = Environment.GetCommandLineArgs();
            Sons.Muet = EnCours || Array.IndexOf(a, "-muet") >= 0;
            if (!EnCours) return;
            if (_passage) { StartCoroutine(Arriver()); return; }
            int l = Array.IndexOf(a, "-lieu");
            if (l >= 0 && SceneManager.GetActiveScene().name != a[l + 1])
            {
                Carnet.EnRoute = true;
                SceneManager.LoadScene(a[l + 1]);
                return;
            }
            int i = Array.IndexOf(a, "-sortie");
            _sortie = i >= 0 ? a[i + 1] : Application.persistentDataPath;
            Directory.CreateDirectory(_sortie);
            Application.runInBackground = true;
            if (Array.IndexOf(a, "-doux") >= 0)
            {
                QualitySettings.vSyncCount = 0;
                Application.targetFrameRate = ImagesDoux;
            }
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus; // le clavier simule reste actif sans le focus
            IsolerClavier();
            Application.logMessageReceived += Surveiller;
            StartCoroutine(Derouler(a));
        }

        static void Surveiller(string m, string pile, LogType t)
        {
            if (m.StartsWith(SansSouris, StringComparison.Ordinal)) return; // signalé par Unity sur un bureau sans écran
            if (t == LogType.Exception || t == LogType.Error || t == LogType.Assert) Verifier(false, "erreur : " + m);
        }

        /// <summary>Seul un clavier virtuel pilote les essais : la souris et le clavier réels sont ignorés.</summary>
        static void IsolerClavier()
        {
            foreach (InputDevice d in InputSystem.devices.ToArray()) InputSystem.DisableDevice(d);
            _clavier = InputSystem.AddDevice<Keyboard>("ClavierEssais");
        }

        IEnumerator Derouler(string[] a)
        {
            yield return new WaitForSecondsRealtime(2f);
            if (Array.IndexOf(a, "-vues") >= 0) yield return Vues(Array.IndexOf(a, "-seule") is int s && s >= 0 ? a[s + 1] : null);
            if (Array.IndexOf(a, "-mesure") >= 0) yield return Mesurer(a[Array.IndexOf(a, "-mesure") + 1] == "adapte");
            else if (Array.IndexOf(a, "-isole") >= 0) yield return Isoler(a[Array.IndexOf(a, "-isole") + 1].Split(','));
            if (Array.IndexOf(a, "-recette") >= 0) yield return Recette(a[Array.IndexOf(a, "-recette") + 1]);
            if (Array.IndexOf(a, "-mains") >= 0) yield return Spectres(a[Array.IndexOf(a, "-mains") + 1]);
            if (!_passage) Conclure();
        }

        /// <summary>Photographie la lecture d'un texte à chaque étape de l'avancée des mains vers le spectre.</summary>
        IEnumerator Spectres(string id)
        {
            yield return Lancer();
            int i = Array.FindIndex(_textes, x => x.Id == id);
            _partie.Joueur.Placer(_chemins[i].points[^1] + Vector3.up * 0.15f, 0f);
            foreach (float s in new[] { 0f, 0.15f, 0.3f, 0.5f, 0.7f, 0.94f })
            {
                Mains.Impose = s;
                yield return new WaitForSeconds(0.4f);
                yield return Viser(_textes[i].Point.position);
                yield return Presser(Key.E);
                yield return new WaitForSeconds(1.4f);
                if (_partie.Etat != Etat.Lecture) { yield return Presser(Key.E); yield return new WaitForSeconds(1.4f); }
                Verifier(_partie.Etat == Etat.Lecture, "mains à " + s.ToString("F2", CultureInfo.InvariantCulture));
                yield return Capturer("mains_" + (int)(s * 100f));
                yield return Presser(Key.E);
                yield return new WaitForSeconds(0.9f);
            }
        }

        /// <summary>Suite de la recette dans le lieu suivant, après le fondu.</summary>
        IEnumerator Arriver()
        {
            yield return new WaitForSecondsRealtime(4.5f);
            Verifier(SceneManager.GetActiveScene().buildIndex == _attendu, "le lieu suivant s'ouvre (" + SceneManager.GetActiveScene().name + ")");
            Verifier(_partie.Etat == (_refait ? Etat.Reveil : Etat.Marche) && Time.timeScale == 1f, _refait ? "Josse se réveille au bord de la route" : "la marche reprend sans écran de titre");
            Verifier(_partie.Trouves.Count == _gardes, "les textes du lieu précédent sont gardés (" + _partie.Trouves.Count + ")");
            yield return Capturer("arrivee");
            Conclure();
        }

        static void Conclure()
        {
            Noter(_echecs == 0 ? "RESULTAT ok" : "RESULTAT " + _echecs + " echec(s)");
            Application.Quit(_echecs == 0 ? 0 : 1);
        }

        static void Noter(string ligne)
        {
            _rapport.AppendLine(ligne);
            File.WriteAllText(Path.Combine(_sortie, "rapport.txt"), _rapport.ToString());
        }

        static void Verifier(bool vrai, string quoi)
        {
            if (!vrai) _echecs++;
            Noter((vrai ? "ok     " : "ECHEC  ") + quoi);
        }

        IEnumerator Capturer(string nom)
        {
            yield return new WaitForEndOfFrame();
            Texture2D t = ScreenCapture.CaptureScreenshotAsTexture();
            if (Photo) File.WriteAllBytes(Path.Combine(_sortie, nom + ".png"), t.EncodeToPNG());
            else File.WriteAllBytes(Path.Combine(_sortie, nom + ".jpg"), t.EncodeToJPG(90));
            Destroy(t);
        }

        IEnumerator Vues(string seule)
        {
            if (Photo)
            {
                _finesse.Figee = true;
                ((UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline).renderScale = EchellePhoto;
            }
            if (seule == null) yield return Capturer("00_titre");
            yield return Lancer();
            if (Photo) _ecran.GetComponentInParent<Canvas>().enabled = false;
            foreach (Vue v in _vues)
            {
                if (seule != null && !v.nom.Contains(seule)) continue;
                _partie.Joueur.Placer(v.position, v.lacet);
                _partie.Joueur.Orienter(v.lacet, v.tangage);
                yield return null;
                _ambiance.Habituer(_ambiance.EstDedans(v.position + Vector3.up));
                if (_orage != null) _orage.Figer(v.eclair ? 0 : -1);
                yield return new WaitForSecondsRealtime(AttenteVue);
                yield return Capturer(v.nom);
            }
        }

        IEnumerator Lancer()
        {
            if (_partie.Etat == Etat.Titre) _partie.Commencer();
            yield return SeRelever();
            yield return new WaitForSecondsRealtime(3f); // fin du fondu d'arrivée
        }

        IEnumerator Mesurer(bool libre)
        {
            QualitySettings.vSyncCount = 0;
            yield return Lancer();
            _finesse.Figee = !libre;
            foreach (Vue v in _vues)
            {
                _partie.Joueur.Placer(v.position, v.lacet);
                _partie.Joueur.Orienter(v.lacet, v.tangage);
                yield return new WaitForSecondsRealtime(libre ? 3f : 0.6f);
                var t = new List<float>();
                double gpu = 0, cpu = 0;
                int n = 0;
                var f = new FrameTiming[1];
                for (float fin = Time.realtimeSinceStartup + 1.5f; Time.realtimeSinceStartup < fin;)
                {
                    yield return null;
                    t.Add(Time.unscaledDeltaTime * 1000f);
                    FrameTimingManager.CaptureFrameTimings();
                    if (FrameTimingManager.GetLatestTimings(1, f) == 0) continue;
                    gpu += f[0].gpuFrameTime;
                    cpu += f[0].cpuMainThreadFrameTime;
                    n++;
                }
                t.Sort();
                Noter(string.Format(CultureInfo.InvariantCulture, "{0,-9}{1,-14} mediane {2,5:F1} ms  p95 {3,5:F1} ms  gpu {4,5:F1}  cpu {5,5:F1}  echelle {6:F2}", libre ? "adapte" : "fixe", v.nom, t[t.Count / 2], t[t.Count * 95 / 100], gpu / Math.Max(1, n), cpu / Math.Max(1, n), _finesse.Echelle));
            }
        }

        /// <summary>Temps de carte graphique de chaque vue, tout affiché puis avec un élément coupé à la fois.</summary>
        IEnumerator Isoler(string[] noms)
        {
            const float pleine = 1f;
            QualitySettings.vSyncCount = 0;
            yield return Lancer();
            _finesse.Figee = true;
            var pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            pipeline.renderScale = pleine;
            ILookup<string, Renderer> matieres = FindObjectsByType<Renderer>(FindObjectsSortMode.None).Where(r => r.enabled && r.sharedMaterial != null).ToLookup(r => r.sharedMaterial.shader.name);
            foreach (Vue v in _vues.Where(v => noms.Contains(v.nom)))
            {
                _partie.Joueur.Placer(v.position, v.lacet);
                _partie.Joueur.Orienter(v.lacet, v.tangage);
                yield return new WaitForSecondsRealtime(1f);
                yield return Chronometrer(v.nom, "tout");
                pipeline.renderScale = pleine / 2f;
                yield return Chronometrer(v.nom, "quart des pixels");
                pipeline.renderScale = pleine;
                float ombres = pipeline.shadowDistance;
                pipeline.shadowDistance = 0f;
                yield return Chronometrer(v.nom, "sans ombres");
                pipeline.shadowDistance = ombres;
                foreach (IGrouping<string, Renderer> g in matieres)
                {
                    Renderer[] coupes = g.Where(r => r != null && r.enabled).ToArray();
                    foreach (Renderer r in coupes) r.enabled = false;
                    yield return Chronometrer(v.nom, "sans " + g.Key + " (" + coupes.Length + ")");
                    foreach (Renderer r in coupes) if (r != null) r.enabled = true;
                }
                yield return Chronometrer(v.nom, "tout, relevé final");
            }
        }

        IEnumerator Chronometrer(string vue, string quoi)
        {
            const float repos = 0.35f, duree = 0.9f;
            yield return new WaitForSecondsRealtime(repos);
            var temps = new List<double>();
            var f = new FrameTiming[1];
            for (float fin = Time.realtimeSinceStartup + duree; Time.realtimeSinceStartup < fin;)
            {
                yield return null;
                FrameTimingManager.CaptureFrameTimings();
                if (FrameTimingManager.GetLatestTimings(1, f) == 1 && f[0].gpuFrameTime > 0) temps.Add(f[0].gpuFrameTime);
            }
            temps.Sort();
            Noter(string.Format(CultureInfo.InvariantCulture, "isole  {0,-14} {1,-40} gpu {2,5:F1} ms", vue, quoi, temps.Count == 0 ? 0 : temps[temps.Count / 2]));
        }

        /// <summary>Attend la fin du réveil, écourté par la touche d'action.</summary>
        IEnumerator SeRelever()
        {
            yield return null;
            if (_partie.Etat != Etat.Reveil) yield break;
            yield return Presser(Key.E);
            for (float t = 0f; t < 12f && _partie.Etat == Etat.Reveil; t += Time.unscaledDeltaTime) yield return null;
        }

        IEnumerator Recette(string partie)
        {
            _finesse.Figee = true;
            if (partie == "bete") { yield return Bete(); yield break; }
            if (partie == "parole") { yield return Parler(); yield break; }
            if (partie.StartsWith("fin_")) { yield return Finir(partie.Substring(4)); yield break; }
            if (partie == "langue") { yield return ChangerDeLangue(); yield break; }
            if (partie == "presence") { yield return Presences(); yield break; }
            if (SceneManager.GetActiveScene().buildIndex == 0)
            {
                Verifier(_partie.Etat == Etat.Titre, "le jeu s'ouvre sur le titre");
                yield return Presser(Key.Enter);
                Verifier(_partie.Etat == Etat.Reveil, "le père se réveille au bord de la route");
                for (int k = 1; k <= 3; k++) { yield return new WaitForSecondsRealtime(1.9f); yield return Capturer("reveil_" + k); }
                yield return SeRelever();
            }
            Verifier(_partie.Etat == Etat.Marche, "la marche commence");
            yield return new WaitForSecondsRealtime(2f);
            bool relecture = partie == "c";
            int debut = partie == "b" ? Mathf.Min(PremierTextes, _textes.Length) : 0, bout = partie == "a" ? Mathf.Min(PremierTextes, _textes.Length) : _textes.Length;
            for (int i = debut; i < bout; i++)
            {
                Trouvaille t = _textes[i];
                Vector3[] chemin = _chemins[i].points;
                int depart = relecture ? chemin.Length - 1 : 0;
                _partie.Joueur.Placer(chemin[depart] + Vector3.up * 0.15f, 0f);
                yield return null;
                for (int k = depart + 1; k < chemin.Length; k++) yield return Marcher(chemin[k], t.Id + " : accès à pied " + k + "/" + (chemin.Length - 1), k == chemin.Length - 1);
                yield return new WaitForSeconds(0.5f);
                float marche = _partie.Joueur.transform.position.y - chemin[^1].y;
                Verifier(Mathf.Abs(marche) < 0.6f, t.Id + " : à la bonne hauteur (" + marche.ToString("F2") + " m)");
                yield return Viser(t.Point.position);
                Verifier(_partie.EnVue == t, t.Id + " : visé, invite « " + _ecran.InviteLue + " »");
                yield return Capturer("texte_" + t.Id + "_a");
                if (_partie.EnVue == t && !t.Ouverte)
                {
                    yield return Presser(Key.E);
                    yield return new WaitForSeconds(2f);
                    Verifier(t.Ouverte, t.Id + " : le geste découvre le texte");
                    yield return Viser(t.Point.position);
                }
                yield return Presser(Key.E);
                yield return new WaitForSeconds(1.2f);
                Verifier(_partie.Etat == Etat.Lecture && _ecran.TexteLu == Textes.Trouver(t.Id).corps, t.Id + " : le texte s'affiche");
                yield return Capturer("texte_" + t.Id + "_b");
                yield return Presser(Key.E);
                yield return new WaitForSeconds(0.9f);
                Verifier(_partie.Etat == Etat.Marche, t.Id + " : retour à la marche");
            }
            if (!relecture)
            {
                Verifier(_partie.Trouves.Count == bout - debut, "les textes lus sont comptés (" + _partie.Trouves.Count + ")");
                yield break;
            }
            Verifier(_partie.Trouves.Count == _textes.Length, "tous les textes sont comptés (" + _partie.Trouves.Count + ")");
            yield return File_();
            yield return Presser(Key.Escape);
            Verifier(_partie.Etat == Etat.Pause && Time.timeScale == 0f, "Échap met en pause");
            yield return new WaitForSecondsRealtime(0.5f);
            yield return Capturer("pause");
            yield return Presser(Key.DownArrow);
            yield return Presser(Key.DownArrow);
            yield return Presser(Key.Enter);
            yield return new WaitForSecondsRealtime(0.5f);
            yield return Capturer("reglages");
            yield return Presser(Key.Escape);
            Verifier(_partie.Etat == Etat.Marche && Time.timeScale == 1f, "Échap reprend la marche");
            _partie.Joueur.Placer(_bout[0] + Vector3.up * 0.2f, 0f);
            (_attendu, _gardes) = (SceneManager.GetActiveScene().buildIndex + 1, _partie.Trouves.Count);
            _passage = _attendu < SceneManager.sceneCountInBuildSettings;
            yield return Marcher(_bout[1], "la route mène à la sortie");
            Verifier(_partie.Etat == (_passage ? Etat.Passage : Etat.Fin), "la sortie du lieu est franchie");
            yield return new WaitForSeconds(0.8f);
            if (_passage) yield break;
            yield return Capturer("fin");
        }

        /// <summary>Bascule la langue depuis le titre puis depuis la pause, et remet le réglage du joueur en l'état.</summary>
        IEnumerator ChangerDeLangue()
        {
            bool avant = Preferences.Anglais;
            Verifier(Affiche(avant ? "Settings" : "Réglages"), "le titre s'affiche dans la langue réglée");
            yield return AllerALaLangue(1);
            for (int k = 0; k < 3; k++)
            {
                yield return Presser(Key.Enter);
                yield return new WaitForSecondsRealtime(0.3f);
                bool anglais = k % 2 == 0 ? !avant : avant;
                Verifier(Langue.Anglais == anglais && Affiche(anglais ? "Settings" : "Réglages") && !Affiche(anglais ? "Réglages" : "Settings"), "titre, bascule " + (k + 1) + " : " + (anglais ? "anglais" : "français"));
                yield return Capturer("langue_titre_" + k);
            }
            yield return Presser(Key.DownArrow);
            yield return Presser(Key.Enter);
            yield return new WaitForSecondsRealtime(0.6f);
            yield return Capturer("langue_titre_retour");
            yield return Presser(Key.Enter);
            Verifier(_partie.Etat == Etat.Reveil, "la partie se lance après la bascule");
            yield return SeRelever();
            yield return new WaitForSecondsRealtime(3f);
            yield return LireEnLangue("a");
            yield return Presser(Key.Escape);
            yield return new WaitForSecondsRealtime(0.5f);
            Verifier(_partie.Etat == Etat.Pause && Affiche(Langue.Anglais ? "Back to the road" : "Reprendre la route"), "la pause suit la langue");
            yield return Capturer("langue_pause");
            yield return AllerALaLangue(2);
            yield return Presser(Key.Enter);
            yield return new WaitForSecondsRealtime(0.3f);
            Verifier(Langue.Anglais == avant && _partie.Etat == Etat.Pause, "pause, bascule : langue de départ");
            yield return Presser(Key.DownArrow);
            yield return Presser(Key.Enter);
            yield return new WaitForSecondsRealtime(0.6f);
            Verifier(Affiche(avant ? "Halt" : "Halte"), "Retour ramène à la pause");
            yield return Presser(Key.Escape);
            Verifier(_partie.Etat == Etat.Marche && Time.timeScale == 1f, "Échap reprend la marche");
            yield return LireEnLangue("b");
            Preferences.Anglais = avant;
            PlayerPrefs.Save();
        }

        IEnumerator AllerALaLangue(int reglages)
        {
            for (int k = 0; k < reglages; k++) yield return Presser(Key.DownArrow);
            yield return Presser(Key.Enter);
            yield return new WaitForSecondsRealtime(0.6f);
            for (int k = 0; k < LigneLangue; k++) yield return Presser(Key.DownArrow);
            GameObject ligne = EventSystem.current.currentSelectedGameObject;
            Verifier(ligne != null && ligne.TryGetComponent(out Text t) && t.text.StartsWith("Langu", StringComparison.Ordinal), "les flèches passent par chaque réglage jusqu'à la langue");
        }

        /// <summary>Lit le premier texte du lieu : la feuille du décor et l'écran doivent être dans la langue du jeu.</summary>
        IEnumerator LireEnLangue(string nom)
        {
            Trouvaille t = _textes[0];
            _partie.Joueur.Placer(_chemins[0].points[^1] + Vector3.up * 0.15f, 0f);
            yield return new WaitForSeconds(0.6f);
            yield return Viser(t.Point.position);
            Verifier(_ecran.InviteLue == t.Verbe, nom + " : invite « " + _ecran.InviteLue + " »");
            yield return Capturer("langue_" + nom + "_decor");
            yield return Presser(Key.E);
            yield return new WaitForSeconds(1.2f);
            Verifier(_partie.Etat == Etat.Lecture && _ecran.TexteLu == Textes.Trouver(t.Id).corps, nom + " : « " + _ecran.TexteLu.Substring(0, 24) + " »");
            yield return Capturer("langue_" + nom + "_lecture");
            yield return Presser(Key.E);
            yield return new WaitForSeconds(0.9f);
        }

        static bool Affiche(string phrase) => FindObjectsByType<Text>(FindObjectsSortMode.None).Any(t => t.text == phrase);

        IEnumerator File_()
        {
            if (_file.Morts.Length == 0) { Verifier(SceneManager.GetActiveScene().name == "Levant", "aucun mort sur la route"); yield break; }
            Mort m = null;
            foreach (Mort x in _file.Morts) if (x.Avance > 60f && x.Avance < 80f) { m = x; break; }
            if (m == null) { Verifier(false, "un mort marche près du départ"); yield break; }
            Vector3 p = _file.Point(m.Avance + 2.2f, m.Ecart, out Vector3 d);
            _partie.Joueur.Placer(p + Vector3.up * 0.1f, Quaternion.LookRotation(-d).eulerAngles.y);
            float debut = Time.time;
            while (!m.Arrete && Time.time - debut < 6f) yield return null;
            Verifier(m.Arrete, "le mort s'arrête devant le joueur");
            yield return new WaitForSeconds(1.8f);
            yield return Capturer("mort_arrete");
            Vector3 avant = _partie.Joueur.transform.position;
            yield return new WaitForSeconds(3f);
            Verifier(Vector3.Distance(avant, _partie.Joueur.transform.position) > 0.6f, "le joueur est écarté de la file");
            yield return new WaitForSeconds(1.5f);
            Verifier(!m.Arrete, "la file repart");
        }

        static string Autour(Joueur j)
        {
            Vector3 p = j.transform.position;
            return string.Join(", ", Physics.OverlapCapsule(p + Vector3.up * 0.6f, p + Vector3.up * 1.9f, 0.5f).Where(c => c.gameObject != j.gameObject).Select(c => c.name).Distinct());
        }

        IEnumerator Marcher(Vector3 but, string quoi, bool dire = true)
        {
            Joueur j = _partie.Joueur;
            float debut = Time.time, reste = 99f;
            while (Time.time - debut < DelaiMarche)
            {
                Vector3 v = but - j.transform.position;
                v.y = 0f;
                reste = v.magnitude;
                if (reste < (dire ? Arrivee : Virage) || _partie.Etat != Etat.Marche) break;
                j.Orienter(Quaternion.LookRotation(v).eulerAngles.y, 0f);
                Tenir(Key.W);
                yield return null;
            }
            if (dire || reste >= Arrivee) Tenir();
            if (dire || reste >= Arrivee) Verifier(reste < Arrivee || _partie.Etat == Etat.Fin || _partie.Etat == Etat.Passage, quoi + (reste < Arrivee ? "" : " (reste " + reste.ToString("F1") + " m, bloqué en " + j.transform.position + " par " + Autour(j) + ")"));
        }

        /// <summary>Toutes les conversations du lieu, réponse par réponse, au clavier : chaque chemin fait son choix et rend la main.</summary>
        IEnumerator Parler()
        {
            foreach (Interlocuteur mort in FindObjectsByType<Interlocuteur>(FindObjectsSortMode.None))
            {
                Dialogue d = Dialogues.Trouver(mort.Id);
                Joueur j = _partie.Joueur;
                Vector3 loin = mort.Abord + (mort.Abord - mort.transform.position).normalized * 4f;
                j.Placer(loin + Vector3.up * 0.15f, 0f);
                yield return Viser(mort.Visage.position);
                yield return new WaitForSeconds(3.5f);
                Verifier(mort.Tete == 0f, mort.Id + " : tête baissée tant qu'on est loin");
                yield return Capturer(mort.Id + "_loin");
                j.Placer(mort.Abord + Vector3.up * 0.15f, 0f);
                yield return Viser(mort.Visage.position);
                yield return Capturer(mort.Id + "_baissee");
                yield return Approcher(mort);
                yield return new WaitForSeconds(3f);
                Verifier(mort.Tete == 1f, mort.Id + " : relève la tête à l'approche");
                yield return Viser(mort.Visage.position);
                Verifier(_partie.Voisin == mort && _ecran.InviteLue == d.invite, mort.Id + " : invite « " + _ecran.InviteLue + " »");
                yield return Capturer(mort.Id + "_relevee");

                yield return Presser(Key.E);
                yield return new WaitForSecondsRealtime(0.5f);
                Verifier(_partie.Etat == Etat.Dialogue, mort.Id + " : la conversation s'ouvre");
                yield return Presser(Key.Escape);
                Verifier(_partie.Etat == Etat.Marche && Carnet.Choix(d.id) == null, mort.Id + " : Échap rend la main sans rien décider");

                var chemins = new List<int[]>();
                Suivre(d, d.debut, new List<int>(), chemins);
                chemins.RemoveAll(c => Decision(d, c) is "coucher" or "retourner");
                for (int c = 0; c < chemins.Count; c++) yield return Repondre(mort, d, chemins[c], c);
                int[] depart = chemins.Find(c => Convainc(Decision(d, c)));
                int[] reste = chemins.FindLast(c => !Convainc(Decision(d, c)));
                yield return Repondre(mort, d, reste, chemins.Count);

                yield return Viser(mort.Visage.position);
                yield return Presser(Key.E);
                yield return new WaitForSecondsRealtime(0.6f);
                Verifier(_ecran.ParoleLue == d.Trouver(d.retour).texte, mort.Id + " : le choix fait, il ne repose pas la question");
                yield return Presser(Key.E);
                Verifier(_partie.Etat == Etat.Marche, mort.Id + " : la marche reprend");
                if (depart == null) continue;
                yield return Repondre(mort, d, depart, chemins.Count + 1);
                yield return Viser(mort.Visage.position);
                Verifier(_partie.Voisin == null && mort.gameObject.activeInHierarchy, mort.Id + " : convaincu, il se tait et reste tant qu'on le regarde");
                yield return Viser(2f * j.Yeux.transform.position - mort.Visage.position);
                yield return new WaitForSeconds(0.3f);
                Verifier(!mort.gameObject.activeInHierarchy, mort.Id + " : parti dès qu'on se détourne");
                yield return Viser(mort.Visage.position);
                yield return Capturer(mort.Id + "_parti");
            }
        }

        const string ToutLaisser = "soeur=laisser,forgeron=laisser,bol=laisser,passeur=laisser,primas=laisser", ToutEmmener = "soeur=laisser,forgeron=emmener,bol=emmener,passeur=emmener,primas=porter";

        static bool Convainc(string choix) => choix is "emmener" or "porter" or "file";

        /// <summary>Choix pris au bout de ce chemin de réponses.</summary>
        static string Decision(Dialogue d, int[] chemin)
        {
            Replique r = d.Trouver(d.debut);
            string choix = "";
            foreach (int i in chemin)
            {
                if (r.reponses[i].choix.Length > 0) choix = r.reponses[i].choix;
                r = d.Trouver(r.reponses[i].vers);
            }
            return choix;
        }

        /// <summary>Une fin jouée jusqu'au bout depuis la vieille femme.</summary>
        IEnumerator Finir(string choix)
        {
            Interlocuteur mort = FindFirstObjectByType<Interlocuteur>();
            Dialogue d = Dialogues.Trouver(mort.Id);
            var chemins = new List<int[]>();
            Suivre(d, d.debut, new List<int>(), chemins);
            Carnet.Vider();
            Verifier(!Carnet.Permet("dit") && !Carnet.Permet("reste"), "sans rencontre, seule la première fin est proposée");
            Carnet.Poser(ToutEmmener);
            Verifier(Carnet.Permet("dit") && !Carnet.Permet("reste"), "tous convaincus, personne à retourner chercher");
            Carnet.Poser(ToutLaisser);
            Verifier(Carnet.Permet("dit") && Carnet.Permet("reste"), "tous laissés, les trois fins sont proposées");
            Carnet.Poser(ToutLaisser.Replace("forgeron=laisser", "forgeron=emmener"));
            _partie.Joueur.Placer(mort.Abord + Vector3.up * 0.15f, 0f);
            yield return Approcher(mort);
            yield return new WaitForSeconds(3f);
            yield return Converser(mort, d, chemins.Find(c => Decision(d, c) == choix), 0);
            yield return new WaitForSecondsRealtime(0.3f);
            if (choix == "rentrer") { Verifier(_partie.Etat == Etat.Marche, "la marche reprend vers la Souche"); yield break; }
            if (choix == "coucher")
            {
                Verifier(_partie.Etat == Etat.Repos, "Josse se couche dans le blé");
                yield return new WaitForSecondsRealtime(8f);
                yield return Capturer("fin_coucher_ble");
                Verifier(Camera.main != null, "le ciel se voit depuis le blé");
                yield return new WaitForSecondsRealtime(8f);
                Verifier(_partie.Etat == Etat.Fin, "la fin s'affiche");
                yield return Capturer("fin_coucher_ecran");
                yield break;
            }
            Verifier(_partie.Etat == Etat.Passage, "Josse repart vers l'auberge");
            (_passage, _refait, _attendu, _gardes) = (true, true, 0, _partie.Trouves.Count);
            Verifier(Carnet.Choix("forgeron") == "emmener" && Carnet.Choix("bol") == null && Carnet.Choix("soeur") == "laisser", "les convaincus restent convaincus, les autres peuvent l'être encore");
        }

        static void Suivre(Dialogue d, string replique, List<int> pris, List<int[]> chemins)
        {
            Reponse[] r = d.Trouver(replique).reponses;
            if (r.Length == 0) chemins.Add(pris.ToArray());
            for (int i = 0; i < r.Length; i++) Suivre(d, r[i].vers, new List<int>(pris) { i }, chemins);
        }

        IEnumerator Approcher(Interlocuteur mort)
        {
            const float distance = 1.7f;
            float debut = Time.time;
            while (Vector3.Distance(Vector3.Scale(_partie.Joueur.transform.position - mort.Visage.position, new Vector3(1f, 0f, 1f)), Vector3.zero) > distance && Time.time - debut < 12f)
            {
                _partie.Joueur.Orienter(Quaternion.LookRotation(mort.Visage.position - _partie.Joueur.transform.position).eulerAngles.y, 20f);
                Tenir(Key.W);
                yield return null;
            }
            Tenir();
            Verifier(Time.time - debut < 12f, mort.Id + " : on l'atteint à pied depuis la place d'abord");
        }

        IEnumerator Repondre(Interlocuteur mort, Dialogue d, int[] chemin, int numero)
        {
            Carnet.Poser(d.id == "souche" ? ToutLaisser : "");
            yield return Converser(mort, d, chemin, numero);
            Verifier(_partie.Etat == Etat.Marche, d.id + " " + numero + " : la marche reprend");
        }

        IEnumerator Converser(Interlocuteur mort, Dialogue d, int[] chemin, int numero)
        {
            yield return Viser(mort.Visage.position);
            yield return Presser(Key.E);
            Replique r = d.Trouver(d.debut);
            string choix = null;
            foreach (int i in chemin)
            {
                yield return new WaitForSecondsRealtime(0.6f);
                Verifier(_ecran.ParoleLue == r.texte, d.id + " " + numero + " : « " + r.id + " »");
                if (numero == 0 || r.reponses.Length > 1 && i == 1) yield return Capturer(d.id + "_" + numero + "_" + r.id);
                for (int k = 0; k < i; k++) yield return Presser(Key.DownArrow);
                yield return Presser(i % 2 == 0 ? Key.E : Key.Enter);
                if (r.reponses[i].choix.Length > 0) choix = r.reponses[i].choix;
                r = d.Trouver(r.reponses[i].vers);
            }
            yield return new WaitForSecondsRealtime(0.6f);
            Verifier(_ecran.ParoleLue == r.texte && Carnet.Choix(d.id) == choix, d.id + " " + numero + " : « " + r.id + " », choix gardé « " + Carnet.Choix(d.id) + " »");
            yield return Capturer(d.id + "_" + numero + "_" + r.id);
            yield return Presser(Key.E);
        }

        IEnumerator Bete()
        {
            Rodeur r = FindFirstObjectByType<Rodeur>();
            Vector3[] pas = r.Ponton;
            yield return new WaitForSecondsRealtime(2f);
            _partie.Joueur.Placer(pas[0] + Vector3.up * 0.15f, 0f);
            yield return null;
            Verifier(!r.Visible, "rien dans l'eau avant l'heure");
            bool nage = false;
            int n = 0;
            for (int k = 1; k < pas.Length && r.Age < 0f; k++)
            {
                yield return Marcher(pas[k], "ponton " + k, false);
                if (!r.Visible) continue;
                nage = true;
                yield return Viser(r.transform.position);
                yield return Capturer("bete_nage_" + n++);
            }
            Tenir();
            Verifier(nage, "il suit à la nage");
            Verifier(r.Age >= 0f, "il se dresse devant le ponton");
            for (n = 0; !r.Fini && n < 40; n++)
            {
                yield return Viser(r.Tete);
                yield return Capturer("bete_leve_" + Mathf.RoundToInt(r.Age * 10f).ToString("000"));
                yield return new WaitForSeconds(0.55f);
            }
            Verifier(r.Fini && !r.Visible, "il replonge et disparaît");
            Verifier(_partie.Etat == Etat.Marche, "le joueur n'a rien");
        }

        /// <summary>Relève à chaque image les étapes jouées, y compris pendant que le joueur marche.</summary>
        static IEnumerator Noter(Dictionary<Presence, HashSet<int>> notes)
        {
            while (true)
            {
                foreach (KeyValuePair<Presence, HashSet<int>> n in notes) if (n.Key.Visible) n.Value.Add(n.Key.Rang);
                yield return null;
            }
        }

        /// <summary>Suit le trajet de guet de chaque créature d'ambiance, puis la regarde vivre ses étapes sans qu'elle gêne le joueur.</summary>
        IEnumerator Presences()
        {
            const int regards = 45;
            const float pause = 0.6f;
            if (_partie.Etat == Etat.Titre) { yield return null; yield return Presser(Key.Enter); }
            yield return SeRelever();
            Dictionary<Presence, HashSet<int>> notes = FindObjectsByType<Presence>(FindObjectsSortMode.None).ToDictionary(p => p, _ => new HashSet<int>());
            StartCoroutine(Noter(notes));
            foreach (Presence p in notes.Keys.OrderBy(p => p.Guet[0].z).ToArray())
            {
                Vector3[] pas = p.Guet;
                _partie.Joueur.Placer(pas[0] + Vector3.up * 0.15f, 0f);
                yield return null;
                var vues = new HashSet<int>();
                for (int k = 1; k < pas.Length; k++)
                {
                    yield return Marcher(pas[k], p.name + " : guet " + k, false);
                    if (p.Visible) vues.Add(p.Rang);
                }
                Tenir();
                for (int n = 0; n < regards && !p.Finie && vues.Count < p.Nombre; n++)
                {
                    if (p.Visible) yield return Viser(p.Visage);
                    if (p.Visible && vues.Add(p.Rang) || n % 9 == 0) yield return Capturer("presence_" + p.name.Replace(' ', '_') + "_" + p.Rang + "_" + n);
                    yield return new WaitForSeconds(pause);
                }
                Verifier(notes[p].Count > 0, p.name + " : visible, étapes vues " + string.Join(" ", notes[p].OrderBy(r => r)) + " sur " + p.Nombre);
                Verifier(_partie.Etat == Etat.Marche, p.name + " : le joueur n'a rien");
            }
        }

        IEnumerator Viser(Vector3 p)
        {
            for (int i = 0; i < 3; i++)
            {
                Vector3 a = Quaternion.LookRotation(p - _partie.Joueur.Yeux.transform.position).eulerAngles;
                _partie.Joueur.Orienter(a.y, a.x > 180f ? a.x - 360f : a.x);
                yield return new WaitForSeconds(0.15f);
            }
        }

        static void Tenir(params Key[] touches) => InputSystem.QueueStateEvent(_clavier, new KeyboardState(touches));

        static IEnumerator Presser(Key touche)
        {
            Tenir(touche);
            yield return new WaitForSecondsRealtime(0.12f);
            Tenir();
            yield return new WaitForSecondsRealtime(0.12f);
        }
    }
}
