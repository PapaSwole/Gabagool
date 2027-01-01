using UnityEngine;

namespace Gabagool.World
{
    /// <summary>
    /// Helpers for URP 17 Lit emission. Runtime-created neon and lamp materials must
    /// enable the _EMISSION keyword and clear EmissiveIsBlack or the glow is stripped.
    /// </summary>
    public static class UrpEmissionUtil
    {
        public static readonly int EmissionColorId = Shader.PropertyToID("_EmissionColor");
        public static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        public static readonly int ColorId = Shader.PropertyToID("_Color");

        public static Shader FindLitShader()
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) shader = Shader.Find("Standard");
            return shader;
        }

        public static Material CreateLitMaterial(string name, Color baseColor, Color emission, float smoothness = 0.35f)
        {
            var mat = new Material(FindLitShader()) { name = name };
            SetBaseColor(mat, baseColor);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", smoothness);
            ApplyEmission(mat, emission);
            return mat;
        }

        public static void SetBaseColor(Material mat, Color color)
        {
            if (mat == null) return;
            if (mat.HasProperty(BaseColorId))
                mat.SetColor(BaseColorId, color);
            if (mat.HasProperty(ColorId))
                mat.SetColor(ColorId, color);
        }

        public static void ApplyEmission(Material mat, Color emission)
        {
            if (mat == null) return;

            bool lit = emission.maxColorComponent > 0.001f;
            if (lit)
            {
                mat.EnableKeyword("_EMISSION");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            }
            else
            {
                mat.DisableKeyword("_EMISSION");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.EmissiveIsBlack;
            }

            if (mat.HasProperty(EmissionColorId))
                mat.SetColor(EmissionColorId, emission);
        }
    }
}
