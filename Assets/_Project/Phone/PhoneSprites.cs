using UnityEngine;

namespace Gabagool.Phone
{
    /// <summary>
    /// Runtime rounded-rect sprites so the phone can ship without authored UI art.
    /// </summary>
    public static class PhoneSprites
    {
        private static Sprite _round16;
        private static Sprite _round28;
        private static Sprite _circle;

        public static Sprite Round16 => _round16 ?? (_round16 = CreateRounded(64, 16));
        public static Sprite Round28 => _round28 ?? (_round28 = CreateRounded(96, 28));
        public static Sprite Circle => _circle ?? (_circle = CreateRounded(64, 32));

        public static Sprite CreateRounded(int size, int radius)
        {
            var tex = new Texture2D(size, size, TextureFormat.RGBA32, false)
            {
                name = "PhoneRound_" + radius,
                wrapMode = TextureWrapMode.Clamp,
                filterMode = FilterMode.Bilinear
            };

            float r = Mathf.Max(1, radius);
            float max = size - 1;
            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float ax = x < r ? r - x : (x > max - r ? x - (max - r) : 0f);
                    float ay = y < r ? r - y : (y > max - r ? y - (max - r) : 0f);
                    float d = Mathf.Sqrt(ax * ax + ay * ay);
                    float a = Mathf.Clamp01(r - d + 0.5f);
                    tex.SetPixel(x, y, new Color(1f, 1f, 1f, a));
                }
            }

            tex.Apply(false, false);
            var sprite = Sprite.Create(
                tex,
                new Rect(0f, 0f, size, size),
                new Vector2(0.5f, 0.5f),
                100f,
                0,
                SpriteMeshType.FullRect,
                new Vector4(radius, radius, radius, radius));
            sprite.name = tex.name;
            return sprite;
        }
    }
}
