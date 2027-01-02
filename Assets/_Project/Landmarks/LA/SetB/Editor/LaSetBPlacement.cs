using System.IO;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    public static class LaSetBPlacement
    {
        [MenuItem("Tools/Gabagool/Landmarks/Place LA Set B In Open Scene")]
        public static void PlaceInOpenScene()
        {
            string json = File.ReadAllText(LaSetBBuilder.ManifestPath);
            LaSetBManifest manifest = JsonUtility.FromJson<LaSetBManifest>(Wrap(json));
            if (manifest == null || manifest.landmarks == null)
            {
                // JsonUtility cannot parse the authored manifest directly because of
                // nested objects. Fall back to identity components on the prefabs.
                PlaceFromPrefabs();
                return;
            }

            PlaceFromPrefabs();
        }

        [MenuItem("Tools/Gabagool/Landmarks/Log LA Set B World Positions")]
        public static void LogWorldPositions()
        {
            LogPrefab("Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_SantaMonicaPier.prefab");
            LogPrefab("Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_LAXThemeBuilding.prefab");
            LogPrefab("Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_DodgerStadium.prefab");
            LogPrefab("Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_MemorialColiseum.prefab");
            LogPrefab("Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_VeniceBoardwalk.prefab");
            LogPrefab("Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_RodeoDrive.prefab");
        }

        static void PlaceFromPrefabs()
        {
            string[] paths =
            {
                "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_SantaMonicaPier.prefab",
                "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_LAXThemeBuilding.prefab",
                "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_DodgerStadium.prefab",
                "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_MemorialColiseum.prefab",
                "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_VeniceBoardwalk.prefab",
                "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_RodeoDrive.prefab"
            };

            var parent = GameObject.Find("LA_Landmarks_SetB") ?? new GameObject("LA_Landmarks_SetB");
            foreach (string path in paths)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null)
                {
                    Debug.LogError("[LaSetB] Missing prefab " + path);
                    continue;
                }

                LaLandmarkIdentity id = prefab.GetComponent<LaLandmarkIdentity>();
                if (id == null)
                {
                    Debug.LogError("[LaSetB] Prefab missing LaLandmarkIdentity: " + path);
                    continue;
                }

                GameObject instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                instance.transform.SetParent(parent.transform, true);
                instance.transform.SetPositionAndRotation(
                    LaSetBGeoreference.LatLonToWorld(id.latitude, id.longitude),
                    LaSetBGeoreference.HeadingRotation(id.headingDeg));
                Undo.RegisterCreatedObjectUndo(instance, "Place LA Set B");
            }
        }

        static void LogPrefab(string path)
        {
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null)
            {
                Debug.LogError("[LaSetB] Missing " + path);
                return;
            }

            LaLandmarkIdentity id = prefab.GetComponent<LaLandmarkIdentity>();
            Vector3 world = LaSetBGeoreference.LatLonToWorld(id.latitude, id.longitude);
            Debug.Log("[LaSetB] " + id.landmarkId + " world=" + world + " heading=" + id.headingDeg);
        }

        static string Wrap(string json)
        {
            return json;
        }

        [System.Serializable]
        class LaSetBManifest
        {
            public LaSetBManifestEntry[] landmarks;
        }

        [System.Serializable]
        class LaSetBManifestEntry
        {
            public string id;
            public string prefab;
            public float lat;
            public float lon;
            public float heading_deg;
        }
    }
}
