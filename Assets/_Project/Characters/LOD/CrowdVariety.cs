using UnityEngine;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Seeded pedestrian look helpers. Walker id is the multiplayer identity, so
    /// host and clients rebuild the same body, skin, tint, hair, and accessories.
    /// Nearby uniqueness only re-rolls visual fields and keeps roster identity.
    /// </summary>
    public static class CrowdVariety
    {
        private static readonly string[] BodyTypes =
        {
            "average", "short", "tall", "slim", "heavy", "muscular"
        };

        private static readonly string[] HairStyles =
        {
            "short", "buzz", "wavy", "long", "bun", "bald", "ponytail"
        };

        private static readonly string[] HeadwearOptions =
        {
            "none", "none", "cap", "beanie", "visor", "fedora"
        };

        private static readonly string[] EyewearOptions =
        {
            "none", "none", "none", "sunglasses", "glasses"
        };

        private static readonly string[] AccessoryOptions =
        {
            "none", "none", "bag", "crossbody_bag", "tote_bag"
        };

        private static readonly Color[] SkinTones =
        {
            new Color(0.99f, 0.87f, 0.76f),
            new Color(0.93f, 0.76f, 0.60f),
            new Color(0.80f, 0.58f, 0.40f),
            new Color(0.62f, 0.42f, 0.28f),
            new Color(0.45f, 0.29f, 0.19f),
            new Color(0.32f, 0.20f, 0.14f),
            new Color(0.24f, 0.15f, 0.11f)
        };

        private static readonly Color[] HairColors =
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

        public static CharacterAppearance Build(byte walkerId, CharacterCatalog catalog, int uniquenessSalt)
        {
            CharacterAppearance look = CharacterAppearanceBuilder.ForPedestrian(walkerId, 0, catalog);
            ApplySeededJitter(look, walkerId);
            if (uniquenessSalt > 0)
                RerollVisuals(look, walkerId, uniquenessSalt);
            return look;
        }

        public static CharacterAppearance Copy(CharacterAppearance source)
        {
            if (source == null)
                return null;

            return new CharacterAppearance
            {
                Seed = source.Seed,
                Gender = source.Gender,
                BodyType = source.BodyType,
                HeadSourceId = source.HeadSourceId,
                BodySourceId = source.BodySourceId,
                LegsSourceId = source.LegsSourceId,
                FeetSourceId = source.FeetSourceId,
                CompleteSourceId = source.CompleteSourceId,
                UseCompleteOutfit = source.UseCompleteOutfit,
                Skin = source.Skin,
                Hair = source.Hair,
                Primary = source.Primary,
                Secondary = source.Secondary,
                Accent = source.Accent,
                CompanyTint = source.CompanyTint,
                HasCompanyTint = source.HasCompanyTint,
                HairStyle = source.HairStyle,
                FacialHair = source.FacialHair,
                Headwear = source.Headwear,
                Eyewear = source.Eyewear,
                Accessory = source.Accessory,
                ArchetypeId = source.ArchetypeId,
                DisplayName = source.DisplayName,
                Tagline = source.Tagline,
                Barks = source.Barks,
                HeightScale = source.HeightScale,
                WidthScale = source.WidthScale,
                FaceIndex = source.FaceIndex,
                TopIndex = source.TopIndex,
                BottomIndex = source.BottomIndex,
                ShoesIndex = source.ShoesIndex,
                ShoeColor = source.ShoeColor,
                PlayerDetailed = source.PlayerDetailed
            };
        }

        public static int Fingerprint(CharacterAppearance look)
        {
            if (look == null)
                return 0;

            unchecked
            {
                int hash = 17;
                hash = hash * 31 + (int)look.Gender;
                hash = hash * 31 + CharacterSeed.HashString(look.BodyType, 1);
                hash = hash * 31 + CharacterSeed.HashString(look.HairStyle, 2);
                hash = hash * 31 + CharacterSeed.HashString(look.Headwear, 3);
                hash = hash * 31 + CharacterSeed.HashString(look.Eyewear, 4);
                hash = hash * 31 + CharacterSeed.HashString(look.Accessory, 5);
                hash = hash * 31 + CharacterSeed.HashString(look.CompleteSourceId, 6);
                hash = hash * 31 + CharacterSeed.HashString(look.BodySourceId, 7);
                hash = hash * 31 + CharacterSeed.HashString(look.HeadSourceId, 8);
                hash = hash * 31 + Quantize(look.Skin);
                hash = hash * 31 + Quantize(look.Hair);
                hash = hash * 31 + Quantize(look.Primary);
                hash = hash * 31 + Quantize(look.Secondary);
                hash = hash * 31 + Mathf.RoundToInt(look.HeightScale * 50f);
                hash = hash * 31 + Mathf.RoundToInt(look.WidthScale * 50f);
                return hash;
            }
        }

        public static bool LooksAlike(CharacterAppearance a, CharacterAppearance b)
        {
            if (a == null || b == null)
                return false;
            if (Fingerprint(a) == Fingerprint(b))
                return true;

            int same = 0;
            if (a.Gender == b.Gender) same++;
            if (string.Equals(a.BodyType, b.BodyType, System.StringComparison.OrdinalIgnoreCase)) same++;
            if (string.Equals(a.HairStyle, b.HairStyle, System.StringComparison.OrdinalIgnoreCase)) same++;
            if (string.Equals(a.Headwear, b.Headwear, System.StringComparison.OrdinalIgnoreCase)) same++;
            if (string.Equals(a.Accessory, b.Accessory, System.StringComparison.OrdinalIgnoreCase)) same++;
            if (NearColor(a.Skin, b.Skin)) same++;
            if (NearColor(a.Hair, b.Hair)) same++;
            if (NearColor(a.Primary, b.Primary)) same++;
            if (string.Equals(a.CompleteSourceId, b.CompleteSourceId, System.StringComparison.Ordinal) &&
                string.Equals(a.BodySourceId, b.BodySourceId, System.StringComparison.Ordinal))
                same++;
            return same >= 8;
        }

        private static void ApplySeededJitter(CharacterAppearance look, byte walkerId)
        {
            int seed = CharacterSeed.FromWalker(walkerId, 0);
            look.Primary = ShiftHue(look.Primary, (CharacterSeed.Pick01(seed, 40) - 0.5f) * 0.10f);
            look.Secondary = ShiftHue(look.Secondary, (CharacterSeed.Pick01(seed, 41) - 0.5f) * 0.06f);
            look.Accent = ShiftHue(look.Accent, (CharacterSeed.Pick01(seed, 42) - 0.5f) * 0.08f);

            if (IsNone(look.HairStyle))
                look.HairStyle = HairStyles[CharacterSeed.PickIndex(seed, 43, HairStyles.Length)];
            if (IsNone(look.Headwear) && CharacterSeed.Pick01(seed, 44) > 0.72f)
                look.Headwear = HeadwearOptions[CharacterSeed.PickIndex(seed, 45, HeadwearOptions.Length)];
            if (IsNone(look.Eyewear) && CharacterSeed.Pick01(seed, 46) > 0.78f)
                look.Eyewear = EyewearOptions[CharacterSeed.PickIndex(seed, 47, EyewearOptions.Length)];
            if (IsNone(look.Accessory) && CharacterSeed.Pick01(seed, 48) > 0.80f)
                look.Accessory = AccessoryOptions[CharacterSeed.PickIndex(seed, 49, AccessoryOptions.Length)];
        }

        private static void RerollVisuals(CharacterAppearance look, byte walkerId, int salt)
        {
            int seed = CharacterSeed.Hash(CharacterSeed.FromWalker(walkerId, 0), 200 + salt);
            look.Seed = seed;
            look.BodyType = BodyTypes[CharacterSeed.PickIndex(seed, 2, BodyTypes.Length)];
            look.HairStyle = HairStyles[CharacterSeed.PickIndex(seed, 3, HairStyles.Length)];
            look.Headwear = HeadwearOptions[CharacterSeed.PickIndex(seed, 5, HeadwearOptions.Length)];
            look.Eyewear = EyewearOptions[CharacterSeed.PickIndex(seed, 6, EyewearOptions.Length)];
            look.Accessory = AccessoryOptions[CharacterSeed.PickIndex(seed, 7, AccessoryOptions.Length)];
            look.Skin = SkinTones[CharacterSeed.PickIndex(seed, 8, SkinTones.Length)];
            look.Hair = HairColors[CharacterSeed.PickIndex(seed, 9, HairColors.Length)];
            look.Primary = ShiftHue(look.Primary, (CharacterSeed.Pick01(seed, 10) - 0.5f) * 0.35f);
            look.Secondary = ShiftHue(look.Secondary, (CharacterSeed.Pick01(seed, 11) - 0.5f) * 0.20f);
            look.Accent = ShiftHue(look.Accent, (CharacterSeed.Pick01(seed, 12) - 0.5f) * 0.25f);
            ApplyBodyScale(look);
        }

        private static void ApplyBodyScale(CharacterAppearance look)
        {
            switch (look.BodyType)
            {
                case "short":
                    look.HeightScale = 0.94f;
                    look.WidthScale = 1.00f;
                    break;
                case "tall":
                    look.HeightScale = 1.05f;
                    look.WidthScale = 0.98f;
                    break;
                case "slim":
                    look.HeightScale = 1.00f;
                    look.WidthScale = 0.92f;
                    break;
                case "heavy":
                    look.HeightScale = 0.98f;
                    look.WidthScale = 1.10f;
                    break;
                case "muscular":
                    look.HeightScale = 1.02f;
                    look.WidthScale = 1.06f;
                    break;
                default:
                    look.HeightScale = 1.00f;
                    look.WidthScale = 1.00f;
                    break;
            }
        }

        private static Color ShiftHue(Color color, float delta)
        {
            Color.RGBToHSV(color, out float h, out float s, out float v);
            h = Mathf.Repeat(h + delta, 1f);
            s = Mathf.Clamp01(s + delta * 0.15f);
            Color shifted = Color.HSVToRGB(h, s, v);
            shifted.a = 1f;
            return shifted;
        }

        private static int Quantize(Color color)
        {
            int r = Mathf.Clamp(Mathf.RoundToInt(color.r * 15f), 0, 15);
            int g = Mathf.Clamp(Mathf.RoundToInt(color.g * 15f), 0, 15);
            int b = Mathf.Clamp(Mathf.RoundToInt(color.b * 15f), 0, 15);
            return (r << 8) | (g << 4) | b;
        }

        private static bool NearColor(Color a, Color b)
        {
            float dr = a.r - b.r;
            float dg = a.g - b.g;
            float db = a.b - b.b;
            return (dr * dr + dg * dg + db * db) < 0.012f;
        }

        private static bool IsNone(string value)
        {
            return string.IsNullOrEmpty(value) || value.Equals("none", System.StringComparison.OrdinalIgnoreCase);
        }
    }
}
