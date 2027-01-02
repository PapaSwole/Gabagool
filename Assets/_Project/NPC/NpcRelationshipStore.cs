using System.Collections.Generic;
using UnityEngine;
using Gabagool.Core;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Per-company affinity with named NPCs. Host mutates; clients keep a replica.
    /// </summary>
    public sealed class NpcRelationshipStore
    {
        public const int MaxAffinity = 100;
        public const int RegularThreshold = 40;
        public const int PerkThreshold = 60;

        private readonly Dictionary<int, Dictionary<string, int>> _byCompany =
            new Dictionary<int, Dictionary<string, int>>();

        public int Get(int companyId, string npcId)
        {
            if (companyId < 0 || string.IsNullOrEmpty(npcId))
                return 0;
            if (!_byCompany.TryGetValue(companyId, out Dictionary<string, int> map))
                return 0;
            return map.TryGetValue(npcId, out int value) ? value : 0;
        }

        public int Add(int companyId, string npcId, int delta)
        {
            if (companyId < 0 || companyId >= GameConfig.MaxPlayers || string.IsNullOrEmpty(npcId))
                return 0;

            if (!_byCompany.TryGetValue(companyId, out Dictionary<string, int> map))
            {
                map = new Dictionary<string, int>();
                _byCompany[companyId] = map;
            }

            int next = Mathf.Clamp(Get(companyId, npcId) + delta, 0, MaxAffinity);
            map[npcId] = next;
            return next;
        }

        public void Set(int companyId, string npcId, int value)
        {
            if (companyId < 0 || string.IsNullOrEmpty(npcId))
                return;
            if (!_byCompany.TryGetValue(companyId, out Dictionary<string, int> map))
            {
                map = new Dictionary<string, int>();
                _byCompany[companyId] = map;
            }
            map[npcId] = Mathf.Clamp(value, 0, MaxAffinity);
        }

        public bool IsRegular(int companyId, string npcId)
        {
            return Get(companyId, npcId) >= RegularThreshold;
        }

        public bool HasPerks(int companyId, string npcId)
        {
            return Get(companyId, npcId) >= PerkThreshold;
        }

        public NpcPlayerSave[] Capture()
        {
            var players = new NpcPlayerSave[GameConfig.MaxPlayers];
            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
            {
                var entries = new List<NpcAffinityEntry>();
                if (_byCompany.TryGetValue(companyId, out Dictionary<string, int> map))
                {
                    foreach (var pair in map)
                    {
                        entries.Add(new NpcAffinityEntry { npcId = pair.Key, value = pair.Value });
                    }
                }

                players[companyId] = new NpcPlayerSave
                {
                    companyId = companyId,
                    affinities = entries.ToArray(),
                    quests = System.Array.Empty<NpcQuestProgress>()
                };
            }

            return players;
        }

        public void Restore(NpcPlayerSave[] players)
        {
            _byCompany.Clear();
            if (players == null)
                return;
            for (int i = 0; i < players.Length; i++)
            {
                NpcPlayerSave player = players[i];
                if (player == null || player.affinities == null)
                    continue;
                for (int a = 0; a < player.affinities.Length; a++)
                {
                    NpcAffinityEntry entry = player.affinities[a];
                    if (entry != null)
                        Set(player.companyId, entry.npcId, entry.value);
                }
            }
        }

        public void CopyCompany(int companyId, List<NpcAffinityEntry> into)
        {
            into.Clear();
            if (!_byCompany.TryGetValue(companyId, out Dictionary<string, int> map))
                return;
            foreach (var pair in map)
                into.Add(new NpcAffinityEntry { npcId = pair.Key, value = pair.Value });
        }
    }
}
