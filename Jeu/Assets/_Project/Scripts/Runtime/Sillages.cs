using UnityEngine;

namespace Valmyr
{
    /// <summary>Donne au shader de l'eau les morts les plus proches qui marchent dedans, pour y dessiner leurs rides.</summary>
    public sealed class Sillages : MonoBehaviour
    {
        const int Nombre = 8;
        const float Portee = 26f, Fondu = 6f, SousLEau = -0.15f, Immobile = 0.25f;
        static readonly int Id = Shader.PropertyToID("_VSillages");

        [SerializeField] FileDesMorts _file;
        [SerializeField] Transform _yeux;

        readonly Vector4[] _places = new Vector4[Nombre];
        readonly float[] _distances = new float[Nombre];

        Vector4 _tete, _dos;

        /// <summary>Réserve les deux dernières places à un corps qui n'est pas dans la file : devant et dos, force nulle pour les rendre.</summary>
        public void Imposer(Vector4 devant, Vector4 dos) => (_tete, _dos) = (devant, dos);

        public void Preparer(FileDesMorts file, Transform yeux) => (_file, _yeux) = (file, yeux);

        void OnDisable()
        {
            System.Array.Clear(_places, 0, Nombre);
            Shader.SetGlobalVectorArray(Id, _places);
        }

        void LateUpdate()
        {
            Vector3 o = _yeux.position;
            for (int i = 0; i < Nombre; i++)
            {
                _distances[i] = Portee;
                _places[i] = Vector4.zero;
            }
            foreach (Mort m in _file.Morts)
            {
                Vector3 p = m.transform.position;
                if (p.y > SousLEau) continue;
                float d = Vector2.Distance(new Vector2(p.x, p.z), new Vector2(o.x, o.z));
                if (d >= _distances[Nombre - 1]) continue;
                int k = Nombre - 1;
                for (; k > 0 && _distances[k - 1] > d; k--)
                {
                    _distances[k] = _distances[k - 1];
                    _places[k] = _places[k - 1];
                }
                _distances[k] = d;
                _places[k] = new Vector4(p.x, p.z, Mathf.Clamp01((Portee - d) / Fondu) * (m.Arrete ? Immobile : 1f));
            }
            if (_tete.z > 0f) _places[Nombre - 1] = _tete;
            if (_dos.z > 0f) _places[Nombre - 2] = _dos;
            Shader.SetGlobalVectorArray(Id, _places);
        }
    }
}
