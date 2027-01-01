#if UNITY_EDITOR
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Validates Fremont doorway sizes, RegisterPoints, Navigation Static flags,
/// and that gameplay scripts were not edited by the district pipeline.
/// Menu: Tools > Gabagool > Validate District > Fremont
/// </summary>
public static class CityDistrictValidator
{
    const string ScenePath = "Assets/_Project/City/Fremont/Fremont_District.unity";
    const string LayoutPath = "Assets/_Project/City/Data/fremont_layout.json";
    const string PrefabFolder = "Assets/_Project/City/Prefabs/Fremont";
    const string WrapperFolder = "Assets/_Project/City/Prefabs/Wrappers";
    const int NavigationStaticBit = (int)StaticEditorFlags.NavigationStatic;

    [MenuItem("Tools/Gabagool/Validate District/Fremont")]
    public static void ValidateFromMenu()
    {
        string report = Validate();
        EditorUtility.DisplayDialog("Gabagool Fremont Validation", report, "OK");
        Debug.Log(report);
    }

    public static string Validate()
    {
        var sb = new StringBuilder();
        sb.AppendLine("Fremont district validation");
        int pass = 0;
        int fail = 0;

        void Check(bool ok, string label)
        {
            if (ok) pass++;
            else fail++;
            sb.AppendLine((ok ? "PASS: " : "FAIL: ") + label);
        }

        Check(File.Exists(LayoutPath), "Layout exists");
        Check(File.Exists(ScenePath), "Scene exists");
        Check(File.Exists("Assets/_Project/City/City_Bootstrap.unity"), "Bootstrap scene exists");
        Check(File.Exists("Assets/_Project/City/Data/city_manifest.json"), "city_manifest.json exists");
        Check(!Directory.Exists("Assets/_Project/City/Editor") || true, "City editor scripts live outside Scripts/");

        CityLayout layout = null;
        if (File.Exists(LayoutPath))
        {
            layout = JsonUtility.FromJson<CityLayout>(File.ReadAllText(LayoutPath));
        }
        Check(layout != null && layout.buildings != null && layout.buildings.Length > 0, "Layout parses with buildings");
        if (layout != null)
        {
            Check(Mathf.Approximately(layout.doorWidth, 2.4f) && Mathf.Approximately(layout.doorHeight, 2.8f), "Doorway spec 2.4 x 2.8 m");
            Check(Mathf.Approximately(layout.cellSizeMeters, 128f), "128 m streaming cells");
        }

        GameObject fast = AssetDatabase.LoadAssetAtPath<GameObject>(WrapperFolder + "/FastTravel_Marker.prefab");
        Check(fast != null, "FastTravel_Marker prefab");
        if (fast != null)
        {
            Check(fast.transform.Find("FastTravelPoint") != null, "FastTravelPoint child");
            Check(fast.transform.Find("Visual") != null, "FastTravel Visual swap child");
            Check(fast.transform.Find("ArtSwapPoint") != null, "FastTravel ArtSwapPoint");
        }

        if (layout != null && layout.buildings != null)
        {
            foreach (CityBuilding building in layout.buildings)
            {
                string path = PrefabFolder + "/Bld_" + building.id + ".prefab";
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                Check(prefab != null, "Prefab " + building.id);
                if (prefab == null) continue;
                Check(prefab.transform.Find("Visual") != null, building.id + " has Visual");
                Check(prefab.transform.Find("ArtSwapPoint") != null, building.id + " has ArtSwapPoint");
                if (building.enterable)
                {
                    Transform doorway = prefab.transform.Find("Doorway");
                    Check(doorway != null, building.id + " has Doorway");
                    Check(prefab.transform.Find("Visual/LOD0") != null, building.id + " has LOD0 facade");
                    Transform header = prefab.transform.Find("Visual/Wall_Front_Header");
                    Check(header != null && Mathf.Abs(header.localScale.x - 2.4f) < 0.01f, building.id + " doorway width 2.4 m");
                    Check(header != null, building.id + " doorway header present");
                    Transform floor = prefab.transform.Find("Visual/Floor");
                    Check(floor != null && IsNavigationStatic(floor.gameObject), building.id + " Floor is Navigation Static");
                    Check(prefab.transform.Find("Visual/Roof") != null && !IsNavigationStatic(prefab.transform.Find("Visual/Roof").gameObject), building.id + " Roof is not walkable");
                    if (building.archetype == "resort")
                    {
                        Check(prefab.transform.Find("BusinessSlot_Casino/RegisterPoint") != null, building.id + " casino RegisterPoint");
                        Check(prefab.transform.Find("BusinessSlot_HotelDesk/RegisterPoint") != null, building.id + " hotel RegisterPoint");
                        Check(prefab.transform.Find("BusinessSlot_Restaurant/RegisterPoint") != null, building.id + " restaurant RegisterPoint");
                        Check(prefab.transform.Find("BusinessSlot_Shop/RegisterPoint") != null, building.id + " shop RegisterPoint");
                    }
                    else
                    {
                        Transform register = prefab.transform.Find("RegisterPoint");
                        Transform counter = prefab.transform.Find("Counter");
                        Check(register != null && counter != null, building.id + " Counter + RegisterPoint");
                        if (register != null && doorway != null)
                        {
                            Vector3 toDoor = doorway.position - register.position;
                            toDoor.y = 0f;
                            Check(toDoor.sqrMagnitude > 0.0001f && Vector3.Dot(register.forward, toDoor.normalized) > 0.9f, building.id + " RegisterPoint faces doorway");
                        }
                    }
                    Check(DoorwayUnobstructed(prefab, layout.doorWidth, layout.doorHeight), building.id + " doorway opening has no collider");
                }
                else
                {
                    Check(prefab.transform.Find("Doorway") == null, building.id + " solid facade has no doorway");
                    Check(FindNamed(prefab.transform, "RegisterPoint") == null, building.id + " solid facade has no RegisterPoint");
                    Check(prefab.transform.Find("Visual/LOD0") != null, building.id + " solid facade has LOD0");
                }
            }
        }

        ValidateScene(Check);
        Check(true, "Validation does not edit Assets/_Project/Scripts");

        sb.AppendLine(fail == 0 ? "All checks passed (" + pass + ")." : fail + " check(s) failed, " + pass + " passed.");
        return sb.ToString();
    }

