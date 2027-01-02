using UnityEditor;
using UnityEngine;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Procedural kit factory used by the editor menus. Coordinates match the
    /// committed YAML: doorway at z=0, +Z into the interior, ceiling 3.6 m.
    /// </summary>
    internal static class LAInteriorKitFactory
    {
        private const int StaticFlags = 127;
        private const float WallT = 0.18f;

        public static void BuildCategory(LAInteriorCategory category)
        {
            string folder = LAInteriorKitBuilder.CategoryFolder(category);
            LAInteriorKitBuilder.EnsureFolder(folder);
            LAInteriorKitBuilder.EnsureFolder(folder + "/Prefabs");
            LAInteriorKitBuilder.EnsureFolder(folder + "/Kits");

            foreach (LAInteriorSize size in new[] { LAInteriorSize.S, LAInteriorSize.M, LAInteriorSize.L })
            {
                foreach (string variant in new[] { "A", "B" })
                    BuildOne(category, size, variant);
            }
        }

        private static void BuildOne(LAInteriorCategory category, LAInteriorSize size, string variant)
        {
            bool lofted = size == LAInteriorSize.L;
            Vector3 footprint = LAInteriorMetrics.Footprint(size, lofted);
            string id = category == LAInteriorCategory.Bank
                ? "LA_Bank_" + size + "_" + variant
                : "LA_Syndicate_" + size + "_" + variant;

            var root = new GameObject(id);
            try
            {
                var hook = root.AddComponent<LAInteriorOwnershipHook>();
                hook.category = category;
                hook.leasable = true;
                hook.purchasable = true;
                hook.businessId = id;
                Prices(category, size, out hook.leasePerDay, out hook.purchasePrice);

                Palette pal = Palette.For(category, variant);
                BuildShell(root.transform, footprint, pal, lofted);
                AddMainSocket(root.transform);

                if (category == LAInteriorCategory.Bank)
                    DressBank(root.transform, size, variant, footprint, pal);
                else
                    DressSyndicate(root.transform, size, variant, footprint, pal);

                CapLights(root.transform, size, pal);

                string prefabPath = LAInteriorKitBuilder.CategoryFolder(category) + "/Prefabs/" + id + ".prefab";
                PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
                WriteKitAsset(category, size, variant, id, prefabPath, footprint, hook.leasePerDay, hook.purchasePrice);
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }
        }

        private static void WriteKitAsset(
            LAInteriorCategory category,
            LAInteriorSize size,
            string variant,
            string id,
            string prefabPath,
            Vector3 footprint,
            int lease,
            int price)
        {
            string kitPath = LAInteriorKitBuilder.CategoryFolder(category) + "/Kits/" + id + ".asset";
            LAInteriorKit kit = AssetDatabase.LoadAssetAtPath<LAInteriorKit>(kitPath);
            if (kit == null)
            {
                kit = ScriptableObject.CreateInstance<LAInteriorKit>();
                AssetDatabase.CreateAsset(kit, kitPath);
            }

            kit.category = category;
            kit.size = size;
            kit.variantId = variant;
            kit.prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            kit.footprint = footprint;
            kit.defaultLeasePerDay = lease;
            kit.defaultPurchasePrice = price;
            kit.mapMarkers = category == LAInteriorCategory.Bank ? new[] { "$" } : new[] { "!" };
            EditorUtility.SetDirty(kit);
        }

        private static void Prices(LAInteriorCategory category, LAInteriorSize size, out int lease, out int price)
        {
            if (category == LAInteriorCategory.Bank)
            {
                lease = size == LAInteriorSize.S ? 420 : size == LAInteriorSize.M ? 780 : 1400;
                price = size == LAInteriorSize.S ? 28000 : size == LAInteriorSize.M ? 62000 : 125000;
            }
            else
            {
                lease = size == LAInteriorSize.S ? 260 : size == LAInteriorSize.M ? 510 : 940;
                price = size == LAInteriorSize.S ? 18000 : size == LAInteriorSize.M ? 41000 : 88000;
            }
        }

        private static void AddMainSocket(Transform root)
        {
            var socket = new GameObject("DoorSocket");
            socket.transform.SetParent(root, false);
            socket.transform.localPosition = Vector3.zero;
            socket.transform.localRotation = Quaternion.identity;
            var ds = socket.AddComponent<LAInteriorDoorSocket>();
            ds.openingSize = LAInteriorMetrics.OpeningSize;
            ds.isMainEntrance = true;
        }

        private static void AddSecondarySocket(Transform root, string name, Vector3 pos, float yaw)
        {
            var socket = new GameObject(name);
            socket.transform.SetParent(root, false);
            socket.transform.localPosition = pos;
            socket.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var ds = socket.AddComponent<LAInteriorDoorSocket>();
            ds.openingSize = LAInteriorMetrics.OpeningSize;
            ds.isMainEntrance = false;
        }

        private static void BuildShell(Transform root, Vector3 footprint, Palette pal, bool lofted)
        {
            float w = footprint.x;
            float d = footprint.z;
            float h = lofted ? LAInteriorMetrics.LoftCeilingHeight : LAInteriorMetrics.CeilingHeight;
            float hw = w * 0.5f;

            var shell = new GameObject("Shell");
            shell.transform.SetParent(root, false);

            Box(shell.transform, "Floor", new Vector3(0f, -0.05f, d * 0.5f), new Vector3(w, 0.1f, d), pal.Floor, true);
            Box(shell.transform, "Ceiling", new Vector3(0f, h + 0.05f, d * 0.5f), new Vector3(w, 0.1f, d), pal.Ceiling, false);

            Box(shell.transform, "Wall_Left", new Vector3(-hw + WallT * 0.5f, h * 0.5f, d * 0.5f), new Vector3(WallT, h, d), pal.Wall, true);
            Box(shell.transform, "Wall_Right", new Vector3(hw - WallT * 0.5f, h * 0.5f, d * 0.5f), new Vector3(WallT, h, d), pal.Wall, true);
            Box(shell.transform, "Wall_Back", new Vector3(0f, h * 0.5f, d - WallT * 0.5f), new Vector3(w, h, WallT), pal.Wall, true);

            float side = (w - LAInteriorMetrics.DoorWidth) * 0.5f;
            Box(shell.transform, "Wall_FrontLeft", new Vector3(-LAInteriorMetrics.DoorWidth * 0.5f - side * 0.5f, h * 0.5f, WallT * 0.5f), new Vector3(side, h, WallT), pal.Wall, true);
            Box(shell.transform, "Wall_FrontRight", new Vector3(LAInteriorMetrics.DoorWidth * 0.5f + side * 0.5f, h * 0.5f, WallT * 0.5f), new Vector3(side, h, WallT), pal.Wall, true);
            float headerH = h - LAInteriorMetrics.DoorHeight;
            Box(shell.transform, "Wall_FrontHeader", new Vector3(0f, LAInteriorMetrics.DoorHeight + headerH * 0.5f, WallT * 0.5f), new Vector3(LAInteriorMetrics.DoorWidth, headerH, WallT), pal.Wall, true);

            Box(shell.transform, "DoorJamb_L", new Vector3(-LAInteriorMetrics.DoorWidth * 0.5f, LAInteriorMetrics.DoorHeight * 0.5f, 0.04f), new Vector3(0.08f, LAInteriorMetrics.DoorHeight, 0.12f), pal.Trim, false);
            Box(shell.transform, "DoorJamb_R", new Vector3(LAInteriorMetrics.DoorWidth * 0.5f, LAInteriorMetrics.DoorHeight * 0.5f, 0.04f), new Vector3(0.08f, LAInteriorMetrics.DoorHeight, 0.12f), pal.Trim, false);
            Box(shell.transform, "DoorHeaderTrim", new Vector3(0f, LAInteriorMetrics.DoorHeight, 0.04f), new Vector3(LAInteriorMetrics.DoorWidth + 0.16f, 0.1f, 0.12f), pal.Trim, false);

            Box(shell.transform, "Wainscot_L", new Vector3(-hw + 0.12f, 0.55f, d * 0.5f), new Vector3(0.04f, 1.1f, d - 0.3f), pal.Trim, false);
            Box(shell.transform, "Wainscot_R", new Vector3(hw - 0.12f, 0.55f, d * 0.5f), new Vector3(0.04f, 1.1f, d - 0.3f), pal.Trim, false);

            var marker = new GameObject("ClearZone_Main");
            marker.transform.SetParent(root, false);
            marker.transform.localPosition = new Vector3(0f, 0f, LAInteriorMetrics.ClearZoneDepth * 0.5f);
        }

        private static void DressBank(Transform root, LAInteriorSize size, string variant, Vector3 footprint, Palette pal)
        {
            float w = footprint.x;
            float d = footprint.z;
            float hw = w * 0.5f;
            bool modern = variant == "B";

            var lobby = Group(root, "Lobby");
            var teller = Group(root, "TellerLine");
            var office = Group(root, "ManagerOffice");
            var vault = Group(root, "VaultRoom");
            var atm = Group(root, "ATMVestibule");

            // ATM vestibule sits beside the aisle, outside the 2.4 m clear width.
            float atmX = hw - 0.7f;
            Prop(atm, "ATM_L", new Vector3(-atmX, 0.75f, 0.85f), new Vector3(0.7f, 1.5f, 0.45f), pal.Metal, true);
            Prop(atm, "ATM_R", new Vector3(atmX, 0.75f, 0.85f), new Vector3(0.7f, 1.5f, 0.45f), pal.Metal, true);
            Box(atm, "ATM_Screen_L", new Vector3(-atmX, 1.15f, 0.64f), new Vector3(0.42f, 0.32f, 0.04f), pal.Glass, false);
            Box(atm, "ATM_Screen_R", new Vector3(atmX, 1.15f, 0.64f), new Vector3(0.42f, 0.32f, 0.04f), pal.Glass, false);

            int chairs = size == LAInteriorSize.S ? 2 : size == LAInteriorSize.M ? 4 : 6;
            for (int i = 0; i < chairs; i++)
            {
                float z = 2.3f + (i / 2) * 1.3f;
                float x = (i % 2 == 0) ? -hw + 0.85f : hw - 0.85f;
                Prop(lobby, "LobbyChair_" + i, new Vector3(x, 0.28f, z), new Vector3(0.55f, 0.56f, 0.55f), pal.Seat, true);
            }

            if (size != LAInteriorSize.S)
            {
                Box(lobby, "LobbyPlanter_L", new Vector3(-hw + 0.7f, 0.35f, d * 0.38f), new Vector3(0.5f, 0.7f, 0.5f), pal.Accent, true);
                Box(lobby, "LobbyPlanter_R", new Vector3(hw - 0.7f, 0.35f, d * 0.38f), new Vector3(0.5f, 0.7f, 0.5f), pal.Accent, true);
            }

            float counterZ = size == LAInteriorSize.S ? 4.7f : size == LAInteriorSize.M ? 7.4f : 11.5f;
            float counterW = w - 2.6f;
            Box(teller, "TellerCounter", new Vector3(0f, 0.55f, counterZ), new Vector3(counterW, 1.1f, 0.7f), pal.Counter, true);
            Box(teller, "TellerTop", new Vector3(0f, 1.14f, counterZ), new Vector3(counterW + 0.1f, 0.08f, 0.82f), pal.Trim, false);
            int windows = size == LAInteriorSize.S ? 2 : size == LAInteriorSize.M ? 3 : 5;
            for (int i = 0; i < windows; i++)
            {
                float x = -counterW * 0.5f + (i + 0.5f) * (counterW / windows);
                Box(teller, "TellerGlass_" + i, new Vector3(x, 1.7f, counterZ - 0.28f), new Vector3(0.9f, 1.05f, 0.04f), pal.Glass, false);
                Box(teller, "TellerSlot_" + i, new Vector3(x, 1.18f, counterZ - 0.32f), new Vector3(0.35f, 0.04f, 0.12f), pal.Metal, false);
            }

            var counterAnchor = new GameObject("CounterAnchor");
            counterAnchor.transform.SetParent(root, false);
            counterAnchor.transform.localPosition = new Vector3(0f, 0f, counterZ - 0.9f);

            float officeZ = d - 2.1f;
            float officeX = -hw + 1.7f;
            Box(office, "OfficeDesk", new Vector3(officeX, 0.4f, officeZ), new Vector3(1.6f, 0.8f, 0.8f), pal.Wood, true);
            Prop(office, "OfficeChair", new Vector3(officeX, 0.28f, officeZ + 0.7f), new Vector3(0.5f, 0.56f, 0.5f), pal.Seat, true);
            Box(office, "OfficeCabinet", new Vector3(officeX, 0.7f, d - 0.55f), new Vector3(1.2f, 1.4f, 0.4f), pal.Wood, true);
            if (!modern)
                Box(office, "OfficeLamp", new Vector3(officeX + 0.5f, 1.05f, officeZ), new Vector3(0.18f, 0.4f, 0.18f), pal.Trim, false);

            float vaultX = hw - 1.8f;
            float vaultDoorZ = d - 3.3f;
            AddSecondarySocket(root, "DoorSocket_Vault", new Vector3(vaultX, 0f, vaultDoorZ), 0f);
            Box(vault, "VaultDoor", new Vector3(vaultX, 1.3f, vaultDoorZ + 0.12f), new Vector3(1.6f, 2.6f, 0.22f), pal.Metal, false);
            Cyl(vault, "VaultWheel", new Vector3(vaultX, 1.3f, vaultDoorZ - 0.05f), new Vector3(0.55f, 0.08f, 0.55f), pal.Trim, false);
            Box(vault, "VaultWall_L", new Vector3(vaultX - 1.15f, 1.5f, d - 1.6f), new Vector3(0.16f, 3.0f, 2.8f), pal.Metal, true);
            Box(vault, "SafeDeposit", new Vector3(vaultX, 1.1f, d - 0.7f), new Vector3(1.8f, 2.2f, 0.4f), pal.Metal, true);
            Box(vault, "CashCart", new Vector3(vaultX - 0.4f, 0.4f, d - 1.8f), new Vector3(0.7f, 0.8f, 0.5f), pal.Accent, true);

            var vaultClear = new GameObject("ClearZone_Vault");
            vaultClear.transform.SetParent(root, false);
            vaultClear.transform.localPosition = new Vector3(vaultX, 0f, vaultDoorZ + 0.75f);

            if (size == LAInteriorSize.L)
            {
                Box(lobby, "Mezzanine", new Vector3(0f, 3.7f, d * 0.72f), new Vector3(w - 1.2f, 0.16f, 6f), pal.Trim, false);
                Box(lobby, "Column_L", new Vector3(-3.2f, 3.6f, 6f), new Vector3(0.45f, 7.2f, 0.45f), pal.Trim, true);
                Box(lobby, "Column_R", new Vector3(3.2f, 3.6f, 6f), new Vector3(0.45f, 7.2f, 0.45f), pal.Trim, true);
            }

            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/cash-register.fbx", "TellerRegister",
                new Vector3(counterW * 0.25f, 1.18f, counterZ), 180f, 0.32f);
            Model(root, "Assets/_Project/Art/ThirdParty/Quaternius_UltimateHouseInterior/FBX/Light_Ceiling1.fbx", "CeilingFixture_A",
                new Vector3(0f, footprint.y > 4f ? 7.1f : 3.55f, d * 0.35f), 0f, 1f);
        }

        private static void DressSyndicate(Transform root, LAInteriorSize size, string variant, Vector3 footprint, Palette pal)
        {
            float w = footprint.x;
            float d = footprint.z;
            float hw = w * 0.5f;
            bool deli = variant == "B";

            var front = Group(root, deli ? "FrontDeli" : "FrontLaundromat");
            var back = Group(root, "Backroom");
            var lounge = Group(root, "CigarLounge");
            var counting = Group(root, "CountingRoom");

            float splitZ = size == LAInteriorSize.S ? 3.6f : size == LAInteriorSize.M ? 6.2f : 9.5f;

            if (deli)
            {
                Box(front, "DeliCounter", new Vector3(0f, 0.55f, 2.15f), new Vector3(w - 2.8f, 1.1f, 0.7f), pal.Counter, true);
                Box(front, "DeliGlass", new Vector3(0f, 1.35f, 1.85f), new Vector3(w - 3.0f, 0.5f, 0.08f), pal.Glass, false);
                Box(front, "DeliCase", new Vector3(hw - 0.7f, 0.7f, 2.4f), new Vector3(0.7f, 1.4f, 1.6f), pal.Metal, true);
                Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/cash-register.fbx", "DeliRegister",
                    new Vector3(0.7f, 1.12f, 2.15f), 180f, 0.32f);
            }
            else
            {
                int machines = size == LAInteriorSize.S ? 2 : size == LAInteriorSize.M ? 4 : 6;
                for (int i = 0; i < machines; i++)
                {
                    float x = (i % 2 == 0) ? -hw + 0.7f : hw - 0.7f;
                    float z = 2.0f + (i / 2) * 0.95f;
                    Cyl(front, "Washer_" + i, new Vector3(x, 0.55f, z), new Vector3(0.7f, 0.55f, 0.7f), pal.Metal, true);
                    Box(front, "WasherDoor_" + i, new Vector3(x + (x < 0 ? 0.32f : -0.32f), 0.55f, z), new Vector3(0.06f, 0.4f, 0.4f), pal.Glass, false);
                }
                Box(front, "FoldingTable", new Vector3(0f, 0.45f, 2.3f), new Vector3(1.4f, 0.9f, 0.7f), pal.Wood, true);
            }

            var counterAnchor = new GameObject("CounterAnchor");
            counterAnchor.transform.SetParent(root, false);
            counterAnchor.transform.localPosition = new Vector3(0f, 0f, 2.15f);

            // Hidden back door sits on the partition, offset from the aisle so the
            // storefront reads as a normal shop. +Z still points into the backroom.
            float hiddenX = hw - 1.6f;
            AddSecondarySocket(root, "DoorSocket_Hidden", new Vector3(hiddenX, 0f, splitZ), 0f);
            Box(front, "Partition", new Vector3(-0.7f, 1.8f, splitZ), new Vector3(w - 2.6f, 3.6f, 0.16f), pal.Wall, true);
            Box(front, "HiddenDoorLeaf", new Vector3(hiddenX, 1.4f, splitZ + 0.04f), new Vector3(1.1f, 2.8f, 0.08f), pal.Wood, false);
            Model(root, "Assets/_Project/Art/ThirdParty/Kenney_MiniShop/FBX/shelf-boxes.fbx", "FrontShelf",
                new Vector3(-hw + 0.7f, 0f, splitZ - 0.55f), 90f, 1f);

            int tables = size == LAInteriorSize.S ? 1 : size == LAInteriorSize.M ? 2 : 3;
            for (int i = 0; i < tables; i++)
            {
                float z = splitZ + 1.8f + i * 2.2f;
                Cyl(back, "CardTable_" + i, new Vector3(-0.4f, 0.38f, z), new Vector3(1.3f, 0.08f, 1.3f), pal.Felt, true);
                Cyl(back, "CardPedestal_" + i, new Vector3(-0.4f, 0.2f, z), new Vector3(0.18f, 0.2f, 0.18f), pal.Wood, true);
                Prop(back, "CardChairA_" + i, new Vector3(-0.4f, 0.28f, z - 0.85f), new Vector3(0.45f, 0.56f, 0.45f), pal.Seat, true);
                Prop(back, "CardChairB_" + i, new Vector3(-0.4f, 0.28f, z + 0.85f), new Vector3(0.45f, 0.56f, 0.45f), pal.Seat, true);
            }

            float countX = -hw + 1.5f;
            Box(counting, "CountTable", new Vector3(countX, 0.4f, d - 2.4f), new Vector3(1.6f, 0.8f, 0.8f), pal.Wood, true);
            Box(counting, "CashStack_A", new Vector3(countX - 0.3f, 0.86f, d - 2.4f), new Vector3(0.28f, 0.08f, 0.16f), pal.Accent, false);
            Box(counting, "CashStack_B", new Vector3(countX + 0.25f, 0.86f, d - 2.35f), new Vector3(0.28f, 0.1f, 0.16f), pal.Accent, false);
            Box(counting, "Safe", new Vector3(countX, 0.7f, d - 0.7f), new Vector3(0.9f, 1.4f, 0.7f), pal.Metal, true);
            Cyl(counting, "SafeDial", new Vector3(countX, 0.85f, d - 1.08f), new Vector3(0.18f, 0.04f, 0.18f), pal.Trim, false);

            float loungeX = hw - 1.6f;
            Box(lounge, "LoungeSofa", new Vector3(loungeX, 0.32f, d - 2.6f), new Vector3(1.8f, 0.64f, 0.7f), pal.Seat, true);
            Cyl(lounge, "LoungeTable", new Vector3(loungeX, 0.28f, d - 3.5f), new Vector3(0.7f, 0.08f, 0.7f), pal.Wood, true);
            Box(lounge, "CigarHumidor", new Vector3(loungeX, 0.7f, d - 0.6f), new Vector3(0.8f, 1.4f, 0.4f), pal.Wood, true);
            Box(lounge, "AshtrayStand", new Vector3(loungeX - 0.7f, 0.45f, d - 3.5f), new Vector3(0.18f, 0.9f, 0.18f), pal.Trim, true);

            AddSecondarySocket(root, "DoorSocket_Alley", new Vector3(0f, 0f, d), 0f);
            Box(back, "AlleyDoorLeaf", new Vector3(0f, 1.4f, d - 0.08f), new Vector3(1.1f, 2.8f, 0.08f), pal.Metal, false);

            if (size == LAInteriorSize.L)
            {
                Box(lounge, "LoftRail", new Vector3(0f, 3.7f, d * 0.7f), new Vector3(w - 1.4f, 0.12f, 0.12f), pal.Trim, false);
            }
        }

        private static void CapLights(Transform root, LAInteriorSize size, Palette pal)
        {
            int count = size == LAInteriorSize.S ? 2 : size == LAInteriorSize.M ? 3 : 4;
            var lights = Group(root, "Lights");
            float d = root.Find("Shell/Floor").localScale.z;
            float h = root.Find("Shell/Ceiling").localPosition.y - 0.2f;
            for (int i = 0; i < count; i++)
            {
                float z = d * (i + 1) / (count + 1);
                var go = new GameObject("FillLight_" + i);
                go.transform.SetParent(lights, false);
                go.transform.localPosition = new Vector3(0f, h - 0.4f, z);
                var light = go.AddComponent<Light>();
                light.type = LightType.Point;
                light.color = pal.LightColor;
                light.intensity = 4.5f;
                light.range = size == LAInteriorSize.L ? 12f : 8f;
                light.shadows = LightShadows.None;
                light.lightmapBakeType = LightmapBakeType.Realtime;
            }
        }

        private static Transform Group(Transform parent, string name)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go.transform;
        }

        private static void Prop(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            var lod = new GameObject(name);
            lod.transform.SetParent(parent, false);
            lod.transform.localPosition = pos;
            GameObject lod0 = Box(lod.transform, "LOD0", Vector3.zero, scale, mat, collider);
            GameObject lod1 = Box(lod.transform, "LOD1", Vector3.zero, scale * 0.92f, mat, false);
            var group = lod.AddComponent<LODGroup>();
            group.SetLODs(new[]
            {
                new LOD(0.18f, lod0.GetComponentsInChildren<Renderer>()),
                new LOD(0.04f, lod1.GetComponentsInChildren<Renderer>())
            });
            group.RecalculateBounds();
        }

        private static GameObject Box(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            go.isStatic = true;
            GameObjectUtility.SetStaticEditorFlags(go, (StaticEditorFlags)StaticFlags);
            var renderer = go.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = mat;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            if (!collider)
            {
                Collider c = go.GetComponent<Collider>();
                if (c != null)
                    UnityEngine.Object.DestroyImmediate(c);
            }
            return go;
        }

        private static void Cyl(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat, bool collider)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            go.transform.localScale = scale;
            go.isStatic = true;
            GameObjectUtility.SetStaticEditorFlags(go, (StaticEditorFlags)StaticFlags);
            go.GetComponent<MeshRenderer>().sharedMaterial = mat;
            if (!collider)
            {
                Collider c = go.GetComponent<Collider>();
                if (c != null)
                    UnityEngine.Object.DestroyImmediate(c);
            }
        }

        private static void Model(Transform parent, string path, string name, Vector3 pos, float yaw, float scale)
        {
            GameObject asset = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (asset == null)
                return;
            GameObject inst = (GameObject)PrefabUtility.InstantiatePrefab(asset, parent);
            inst.name = name;
            inst.transform.localPosition = pos;
            inst.transform.localRotation = Quaternion.Euler(-90f, yaw, 0f);
            inst.transform.localScale = Vector3.one * scale;
        }

        private struct Palette
        {
            public Material Wall, Floor, Ceiling, Trim, Counter, Metal, Glass, Wood, Seat, Accent, Felt;
            public Color LightColor;

            public static Palette For(LAInteriorCategory category, string variant)
            {
                var p = new Palette();
                p.Ceiling = Load("Assets/_Project/Interiors/Materials/M_Ceiling.mat");
                p.Glass = Load("Assets/_Project/Interiors/Materials/M_Pawn_Glass.mat");
                p.Metal = Load("Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Aluminum_Brushed.mat");
                p.Wood = Load("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
                p.Felt = Load("Assets/_Project/Interiors/Materials/M_Casino_Felt.mat");
                if (category == LAInteriorCategory.Bank)
                {
                    bool modern = variant == "B";
                    p.Wall = Load(modern
                        ? "Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Stucco_Cream.mat"
                        : "Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Stucco_White.mat");
                    p.Floor = Load(modern
                        ? "Assets/_Project/Art/FabioPbrWeathered/Materials/M_Pbr_Concrete_Board.mat"
                        : "Assets/_Project/Art/Materials/MAT_Downtown_InteriorLit.mat");
                    p.Trim = Load("Assets/_Project/Interiors/Materials/M_Casino_Gold.mat");
                    p.Counter = Load("Assets/_Project/Interiors/Materials/M_Casino_Wood.mat");
                    p.Seat = Load("Assets/_Project/Interiors/Materials/M_Lounge_Velvet.mat");
                    p.Accent = Load("Assets/_Project/Interiors/Materials/M_Casino_Gold.mat");
                    p.LightColor = new Color(1f, 0.95f, 0.85f);
                }
                else
                {
                    bool deli = variant == "B";
                    p.Wall = Load(deli
                        ? "Assets/_Project/Interiors/Materials/M_Pawn_Wall.mat"
                        : "Assets/_Project/Interiors/Materials/M_Diner_Wall.mat");
                    p.Floor = Load(deli
                        ? "Assets/_Project/Interiors/Materials/M_Pawn_Floor.mat"
                        : "Assets/_Project/Interiors/Materials/M_Diner_Floor.mat");
                    p.Trim = Load(deli
                        ? "Assets/_Project/Interiors/Materials/M_Diner_Trim.mat"
                        : "Assets/_Project/Interiors/Materials/M_Chrome.mat");
                    p.Counter = Load("Assets/_Project/Interiors/Materials/M_Diner_Cream.mat");
                    p.Seat = Load("Assets/_Project/Interiors/Materials/M_Lounge_Velvet.mat");
                    p.Accent = Load("Assets/_Project/Interiors/Materials/M_Casino_Chip.mat");
                    p.LightColor = deli ? new Color(1f, 0.9f, 0.75f) : new Color(0.85f, 0.92f, 1f);
                }

                return p;
            }

            private static Material Load(string path)
            {
                Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (mat == null)
                    mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/_Project/Art/Materials/MAT_Art_Fallback.mat");
                return mat;
            }
        }
    }
}
