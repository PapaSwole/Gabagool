using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Color / trim / roof swaps through shared materials and MaterialPropertyBlocks.
    /// Does not instantiate unique materials.
    /// </summary>
    [DisallowMultipleComponent]
    public class LaHomeTint : MonoBehaviour
    {
        public static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        public static readonly int ColorId = Shader.PropertyToID("_Color");

        public Renderer[] wallRenderers = new Renderer[0];
        public Renderer[] trimRenderers = new Renderer[0];
        public Renderer[] roofRenderers = new Renderer[0];
        public Color wallColor = new Color(0.93f, 0.90f, 0.82f, 1f);
        public Color trimColor = new Color(0.45f, 0.32f, 0.22f, 1f);
        public Color roofColor = new Color(0.62f, 0.28f, 0.18f, 1f);
        public int paletteIndex;

        MaterialPropertyBlock _block;

        static readonly Color[][] Palettes =
        {
            new[] { Hex(0xEDE4D4), Hex(0xE8C9A8), Hex(0xF4F0E6), Hex(0xD9C4A8) },
            new[] { Hex(0xC5D1B8), Hex(0xC4B49A), Hex(0x8FA4B0), Hex(0xD7C4A3) },
            new[] { Hex(0xF2F0EA), Hex(0x4A4E52), Hex(0xD8CBB4), Hex(0xE7E2D6) },
            new[] { Hex(0xF3F1EC), Hex(0xD9CBB8), Hex(0xE8E2D6), Hex(0xCFC6B8) },
            new[] { Hex(0xE8EAED), Hex(0xC5CDD4), Hex(0xF4F1EA), Hex(0xB7C0C8) },
            new[] { Hex(0xD8C4A8), Hex(0xB85A45), Hex(0xE6D7C3), Hex(0xC9B8A0) }
        };

        static readonly Color[] TrimPalettes =
        {
            Hex(0x6B4A32), Hex(0x3E4A32), Hex(0x2C2C2C), Hex(0x8A8175), Hex(0x4A5560), Hex(0x5A3A2A)
        };

        static readonly Color[] RoofPalettes =
        {
            Hex(0x9C4630), Hex(0x4A4038), Hex(0x3A3E42), Hex(0x5A534C), Hex(0x4E555C), Hex(0x6A4034)
        };

        void OnEnable()
        {
            Apply();
        }

        public void ApplyPalette(LaHomeStyle style, int index)
        {
            int s = Mathf.Clamp((int)style, 0, Palettes.Length - 1);
            Color[] walls = Palettes[s];
            paletteIndex = Mathf.Abs(index) % walls.Length;
            wallColor = walls[paletteIndex];
            trimColor = TrimPalettes[s];
            roofColor = RoofPalettes[s];
            Apply();
        }

        public void Apply()
        {
            if (_block == null)
                _block = new MaterialPropertyBlock();
            Tint(wallRenderers, wallColor);
            Tint(trimRenderers, trimColor);
            Tint(roofRenderers, roofColor);
        }

        void Tint(Renderer[] renderers, Color color)
        {
            if (renderers == null)
                return;
            for (int i = 0; i < renderers.Length; i++)
            {
                Renderer renderer = renderers[i];
                if (renderer == null)
                    continue;
                renderer.GetPropertyBlock(_block);
                _block.SetColor(BaseColorId, color);
                _block.SetColor(ColorId, color);
                renderer.SetPropertyBlock(_block);
            }
        }

        static Color Hex(int rgb)
        {
            return new Color(
                ((rgb >> 16) & 0xFF) / 255f,
                ((rgb >> 8) & 0xFF) / 255f,
                (rgb & 0xFF) / 255f,
                1f);
        }
    }
}
