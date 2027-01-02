#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    /// <summary>
    /// Places Set A landmark prefabs from la_landmarks_setA.json using the
    /// coordinator georeference when la.json is present.
    /// </summary>
    public static class LaSetAPlacement
    {
        [MenuItem("Tools/Gabagool/Landmarks/LA/Set A/Place In Open Scene")]
        public static void PlaceInOpenScene()
        {
            int n = Place(SceneManager.GetActiveScene());
            EditorUtility.DisplayDialog("LA Landmarks Set A", "Placed " + n + " landmarks.", "OK");
        }

        public static int Place(Scene scene)
        {
            LaSetAManifest manifest = LaSetAManifestIO.Load();
            LaSetAGeoref.Frame frame = LaSetAGeoref.Resolve();
            var parent = GameObject.Find("LA_Landmarks_SetA");
            if (parent == null)
                parent = new GameObject("LA_Landmarks_SetA");

            int placed = 0;
            foreach (LaSetALandmarkRecord rec in manifest.landmarks)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(rec.prefab);
                if (prefab == null)
                {
                    Debug.LogError("[LA SetA] Missing prefab " + rec.prefab);
                    continue;
                }

                Transform existing = parent.transform.Find(prefab.name);
                GameObject instance = existing != null ? existing.gameObject : (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                instance.name = prefab.name;
                instance.transform.SetParent(parent.transform, true);
                instance.transform.SetPositionAndRotation(
                    LaSetAGeoref.LatLonToWorld(rec.lat, rec.lon, frame),
                    LaSetAGeoref.HeadingRotation(rec.heading_deg));
                placed++;
            }

            EditorSceneManager.MarkSceneDirty(scene);
            Debug.Log("[LA SetA] Placed " + placed + " landmarks using " + frame.Source);
            return placed;
        }

        public static void PlaceBatch()
        {
            Place(SceneManager.GetActiveScene());
        }
    }
}
#endif
