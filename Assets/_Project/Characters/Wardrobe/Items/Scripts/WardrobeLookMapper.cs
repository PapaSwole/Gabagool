using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Maps the character creator catalog names (PlayerLookCatalog) and NPC roster
    /// strings onto wardrobe item ids. Safe if the creator types are absent.
    /// </summary>
    public static class WardrobeLookMapper
    {
        public static WardrobeEquip[] FromAppearance(CharacterAppearance look)
        {
            var list = new List<WardrobeEquip>();
            if (look == null)
                return list.ToArray();

            Add(list, look.HairStyle, look.Hair);
            if (look.PlayerDetailed)
            {
                Add(list, TopName(look.TopIndex), look.Primary);
                Add(list, BottomName(look.BottomIndex), look.Secondary);
                Add(list, ShoeName(look.ShoesIndex), look.ShoeColor.a > 0.01f ? look.ShoeColor : look.Secondary);
            }

            Add(list, look.Headwear, look.Accent);
            Add(list, look.Eyewear, look.Secondary);
            AddAccessory(list, look.Accessory, look.HasCompanyTint ? look.CompanyTint : look.Accent);
            return list.ToArray();
        }

        public static void Add(List<WardrobeEquip> list, string nameOrId, Color tint)
        {
            if (IsNone(nameOrId))
                return;
            WardrobeItemRecord item = WardrobeRegistry.Find(nameOrId);
            if (item == null)
                return;
            list.Add(new WardrobeEquip
            {
                itemId = item.id,
                tintHex = new[] { ToHex(tint) }
            });
        }

        private static void AddAccessory(List<WardrobeEquip> list, string accessory, Color tint)
        {
            if (IsNone(accessory))
                return;
            string value = accessory.ToLowerInvariant();
            if (value.Contains("chain") && value.Contains("watch"))
            {
                Add(list, "chain", tint);
                Add(list, "watch", tint);
                return;
            }
            Add(list, accessory, tint);
        }

        private static string TopName(int index)
        {
            return CatalogName("Tops", index, new[] { "tee", "polo", "shirt", "hoodie", "jacket", "suit", "tank", "vest" });
        }

        private static string BottomName(int index)
        {
            return CatalogName("Bottoms", index, new[] { "jeans", "slacks", "shorts", "chinos", "skirt" });
        }

        private static string ShoeName(int index)
        {
            return CatalogName("Shoes", index, new[] { "sneakers", "boots", "dress", "sandals", "loafers" });
        }

        private static string CatalogName(string field, int index, string[] fallback)
        {
            System.Type catalog = System.Type.GetType("Gabagool.Characters.PlayerLookCatalog, Assembly-CSharp");
            if (catalog != null)
            {
                var info = catalog.GetField(field);
                string[] names = info != null ? info.GetValue(null) as string[] : null;
                if (names != null && names.Length > 0)
                {
                    int i = Mathf.Clamp(index, 0, names.Length - 1);
                    return names[i];
                }
            }

            if (fallback == null || fallback.Length == 0)
                return null;
            return fallback[Mathf.Clamp(index, 0, fallback.Length - 1)];
        }

        private static bool IsNone(string value)
        {
            return string.IsNullOrEmpty(value) || value.Equals("none", System.StringComparison.OrdinalIgnoreCase) ||
                   value.Equals("bald", System.StringComparison.OrdinalIgnoreCase);
        }

        private static string ToHex(Color color)
        {
            Color32 c = color;
            return string.Format("#{0:X2}{1:X2}{2:X2}", c.r, c.g, c.b);
        }
    }
}
