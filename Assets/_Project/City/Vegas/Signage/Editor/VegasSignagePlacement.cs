#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City.Vegas.Signage.Editor
{
    public static class VegasSignagePlacement
    {
        const string ManifestPath = "Assets/_Project/City/Data/vegas/signage/vegas_signage_manifest.json";
        const string ScenePath = "Assets/_Project/City/Vegas/Signage/Scenes/Vegas_Signage.unity";

        [MenuItem("Tools/Gabagool/Vegas/Place Signage In Open Scene")]
        public static void PlaceInOpenScene()
        {
            int n = Place(SceneManager.GetActiveScene());
            EditorUtility.DisplayDialog("Vegas Signage", "Placed " + n + " signs.", "OK");
        }

        [MenuItem("Tools/Gabagool/Vegas/Build Signage Scene")]
        public static void BuildScene()
        {
            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            int n = Place(scene);
            EditorSceneManager.SaveScene(scene, ScenePath);
            Debug.Log("[VegasSignage] wrote " + ScenePath + " with " + n + " signs");
        }

        static int Place(Scene scene)
        {
            if (!File.Exists(ManifestPath))
            {
                Debug.LogError("[VegasSignage] missing " + ManifestPath);
                return 0;
            }

            VegasSignageGeoref.Frame frame = VegasSignageGeoref.Resolve();
            string json = File.ReadAllText(ManifestPath);
            Manifest manifest = JsonUtility.FromJson<Manifest>(json);
            if (manifest == null || manifest.signs == null)
                return 0;

            GameObject root = new GameObject("VegasSignage");
            SceneManager.MoveGameObjectToScene(root, scene);
            int placed = 0;
            foreach (SignRec rec in manifest.signs)
            {
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(rec.prefab);
                if (prefab == null)
                    continue;
                Vector3 pos = VegasSignageGeoref.LatLonToWorld(rec.lat, rec.lon, frame, rec.world.y);
                GameObject go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
                go.transform.SetParent(root.transform, true);
                go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, rec.heading_deg, 0f));
                go.name = rec.id;
                VegasSignSlot slot = go.GetComponent<VegasSignSlot>();
                if (slot != null)
                {
                    slot.slotId = rec.slotId;
                    slot.businessId = rec.businessId;
                    slot.defaultLabel = string.IsNullOrEmpty(rec.defaultLabel) ? rec.name : rec.defaultLabel;
                    slot.ownerName = rec.ownerName ?? "";
                    slot.category = rec.category;
                    slot.ownable = rec.ownable;
                }
                placed++;
            }
            return placed;
        }

        [System.Serializable]
        class WorldPos { public float x; public float y; public float z; }

        [System.Serializable]
        class SignRec
        {
            public string id;
            public string name;
            public string prefab;
            public double lat;
            public double lon;
            public float heading_deg;
            public WorldPos world;
            public bool ownable;
            public string slotId;
            public string businessId;
            public string defaultLabel;
            public string ownerName;
            public string category;
        }

        [System.Serializable]
        class Manifest { public SignRec[] signs; }
    }
}

#endif
