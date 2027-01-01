using UnityEngine;
using Gabagool.Characters;
using Gabagool.Player;

namespace Gabagool.Phone
{
    /// <summary>
    /// Low-poly phone held in the right hand. Local first-person view parents it to the camera
    /// because the character mesh is hidden.
    /// </summary>
    public sealed class PhoneProp : MonoBehaviour
    {
        private Transform _follow;
        private bool _cameraSpace;
        private Material _bodyMat;
        private Material _screenMat;

        public static PhoneProp Create()
        {
            var root = new GameObject("HeldPhone");
            var prop = root.AddComponent<PhoneProp>();
            prop.Build();
            root.SetActive(false);
            return prop;
        }

        public void SetVisible(bool visible)
        {
            if (gameObject.activeSelf != visible)
                gameObject.SetActive(visible);
        }

        public void Bind(PlayerController player, bool phoneOpen, bool localFirstPerson)
        {
            if (player == null || !phoneOpen)
            {
                _follow = null;
                SetVisible(false);
                return;
            }

            if (player.IsOwner && localFirstPerson)
            {
                Camera cam = Camera.main;
                _follow = cam != null ? cam.transform : player.transform;
                _cameraSpace = cam != null;
            }
            else
            {
                _follow = FindRightHand(player);
                _cameraSpace = false;
                if (_follow == null)
                    _follow = player.transform;
            }

            SetVisible(true);
            ApplyPose();
        }

        private void LateUpdate()
        {
            if (_follow == null || !gameObject.activeSelf)
                return;
            ApplyPose();
        }

        private void ApplyPose()
        {
            if (_follow == null)
                return;

            if (_cameraSpace)
            {
                transform.SetParent(_follow, false);
                transform.localPosition = new Vector3(0.16f, -0.14f, 0.38f);
                transform.localRotation = Quaternion.Euler(8f, -18f, 12f);
                transform.localScale = Vector3.one;
                return;
            }

            transform.SetParent(_follow, false);
            if (_follow.GetComponent<PlayerController>() != null)
            {
                transform.localPosition = new Vector3(0.28f, 1.12f, 0.22f);
                transform.localRotation = Quaternion.Euler(-12f, 18f, 8f);
            }
            else
            {
                transform.localPosition = new Vector3(0.02f, 0.04f, 0.03f);
                transform.localRotation = Quaternion.Euler(-70f, 90f, 10f);
            }

            transform.localScale = Vector3.one;
        }

        private void Build()
        {
            Shader lit = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            _bodyMat = new Material(lit) { name = "M_PhoneBody" };
            _screenMat = new Material(lit) { name = "M_PhoneScreen" };
            SetColor(_bodyMat, new Color(0.08f, 0.08f, 0.1f));
            SetColor(_screenMat, new Color(0.18f, 0.55f, 0.72f));
            if (_screenMat.HasProperty("_EmissionColor"))
            {
                _screenMat.EnableKeyword("_EMISSION");
                _screenMat.SetColor("_EmissionColor", new Color(0.12f, 0.42f, 0.55f));
            }

            CreatePart("Body", PrimitiveType.Cube, Vector3.zero, new Vector3(0.07f, 0.14f, 0.012f), _bodyMat);
            CreatePart("Screen", PrimitiveType.Cube, new Vector3(0f, 0.006f, 0.007f), new Vector3(0.058f, 0.112f, 0.004f), _screenMat);
            CreatePart("HomeBar", PrimitiveType.Cube, new Vector3(0f, -0.058f, 0.008f), new Vector3(0.022f, 0.004f, 0.003f), _bodyMat);
        }

        private void CreatePart(string name, PrimitiveType type, Vector3 localPos, Vector3 scale, Material mat)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(transform, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = scale;
            var renderer = go.GetComponent<Renderer>();
            renderer.sharedMaterial = mat;
        }

        private static void SetColor(Material mat, Color color)
        {
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);
        }

        public static Transform FindRightHand(PlayerController player)
        {
            if (player == null)
                return null;

            Transform searchRoot = player.transform;
            CharacterVisualHost host = player.GetComponent<CharacterVisualHost>();
            if (host != null && host.VisualRoot != null)
                searchRoot = host.VisualRoot.transform;

            Animator animator = searchRoot.GetComponent<Animator>() ?? searchRoot.GetComponentInChildren<Animator>();
            if (animator != null && animator.isHuman)
            {
                Transform bone = animator.GetBoneTransform(HumanBodyBones.RightHand);
                if (bone != null)
                    return bone;
            }

            Transform named = FindNamedHand(searchRoot);
            return named;
        }

        private static Transform FindNamedHand(Transform root)
        {
            if (root == null)
                return null;

            string n = root.name;
            if (n.IndexOf("RightHand", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Hand_R", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.IndexOf("Hand.R", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.Equals("Wrist.R", System.StringComparison.OrdinalIgnoreCase))
                return root;

            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindNamedHand(root.GetChild(i));
                if (found != null)
                    return found;
            }

            return null;
        }

        private void OnDestroy()
        {
            if (_bodyMat != null)
                Destroy(_bodyMat);
            if (_screenMat != null)
                Destroy(_screenMat);
        }
    }
}
