using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Valmyr
{
    /// <summary>Trait visible à gauche de la commande qui a le focus, pour ne pas s'en remettre à la seule couleur.</summary>
    public sealed class Marque : MonoBehaviour, ISelectHandler, IDeselectHandler, IPointerEnterHandler
    {
        [SerializeField] Image _trait;

        public Image Trait { set { _trait = value; _trait.enabled = false; } }

        public void OnSelect(BaseEventData e) => _trait.enabled = true;

        public void OnDeselect(BaseEventData e) => _trait.enabled = false;

        public void OnPointerEnter(PointerEventData e) => EventSystem.current.SetSelectedGameObject(gameObject);
    }
}
