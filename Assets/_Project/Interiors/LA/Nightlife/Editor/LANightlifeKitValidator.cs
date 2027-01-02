using Gabagool.Interiors.LA;
using Gabagool.Interiors.LA.Nightlife;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Nightlife.Editor
{
    /// <summary>
    /// Nightlife-only checks that sit beside Core's LAInteriorValidator.
    /// Menu: Tools > Gabagool > LA Interiors > Validate Nightlife Kits
    /// </summary>
    public static class LANightlifeKitValidator
    {
        private const string PrefabFolder = "Assets/_Project/Interiors/LA/Nightlife/Prefabs";

        [MenuItem("Tools/Gabagool/LA Interiors/Validate Nightlife Kits")]
        public static void ValidateMenu()
        {
            int errors = ValidateAll();
            if (errors == 0)
                Debug.Log("[LA Nightlife] All nightlife kits passed.");
            else
                Debug.LogError("[LA Nightlife] Validation failed with " + errors + " error(s).");
        }

        public static int ValidateAll()
        {
            int errors = 0;
            string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { PrefabFolder });
            if (guids.Length < 15)
            {
                Debug.LogError("[LA Nightlife] Expected 15 prefabs, found " + guids.Length);
                errors++;
            }
            foreach (string guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                errors += ValidatePrefab(path);
            }
            return errors;
        }

        private static int ValidatePrefab(string path)
        {
            int errors = 0;
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null)
            {
                Debug.LogError("[LA Nightlife] Missing prefab " + path);
                return 1;
            }

            Transform main = prefab.transform.Find("DoorSocket");
            if (main == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " missing DoorSocket");
                errors++;
            }
            else
            {
                var socket = main.GetComponent<LAInteriorDoorSocket>();
                if (socket == null || socket.openingSize != new Vector2(2.4f, 2.8f) || !socket.isMainEntrance)
                {
                    Debug.LogError("[LA Nightlife] " + path + " DoorSocket opening/main flag invalid");
                    errors++;
                }
                if (main.localPosition.sqrMagnitude > 0.0001f)
                {
                    Debug.LogError("[LA Nightlife] " + path + " DoorSocket is not at the doorway floor center");
                    errors++;
                }
            }

            if (prefab.transform.Find("DoorSocket_Back") == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " missing DoorSocket_Back");
                errors++;
            }

            if (prefab.transform.Find("Look_0") == null || prefab.transform.Find("Look_1") == null || prefab.transform.Find("Look_2") == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " missing three seeded looks");
                errors++;
            }

            if (prefab.transform.Find("WindowCard") == null || prefab.transform.Find("StreetMarquee") == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " missing street marquee or window card");
                errors++;
            }

            if (prefab.GetComponent<LANightlifeLookRandomizer>() == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " missing LANightlifeLookRandomizer");
                errors++;
            }

            if (prefab.GetComponent<LAInteriorOwnershipHook>() == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " missing LAInteriorOwnershipHook");
                errors++;
            }

            var clear = new Bounds(new Vector3(0f, 1.4f, 0.75f), new Vector3(2.4f, 2.8f, 1.5f));
            foreach (var col in prefab.GetComponentsInChildren<Collider>(true))
            {
                if (col.gameObject.name == "Floor")
                    continue;
                if (col.bounds.Intersects(clear) && col.bounds.max.y > 0.12f)
                {
                    Debug.LogError("[LA Nightlife] " + path + " collider " + col.gameObject.name + " enters the main clear zone");
                    errors++;
                }
            }

            int realtime = 0;
            foreach (var light in prefab.GetComponentsInChildren<Light>(true))
            {
                if (light.lightmapBakeType == LightmapBakeType.Realtime)
                    realtime++;
            }
            if (realtime > 4)
            {
                Debug.LogError("[LA Nightlife] " + path + " has " + realtime + " realtime lights (cap 4)");
                errors++;
            }

            if (prefab.GetComponentInChildren<LODGroup>(true) == null)
            {
                Debug.LogError("[LA Nightlife] " + path + " has no LOD groups");
                errors++;
            }

            return errors;
        }
    }
}
