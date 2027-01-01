using UnityEngine;
using UnityEngine.UI;

namespace Gabagool.World
{
    /// <summary>
    /// Lit Vegas rooftop billboard welcoming Timmy on Building_04 (Golden Gabagool Club),
    /// plus scattered flat flyers on the sidewalk outside its entrance.
    /// </summary>
    public class TimmyBillboard : MonoBehaviour
    {
        [Header("Photo")]
        public Texture2D photoTexture;

        [Header("Billboard Dimensions (meters)")]
        public float boardWidth = 10.5f;
        public float boardHeight = 4.6f;
        public float strutHeight = 3.0f;

        [Header("Sidewalk Flyers")]
        public Vector3 flyerCenterWorld;
        public bool spawnFlyers = true;
        public int flyerCount = 16;

        private bool _built;

        private void Start()
        {
            BuildIfNeeded();
        }

        public void BuildIfNeeded()
        {
            if (_built) return;
            _built = true;

            float boardCenterY = strutHeight + boardHeight * 0.5f;

            // 1. Twin rooftop steel support struts
            Material poleMat = CreateLitMaterial(new Color(0.14f, 0.14f, 0.17f), Color.black, 0f);
            for (int side = -1; side <= 1; side += 2)
            {
                var pole = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                pole.name = side < 0 ? "Strut_Left" : "Strut_Right";
                pole.transform.SetParent(transform, false);
                pole.transform.localPosition = new Vector3(side * (boardWidth * 0.34f), strutHeight * 0.5f, -0.35f);
                pole.transform.localScale = new Vector3(0.32f, strutHeight * 0.5f, 0.32f);
                var col = pole.GetComponent<Collider>();
                if (col != null) Destroy(col);
                pole.GetComponent<Renderer>().sharedMaterial = poleMat;
            }

            // 2. Glowing gold outer frame
            Material goldFrameMat = CreateLitMaterial(
                new Color(1f, 0.78f, 0.18f),
                new Color(1f, 0.76f, 0.16f),
                2.5f
            );
            var frame = GameObject.CreatePrimitive(PrimitiveType.Cube);
            frame.name = "GoldFrame";
            frame.transform.SetParent(transform, false);
            frame.transform.localPosition = new Vector3(0f, boardCenterY, -0.18f);
            frame.transform.localScale = new Vector3(boardWidth + 0.55f, boardHeight + 0.55f, 0.24f);
            var frameCol = frame.GetComponent<Collider>();
            if (frameCol != null) Destroy(frameCol);
            frame.GetComponent<Renderer>().sharedMaterial = goldFrameMat;

            // 3. Dark casino velvet backing
            Material backingMat = CreateLitMaterial(
                new Color(0.08f, 0.05f, 0.14f),
                new Color(0.10f, 0.06f, 0.18f),
                0.75f
            );
            var backing = GameObject.CreatePrimitive(PrimitiveType.Cube);
            backing.name = "BoardBacking";
            backing.transform.SetParent(transform, false);
            backing.transform.localPosition = new Vector3(0f, boardCenterY, -0.05f);
            backing.transform.localScale = new Vector3(boardWidth, boardHeight, 0.12f);
            var backCol = backing.GetComponent<Collider>();
            if (backCol != null) Destroy(backCol);
            backing.GetComponent<Renderer>().sharedMaterial = backingMat;

            // 4. Overhead neon light bar + warm point light so it glows at night
            Material barMat = CreateLitMaterial(Color.white, new Color(1f, 0.92f, 0.65f), 3.6f);
            var lightBar = GameObject.CreatePrimitive(PrimitiveType.Cube);
            lightBar.name = "TopNeonBar";
            lightBar.transform.SetParent(transform, false);
            lightBar.transform.localPosition = new Vector3(0f, boardCenterY + boardHeight * 0.5f + 0.38f, 0.35f);
            lightBar.transform.localScale = new Vector3(boardWidth * 0.92f, 0.14f, 0.14f);
            var barCol = lightBar.GetComponent<Collider>();
            if (barCol != null) Destroy(barCol);
            lightBar.GetComponent<Renderer>().sharedMaterial = barMat;

            var lightObj = new GameObject("BillboardLight");
            lightObj.transform.SetParent(transform, false);
            lightObj.transform.localPosition = new Vector3(0f, boardCenterY + 0.4f, 2.8f);
            var pt = lightObj.AddComponent<Light>();
            pt.type = LightType.Point;
            pt.color = new Color(1f, 0.88f, 0.62f);
            pt.intensity = 22f;
            pt.range = 18f;
            pt.shadows = LightShadows.None;

            // 5. World-space UI Canvas on the front face (+Z faces the street/spawn sidewalk)
            var canvasObj = new GameObject("BillboardCanvas");
            canvasObj.transform.SetParent(transform, false);
            canvasObj.transform.localPosition = new Vector3(0f, boardCenterY, 0.08f);
            canvasObj.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);

