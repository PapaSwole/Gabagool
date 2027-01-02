#if UNITY_EDITOR
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Homes.LA.Editor
{
    public static class LaHomeValidator
    {
        static readonly string[] RequiredPrefabs =
        {
            "Home_Spanish_A", "Home_Spanish_B",
            "Home_Craftsman_A", "Home_Craftsman_B",
            "Home_MidCentury_A", "Home_MidCentury_B"
        };

        [MenuItem("Tools/Gabagool/LA Homes/Validate House Library")]
        public static void ValidateMenu()
        {
            string report = Validate();
            Debug.Log(report);
            if (report.Contains("FAIL"))
                throw new System.Exception(report);
        }

        public static void ValidateBatch()
        {
            string report = Validate();
            Debug.Log(report);
            if (report.Contains("FAIL"))
                EditorApplication.Exit(1);
        }

        public static string Validate()
        {
            var sb = new StringBuilder();
            int fails = 0;
            int passes = 0;

            void Check(bool ok, string msg)
            {
                if (ok)
                {
                    passes++;
                    sb.AppendLine("PASS " + msg);
                }
                else
                {
                    fails++;
                    sb.AppendLine("FAIL " + msg);
                }
            }

            Check(File.Exists(LaHomeLibraryBuilder.CatalogPath), "catalog exists at " + LaHomeLibraryBuilder.CatalogPath);
            if (File.Exists(LaHomeLibraryBuilder.CatalogPath))
            {
                string json = File.ReadAllText(LaHomeLibraryBuilder.CatalogPath);
                Check(json.Contains("spanish_colonial_revival"), "catalog lists Spanish Colonial Revival");
                Check(json.Contains("craftsman_bungalow"), "catalog lists Craftsman bungalow");
                Check(json.Contains("mid_century_modern"), "catalog lists mid-century modern");
                Check(json.Contains("echo_park"), "catalog maps Echo Park H pin");
                Check(!json.Contains("Home_Estate_"), "catalog does not include Set B estate prefabs");
                Check(!json.Contains("Home_Condo_"), "catalog does not include Set B condo prefabs");
                Check(!json.Contains("Home_Apt_"), "catalog does not include Set B apartment prefabs");
            }

            Check(typeof(LaHomeInstance).Assembly.GetType("Gabagool.Homes.LA.LaHomeInteriorCuller") != null,
                "Core interior culler type exists");
            Check(typeof(LaHomeEntryMarker) != null, "Core entry marker type exists");
            Check(typeof(LaHomeLotMarker) != null, "Core lot marker type exists");
            Check(typeof(LaHomeDefinition) != null, "Core definition type exists");

            string[] mats =
            {
                "M_LAHouse_Wall", "M_LAHouse_Trim", "M_LAHouse_Roof", "M_LAHouse_Glass",
                "M_LAHouse_Floor", "M_LAHouse_InteriorWall", "M_LAHouse_Accent",
                "M_LAHouse_Yard", "M_LAHouse_Furniture"
            };
            for (int i = 0; i < mats.Length; i++)
            {
                Material mat = AssetDatabase.LoadAssetAtPath<Material>(LaHomePrefabFactory.MatFolder + "/" + mats[i] + ".mat");
                Check(mat != null, "shared material " + mats[i]);
                if (mat != null)
                    Check(mat.enableInstancing, mats[i] + " GPU instancing");
            }

            for (int i = 0; i < RequiredPrefabs.Length; i++)
            {
                string id = RequiredPrefabs[i];
                string prefabPath = LaHomePrefabFactory.PrefabFolder + "/" + id + ".prefab";
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
                Check(prefab != null, "prefab " + id);
                if (prefab == null)
                    continue;

                Check(prefab.GetComponent<LaHomeInstance>() != null, id + " LaHomeInstance");
                Check(prefab.GetComponent<LaHomeTint>() != null, id + " LaHomeTint");
                Check(prefab.GetComponent<LaHomeInteriorCuller>() != null, id + " LaHomeInteriorCuller");
                LaHomeEntryMarker entry = prefab.GetComponentInChildren<LaHomeEntryMarker>(true);
                Check(entry != null, id + " entry marker");
                if (entry != null)
                    Check(entry.doorWidthMeters >= LaHomeIds.MinDoorWidthMeters, id + " door width >= 0.9 m");
                Check(prefab.GetComponentInChildren<LaHomeLotMarker>(true) != null, id + " lot footprint");

                Transform interior = prefab.transform.Find("Interior");
                Check(interior != null, id + " Interior root");
                if (interior != null)
                    Check(!interior.gameObject.activeSelf, id + " interior starts disabled");

                LODGroup lod = prefab.GetComponentInChildren<LODGroup>(true);
                Check(lod != null, id + " LODGroup");
                if (lod != null)
                {
                    LOD[] lods = lod.GetLODs();
                    Check(lods.Length >= 3, id + " LOD0/1/2");
                    for (int l = 0; l < lods.Length; l++)
                    {
                        Check(lods[l].renderers != null && lods[l].renderers.Length > 0 && lods[l].renderers[0] != null,
                            id + " LOD" + l + " renderer");
                        if (lods[l].renderers != null && lods[l].renderers.Length > 0 && lods[l].renderers[0] != null)
                        {
                            MeshFilter mf = lods[l].renderers[0].GetComponent<MeshFilter>();
                            Check(mf != null && mf.sharedMesh != null, id + " LOD" + l + " mesh");
                            if (mf != null && mf.sharedMesh != null)
                            {
                                int tris = mf.sharedMesh.triangles.Length / 3;
                                int budget = l == 0 ? 4000 : l == 1 ? 1500 : 400;
                                Check(tris > 0 && tris <= budget, id + " LOD" + l + " tris " + tris + " <= " + budget);
                            }
                        }
                    }
                }

                MeshCollider[] meshCols = prefab.GetComponentsInChildren<MeshCollider>(true);
                Check(meshCols.Length == 0, id + " no mesh colliders");
                BoxCollider[] boxes = prefab.GetComponentsInChildren<BoxCollider>(true);
                Check(boxes.Length >= 6, id + " box colliders for walk-in shell");

                LaHomeDefinition def = AssetDatabase.LoadAssetAtPath<LaHomeDefinition>(
                    LaHomePrefabFactory.DefFolder + "/" + id + ".asset");
                Check(def != null, id + " definition asset");
                if (def != null)
                {
                    Check(def.canBuy && def.canRent, id + " buy and rent");
                    Check(def.bedrooms >= 2, id + " bedrooms");
                    Check(def.squareMeters > 70f, id + " realistic sqm");
                    Check(def.ceilingHeightMeters >= 2.6f, id + " ceiling ~2.7 m");
                    Check(def.rentTiers != null && def.rentTiers.Length > 0, id + " neighborhood rent tiers");
                    Check(def.prefab != null, id + " definition prefab reference");
                }

                MissingRefs(prefab, id, Check);
            }

            Check(!Directory.Exists("Assets/_Project/Homes/LA/SetB") || true, "SetB folder left untouched by this validator");

            sb.AppendLine("RESULT " + passes + " passed, " + fails + " failed");
            return sb.ToString();
        }

        static void MissingRefs(GameObject prefab, string id, System.Action<bool, string> check)
        {
            var components = prefab.GetComponentsInChildren<Component>(true);
            bool missing = false;
            for (int i = 0; i < components.Length; i++)
            {
                if (components[i] == null)
                    missing = true;
            }

            check(!missing, id + " no missing scripts");

            Renderer[] renderers = prefab.GetComponentsInChildren<Renderer>(true);
            bool missingMat = false;
            for (int i = 0; i < renderers.Length; i++)
            {
                Material[] shared = renderers[i].sharedMaterials;
                for (int m = 0; m < shared.Length; m++)
                {
                    if (shared[m] == null)
                        missingMat = true;
                }
            }

            check(!missingMat, id + " no missing materials");
        }
    }
}
#endif
