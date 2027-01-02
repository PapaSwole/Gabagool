using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Shared URP Lit crowd materials. GPU instancing stays on, and LOD1/LOD2
    /// snap tints onto a small palette so SRP Batcher can keep those draws together.
    /// Close LOD0 keeps the assembler's MaterialPropertyBlock tints for unique looks.
    /// </summary>
    public static class CharacterCrowdMaterials
    {
        public const int PaletteSize = 12;
        private const string BodyPath = "GabagoolCrowdLod/M_CrowdImpostorBody";
        private const string SkinPath = "GabagoolCrowdLod/M_CrowdImpostorSkin";
        private const string HairPath = "GabagoolCrowdLod/M_CrowdImpostorHair";

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private static readonly int ColorId = Shader.PropertyToID("_Color");
        private static Material[] _bodyPalette;
        private static Material[] _skinPalette;
        private static Material[] _hairPalette;
        private static Material _bodyTemplate;
        private static Material _skinTemplate;
        private static Material _hairTemplate;
        private static bool _ready;

        public static void EnsureReady()
        {
            if (_ready)
                return;

            _bodyTemplate = LoadOrCreate(BodyPath, "M_CrowdImpostorBody", new Color(0.28f, 0.34f, 0.48f));
            _skinTemplate = LoadOrCreate(SkinPath, "M_CrowdImpostorSkin", new Color(0.80f, 0.62f, 0.48f));
            _hairTemplate = LoadOrCreate(HairPath, "M_CrowdImpostorHair", new Color(0.12f, 0.09f, 0.07f));
            _bodyPalette = BuildPalette(_bodyTemplate, "Body");
            _skinPalette = BuildPalette(_skinTemplate, "Skin");
            _hairPalette = BuildPalette(_hairTemplate, "Hair");
            _ready = true;
        }

        public static Material Body(Color color)
        {
            EnsureReady();
            return _bodyPalette[PaletteIndex(color)];
        }

        public static Material Skin(Color color)
        {
            EnsureReady();
            return _skinPalette[PaletteIndex(color)];
        }

        public static Material Hair(Color color)
        {
            EnsureReady();
            return _hairPalette[PaletteIndex(color)];
        }

        public static void MakeBatchFriendly(GameObject root, bool snapToPalette, CharacterAppearance look)
        {
            if (root == null)
                return;

            EnsureReady();
            var renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                Renderer renderer = renderers[i];
                if (renderer == null)
                    continue;

                renderer.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                Material[] shared = renderer.sharedMaterials;
                bool changed = false;
                for (int m = 0; m < shared.Length; m++)
                {
                    Material material = shared[m];
                    if (material == null)
                        continue;
                    if (!material.enableInstancing)
                        material.enableInstancing = true;

                    if (snapToPalette && look != null)
                    {
                        Material snapped = PaletteForMaterial(material.name, look);
                        if (snapped != null && snapped != material)
                        {
                            shared[m] = snapped;
                            changed = true;
                        }
                    }
                }

                if (changed)
                    renderer.sharedMaterials = shared;

                if (snapToPalette)
                    renderer.SetPropertyBlock(null);
            }
        }

        public static void RestorePropertyBlocks(GameObject root, CharacterAppearance look)
        {
            if (root == null || look == null)
                return;
            CharacterModularAssembler.ApplyColors(root, look);
        }

        public static int PaletteIndex(Color color)
        {
            Color.RGBToHSV(color, out float h, out float s, out float v);
            int hue = Mathf.Clamp(Mathf.FloorToInt(h * 8f), 0, 7);
            int val = v > 0.45f ? 1 : 0;
            int index = hue + val * 8;
            if (s < 0.12f)
                index = v > 0.55f ? 11 : 10;
            return Mathf.Clamp(index, 0, PaletteSize - 1);
        }

        private static Material PaletteForMaterial(string materialName, CharacterAppearance look)
        {
            string name = materialName ?? string.Empty;
            if (Contains(name, "Skin") || Contains(name, "Face"))
                return Skin(look.Skin);
            if (Contains(name, "Hair") || Contains(name, "Moustache") || Contains(name, "Eyebrow"))
                return Hair(look.Hair);
            if (Contains(name, "Pants") || Contains(name, "Suit") || Contains(name, "Belt"))
                return Body(look.Secondary);
            if (Contains(name, "Tie") || Contains(name, "Accent") || Contains(name, "Gold"))
                return Body(look.HasCompanyTint ? look.CompanyTint : look.Accent);
            return Body(look.Primary);
        }

        private static Material[] BuildPalette(Material template, string label)
        {
            var palette = new Material[PaletteSize];
            for (int i = 0; i < PaletteSize; i++)
            {
                Color color = Swatch(i);
                Material material = new Material(template)
                {
                    name = "M_Crowd" + label + "_" + i,
                    enableInstancing = true
                };
                if (material.HasProperty(BaseColorId))
                    material.SetColor(BaseColorId, color);
                if (material.HasProperty(ColorId))
                    material.SetColor(ColorId, color);
                palette[i] = material;
            }
            return palette;
        }

        private static Color Swatch(int index)
        {
            if (index == 10)
                return new Color(0.18f, 0.18f, 0.20f);
            if (index == 11)
                return new Color(0.82f, 0.80f, 0.76f);

            float hue = (index % 8) / 8f;
            float value = index >= 8 ? 0.72f : 0.38f;
            Color color = Color.HSVToRGB(hue, 0.45f, value);
            color.a = 1f;
            return color;
        }

        private static Material LoadOrCreate(string resourcesPath, string name, Color color)
        {
            Material loaded = Resources.Load<Material>(resourcesPath);
            if (loaded != null)
            {
                loaded.enableInstancing = true;
                return loaded;
            }

            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var material = new Material(shader)
            {
                name = name,
                enableInstancing = true
            };
            if (material.HasProperty(BaseColorId))
                material.SetColor(BaseColorId, color);
            if (material.HasProperty(ColorId))
                material.SetColor(ColorId, color);
            return material;
        }

        private static bool Contains(string value, string token)
        {
            return value.IndexOf(token, System.StringComparison.OrdinalIgnoreCase) >= 0;
        }
    }
}
