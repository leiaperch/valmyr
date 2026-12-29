using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Valmyr.Edition
{
    /// <summary>Tout ce qu'un marcheur atteint à pied depuis un point, relevé sur les collisions de la scène. Donne le chemin jusqu'à un texte et l'endroit d'où il se lit.</summary>
    public sealed class Pistes
    {
        const float Pas = 0.25f, Marche = 0.36f, Rayon = 0.33f, Taille = 1.78f, Oeil = 1.62f, Marge = 0.13f, Pente = 0.6f;
        const int LieuFerme = 400000; // au-delà, on est sorti du lieu
        const int Vue = 1 | 1 << Couches.Dalle, Obstacles = Vue | 1 << 2; // couche 2 : cloisons sans rendu, qui arrêtent les pas

        sealed class Case { public Vector3 p; public (int, int) avant; public int rang; }
        readonly Dictionary<(int, int), Case> _cases = new Dictionary<(int, int), Case>();

        public int Nombre => _cases.Count;

        public Pistes(Vector3 depart)
        {
            (int, int) d = Cle(depart);
            _cases[d] = new Case { p = depart, avant = d };
            var file = new Queue<(int, int)>();
            file.Enqueue(d);
            while (file.Count > 0)
            {
                (int x, int z) k = file.Dequeue();
                Case c = _cases[k];
                for (int dx = -1; dx <= 1; dx++)
                    for (int dz = -1; dz <= 1; dz++)
                    {
                        var v = (k.x + dx, k.z + dz);
                        if (_cases.ContainsKey(v) || !Libre((k.x + dx) * Pas, (k.z + dz) * Pas, c.p.y, out Vector3 p)) continue;
                        _cases[v] = new Case { p = p, avant = k, rang = c.rang + 1 };
                        file.Enqueue(v);
                        if (_cases.Count > LieuFerme) throw new InvalidOperationException("Sortie du lieu par : " + string.Join(" ", Vers(p, 400f).Select(q => q.ToString("F1"))));
                    }
            }
        }

        static (int, int) Cle(Vector3 p) => (Mathf.RoundToInt(p.x / Pas), Mathf.RoundToInt(p.z / Pas));

        static bool Libre(float x, float z, float y, out Vector3 p)
        {
            p = default;
            if (!Physics.Raycast(new Vector3(x, y + 1f, z), Vector3.down, out RaycastHit h, 1f + Marche, Obstacles) || h.point.y - y > Marche || (h.normal.y < Pente && !Caillou(h.point))) return false;
            p = h.point;
            return !Physics.CheckCapsule(p + Vector3.up * (Marche + Rayon), p + Vector3.up * (Taille - Rayon), Rayon, Obstacles);
        }

        /// <summary>Vrai quand la pente n'est que le flanc d'un caillou ou d'un joint : le sol est plat juste à côté, à la même hauteur.</summary>
        static bool Caillou(Vector3 p)
        {
            foreach (Vector3 d in new[] { Vector3.right, Vector3.left, Vector3.forward, Vector3.back })
                if (Physics.Raycast(p + d * 0.08f + Vector3.up * 0.5f, Vector3.down, out RaycastHit h, 0.62f, Obstacles) && h.normal.y >= 0.9f && Mathf.Abs(h.point.y - p.y) < 0.12f) return true;
            return false;
        }

        /// <summary>Place dégagée d'où l'oeil voit le texte, la plus en face possible.</summary>
        public Vector3 Lecture(Trouvaille t)
        {
            foreach (float angle in new[] { 0f, 20f, -20f, 40f, -40f, 60f, -60f, 80f, -80f })
                foreach (float recul in new[] { 1.15f, 0.95f, 1.35f, 0.8f, 1.55f })
                {
                    Vector3 q = t.Point.position + Quaternion.Euler(0f, angle, 0f) * t.Point.forward * recul;
                    if (!_cases.TryGetValue(Cle(q), out Case c)) continue;
                    Vector3 oeil = c.p + Vector3.up * Oeil;
                    if (Physics.Linecast(oeil, t.Point.position, out RaycastHit h, Vue) && (h.point - t.Point.position).magnitude > 0.3f) continue;
                    return c.p;
                }
            Case pres = _cases.Values.OrderBy(c => (c.p - t.Point.position).sqrMagnitude).First();
            Vector3 suite = Vector3.ProjectOnPlane(t.Point.position - pres.p, Vector3.up).normalized * Pas, pied = pres.p + suite;
            string gene = string.Join(", ", Physics.OverlapCapsule(pied + Vector3.up * (Marche + Rayon), pied + Vector3.up * (Taille - Rayon), Rayon, Obstacles).Select(o => o.name));
            throw new InvalidOperationException("Aucune place pour lire " + t.Id + ", arrêt en " + pres.p.ToString("F2") + " devant : " + gene);
        }

        /// <summary>Chemin à pied jusqu'à une place, réduit à ses virages, sur les derniers mètres.</summary>
        public Vector3[] Vers(Vector3 place, float longueur)
        {
            var suite = new List<Vector3>();
            for (var k = Cle(place); ; k = _cases[k].avant)
            {
                suite.Add(_cases[k].p);
                if (_cases[k].avant == k || suite.Count * Pas > longueur) break;
            }
            suite.Reverse();
            var virages = new List<Vector3> { suite[0] };
            for (int i = 0; i < suite.Count - 1;)
            {
                int j = suite.Count - 1;
                while (j > i + 1 && !Droit(suite[i], suite[j])) j--;
                virages.Add(suite[j]);
                i = j;
            }
            return virages.Take(virages.Count - 1).ToArray();
        }

        bool Droit(Vector3 a, Vector3 b)
        {
            int n = Mathf.CeilToInt((b - a).magnitude / 0.12f);
            Vector3 cote = Vector3.Cross(Vector3.up, b - a).normalized * Marge;
            return Enumerable.Range(0, n + 1).Select(i => Vector3.Lerp(a, b, i / (float)n)).All(p => _cases.ContainsKey(Cle(p)) && _cases.ContainsKey(Cle(p + cote)) && _cases.ContainsKey(Cle(p - cote)));
        }
    }
}
