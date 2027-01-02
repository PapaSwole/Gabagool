using UnityEngine;
using Gabagool.Audio;
using Gabagool.Characters;
using Gabagool.Characters.Wardrobe;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Spawns a local cosmetic body from the existing character catalog, faces,
    /// and wardrobe. No NetworkObject is created.
    /// </summary>
    public static class LAInteriorLifeSpawner
    {
        public static GameObject Spawn(LAInteriorStaffPoint point, int interiorSeed)
        {
            if (point == null || !point.spawnBody)
                return null;

            int seed = CharacterSeed.Hash(interiorSeed, point.seedSalt + (int)point.role * 91 + 11);
            CharacterCatalog catalog = CharacterCatalog.Load();
            CharacterAppearance look = BuildLook(point.role, seed, catalog);

            var body = new GameObject("Body_" + point.role);
            body.transform.SetParent(point.transform, false);
            body.transform.localPosition = Vector3.zero;
            body.transform.localRotation = Quaternion.identity;

            var host = body.AddComponent<CharacterVisualHost>();
            host.Apply(look, catalog);
            FaceAnimator.EnsureOn(body);
            DressWardrobe(host, look, point.role, seed);

            var idle = body.AddComponent<LAInteriorIdleAnimator>();
            idle.Bind(point.role, seed, host);

            var identity = body.AddComponent<NpcIdentity>();
            identity.Apply(look);
            identity.Job = point.role.ToString();

            return body;
        }

        public static CharacterAppearance BuildLook(LAInteriorStaffRole role, int seed, CharacterCatalog catalog)
        {
            CharacterAppearance look = CharacterAppearanceBuilder.FromSeed(seed, catalog);
            look.PlayerDetailed = true;
            look.DisplayName = role + " " + (Mathf.Abs(seed) % 90 + 10);
            ApplyRoleOutfit(look, role, seed, catalog);
            return look;
        }

        private static void ApplyRoleOutfit(CharacterAppearance look, LAInteriorStaffRole role, int seed, CharacterCatalog catalog)
        {
            switch (role)
            {
                case LAInteriorStaffRole.Cook:
                    ForceComplete(look, catalog, look.Gender == CharacterGender.Female ? "Chef_Female" : "Chef_Male");
                    look.Headwear = "none";
                    look.HairStyle = look.Gender == CharacterGender.Female ? "bun" : "short";
                    break;
                case LAInteriorStaffRole.Guard:
                    ForceComplete(look, catalog, look.Gender == CharacterGender.Female ? "BlueSoldier_Female" : "BlueSoldier_Male");
                    look.Accessory = "badge";
                    break;
                case LAInteriorStaffRole.Teller:
                case LAInteriorStaffRole.Clerk:
                    ForceTaggedModular(look, catalog, seed, "suit", "formal");
                    look.Headwear = "none";
                    look.Accessory = role == LAInteriorStaffRole.Teller ? "watch" : "none";
                    break;
                case LAInteriorStaffRole.Bartender:
                    ForceTaggedModular(look, catalog, seed, "suit", "formal");
                    look.Accessory = "bow";
                    break;
                case LAInteriorStaffRole.DJ:
                    ForceTaggedModular(look, catalog, seed, "casual");
                    look.Headwear = CharacterSeed.Pick01(seed, 41) < 0.5f ? "cap" : "none";
                    look.Eyewear = "aviators";
                    look.Accessory = "chain";
                    break;
                case LAInteriorStaffRole.Cashier:
                    ForceTaggedModular(look, catalog, seed, "casual", "worker");
                    look.Accessory = "badge";
                    break;
                case LAInteriorStaffRole.Worker:
                    ForceComplete(look, catalog, look.Gender == CharacterGender.Female ? "Worker_Female" : "Worker_Male");
                    break;
                case LAInteriorStaffRole.Dealer:
                    ForceTaggedModular(look, catalog, seed, "suit", "formal");
                    look.Accessory = "badge";
                    look.Headwear = "visor";
                    break;
                case LAInteriorStaffRole.PitBoss:
                case LAInteriorStaffRole.Officiant:
                    ForceComplete(look, catalog, look.Gender == CharacterGender.Female ? "Suit_Female" : "Suit_Male");
                    look.Headwear = "none";
                    break;
                case LAInteriorStaffRole.CageCashier:
                    ForceTaggedModular(look, catalog, seed, "suit", "formal");
                    look.Accessory = "badge";
                    break;
                case LAInteriorStaffRole.Showgirl:
                    ForceTaggedModular(look, catalog, seed, "formal", "suit");
                    look.Headwear = "headdress";
                    look.HairStyle = "updo";
                    break;
                case LAInteriorStaffRole.Performer:
                    ForceTaggedModular(look, catalog, seed, "suit", "formal");
                    look.Accessory = "bow";
                    break;
                case LAInteriorStaffRole.PawnBroker:
                    ForceTaggedModular(look, catalog, seed, "casual", "worker");
                    look.Eyewear = "none";
                    break;
                case LAInteriorStaffRole.BuffetAttendant:
                    ForceComplete(look, catalog, look.Gender == CharacterGender.Female ? "Chef_Female" : "Chef_Male");
                    break;
                default:
                    break;
            }
        }

        private static void ForceComplete(CharacterAppearance look, CharacterCatalog catalog, string id)
        {
            if (catalog == null || catalog.completeSources == null)
                return;
            for (int i = 0; i < catalog.completeSources.Length; i++)
            {
                CompleteCharacterSource source = catalog.completeSources[i];
                if (source != null && source.id == id && source.model != null)
                {
                    look.UseCompleteOutfit = true;
                    look.CompleteSourceId = id;
                    return;
                }
            }
        }

        private static void ForceTaggedModular(CharacterAppearance look, CharacterCatalog catalog, int seed, params string[] tags)
        {
            if (catalog == null || catalog.modularSources == null)
                return;

            look.UseCompleteOutfit = false;
            look.CompleteSourceId = null;
            ModularCharacterSource pick = null;
            int seen = 0;
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source == null || source.gender != look.Gender || source.model == null)
                    continue;
                if (!HasAnyTag(source.outfitTags, tags))
                    continue;
                seen++;
                if (pick == null || CharacterSeed.PickIndex(seed, 50 + seen, seen) == 0)
                    pick = source;
            }

            if (pick == null)
                return;

            look.BodySourceId = pick.id;
            look.HeadSourceId = pick.id;
            look.LegsSourceId = pick.id;
            look.FeetSourceId = pick.id;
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

        private static void DressWardrobe(CharacterVisualHost host, CharacterAppearance look, LAInteriorStaffRole role, int seed)
        {
            if (host == null || host.VisualRoot == null)
                return;

            WardrobeRegistry.Load();
            var extra = new System.Collections.Generic.List<WardrobeEquip>();
            WardrobeEquip[] mapped = WardrobeLookMapper.FromAppearance(look);
            if (mapped != null)
                extra.AddRange(mapped);

            AddItem(extra, RoleHair(role, look, seed), look.Hair);
            AddItem(extra, RoleTop(role), look.Primary);
            AddItem(extra, RoleHat(role), look.Accent);
            if (role == LAInteriorStaffRole.Teller || role == LAInteriorStaffRole.Cashier ||
                role == LAInteriorStaffRole.Guard || role == LAInteriorStaffRole.Dealer ||
                role == LAInteriorStaffRole.CageCashier || role == LAInteriorStaffRole.PitBoss)
                AddItem(extra, "acc_badge_casino", look.Accent);
            if (role == LAInteriorStaffRole.Bartender)
                AddItem(extra, "acc_bow_tie", look.Accent);
            if (role == LAInteriorStaffRole.DJ)
                AddItem(extra, "acc_chain_thin", look.Accent);

            if (extra.Count > 0)
                WardrobeDresser.Apply(host.VisualRoot, extra.ToArray());
        }

        private static void AddItem(System.Collections.Generic.List<WardrobeEquip> list, string id, Color tint)
        {
            if (string.IsNullOrEmpty(id) || WardrobeRegistry.Find(id) == null)
                return;
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i] != null && list[i].itemId == id)
                    return;
            }

            list.Add(new WardrobeEquip
            {
                itemId = id,
                tintHex = new[] { ColorUtility.ToHtmlStringRGB(tint) }
            });
        }

        private static string RoleHair(LAInteriorStaffRole role, CharacterAppearance look, int seed)
        {
            if (role == LAInteriorStaffRole.Cook)
                return look.Gender == CharacterGender.Female ? "hair_sleek_bun" : "hair_buzz_cut";
            if (role == LAInteriorStaffRole.Guard)
                return "hair_short_fade";
            if (role == LAInteriorStaffRole.DJ)
                return CharacterSeed.Pick01(seed, 8) < 0.5f ? "hair_neon_mohawk" : "hair_strip_pompadour";
            if (role == LAInteriorStaffRole.Showgirl)
                return "hair_showgirl_updo";
            if (role == LAInteriorStaffRole.BuffetAttendant)
                return look.Gender == CharacterGender.Female ? "hair_sleek_bun" : "hair_buzz_cut";
            return null;
        }

        private static string RoleTop(LAInteriorStaffRole role)
        {
            switch (role)
            {
                case LAInteriorStaffRole.Teller:
                case LAInteriorStaffRole.Clerk:
                    return "top_suit_black";
                case LAInteriorStaffRole.Bartender:
                case LAInteriorStaffRole.Dealer:
                    return "top_dealer_vest_black";
                case LAInteriorStaffRole.DJ:
                    return "top_tank_neon";
                case LAInteriorStaffRole.Cashier:
                case LAInteriorStaffRole.CageCashier:
                    return "top_polo_pit";
                case LAInteriorStaffRole.PitBoss:
                case LAInteriorStaffRole.Officiant:
                    return "top_suit_black";
                case LAInteriorStaffRole.Showgirl:
                    return "top_showgirl_gold";
                case LAInteriorStaffRole.Performer:
                    return "top_tuxedo";
                default:
                    return null;
            }
        }

        private static string RoleHat(LAInteriorStaffRole role)
        {
            if (role == LAInteriorStaffRole.Cashier || role == LAInteriorStaffRole.Dealer)
                return "hat_visor_dealer";
            if (role == LAInteriorStaffRole.Guard)
                return "hat_cap_vegas";
            if (role == LAInteriorStaffRole.Showgirl)
                return "hat_headdress_showgirl";
            return null;
        }
    }
}
