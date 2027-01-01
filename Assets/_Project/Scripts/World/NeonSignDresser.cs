using UnityEngine;

namespace Gabagool.World
{
    /// <summary>
    /// Adds simple neon marquees to objects named Building_* at runtime so the
    /// gray-block street reads as Vegas after dusk without editing partner prefabs.
    /// </summary>
    public class NeonSignDresser : MonoBehaviour
    {
        public const string RootName = "TimeOfDayNeonSigns";

        private static readonly Color[] Palette =
        {
            new Color(1.00f, 0.78f, 0.18f),
            new Color(0.18f, 0.92f, 1.00f),
            new Color(1.00f, 0.22f, 0.38f),
            new Color(0.28f, 1.00f, 0.55f),
            new Color(1.00f, 0.35f, 0.85f)
        };

        private bool _dressed;

        private void Start()
        {
            DressIfNeeded();
        }

        public void DressIfNeeded()
        {
            if (_dressed) return;
            if (GameObject.Find(RootName) != null)
            {
                _dressed = true;
                return;
            }

            Transform[] buildings = FindBuildings();
            if (buildings.Length == 0) return;

            var root = new GameObject(RootName);
            for (int i = 0; i < buildings.Length; i++)
                CreateMarquee(root.transform, buildings[i], i);

            _dressed = true;
            Debug.Log($"[Gabagool] NeonSignDresser added {buildings.Length} marquees.");
        }

        private static Transform[] FindBuildings()
        {
            var found = new System.Collections.Generic.List<Transform>();
            Transform[] all = FindObjectsByType<Transform>(FindObjectsSortMode.None);
            for (int i = 0; i < all.Length; i++)
            {
                Transform t = all[i];
                if (t == null) continue;
                if (!t.name.StartsWith("Building_")) continue;
                if (t.name.Contains("InteriorLight")) continue;
                if (t.parent != null && t.parent.name.StartsWith("Building_")) continue;
                found.Add(t);
            }
            return found.ToArray();
        }

        private static void CreateMarquee(Transform parent, Transform building, int index)
        {
            Bounds bounds = GetBounds(building);
            Vector3 streetDir = bounds.center.z >= 0f ? Vector3.back : Vector3.forward;
            Vector3 faceCenter = bounds.center + Vector3.Scale(streetDir, bounds.extents) + streetDir * 0.08f;
            faceCenter.y = bounds.min.y + Mathf.Min(bounds.size.y - 0.8f, 5.4f);

            var signRoot = new GameObject(building.name + "_Neon");
            signRoot.transform.SetParent(parent, true);
            signRoot.transform.position = faceCenter;
            signRoot.transform.rotation = Quaternion.LookRotation(-streetDir, Vector3.up);

            Color color = Palette[index % Palette.Length];
            NeonPattern pattern = (NeonPattern)(index % 3);

            int bulbs = pattern == NeonPattern.Chase ? 7 : 1;
            var renderers = new Renderer[bulbs];
            float width = Mathf.Clamp(bounds.size.x * 0.55f, 3.2f, 7.5f);

            if (bulbs == 1)
            {
                renderers[0] = CreatePanel(signRoot.transform, Vector3.zero, new Vector3(width, 0.7f, 0.12f));
            }
            else
            {
                for (int i = 0; i < bulbs; i++)
                {
                    float x = Mathf.Lerp(-width * 0.5f, width * 0.5f, bulbs == 1 ? 0.5f : i / (float)(bulbs - 1));
                    renderers[i] = CreatePanel(signRoot.transform, new Vector3(x, 0f, 0f), new Vector3(0.38f, 0.38f, 0.12f));
                }
            }

            var neon = signRoot.AddComponent<NeonSign>();
            neon.Configure(color, pattern, renderers);
            neon.chaseLength = 2;
        }

        private static Renderer CreatePanel(Transform parent, Vector3 localPos, Vector3 scale)
        {
            var panel = GameObject.CreatePrimitive(PrimitiveType.Cube);
            panel.name = "NeonPanel";
            panel.transform.SetParent(parent, false);
            panel.transform.localPosition = localPos;
            panel.transform.localRotation = Quaternion.identity;
            panel.transform.localScale = scale;
            var col = panel.GetComponent<Collider>();
            if (col != null) Destroy(col);
            return panel.GetComponent<Renderer>();
        }

        private static Bounds GetBounds(Transform building)
        {
            var renderers = building.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0)
                return new Bounds(building.position, Vector3.one * 8f);

            Bounds b = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                b.Encapsulate(renderers[i].bounds);
            return b;
        }
    }
}
