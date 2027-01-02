using System.IO;
using UnityEditor;
using UnityEngine;
using Gabagool.Interiors.LA;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Rebuilds Vegas office kits (S/M/L). Variant A is a Strip corporate office;
    /// variant B is a casino back-office / count room.
    /// Menu: Tools > Gabagool > LA Interiors > Build Office.
    /// Committed YAML is also produced by Tools/generate_office_warehouse.py when the Editor cannot run.
    /// </summary>
    public static class LAOfficeInteriorBuilder
    {
        const string PrefabDir = "Assets/_Project/Interiors/LA/Office/Prefabs";
        const string KitDir = "Assets/_Project/Interiors/LA/Office/Kits";
        const float DoorW = 2.4f;
        const float DoorH = 2.8f;
        const float Ceiling = 3.6f;

        [MenuItem("Tools/Gabagool/LA Interiors/Build Office")]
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
                    BuildOne(size, variant);
            }
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Fabio-LA-int-4] Office kits built.");
        }

        static void BuildOne(LAInteriorSize size, string variant)
        {
            Vector3 foot = Footprint(size);
            string name = $"LA_Office_{size}_{variant}";
            var root = new GameObject(name);
            try
            {
                float height = size == LAInteriorSize.L ? 7.2f : Ceiling;
                BuildShell(root.transform, foot.x, foot.z, height, size != LAInteriorSize.S);
                AddSocket(root.transform, "DoorSocket", Vector3.zero, Quaternion.identity, new Vector2(DoorW, DoorH), true);
                if (size != LAInteriorSize.S)
                    AddSocket(root.transform, "DoorSocket_Back", new Vector3(0f, 0f, foot.z), Quaternion.Euler(0f, 180f, 0f), new Vector2(DoorW, DoorH), false);

                DressOffice(root.transform, size, variant, foot);
                AddLights(root.transform, foot, height, size == LAInteriorSize.S ? 2 : size == LAInteriorSize.M ? 3 : 4);
                AddOwnership(root, LAInteriorCategory.Office, size, variant);
                MarkStatic(root);
                AddLodGroups(root);

                string prefabPath = $"{PrefabDir}/{name}.prefab";
                PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
                WriteKit(name, LAInteriorCategory.Office, size, variant, prefabPath, foot, Lease(size), Price(size), new[] { "B" });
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
                case LAInteriorSize.S: return new Vector3(6f, 3.6f, 8f);
                case LAInteriorSize.M: return new Vector3(10f, 3.6f, 14f);
                default: return new Vector3(16f, 7.2f, 24f);
            }
        }

        static int Lease(LAInteriorSize size) => size == LAInteriorSize.S ? 180 : size == LAInteriorSize.M ? 420 : 900;
        static int Price(LAInteriorSize size) => size == LAInteriorSize.S ? 85000 : size == LAInteriorSize.M ? 220000 : 520000;

        static void DressOffice(Transform root, LAInteriorSize size, string variant, Vector3 foot)
        {
            var furn = new GameObject("Furniture").transform;
            furn.SetParent(root, false);
            // Reception stays behind the 1.5 m clear zone.
            Box(furn, "Reception", new Vector3(variant == "B" && size == LAInteriorSize.S ? 1.2f : 0f, 0.55f, 3.3f), new Vector3(2.2f, 1.1f, 0.75f), true);
            if (size == LAInteriorSize.S)
            {
                Box(furn, "Desk", new Vector3(variant == "A" ? 1.35f : -0.9f, 0.4f, 5.6f), new Vector3(1.5f, 0.8f, 0.75f), true);
                Box(furn, "Chair", new Vector3(variant == "A" ? 1.35f : -0.9f, 0.4f, 4.9f), new Vector3(0.46f, 0.8f, 0.46f), true);
            }
            else
            {
                float[] xs = size == LAInteriorSize.M ? new[] { -2.6f, 2.6f } : new[] { -4.5f, -1.6f, 1.6f, 4.5f };
                foreach (float x in xs)
                {
                    Box(furn, "Desk", new Vector3(x, 0.4f, 7.2f), new Vector3(1.6f, 0.8f, 0.75f), true);
                    Box(furn, "Chair", new Vector3(x, 0.4f, 6.5f), new Vector3(0.46f, 0.8f, 0.46f), true);
                }
                Box(furn, "ConfTable", new Vector3(size == LAInteriorSize.M ? -2.6f : 4.4f, 0.4f, size == LAInteriorSize.M ? 11.6f : 15.4f), new Vector3(2.6f, 0.8f, 1.2f), true);
                Box(furn, "ExecDesk", new Vector3(size == LAInteriorSize.M ? 2.7f : -3.5f, size == LAInteriorSize.L ? 4.08f : 0.4f, size == LAInteriorSize.M ? 12.2f : 18.5f), new Vector3(1.8f, 0.8f, 0.85f), true);
            }
            if (size == LAInteriorSize.L)
            {
                var stairs = new GameObject("Stairs").transform;
                stairs.SetParent(furn, false);
                stairs.localPosition = new Vector3(-6.2f, 0f, 11.2f);
                for (int i = 0; i < 18; i++)
                    Box(stairs, "Step" + i, new Vector3(0f, (i + 0.5f) * 0.2f, i * 0.28f), new Vector3(1.3f, 0.2f, 0.28f), true);
                Box(root, "LoftSlab", new Vector3(1.1f, 3.6f, 16.5f), new Vector3(13.2f, 0.16f, 14.6f), true);
            }
        }

        internal static void BuildShell(Transform root, float width, float depth, float height, bool backDoor)
        {
            var shell = new GameObject("Shell").transform;
            shell.SetParent(root, false);
            Box(shell, "Floor", new Vector3(0f, -0.05f, depth * 0.5f), new Vector3(width, 0.1f, depth), true);
            Box(shell, "Ceiling", new Vector3(0f, height + 0.05f, depth * 0.5f), new Vector3(width, 0.1f, depth), false);
            float side = (width - DoorW) * 0.5f;
            Box(shell, "WallFrontL", new Vector3(-(DoorW * 0.5f + side * 0.5f), height * 0.5f, 0f), new Vector3(side, height, 0.14f), true);
            Box(shell, "WallFrontR", new Vector3(DoorW * 0.5f + side * 0.5f, height * 0.5f, 0f), new Vector3(side, height, 0.14f), true);
            float header = height - DoorH;
            if (header > 0.05f)
                Box(shell, "WallFrontHeader", new Vector3(0f, DoorH + header * 0.5f, 0f), new Vector3(DoorW, header, 0.14f), true);
            Box(shell, "WallLeft", new Vector3(-width * 0.5f, height * 0.5f, depth * 0.5f), new Vector3(0.14f, height, depth), true);
            Box(shell, "WallRight", new Vector3(width * 0.5f, height * 0.5f, depth * 0.5f), new Vector3(0.14f, height, depth), true);
            if (backDoor)
            {
                Box(shell, "WallBackL", new Vector3(-(DoorW * 0.5f + side * 0.5f), height * 0.5f, depth), new Vector3(side, height, 0.14f), true);
                Box(shell, "WallBackR", new Vector3(DoorW * 0.5f + side * 0.5f, height * 0.5f, depth), new Vector3(side, height, 0.14f), true);
                if (header > 0.05f)
                    Box(shell, "WallBackHeader", new Vector3(0f, DoorH + header * 0.5f, depth), new Vector3(DoorW, header, 0.14f), true);
            }
            else
            {
                Box(shell, "WallBack", new Vector3(0f, height * 0.5f, depth), new Vector3(width, height, 0.14f), true);
            }
        }

        internal static void AddSocket(Transform root, string name, Vector3 pos, Quaternion rot, Vector2 opening, bool main)
        {
            var go = new GameObject(name);
            go.transform.SetParent(root, false);
            go.transform.localPosition = pos;
            go.transform.localRotation = rot;
            var sock = go.AddComponent<LAInteriorDoorSocket>();
            sock.openingSize = opening;
            sock.isMainEntrance = main;
        }

        internal static void AddOwnership(GameObject root, LAInteriorCategory category, LAInteriorSize size, string variant)
        {
            var hook = root.GetComponent<LAInteriorOwnershipHook>();
            if (hook == null) hook = root.AddComponent<LAInteriorOwnershipHook>();
            hook.businessId = $"la-{category.ToString().ToLowerInvariant()}-{size}-{variant}".ToLowerInvariant();
            hook.category = category;
            hook.leasePerDay = category == LAInteriorCategory.Office ? Lease(size) : 0;
            hook.purchasePrice = category == LAInteriorCategory.Office ? Price(size) : 0;
            hook.leasable = true;
            hook.purchasable = true;
        }

        internal static GameObject Box(Transform parent, string name, Vector3 pos, Vector3 scale, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            if (!collider)
            {
                var col = go.GetComponent<Collider>();
                if (col != null) Object.DestroyImmediate(col);
            }
            var rend = go.GetComponent<MeshRenderer>();
            if (rend != null)
            {
                rend.sharedMaterial = LoadMat();
                rend.sharedMaterial.enableInstancing = true;
            }
            return go;
        }

        static Material LoadMat()
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Interiors/LA/Office/Materials/M_LA_Office_Plaster.mat");
            if (mat == null)
                mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Art/Materials/MAT_Downtown_InteriorLit.mat");
            return mat;
        }

        internal static void AddLights(Transform root, Vector3 foot, float height, int count)
        {
            var lights = new GameObject("Lights").transform;
            lights.SetParent(root, false);
            for (int i = 0; i < count; i++)
            {
                var go = new GameObject("BakeSpot_" + i);
                go.transform.SetParent(lights, false);
                go.transform.localPosition = new Vector3(0f, height - 0.15f, foot.z * (i + 1) / (count + 1));
                go.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
                var l = go.AddComponent<Light>();
                l.type = LightType.Spot;
                l.lightmapBakeType = LightmapBakeType.Baked;
                l.intensity = 8f;
                l.range = Mathf.Max(foot.x, 8f);
                l.shadows = LightShadows.None;
            }
            var fill = new GameObject("RealtimeFill");
            fill.transform.SetParent(lights, false);
            fill.transform.localPosition = new Vector3(0f, height - 0.4f, foot.z * 0.35f);
            var fl = fill.AddComponent<Light>();
            fl.type = LightType.Point;
            fl.lightmapBakeType = LightmapBakeType.Realtime;
            fl.intensity = 2.2f;
            fl.range = Mathf.Max(foot.x, foot.z) * 0.7f;
            fl.shadows = LightShadows.None;
        }

        internal static void MarkStatic(GameObject root)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                GameObjectUtility.SetStaticEditorFlags(t.gameObject,
                    StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccludeeStatic |
                    StaticEditorFlags.ContributeGI | StaticEditorFlags.OccluderStatic);
            }
        }

        internal static void AddLodGroups(GameObject root)
        {
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true))
            {
                var lod0 = t.Find("LOD0");
                var lod1 = t.Find("LOD1");
                if (lod0 == null || lod1 == null) continue;
                lod1.gameObject.SetActive(true);
                var group = t.GetComponent<LODGroup>();
                if (group == null) group = t.gameObject.AddComponent<LODGroup>();
                group.SetLODs(new[]
                {
                    new LOD(0.35f, lod0.GetComponentsInChildren<Renderer>()),
                    new LOD(0.08f, lod1.GetComponentsInChildren<Renderer>()),
                });
                group.RecalculateBounds();
            }
        }

        internal static void WriteKit(string name, LAInteriorCategory category, LAInteriorSize size, string variant,
            string prefabPath, Vector3 foot, int lease, int price, string[] markers)
        {
            string kitPath = $"Assets/_Project/Interiors/LA/{(category == LAInteriorCategory.Office ? "Office" : "Warehouse")}/Kits/{name}.asset";
            var kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(kitPath);
            if (kit == null)
            {
                kit = ScriptableObject.CreateInstance<LAInteriorKit>();
                AssetDatabase.CreateAsset(kit, kitPath);
            }
            kit.category = category;
            kit.size = size;
            kit.variantId = variant;
            kit.prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            kit.footprint = foot;
            kit.defaultLeasePerDay = lease;
            kit.defaultPurchasePrice = price;
            kit.mapMarkers = markers;
            EditorUtility.SetDirty(kit);
        }
    }
}
