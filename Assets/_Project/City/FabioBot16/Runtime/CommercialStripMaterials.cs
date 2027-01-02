using UnityEngine;
using Gabagool.World;

namespace Gabagool.City.FabioBot16
{
    /// <summary>
    /// Shared PBR materials for commercial strip malls. One set for the whole city.
    /// </summary>
    public static class CommercialStripMaterials
    {
        public const int Stucco = 0;
        public const int Aluminum = 1;
        public const int Glass = 2;
        public const int Awning = 3;
        public const int Asphalt = 4;
        public const int Concrete = 5;
        public const int Roof = 6;
        public const int Neon = 7;
        public const int Billboard = 8;
        public const int Grime = 9;
        public const int Count = 10;

        static Material[] _mats;
        static Material[] _neonVariants;
        static bool _ready;

        public static Material[] Shared
        {
            get
            {
                Ensure();
                return _mats;
            }
        }

        public static Material StuccoTint(int seed)
        {
            Ensure();
            return _mats[Stucco];
        }

        public static Material NeonFor(int seed)
        {
            Ensure();
            return _neonVariants[Mathf.Abs(seed) % _neonVariants.Length];
        }

        public static void Ensure()
        {
            if (_ready && _mats != null)
                return;
            _mats = new Material[Count];
            _mats[Stucco] = MakePbr("M_Fabio16_StripStucco", "StripStucco", new Color(0.93f, 0.86f, 0.74f), 0.0f, 0.28f);
            _mats[Aluminum] = MakePbr("M_Fabio16_StripAluminum", "StripAluminum", new Color(0.72f, 0.74f, 0.76f), 0.9f, 0.62f);
            _mats[Glass] = MakeGlass();
            _mats[Awning] = MakePbr("M_Fabio16_StripAwning", "StripAwning", Color.white, 0.0f, 0.18f);
            _mats[Asphalt] = MakePbr("M_Fabio16_StripAsphalt", "StripAsphalt", Color.white, 0.0f, 0.16f);
            _mats[Concrete] = MakePbr("M_Fabio16_StripConcrete", "StripConcrete", Color.white, 0.0f, 0.24f);
            _mats[Roof] = MakePbr("M_Fabio16_StripRoof", "StripRoof", Color.white, 0.0f, 0.14f);
            _mats[Neon] = MakeNeon("M_Fabio16_StripNeon", new Color(1f, 0.28f, 0.42f));
            _mats[Billboard] = MakePbr("M_Fabio16_StripBillboard", "StripBillboard", Color.white, 0.0f, 0.22f);
            _mats[Grime] = MakeGrime();
            _neonVariants = new[]
            {
                _mats[Neon],
                MakeNeon("M_Fabio16_StripNeonCyan", new Color(0.22f, 0.92f, 1f)),
                MakeNeon("M_Fabio16_StripNeonGold", new Color(1f, 0.78f, 0.22f)),
                MakeNeon("M_Fabio16_StripNeonLime", new Color(0.42f, 1f, 0.38f)),
                MakeNeon("M_Fabio16_StripNeonPink", new Color(1f, 0.38f, 0.82f)),
            };
            _ready = true;
        }

        public static void ApplyNight(float night)
        {
            Ensure();
            float glow = Mathf.Lerp(0.35f, 2.6f, Mathf.Clamp01(night));
            for (int i = 0; i < _neonVariants.Length; i++)
            {
                Material mat = _neonVariants[i];
                if (mat == null) continue;
                Color baseCol = mat.HasProperty("_BaseColor") ? mat.GetColor("_BaseColor") : Color.white;
                UrpEmissionUtil.ApplyEmission(mat, baseCol * glow);
            }
            if (_mats[Billboard] != null)
            {
                Color emit = new Color(1f, 0.92f, 0.75f) * Mathf.Lerp(0.05f, 0.85f, Mathf.Clamp01(night));
                UrpEmissionUtil.ApplyEmission(_mats[Billboard], emit);
            }
        }

        static Material MakePbr(string name, string stem, Color tint, float metallic, float smoothness)
        {
            Shader shader = UrpEmissionUtil.FindLitShader();
            var mat = new Material(shader) { name = name, enableInstancing = true };
            UrpEmissionUtil.SetBaseColor(mat, tint);
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", metallic);
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", smoothness);
            Texture2D albedo = Resources.Load<Texture2D>("FabioBot16/" + stem + "_Albedo");
            Texture2D normal = Resources.Load<Texture2D>("FabioBot16/" + stem + "_Normal");
            Texture2D mask = Resources.Load<Texture2D>("FabioBot16/" + stem + "_Mask");
            Texture2D ao = Resources.Load<Texture2D>("FabioBot16/" + stem + "_Occlusion");
            if (albedo != null)
            {
                if (mat.HasProperty("_BaseMap")) mat.SetTexture("_BaseMap", albedo);
                if (mat.HasProperty("_MainTex")) mat.SetTexture("_MainTex", albedo);
            }
            if (normal != null && mat.HasProperty("_BumpMap"))
            {
                mat.SetTexture("_BumpMap", normal);
                mat.EnableKeyword("_NORMALMAP");
            }
            if (mask != null && mat.HasProperty("_MetallicGlossMap"))
            {
                mat.SetTexture("_MetallicGlossMap", mask);
                mat.EnableKeyword("_METALLICSPECGLOSSMAP");
            }
            if (ao != null && mat.HasProperty("_OcclusionMap"))
            {
                mat.SetTexture("_OcclusionMap", ao);
                mat.EnableKeyword("_OCCLUSIONMAP");
            }
            return mat;
        }

        static Material MakeGlass()
        {
            Shader shader = UrpEmissionUtil.FindLitShader();
            var mat = new Material(shader) { name = "M_Fabio16_StripGlass", enableInstancing = true };
            UrpEmissionUtil.SetBaseColor(mat, new Color(0.12f, 0.18f, 0.22f, 1f));
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", 0.08f);
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", 0.94f);
            return mat;
        }

        static Material MakeNeon(string name, Color color)
        {
            Material mat = UrpEmissionUtil.CreateLitMaterial(name, color, color * 1.8f, 0.72f);
            mat.enableInstancing = true;
            return mat;
        }

        static Material MakeGrime()
        {
            Shader shader = UrpEmissionUtil.FindLitShader();
            var mat = new Material(shader) { name = "M_Fabio16_StripGrime", enableInstancing = true };
            UrpEmissionUtil.SetBaseColor(mat, new Color(0.18f, 0.16f, 0.13f, 1f));
            if (mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic", 0f);
            if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", 0.08f);
            return mat;
        }
    }
}
