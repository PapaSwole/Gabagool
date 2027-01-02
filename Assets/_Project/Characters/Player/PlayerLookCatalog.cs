using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Named options and palettes for the player character creator and outfit shop.
    /// </summary>
    public static class PlayerLookCatalog
    {
        public static readonly string[] BodyTypes =
        {
            "average", "slim", "athletic", "heavy", "tall", "short"
        };

        public static readonly string[] Faces =
        {
            "soft", "angular", "round", "narrow", "wide", "mature"
        };

        public static readonly string[] HairStyles =
        {
            "bald", "buzz", "short", "sidepart", "long", "ponytail", "bun", "afro", "mohawk"
        };

        public static readonly string[] FacialHair =
        {
            "none", "stubble", "mustache", "goatee", "beard"
        };

        public static readonly string[] Tops =
        {
            "tee", "polo", "shirt", "hoodie", "jacket", "suit", "tank", "vest"
        };

        public static readonly string[] Bottoms =
        {
            "jeans", "slacks", "shorts", "chinos", "skirt"
        };

        public static readonly string[] Shoes =
        {
            "sneakers", "boots", "dress", "sandals", "loafers"
        };

        public static readonly string[] Hats =
        {
            "none", "cap", "fedora", "cowboy", "beanie"
        };

        public static readonly string[] Eyewear =
        {
            "none", "sunglasses", "glasses", "aviators"
        };

        public static readonly string[] Accessories =
        {
            "none", "chain", "watch", "chain+watch", "scarf"
        };

        public static readonly Color[] SkinTones =
        {
            new Color(0.99f, 0.87f, 0.76f),
            new Color(0.93f, 0.76f, 0.60f),
            new Color(0.80f, 0.58f, 0.40f),
            new Color(0.62f, 0.42f, 0.28f),
            new Color(0.45f, 0.29f, 0.19f),
            new Color(0.32f, 0.20f, 0.14f),
            new Color(0.24f, 0.15f, 0.11f)
        };

        public static readonly Color[] HairColors =
        {
            new Color(0.08f, 0.06f, 0.05f),
            new Color(0.22f, 0.13f, 0.08f),
            new Color(0.40f, 0.24f, 0.12f),
            new Color(0.72f, 0.55f, 0.28f),
            new Color(0.86f, 0.78f, 0.52f),
            new Color(0.55f, 0.55f, 0.55f),
            new Color(0.90f, 0.88f, 0.82f),
            new Color(0.45f, 0.12f, 0.10f),
            new Color(0.18f, 0.28f, 0.55f),
            new Color(0.55f, 0.18f, 0.42f)
        };

        public static readonly Color[] ClothColors =
        {
            new Color(0.18f, 0.20f, 0.24f),
            new Color(0.86f, 0.86f, 0.84f),
            new Color(0.22f, 0.38f, 0.62f),
            new Color(0.55f, 0.16f, 0.16f),
            new Color(0.18f, 0.42f, 0.28f),
            new Color(0.72f, 0.58f, 0.22f),
            new Color(0.42f, 0.28f, 0.18f),
            new Color(0.12f, 0.12f, 0.13f)
        };

        public static readonly PlayerShopItem[] ShopItems =
        {
            new PlayerShopItem("shop_suit", "Tailored suit jacket", 800, PlayerShopSlot.Top, 5),
            new PlayerShopItem("shop_jacket", "Vegas night jacket", 550, PlayerShopSlot.Top, 4),
            new PlayerShopItem("shop_fedora", "Gold-band fedora", 300, PlayerShopSlot.Hat, 2),
            new PlayerShopItem("shop_cowboy", "Mojave cowboy hat", 350, PlayerShopSlot.Hat, 3),
            new PlayerShopItem("shop_aviators", "Aviator sunglasses", 250, PlayerShopSlot.Eyewear, 3),
            new PlayerShopItem("shop_chain", "Company gold chain", 400, PlayerShopSlot.Accessory, 1),
            new PlayerShopItem("shop_loafers", "Patent loafers", 275, PlayerShopSlot.Shoes, 4)
        };

        public static string NameOf(string[] names, int index)
        {
            if (names == null || names.Length == 0)
                return "none";
            int i = Mathf.Clamp(index, 0, names.Length - 1);
            return names[i];
        }

        public static Color ColorOf(Color[] colors, int index, Color fallback)
        {
            if (colors == null || colors.Length == 0)
                return fallback;
            return colors[Mathf.Clamp(index, 0, colors.Length - 1)];
        }
    }

    public enum PlayerShopSlot : byte
    {
        Top = 0,
        Hat = 1,
        Eyewear = 2,
        Accessory = 3,
        Shoes = 4
    }

    public struct PlayerShopItem
    {
        public string Id;
        public string Label;
        public int Price;
        public PlayerShopSlot Slot;
        public byte OptionIndex;

        public PlayerShopItem(string id, string label, int price, PlayerShopSlot slot, byte optionIndex)
        {
            Id = id;
            Label = label;
            Price = price;
            Slot = slot;
            OptionIndex = optionIndex;
        }
    }
}
