using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Shared URP Lit materials for wardrobe overlays. Matches city/character
    /// convention: Universal Render Pipeline/Lit, GPU instancing, _BaseColor tint.
    /// </summary>
    public static class WardrobeMaterials
    {
        private static readonly Dictionary<string, Material> Cache = new Dictionary<string, Material>();

        public static Material Get(string materialName)
        {
            string key = string.IsNullOrEmpty(materialName) ? "M_Wardrobe_Cloth" : materialName;
            Material existing;
            if (Cache.TryGetValue(key, out existing) && existing != null)
                return existing;

            Material loaded = Resources.Load<Material>("GabagoolWardrobe/" + key);
            if (loaded != null)
            {
                Cache[key] = loaded;
                return loaded;
            }

            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var created = new Material(shader)
            {
                name = key,
                enableInstancing = true,
                hideFlags = HideFlags.DontSave
            };
            ApplyDefaults(created, key);
            Cache[key] = created;
            return created;
        }

        public static Material[] ForItem(WardrobeItemRecord item)
        {
            if (item == null || item.tintChannels == null || item.tintChannels.Length == 0)
                return new[] { Get("M_Wardrobe_Cloth") };

            int maxSub = 0;
            for (int i = 0; i < item.tintChannels.Length; i++)
            {
                if (item.tintChannels[i] != null && item.tintChannels[i].submesh > maxSub)
                    maxSub = item.tintChannels[i].submesh;
            }

            var materials = new Material[maxSub + 1];
            for (int i = 0; i < materials.Length; i++)
                materials[i] = Get("M_Wardrobe_Cloth");

            for (int i = 0; i < item.tintChannels.Length; i++)
            {
                WardrobeTintChannel channel = item.tintChannels[i];
                if (channel == null)
                    continue;
                int sub = Mathf.Clamp(channel.submesh, 0, materials.Length - 1);
                materials[sub] = Get(channel.materialName);
            }

            return materials;
        }

        private static void ApplyDefaults(Material material, string key)
        {
            Color color = Color.white;
            float metallic = 0f;
            float smoothness = 0.35f;
            if (key.IndexOf("Metal", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                key.IndexOf("Gold", System.StringComparison.OrdinalIgnoreCase) >= 0)
            {
                metallic = 0.85f;
                smoothness = 0.72f;
                color = new Color(0.83f, 0.69f, 0.22f);
            }
            else if (key.IndexOf("Hair", System.StringComparison.OrdinalIgnoreCase) >= 0)
            {
                smoothness = 0.28f;
                color = new Color(0.18f, 0.12f, 0.08f);
            }
            else if (key.IndexOf("Leather", System.StringComparison.OrdinalIgnoreCase) >= 0)
            {
                smoothness = 0.42f;
                color = new Color(0.18f, 0.12f, 0.08f);
            }
            else if (key.IndexOf("Glass", System.StringComparison.OrdinalIgnoreCase) >= 0)
            {
                metallic = 0.2f;
                smoothness = 0.9f;
                color = new Color(0.08f, 0.08f, 0.09f);
            }

            if (material.HasProperty("_BaseColor"))
                material.SetColor("_BaseColor", color);
            if (material.HasProperty("_Color"))
                material.SetColor("_Color", color);
            if (material.HasProperty("_Metallic"))
                material.SetFloat("_Metallic", metallic);
            if (material.HasProperty("_Smoothness"))
                material.SetFloat("_Smoothness", smoothness);
            if (material.HasProperty("_Cull"))
                material.SetFloat("_Cull", 0f);
        }
    }
}
