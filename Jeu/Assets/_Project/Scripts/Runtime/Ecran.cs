using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using static Valmyr.Langue;

namespace Valmyr
{
    /// <summary>Interface : titre, invite, lecture, conversation, pause, réglages et fin. Tout est aligné à gauche, l'image reste visible à droite.</summary>
    public sealed class Ecran : MonoBehaviour
    {
        const int TailleCorps = 34, TailleReponse = 32, TailleMenu = 36, TailleNote = 25, TailleTitre = 104;
        const float Marge = 120f, LargeurMenu = 700f, LargeurLecture = 800f, Fondu = 5f, RetardAnnonce = 2.2f, DureeAnnonce = 6f;
        static readonly Color Clair = new Color(0.93f, 0.9f, 0.85f), Doux = new Color(0.72f, 0.69f, 0.65f), Vif = new Color(1f, 0.74f, 0.5f), Voile = new Color(0.02f, 0.018f, 0.018f, 0.9f);

        static readonly Dictionary<string, string> Reprises = new Dictionary<string, string>
        {
            ["Pic"] = "Reprendre au Pic d'Uzhrael",
            ["Abbaye"] = "Reprendre à l'Abbaye d'Ilvena",
            ["Brume"] = "Reprendre dans la Brume",
            ["Paludes"] = "Reprendre dans les Paludes",
            ["Faubourgs"] = "Reprendre dans les Faubourgs",
            ["Cimetiere"] = "Reprendre au cimetière",
            ["Suies"] = "Reprendre dans les Suies",
            ["Mechanarium"] = "Reprendre au Mechanarium",
            ["Ossarium"] = "Reprendre dans l'Ossarium",
            ["Levant"] = "Reprendre dans la galerie du levant",
        };

        [SerializeField] Font _romain;
        [SerializeField] Font _capitales;
        [SerializeField] Partie _partie;
        [SerializeField] Texture2D _degrade;

        CanvasGroup _titre, _invite, _lecture, _pause, _reglages, _recueil, _fin, _annonce, _dialogue;
        readonly List<CanvasGroup> _tous = new List<CanvasGroup>();
        Text _touche, _verbe, _genre, _nom, _corps, _compte, _mot, _lieu, _qui, _parole, _conge;
        float _tenue;
        RectTransform _listeTextes, _reponses;
        GameObject _ligneLangue;
        Image _noir;
        bool _reglagesEnPause;
        string _arrivee = "";
        CanvasGroup _montre;

        public string TexteLu => _corps.text;
        public string ParoleLue => _parole.text;
        public string InviteLue => _invite.alpha > 0f ? _verbe.text : null;

        public void Preparer(Font romain, Font capitales, Partie partie, Texture2D degrade)
        {
            (_romain, _capitales, _partie, _degrade) = (romain, capitales, partie, degrade);
        }

        void Awake()
        {
            _noir = Creer<Image>("Noir", transform);
            Etirer(_noir.rectTransform);
            _noir.color = Color.clear;
            _noir.raycastTarget = false;
            Batir();
        }

        void Batir()
        {
            Langue.Ecrire();
            BatirTitre();
            BatirInvite();
            BatirLecture();
            BatirDialogue();
            BatirPause();
            BatirReglages();
            BatirRecueil();
            BatirFin();
            BatirAnnonce();
            foreach (CanvasGroup g in _tous) { g.alpha = 0f; g.blocksRaycasts = g.interactable = false; }
        }

        /// <summary>Refait toute l'interface dans l'autre langue et revient sur la ligne du réglage.</summary>
        void ChangerLangue()
        {
            Preferences.Anglais = !Preferences.Anglais;
            float tenue = _tenue;
            for (int i = transform.childCount - 1; i >= 0; i--) if (transform.GetChild(i) != _noir.transform) Retirer(transform.GetChild(i).gameObject);
            _tous.Clear();
            Batir();
            _lieu.text = Traduire(_arrivee);
            _tenue = tenue;
            Ouvrir(_reglages);
            _reglages.alpha = 1f;
            EventSystem.current.SetSelectedGameObject(_ligneLangue);
        }

