using UnityEditor;
using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA.Ambience.Editor
{
    public static class LAInteriorAmbienceValidator
    {
        [MenuItem("Tools/Gabagool/LA Interiors/Validate Ambience")]
        public static void ValidateMenu()
        {
            int errors = ValidateAll();
            if (errors == 0)
                Debug.Log("[LA Ambience] Validation passed.");
            else
                Debug.LogError("[LA Ambience] Validation failed with " + errors + " error(s).");
        }

        public static int ValidateAll()
        {
            int errors = 0;
            errors += ValidateConfigs();
            errors += ValidatePrefabs();
            errors += ValidateFixture();
            return errors;
        }

        private static int ValidateConfigs()
        {
            int errors = 0;
            for (int i = 0; i < LAInteriorCoreBridge.CategoryNames.Length; i++)
            {
                string category = LAInteriorCoreBridge.CategoryNames[i];
                string resourcePath = LAInteriorAmbienceBuilder.ResourceFolder + "/" + category + ".asset";
                LAInteriorAmbienceConfig config = AssetDatabase.LoadAssetAtPath<LAInteriorAmbienceConfig>(resourcePath);
                if (config == null)
                {
                    Debug.LogError("[LA Ambience] Missing config " + resourcePath);
                    errors++;
                    continue;
                }

                if (config.slotsS == null || config.slotsS.Length == 0 ||
                    config.slotsM == null || config.slotsM.Length == 0 ||
                    config.slotsL == null || config.slotsL.Length == 0)
                {
                    Debug.LogError("[LA Ambience] Config " + category + " is missing S/M/L slots.");
                    errors++;
                }
            }

            return errors;
        }

        private static int ValidatePrefabs()
        {
            int errors = 0;
            string[] required =
            {
                LAInteriorAmbienceBuilder.PrefabFolder + "/LAInterior_CeilingFan.prefab",
                LAInteriorAmbienceBuilder.PrefabFolder + "/LAInterior_NeonFlicker.prefab",
                LAInteriorAmbienceBuilder.PrefabFolder + "/LAInterior_Register.prefab",
                LAInteriorAmbienceBuilder.PrefabFolder + "/LAInterior_StaffPoint.prefab"
            };

            for (int i = 0; i < required.Length; i++)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(required[i]);
                if (prefab == null)
                {
                    Debug.LogError("[LA Ambience] Missing prefab " + required[i]);
                    errors++;
                    continue;
                }

                if (HasMissingScripts(prefab))
                {
                    Debug.LogError("[LA Ambience] Missing script on " + required[i]);
                    errors++;
                }
            }

            return errors;
        }

        private static int ValidateFixture()
        {
            string path = LAInteriorAmbienceBuilder.FixtureFolder + "/LAInterior_AmbienceFixture_M.prefab";
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null)
            {
                Debug.LogError("[LA Ambience] Missing fixture " + path);
                return 1;
            }

            Transform socket = FindNamed(prefab.transform, "DoorSocket");
            if (socket == null)
            {
                Debug.LogError("[LA Ambience] Fixture missing DoorSocket.");
                return 1;
            }

            int errors = 0;
            LAInteriorStaffPoint[] points = prefab.GetComponentsInChildren<LAInteriorStaffPoint>(true);
            if (points.Length == 0)
            {
                Debug.LogError("[LA Ambience] Fixture has no staff points.");
                errors++;
            }

            string error;
            if (!LAInteriorStaffPlacer.ValidatePoints(prefab.transform, out error))
            {
                Debug.LogError("[LA Ambience] " + error);
                errors++;
            }

            Vector3 socketPos = socket.position;
            Vector3 inward = socket.forward;
            for (int i = 0; i < points.Length; i++)
            {
                Vector3 delta = points[i].transform.position - socketPos;
                float along = Vector3.Dot(delta, inward);
                float side = Vector3.Dot(delta, socket.right);
                if (along >= 0f && along <= LAInteriorClearance.ClearDepth &&
                    Mathf.Abs(side) <= LAInteriorClearance.ClearWidth * 0.5f)
                {
                    Debug.LogError("[LA Ambience] Fixture point " + points[i].name + " is inside the door clear zone.");
                    errors++;
                }
            }

            return errors;
        }

        private static bool HasMissingScripts(GameObject go)
        {
            Component[] components = go.GetComponentsInChildren<Component>(true);
            for (int i = 0; i < components.Length; i++)
            {
                if (components[i] == null)
                    return true;
            }
            return false;
        }

        private static Transform FindNamed(Transform root, string name)
        {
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
    }
}
