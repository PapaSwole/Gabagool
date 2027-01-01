#if UNITY_EDITOR
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Edit-mode safety net: raycast spawn slots down onto walkable ground and nudge
/// them out of building colliders. Lives under City/Editor, not Scripts/.
/// Menu: Tools > Gabagool > City > Nudge Spawn Slots To Clear Ground
/// </summary>
public static class CitySpawnSafety
{
    const string DistrictScene = "Assets/_Project/City/Vegas/Vegas_R00/Vegas_R00_District.unity";
    const string CellFolder = "Assets/_Project/City/Vegas/Vegas_R00/Cells";
    const float Clearance = 2f;
    const float SearchRadius = 12f;

    [MenuItem("Tools/Gabagool/City/Nudge Spawn Slots To Clear Ground")]
    public static void NudgeFromMenu()
    {
        string report = NudgeSlots();
        EditorUtility.DisplayDialog("Downtown Plaza spawn safety", report, "OK");
        Debug.Log(report);
    }

    [MenuItem("Tools/Gabagool/City/Validate Spawn Slots")]
    public static void ValidateFromMenu()
    {
        string report = ValidateSlots();
        EditorUtility.DisplayDialog("Downtown Plaza spawn validation", report, "OK");
        Debug.Log(report);
    }

    public static string ValidateSlots()
    {
        var sb = new StringBuilder();
        int pass = 0, fail = 0;
        void Check(bool ok, string label)
        {
            if (ok) pass++; else fail++;
            sb.AppendLine((ok ? "PASS: " : "FAIL: ") + label);
        }

        List<Scene> opened = OpenCityScenes();
        try
        {
            Physics.SyncTransforms();
            List<Transform> slots = FindSlots();
            Check(slots.Count >= 8, "found " + slots.Count + " plaza slots");
            foreach (Transform slot in slots)
            {
                bool grounded = TryGround(slot.position, out RaycastHit ground);
                Check(grounded, slot.name + " raycast hits walkable ground");
                bool blocked = OverlapsBuilding(slot.position, Clearance);
                Check(!blocked, slot.name + " is at least 2 m from building colliders");
            }
        }
        finally
        {
            CloseOpened(opened);
        }

        sb.AppendLine(fail == 0 ? "All checks passed (" + pass + ")." : fail + " check(s) failed, " + pass + " passed.");
        return sb.ToString();
    }

    public static string NudgeSlots()
    {
        var sb = new StringBuilder();
        List<Scene> opened = OpenCityScenes();
        Scene district = default;
        try
        {
            Physics.SyncTransforms();
            foreach (Scene scene in opened)
            {
                if (scene.path == DistrictScene)
                {
                    district = scene;
                }
            }

            int moved = 0;
            foreach (Transform slot in FindSlots())
            {
                Vector3 start = slot.position;
                Vector3 next = start;
                if (TryGround(start, out RaycastHit ground))
                {
                    next.y = ground.point.y + 0.2f;
                }

                if (OverlapsBuilding(next, Clearance) || !TryGround(next, out _))
                {
                    if (FindClearGround(start, out Vector3 clear))
                    {
                        next = clear;
                    }
                }

                if ((next - start).sqrMagnitude > 0.0001f)
                {
                    Undo.RecordObject(slot, "Nudge spawn slot");
                    slot.position = next;
                    moved++;
                    sb.AppendLine(slot.name + " nudged " + start + " -> " + next);
                }
                else
                {
                    sb.AppendLine(slot.name + " already clear at " + start);
                }
            }

            if (district.IsValid())
            {
                EditorSceneManager.MarkSceneDirty(district);
                EditorSceneManager.SaveScene(district);
            }

            sb.AppendLine("Nudged " + moved + " slot(s).");
        }
        finally
        {
            CloseOpened(opened);
        }

        return sb.ToString();
    }

    static List<Scene> OpenCityScenes()
    {
        var opened = new List<Scene>();
        opened.Add(EditorSceneManager.OpenScene(DistrictScene, OpenSceneMode.Additive));
        if (Directory.Exists(CellFolder))
        {
            foreach (string cell in Directory.GetFiles(CellFolder, "Vegas_R00_Cell_*.unity"))
            {
                string asset = cell.Replace('\\', '/');
                opened.Add(EditorSceneManager.OpenScene(asset, OpenSceneMode.Additive));
            }
        }

        return opened;
    }

    static void CloseOpened(List<Scene> opened)
    {
        foreach (Scene scene in opened)
        {
            if (scene.IsValid())
            {
                EditorSceneManager.CloseScene(scene, true);
            }
        }
    }

    static List<Transform> FindSlots()
    {
        var slots = new List<Transform>();
        foreach (Transform t in Object.FindObjectsByType<Transform>(FindObjectsSortMode.None))
        {
            if (t.name.StartsWith("SpawnSlot_"))
            {
                slots.Add(t);
            }
        }

        return slots;
    }

    static bool TryGround(Vector3 pos, out RaycastHit hit)
    {
        Vector3 origin = pos + Vector3.up * 8f;
        if (Physics.Raycast(origin, Vector3.down, out hit, 20f, ~0, QueryTriggerInteraction.Ignore))
        {
            return hit.normal.y > 0.55f;
        }

        return false;
    }

    static bool OverlapsBuilding(Vector3 pos, float clearance)
    {
        Collider[] hits = Physics.OverlapSphere(pos + Vector3.up, clearance, ~0, QueryTriggerInteraction.Ignore);
        foreach (Collider hit in hits)
        {
            if (hit == null)
            {
                continue;
            }

            string n = hit.name;
            if (n.StartsWith("Street") || n.StartsWith("Sidewalk") || n.StartsWith("Plaza") || n.StartsWith("Marker") || n.StartsWith("Curb") || n.StartsWith("Lane"))
            {
                continue;
            }

            if (n.StartsWith("Bld_") || hit.GetComponentInParent<Transform>() != null && hit.transform.root.name.StartsWith("Bld_"))
            {
                return true;
            }

            if (hit.bounds.size.y > 2.5f)
            {
                return true;
            }
        }

        return false;
    }

    static bool FindClearGround(Vector3 start, out Vector3 clear)
    {
        for (float radius = 1f; radius <= SearchRadius; radius += 1f)
        {
            for (int i = 0; i < 12; i++)
            {
                float ang = i * Mathf.PI * 2f / 12f;
                Vector3 candidate = start + new Vector3(Mathf.Cos(ang) * radius, 0f, Mathf.Sin(ang) * radius);
                if (TryGround(candidate, out RaycastHit ground) && !OverlapsBuilding(candidate, Clearance))
                {
                    clear = new Vector3(candidate.x, ground.point.y + 0.2f, candidate.z);
                    return true;
                }
            }
        }

        clear = start;
        return false;
    }
}
#endif