        void Update()
        {
            float pas = Time.unscaledDeltaTime * Fondu;
            foreach (CanvasGroup g in _tous)
                if (g != _invite) g.alpha = Mathf.MoveTowards(g.alpha, g == _montre ? 1f : 0f, pas);
            if (_montre == null) _tenue += Time.unscaledDeltaTime;
            _annonce.alpha = _montre != null ? 0f : Mathf.Clamp01((_tenue - RetardAnnonce) / 1.2f) * Mathf.Clamp01((RetardAnnonce + DureeAnnonce - _tenue) / 1.6f);
        }

        /// <summary>Affiche le nom du lieu quelques secondes après l'arrivée.</summary>
        public void Annoncer(string lieu)
        {
            _arrivee = lieu;
            _lieu.text = Traduire(lieu);
            _tenue = 0f;
        }

        public void Montrer(Etat etat)
        {
            if (etat != Etat.Marche) Inviter(null, null);
            if (etat == Etat.Fin) (_mot.text, _compte.text) = (Traduire(Carnet.Choix("souche") == "coucher" ? "Josse s'est couché dans le blé." : "La piste continue vers la Souche."), Compte(Carnet.Trouves.Count));
            Ouvrir(etat == Etat.Titre ? _titre : etat == Etat.Lecture ? _lecture : etat == Etat.Dialogue ? _dialogue : etat == Etat.Pause ? _pause : etat == Etat.Fin ? _fin : null);
        }

        static string Compte(int n)
        {
            int total = Textes.Tous.Count;
            return string.Format(Traduire(n == 0 ? "Vous n'avez lu aucun des {1} textes." : n == total ? "Vous avez lu les {1} textes." : n == 1 ? "Vous avez lu {0} texte sur {1}." : "Vous avez lu {0} textes sur {1}."), n, total);
        }

        public void Assombrir(float k) => _noir.color = new Color(0f, 0f, 0f, k);

        public void Inviter(string verbe, string touche)
        {
            _invite.alpha = verbe == null ? 0f : 1f;
            if (verbe == null || _verbe.text == verbe && _touche.text == touche) return;
            _verbe.text = verbe;
            _touche.text = touche;
        }

        public void Lire(Texte t)
        {
            _genre.text = t.genre;
            _nom.text = t.titre;
            _corps.text = t.corps;
            _corps.fontSize = Mathf.RoundToInt(TailleCorps * Preferences.TailleTexte);
        }

        /// <summary>Affiche une réplique et les réponses possibles, la première sélectionnée.</summary>
        public void Dire(Dialogue d, Replique r)
        {
            _qui.text = d.qui;
            _parole.text = r.texte;
            _parole.fontSize = Mathf.RoundToInt(TailleCorps * Preferences.TailleTexte);
            for (int i = _reponses.childCount - 1; i >= 0; i--) Retirer(_reponses.GetChild(i).gameObject);
            foreach (Reponse x in r.reponses.Where(x => Carnet.Permet(x.si))) Bouton(_reponses, x.texte, () => _partie.Repondre(x), Mathf.RoundToInt(TailleReponse * Preferences.TailleTexte));
            _conge.text = r.reponses.Length == 0 ? Traduire("E pour reprendre la route") : "";
            if (_montre == _dialogue) Selectionner(_dialogue);
        }

        /// <summary>Un bouton peut être en train de traiter son propre clic : il disparaît tout de suite et n'est détruit qu'en fin d'image.</summary>
        static void Retirer(GameObject o)
        {
            o.SetActive(false);
            Destroy(o);
        }

        public void Valider()
        {
            GameObject o = EventSystem.current.currentSelectedGameObject;
            if (o != null && o.TryGetComponent(out Button b)) b.onClick.Invoke();
            else Selectionner(_dialogue);
        }

        static void Selectionner(CanvasGroup g)
        {
            var premier = g.GetComponentInChildren<Selectable>();
            if (premier != null) EventSystem.current.SetSelectedGameObject(premier.gameObject);
        }

