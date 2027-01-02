using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Turns a seed, and optionally a roster archetype, into a concrete appearance.
    /// </summary>
    public static class CharacterAppearanceBuilder
    {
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

        public static CharacterAppearance FromSeed(int seed, CharacterCatalog catalog, NpcArchetype archetype = null, NpcNamedVariant named = null)
        {
            var look = new CharacterAppearance { Seed = seed };
            look.Gender = CharacterSeed.Pick01(seed, 1) < 0.5f ? CharacterGender.Male : CharacterGender.Female;
            look.BodyType = PickOption(archetype != null ? archetype.appearance?.body_types : null, seed, 2, "average");
            look.HairStyle = PickOption(archetype != null ? archetype.appearance?.hair : null, seed, 3, "short");
            look.FacialHair = PickOption(archetype != null ? archetype.appearance?.facial_hair : null, seed, 4, "none");
            look.Headwear = PickOption(archetype != null ? archetype.appearance?.headwear : null, seed, 5, "none");
            look.Eyewear = PickOption(archetype != null ? archetype.appearance?.eyewear : null, seed, 6, "none");
            look.Accessory = PickOption(archetype != null ? archetype.appearance?.accessories : null, seed, 7, "none");

            look.Skin = SkinTones[CharacterSeed.PickIndex(seed, 8, SkinTones.Length)];
            look.Hair = HairColors[CharacterSeed.PickIndex(seed, 9, HairColors.Length)];
            look.Primary = PickPalette(archetype != null ? archetype.palette?.primary : null, seed, 10, new Color(0.25f, 0.38f, 0.62f));
            look.Secondary = PickPalette(archetype != null ? archetype.palette?.secondary : null, seed, 11, new Color(0.18f, 0.18f, 0.20f));
            look.Accent = PickPalette(archetype != null ? archetype.palette?.accent : null, seed, 12, new Color(0.83f, 0.69f, 0.22f));

            ApplyBodyScale(look);
            ChooseSources(look, catalog, archetype, seed);

            if (archetype != null)
            {
                look.ArchetypeId = archetype.id;
                look.Barks = archetype.barks;
            }

            if (named != null)
            {
                look.DisplayName = named.name;
                look.Tagline = named.tagline;
            }

            return look;
        }

        public static CharacterAppearance ForPlayer(ulong clientId, int companyId, CharacterCatalog catalog)
        {
            int seed = CharacterSeed.FromClientId(clientId);
            // Spread the four players across gender and outfit so they rarely match.
            CharacterAppearance look = FromSeed(seed, catalog);
            look.Gender = (clientId % 2UL) == 0UL ? CharacterGender.Male : CharacterGender.Female;
            ChooseSources(look, catalog, null, seed + (int)clientId * 17);
            look.HasCompanyTint = true;
            look.CompanyTint = Gabagool.Core.GameConfig.GetCompanyColor(companyId);
            look.Primary = Color.Lerp(look.Primary, look.CompanyTint, 0.72f);
            look.Accent = look.CompanyTint;
            look.DisplayName = "Player " + clientId;
            return look;
        }

        public static CharacterAppearance ForPedestrian(byte walkerId, byte colorIndex, CharacterCatalog catalog)
        {
            // ColorIndex is not stored on client proxies, so the look is seeded from WalkerId only.
            // WalkerId is synced, which keeps host and clients on the same person.
            int seed = CharacterSeed.FromWalker(walkerId, 0);
            _ = colorIndex;

            // Named identity stays tied to WalkerId so host and clients dress the same person
            // even if they first see the walker at different times of day.
            Gabagool.NpcLife.NpcPersona persona = Gabagool.NpcLife.NpcPersonaCatalog.ForWalker(walkerId);
            NpcArchetype archetype = null;
            NpcNamedVariant named = null;
            if (persona != null && NpcRoster.TryGet(persona.ArchetypeId, out archetype) &&
                archetype.named_variants != null)
            {
                for (int i = 0; i < archetype.named_variants.Length; i++)
                {
                    if (archetype.named_variants[i] != null &&
                        archetype.named_variants[i].name == persona.DisplayName)
                    {
                        named = archetype.named_variants[i];
                        seed = CharacterSeed.HashString(archetype.id + ":" + named.name, 92);
                        break;
                    }
                }
            }

            if (archetype == null)
            {
                string district = NpcRoster.CurrentDistrictId();
                archetype = NpcRoster.Pick(seed, district, null);
            }

            return FromSeed(seed, catalog, archetype, named);
        }

        private static void ChooseSources(CharacterAppearance look, CharacterCatalog catalog, NpcArchetype archetype, int seed)
        {
            look.UseCompleteOutfit = false;
            look.CompleteSourceId = null;

            string[] tags = OutfitTagsFor(archetype);
            if (catalog != null && catalog.completeSources != null && catalog.completeSources.Length > 0 &&
                CharacterSeed.Pick01(seed, 20) < 0.38f)
            {
                CompleteCharacterSource complete = PickComplete(catalog, look.Gender, tags, seed);
                if (complete != null)
                {
                    look.UseCompleteOutfit = true;
                    look.CompleteSourceId = complete.id;
                    return;
                }
            }

            ModularCharacterSource[] pool = ModularPool(catalog, look.Gender);
            if (pool.Length == 0)
                return;

            look.HeadSourceId = pool[CharacterSeed.PickIndex(seed, 21, pool.Length)].id;
            look.BodySourceId = PreferTagged(pool, tags, seed, 22).id;
            look.LegsSourceId = pool[CharacterSeed.PickIndex(seed, 23, pool.Length)].id;
            look.FeetSourceId = pool[CharacterSeed.PickIndex(seed, 24, pool.Length)].id;
        }

        private static ModularCharacterSource PreferTagged(ModularCharacterSource[] pool, string[] tags, int seed, int salt)
        {
            if (tags != null)
            {
                var tagged = new System.Collections.Generic.List<ModularCharacterSource>();
                for (int i = 0; i < pool.Length; i++)
                {
                    if (HasAnyTag(pool[i].outfitTags, tags))
                        tagged.Add(pool[i]);
                }
                if (tagged.Count > 0)
                    return tagged[CharacterSeed.PickIndex(seed, salt, tagged.Count)];
            }

            return pool[CharacterSeed.PickIndex(seed, salt, pool.Length)];
        }

        private static CompleteCharacterSource PickComplete(CharacterCatalog catalog, CharacterGender gender, string[] tags, int seed)
        {
            var matches = new System.Collections.Generic.List<CompleteCharacterSource>();
            for (int i = 0; i < catalog.completeSources.Length; i++)
            {
                CompleteCharacterSource source = catalog.completeSources[i];
                if (source == null || source.model == null || source.gender != gender)
                    continue;
                if (tags == null || tags.Length == 0 || HasAnyTag(source.outfitTags, tags))
                    matches.Add(source);
            }

            if (matches.Count == 0)
            {
                for (int i = 0; i < catalog.completeSources.Length; i++)
                {
                    CompleteCharacterSource source = catalog.completeSources[i];
                    if (source != null && source.model != null && source.gender == gender)
                        matches.Add(source);
                }
            }

            if (matches.Count == 0)
                return null;
            return matches[CharacterSeed.PickIndex(seed, 25, matches.Count)];
        }

        private static ModularCharacterSource[] ModularPool(CharacterCatalog catalog, CharacterGender gender)
        {
            if (catalog == null || catalog.modularSources == null)
                return System.Array.Empty<ModularCharacterSource>();

            var list = new System.Collections.Generic.List<ModularCharacterSource>();
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source != null && source.model != null && source.gender == gender)
                    list.Add(source);
            }
            return list.ToArray();
        }

        private static string[] OutfitTagsFor(NpcArchetype archetype)
        {
            if (archetype == null)
                return null;

            string blob = ((archetype.id ?? "") + " " + (archetype.name ?? "") + " " + (archetype.category ?? "")).ToLowerInvariant();
            if (blob.Contains("chef") || blob.Contains("cook") || blob.Contains("kitchen"))
                return new[] { "chef" };
            if (blob.Contains("doctor") || blob.Contains("medic"))
                return new[] { "doctor" };
            if (blob.Contains("security") || blob.Contains("police") || blob.Contains("bouncer") || blob.Contains("guard") || blob.Contains("deputy"))
                return new[] { "soldier", "security" };
            if (blob.Contains("suit") || blob.Contains("dealer") || blob.Contains("banker") || blob.Contains("lawyer") || blob.Contains("high_roller") || blob.Contains("vip"))
                return new[] { "suit", "formal" };
            if (blob.Contains("worker") || blob.Contains("construction") || blob.Contains("utility") || blob.Contains("neon"))
                return new[] { "worker" };
            if (blob.Contains("cowboy") || blob.Contains("mojave") || blob.Contains("desert"))
                return new[] { "cowboy", "casual" };
            if (blob.Contains("old") || blob.Contains("retire"))
                return new[] { "old", "classy" };
            return new[] { "casual" };
        }

        private static bool HasAnyTag(string[] have, string[] need)
        {
            if (have == null || need == null)
                return false;
            for (int i = 0; i < have.Length; i++)
            {
                for (int j = 0; j < need.Length; j++)
                {
                    if (string.Equals(have[i], need[j], System.StringComparison.OrdinalIgnoreCase))
                        return true;
                }
            }
            return false;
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

        private static string PickOption(string[] options, int seed, int salt, string fallback)
        {
            if (options == null || options.Length == 0)
                return fallback;
            string value = options[CharacterSeed.PickIndex(seed, salt, options.Length)];
            return string.IsNullOrEmpty(value) ? fallback : value;
        }

        private static Color PickPalette(string[] hexes, int seed, int salt, Color fallback)
        {
            if (hexes == null || hexes.Length == 0)
                return fallback;
            return CharacterSeed.ParseHex(hexes[CharacterSeed.PickIndex(seed, salt, hexes.Length)], fallback);
        }
    }
}
