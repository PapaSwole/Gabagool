using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Tools &gt; Gabagool &gt; LA Interiors &gt; Validate All
    /// Checks sockets, opening size, clear zones, walk paths, and missing refs.
    /// </summary>
    public static class LAInteriorValidator
    {
        private const string InteriorsRoot = "Assets/_Project/Interiors/LA";
        private const float SizeEpsilon = 0.02f;

        [MenuItem("Tools/Gabagool/LA Interiors/Validate All")]
        public static void ValidateAllMenu()
        {
            int errors = ValidateAll();
            if (errors == 0)
                Debug.Log("[LAInteriorValidator] All LA interior kits passed.");
            else
                Debug.LogError("[LAInteriorValidator] Failed with " + errors + " error(s).");
        }

        public static void ValidateAllBatch()
        {
            int errors = ValidateAll();
            if (errors > 0)
                throw new System.Exception("LA interior validation failed: " + errors);
        }

        public static int ValidateAll()
        {
            var errors = new List<string>();
            ValidateRegistry(errors);

            string[] prefabGuids = AssetDatabase.FindAssets("t:Prefab", new[] { InteriorsRoot });
            int checkedKits = 0;
            for (int i = 0; i < prefabGuids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(prefabGuids[i]);
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if (prefab == null)
                {
                    errors.Add(path + ": prefab failed to load");
                    continue;
                }

                if (prefab.GetComponent<LAInteriorOwnershipHook>() == null &&
                    prefab.GetComponentInChildren<LAInteriorDoorSocket>(true) == null)
                    continue;

                checkedKits++;
                ValidateKitPrefab(path, prefab, errors);
            }

            if (checkedKits == 0)
                errors.Add("No LA interior kit prefabs found under " + InteriorsRoot);

            for (int i = 0; i < errors.Count; i++)
                Debug.LogError("[LAInteriorValidator] " + errors[i]);

            Debug.Log("[LAInteriorValidator] Checked " + checkedKits + " kit prefab(s), " + errors.Count + " error(s).");
            return errors.Count;
        }

        private static void ValidateRegistry(List<string> errors)
        {
            LAInteriorRegistry registry = AssetDatabase.LoadAssetAtPath<LAInteriorRegistry>(LAInteriorRegistry.AssetPath);
            if (registry == null)
            {
                errors.Add("Missing registry at " + LAInteriorRegistry.AssetPath);
                return;
            }

            if (registry.kits == null || registry.kits.Count == 0)
            {
                errors.Add("Registry has no kits.");
                return;
            }

            for (int i = 0; i < registry.kits.Count; i++)
            {
                LAInteriorKit kit = registry.kits[i];
                if (kit == null)
                {
                    errors.Add("Registry kits[" + i + "] is missing.");
                    continue;
                }

                if (kit.prefab == null)
                    errors.Add(kit.name + ": kit.prefab is missing.");
                if (kit.mapMarkers == null || kit.mapMarkers.Length == 0)
                    errors.Add(kit.name + ": mapMarkers is empty.");
            }

            AssertCategoryCoverage(registry, LAInteriorCategory.Bank, errors);
            AssertCategoryCoverage(registry, LAInteriorCategory.SyndicateBackroom, errors);
        }

        private static void AssertCategoryCoverage(LAInteriorRegistry registry, LAInteriorCategory category, List<string> errors)
        {
            foreach (LAInteriorSize size in new[] { LAInteriorSize.S, LAInteriorSize.M, LAInteriorSize.L })
            {
                int variants = 0;
                for (int i = 0; i < registry.kits.Count; i++)
                {
                    LAInteriorKit kit = registry.kits[i];
                    if (kit != null && kit.category == category && kit.size == size)
                        variants++;
                }

                if (variants < 2)
                    errors.Add(category + " size " + size + " has " + variants + " variant(s); need at least 2.");
            }
        }

        public static void ValidateKitPrefab(string path, GameObject prefab, List<string> errors)
        {
            LAInteriorOwnershipHook hook = prefab.GetComponent<LAInteriorOwnershipHook>();
            if (hook == null)
                errors.Add(path + ": root is missing LAInteriorOwnershipHook.");
            else
            {
                if (!hook.leasable)
                    errors.Add(path + ": ownership hook must be leasable.");
                if (!hook.purchasable)
                    errors.Add(path + ": ownership hook must be purchasable.");
            }

            LAInteriorDoorSocket[] sockets = prefab.GetComponentsInChildren<LAInteriorDoorSocket>(true);
            if (sockets == null || sockets.Length == 0)
            {
                errors.Add(path + ": no LAInteriorDoorSocket.");
                return;
            }

            int mainCount = 0;
            for (int i = 0; i < sockets.Length; i++)
            {
                LAInteriorDoorSocket socket = sockets[i];
                if (socket.isMainEntrance)
                {
                    mainCount++;
                    if (socket.gameObject.name != "DoorSocket")
                        errors.Add(path + ": main socket child must be named DoorSocket.");
                }

                if (Mathf.Abs(socket.openingSize.x - LAInteriorMetrics.DoorWidth) > SizeEpsilon ||
                    Mathf.Abs(socket.openingSize.y - LAInteriorMetrics.DoorHeight) > SizeEpsilon)
                {
                    errors.Add(path + ": socket " + socket.name + " openingSize is " + socket.openingSize +
                               ", expected (2.4, 2.8).");
                }

                ValidateClearZone(path, prefab.transform, socket, errors);
            }

            if (mainCount != 1)
                errors.Add(path + ": expected exactly one main entrance socket, found " + mainCount + ".");

            ValidateWalkPaths(path, prefab, sockets, errors);
            ValidateMissingRefs(path, prefab, errors);
        }

        private static void ValidateClearZone(string path, Transform root, LAInteriorDoorSocket socket, List<string> errors)
        {
            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);
            Vector3 socketPos = socket.transform.position;
            Vector3 into = socket.transform.forward;
            Vector3 right = socket.transform.right;

            for (int i = 0; i < colliders.Length; i++)
            {
                Collider col = colliders[i];
                if (col == null || !col.enabled)
                    continue;
                if (IsWalkSurface(col.gameObject.name))
                    continue;

                Bounds b = col.bounds;
                if (BoundsOverlapClearZone(b, socketPos, into, right))
                    errors.Add(path + ": collider '" + col.gameObject.name + "' enters the clear zone of " + socket.gameObject.name + ".");
            }
        }

        private static bool BoundsOverlapClearZone(Bounds bounds, Vector3 socketPos, Vector3 into, Vector3 right)
        {
            Vector3[] corners = BoundsCorners(bounds);
            float minAlong = float.PositiveInfinity;
            float maxAlong = float.NegativeInfinity;
            float minSide = float.PositiveInfinity;
            float maxSide = float.NegativeInfinity;
            float minY = float.PositiveInfinity;
            float maxY = float.NegativeInfinity;
            for (int i = 0; i < corners.Length; i++)
            {
                Vector3 d = corners[i] - socketPos;
                float along = Vector3.Dot(d, into);
                float side = Vector3.Dot(d, right);
                minAlong = Mathf.Min(minAlong, along);
                maxAlong = Mathf.Max(maxAlong, along);
                minSide = Mathf.Min(minSide, side);
                maxSide = Mathf.Max(maxSide, side);
                minY = Mathf.Min(minY, corners[i].y);
                maxY = Mathf.Max(maxY, corners[i].y);
            }

            bool alongHit = maxAlong > 0.02f && minAlong < LAInteriorMetrics.ClearZoneDepth - 0.02f;
            bool sideHit = maxSide > -LAInteriorMetrics.ClearZoneWidth * 0.5f + 0.02f &&
                           minSide < LAInteriorMetrics.ClearZoneWidth * 0.5f - 0.02f;
            bool heightHit = maxY > 0.05f && minY < LAInteriorMetrics.DoorHeight;
            return alongHit && sideHit && heightHit;
        }

        private static Vector3[] BoundsCorners(Bounds b)
        {
            Vector3 c = b.center;
            Vector3 e = b.extents;
            return new[]
            {
                c + new Vector3(-e.x, -e.y, -e.z),
                c + new Vector3(-e.x, -e.y, e.z),
                c + new Vector3(-e.x, e.y, -e.z),
                c + new Vector3(-e.x, e.y, e.z),
                c + new Vector3(e.x, -e.y, -e.z),
                c + new Vector3(e.x, -e.y, e.z),
                c + new Vector3(e.x, e.y, -e.z),
                c + new Vector3(e.x, e.y, e.z)
            };
        }

        private static bool IsWalkSurface(string name)
        {
            if (string.IsNullOrEmpty(name))
                return false;
            string n = name.ToLowerInvariant();
            return n.Contains("floor") || n.Contains("threshold") || n.Contains("carpet");
        }

        private static void ValidateWalkPaths(string path, GameObject prefab, LAInteriorDoorSocket[] sockets, List<string> errors)
        {
            Transform counter = FindNamed(prefab.transform, "CounterAnchor");
            LAInteriorDoorSocket main = null;
            for (int i = 0; i < sockets.Length; i++)
            {
                if (sockets[i].isMainEntrance)
                    main = sockets[i];
            }

            if (main == null)
                return;

            if (counter != null && !HasWalkPath(prefab.transform, main.transform.position, counter.position))
                errors.Add(path + ": no 1.2 m walk path from main door to CounterAnchor.");

            for (int i = 0; i < sockets.Length; i++)
            {
                if (sockets[i] == main)
                    continue;
                if (!HasWalkPath(prefab.transform, main.transform.position, sockets[i].transform.position))
                    errors.Add(path + ": no 1.2 m walk path from main door to " + sockets[i].gameObject.name + ".");
            }
        }

        private static bool HasWalkPath(Transform root, Vector3 from, Vector3 to)
        {
            const float step = 0.25f;
            Vector3 a = from + Vector3.up * 0.9f;
            Vector3 b = to + Vector3.up * 0.9f;
            Vector3 delta = b - a;
            delta.y = 0f;
            float dist = delta.magnitude;
            if (dist < 0.01f)
                return true;

            Vector3 dir = delta / dist;
            Vector3 right = Vector3.Cross(Vector3.up, dir).normalized;
            float half = LAInteriorMetrics.WalkPathWidth * 0.5f;
            int samples = Mathf.Max(2, Mathf.CeilToInt(dist / step));
            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);

            for (int s = 1; s < samples; s++)
            {
                float t = s / (float)samples;
                Vector3 p = Vector3.Lerp(a, b, t);
                if (PointBlocked(p, colliders) ||
                    PointBlocked(p + right * half, colliders) ||
                    PointBlocked(p - right * half, colliders))
                    return false;
            }

            return true;
        }

        private static bool PointBlocked(Vector3 point, Collider[] colliders)
        {
            for (int i = 0; i < colliders.Length; i++)
            {
                Collider col = colliders[i];
                if (col == null || !col.enabled || col.isTrigger)
                    continue;
                if (IsWalkSurface(col.gameObject.name))
                    continue;
                if (col.bounds.Contains(point))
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

        private static void ValidateMissingRefs(string path, GameObject prefab, List<string> errors)
        {
            MeshFilter[] filters = prefab.GetComponentsInChildren<MeshFilter>(true);
            for (int i = 0; i < filters.Length; i++)
            {
                if (filters[i].sharedMesh == null)
                    errors.Add(path + ": MeshFilter on " + filters[i].name + " has a missing mesh.");
            }

            Renderer[] renderers = prefab.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                Material[] mats = renderers[i].sharedMaterials;
                if (mats == null || mats.Length == 0)
                {
                    errors.Add(path + ": Renderer on " + renderers[i].name + " has no materials.");
                    continue;
                }

                for (int m = 0; m < mats.Length; m++)
                {
                    if (mats[m] == null)
                        errors.Add(path + ": Renderer on " + renderers[i].name + " has a missing material.");
                }
            }

            string[] deps = AssetDatabase.GetDependencies(path, true);
            for (int i = 0; i < deps.Length; i++)
            {
                string dep = deps[i];
                if (string.IsNullOrEmpty(dep) || dep == path)
                    continue;
                if (AssetDatabase.LoadMainAssetAtPath(dep) == null)
                    errors.Add(path + ": missing dependency " + dep);
            }
        }
    }
}