        void Ouvrir(CanvasGroup g)
        {
            _montre = g;
            foreach (CanvasGroup x in _tous) x.blocksRaycasts = x.interactable = x == g;
            EventSystem.current.SetSelectedGameObject(null);
            if (g != null) Selectionner(g);
        }

        void BatirTitre()
        {
            RectTransform c = Colonne("Titre", out _titre, true);
            Ecrire(c, "Valmyr", _capitales, TailleTitre, Clair);
            Ecrire(c, Traduire("L'auberge de Hael"), _romain, TailleMenu, Doux);
            Vide(c, 46f);
            if (Carnet.Reprise != "") Bouton(c, Traduire(Reprises[Carnet.Reprise]), () => _partie.Retrouver());
            Bouton(c, Traduire(Carnet.Reprise != "" ? "Recommencer depuis l'auberge" : "Prendre la route"), () => _partie.Commencer());
            Bouton(c, Traduire("Réglages"), () => OuvrirReglages(false));
            Bouton(c, Traduire("Quitter"), () => _partie.Quitter());
            Vide(c, 40f);
            Ecrire(c, Traduire("Z Q S D pour marcher, Maj pour presser le pas.\nE pour lire, Échap pour s'arrêter.\nManette : sticks, A et Start."), _romain, TailleNote, Doux);
        }

        void BatirInvite()
        {
            _invite = Groupe("Invite", transform);
            _invite.alpha = 0f;
            var r = (RectTransform)_invite.transform;
            r.anchorMin = r.anchorMax = new Vector2(0.5f, 0.36f);
            r.pivot = new Vector2(0f, 0.5f);
            r.anchoredPosition = new Vector2(34f, 0f);
            r.sizeDelta = new Vector2(620f, 56f);
            var h = r.gameObject.AddComponent<HorizontalLayoutGroup>();
            h.spacing = 16f;
            h.childAlignment = TextAnchor.MiddleLeft;
            h.childForceExpandWidth = h.childForceExpandHeight = false;
            _touche = Ecrire(r, "E", _capitales, TailleMenu, Vif);
            _verbe = Ecrire(r, "", _romain, TailleMenu, Clair);
            foreach (Text t in new[] { _touche, _verbe }) t.gameObject.AddComponent<Shadow>().effectColor = new Color(0f, 0f, 0f, 0.9f);
        }

        /// <summary>Colonne de droite sur un voile en dégradé : l'image reste visible à gauche.</summary>
        RectTransform ColonneDroite(string nom, out CanvasGroup groupe)
        {
            groupe = Groupe(nom, transform);
            _tous.Add(groupe);
            var f = Creer<RawImage>("Voile", groupe.transform);
            f.texture = _degrade;
            f.color = Voile;
            f.uvRect = new Rect(1f, 0f, -1f, 1f);
            Etirer(f.rectTransform);
            f.rectTransform.anchorMin = new Vector2(0.36f, 0f);
            var c = Creer<VerticalLayoutGroup>("Colonne", groupe.transform);
            var r = (RectTransform)c.transform;
            r.anchorMin = new Vector2(1f, 0f);
            r.anchorMax = Vector2.one;
            r.pivot = new Vector2(1f, 0.5f);
            r.sizeDelta = new Vector2(LargeurLecture, 0f);
            r.anchoredPosition = new Vector2(-Marge, 0f);
            Ranger(c, TextAnchor.MiddleLeft, 10f);
            return r;
        }

        void BatirDialogue()
        {
            RectTransform r = ColonneDroite("Conversation", out _dialogue);
            _qui = Ecrire(r, "", _capitales, TailleNote + 3, Vif);
            Vide(r, 14f);
            _parole = Ecrire(r, "", _romain, TailleCorps, Clair);
            _parole.lineSpacing = 1.16f;
            Vide(r, 34f);
            var l = Creer<VerticalLayoutGroup>("Réponses", r);
            Ranger(l, TextAnchor.UpperLeft, 8f);
            _reponses = (RectTransform)l.transform;
            _conge = Ecrire(r, "", _romain, TailleNote, Doux);
        }

