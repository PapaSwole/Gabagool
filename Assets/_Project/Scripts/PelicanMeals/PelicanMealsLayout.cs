using UnityEngine;
using Gabagool.World;

namespace Gabagool.PelicanMeals
{
    /// <summary>Shared layout numbers and material helpers for the Pelican Meals building.</summary>
    public static class PelicanMealsLayout
    {
        // Arts District: intersection of South Main Street and West Charleston Boulevard.
        public static readonly Vector3 Intersection = new Vector3(-1081.761f, 0f, -1236.617f);

        // Nearest clear lot to the NW corner that fits the 30 m x 36 m footprint without
        // covering existing city buildings or roads (about 135 m NW of the intersection).
        public static readonly Vector3 BuildingCenter = new Vector3(-1199.761f, 0f, -1170.617f);

        // Delivery drop-off on the open ground south-west of the intersection, across W Charleston.
        public static readonly Vector3 DropOff = new Vector3(-1133.8f, 0f, -1252.6f);

        public const float HalfDepth = 15f;  // local X: front (+X, faces east toward S Main) to back
        public const float HalfWidth = 18f;  // local Z
        public const float WallHeight = 6f;
        public const float CeilingHeight = 4.2f;

        public static readonly Color Orange = Hex("#FF7C12");
        public static readonly Color DarkOrange = Hex("#E56B08");
        public static readonly Color Amber = Hex("#FF9C12");
        public static readonly Color Pale = Hex("#FFF4EA");
        public static readonly Color Black = new Color(0.03f, 0.03f, 0.035f);
        public static readonly Color White = Color.white;

        public static Color Hex(string hex)
        {
            Color c;
            return ColorUtility.TryParseHtmlString(hex, out c) ? c : Color.magenta;
        }

        public static Material Lit(string name, Color color, float smoothness = 0.35f)
        {
            return UrpEmissionUtil.CreateLitMaterial(name, color, Color.black, smoothness);
        }

        public static Material Emissive(string name, Color color, Color emission, float smoothness = 0.35f)
        {
            return UrpEmissionUtil.CreateLitMaterial(name, color, emission, smoothness);
        }

        public static Material Textured(string name, Texture2D tex, Color tint)
        {
            var mat = UrpEmissionUtil.CreateLitMaterial(name, tint, Color.black, 0.3f);
            if (tex != null)
            {
                if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", tex);
                if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", tex);
            }
            return mat;
        }

        public static Material Transparent(string name, Color color)
        {
            var mat = UrpEmissionUtil.CreateLitMaterial(name, color, Color.black, 0.9f);
            if (mat.HasProperty("_Surface")) mat.SetFloat("_Surface", 1f);
            if (mat.HasProperty("_Blend")) mat.SetFloat("_Blend", 0f);
            if (mat.HasProperty("_SrcBlend")) mat.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
            if (mat.HasProperty("_DstBlend")) mat.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            if (mat.HasProperty("_ZWrite")) mat.SetFloat("_ZWrite", 0f);
            mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            mat.SetOverrideTag("RenderType", "Transparent");
            mat.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            return mat;
        }

        public static Texture2D LoadTexture(string name)
        {
            return Resources.Load<Texture2D>("PelicanMeals/" + name);
        }

        public static GameObject Box(Transform parent, string name, Vector3 localPos, Vector3 size, Material mat, bool collider = true)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = size;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null) Object.Destroy(c);
            }
            var r = go.GetComponent<Renderer>();
            if (r != null && mat != null) r.sharedMaterial = mat;
            return go;
        }

        public static GameObject Prim(PrimitiveType type, Transform parent, string name, Vector3 localPos, Vector3 size, Material mat, bool collider = false)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = size;
            if (!collider)
            {
                var c = go.GetComponent<Collider>();
                if (c != null) Object.Destroy(c);
            }
            var r = go.GetComponent<Renderer>();
            if (r != null && mat != null) r.sharedMaterial = mat;
            return go;
        }

        /// <summary>Vertical quad facing local +X (after the given yaw).</summary>
        public static GameObject Quad(Transform parent, string name, Vector3 localPos, Vector2 size, Material mat, float yawDeg)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Quad);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(0f, yawDeg, 0f);
            go.transform.localScale = new Vector3(size.x, size.y, 1f);
            var c = go.GetComponent<Collider>();
            if (c != null) Object.Destroy(c);
            var r = go.GetComponent<Renderer>();
            if (r != null && mat != null) r.sharedMaterial = mat;
            return go;
        }

        public static TextMesh Text(Transform parent, string name, string text, Vector3 localPos, float yawDeg, float charSize, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            // TextMesh faces -Z by default; yaw so it faces the requested direction.
            go.transform.localRotation = Quaternion.Euler(0f, yawDeg + 180f, 0f);
            var tm = go.AddComponent<TextMesh>();
            Font font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (font == null) font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            if (font != null)
            {
                tm.font = font;
                var mr = go.GetComponent<MeshRenderer>();
                if (mr != null) mr.sharedMaterial = font.material;
            }
            tm.text = text;
            tm.fontSize = 64;
            tm.characterSize = charSize;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.color = color;
            tm.fontStyle = FontStyle.Bold;
            return tm;
        }
    }
}