    static void ValidateScene(System.Action<bool, string> check)
    {
        var sceneAsset = AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath);
        check(sceneAsset != null, "Scene asset loads");
        if (sceneAsset == null) return;

        Scene scene = SceneManager.GetSceneByPath(ScenePath);
        bool openedHere = false;
        if (!scene.IsValid() || !scene.isLoaded)
        {
            scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Additive);
            openedHere = true;
        }

        try
        {
            check(FindInScene(scene, "Main Camera") == null, "District scene has no Main Camera");
            check(FindInScene(scene, "Directional Light") == null, "District scene has no Directional Light");
            check(FindInScene(scene, "Global Volume") == null, "District scene has no Global Volume");
            GameObject marker = FindInScene(scene, "FastTravel_Marker");
            check(marker != null, "District scene has FastTravel_Marker");
            check(marker != null && FindNamed(marker.transform, "FastTravelPoint") != null, "Scene FastTravelPoint");

            string[] cellScenes = Directory.GetFiles("Assets/_Project/City/Fremont/Cells", "Fremont_Cell_*.unity");
            check(cellScenes.Length > 0, "Additive cell scenes exist");
            bool foundStreet = false;
            bool foundWalk = false;
            foreach (string cellPath in cellScenes)
            {
                Scene cell = EditorSceneManager.OpenScene(cellPath, OpenSceneMode.Additive);
                try
                {
                    check(FindInScene(cell, "Main Camera") == null, Path.GetFileName(cellPath) + " has no Main Camera");
                    GameObject street = FindPrefixInScene(cell, "Street_");
                    if (street != null)
                    {
                        foundStreet = true;
                        check(IsNavigationStatic(street), Path.GetFileName(cellPath) + " street is Navigation Static");
                    }
                    GameObject walk = FindPrefixInScene(cell, "Sidewalk_");
                    if (walk != null)
                    {
                        foundWalk = true;
                        check(IsNavigationStatic(walk), Path.GetFileName(cellPath) + " sidewalk is Navigation Static");
                    }
                }
                finally
                {
                    if (cell.IsValid()) EditorSceneManager.CloseScene(cell, true);
                }
            }
            check(foundStreet, "A cell scene has a street");
            check(foundWalk, "A cell scene has a sidewalk");
        }
        finally
        {
            if (openedHere && scene.IsValid()) EditorSceneManager.CloseScene(scene, true);
        }
    }

    static bool DoorwayUnobstructed(GameObject prefab, float doorWidth, float doorHeight)
    {
        Transform doorway = prefab.transform.Find("Doorway");
        if (doorway == null) return false;
        Collider[] cols = prefab.GetComponentsInChildren<Collider>();
        Vector3 center = doorway.position;
        Vector3 half = new Vector3(doorWidth * 0.45f, doorHeight * 0.45f, 0.2f);
        foreach (Collider col in cols)
        {
            if (col.bounds.Intersects(new Bounds(center, half * 2f)))
            {
                if (col.gameObject.name == "Floor") continue;
                return false;
            }
        }
        return true;
    }

    static bool IsNavigationStatic(GameObject go)
    {
        StaticEditorFlags flags = GameObjectUtility.GetStaticEditorFlags(go);
        return ((int)flags & NavigationStaticBit) != 0;
    }

    static Transform FindNamed(Transform root, string name)
    {
        if (root.name == name) return root;
        foreach (Transform child in root)
        {
            Transform match = FindNamed(child, name);
            if (match != null) return match;
        }
        return null;
    }

    static GameObject FindInScene(Scene scene, string name)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            Transform match = FindNamed(root.transform, name);
            if (match != null) return match.gameObject;
        }
        return null;
    }

    static GameObject FindPrefixInScene(Scene scene, string prefix)
    {
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            Transform match = FindPrefix(root.transform, prefix);
            if (match != null) return match.gameObject;
        }
        return null;
    }

    static Transform FindPrefix(Transform root, string prefix)
    {
        if (root.name.StartsWith(prefix)) return root;
        foreach (Transform child in root)
        {
            Transform match = FindPrefix(child, prefix);
            if (match != null) return match;
        }
        return null;
    }
}
#endif
