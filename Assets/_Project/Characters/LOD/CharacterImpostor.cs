using UnityEngine;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Very low-poly stand-in used past ~60 m. Shared capsule/sphere meshes and
    /// palette materials keep distant crowds cheap and batchable.
    /// </summary>
    public class CharacterImpostor : MonoBehaviour
    {
        private Transform _root;
        private MeshRenderer _body;
        private MeshRenderer _head;
        private MeshRenderer _hair;
        private MeshRenderer _hat;
        private static Mesh _capsuleMesh;
        private static Mesh _sphereMesh;
        private static Mesh _cylinderMesh;

        public bool IsBuilt => _root != null;
        public Transform VisualRoot => _root;

        public void EnsureBuilt()
        {
            if (_root != null)
                return;

            CharacterCrowdMaterials.EnsureReady();
            CacheMeshes();

            var go = new GameObject("CrowdImpostor");
            go.transform.SetParent(transform, false);
            go.layer = gameObject.layer;
            _root = go.transform;

            _body = CreatePart("Body", _capsuleMesh, new Vector3(0f, 0.9f, 0f), new Vector3(0.72f, 0.9f, 0.72f));
            _head = CreatePart("Head", _sphereMesh, new Vector3(0f, 1.62f, 0f), new Vector3(0.28f, 0.28f, 0.28f));
            _hair = CreatePart("Hair", _sphereMesh, new Vector3(0f, 1.72f, 0f), new Vector3(0.30f, 0.16f, 0.30f));
            _hat = CreatePart("Hat", _cylinderMesh, new Vector3(0f, 1.80f, 0f), new Vector3(0.32f, 0.05f, 0.32f));
            SetVisible(false);
        }

        public void Apply(CharacterAppearance look)
        {
            EnsureBuilt();
            if (look == null)
                return;

            float height = Mathf.Max(0.7f, look.HeightScale);
            float width = Mathf.Max(0.7f, look.WidthScale);
            _root.localScale = new Vector3(width, height, width);

            if (_body != null)
                _body.sharedMaterial = CharacterCrowdMaterials.Body(look.Primary);
            if (_head != null)
                _head.sharedMaterial = CharacterCrowdMaterials.Skin(look.Skin);
            if (_hair != null)
            {
                bool bald = string.Equals(look.HairStyle, "bald", System.StringComparison.OrdinalIgnoreCase);
                _hair.enabled = !bald;
                _hair.sharedMaterial = CharacterCrowdMaterials.Hair(look.Hair);
            }
            if (_hat != null)
            {
                bool hat = !string.IsNullOrEmpty(look.Headwear) &&
                           !look.Headwear.Equals("none", System.StringComparison.OrdinalIgnoreCase);
                _hat.gameObject.SetActive(hat);
                _hat.sharedMaterial = CharacterCrowdMaterials.Body(look.Accent);
            }
        }

        public void SetVisible(bool visible)
        {
            if (_root == null)
                return;
            if (_root.gameObject.activeSelf != visible)
                _root.gameObject.SetActive(visible);
        }

        private MeshRenderer CreatePart(string name, Mesh mesh, Vector3 localPos, Vector3 localScale)
        {
            var go = new GameObject(name);
            go.transform.SetParent(_root, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = localScale;
            go.layer = gameObject.layer;
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            renderer.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            renderer.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            return renderer;
        }

        private static void CacheMeshes()
        {
            if (_capsuleMesh != null && _sphereMesh != null && _cylinderMesh != null)
                return;

            _capsuleMesh = GrabPrimitiveMesh(PrimitiveType.Capsule);
            _sphereMesh = GrabPrimitiveMesh(PrimitiveType.Sphere);
            _cylinderMesh = GrabPrimitiveMesh(PrimitiveType.Cylinder);
        }

        private static Mesh GrabPrimitiveMesh(PrimitiveType type)
        {
            GameObject temp = GameObject.CreatePrimitive(type);
            Mesh mesh = temp.GetComponent<MeshFilter>().sharedMesh;
            Collider collider = temp.GetComponent<Collider>();
            if (collider != null)
                Object.Destroy(collider);
            Object.Destroy(temp);
            return mesh;
        }
    }
}
