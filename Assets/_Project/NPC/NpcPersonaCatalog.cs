using System.Collections.Generic;
using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Builds stable roster identities for live walker ids. Host and clients
    /// see the same set of walker ids, so the assignment matches without extra sync.
    /// </summary>
    public static class NpcPersonaCatalog
    {
        private struct NamedSlot
        {
            public string ArchetypeId;
            public string Name;
            public string Tagline;
        }

        private static NamedSlot[] _named;
        private static readonly Dictionary<byte, NpcPersona> Live = new Dictionary<byte, NpcPersona>();

        public static void EnsureLoaded()
        {
            NpcRoster.EnsureLoaded();
            NpcDialogueCatalog.EnsureLoaded();
            if (_named != null)
                return;

            var list = new List<NamedSlot>();
            IReadOnlyList<NpcArchetype> archetypes = NpcRoster.Archetypes;
            for (int i = 0; i < archetypes.Count; i++)
            {
                NpcArchetype archetype = archetypes[i];
                if (archetype == null || archetype.named_variants == null)
                    continue;
                for (int n = 0; n < archetype.named_variants.Length; n++)
                {
                    NpcNamedVariant variant = archetype.named_variants[n];
                    if (variant == null || string.IsNullOrEmpty(variant.name))
                        continue;
                    list.Add(new NamedSlot
                    {
                        ArchetypeId = archetype.id,
                        Name = variant.name,
                        Tagline = variant.tagline
                    });
                }
            }

            _named = list.ToArray();
        }

        public static void RebuildLive(List<byte> walkerIds)
        {
            EnsureLoaded();
            Live.Clear();
            if (walkerIds == null || walkerIds.Count == 0 || _named.Length == 0)
                return;

            for (int i = 0; i < walkerIds.Count; i++)
            {
                byte walkerId = walkerIds[i];
                Live[walkerId] = ForWalker(walkerId);
            }
        }

        public static bool TryGetLive(byte walkerId, out NpcPersona persona)
        {
            return Live.TryGetValue(walkerId, out persona);
        }

        public static NpcPersona ForWalker(byte walkerId)
        {
            EnsureLoaded();
            if (Live.TryGetValue(walkerId, out NpcPersona persona))
                return persona;
            if (_named.Length == 0)
                return Fallback(walkerId);

            // Walker ids are unique bytes. 255 < 289 named variants, so this stays unique
            // for every live crowd and stays stable if the same id respawns.
            int index = walkerId == 0 ? 0 : (walkerId - 1) % _named.Length;
            return Build(_named[index], walkerId);
        }

        public static string ShortTagFor(NpcPersona persona)
        {
            if (persona == null)
                return "Local";
            if (!string.IsNullOrEmpty(persona.ShortTag))
                return persona.ShortTag;
            return persona.Job ?? "Local";
        }

        private static NpcPersona Build(NamedSlot slot, byte walkerId)
        {
            NpcRoster.TryGet(slot.ArchetypeId, out NpcArchetype archetype);
            string category = archetype != null ? archetype.category : "tourists";
            NpcCategoryDialogue bank = NpcDialogueCatalog.Category(category);
            string district = "downtown";
            if (archetype != null && archetype.districts != null && archetype.districts.Length > 0)
                district = archetype.districts[CharacterSeed.PickIndex(walkerId, 7, archetype.districts.Length)];

            string[] traits = bank != null && bank.traits != null && bank.traits.Length > 0
                ? bank.traits
                : new[] { "curious", "local" };

            string job = archetype != null && !string.IsNullOrEmpty(archetype.name)
                ? archetype.name
                : (bank != null ? bank.job : "local");

            var persona = new NpcPersona
            {
                NpcId = slot.ArchetypeId + ":" + slot.Name,
                DisplayName = slot.Name,
                ArchetypeId = slot.ArchetypeId,
                ArchetypeName = archetype != null ? archetype.name : slot.ArchetypeId,
                Category = category,
                Job = job,
                HomeDistrict = district,
                Tagline = slot.Tagline,
                Traits = traits,
                Catchphrases = archetype != null ? archetype.barks : null,
                Seed = CharacterSeed.HashString(slot.ArchetypeId + ":" + slot.Name, walkerId)
            };
            persona.ShortTag = job + " · " + district;
            return persona;
        }

        private static NpcPersona Fallback(byte walkerId)
        {
            return new NpcPersona
            {
                NpcId = "walker:" + walkerId,
                DisplayName = "Vegas Local " + walkerId,
                ShortTag = "Local · downtown",
                ArchetypeId = "tourists_first_timers",
                ArchetypeName = "Local",
                Category = "tourists",
                Job = "Local",
                HomeDistrict = "downtown",
                Tagline = "Knows which neon still flickers.",
                Traits = new[] { "curious" },
                Catchphrases = new[] { "You new, or just lost with confidence?" },
                Seed = walkerId
            };
        }
    }
}
