using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    public static class WardrobeTint
    {
        public static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        public static readonly int ColorId = Shader.PropertyToID("_Color");

        public static Color ParseHex(string hex, Color fallback)
        {
            if (string.IsNullOrEmpty(hex))
                return fallback;

            string value = hex.Trim();
            if (value.StartsWith("#"))
                value = value.Substring(1);
            if (value.Length != 6 && value.Length != 8)
                return fallback;

            byte r, g, b, a = 255;
            if (!byte.TryParse(value.Substring(0, 2), System.Globalization.NumberStyles.HexNumber, null, out r))
                return fallback;
            if (!byte.TryParse(value.Substring(2, 2), System.Globalization.NumberStyles.HexNumber, null, out g))
                return fallback;
            if (!byte.TryParse(value.Substring(4, 2), System.Globalization.NumberStyles.HexNumber, null, out b))
                return fallback;
            if (value.Length == 8 &&
                !byte.TryParse(value.Substring(6, 2), System.Globalization.NumberStyles.HexNumber, null, out a))
                return fallback;

            return new Color(r / 255f, g / 255f, b / 255f, a / 255f);
        }

        public static void Apply(Renderer renderer, int submesh, Color color, MaterialPropertyBlock block)
        {
            if (renderer == null)
                return;
            if (block == null)
                block = new MaterialPropertyBlock();

            renderer.GetPropertyBlock(block, submesh);
            block.SetColor(BaseColorId, color);
            block.SetColor(ColorId, color);
            renderer.SetPropertyBlock(block, submesh);
        }
    }
}