        void BatirLecture()
        {
            RectTransform r = ColonneDroite("Lecture", out _lecture);
            _genre = Ecrire(r, "", _capitales, TailleNote + 3, Vif);
            _nom = Ecrire(r, "", _romain, 46, Clair);
            Vide(r, 22f);
            _corps = Ecrire(r, "", _romain, TailleCorps, Clair);
            _corps.lineSpacing = 1.16f;
            Vide(r, 30f);
            Ecrire(r, Traduire("E pour reprendre la route"), _romain, TailleNote, Doux);
        }

        void BatirPause()
        {
            RectTransform c = Colonne("Pause", out _pause, true);
            Ecrire(c, Traduire("Halte"), _capitales, 72, Clair);
            Vide(c, 28f);
            Bouton(c, Traduire("Reprendre la route"), () => _partie.Reprendre());
            Bouton(c, Traduire("Relire les textes trouvés"), OuvrirRecueil);
            Bouton(c, Traduire("Réglages"), () => OuvrirReglages(true));
            Bouton(c, Traduire("Quitter"), () => _partie.Quitter());
        }

        void BatirReglages()
        {
            RectTransform c = Colonne("Réglages", out _reglages, true);
            Ecrire(c, Traduire("Réglages"), _capitales, 72, Clair);
            Vide(c, 14f);
            Curseur(c, Traduire("Sensibilité du regard"), 1f, 10f, Preferences.Sensibilite, v => Preferences.Sensibilite = v, v => v.ToString("0"));
            Curseur(c, Traduire("Luminosité"), 1f, 10f, Preferences.Luminosite, v => Preferences.Luminosite = v, v => v.ToString("0"));
            Curseur(c, Traduire("Volume"), 0f, 10f, Preferences.Volume, v => Preferences.Volume = v, v => v.ToString("0"));
            Curseur(c, Traduire("Taille des textes"), 8f, 14f, Preferences.TailleTexte * 10f, v => Preferences.TailleTexte = v / 10f, v => (v * 10f).ToString("0") + " %");
            string[] finesses = { "fluide", "équilibrée", "nette" };
            Bascule(c, () => Traduire("Image : " + finesses[Preferences.Qualite]), () => Preferences.Qualite = (Preferences.Qualite + 1) % 3);
            Bascule(c, () => Traduire("Regard vertical : " + (Preferences.Inverser ? "inversé" : "normal")), () => Preferences.Inverser = !Preferences.Inverser);
            Bascule(c, () => Traduire("Balancement de la marche : " + (Preferences.Balancement ? "oui" : "non")), () => Preferences.Balancement = !Preferences.Balancement);
            Bascule(c, () => Traduire("Éclairs : " + (Preferences.Eclairs ? "francs" : "atténués")), () => Preferences.Eclairs = !Preferences.Eclairs);
            _ligneLangue = Bouton(c, Traduire("Language : français"), ChangerLangue).gameObject; // le nom du réglage est écrit dans l'autre langue
            Vide(c, 14f);
            Bouton(c, Traduire("Retour"), FermerReglages);
            Enchainer(c);
        }

        /// <summary>Haut et bas suivent l'ordre des lignes : la navigation automatique d'Unity en saute quand leurs largeurs diffèrent.</summary>
        static void Enchainer(Transform colonne)
        {
            Selectable[] lignes = colonne.GetComponentsInChildren<Selectable>();
            for (int i = 0; i < lignes.Length; i++)
                lignes[i].navigation = new Navigation { mode = Navigation.Mode.Explicit, selectOnUp = i > 0 ? lignes[i - 1] : null, selectOnDown = i < lignes.Length - 1 ? lignes[i + 1] : null };
        }

        void OuvrirReglages(bool enPause)
        {
            _reglagesEnPause = enPause;
            Ouvrir(_reglages);
        }

        void FermerReglages()
        {
            PlayerPrefs.Save();
            Ouvrir(_reglagesEnPause ? _pause : _titre);
        }

