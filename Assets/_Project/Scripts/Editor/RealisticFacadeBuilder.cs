using System.Collections.Generic;
using System.IO;
using Gabagool.Art;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Builds the realistic facade material library from the CC0 textures installed in
/// Assets/_Project/Art/ThirdParty/ambientCG and PolyHaven.
/// Menu: Gabagool > Art > Build Realistic Facade Materials
/// Batch: -executeMethod RealisticFacadeBuilder.BuildBatch
/// Only writes inside Assets/_Project/Art/Realistic.
/// </summary>
public static class RealisticFacadeBuilder
{
    const string Root = "Assets/_Project/Art/Realistic";
    const string MatDir = Root + "/Materials";
    const string ResDir = Root + "/Resources";
    const string ShaderName = "Gabagool/Realistic Facade";
    const string Acg = "Assets/_Project/Art/ThirdParty/ambientCG/";
    const string Ph = "Assets/_Project/Art/ThirdParty/PolyHaven/";

    class TexSet
    {
        public string color, normal, mask, emission;
        public TexSet(string folder, string name)
        {
            color = folder + name + "_Color.jpg";
            normal = folder + name + "_Normal.jpg";
            mask = folder + name + "_Mask.png";
            string e = folder + name + "_Emission.jpg";
            emission = File.Exists(e) ? e : null;
        }
    }

    [MenuItem("Gabagool/Art/Build Realistic Facade Materials")]
    public static void BuildMenu()
    {
        Build();
        EditorUtility.DisplayDialog("Realistic facades", "Facade material library built in " + Root, "OK");
    }

    public static void BuildBatch()
    {
        Build();
        Debug.Log("[RealisticFacadeBuilder] done");
    }

    static void EnsureFolder(string path)
    {
        if (AssetDatabase.IsValidFolder(path)) return;
        string parent = Path.GetDirectoryName(path).Replace('\\', '/');
        EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
    }

    static void SetupImports()
    {
        var roots = new[] { "Assets/_Project/Art/ThirdParty/ambientCG", "Assets/_Project/Art/ThirdParty/PolyHaven" };
        foreach (var r in roots)
        {
            if (!Directory.Exists(r)) continue;
            foreach (var f in Directory.GetFiles(r, "*.*", SearchOption.AllDirectories))
            {
                string p = f.Replace('\\', '/');
                if (!(p.EndsWith(".jpg") || p.EndsWith(".png"))) continue;
                var ti = AssetImporter.GetAtPath(p) as TextureImporter;
                if (ti == null) continue;
                bool changed = false;
                if (p.EndsWith("_Normal.jpg"))
                {
                    if (ti.textureType != TextureImporterType.NormalMap) { ti.textureType = TextureImporterType.NormalMap; changed = true; }
                }
                else if (p.EndsWith("_Mask.png"))
                {
                    if (ti.sRGBTexture) { ti.sRGBTexture = false; changed = true; }
                }
                if (ti.wrapMode != TextureWrapMode.Repeat) { ti.wrapMode = TextureWrapMode.Repeat; changed = true; }
                if (ti.maxTextureSize != 2048) { ti.maxTextureSize = 2048; changed = true; }
                if (ti.anisoLevel < 4) { ti.anisoLevel = 4; changed = true; }
                if (changed) ti.SaveAndReimport();
            }
        }
    }

    static Texture2D Load(string p) => string.IsNullOrEmpty(p) ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(p);

    static Material Make(string name, TexSet wall, TexSet roof, float tileX, float tileY, bool photo,
        Color tint, bool storefront = false, bool procWindows = false, float smoothness = 1f, float glassBoost = 0f,
        float glow = 0.6f)
    {
        var shader = Shader.Find(ShaderName);
        string path = MatDir + "/" + name + ".mat";
        var m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null)
        {
            m = new Material(shader);
            AssetDatabase.CreateAsset(m, path);
        }
        m.shader = shader;
        m.SetTexture("_BaseMap", Load(wall.color));
        m.SetTexture("_BumpMap", Load(wall.normal));
        m.SetTexture("_MaskMap", Load(wall.mask));
        m.SetColor("_BaseColor", tint);
        m.SetVector("_TileMeters", new Vector4(tileX, tileY, 0, 0));
        m.SetFloat("_FacadePhoto", photo ? 1f : 0f);
        m.SetFloat("_Smoothness", smoothness);
        m.SetFloat("_GlassBoost", glassBoost);
        m.SetFloat("_WindowGlow", glow);
        m.SetFloat("_BumpScale", 1f);
        if (wall.emission != null)
        {
            m.SetTexture("_EmissionMap", Load(wall.emission));
            m.SetFloat("_EmissionFromMap", 1f);
        }
        else m.SetFloat("_EmissionFromMap", 0f);

