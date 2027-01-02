using System.IO;
using UnityEditor;
using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Rebuilds Vegas warehouse and resort supply-hub kits. Variant A warehouses store
    /// slot machines; variant B stores resort linen. Supply A is resort food; supply B
    /// mixes linen, slot parts, and food. Keeps a 3 m forklift lane clear. The visual
    /// loading dock is 4 x 4.5 m; Core sockets stay 2.4 x 2.8.
    /// Menu: Tools > Gabagool > LA Interiors > Build Warehouse.
    /// </summary>
    public static class LAWarehouseInteriorBuilder
    {
        const string PrefabDir = "Assets/_Project/Interiors/LA/Warehouse/Prefabs";
        const string KitDir = "Assets/_Project/Interiors/LA/Warehouse/Kits";

        [MenuItem("Tools/Gabagool/LA Interiors/Build Warehouse")]
        public static void BuildMenu()
        {
            BuildAll();
        }

        public static void BuildAll()
        {
            Directory.CreateDirectory(PrefabDir);
            Directory.CreateDirectory(KitDir);
            foreach (var size in new[] { LAInteriorSize.S, LAInteriorSize.M, LAInteriorSize.L })
            {
                foreach (var variant in new[] { "A", "B" })
                {
                    BuildOne(size, variant, false);
                    BuildOne(size, variant, true);
                }
            }
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Fabio-LA-int-4] Warehouse and supply-hub kits built.");
        }

        static void BuildOne(LAInteriorSize size, string variant, bool supply)
        {
            Vector3 foot = Footprint(size);
            float height = size == LAInteriorSize.L ? 6.2f : 4.8f;
            string kind = supply ? "SupplyHub" : "Warehouse";
            string name = $"LA_{kind}_{size}_{variant}";
            var category = supply ? LAInteriorCategory.SupplyHub : LAInteriorCategory.Warehouse;
            var root = new GameObject(name);
            try
            {
                LAOfficeInteriorBuilder.BuildShell(root.transform, foot.x, foot.z, height, false);
                LAOfficeInteriorBuilder.AddSocket(root.transform, "DoorSocket", Vector3.zero, Quaternion.identity, new Vector2(2.4f, 2.8f), true);
                if (!(supply && size == LAInteriorSize.S))
                    LAOfficeInteriorBuilder.AddSocket(root.transform, "DoorSocket_Dock", new Vector3(0f, 0f, foot.z), Quaternion.Euler(0f, 180f, 0f), new Vector2(4f, 4.5f), false);
                if (supply)
                {
                    if (size == LAInteriorSize.S)
                        LAOfficeInteriorBuilder.AddSocket(root.transform, "DoorSocket_VanBay", new Vector3(0f, 0f, foot.z), Quaternion.Euler(0f, 180f, 0f), new Vector2(3.2f, 3.2f), false);
                    else
                        LAOfficeInteriorBuilder.AddSocket(root.transform, "DoorSocket_VanBay", new Vector3(foot.x * 0.5f, 0f, foot.z * 0.55f), Quaternion.Euler(0f, -90f, 0f), new Vector2(3.2f, 3.2f), false);
                }

                var furn = new GameObject("Furniture").transform;
                furn.SetParent(root.transform, false);
                // 3 m forklift lane stays empty of colliders.
                LAOfficeInteriorBuilder.Box(furn, "PalletRack", new Vector3(-foot.x * 0.35f, 1.9f, foot.z * 0.45f), new Vector3(1.1f, 3.8f, 2.6f), true);
                LAOfficeInteriorBuilder.Box(furn, "ForemanDesk", new Vector3(foot.x * 0.32f, 0.4f, 3.4f), new Vector3(1.4f, 0.8f, 0.7f), true);
                if (supply)
                {
                    LAOfficeInteriorBuilder.Box(furn, "SortTable", new Vector3(foot.x * 0.32f, 0.5f, 6.2f), new Vector3(2.0f, 1.0f, 0.9f), true);
                    LAOfficeInteriorBuilder.Box(furn, "Conveyor", new Vector3(foot.x * 0.22f, 0.45f, foot.z * 0.55f), new Vector3(0.8f, 0.9f, Mathf.Min(6f, foot.z * 0.35f)), true);
                    LAOfficeInteriorBuilder.Box(furn, "DeliveryVan", new Vector3(size == LAInteriorSize.S ? 0.55f : foot.x * 0.32f, 1.0f, size == LAInteriorSize.S ? 5.35f : foot.z * 0.7f), new Vector3(1.9f, 2.0f, size == LAInteriorSize.S ? 2.0f : 3.2f), true);
                }

                LAOfficeInteriorBuilder.AddLights(root.transform, foot, height, size == LAInteriorSize.S ? 2 : 3);
                var hook = root.AddComponent<LAInteriorOwnershipHook>();
                hook.businessId = $"la-{kind.ToLowerInvariant()}-{size}-{variant}".ToLowerInvariant();
                hook.category = category;
                hook.leasePerDay = Lease(size, supply);
                hook.purchasePrice = Price(size, supply);
                hook.leasable = true;
                hook.purchasable = true;
                LAOfficeInteriorBuilder.MarkStatic(root);
                LAOfficeInteriorBuilder.AddLodGroups(root);

                string prefabPath = $"{PrefabDir}/{name}.prefab";
                PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
                LAOfficeInteriorBuilder.WriteKit(name, category, size, variant, prefabPath, foot, Lease(size, supply), Price(size, supply), new[] { "W" });
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        static Vector3 Footprint(LAInteriorSize size)
        {
            switch (size)
            {
                case LAInteriorSize.S: return new Vector3(6f, 4.8f, 8f);
                case LAInteriorSize.M: return new Vector3(10f, 4.8f, 14f);
                default: return new Vector3(16f, 6.2f, 24f);
            }
        }

        static int Lease(LAInteriorSize size, bool supply)
        {
            if (supply) return size == LAInteriorSize.S ? 260 : size == LAInteriorSize.M ? 560 : 1300;
            return size == LAInteriorSize.S ? 220 : size == LAInteriorSize.M ? 480 : 1100;
        }

        static int Price(LAInteriorSize size, bool supply)
        {
            if (supply) return size == LAInteriorSize.S ? 130000 : size == LAInteriorSize.M ? 310000 : 780000;
            return size == LAInteriorSize.S ? 110000 : size == LAInteriorSize.M ? 260000 : 640000;
        }
    }
}
