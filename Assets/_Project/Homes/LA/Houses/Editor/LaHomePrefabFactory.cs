#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Homes.LA.Editor
{
    public static class LaHomePrefabFactory
    {
        public const string HousesRoot = "Assets/_Project/Homes/LA/Houses";
        public const string MatFolder = HousesRoot + "/Materials";
        public const string MeshFolder = HousesRoot + "/Meshes";
        public const string PrefabFolder = HousesRoot + "/Prefabs";
        public const string DefFolder = HousesRoot + "/Definitions";

        static readonly StaticEditorFlags StructureFlags =
            StaticEditorFlags.BatchingStatic |
            StaticEditorFlags.ContributeGI |
            StaticEditorFlags.ReflectionProbeStatic;

        public static Material[] LoadOrCreateMaterials()
        {
            EnsureFolder(MatFolder);
            Shader lit = Shader.Find("Universal Render Pipeline/Lit");
            if (lit == null)
                lit = Shader.Find("Universal Render Pipeline/Simple Lit");
            if (lit == null)
                throw new System.InvalidOperationException("URP Lit shader not found.");

            return new[]
            {
                Mat("M_LAHouse_Wall", lit, new Color(0.93f, 0.90f, 0.82f), 0.05f, 0.28f),
                Mat("M_LAHouse_Trim", lit, new Color(0.45f, 0.32f, 0.22f), 0.02f, 0.35f),
                Mat("M_LAHouse_Roof", lit, new Color(0.55f, 0.26f, 0.18f), 0.04f, 0.22f),
                Mat("M_LAHouse_Glass", lit, new Color(0.45f, 0.62f, 0.72f, 0.55f), 0.05f, 0.85f, true),
                Mat("M_LAHouse_Floor", lit, new Color(0.55f, 0.42f, 0.30f), 0.02f, 0.4f),
                Mat("M_LAHouse_InteriorWall", lit, new Color(0.93f, 0.91f, 0.86f), 0.0f, 0.25f),
                Mat("M_LAHouse_Accent", lit, new Color(0.38f, 0.28f, 0.20f), 0.08f, 0.32f),
                Mat("M_LAHouse_Water", lit, new Color(0.18f, 0.42f, 0.55f, 0.7f), 0.1f, 0.9f, true),
                Mat("M_LAHouse_Yard", lit, new Color(0.42f, 0.50f, 0.32f), 0.0f, 0.18f),
                Mat("M_LAHouse_Furniture", lit, new Color(0.50f, 0.38f, 0.30f), 0.02f, 0.3f)
            };
        }

        public static GameObject BuildPrefab(
            string homeId,
            LaHomeMeshBuilder.BuiltMeshes built,
            Material[] mats,
            LaHomeDefinition definition)
        {
            EnsureFolder(MeshFolder);
            EnsureFolder(PrefabFolder);

            Mesh lod0 = SaveMesh(built.lod0, MeshFolder + "/" + homeId + "_LOD0.asset");
            Mesh lod1 = SaveMesh(built.lod1, MeshFolder + "/" + homeId + "_LOD1.asset");
            Mesh lod2 = SaveMesh(built.lod2, MeshFolder + "/" + homeId + "_LOD2.asset");
            Mesh interiorMesh = SaveMesh(built.interior, MeshFolder + "/" + homeId + "_Interior.asset");

            var root = new GameObject(homeId);
            root.transform.position = Vector3.zero;

            var instance = root.AddComponent<LaHomeInstance>();
            var tint = root.AddComponent<LaHomeTint>();
            var culler = root.AddComponent<LaHomeInteriorCuller>();

            var exterior = new GameObject("Exterior");
            exterior.transform.SetParent(root.transform, false);
            var lodGroup = exterior.AddComponent<LODGroup>();

            Renderer r0 = MakeMeshObject("LOD0", exterior.transform, lod0, mats, built.lod0Slots, true);
            Renderer r1 = MakeMeshObject("LOD1", exterior.transform, lod1, mats, built.lod1Slots, true);
            Renderer r2 = MakeMeshObject("LOD2", exterior.transform, lod2, mats, built.lod2Slots, true);
            lodGroup.SetLODs(new[]
            {
                new LOD(0.28f, new[] { r0 }),
                new LOD(0.10f, new[] { r1 }),
                new LOD(0.02f, new[] { r2 })
            });
            lodGroup.fadeMode = LODFadeMode.CrossFade;
            lodGroup.RecalculateBounds();

            AddStructureColliders(root.transform, built.houseSize);

            var interior = new GameObject("Interior");
            interior.transform.SetParent(root.transform, false);
            MakeMeshObject("InteriorMesh", interior.transform, interiorMesh, mats, built.interiorSlots, false);
            AddInteriorColliders(interior.transform, built.houseSize);
            interior.SetActive(false);

            var entryGo = new GameObject("Entry_FrontDoor");
            entryGo.transform.SetParent(root.transform, false);
            entryGo.transform.localPosition = built.entryLocal;
            entryGo.transform.localRotation = Quaternion.LookRotation(Vector3.back, Vector3.up);
            var entry = entryGo.AddComponent<LaHomeEntryMarker>();
            entry.markerId = "front_door";
            entry.doorWidthMeters = LaHomeIds.FrontDoorWidthMeters;
            entry.doorHeightMeters = LaHomeIds.FrontDoorHeightMeters;
            entry.isPrimaryEntry = true;

            var lotGo = new GameObject("LotFootprint");
            lotGo.transform.SetParent(root.transform, false);
            var lot = lotGo.AddComponent<LaHomeLotMarker>();
            lot.widthMeters = built.lotSize.x;
            lot.depthMeters = built.lotSize.y;

            instance.definition = definition;
            instance.homeId = definition.homeId;
            instance.style = definition.style;
            instance.kind = definition.kind;
            instance.bedrooms = definition.bedrooms;
            instance.bathrooms = definition.bathrooms;
            instance.squareMeters = definition.squareMeters;
            instance.suggestedBuyPrice = definition.suggestedBuyPrice;
            instance.suggestedMonthlyRent = definition.suggestedMonthlyRent;
            instance.entryMarker = entryGo.transform;
            instance.entry = entry;
            instance.lotFootprintMarker = lotGo.transform;
            instance.lot = lot;
            instance.interiorRoot = interior.transform;
            instance.lotSizeMeters = built.lotSize;
            instance.doorWidthMeters = definition.doorWidthMeters;
            instance.ceilingHeightMeters = definition.ceilingHeightMeters;
            instance.canBuy = true;
            instance.canRent = true;
            instance.rentTiers = definition.rentTiers;

            culler.interiorRoot = interior;
            culler.enableRadiusMeters = 22f;
            culler.disableRadiusMeters = 28f;
            culler.startDisabled = true;

            tint.wallRenderers = CollectBySlot(root, mats[(int)LaHomeMatSlot.Wall]);
            tint.trimRenderers = CollectBySlot(root, mats[(int)LaHomeMatSlot.Trim]);
            tint.roofRenderers = CollectBySlot(root, mats[(int)LaHomeMatSlot.Roof]);
            tint.ApplyPalette(definition.style, definition.variantIndex);

            GameObjectUtility.SetStaticEditorFlags(root, StructureFlags);
            SetStaticRecursive(exterior.transform, StructureFlags);

            string prefabPath = PrefabFolder + "/" + homeId + ".prefab";
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
            Object.DestroyImmediate(root);
            definition.prefab = prefab;
            definition.prefabPath = prefabPath;
            EditorUtility.SetDirty(definition);
            return prefab;
        }

        static Renderer MakeMeshObject(string name, Transform parent, Mesh mesh, Material[] mats, int[] slots, bool shadows)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = go.AddComponent<MeshRenderer>();
            var assigned = new Material[slots.Length];
            for (int i = 0; i < slots.Length; i++)
                assigned[i] = mats[Mathf.Clamp(slots[i], 0, mats.Length - 1)];
            mr.sharedMaterials = assigned;
            mr.shadowCastingMode = shadows ? ShadowCastingMode.On : ShadowCastingMode.Off;
            mr.receiveShadows = true;
            mr.lightProbeUsage = LightProbeUsage.BlendProbes;
            return mr;
        }

        static void AddStructureColliders(Transform root, Vector3 house)
        {
            float w = house.x;
            float d = house.z;
            float h = Mathf.Max(2.8f, house.y);
            float t = LaHomeMeshBuilder.WallT;
            float doorW = LaHomeMeshBuilder.DoorW;
            float doorH = LaHomeMeshBuilder.DoorH;

            Box(root, "Col_Floor", new Vector3(0f, -0.05f, 0f), new Vector3(w, 0.1f, d));
            Box(root, "Col_Back", new Vector3(0f, h * 0.5f, d * 0.5f - t * 0.5f), new Vector3(w, h, t));
            Box(root, "Col_Left", new Vector3(-w * 0.5f + t * 0.5f, h * 0.5f, 0f), new Vector3(t, h, d));
            Box(root, "Col_Right", new Vector3(w * 0.5f - t * 0.5f, h * 0.5f, 0f), new Vector3(t, h, d));
            float side = (w - doorW) * 0.5f;
            Box(root, "Col_FrontL", new Vector3(-w * 0.5f + side * 0.5f, h * 0.5f, -d * 0.5f + t * 0.5f), new Vector3(side, h, t));
            Box(root, "Col_FrontR", new Vector3(w * 0.5f - side * 0.5f, h * 0.5f, -d * 0.5f + t * 0.5f), new Vector3(side, h, t));
            float lintel = Mathf.Max(0.2f, h - doorH);
            Box(root, "Col_Lintel", new Vector3(0f, doorH + lintel * 0.5f, -d * 0.5f + t * 0.5f), new Vector3(doorW, lintel, t));
        }

        static void AddInteriorColliders(Transform interior, Vector3 house)
        {
            Box(interior, "Col_InteriorFloor", new Vector3(0f, 0.03f, 0f), new Vector3(house.x - 0.4f, 0.06f, house.z - 0.4f));
        }

        static void Box(Transform parent, string name, Vector3 pos, Vector3 size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            var col = go.AddComponent<BoxCollider>();
            col.size = size;
            GameObjectUtility.SetStaticEditorFlags(go, StructureFlags);
        }

        static Renderer[] CollectBySlot(GameObject root, Material mat)
        {
            var list = new List<Renderer>();
            foreach (Renderer r in root.GetComponentsInChildren<Renderer>(true))
            {
                Material[] shared = r.sharedMaterials;
                for (int i = 0; i < shared.Length; i++)
                {
                    if (shared[i] == mat)
                    {
                        list.Add(r);
                        break;
                    }
                }
            }

            return list.ToArray();
        }

        static Mesh SaveMesh(Mesh mesh, string path)
        {
            Mesh existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (existing != null)
            {
                EditorUtility.CopySerialized(mesh, existing);
                EditorUtility.SetDirty(existing);
                Object.DestroyImmediate(mesh);
                return existing;
            }

            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        static Material Mat(string name, Shader shader, Color color, float metallic, float smoothness, bool transparent = false)
        {
            string path = MatFolder + "/" + name + ".mat";
            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader) { name = name };
                AssetDatabase.CreateAsset(mat, path);
            }

            mat.shader = shader;
            mat.enableInstancing = true;
            mat.SetColor("_BaseColor", color);
            mat.SetColor("_Color", color);
            mat.SetFloat("_Metallic", metallic);
            mat.SetFloat("_Smoothness", smoothness);
            if (transparent)
            {
                mat.SetFloat("_Surface", 1f);
                mat.SetFloat("_Blend", 0f);
                mat.SetOverrideTag("RenderType", "Transparent");
                mat.renderQueue = 3000;
                mat.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            }
            else
            {
                mat.SetFloat("_Surface", 0f);
                mat.SetOverrideTag("RenderType", "Opaque");
                mat.renderQueue = -1;
                mat.DisableKeyword("_SURFACE_TYPE_TRANSPARENT");
            }

            EditorUtility.SetDirty(mat);
            return mat;
        }

        static void SetStaticRecursive(Transform t, StaticEditorFlags flags)
        {
            GameObjectUtility.SetStaticEditorFlags(t.gameObject, flags);
            for (int i = 0; i < t.childCount; i++)
                SetStaticRecursive(t.GetChild(i), flags);
        }

        public static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path))
                return;
            string[] parts = path.Split('/');
            string cur = parts[0];
            for (int i = 1; i < parts.Length; i++)
            {
                string next = cur + "/" + parts[i];
                if (!AssetDatabase.IsValidFolder(next))
                    AssetDatabase.CreateFolder(cur, parts[i]);
                cur = next;
            }
        }
    }
}
#endif
