using UnityEngine;

namespace Valmyr
{
    /// <summary>Mort présent à l'aube seulement si Josse a fait ce choix avec lui.</summary>
    public sealed class Compagnon : MonoBehaviour
    {
        [SerializeField] string _id;
        [SerializeField] string _choix;

        public void Preparer(string id, string choix) => (_id, _choix) = (id, choix);

        void Start()
        {
            if (Carnet.Choix(_id) != _choix) gameObject.SetActive(false);
        }
    }
}
