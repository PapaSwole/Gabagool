#if UNITY_EDITOR
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    public static class LaSetAValidator
    {
        [MenuItem("Tools/Gabagool/Landmarks/LA/Set A/Validate")]
        public static void ValidateFromMenu()
        {
            string report = Validate();
            Debug.Log(report);
            EditorUtility.DisplayDialog("LA Landmarks Set A", report.Contains("FAIL") ? "Validation failed. See Console." : "Validation passed.", "OK");
        }

        public static void ValidateBatch()
        {
            string report = Validate();
            Debug.Log(report);
            if (report.IndexOf("FAIL", System.StringComparison.Ordinal) >= 0)
                EditorApplication.Exit(1);
        }

        public static string Validate()
        {
            var sb = new StringBuilder();
            int fails = 0;
            sb.AppendLine("[LA SetA] Validate");

            if (!File.Exists(LaSetAManifestIO.ManifestPath))
                return Fail(sb, "Missing manifest " + LaSetAManifestIO.ManifestPath);

            LaSetAManifest manifest;
            try { manifest = LaSetAManifestIO.Load(); }
            catch (System.Exception ex) { return Fail(sb, ex.Message); }

            if (manifest.landmarks == null || manifest.landmarks.Length != 6)
            {
                fails++;
                sb.AppendLine("FAIL expected 6 landmarks");
            }

            fails += CheckGeoref(sb);

            string[] required =
            {
                "hollywood_sign", "griffith_observatory", "capitol_records",
                "walt_disney_concert_hall", "us_bank_tower", "crypto_com_arena"
            };

            foreach (string id in required)
            {
                LaSetALandmarkRecord rec = Find(manifest, id);
                if (rec == null)
                {
                    fails++;
                    sb.AppendLine("FAIL missing landmark " + id);
                    continue;
                }

                fails += CheckRecord(sb, rec);
            }

            fails += ScanForbiddenApis(sb);

            sb.AppendLine(fails == 0 ? "PASS" : "FAIL count=" + fails);
            return sb.ToString();
        }

        static int CheckGeoref(StringBuilder sb)
        {
            int fails = 0;
            var frame = new LaSetAGeoref.Frame
            {
                AnchorLat = LaSetAGeoref.FallbackAnchorLat,
                AnchorLon = LaSetAGeoref.FallbackAnchorLon,
                Source = "test"
            };
            Vector3 origin = LaSetAGeoref.LatLonToWorld(frame.AnchorLat, frame.AnchorLon, frame);
            if (origin.sqrMagnitude > 0.01f)
            {
                fails++;
                sb.AppendLine("FAIL anchor does not map to origin");
            }

            Vector3 east = LaSetAGeoref.LatLonToWorld(frame.AnchorLat, frame.AnchorLon + 0.001, frame);
            Vector3 north = LaSetAGeoref.LatLonToWorld(frame.AnchorLat + 0.001, frame.AnchorLon, frame);
            if (east.x <= 0f || Mathf.Abs(east.z) > 0.05f)
            {
                fails++;
                sb.AppendLine("FAIL +lon is not +X east");
            }
            if (north.z <= 0f || Mathf.Abs(north.x) > 0.05f)
            {
                fails++;
                sb.AppendLine("FAIL +lat is not +Z north");
            }
            if (Mathf.Abs(north.z - 111.32f) > 1.5f)
            {
                fails++;
                sb.AppendLine("FAIL 0.001 deg lat is not ~111 m");
            }

            sb.AppendLine("georef east_m=" + east.x.ToString("F2") + " north_m=" + north.z.ToString("F2"));
            return fails;
        }

        static int CheckRecord(StringBuilder sb, LaSetALandmarkRecord rec)
        {
            int fails = 0;
            if (string.IsNullOrEmpty(rec.prefab) || !File.Exists(rec.prefab))
            {
                fails++;
                sb.AppendLine("FAIL missing prefab for " + rec.id);
                return fails;
            }

            GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(rec.prefab);
            if (prefab == null)
            {
                fails++;
                sb.AppendLine("FAIL could not load " + rec.prefab);
                return fails;
            }

            if (prefab.GetComponent<LaLandmarkMarker>() == null)
            {
                fails++;
                sb.AppendLine("FAIL missing LaLandmarkMarker on " + rec.id);
            }

            LODGroup lod = prefab.GetComponentInChildren<LODGroup>();
            if (lod == null)
            {
                fails++;
                sb.AppendLine("FAIL missing LODGroup on " + rec.id);
            }
            else
            {
                LOD[] lods = lod.GetLODs();
                if (lods.Length < 3)
                {
                    fails++;
                    sb.AppendLine("FAIL " + rec.id + " needs LOD0/1/2");
                }
            }

            MeshFilter[] filters = prefab.GetComponentsInChildren<MeshFilter>(true);
            int meshCount = 0;
            foreach (MeshFilter filter in filters)
            {
                if (filter.sharedMesh == null)
                {
                    fails++;
                    sb.AppendLine("FAIL missing mesh on " + rec.id + "/" + filter.name);
                }
                else
                {
                    meshCount++;
                    int tris = filter.sharedMesh.triangles.Length / 3;
                    sb.AppendLine(rec.id + " " + filter.name + " tris=" + tris);
                    if (filter.name == "LOD0" && tris > 12000)
                    {
                        fails++;
                        sb.AppendLine("FAIL " + rec.id + " LOD0 tri budget exceeded");
                    }
                }
            }
            if (meshCount < 3)
            {
                fails++;
                sb.AppendLine("FAIL " + rec.id + " expected 3 LOD meshes");
            }

            Renderer[] renderers = prefab.GetComponentsInChildren<Renderer>(true);
            foreach (Renderer renderer in renderers)
            {
                foreach (Material mat in renderer.sharedMaterials)
                {
                    if (mat == null)
                    {
                        fails++;
                        sb.AppendLine("FAIL missing material on " + rec.id + "/" + renderer.name);
                    }
                    else if (!mat.enableInstancing)
                    {
                        fails++;
                        sb.AppendLine("FAIL material instancing off: " + mat.name);
                    }
                }
            }

            MeshCollider[] meshCols = prefab.GetComponentsInChildren<MeshCollider>(true);
            if (meshCols.Length > 0)
            {
                fails++;
                sb.AppendLine("FAIL " + rec.id + " uses MeshCollider");
            }
            if (prefab.GetComponentsInChildren<BoxCollider>(true).Length == 0)
            {
                fails++;
                sb.AppendLine("FAIL " + rec.id + " has no BoxCollider");
            }

            if (rec.clear_footprint_xz == null || rec.clear_footprint_xz.Length < 3)
            {
                fails++;
                sb.AppendLine("FAIL " + rec.id + " missing clear footprint polygon");
            }

            if (rec.height_m <= 1f || rec.lat < 33.9 || rec.lat > 34.2 || rec.lon > -118.1 || rec.lon < -118.5)
            {
                fails++;
                sb.AppendLine("FAIL " + rec.id + " has implausible geo/height");
            }

            return fails;
        }

        static int ScanForbiddenApis(StringBuilder sb)
        {
            int fails = 0;
            string[] files = Directory.GetFiles(LaSetABuilder.Root, "*.cs", SearchOption.AllDirectories);
            foreach (string file in files)
            {
                string text = File.ReadAllText(file);
                if (text.Contains("GetInstance" + "ID("))
                {
                    fails++;
                    sb.AppendLine("FAIL GetInstanceID in " + file);
                }
                if (text.Contains("KeyCode." + "F7") || text.Contains("KeyCode." + "F9"))
                {
                    fails++;
                    sb.AppendLine("FAIL F7/F9 bind in " + file);
                }
            }
            return fails;
        }

        static LaSetALandmarkRecord Find(LaSetAManifest manifest, string id)
        {
            if (manifest.landmarks == null) return null;
            foreach (LaSetALandmarkRecord rec in manifest.landmarks)
            {
                if (rec.id == id) return rec;
            }
            return null;
        }

        static string Fail(StringBuilder sb, string message)
        {
            sb.AppendLine("FAIL " + message);
            return sb.ToString();
        }
    }
}
#endif