        if (roof != null)
        {
            m.SetTexture("_RoofMap", Load(roof.color));
            m.SetTexture("_RoofBumpMap", Load(roof.normal));
            m.SetTexture("_RoofMaskMap", Load(roof.mask));
            m.SetFloat("_RoofBlend", 1f);
            m.SetFloat("_RoofTileMeters", 3f);
            m.SetColor("_RoofColor", new Color(0.85f, 0.85f, 0.85f));
        }
        m.SetFloat("_Storefront", storefront ? 1f : 0f);
        m.SetFloat("_StorefrontHeight", 4.2f);
        m.SetFloat("_StorefrontBase", 0.15f);
        m.SetFloat("_ProcWindows", procWindows ? 1f : 0f);
        m.SetFloat("_ProcStart", storefront ? 4.4f : 0.9f);
        m.enableInstancing = true;
        EditorUtility.SetDirty(m);
        return m;
    }

    public static void Build()
    {
        EnsureFolder(MatDir);
        EnsureFolder(ResDir);
        AssetDatabase.Refresh();
        SetupImports();

        var roof = new TexSet(Acg + "Gravel022/", "Gravel022");

        // Photo facades. Tile size in metres chosen so each floor of windows is about 3.2-3.6 m tall.
        var f001 = new TexSet(Acg + "Facade001/", "Facade001");
        var f006 = new TexSet(Acg + "Facade006/", "Facade006");
        var f017 = new TexSet(Acg + "Facade017/", "Facade017");
        var f018 = new TexSet(Acg + "Facade018A/", "Facade018A");
        var f019 = new TexSet(Acg + "Facade019A/", "Facade019A");
        var f020 = new TexSet(Acg + "Facade020A/", "Facade020A");
        var f021a = new TexSet(Acg + "Facade021A/", "Facade021A");
        var f021b = new TexSet(Acg + "Facade021B/", "Facade021B");
        var f022 = new TexSet(Acg + "Facade022A/", "Facade022A");
        var f023 = new TexSet(Acg + "Facade023A/", "Facade023A");
        var f024 = new TexSet(Acg + "Facade024A/", "Facade024A");
        var f025 = new TexSet(Acg + "Facade025A/", "Facade025A");

        var brick059 = new TexSet(Acg + "Bricks059/", "Bricks059");
        var brick085 = new TexSet(Acg + "Bricks085/", "Bricks085");
        var concrete = new TexSet(Acg + "Concrete034/", "Concrete034");
        var plaster = new TexSet(Acg + "Plaster001/", "Plaster001");
        var metal = new TexSet(Acg + "Metal032/", "Metal032");
        var stucco = new TexSet(Ph + "white_stucco/", "white_stucco");
        var paintedPlaster = new TexSet(Ph + "painted_plaster_wall/", "painted_plaster_wall");
        var beige = new TexSet(Ph + "beige_wall_001/", "beige_wall_001");
        var concreteWall = new TexSet(Ph + "concrete_wall_004/", "concrete_wall_004");

        var lib = AssetDatabase.LoadAssetAtPath<RealisticFacadeLibrary>(ResDir + "/RealisticFacadeLibrary.asset");
        if (lib == null)
        {
            lib = ScriptableObject.CreateInstance<RealisticFacadeLibrary>();
            AssetDatabase.CreateAsset(lib, ResDir + "/RealisticFacadeLibrary.asset");
        }

        Color white = Color.white;
        lib.glassTowers = new[]
        {
            Make("MAT_RF_Tower_GlassDark", f001, roof, 32f, 34f, true, white, glassBoost: 0.3f, glow: 0.8f),
            Make("MAT_RF_Tower_GlassBanded", f006, roof, 26f, 28f, true, white, glassBoost: 0.3f, glow: 0.8f),
            Make("MAT_RF_Tower_NightGlass", f017, roof, 36f, 40f, true, white, glassBoost: 0.25f, glow: 0.8f),
        };
        lib.windowGrid = new[]
        {
            Make("MAT_RF_Grid_Concrete", f018, roof, 20f, 20f, true, white),
            Make("MAT_RF_Grid_ConcreteWarm", f019, roof, 20f, 20f, true, white),
            Make("MAT_RF_Grid_PanelDark", f021a, roof, 40f, 40f, true, white),
            Make("MAT_RF_Grid_PanelLit", f021b, roof, 40f, 40f, true, white),
            Make("MAT_RF_Grid_Beige", f022, roof, 38f, 40f, true, white),
            Make("MAT_RF_Grid_Tan", f023, roof, 36f, 38f, true, white),
            Make("MAT_RF_Grid_Grey", f024, roof, 30f, 38f, true, white),
            Make("MAT_RF_Grid_Brown", f025, roof, 38f, 40f, true, white),
        };
        lib.brickDowntown = new[]
        {
            Make("MAT_RF_Brick_FacadeWindows", f020, roof, 20f, 20f, true, white),
            Make("MAT_RF_Brick_Red", brick059, roof, 2.2f, 2.2f, false, white, procWindows: true),
            Make("MAT_RF_Brick_RedDark", brick085, roof, 2.2f, 2.2f, false, white, procWindows: true),
        };
        lib.stuccoVegas = new[]
        {
            Make("MAT_RF_Stucco_White", stucco, roof, 3f, 3f, false, new Color(1f, 0.97f, 0.92f), procWindows: true),
            Make("MAT_RF_Stucco_Sand", beige, roof, 3f, 3f, false, new Color(1f, 0.9f, 0.75f), procWindows: true),
            Make("MAT_RF_Stucco_Pink", paintedPlaster, roof, 3f, 3f, false, new Color(1f, 0.72f, 0.66f), procWindows: true),
            Make("MAT_RF_Stucco_Teal", plaster, roof, 3f, 3f, false, new Color(0.62f, 0.85f, 0.82f), procWindows: true),
            Make("MAT_RF_Stucco_Cream", plaster, roof, 3f, 3f, false, new Color(1f, 0.93f, 0.72f), procWindows: true),
            Make("MAT_RF_Concrete_Panel", concreteWall, roof, 4f, 4f, false, white, procWindows: true),
            Make("MAT_RF_Concrete_Smooth", concrete, roof, 3f, 3f, false, white, procWindows: true),
        };
        lib.storefronts = new[]
        {
            Make("MAT_RF_Store_Brick", f020, roof, 20f, 20f, true, white, storefront: true),
            Make("MAT_RF_Store_BrickRed", brick059, roof, 2.2f, 2.2f, false, white, storefront: true, procWindows: true),
            Make("MAT_RF_Store_StuccoWhite", stucco, roof, 3f, 3f, false, new Color(1f, 0.97f, 0.92f), storefront: true, procWindows: true),
            Make("MAT_RF_Store_StuccoSand", beige, roof, 3f, 3f, false, new Color(1f, 0.9f, 0.75f), storefront: true, procWindows: true),
            Make("MAT_RF_Store_StuccoPink", paintedPlaster, roof, 3f, 3f, false, new Color(1f, 0.72f, 0.66f), storefront: true, procWindows: true),
            Make("MAT_RF_Store_GridBeige", f022, roof, 38f, 40f, true, white, storefront: true),
            Make("MAT_RF_Store_GridTan", f023, roof, 36f, 38f, true, white, storefront: true),
            Make("MAT_RF_Store_Concrete", f018, roof, 20f, 20f, true, white, storefront: true),
        };

        // Roof-only material: same shader, roof texture on every face.
        var roofMat = Make("MAT_RF_Roof_Gravel", roof, roof, 3f, 3f, false, new Color(0.85f, 0.85f, 0.85f));
        roofMat.SetFloat("_RoofBlend", 1f);
        lib.roof = roofMat;

        var metalMat = Make("MAT_RF_Metal_Brushed", metal, null, 2f, 2f, false, white, smoothness: 1f);
        metalMat.SetFloat("_Metallic", 0.8f);
        metalMat.SetFloat("_RoofBlend", 0f);
        lib.metal = metalMat;

        EditorUtility.SetDirty(lib);
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();
        Debug.Log("[RealisticFacadeBuilder] library built: towers " + lib.glassTowers.Length + ", grid " + lib.windowGrid.Length +
                  ", brick " + lib.brickDowntown.Length + ", stucco " + lib.stuccoVegas.Length + ", storefronts " + lib.storefronts.Length);
    }
}
