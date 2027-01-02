using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Local player look chosen in the character creator. Indices stay compact for networking.
    /// </summary>
    [System.Serializable]
    public struct PlayerLookData
    {
        public const byte CurrentVersion = 1;

        public byte Version;
        public byte Gender;
        public byte BodyType;
        public byte Skin;
        public byte Face;
        public byte HairStyle;
        public byte HairColor;
        public byte FacialHair;
        public byte Top;
        public byte Bottom;
        public byte Shoes;
        public byte Hat;
        public byte Eyewear;
        public byte Accessory;
        public byte TopColor;
        public byte BottomColor;
        public byte ShoeColor;
        public byte Flags;

        public const byte FlagCustom = 1;

        public bool HasCustomLook => (Flags & FlagCustom) != 0;

        public static PlayerLookData DefaultForClient(ulong clientId)
        {
            int seed = CharacterSeed.FromClientId(clientId);
            var look = new PlayerLookData
            {
                Version = CurrentVersion,
                Gender = (byte)((clientId % 2UL) == 0UL ? 0 : 1),
                BodyType = (byte)CharacterSeed.PickIndex(seed, 2, PlayerLookCatalog.BodyTypes.Length),
                Skin = (byte)CharacterSeed.PickIndex(seed, 8, PlayerLookCatalog.SkinTones.Length),
                Face = (byte)CharacterSeed.PickIndex(seed, 13, PlayerLookCatalog.Faces.Length),
                HairStyle = (byte)CharacterSeed.PickIndex(seed, 3, PlayerLookCatalog.HairStyles.Length),
                HairColor = (byte)CharacterSeed.PickIndex(seed, 9, PlayerLookCatalog.HairColors.Length),
                FacialHair = (byte)CharacterSeed.PickIndex(seed, 4, PlayerLookCatalog.FacialHair.Length),
                Top = (byte)CharacterSeed.PickIndex(seed, 14, 4),
                Bottom = (byte)CharacterSeed.PickIndex(seed, 15, 4),
                Shoes = (byte)CharacterSeed.PickIndex(seed, 16, 4),
                Hat = 0,
                Eyewear = 0,
                Accessory = 0,
                TopColor = (byte)CharacterSeed.PickIndex(seed, 10, PlayerLookCatalog.ClothColors.Length),
                BottomColor = (byte)CharacterSeed.PickIndex(seed, 11, PlayerLookCatalog.ClothColors.Length),
                ShoeColor = (byte)CharacterSeed.PickIndex(seed, 17, PlayerLookCatalog.ClothColors.Length),
                Flags = 0
            };

            if (look.Gender == 1)
                look.FacialHair = 0;
            if (look.HairStyle == 0)
                look.HairStyle = 2;
            return look;
        }

        public static PlayerLookData Randomize(ulong clientId)
        {
            int seed = CharacterSeed.Hash((int)(Time.frameCount + 17), (int)(clientId + 91) ^ System.Environment.TickCount);
            var look = DefaultForClient(clientId);
            look.Gender = (byte)CharacterSeed.PickIndex(seed, 1, 2);
            look.BodyType = (byte)CharacterSeed.PickIndex(seed, 2, PlayerLookCatalog.BodyTypes.Length);
            look.Skin = (byte)CharacterSeed.PickIndex(seed, 8, PlayerLookCatalog.SkinTones.Length);
            look.Face = (byte)CharacterSeed.PickIndex(seed, 13, PlayerLookCatalog.Faces.Length);
            look.HairStyle = (byte)CharacterSeed.PickIndex(seed, 3, PlayerLookCatalog.HairStyles.Length);
            look.HairColor = (byte)CharacterSeed.PickIndex(seed, 9, PlayerLookCatalog.HairColors.Length);
            look.FacialHair = look.Gender == 1 ? (byte)0 : (byte)CharacterSeed.PickIndex(seed, 4, PlayerLookCatalog.FacialHair.Length);
            look.Top = (byte)CharacterSeed.PickIndex(seed, 14, PlayerLookCatalog.Tops.Length);
            look.Bottom = (byte)CharacterSeed.PickIndex(seed, 15, PlayerLookCatalog.Bottoms.Length);
            look.Shoes = (byte)CharacterSeed.PickIndex(seed, 16, PlayerLookCatalog.Shoes.Length);
            look.Hat = (byte)CharacterSeed.PickIndex(seed, 5, PlayerLookCatalog.Hats.Length);
            look.Eyewear = (byte)CharacterSeed.PickIndex(seed, 6, PlayerLookCatalog.Eyewear.Length);
            look.Accessory = (byte)CharacterSeed.PickIndex(seed, 7, PlayerLookCatalog.Accessories.Length);
            look.TopColor = (byte)CharacterSeed.PickIndex(seed, 10, PlayerLookCatalog.ClothColors.Length);
            look.BottomColor = (byte)CharacterSeed.PickIndex(seed, 11, PlayerLookCatalog.ClothColors.Length);
            look.ShoeColor = (byte)CharacterSeed.PickIndex(seed, 17, PlayerLookCatalog.ClothColors.Length);
            look.Flags = FlagCustom;
            look.Clamp();
            return look;
        }

        public void Clamp()
        {
            Version = CurrentVersion;
            Gender = (byte)Mathf.Clamp(Gender, 0, 1);
            BodyType = ClampIndex(BodyType, PlayerLookCatalog.BodyTypes.Length);
            Skin = ClampIndex(Skin, PlayerLookCatalog.SkinTones.Length);
            Face = ClampIndex(Face, PlayerLookCatalog.Faces.Length);
            HairStyle = ClampIndex(HairStyle, PlayerLookCatalog.HairStyles.Length);
            HairColor = ClampIndex(HairColor, PlayerLookCatalog.HairColors.Length);
            FacialHair = ClampIndex(FacialHair, PlayerLookCatalog.FacialHair.Length);
            Top = ClampIndex(Top, PlayerLookCatalog.Tops.Length);
            Bottom = ClampIndex(Bottom, PlayerLookCatalog.Bottoms.Length);
            Shoes = ClampIndex(Shoes, PlayerLookCatalog.Shoes.Length);
            Hat = ClampIndex(Hat, PlayerLookCatalog.Hats.Length);
            Eyewear = ClampIndex(Eyewear, PlayerLookCatalog.Eyewear.Length);
            Accessory = ClampIndex(Accessory, PlayerLookCatalog.Accessories.Length);
            TopColor = ClampIndex(TopColor, PlayerLookCatalog.ClothColors.Length);
            BottomColor = ClampIndex(BottomColor, PlayerLookCatalog.ClothColors.Length);
            ShoeColor = ClampIndex(ShoeColor, PlayerLookCatalog.ClothColors.Length);
            if (Gender == 1)
                FacialHair = 0;
        }

        public CharacterAppearance ToAppearance(ulong clientId, int companyId, CharacterCatalog catalog)
        {
            Clamp();
            CharacterAppearance look = CharacterAppearanceBuilder.ForPlayer(clientId, companyId, catalog);
            look.Gender = Gender == 0 ? CharacterGender.Male : CharacterGender.Female;
            look.BodyType = PlayerLookCatalog.NameOf(PlayerLookCatalog.BodyTypes, BodyType);
            look.Skin = PlayerLookCatalog.ColorOf(PlayerLookCatalog.SkinTones, Skin, look.Skin);
            look.Hair = PlayerLookCatalog.ColorOf(PlayerLookCatalog.HairColors, HairColor, look.Hair);
            look.HairStyle = PlayerLookCatalog.NameOf(PlayerLookCatalog.HairStyles, HairStyle);
            look.FacialHair = PlayerLookCatalog.NameOf(PlayerLookCatalog.FacialHair, FacialHair);
            look.Headwear = PlayerLookCatalog.NameOf(PlayerLookCatalog.Hats, Hat);
            look.Eyewear = PlayerLookCatalog.NameOf(PlayerLookCatalog.Eyewear, Eyewear);
            look.Accessory = PlayerLookCatalog.NameOf(PlayerLookCatalog.Accessories, Accessory);
            look.Primary = PlayerLookCatalog.ColorOf(PlayerLookCatalog.ClothColors, TopColor, look.Primary);
            look.Secondary = PlayerLookCatalog.ColorOf(PlayerLookCatalog.ClothColors, BottomColor, look.Secondary);
            look.FaceIndex = Face;
            look.TopIndex = Top;
            look.BottomIndex = Bottom;
            look.ShoesIndex = Shoes;
            look.ShoeColor = PlayerLookCatalog.ColorOf(PlayerLookCatalog.ClothColors, ShoeColor, look.Secondary);
            look.PlayerDetailed = true;
            look.UseCompleteOutfit = false;
            look.CompleteSourceId = null;
            ApplyBodyScale(look);
            ChoosePlayerSources(look, catalog);
            look.HasCompanyTint = true;
            look.CompanyTint = Gabagool.Core.GameConfig.GetCompanyColor(companyId);
            look.Accent = look.CompanyTint;
            look.DisplayName = "Player " + clientId;
            return look;
        }

        private static void ChoosePlayerSources(CharacterAppearance look, CharacterCatalog catalog)
        {
            if (catalog == null || catalog.modularSources == null)
                return;

            string bodyTag = "casual";
            string top = PlayerLookCatalog.NameOf(PlayerLookCatalog.Tops, look.TopIndex);
            if (top == "suit" || top == "shirt" || top == "vest")
                bodyTag = "suit";
            else if (top == "jacket" || top == "hoodie")
                bodyTag = "casual";

            ModularCharacterSource body = FindTagged(catalog, look.Gender, bodyTag) ?? FirstGender(catalog, look.Gender);
            ModularCharacterSource head = FirstGender(catalog, look.Gender);
            ModularCharacterSource legs = FindTagged(catalog, look.Gender, look.BottomIndex == 1 ? "suit" : "casual") ?? body;
            ModularCharacterSource feet = body;
            if (body != null) look.BodySourceId = body.id;
            if (head != null) look.HeadSourceId = head.id;
            if (legs != null) look.LegsSourceId = legs.id;
            if (feet != null) look.FeetSourceId = feet.id;
        }

        private static ModularCharacterSource FindTagged(CharacterCatalog catalog, CharacterGender gender, string tag)
        {
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source == null || source.model == null || source.gender != gender)
                    continue;
                if (source.outfitTags == null)
                    continue;
                for (int t = 0; t < source.outfitTags.Length; t++)
                {
                    if (string.Equals(source.outfitTags[t], tag, System.StringComparison.OrdinalIgnoreCase))
                        return source;
                }
            }
            return null;
        }

        private static ModularCharacterSource FirstGender(CharacterCatalog catalog, CharacterGender gender)
        {
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source != null && source.model != null && source.gender == gender)
                    return source;
            }
            return null;
        }

        private static void ApplyBodyScale(CharacterAppearance look)
        {
            switch (look.BodyType)
            {
                case "short":
                    look.HeightScale = 0.92f;
                    look.WidthScale = 1.00f;
                    break;
                case "tall":
                    look.HeightScale = 1.07f;
                    look.WidthScale = 0.97f;
                    break;
                case "slim":
                    look.HeightScale = 1.00f;
                    look.WidthScale = 0.90f;
                    break;
                case "heavy":
                    look.HeightScale = 0.98f;
                    look.WidthScale = 1.14f;
                    break;
                case "athletic":
                    look.HeightScale = 1.03f;
                    look.WidthScale = 1.07f;
                    break;
                default:
                    look.HeightScale = 1.00f;
                    look.WidthScale = 1.00f;
                    break;
            }
        }

        private static byte ClampIndex(byte value, int length)
        {
            if (length <= 0)
                return 0;
            return (byte)Mathf.Clamp(value, 0, length - 1);
        }
    }

    public static class PlayerLookStore
    {
        public const string PrefKey = "Gabagool.PlayerLook";
        public const string PrefUnlocks = "Gabagool.PlayerOutfitUnlocks";

        public static PlayerLookData LoadOrDefault(ulong clientId)
        {
            if (!PlayerPrefs.HasKey(PrefKey))
                return PlayerLookData.DefaultForClient(clientId);

            string raw = PlayerPrefs.GetString(PrefKey, string.Empty);
            if (TryParse(raw, out PlayerLookData look))
            {
                look.Clamp();
                look.Flags |= PlayerLookData.FlagCustom;
                return look;
            }

            return PlayerLookData.DefaultForClient(clientId);
        }

        public static void Save(PlayerLookData look)
        {
            look.Clamp();
            look.Flags |= PlayerLookData.FlagCustom;
            PlayerPrefs.SetString(PrefKey, Serialize(look));
            PlayerPrefs.Save();
        }

        public static int LoadUnlocks()
        {
            return PlayerPrefs.GetInt(PrefUnlocks, 0);
        }

        public static void SaveUnlocks(int mask)
        {
            PlayerPrefs.SetInt(PrefUnlocks, mask);
            PlayerPrefs.Save();
        }

        public static bool IsUnlocked(int mask, int shopIndex)
        {
            if (shopIndex < 0 || shopIndex >= 31)
                return false;
            return (mask & (1 << shopIndex)) != 0;
        }

        public static bool IsOptionLocked(PlayerShopSlot slot, byte optionIndex, int unlockMask)
        {
            for (int i = 0; i < PlayerLookCatalog.ShopItems.Length; i++)
            {
                PlayerShopItem item = PlayerLookCatalog.ShopItems[i];
                if (item.Slot == slot && item.OptionIndex == optionIndex)
                    return !IsUnlocked(unlockMask, i);
            }
            return false;
        }

        public static string Serialize(PlayerLookData look)
        {
            look.Clamp();
            return string.Join(",",
                look.Version, look.Gender, look.BodyType, look.Skin, look.Face, look.HairStyle, look.HairColor,
                look.FacialHair, look.Top, look.Bottom, look.Shoes, look.Hat, look.Eyewear, look.Accessory,
                look.TopColor, look.BottomColor, look.ShoeColor, look.Flags);
        }

        public static bool TryParse(string raw, out PlayerLookData look)
        {
            look = default;
            if (string.IsNullOrEmpty(raw))
                return false;
            string[] parts = raw.Split(',');
            if (parts.Length < 18)
                return false;
            look.Version = ParseByte(parts[0]);
            look.Gender = ParseByte(parts[1]);
            look.BodyType = ParseByte(parts[2]);
            look.Skin = ParseByte(parts[3]);
            look.Face = ParseByte(parts[4]);
            look.HairStyle = ParseByte(parts[5]);
            look.HairColor = ParseByte(parts[6]);
            look.FacialHair = ParseByte(parts[7]);
            look.Top = ParseByte(parts[8]);
            look.Bottom = ParseByte(parts[9]);
            look.Shoes = ParseByte(parts[10]);
            look.Hat = ParseByte(parts[11]);
            look.Eyewear = ParseByte(parts[12]);
            look.Accessory = ParseByte(parts[13]);
            look.TopColor = ParseByte(parts[14]);
            look.BottomColor = ParseByte(parts[15]);
            look.ShoeColor = ParseByte(parts[16]);
            look.Flags = ParseByte(parts[17]);
            look.Clamp();
            return true;
        }

        private static byte ParseByte(string value)
        {
            return byte.TryParse(value, out byte parsed) ? parsed : (byte)0;
        }
    }
}