            var canvas = canvasObj.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.WorldSpace;

            var rt = canvas.GetComponent<RectTransform>();
            float pxW = 1400f;
            float pxH = 600f;
            rt.sizeDelta = new Vector2(pxW, pxH);
            float scale = boardWidth / pxW;
            rt.localScale = new Vector3(scale, scale, scale);

            Font font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (font == null) font = Resources.GetBuiltinResource<Font>("Arial.ttf");

            var bg = CreateUiObject("PanelBg", canvasObj.transform);
            Stretch(bg.GetComponent<RectTransform>(), 0f, 0f, 0f, 0f);
            var bgImg = bg.AddComponent<Image>();
            bgImg.color = new Color(0.08f, 0.04f, 0.14f, 0.96f);

            // Left gold photo frame
            var photoFrame = CreateUiObject("PhotoFrame", canvasObj.transform);
            var pfRt = photoFrame.GetComponent<RectTransform>();
            pfRt.anchorMin = new Vector2(0f, 0.5f);
            pfRt.anchorMax = new Vector2(0f, 0.5f);
            pfRt.pivot = new Vector2(0f, 0.5f);
            pfRt.anchoredPosition = new Vector2(45f, 0f);
            pfRt.sizeDelta = new Vector2(430f, 430f);
            var pfImg = photoFrame.AddComponent<Image>();
            pfImg.color = new Color(1f, 0.80f, 0.18f, 1f);

            var photoInner = CreateUiObject("PhotoInner", photoFrame.transform);
            Stretch(photoInner.GetComponent<RectTransform>(), 14f, 14f, 14f, 14f);
            if (photoTexture != null)
            {
                var raw = photoInner.AddComponent<RawImage>();
                raw.texture = photoTexture;
                raw.color = Color.white;
            }
            else
            {
                var innerBg = photoInner.AddComponent<Image>();
                innerBg.color = new Color(0.15f, 0.09f, 0.24f, 1f);
                var starText = CreateText("Placeholder", photoInner.transform, font, "\u2605\nTIMMY", 76, FontStyle.Bold, new Color(1f, 0.85f, 0.22f), TextAnchor.MiddleCenter);
                Stretch(starText.GetComponent<RectTransform>(), 10f, 10f, 10f, 10f);
            }

            // Right text column
            var textCol = CreateUiObject("TextColumn", canvasObj.transform);
            var tcRt = textCol.GetComponent<RectTransform>();
            tcRt.anchorMin = new Vector2(0f, 0f);
            tcRt.anchorMax = new Vector2(1f, 1f);
            tcRt.offsetMin = new Vector2(515f, 40f);
            tcRt.offsetMax = new Vector2(-40f, -40f);

            var title = CreateText(
                "Headline",
                textCol.transform,
                font,
                "WELCOME TO VEGAS, TIMMY!",
                78,
                FontStyle.Bold,
                new Color(1f, 0.84f, 0.20f),
                TextAnchor.MiddleCenter
            );
            SetAnchoredBox(title.GetComponent<RectTransform>(), 0f, 0.56f, 1f, 0.98f);
            AddOutline(title.gameObject, new Color(0.95f, 0.25f, 0.08f, 0.9f), 3f);

            var sub = CreateText(
                "Subtitle",
                textCol.transform,
                font,
                "This whole city was built for you.\nGo run the town, champ.",
                44,
                FontStyle.Bold,
                new Color(0.98f, 0.96f, 0.90f),
                TextAnchor.MiddleCenter
            );
            SetAnchoredBox(sub.GetComponent<RectTransform>(), 0.02f, 0.20f, 0.98f, 0.55f);

