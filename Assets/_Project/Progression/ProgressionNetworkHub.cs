using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Core;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.Progression
{
    /// <summary>
    /// Server-authoritative per-player skills, XP, and perk picks.
    /// Spawned from a runtime prefab so play scenes stay untouched.
    /// </summary>
    public sealed class ProgressionNetworkHub : NetworkBehaviour
    {
        public static ProgressionNetworkHub Instance { get; private set; }

        private readonly NetworkList<PlayerProgressNet> _players = new NetworkList<PlayerProgressNet>();
        private readonly Dictionary<ulong, PlayerProgressNet> _offlineCache = new Dictionary<ulong, PlayerProgressNet>();
        private readonly List<ProgressionSaveRecord> _pendingRestore = new List<ProgressionSaveRecord>();
        private bool _restoreArmed;

        public NetworkList<PlayerProgressNet> Players => _players;

        private void Awake()
        {
            if (Instance != null && Instance != this)
                return;
            Instance = this;
        }

        public override void OnDestroy()
        {
            _players.OnListChanged -= HandleListChanged;
            _players.Dispose();

            if (Instance == this)
                Instance = null;
            base.OnDestroy();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            Instance = this;
            _players.OnListChanged += HandleListChanged;

            if (IsServer)
            {
                SeedConnectedPlayers();
                ApplyPendingRestore();
            }

            ProgressionRuntime.NotifyHubReady(this);
        }

        public override void OnNetworkDespawn()
        {
            _players.OnListChanged -= HandleListChanged;
            CacheCurrentPlayers();
            base.OnNetworkDespawn();
        }

        private void Update()
        {
            if (!IsServer || !IsSpawned)
                return;

            SeedConnectedPlayers();
            if (_restoreArmed)
                ApplyPendingRestore();
        }

        public bool TryGetByClient(ulong clientId, out PlayerProgressNet state)
        {
            for (int i = 0; i < _players.Count; i++)
            {
                if (_players[i].ClientId == clientId)
                {
                    state = _players[i];
                    return true;
                }
            }

            if (_offlineCache.TryGetValue(clientId, out state))
                return true;

            state = PlayerProgressNet.CreateDefault(clientId, 0);
            return false;
        }

        public bool TryGetRepresentativeForCompany(int companyId, out PlayerProgressNet state)
        {
            bool found = false;
            state = PlayerProgressNet.CreateDefault(0, companyId);
            int bestLevel = -1;

            for (int i = 0; i < _players.Count; i++)
            {
                PlayerProgressNet row = _players[i];
                if (row.CompanyId != companyId)
                    continue;
                if (!found || row.Level > bestLevel)
                {
                    state = row;
                    bestLevel = row.Level;
                    found = true;
                }
            }

            return found;
        }

        public float AverageIncomeMultiplier(int companyId)
        {
            return AverageCompany(companyId, AverageKind.Income);
        }

        public float AverageUpgradeCostMultiplier(int companyId)
        {
            return AverageCompany(companyId, AverageKind.Upgrade);
        }

        public float AverageRivalResistance(int companyId)
        {
            return AverageCompany(companyId, AverageKind.Rival);
        }

        public void ServerAwardXpToClient(ulong clientId, int amount, XpSource source)
        {
            if (!IsServer || !IsSpawned || amount <= 0)
                return;

            int index = IndexOfClient(clientId);
            if (index < 0)
            {
                EnsurePlayer(clientId, ResolveCompanyId(clientId));
                index = IndexOfClient(clientId);
            }

            if (index < 0)
                return;

            PlayerProgressNet state = _players[index];
            ApplyXp(ref state, amount);
            _players[index] = state;
            Debug.Log($"[Gabagool][Progression] XP clientId={clientId} amount={amount} source={source} level={state.Level} xp={state.Xp}");
        }

        public void ServerAwardXpToCompany(int companyId, int amount, XpSource source)
        {
            if (!IsServer || !IsSpawned || amount <= 0 || companyId < 0)
                return;

            bool awarded = false;
            for (int i = 0; i < _players.Count; i++)
            {
                PlayerProgressNet state = _players[i];
                if (state.CompanyId != companyId)
                    continue;
                ApplyXp(ref state, amount);
                _players[i] = state;
                awarded = true;
            }

            if (!awarded)
            {
                PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
                for (int i = 0; i < players.Length; i++)
                {
                    PlayerController player = players[i];
                    if (player == null || !player.IsSpawned || player.CompanyId.Value != companyId)
                        continue;
                    ServerAwardXpToClient(player.OwnerClientId, amount, source);
                }
            }
        }

        public void ServerRequestSpendSkill(ulong clientId, SkillId skill)
        {
            if (!IsServer || !IsSpawned)
                return;

            int index = IndexOfClient(clientId);
            if (index < 0)
                return;

            PlayerProgressNet state = _players[index];
            if (state.UnspentSkillPoints <= 0)
                return;

            int rank = state.GetSkill(skill);
            if (rank >= ProgressionIds.MaxSkillRank)
                return;

            state.SetSkill(skill, rank + 1);
            state.UnspentSkillPoints--;
            _players[index] = state;
        }

        public void ServerRequestPickPerk(ulong clientId, int perkId)
        {
            if (!IsServer || !IsSpawned)
                return;

            int index = IndexOfClient(clientId);
            if (index < 0)
                return;

            PlayerProgressNet state = _players[index];
            if (state.UnspentPerkPicks <= 0)
                return;
            if (!state.HasPendingPerk(perkId))
                return;
            if (state.HasPerk((PerkId)perkId))
                return;

            state.AddPerk((PerkId)perkId);
            state.UnspentPerkPicks--;
            if (state.UnspentPerkPicks > 0)
            {
                int[] choices = new int[ProgressionIds.PerkChoiceCount];
                ProgressionCatalog.FillPerkChoices(state, choices);
                state.SetPendingPerks(choices[0], choices[1], choices[2]);
            }
            else
            {
                state.ClearPendingPerks();
            }

            _players[index] = state;
        }

        public void RequestSpendSkill(SkillId skill)
        {
            if (!IsSpawned)
                return;
            SpendSkillRpc((int)skill);
        }

        public void RequestPickPerk(int perkId)
        {
            if (!IsSpawned)
                return;
            PickPerkRpc(perkId);
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void SpendSkillRpc(int skillId, RpcParams rpcParams = default)
        {
            if (skillId < 0 || skillId >= ProgressionIds.SkillCount)
                return;
            ServerRequestSpendSkill(rpcParams.Receive.SenderClientId, (SkillId)skillId);
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void PickPerkRpc(int perkId, RpcParams rpcParams = default)
        {
            ServerRequestPickPerk(rpcParams.Receive.SenderClientId, perkId);
        }

        public ProgressionSaveRecord[] CaptureSaveRecords()
        {
            var records = new List<ProgressionSaveRecord>();
            var mapper = SaveManager.Instance != null
                ? SaveManager.Instance.GetComponent<PlayerCompanyMapper>()
                : null;

            int count = _players.Count;
            for (int i = 0; i < count; i++)
            {
                PlayerProgressNet state = _players[i];
                records.Add(ToSaveRecord(state, mapper));
            }

            foreach (var pair in _offlineCache)
            {
                if (IndexOfClient(pair.Key) >= 0)
                    continue;
                records.Add(ToSaveRecord(pair.Value, mapper));
            }

            return records.ToArray();
        }

        public void RestoreSaveRecords(ProgressionSaveRecord[] records)
        {
            _pendingRestore.Clear();
            if (records != null)
            {
                for (int i = 0; i < records.Length; i++)
                {
                    if (records[i] != null)
                        _pendingRestore.Add(records[i]);
                }
            }

            _restoreArmed = _pendingRestore.Count > 0;
            if (IsServer && IsSpawned)
                ApplyPendingRestore();
        }

        private void ApplyPendingRestore()
        {
            if (!IsServer || !IsSpawned || _pendingRestore.Count == 0)
            {
                _restoreArmed = false;
                return;
            }

            SeedConnectedPlayers();
            var mapper = SaveManager.Instance != null
                ? SaveManager.Instance.GetComponent<PlayerCompanyMapper>()
                : null;

            bool anyApplied = false;
            for (int i = 0; i < _players.Count; i++)
            {
                PlayerProgressNet state = _players[i];
                if (!TryMatchSave(state, mapper, out ProgressionSaveRecord record))
                    continue;

                ApplyRecord(ref state, record);
                _players[i] = state;
                _pendingRestore.Remove(record);
                anyApplied = true;
            }

            if (anyApplied)
            {
                ProgressionRuntime.NotifyRestored();
                Debug.Log("[Gabagool][Progression] Restored player skills from save.");
            }

            if (_pendingRestore.Count == 0)
                _restoreArmed = false;
        }

        private bool TryMatchSave(PlayerProgressNet state, PlayerCompanyMapper mapper, out ProgressionSaveRecord record)
        {
            record = null;
            string steamId = SteamClientIdentity.GetSteamIdString(state.ClientId);
            string clientId = state.ClientId.ToString();
            int joinOrder = mapper != null ? mapper.GetJoinOrder(state.ClientId) : -1;

            for (int i = 0; i < _pendingRestore.Count; i++)
            {
                ProgressionSaveRecord candidate = _pendingRestore[i];
                if (candidate == null)
                    continue;
                if (!string.IsNullOrEmpty(steamId) &&
                    string.Equals(candidate.steamId, steamId, System.StringComparison.Ordinal))
                {
                    record = candidate;
                    return true;
                }
            }

            for (int i = 0; i < _pendingRestore.Count; i++)
            {
                ProgressionSaveRecord candidate = _pendingRestore[i];
                if (candidate != null &&
                    !string.IsNullOrEmpty(candidate.clientId) &&
                    string.Equals(candidate.clientId, clientId, System.StringComparison.Ordinal))
                {
                    record = candidate;
                    return true;
                }
            }

            for (int i = 0; i < _pendingRestore.Count; i++)
            {
                ProgressionSaveRecord candidate = _pendingRestore[i];
                if (candidate != null && joinOrder >= 0 && candidate.joinOrder == joinOrder)
                {
                    record = candidate;
                    return true;
                }
            }

            int companyMatches = 0;
            ProgressionSaveRecord companyRecord = null;
            for (int i = 0; i < _pendingRestore.Count; i++)
            {
                ProgressionSaveRecord candidate = _pendingRestore[i];
                if (candidate == null || candidate.companyId != state.CompanyId)
                    continue;
                companyMatches++;
                companyRecord = candidate;
            }

            if (companyMatches == 1)
            {
                record = companyRecord;
                return true;
            }

            return false;
        }

        private static void ApplyRecord(ref PlayerProgressNet state, ProgressionSaveRecord record)
        {
            state.Level = Mathf.Clamp(record.level, ProgressionIds.StartingLevel, ProgressionIds.MaxLevel);
            state.Xp = Mathf.Max(0, record.xp);
            state.UnspentSkillPoints = Mathf.Max(0, record.unspentSkillPoints);
            state.UnspentPerkPicks = Mathf.Max(0, record.unspentPerkPicks);
            state.Charisma = PlayerProgressNet.ClampRank(record.charisma);
            state.BusinessSavvy = PlayerProgressNet.ClampRank(record.businessSavvy);
            state.Luck = PlayerProgressNet.ClampRank(record.luck);
            state.Hustle = PlayerProgressNet.ClampRank(record.hustle);
            state.StreetSmarts = PlayerProgressNet.ClampRank(record.streetSmarts);
            state.PerkMask = record.perkMask;
            state.LevelUpSerial = Mathf.Max(0, record.levelUpSerial);
            if (state.UnspentPerkPicks > 0)
            {
                int[] choices = new int[ProgressionIds.PerkChoiceCount];
                ProgressionCatalog.FillPerkChoices(state, choices);
                state.SetPendingPerks(choices[0], choices[1], choices[2]);
            }
            else
            {
                state.ClearPendingPerks();
            }
        }

        private static ProgressionSaveRecord ToSaveRecord(PlayerProgressNet state, PlayerCompanyMapper mapper)
        {
            return new ProgressionSaveRecord
            {
                steamId = SteamClientIdentity.GetSteamIdString(state.ClientId),
                clientId = state.ClientId.ToString(),
                companyId = state.CompanyId,
                joinOrder = mapper != null ? mapper.GetJoinOrder(state.ClientId) : -1,
                level = state.Level,
                xp = state.Xp,
                unspentSkillPoints = state.UnspentSkillPoints,
                unspentPerkPicks = state.UnspentPerkPicks,
                charisma = state.Charisma,
                businessSavvy = state.BusinessSavvy,
                luck = state.Luck,
                hustle = state.Hustle,
                streetSmarts = state.StreetSmarts,
                perkMask = state.PerkMask,
                levelUpSerial = state.LevelUpSerial
            };
        }

        private void SeedConnectedPlayers()
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            var seen = new HashSet<ulong>();
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null || !player.IsSpawned)
                    continue;
                seen.Add(player.OwnerClientId);
                EnsurePlayer(player.OwnerClientId, player.CompanyId.Value);
            }

            for (int i = _players.Count - 1; i >= 0; i--)
            {
                PlayerProgressNet state = _players[i];
                if (seen.Contains(state.ClientId))
                {
                    int companyId = ResolveCompanyId(state.ClientId);
                    if (companyId != state.CompanyId)
                    {
                        state.CompanyId = companyId;
                        _players[i] = state;
                    }
                    continue;
                }

                _offlineCache[state.ClientId] = state;
                _players.RemoveAt(i);
            }
        }

        private void EnsurePlayer(ulong clientId, int companyId)
        {
            int index = IndexOfClient(clientId);
            if (index >= 0)
            {
                PlayerProgressNet existing = _players[index];
                if (existing.CompanyId != companyId)
                {
                    existing.CompanyId = companyId;
                    _players[index] = existing;
                }
                return;
            }

            PlayerProgressNet created;
            if (_offlineCache.TryGetValue(clientId, out PlayerProgressNet cached))
            {
                created = cached;
                created.CompanyId = companyId;
                _offlineCache.Remove(clientId);
            }
            else
            {
                created = PlayerProgressNet.CreateDefault(clientId, companyId);
            }

            _players.Add(created);
        }

        private int IndexOfClient(ulong clientId)
        {
            for (int i = 0; i < _players.Count; i++)
            {
                if (_players[i].ClientId == clientId)
                    return i;
            }
            return -1;
        }

        private static int ResolveCompanyId(ulong clientId)
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player != null && player.IsSpawned && player.OwnerClientId == clientId)
                    return player.CompanyId.Value;
            }

            if (Gabagool.Networking.GabagoolNetworkController.Instance != null)
                return Gabagool.Networking.GabagoolNetworkController.Instance.GetAssignedSlot(clientId);

            return (int)(clientId % (ulong)GameConfig.MaxPlayers);
        }

        private static void ApplyXp(ref PlayerProgressNet state, int amount)
        {
            if (state.Level >= ProgressionIds.MaxLevel)
            {
                state.Xp = 0;
                return;
            }

            state.Xp += amount;
            while (state.Level < ProgressionIds.MaxLevel)
            {
                int need = ProgressionCatalog.XpRequiredForLevel(state.Level);
                if (state.Xp < need)
                    break;

                state.Xp -= need;
                state.Level++;
                state.UnspentSkillPoints += ProgressionCatalog.SkillPointsAwardedOnLevel(state.Level);
                int perkPicks = ProgressionCatalog.PerkPicksAwardedOnLevel(state.Level);
                if (perkPicks > 0)
                {
                    state.UnspentPerkPicks += perkPicks;
                    int[] choices = new int[ProgressionIds.PerkChoiceCount];
                    ProgressionCatalog.FillPerkChoices(state, choices);
                    state.SetPendingPerks(choices[0], choices[1], choices[2]);
                }

                state.LevelUpSerial++;
            }

            if (state.Level >= ProgressionIds.MaxLevel)
                state.Xp = 0;
        }

        private void HandleListChanged(NetworkListEvent<PlayerProgressNet> changeEvent)
        {
            ProgressionRuntime.NotifyProgressChanged();
        }

        private void CacheCurrentPlayers()
        {
            for (int i = 0; i < _players.Count; i++)
                _offlineCache[_players[i].ClientId] = _players[i];
        }

        private enum AverageKind
        {
            Income,
            Upgrade,
            Rival
        }

        private float AverageCompany(int companyId, AverageKind kind)
        {
            if (_players.Count == 0)
                return kind == AverageKind.Rival ? 0f : 1f;

            float sum = 0f;
            int count = 0;
            for (int i = 0; i < _players.Count; i++)
            {
                PlayerProgressNet state = _players[i];
                if (state.CompanyId != companyId)
                    continue;

                if (kind == AverageKind.Income)
                    sum += ProgressionCatalog.IncomeMultiplier(state);
                else if (kind == AverageKind.Upgrade)
                    sum += ProgressionCatalog.UpgradeCostMultiplier(state);
                else
                    sum += ProgressionCatalog.RivalResistance(state);
                count++;
            }

            if (count == 0)
                return kind == AverageKind.Rival ? 0f : 1f;
            return sum / count;
        }
    }
}