        void BatirRecueil()
        {
            RectTransform c = Colonne("Recueil", out _recueil, true);
            Ecrire(c, Traduire("Textes trouvés"), _capitales, 72, Clair);
            Vide(c, 14f);
            var l = Creer<VerticalLayoutGroup>("Liste", c);
            Ranger(l, TextAnchor.UpperLeft, 4f);
            _listeTextes = (RectTransform)l.transform;
        }

        void OuvrirRecueil()
        {
            for (int i = _listeTextes.childCount - 1; i >= 0; i--) DestroyImmediate(_listeTextes.GetChild(i).gameObject);
            if (_partie.Trouves.Count == 0) Ecrire(_listeTextes, Traduire("Aucun pour l'instant."), _romain, TailleMenu, Doux);
            foreach (string id in _partie.Trouves) Bouton(_listeTextes, Textes.Trouver(id).titre, () => _partie.Relire(id));
            Vide(_listeTextes, 14f);
            Bouton(_listeTextes, Traduire("Retour"), () => Ouvrir(_pause));
            Ouvrir(_recueil);
        }

        void BatirFin()
        {
            RectTransform c = Colonne("Fin", out _fin, true);
            _mot = Ecrire(c, "", _romain, 54, Clair);
            _compte = Ecrire(c, "", _romain, TailleMenu, Doux);
            Vide(c, 40f);
            Bouton(c, Traduire("Recommencer"), () => _partie.Recommencer());
            Bouton(c, Traduire("Quitter"), () => _partie.Quitter());
        }

        void BatirAnnonce()
        {
            _annonce = Groupe("Annonce", transform);
            _lieu = Ecrire(_annonce.transform, "", _romain, 62, Clair);
            RectTransform r = _lieu.rectTransform;
            r.anchorMin = r.anchorMax = r.pivot = Vector2.zero;
            r.anchoredPosition = new Vector2(Marge, 110f);
            r.sizeDelta = new Vector2(1500f, 80f);
            _lieu.gameObject.AddComponent<Shadow>().effectColor = new Color(0f, 0f, 0f, 0.9f);
            _annonce.alpha = 0f;
            _tenue = RetardAnnonce + DureeAnnonce;
        }

        RectTransform Colonne(string nom, out CanvasGroup groupe, bool voile)
        {
            groupe = Groupe(nom, transform);
            _tous.Add(groupe);
            if (voile)
            {
                var f = Creer<RawImage>("Voile", groupe.transform);
                f.texture = _degrade;
                f.color = Voile;
                Etirer(f.rectTransform);
                f.rectTransform.anchorMax = new Vector2(0.62f, 1f);
            }
            var c = Creer<VerticalLayoutGroup>("Colonne", groupe.transform);
            var r = (RectTransform)c.transform;
            r.anchorMin = Vector2.zero;
            r.anchorMax = new Vector2(0f, 1f);
            r.pivot = new Vector2(0f, 0.5f);
            r.sizeDelta = new Vector2(LargeurMenu, 0f);
            r.anchoredPosition = new Vector2(Marge, 0f);
            Ranger(c, TextAnchor.MiddleLeft, 6f);
            return r;
        }

        static void Ranger(VerticalLayoutGroup c, TextAnchor ancre, float espace)
        {
            c.childAlignment = ancre;
            c.spacing = espace;
            c.childControlHeight = c.childControlWidth = true;
            c.childForceExpandHeight = false;
            c.childForceExpandWidth = true;
        }

        Text Ecrire(Transform parent, string contenu, Font police, int taille, Color couleur)
        {
            var t = Creer<Text>("Texte", parent);
            t.font = police;
            t.fontSize = taille;
            t.color = couleur;
            t.text = contenu;
            t.raycastTarget = false;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }

        static void Vide(Transform parent, float hauteur)
        {
            var e = Creer<LayoutElement>("Vide", parent);
            e.minHeight = e.preferredHeight = hauteur;
        }

        Button Bouton(Transform parent, string libelle, Action action, int taille = TailleMenu)
        {
            Text t = Ecrire(parent, libelle, _romain, taille, Color.white);
            t.raycastTarget = true;
            t.alignment = TextAnchor.MiddleLeft;
            t.gameObject.AddComponent<LayoutElement>().minHeight = 54f;
            var b = t.gameObject.AddComponent<Button>();
            b.targetGraphic = t;
            b.colors = Teintes();
            b.onClick.AddListener(() => action());
            Marquer(t.gameObject);
            return b;
        }

