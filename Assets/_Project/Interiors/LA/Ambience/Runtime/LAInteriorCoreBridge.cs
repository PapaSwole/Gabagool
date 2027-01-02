using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Read-only access to Core kit data. Does not duplicate Core types.
    /// </summary>
    public static class LAInteriorCoreBridge
    {
        public static readonly string[] CategoryNames =
        {
            "Bank", "SyndicateBackroom", "Nightclub", "Bar", "Restaurant",
            "Retail", "Office", "Warehouse", "SupplyHub",
            "Casino", "Showroom", "Buffet", "WeddingChapel", "PawnShop"
        };

        public static readonly string[] VegasCategoryNames =
        {
            "Casino", "Showroom", "Buffet", "WeddingChapel", "PawnShop"
        };

        public static void CollectDoorFrames(Transform kitRoot, List<LAInteriorClearance.DoorFrame> doors)
        {
            if (kitRoot == null || doors == null)
                return;

            LAInteriorDoorSocket[] sockets = kitRoot.GetComponentsInChildren<LAInteriorDoorSocket>(true);
            for (int i = 0; i < sockets.Length; i++)
            {
                LAInteriorDoorSocket socket = sockets[i];
                if (socket == null)
                    continue;
                doors.Add(new LAInteriorClearance.DoorFrame
                {
                    position = socket.transform.position,
                    inward = LAInteriorClearance.Flatten(socket.transform.forward),
                    right = LAInteriorClearance.Flatten(socket.transform.right),
                    isMain = socket.isMainEntrance
                });
            }

            if (doors.Count > 0)
                return;

            Transform[] children = kitRoot.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < children.Length; i++)
            {
                Transform child = children[i];
                if (child == null)
                    continue;
                if (child.name != "DoorSocket" && !child.name.StartsWith("DoorSocket_"))
                    continue;
                doors.Add(new LAInteriorClearance.DoorFrame
                {
                    position = child.position,
                    inward = LAInteriorClearance.Flatten(child.forward),
                    right = LAInteriorClearance.Flatten(child.right),
                    isMain = child.name == "DoorSocket"
                });
            }
        }

        public static string ResolveCategoryName(GameObject kitRoot)
        {
            if (kitRoot == null)
                return LAInteriorCategory.Retail.ToString();

            LAInteriorOwnershipHook hook = kitRoot.GetComponent<LAInteriorOwnershipHook>() ??
                                           kitRoot.GetComponentInChildren<LAInteriorOwnershipHook>(true);
            if (hook != null)
            {
                string hooked = hook.category.ToString();
                int numeric;
                if (!string.IsNullOrEmpty(hooked) && !int.TryParse(hooked, out numeric))
                    return CanonicalCategoryName(hooked);
            }

            LAInteriorAmbienceTag tag = kitRoot.GetComponent<LAInteriorAmbienceTag>();
            if (tag != null && !string.IsNullOrEmpty(tag.categoryName))
                return CanonicalCategoryName(tag.categoryName);

            string fromName = GuessCategoryFromName(kitRoot.name);
            return string.IsNullOrEmpty(fromName) ? LAInteriorCategory.Retail.ToString() : fromName;
        }

        public static LAInteriorCategory ResolveCategory(GameObject kitRoot)
        {
            string name = ResolveCategoryName(kitRoot);
            LAInteriorCategory category;
            if (System.Enum.TryParse(name, true, out category))
                return category;
            // Vegas categories may not be on LAInteriorCategory yet. Callers that
            // need a Core enum still get Retail; name-based configs use ResolveCategoryName.
            return LAInteriorCategory.Retail;
        }

        public static string ResolveSizeName(GameObject kitRoot)
        {
            if (kitRoot == null)
                return "M";

            LAInteriorAmbienceTag tag = kitRoot.GetComponent<LAInteriorAmbienceTag>();
            if (tag != null && !string.IsNullOrEmpty(tag.sizeName))
                return tag.sizeName;

            Vector3 footprint = ResolveFootprint(kitRoot.transform);
            float area = Mathf.Abs(footprint.x * footprint.z);
            Vector3 s = LAInteriorMetrics.Footprint(LAInteriorSize.S, false);
            Vector3 m = LAInteriorMetrics.Footprint(LAInteriorSize.M, false);
            if (area <= s.x * s.z + 1f)
                return "S";
            if (area <= m.x * m.z + 1f)
                return "M";
            return "L";
        }

        public static Vector3 ResolveFootprint(Transform kitRoot)
        {
            if (kitRoot == null)
                return LAInteriorMetrics.Footprint(LAInteriorSize.M, false);

            LAInteriorAmbienceTag tag = kitRoot.GetComponent<LAInteriorAmbienceTag>();
            if (tag != null && tag.footprint.sqrMagnitude > 1f)
                return tag.footprint;

            string n = kitRoot.name ?? "";
            if (n.IndexOf("_S_", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.EndsWith("_S", System.StringComparison.OrdinalIgnoreCase))
                return LAInteriorMetrics.Footprint(LAInteriorSize.S, false);
            if (n.IndexOf("_L_", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                n.EndsWith("_L", System.StringComparison.OrdinalIgnoreCase))
                return LAInteriorMetrics.Footprint(LAInteriorSize.L, n.IndexOf("Nightclub", System.StringComparison.OrdinalIgnoreCase) >= 0);

            var renderers = kitRoot.GetComponentsInChildren<Renderer>(true);
            if (renderers != null && renderers.Length > 0)
            {
                Bounds b = renderers[0].bounds;
                for (int i = 1; i < renderers.Length; i++)
                {
                    if (renderers[i] != null)
                        b.Encapsulate(renderers[i].bounds);
                }
                if (b.size.x > 2f && b.size.z > 2f)
                    return new Vector3(b.size.x, Mathf.Max(LAInteriorMetrics.CeilingHeight, b.size.y), b.size.z);
            }

            return LAInteriorMetrics.Footprint(LAInteriorSize.M, false);
        }

        public static Transform FindCounter(Transform kitRoot)
        {
            if (kitRoot == null)
                return null;
            Transform[] children = kitRoot.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < children.Length; i++)
            {
                if (children[i] != null && children[i].name == "CounterAnchor")
                    return children[i];
            }
            return null;
        }

        public static string GuessCategoryFromName(string name)
        {
            if (string.IsNullOrEmpty(name))
                return null;
            string n = name.ToLowerInvariant();
            if (n.Contains("wedding") || n.Contains("chapel")) return "WeddingChapel";
            if (n.Contains("pawn")) return "PawnShop";
            if (n.Contains("buffet")) return "Buffet";
            if (n.Contains("showroom") || n.Contains("show_room")) return "Showroom";
            if (n.Contains("casino")) return "Casino";
            if (n.Contains("bank")) return "Bank";
            if (n.Contains("syndicate") || n.Contains("backroom")) return "SyndicateBackroom";
            if (n.Contains("nightclub") || n.Contains("club")) return "Nightclub";
            if (n.Contains("bar") || n.Contains("lounge")) return "Bar";
            if (n.Contains("restaurant") || n.Contains("diner") || n.Contains("kitchen")) return "Restaurant";
            if (n.Contains("office")) return "Office";
            if (n.Contains("warehouse")) return "Warehouse";
            if (n.Contains("supply")) return "SupplyHub";
            if (n.Contains("retail") || n.Contains("shop") || n.Contains("store")) return "Retail";
            return null;
        }

        public static string CanonicalCategoryName(string name)
        {
            if (string.IsNullOrEmpty(name))
                return LAInteriorCategory.Retail.ToString();

            for (int i = 0; i < CategoryNames.Length; i++)
            {
                if (string.Equals(CategoryNames[i], name, System.StringComparison.OrdinalIgnoreCase))
                    return CategoryNames[i];
            }

            string guessed = GuessCategoryFromName(name);
            return string.IsNullOrEmpty(guessed) ? name : guessed;
        }

        public static bool CategoryEnumContains(string name)
        {
            if (string.IsNullOrEmpty(name))
                return false;
            string[] names = System.Enum.GetNames(typeof(LAInteriorCategory));
            for (int i = 0; i < names.Length; i++)
            {
                if (string.Equals(names[i], name, System.StringComparison.OrdinalIgnoreCase))
                    return true;
            }
            return false;
        }

        public static bool LooksLikeInteriorRoot(GameObject go)
        {
            if (go == null)
                return false;
            if (go.GetComponent<LAInteriorOwnershipHook>() != null)
                return true;
            if (go.GetComponent<LAInteriorAmbienceTag>() != null)
                return true;
            if (go.GetComponent<LAInteriorAmbienceDirector>() != null)
                return true;
            return go.GetComponentInChildren<LAInteriorDoorSocket>(true) != null &&
                   go.GetComponent<LAInteriorStaffPoint>() == null;
        }
    }
}
