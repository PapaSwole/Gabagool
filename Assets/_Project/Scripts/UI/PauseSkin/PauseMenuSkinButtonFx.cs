using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Gabagool.UI
{
    /// <summary>
    /// Visual hover / press feedback for pause-menu buttons. Does not change click handlers.
    /// </summary>
    public sealed class PauseMenuSkinButtonFx : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler
    {
        public bool Danger;

        private Image _image;
        private RectTransform _rect;
        private Vector3 _baseScale = Vector3.one;
        private bool _hover;
        private bool _pressed;

        private void Awake()
        {
            _image = GetComponent<Image>();
            _rect = transform as RectTransform;
            _baseScale = transform.localScale;
        }

        private bool _wasInteractable = true;

        private void OnEnable()
        {
            Apply();
        }

        private void Update()
        {
            var button = GetComponent<Button>();
            bool interactable = button == null || button.interactable;
            if (interactable != _wasInteractable)
            {
                _wasInteractable = interactable;
                Apply();
            }
        }

        public void OnPointerEnter(PointerEventData eventData)
        {
            _hover = true;
            Apply();
        }

        public void OnPointerExit(PointerEventData eventData)
        {
            _hover = false;
            _pressed = false;
            Apply();
        }

        public void OnPointerDown(PointerEventData eventData)
        {
            _pressed = true;
            Apply();
        }

        public void OnPointerUp(PointerEventData eventData)
        {
            _pressed = false;
            Apply();
        }

        private void Apply()
        {
            if (_image == null)
                _image = GetComponent<Image>();
            if (_image == null)
                return;

            var button = GetComponent<Button>();
            bool interactable = button == null || button.interactable;
            Sprite sprite;
            if (!interactable)
                sprite = PauseMenuSkinLibrary.ButtonDisabled;
            else if (_pressed)
                sprite = PauseMenuSkinLibrary.ButtonPress;
            else if (_hover)
                sprite = Danger ? PauseMenuSkinLibrary.DangerHover : PauseMenuSkinLibrary.ButtonHover;
            else
                sprite = Danger ? PauseMenuSkinLibrary.Danger : PauseMenuSkinLibrary.Button;

            if (sprite != null)
            {
                _image.sprite = sprite;
                _image.type = Image.Type.Sliced;
                _image.color = Color.white;
            }

            float scale = _pressed ? 0.975f : (_hover && interactable ? 1.025f : 1f);
            transform.localScale = _baseScale * scale;
        }
    }
}
