using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    public static class LaSetBAssets
    {
        public const string Root = "Assets/_Project/Landmarks/LA/SetB";
        public const string MaterialsFolder = Root + "/Materials";
        public const string MeshesFolder = Root + "/Meshes";
        public const string PrefabsFolder = Root + "/Prefabs";
        public const string KitFolder = PrefabsFolder + "/Kit";
        public const string TexturesFolder = Root + "/Textures";
        public const string AtlasPath = TexturesFolder + "/T_LA_SetB_Atlas.png";
        public const string AtlasMatPath = MaterialsFolder + "/M_LA_SetB_Atlas.mat";
        public const string GlassMatPath = MaterialsFolder + "/M_LA_SetB_Glass.mat";
        public const string NeonMatPath = MaterialsFolder + "/M_LA_SetB_Neon.mat";

        static readonly Color[] Palette =
        {
            new Color(0.72f, 0.70f, 0.66f),
            new Color(0.93f, 0.93f, 0.91f),
            new Color(0.55f, 0.38f, 0.22f),
            new Color(0.18f, 0.18f, 0.19f),
            new Color(0.28f, 0.48f, 0.22f),
            new Color(0.62f, 0.46f, 0.28f),
            new Color(0.18f, 0.38f, 0.72f),
            new Color(0.72f, 0.16f, 0.16f),
            new Color(0.55f, 0.57f, 0.60f),
            new Color(0.45f, 0.62f, 0.72f),
            new Color(0.82f, 0.68f, 0.28f),
            new Color(0.95f, 0.35f, 0.55f),
            new Color(0.42f, 0.32f, 0.20f),
            new Color(0.22f, 0.46f, 0.18f),
            new Color(0.86f, 0.78f, 0.58f),
            new Color(0.12f, 0.12f, 0.13f)
        };

        public static void EnsureFolders()
        {
            EnsureFolder(Root);
            EnsureFolder(MaterialsFolder);
            EnsureFolder(MeshesFolder);
            EnsureFolder(PrefabsFolder);
            EnsureFolder(KitFolder);
            EnsureFolder(TexturesFolder);
            EnsureFolder(Root + "/Editor");
            EnsureFolder(Root + "/Runtime");
        }

        public static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path))
            {
                return;
            }

            string parent = Path.GetDirectoryName(path)?.Replace('\\', '/');
            string name = Path.GetFileName(path);
            if (!string.IsNullOrEmpty(parent) && !AssetDatabase.IsValidFolder(parent))
            {
                EnsureFolder(parent);
            }

            AssetDatabase.CreateFolder(parent, name);
        }

        public static Material[] BuildMaterials()
        {
            EnsureFolders();
            WriteAtlas();
            Material atlas = CreateLit(AtlasMatPath, Color.white, 0.05f, 0.28f, false, false);
            atlas.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath));
            atlas.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(AtlasPath));
            EditorUtility.SetDirty(atlas);

            Material glass = CreateLit(GlassMatPath, new Color(0.45f, 0.62f, 0.72f, 0.55f), 0.05f, 0.85f, true, false);
            Material neon = CreateLit(NeonMatPath, new Color(1f, 0.45f, 0.7f), 0f, 0.4f, false, true);
            neon.SetColor("_EmissionColor", new Color(1.6f, 0.4f, 0.8f));
            EditorUtility.SetDirty(neon);
            AssetDatabase.SaveAssets();
            return new[] { atlas, glass, neon };
        }

        public static Material AtlasMaterial => AssetDatabase.LoadAssetAtPath<Material>(AtlasMatPath);

        public static Mesh SaveMesh(LaSetBMesh builder, string assetName)
        {
            EnsureFolders();
            string path = MeshesFolder + "/" + assetName + ".asset";
            Mesh mesh = builder.ToMesh(assetName);
            Mesh existing = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (existing != null)
            {
                existing.Clear();
                EditorUtility.CopySerialized(mesh, existing);
                existing.name = assetName;
                EditorUtility.SetDirty(existing);
                Object.DestroyImmediate(mesh);
                return existing;
            }

            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        public static GameObject CreateLodChild(Transform parent, string name, Mesh mesh, Material[] materials)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = materials;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            GameObjectUtility.SetStaticEditorFlags(go, LandmarkStaticFlags);
            return go;
        }

        public static Material[] MaterialsFor(LaSetBMesh builder, Material atlas, Material glass, Material neon)
        {
            int[] used = builder.UsedSlots();
            var mats = new Material[Mathf.Max(1, used.Length)];
            for (int i = 0; i < used.Length; i++)
            {
                if (used[i] == LaSetBSlots.Glass)
                {
                    mats[i] = glass;
                }
                else if (used[i] == LaSetBSlots.Neon)
                {
                    mats[i] = neon;
                }
                else
                {
                    mats[i] = atlas;
                }
            }

            if (used.Length == 0)
            {
                mats[0] = atlas;
            }

            return mats;
        }

        public static LODGroup AddLodGroup(GameObject root, Renderer[] lod0, Renderer[] lod1, Renderer[] lod2)
        {
            LODGroup group = root.GetComponent<LODGroup>() ?? root.AddComponent<LODGroup>();
            group.fadeMode = LODFadeMode.CrossFade;
            group.animateCrossFading = true;
            group.SetLODs(new[]
            {
                new LOD(0.28f, lod0),
                new LOD(0.10f, lod1),
                new LOD(0.02f, lod2)
            });
            group.RecalculateBounds();
            return group;
        }

        public static BoxCollider AddBoxCollider(GameObject root, Vector3 center, Vector3 size)
        {
            var col = root.AddComponent<BoxCollider>();
            col.center = center;
            col.size = size;
            return col;
        }

        public static readonly StaticEditorFlags LandmarkStaticFlags =
            StaticEditorFlags.ContributeGI |
            StaticEditorFlags.OccluderStatic |
            StaticEditorFlags.BatchingStatic |
            StaticEditorFlags.OccludeeStatic |
            StaticEditorFlags.ReflectionProbeStatic;

        static Material CreateLit(string path, Color color, float metallic, float smoothness, bool transparent, bool emission)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
            {
                shader = Shader.Find("Standard");
            }

            Material mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat == null)
            {
                mat = new Material(shader);
                AssetDatabase.CreateAsset(mat, path);
            }
            else
            {
                mat.shader = shader;
            }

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

            if (emission)
            {
                mat.EnableKeyword("_EMISSION");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            }

            EditorUtility.SetDirty(mat);
            return mat;
        }

        static void WriteAtlas()
        {
            const int size = 256;
            const int cells = 4;
            int cell = size / cells;
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false);
            for (int slot = 0; slot < 16; slot++)
            {
                int cx = slot % cells;
                int cy = slot / cells;
                Color c = Palette[slot];
                for (int y = 0; y < cell; y++)
                {
                    for (int x = 0; x < cell; x++)
                    {
                        float n = ((x * 13 + y * 7 + slot * 3) % 11) / 80f;
                        Color p = c * (0.94f + n);
                        p.a = 1f;
                        tex.SetPixel(cx * cell + x, cy * cell + y, p);
                    }
                }
            }

            tex.Apply();
            File.WriteAllBytes(AtlasPath, tex.EncodeToPNG());
            Object.DestroyImmediate(tex);
            AssetDatabase.ImportAsset(AtlasPath);
            var importer = AssetImporter.GetAtPath(AtlasPath) as TextureImporter;
            if (importer != null)
            {
                importer.sRGBTexture = true;
                importer.mipmapEnabled = true;
                importer.streamingMipmaps = true;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.filterMode = FilterMode.Bilinear;
                importer.maxTextureSize = 256;
                importer.SaveAndReimport();
            }
        }
    }
}
