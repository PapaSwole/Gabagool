using UnityEngine;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// World presence for one story character: visual, nameplate, and home spawn.
    /// </summary>
    public class StoryCastActor : MonoBehaviour
    {
        public StoryCastCharacter Data { get; private set; }
        public string CharacterId => Data != null ? Data.id : string.Empty;

        private TextMesh _nameplate;
        private Transform _visual;
        private float _bob;

        public void Bind(StoryCastCharacter data)
        {
            Data = data;
            name = "StoryCast_" + (data != null ? data.id : "unknown");
            RebuildVisual();
            EnsureNameplate();
            EnsureCollider();
        }

        public void Place(Vector3 position, float yawDegrees)
        {
            transform.SetPositionAndRotation(position, Quaternion.Euler(0f, yawDegrees, 0f));
        }

        private void LateUpdate()
        {
            if (_nameplate == null)
                return;

            Camera cam = Camera.main;
            if (cam != null)
            {
                Vector3 toCam = _nameplate.transform.position - cam.transform.position;
                if (toCam.sqrMagnitude > 0.001f)
                    _nameplate.transform.rotation = Quaternion.LookRotation(toCam);
            }

            _bob += Time.deltaTime;
            if (_visual != null)
            {
                Vector3 local = _visual.localPosition;
                local.y = Mathf.Sin(_bob * 1.4f) * 0.015f;
                _visual.localPosition = local;
            }
        }

        private void RebuildVisual()
        {
            if (_visual != null)
                Destroy(_visual.gameObject);

            GameObject visual = StoryCastAppearance.BuildVisual(Data, transform);
            _visual = visual != null ? visual.transform : null;
        }

        private void EnsureNameplate()
        {
            if (_nameplate != null)
                return;

            var plate = new GameObject("Nameplate");
            plate.transform.SetParent(transform, false);
            plate.transform.localPosition = new Vector3(0f, 2.15f, 0f);
            _nameplate = plate.AddComponent<TextMesh>();
            _nameplate.anchor = TextAnchor.LowerCenter;
            _nameplate.alignment = TextAlignment.Center;
            _nameplate.characterSize = 0.06f;
            _nameplate.fontSize = 48;
            _nameplate.color = new Color(0.98f, 0.90f, 0.62f, 1f);
            _nameplate.text = Data != null ? Data.displayName : "Story";
        }

        private void EnsureCollider()
        {
            CapsuleCollider capsule = GetComponent<CapsuleCollider>();
            if (capsule == null)
                capsule = gameObject.AddComponent<CapsuleCollider>();
            capsule.height = 1.8f;
            capsule.radius = 0.32f;
            capsule.center = new Vector3(0f, 0.9f, 0f);
            capsule.isTrigger = false;
        }
    }
}
