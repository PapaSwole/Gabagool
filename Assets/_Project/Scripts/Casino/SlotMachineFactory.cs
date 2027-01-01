using Unity.Netcode;
using UnityEngine;
using Gabagool.Casino.Math;

namespace Gabagool.Casino
{
    /// <summary>
    /// Builds the placeholder slot cabinet from primitives so the prefab and runtime
    /// fallback share one layout. Safe to call in edit mode or play mode.
    /// </summary>
    public static class SlotMachineFactory
    {
        public const string RootName = "SlotMachine";
        public const string ReelPrefix = "Reel_";

        public static readonly Color CabinetColor = new Color(0.42f, 0.08f, 0.12f);
        public static readonly Color TrimColor = new Color(0.92f, 0.76f, 0.22f);
        public static readonly Color ScreenColor = new Color(0.08f, 0.08f, 0.10f);

        public static GameObject Create(SlotPaytable paytable, int betAmount = SlotMachine.DefaultBet)
        {
            var root = new GameObject(RootName);

            var networkObject = root.AddComponent<NetworkObject>();
            networkObject.SynchronizeTransform = false;

            var machine = root.AddComponent<SlotMachine>();
            machine.paytable = paytable;
            machine.betAmount = betAmount;
            machine.interactRange = SlotMachine.DefaultInteractRange;

            BuildVisuals(root.transform);
            machine.CacheVisuals();
            return root;
        }

        public static void BuildVisuals(Transform root)
        {
            if (root.Find("Cabinet") != null)
                return;

            Material cabinetMat = CreateLitMaterial("M_SlotCabinet", CabinetColor);
            Material trimMat = CreateLitMaterial("M_SlotTrim", TrimColor);
            Material screenMat = CreateLitMaterial("M_SlotScreen", ScreenColor);

            CreatePrimitive(PrimitiveType.Cube, "Cabinet", root, new Vector3(0f, 0.85f, 0f), new Vector3(1.05f, 1.7f, 0.7f), cabinetMat, keepCollider: true);
            CreatePrimitive(PrimitiveType.Cube, "Base", root, new Vector3(0f, 0.08f, 0.02f), new Vector3(1.15f, 0.16f, 0.82f), trimMat, keepCollider: false);
            CreatePrimitive(PrimitiveType.Cube, "Marquee", root, new Vector3(0f, 1.82f, 0.02f), new Vector3(1.12f, 0.28f, 0.74f), trimMat, keepCollider: false);
            CreatePrimitive(PrimitiveType.Cube, "Screen", root, new Vector3(0f, 1.18f, 0.36f), new Vector3(0.92f, 0.62f, 0.04f), screenMat, keepCollider: false);
            CreatePrimitive(PrimitiveType.Cube, "LeverArm", root, new Vector3(0.62f, 1.15f, 0f), new Vector3(0.08f, 0.55f, 0.08f), trimMat, keepCollider: false);
            CreatePrimitive(PrimitiveType.Sphere, "LeverKnob", root, new Vector3(0.62f, 1.46f, 0f), new Vector3(0.16f, 0.16f, 0.16f), cabinetMat, keepCollider: false);

            for (int i = 0; i < SlotPaytableData.ReelCount; i++)
            {
                float x = -0.28f + i * 0.28f;
                var reel = CreatePrimitive(
                    PrimitiveType.Cylinder,
                    ReelPrefix + i,
                    root,
                    new Vector3(x, 1.18f, 0.40f),
                    new Vector3(0.22f, 0.12f, 0.22f),
                    CreateLitMaterial("M_SlotReel_" + i, Color.white),
                    keepCollider: false);
                reel.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);

                var labelObj = new GameObject("SymbolLabel_" + i);
                labelObj.transform.SetParent(root, false);
                labelObj.transform.localPosition = new Vector3(x, 1.18f, 0.54f);
                labelObj.transform.localRotation = Quaternion.identity;
                var text = labelObj.AddComponent<TextMesh>();
                text.text = "BAR";
                text.anchor = TextAnchor.MiddleCenter;
                text.alignment = TextAlignment.Center;
                text.characterSize = 0.06f;
                text.fontSize = 48;
                text.color = Color.white;
                text.fontStyle = FontStyle.Bold;
            }

            var lightObj = new GameObject("WinLight");
            lightObj.transform.SetParent(root, false);
            lightObj.transform.localPosition = new Vector3(0f, 1.95f, 0.2f);
            var light = lightObj.AddComponent<Light>();
            light.type = LightType.Point;
            light.range = 4.5f;
            light.intensity = 0f;
            light.color = new Color(1f, 0.85f, 0.25f);
            light.enabled = false;

            var audio = root.GetComponent<AudioSource>();
            if (audio == null)
                audio = root.gameObject.AddComponent<AudioSource>();
            audio.playOnAwake = false;
            audio.spatialBlend = 1f;
            audio.minDistance = 1.2f;
            audio.maxDistance = 12f;
        }

        public static Color GetSymbolColor(SlotSymbol symbol)
        {
            switch (symbol)
            {
                case SlotSymbol.Cherry: return new Color(0.86f, 0.12f, 0.22f);
                case SlotSymbol.Bar: return new Color(0.82f, 0.82f, 0.86f);
                case SlotSymbol.Seven: return new Color(0.95f, 0.18f, 0.16f);
                case SlotSymbol.Dice: return new Color(0.95f, 0.95f, 0.92f);
                case SlotSymbol.Chip: return new Color(0.18f, 0.55f, 0.95f);
                default: return Color.white;
            }
        }

        public static string GetSymbolLabel(SlotSymbol symbol)
        {
            switch (symbol)
            {
                case SlotSymbol.Cherry: return "CHERRY";
                case SlotSymbol.Bar: return "BAR";
                case SlotSymbol.Seven: return "SEVEN";
                case SlotSymbol.Dice: return "DICE";
                case SlotSymbol.Chip: return "CHIP";
                default: return "?";
            }
        }

        private static GameObject CreatePrimitive(
            PrimitiveType type,
            string name,
            Transform parent,
            Vector3 localPos,
            Vector3 localScale,
            Material material,
            bool keepCollider)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = localScale;
            go.GetComponent<Renderer>().sharedMaterial = material;

            if (!keepCollider)
            {
                var collider = go.GetComponent<Collider>();
                if (collider != null)
                {
                    if (Application.isPlaying)
                        Object.Destroy(collider);
                    else
                        Object.DestroyImmediate(collider);
                }
            }

            return go;
        }

        public static Material CreateLitMaterial(string name, Color color)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            if (shader == null) shader = Shader.Find("Sprites/Default");

            var mat = new Material(shader) { name = name };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            else if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);
            return mat;
        }
    }
}