        void Bascule(Transform parent, Func<string> libelle, Action action)
        {
            Button b = null;
            b = Bouton(parent, libelle(), () => { action(); b.GetComponent<Text>().text = libelle(); });
        }

        void Curseur(Transform parent, string nom, float min, float max, float valeur, Action<float> changer, Func<float, string> dire)
        {
            var ligne = Creer<HorizontalLayoutGroup>("Curseur", parent);
            ligne.childForceExpandWidth = ligne.childForceExpandHeight = false;
            ligne.childControlWidth = ligne.childControlHeight = true;
            ligne.childAlignment = TextAnchor.MiddleLeft;
            ligne.spacing = 20f;
            ligne.gameObject.AddComponent<LayoutElement>().minHeight = 54f;
            Text t = Ecrire(ligne.transform, nom, _romain, TailleMenu, Clair);
            t.gameObject.AddComponent<LayoutElement>().preferredWidth = 340f;
            var s = Creer<Slider>("Glissière", ligne.transform);
            var le = s.gameObject.AddComponent<LayoutElement>();
            le.preferredWidth = 240f;
            le.preferredHeight = 40f;
            var fond = Creer<Image>("Rail", s.transform);
            fond.color = new Color(1f, 1f, 1f, 0.26f);
            Etirer(fond.rectTransform);
            fond.rectTransform.anchorMin = new Vector2(0f, 0.46f);
            fond.rectTransform.anchorMax = new Vector2(1f, 0.54f);
            var zone = Creer<RectTransform>("Zone", s.transform);
            Etirer(zone);
            var main = Creer<Image>("Repère", zone);
            main.rectTransform.sizeDelta = new Vector2(12f, 0f);
            s.handleRect = main.rectTransform;
            s.targetGraphic = main;
            s.colors = Teintes();
            s.wholeNumbers = true;
            s.minValue = min;
            s.maxValue = max;
            s.value = valeur;
            Text v = Ecrire(ligne.transform, dire(s.value), _romain, TailleMenu, Clair);
            s.onValueChanged.AddListener(x => { changer(x); v.text = dire(x); });
            Marquer(s.gameObject, ligne.transform);
        }

        static ColorBlock Teintes()
        {
            ColorBlock c = ColorBlock.defaultColorBlock;
            c.normalColor = Clair;
            c.highlightedColor = c.selectedColor = Vif;
            c.pressedColor = Doux;
            c.fadeDuration = 0.08f;
            return c;
        }

        static void Marquer(GameObject o, Transform hote = null)
        {
            var trait = Creer<Image>("Marque", hote != null ? hote : o.transform);
            trait.gameObject.AddComponent<LayoutElement>().ignoreLayout = true;
            trait.color = Vif;
            trait.raycastTarget = false;
            RectTransform r = trait.rectTransform;
            r.anchorMin = new Vector2(0f, 0.2f);
            r.anchorMax = new Vector2(0f, 0.8f);
            r.sizeDelta = new Vector2(4f, 0f);
            r.anchoredPosition = new Vector2(-22f, 0f);
            o.AddComponent<Marque>().Trait = trait;
        }

        CanvasGroup Groupe(string nom, Transform parent)
        {
            var g = Creer<CanvasGroup>(nom, parent);
            Etirer((RectTransform)g.transform);
            return g;
        }

        static T Creer<T>(string nom, Transform parent) where T : Component
        {
            var o = new GameObject(nom, typeof(RectTransform)) { layer = 5 };
            o.transform.SetParent(parent, false);
            return typeof(T) == typeof(RectTransform) ? o.GetComponent<T>() : o.AddComponent<T>();
        }

        static void Etirer(RectTransform r)
        {
            r.anchorMin = Vector2.zero;
            r.anchorMax = Vector2.one;
            r.offsetMin = r.offsetMax = Vector2.zero;
        }
    }
}
