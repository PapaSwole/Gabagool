using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Tiny runtime mesh helpers for overlay lids, pupils, brows, and mouths.
    /// </summary>
    public static class FaceMeshUtil
    {
        private static Material _lit;
        private static readonly MaterialPropertyBlock Block = new MaterialPropertyBlock();

        public static Material LitMaterial()
        {
            if (_lit != null)
                return _lit;

            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            _lit = new Material(shader) { name = "M_FaceOverlay", enableInstancing = true };
            return _lit;
        }

        public static GameObject Primitive(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 localScale, Color color, Vector3? euler = null)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Collider collider = go.GetComponent<Collider>();
            if (collider != null)
                Object.Destroy(collider);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(euler ?? Vector3.zero);
            go.transform.localScale = localScale;
            Tint(go.GetComponent<Renderer>(), color);
            return go;
        }

        public static void Tint(Renderer renderer, Color color)
        {
            if (renderer == null)
                return;
            renderer.sharedMaterial = LitMaterial();
            renderer.GetPropertyBlock(Block);
            Block.SetColor("_BaseColor", color);
            Block.SetColor("_Color", color);
            renderer.SetPropertyBlock(Block);
        }

        public static Transform FindNamed(Transform root, string name)
        {
            if (root == null)
                return null;
            if (root.name == name)
                return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindNamed(root.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }

        public static Transform FindHead(GameObject visual)
        {
            if (visual == null)
                return null;

            Animator animator = visual.GetComponent<Animator>() ?? visual.GetComponentInChildren<Animator>();
            if (animator != null && animator.avatar != null && animator.isHuman)
            {
                Transform bone = animator.GetBoneTransform(HumanBodyBones.Head);
                if (bone != null)
                    return bone;
            }

            Transform named = FindNamed(visual.transform, "Head");
            return named != null ? named : visual.transform;
        }

        public static void DestroyPrefixed(Transform root, string prefix)
        {
            if (root == null)
                return;

            for (int i = root.childCount - 1; i >= 0; i--)
            {
                Transform child = root.GetChild(i);
                if (child == null)
                    continue;
                if (child.name.StartsWith(prefix))
                    Object.Destroy(child.gameObject);
                else
                    DestroyPrefixed(child, prefix);
            }
        }
    }
}
