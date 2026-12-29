using System;
using UnityEngine;

namespace Valmyr
{
    /// <summary>La file qui remonte la Via Mortua sans fin : chaque mort suit l'axe de la route sur sa voie.</summary>
    public sealed class FileDesMorts : MonoBehaviour
    {
        const float Vitesse = 0.5f, Suite = 1.25f, Devant = 1.35f, Cote = 0.55f, Patience = 3f, Recul = 5.5f, ForcePoussee = 3.4f;

        [SerializeField] Vector3[] _axe;
        [SerializeField] Mort[] _morts;
        [SerializeField] int[] _suivant;
        [SerializeField] Joueur _joueur;

        public event Action Ecarte;

        public Mort[] Morts => _morts;
        public bool Barree { get; private set; }

        public void Preparer(Vector3[] axe, Mort[] morts, int[] suivant, Joueur joueur)
        {
            _axe = axe;
            _morts = morts;
            _suivant = suivant;
            _joueur = joueur;
        }

        public float Longueur => _axe.Length - 1;

        /// <summary>Position et direction sur la route, à « avance » mètres du début et « ecart » mètres de l'axe.</summary>
        public Vector3 Point(float avance, float ecart, out Vector3 direction)
        {
            float u = Mathf.Clamp(avance, 0f, Longueur - 0.001f);
            int i = (int)u;
            Vector3 a = _axe[i], b = _axe[i + 1];
            Vector3 suite = _axe[Mathf.Min(i + 2, _axe.Length - 1)];
            direction = Vector3.Lerp(b - a, suite - b, u - i);
            direction.y = 0f;
            direction.Normalize();
            return Vector3.Lerp(a, b, u - i) + new Vector3(direction.z, 0f, -direction.x) * ecart;
        }

        /// <summary>Avance sur la route du point le plus proche ; ecart : mètres à droite de l'axe.</summary>
        public float Situer(Vector3 p, out float ecart)
        {
            int proche = 0;
            float meilleur = float.MaxValue;
            for (int i = 0; i < _axe.Length; i++)
            {
                float x = _axe[i].x - p.x, z = _axe[i].z - p.z, d = x * x + z * z;
                if (d < meilleur) (meilleur, proche) = (d, i);
            }
            Vector3 a = Point(proche, 0f, out Vector3 direction), v = p - a;
            ecart = v.x * direction.z - v.z * direction.x;
            return Mathf.Clamp(proche + v.x * direction.x + v.z * direction.z, 0f, Longueur);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            Vector3 joueur = _joueur.transform.position;
            Barree = false;
            for (int i = 0; i < _morts.Length; i++)
            {
                Mort m = _morts[i];
                Mort d = _morts[_suivant[i]];
                float ecartSuite = d.Avance - m.Avance;
                if (ecartSuite < 0f) ecartSuite += Longueur;
                Vector3 vers = joueur - m.transform.position;
                float f = Vector3.Dot(vers, m.transform.forward), c = Vector3.Dot(vers, m.transform.right);
                m.Ceder(vers.magnitude, dt);
                bool barre = !m.Traverse && f > 0f && f < Devant && Mathf.Abs(c) < Cote && Mathf.Abs(vers.y) < 1.5f;
                m.Bloque = barre ? m.Bloque + dt : 0f;
                Barree |= barre;
                if (m.Bloque > Patience) Ecarter(m, c);
                m.Marcher(!barre && (m == d || ecartSuite > Suite), dt);
                m.Avance += Vitesse * m.Allure * dt;
                if (m.Avance >= Longueur) m.Avance -= Longueur;
                Poser(m);
            }
        }

        public void Poser(Mort m)
        {
            Vector3 p = Point(m.Avance, m.Ecart, out Vector3 direction);
            m.transform.SetPositionAndRotation(p, Quaternion.LookRotation(direction));
        }

        void Ecarter(Mort m, float c)
        {
            m.Bloque = 0f;
            float cote = Mathf.Abs(m.Ecart) > 0.2f ? Mathf.Sign(m.Ecart) : c < 0f ? -1f : 1f;
            _joueur.Pousser(m.transform.right * (cote * ForcePoussee) + m.transform.forward * 0.6f);
            Ecarte?.Invoke();
        }

        void LateUpdate()
        {
            Vector3 yeux = _joueur.Yeux.transform.position;
            for (int i = 0; i < _morts.Length; i++)
            {
                Mort m = _morts[i];
                bool proche = (yeux - m.transform.position).sqrMagnitude < Recul * Recul;
                m.TournerTete(yeux, m.Arrete && proche && Barree, Time.deltaTime);
            }
        }
    }
}
