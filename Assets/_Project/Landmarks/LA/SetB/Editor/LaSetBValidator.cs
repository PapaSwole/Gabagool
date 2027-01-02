using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    public static class LaSetBValidator
    {
        public static void ValidateBatch()
        {
            string report = Validate();
            Debug.Log(report);
            if (report.IndexOf("FAIL:", System.StringComparison.Ordinal) >= 0)
            {
                if (Application.isBatchMode)
                {
                    EditorApplication.Exit(1);
                }

                throw new System.InvalidOperationException(report);
            }

            if (Application.isBatchMode)
            {
                EditorApplication.Exit(0);
            }
        }

        public static string Validate()
        {
            var sb = new StringBuilder();
            int fails = 0;
            sb.AppendLine("LA Landmarks Set B validation");

            if (!File.Exists(LaSetBBuilder.ManifestPath))
            {
                Fail(sb, ref fails, "Manifest missing: " + LaSetBBuilder.ManifestPath);
            }
            else
            {
                string json = File.ReadAllText(LaSetBBuilder.ManifestPath);
                Require(sb, ref fails, json.Contains("\"id\": \"santa_monica_pier\""), "manifest pier");
                Require(sb, ref fails, json.Contains("\"id\": \"lax_theme_building\""), "manifest theme");
                Require(sb, ref fails, json.Contains("\"id\": \"dodger_stadium\""), "manifest dodger");
                Require(sb, ref fails, json.Contains("\"id\": \"los_angeles_memorial_coliseum\""), "manifest coliseum");
                Require(sb, ref fails, json.Contains("\"heading\""), "manifest heading alias");
                Require(sb, ref fails, json.Contains("\"id\": \"venice_boardwalk\""), "manifest venice");
                Require(sb, ref fails, json.Contains("\"id\": \"rodeo_drive\""), "manifest rodeo");
                Require(sb, ref fails, json.Contains("clear_footprint_xz"), "manifest footprints");
                Require(sb, ref fails, json.Contains("heading_deg"), "manifest heading");
            }

            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_SantaMonicaPier.prefab", 1);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_LAXThemeBuilding.prefab", 1);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_DodgerStadium.prefab", 1);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_MemorialColiseum.prefab", 1);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_VeniceBoardwalk.prefab", 8);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/LM_RodeoDrive.prefab", 24);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Rodeo_Storefront_A.prefab", 1);
            fails += ValidatePrefab(sb, "Assets/_Project/Landmarks/LA/SetB/Prefabs/Kit/Kit_Palm_King.prefab", 0);

            Vector3 downtown = LaSetBGeoreference.LatLonToWorld(34.0483, -118.2517);
            Require(sb, ref fails, downtown.sqrMagnitude < 0.01f, "anchor maps to origin");

            Vector3 pier = LaSetBGeoreference.LatLonToWorld(34.009134, -118.497351);
            Require(sb, ref fails, pier.x < -15000f && pier.z < -3000f, "pier sits west-southwest of downtown");

            if (fails == 0)
            {
                sb.AppendLine("PASS");
            }
            else
            {
                sb.AppendLine("FAIL: " + fails + " check(s) failed");
            }

            return sb.ToString();
        }

        static int ValidatePrefab(StringBuilder sb, string path, int minSlots)
        {
            int fails = 0;
            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null)
            {
                Fail(sb, ref fails, "Missing prefab " + path);
                return fails;
            }

            var missing = new StringBuilder();
            Transform[] transforms = prefab.GetComponentsInChildren<Transform>(true);
            foreach (Transform t in transforms)
            {
                Component[] comps = t.GetComponents<Component>();
                foreach (Component c in comps)
                {
                    if (c == null)
                    {
                        missing.Append(t.name).Append(' ');
                    }
                }
            }

            if (missing.Length > 0)
            {
                Fail(sb, ref fails, path + " missing scripts: " + missing);
            }

            LODGroup lod = prefab.GetComponent<LODGroup>();
            if (path.Contains("/Prefabs/LM_") || path.Contains("/Kit/"))
            {
                if (lod == null)
                {
                    Fail(sb, ref fails, path + " missing LODGroup");
                }
                else
                {
                    LOD[] lods = lod.GetLODs();
                    if (lods.Length < 3)
                    {
                        Fail(sb, ref fails, path + " needs LOD0/1/2");
                    }
                    else
                    {
                        for (int i = 0; i < 3; i++)
                        {
                            int tris = CountTris(lods[i].renderers);
                            sb.AppendLine(path + " LOD" + i + " tris=" + tris);
                            if (tris <= 0)
                            {
                                Fail(sb, ref fails, path + " LOD" + i + " has no triangles");
                            }
                        }

                        if (CountTris(lods[1].renderers) > CountTris(lods[0].renderers))
                        {
                            Fail(sb, ref fails, path + " LOD1 exceeds LOD0");
                        }
                    }
                }
            }

            MeshCollider[] meshCols = prefab.GetComponentsInChildren<MeshCollider>(true);
            foreach (MeshCollider mc in meshCols)
            {
                if (!mc.convex)
                {
                    Fail(sb, ref fails, path + " has a non-convex MeshCollider");
                }
            }

            if (prefab.GetComponent<Collider>() == null && prefab.GetComponentInChildren<Collider>() == null)
            {
                Fail(sb, ref fails, path + " has no collider");
            }

            LaBusinessSlotMarker[] slots = prefab.GetComponentsInChildren<LaBusinessSlotMarker>(true);
            if (slots.Length < minSlots)
            {
                Fail(sb, ref fails, path + " expected at least " + minSlots + " business slots, found " + slots.Length);
            }

            foreach (LaBusinessSlotMarker slot in slots)
            {
                if (!slot.leasable || !slot.purchasable)
                {
                    Fail(sb, ref fails, path + " slot " + slot.slotId + " is not leasable/purchasable");
                }

                if (slot.doorway == null || slot.registerPoint == null)
                {
                    Fail(sb, ref fails, path + " slot " + slot.slotId + " missing doorway/register");
                }
            }

            if (path.Contains("/Prefabs/LM_"))
            {
                if (prefab.GetComponent<LaLandmarkIdentity>() == null)
                {
                    Fail(sb, ref fails, path + " missing LaLandmarkIdentity");
                }

                LaClearFootprint footprint = prefab.GetComponent<LaClearFootprint>();
                if (footprint == null || footprint.localPolygonXZ == null || footprint.localPolygonXZ.Length < 3)
                {
                    Fail(sb, ref fails, path + " missing clear footprint polygon");
                }
            }

            Material atlas = AssetDatabase.LoadAssetAtPath<Material>(LaSetBAssets.AtlasMatPath);
            if (atlas == null || !atlas.enableInstancing)
            {
                Fail(sb, ref fails, "Atlas material missing or instancing off");
            }

            return fails;
        }

        static int CountTris(Renderer[] renderers)
        {
            int tris = 0;
            if (renderers == null)
            {
                return 0;
            }

            foreach (Renderer renderer in renderers)
            {
                if (renderer == null)
                {
                    continue;
                }

                MeshFilter filter = renderer.GetComponent<MeshFilter>();
                if (filter != null && filter.sharedMesh != null)
                {
                    tris += filter.sharedMesh.triangles.Length / 3;
                }
            }

            return tris;
        }

        static void Require(StringBuilder sb, ref int fails, bool ok, string label)
        {
            if (!ok)
            {
                Fail(sb, ref fails, label);
            }
        }

        static void Fail(StringBuilder sb, ref int fails, string message)
        {
            fails++;
            sb.AppendLine("FAIL: " + message);
        }
    }
}
