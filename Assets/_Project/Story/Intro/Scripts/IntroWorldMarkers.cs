using UnityEngine;
using UnityEngine.UI;
using Gabagool.UI;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Local world marker plus a screen-edge arrow toward the current objective.
    /// </summary>
    public sealed class IntroWorldMarkers : MonoBehaviour
    {
        private Transform _world;
        private Transform _arrow;
        private Transform _ring;
        private RectTransform _screenArrow;
        private Text _screenLabel;
        private Canvas _canvas;
        private Vector3 _target;
        private bool _hasTarget;
        private string _label = string.Empty;
        private Material _gold;

        public void BindCanvas(Canvas canvas)
        {
            _canvas = canvas;
            BuildScreenArrow();
        }

        public void SetTarget(Vector3 world, string label)
        {
            _target = world;
            _label = label ?? string.Empty;
            _hasTarget = true;
            EnsureWorld();
            _world.gameObject.SetActive(true);
            _world.position = world;
        }

        public void Clear()
        {
            _hasTarget = false;
            if (_world != null)
                _world.gameObject.SetActive(false);
            if (_screenArrow != null)
                _screenArrow.gameObject.SetActive(false);
        }

        private void LateUpdate()
        {
            if (!_hasTarget)
                return;

            EnsureWorld();
            float pulse = 1f + Mathf.Sin(Time.unscaledTime * 4f) * 0.08f;
            _world.position = _target + Vector3.up * (1.6f + Mathf.Sin(Time.unscaledTime * 3f) * 0.12f);
            _world.localScale = Vector3.one * pulse;
            if (_arrow != null)
                _arrow.Rotate(Vector3.up, 70f * Time.deltaTime, Space.World);

            if (_ring != null)
            {
                Vector3 ground = _target;
                ground.y = IntroMentorActor.SampleGround(_target, _target.y) + 0.04f;
                _ring.position = ground;
            }

            UpdateScreenArrow();
        }

        private void OnDestroy()
        {
            if (_world != null)
                Destroy(_world.gameObject);
            if (_ring != null)
                Destroy(_ring.gameObject);
            if (_gold != null)
                Destroy(_gold);
        }

        private void EnsureWorld()
        {
            if (_world != null)
                return;

            _gold = MakeGold();

            var root = new GameObject("IntroWorldMarker");
            _world = root.transform;

            GameObject diamond = GameObject.CreatePrimitive(PrimitiveType.Cube);
            diamond.name = "Diamond";
            Destroy(diamond.GetComponent<Collider>());
            diamond.transform.SetParent(_world, false);
            diamond.transform.localRotation = Quaternion.Euler(0f, 45f, 45f);
            diamond.transform.localScale = new Vector3(0.28f, 0.28f, 0.28f);
            diamond.GetComponent<Renderer>().sharedMaterial = _gold;

            GameObject chevron = GameObject.CreatePrimitive(PrimitiveType.Cube);
            chevron.name = "Arrow";
            Destroy(chevron.GetComponent<Collider>());
            chevron.transform.SetParent(_world, false);
            chevron.transform.localPosition = new Vector3(0f, -0.42f, 0f);
            chevron.transform.localScale = new Vector3(0.12f, 0.38f, 0.12f);
            chevron.GetComponent<Renderer>().sharedMaterial = _gold;
            _arrow = chevron.transform;

            var ringGo = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ringGo.name = "IntroMarkerRing";
            Destroy(ringGo.GetComponent<Collider>());
            ringGo.transform.localScale = new Vector3(1.4f, 0.02f, 1.4f);
            ringGo.GetComponent<Renderer>().sharedMaterial = _gold;
            _ring = ringGo.transform;
        }

        private void BuildScreenArrow()
        {
            if (_canvas == null || _screenArrow != null)
                return;

            var go = new GameObject("IntroScreenArrow", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            _screenArrow = go.GetComponent<RectTransform>();
            _screenArrow.SetParent(_canvas.transform, false);
            _screenArrow.sizeDelta = new Vector2(54f, 54f);
            var image = go.GetComponent<Image>();
            image.sprite = VegasUi.WhiteSprite;
            image.color = VegasUi.Gold;
            image.raycastTarget = false;

            _screenLabel = VegasUi.CreateText(_screenArrow, "Label", "", 16, VegasUi.Cream, TextAnchor.UpperCenter, FontStyle.Bold);
            var labelRect = _screenLabel.rectTransform;
            labelRect.anchorMin = new Vector2(0.5f, 0f);
            labelRect.anchorMax = new Vector2(0.5f, 0f);
            labelRect.pivot = new Vector2(0.5f, 1f);
            labelRect.anchoredPosition = new Vector2(0f, -6f);
            labelRect.sizeDelta = new Vector2(180f, 24f);
            go.SetActive(false);
        }

        private void UpdateScreenArrow()
        {
            if (_screenArrow == null)
                BuildScreenArrow();
            if (_screenArrow == null)
                return;

            Camera cam = Camera.main;
            if (cam == null)
            {
                _screenArrow.gameObject.SetActive(false);
                return;
            }

            Vector3 viewport = cam.WorldToViewportPoint(_target + Vector3.up * 1.4f);
            bool onScreen = viewport.z > 0f && viewport.x > 0.08f && viewport.x < 0.92f && viewport.y > 0.12f && viewport.y < 0.88f;
            if (onScreen)
            {
                _screenArrow.gameObject.SetActive(false);
                return;
            }

            _screenArrow.gameObject.SetActive(true);
            Vector3 dir = viewport;
            if (viewport.z < 0f)
            {
                dir.x = 1f - dir.x;
                dir.y = 1f - dir.y;
            }

            dir.x = Mathf.Clamp(dir.x, 0.08f, 0.92f);
            dir.y = Mathf.Clamp(dir.y, 0.14f, 0.86f);
            _screenArrow.anchorMin = new Vector2(dir.x, dir.y);
            _screenArrow.anchorMax = new Vector2(dir.x, dir.y);
            _screenArrow.anchoredPosition = Vector2.zero;

            Vector2 fromCenter = new Vector2(viewport.x - 0.5f, viewport.y - 0.5f);
            if (viewport.z < 0f)
                fromCenter = -fromCenter;
            float angle = Mathf.Atan2(fromCenter.y, fromCenter.x) * Mathf.Rad2Deg;
            _screenArrow.localRotation = Quaternion.Euler(0f, 0f, angle - 45f);
            if (_screenLabel != null)
                _screenLabel.text = _label;
        }

        private static Material MakeGold()
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var material = new Material(shader) { name = "M_IntroMarker" };
            Color gold = new Color(0.95f, 0.78f, 0.28f);
            if (material.HasProperty("_BaseColor"))
                material.SetColor("_BaseColor", gold);
            if (material.HasProperty("_Color"))
                material.SetColor("_Color", gold);
            if (material.HasProperty("_EmissionColor"))
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", gold * 1.4f);
            }

            return material;
        }
    }
}