            var sig = CreateText(
                "Signature",
                textCol.transform,
                font,
                "- Dakota, Fabio & Ricky",
                34,
                FontStyle.Italic,
                new Color(1f, 0.78f, 0.35f),
                TextAnchor.MiddleRight
            );
            SetAnchoredBox(sig.GetComponent<RectTransform>(), 0.05f, 0.02f, 0.96f, 0.20f);

            // 6. Scatter 16 flat flyers on the sidewalk outside Golden Gabagool Club
            if (spawnFlyers && flyerCount > 0)
            {
                SpawnSidewalkFlyers();
            }

            Debug.Log("[Gabagool] TimmyBillboard built on Building_04 roof at " + transform.position + " photo=" + (photoTexture != null ? photoTexture.name : "placeholder") + " flyers=" + (spawnFlyers ? flyerCount : 0));
        }

        private void SpawnSidewalkFlyers()
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Texture") ?? Shader.Find("Standard");
            var flyerMat = new Material(shader);
            if (photoTexture != null)
            {
                flyerMat.mainTexture = photoTexture;
                if (flyerMat.HasProperty("_BaseMap"))
                    flyerMat.SetTexture("_BaseMap", photoTexture);
            }
            flyerMat.color = Color.white;
            if (flyerMat.HasProperty("_BaseColor"))
                flyerMat.SetColor("_BaseColor", Color.white);

            var flyerRoot = new GameObject("TimmySidewalkFlyers");
            var rng = new System.Random(42077);
            for (int i = 0; i < flyerCount; i++)
            {
                var quad = GameObject.CreatePrimitive(PrimitiveType.Quad);
                quad.name = "TimmyFlyer_" + (i + 1);
                quad.transform.SetParent(flyerRoot.transform, false);
                var col = quad.GetComponent<Collider>();
                if (col != null) Destroy(col);

                float dx = (float)(rng.NextDouble() * 9.0 - 4.5);
                float dz = (float)(rng.NextDouble() * 3.6 - 1.8);
                float yaw = (float)(rng.NextDouble() * 360.0);
                float size = (float)(0.38 + rng.NextDouble() * 0.16);

                // Slight stagger in Y to prevent any z-fighting between overlapping flyers
                quad.transform.position = new Vector3(
                    flyerCenterWorld.x + dx,
                    flyerCenterWorld.y + 0.015f + i * 0.0008f,
                    flyerCenterWorld.z + dz
                );
                quad.transform.rotation = Quaternion.Euler(90f, yaw, 0f);
                quad.transform.localScale = new Vector3(size, size, 1f);
                quad.GetComponent<Renderer>().sharedMaterial = flyerMat;
            }
        }

        private static GameObject CreateUiObject(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return go;
        }

        private static Text CreateText(string name, Transform parent, Font font, string content, int size, FontStyle style, Color color, TextAnchor align)
        {
            var go = CreateUiObject(name, parent);
            var t = go.AddComponent<Text>();
            t.font = font;
            t.text = content;
            t.fontSize = size;
            t.fontStyle = style;
            t.color = color;
            t.alignment = align;
            t.horizontalOverflow = HorizontalWrapMode.Wrap;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }

        private static void AddOutline(GameObject go, Color color, float dist)
        {
            var o = go.AddComponent<Outline>();
            o.effectColor = color;
            o.effectDistance = new Vector2(dist, -dist);
        }

        private static void Stretch(RectTransform rt, float left, float bottom, float right, float top)
        {
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = new Vector2(left, bottom);
            rt.offsetMax = new Vector2(-right, -top);
        }

        private static void SetAnchoredBox(RectTransform rt, float minX, float minY, float maxX, float maxY)
        {
            rt.anchorMin = new Vector2(minX, minY);
            rt.anchorMax = new Vector2(maxX, maxY);
            rt.offsetMin = Vector2.zero;
            rt.offsetMax = Vector2.zero;
        }

        private static Material CreateLitMaterial(Color baseColor, Color emissionColor, float emissionIntensity)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var mat = new Material(shader);
            mat.color = baseColor;
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", baseColor);
            if (emissionIntensity > 0f && mat.HasProperty("_EmissionColor"))
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", emissionColor * emissionIntensity);
            }
            return mat;
        }
    }
}
