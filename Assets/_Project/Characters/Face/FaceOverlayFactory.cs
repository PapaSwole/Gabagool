using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Builds a lightweight overlay face for Quaternius meshes that only have painted eyes and mouths.
    /// Player creator faces already expose PD_ parts, so those skip a second overlay.
    /// </summary>
    public static class FaceOverlayFactory
    {
        public const string Prefix = "FA_";

        public static bool HasAuthoredFaceParts(Transform visualRoot)
        {
            if (visualRoot == null)
                return false;
            return FaceMeshUtil.FindNamed(visualRoot, "PD_EyeL") != null ||
                   FaceMeshUtil.FindNamed(visualRoot, "PD_Mouth") != null ||
                   FaceMeshUtil.FindNamed(visualRoot, "EyeL") != null ||
                   FaceMeshUtil.FindNamed(visualRoot, "LeftEye") != null;
        }

        public static void Ensure(GameObject visual, Transform head, CharacterAppearance look)
        {
            if (visual == null || head == null)
                return;
            if (HasAuthoredFaceParts(visual.transform))
            {
                EnsureLidsForAuthoredEyes(visual.transform, look);
                return;
            }

            if (FaceMeshUtil.FindNamed(head, Prefix + "EyeL") != null)
                return;

            Color skin = look != null ? look.Skin : new Color(0.86f, 0.70f, 0.56f);
            Color hair = look != null ? look.Hair * 0.85f : new Color(0.12f, 0.08f, 0.06f);
            Color lip = Color.Lerp(skin, new Color(0.55f, 0.22f, 0.22f), 0.45f);
            Color white = new Color(0.95f, 0.94f, 0.92f);
            Color iris = new Color(0.20f, 0.14f, 0.10f);
            Color pupil = new Color(0.05f, 0.04f, 0.04f);

            float s = Mathf.Max(0.35f, visual.transform.lossyScale.y);
            float inv = 1f / Mathf.Max(0.01f, head.lossyScale.x);
            Transform host = visual.transform;
            Vector3 up = host.up;
            Vector3 fwd = host.forward;
            Vector3 right = host.right;
            Vector3 origin = head.position;

            Vector3 eyeMid = origin + up * (0.108f * s) + fwd * (0.102f * s);
            float spread = 0.034f * s;
            MakeEye(head, Prefix + "EyeL", eyeMid - right * spread, 0.028f * s, white, iris, pupil, skin, inv);
            MakeEye(head, Prefix + "EyeR", eyeMid + right * spread, 0.028f * s, white, iris, pupil, skin, inv);

            PlaceWorld(head, FaceMeshUtil.Primitive(head, Prefix + "BrowL", PrimitiveType.Cube, Vector3.zero, new Vector3(0.042f, 0.008f, 0.012f) * s * inv, hair).transform,
                eyeMid - right * spread + up * (0.026f * s) + fwd * (0.004f * s));
            PlaceWorld(head, FaceMeshUtil.Primitive(head, Prefix + "BrowR", PrimitiveType.Cube, Vector3.zero, new Vector3(0.042f, 0.008f, 0.012f) * s * inv, hair).transform,
                eyeMid + right * spread + up * (0.026f * s) + fwd * (0.004f * s));

            Vector3 mouthPos = origin + up * (0.038f * s) + fwd * (0.108f * s);
            PlaceWorld(head, FaceMeshUtil.Primitive(head, Prefix + "Mouth", PrimitiveType.Cube, Vector3.zero, new Vector3(0.046f, 0.010f, 0.012f) * s * inv, lip).transform, mouthPos);
            PlaceWorld(head, FaceMeshUtil.Primitive(head, Prefix + "Lip", PrimitiveType.Cube, Vector3.zero, new Vector3(0.040f, 0.008f, 0.010f) * s * inv, Color.Lerp(lip, skin, 0.25f)).transform,
                mouthPos - up * (0.008f * s));
        }

        public static void EnsureLidsForAuthoredEyes(Transform searchRoot, CharacterAppearance look)
        {
            if (searchRoot == null)
                return;
            Transform head = FaceMeshUtil.FindHead(searchRoot.gameObject) ?? searchRoot;
            Transform eyeL = FaceMeshUtil.FindNamed(searchRoot, "PD_EyeL") ?? FaceMeshUtil.FindNamed(searchRoot, "EyeL") ?? FaceMeshUtil.FindNamed(searchRoot, "LeftEye");
            Transform eyeR = FaceMeshUtil.FindNamed(searchRoot, "PD_EyeR") ?? FaceMeshUtil.FindNamed(searchRoot, "EyeR") ?? FaceMeshUtil.FindNamed(searchRoot, "RightEye");
            Color skin = look != null ? look.Skin : new Color(0.86f, 0.70f, 0.56f);
            float inv = 1f / Mathf.Max(0.01f, head.lossyScale.x);
            if (eyeL != null && FaceMeshUtil.FindNamed(searchRoot, Prefix + "LidL") == null)
                MakeLid(head, Prefix + "LidL", eyeL, skin, inv);
            if (eyeR != null && FaceMeshUtil.FindNamed(searchRoot, Prefix + "LidR") == null)
                MakeLid(head, Prefix + "LidR", eyeR, skin, inv);
        }

        private static void MakeEye(Transform head, string name, Vector3 worldPos, float width, Color white, Color iris, Color pupil, Color skin, float inv)
        {
            GameObject eye = FaceMeshUtil.Primitive(head, name, PrimitiveType.Sphere, Vector3.zero, new Vector3(width, width * 0.72f, width * 0.45f) * inv, white);
            PlaceWorld(head, eye.transform, worldPos);
            GameObject irisGo = FaceMeshUtil.Primitive(head, name + "Iris", PrimitiveType.Sphere, Vector3.zero, new Vector3(width * 0.55f, width * 0.50f, width * 0.28f) * inv, iris);
            PlaceWorld(head, irisGo.transform, worldPos + head.forward * (width * 0.18f));
            GameObject pupilGo = FaceMeshUtil.Primitive(head, name + "Pupil", PrimitiveType.Sphere, Vector3.zero, new Vector3(width * 0.26f, width * 0.26f, width * 0.22f) * inv, pupil);
            PlaceWorld(head, pupilGo.transform, worldPos + head.forward * (width * 0.28f));
            MakeLid(head, name.Replace("Eye", "Lid"), eye.transform, skin, inv);
        }

        private static void MakeLid(Transform head, string name, Transform eye, Color skin, float inv)
        {
            Vector3 scale = eye.lossyScale;
            float w = Mathf.Max(0.02f, Mathf.Abs(scale.x) * 1.15f);
            float h = Mathf.Max(0.012f, Mathf.Abs(scale.y) * 1.05f);
            GameObject lid = FaceMeshUtil.Primitive(head, name, PrimitiveType.Cube, Vector3.zero, new Vector3(w, h, Mathf.Max(0.008f, scale.z * 0.7f)) * inv, skin);
            PlaceWorld(head, lid.transform, eye.position + head.up * (h * 0.55f) + head.forward * 0.004f);
        }

        private static void PlaceWorld(Transform head, Transform part, Vector3 worldPos)
        {
            part.position = worldPos;
            part.rotation = head.rotation;
        }
    }
}
