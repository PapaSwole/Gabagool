using System;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Core;

namespace Gabagool.Economy
{
    public class CompanyEconomyManager : NetworkBehaviour
    {
        public static CompanyEconomyManager Instance { get; private set; }

        [Header("Economy Settings")]
        public int startingCash = GameConfig.StartingCash;
        public float incomeTickInterval = GameConfig.IncomeTickIntervalSeconds;

        private readonly NetworkList<int> _companyCash = new NetworkList<int>();
        private float _tickTimer;

        public event Action<int, int> OnCompanyCashChanged;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
        }

        public override void OnDestroy()
        {
            _companyCash.OnListChanged -= HandleCashListChanged;
            _companyCash.Dispose();
            if (Instance == this)
                Instance = null;
            base.OnDestroy();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            _companyCash.OnListChanged += HandleCashListChanged;

            if (IsServer)
            {
                _companyCash.Clear();
                for (int i = 0; i < GameConfig.MaxPlayers; i++)
                {
                    _companyCash.Add(startingCash);
                }
                _tickTimer = 0f;
                Debug.Log($"[Gabagool][Economy] ServerInitialized companies={GameConfig.MaxPlayers} startingCash={startingCash} tickInterval={incomeTickInterval}s");
            }
        }

        public override void OnNetworkDespawn()
        {
            _companyCash.OnListChanged -= HandleCashListChanged;
            base.OnNetworkDespawn();
        }

        private void HandleCashListChanged(NetworkListEvent<int> changeEvent)
        {
            if (changeEvent.Index >= 0 && changeEvent.Index < _companyCash.Count)
            {
                OnCompanyCashChanged?.Invoke(changeEvent.Index, _companyCash[changeEvent.Index]);
            }
        }

        private void Update()
        {
            if (!IsServer || !IsSpawned) return;

            _tickTimer += Time.deltaTime;
            if (_tickTimer >= incomeTickInterval)
            {
                _tickTimer -= incomeTickInterval;
                PayIncomeTickServer();
            }
        }

        private void PayIncomeTickServer()
        {
            int[] payouts = new int[GameConfig.MaxPlayers];
            int[] counts = new int[GameConfig.MaxPlayers];

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned) continue;

                int owner = b.OwnerCompanyId.Value;
                if (owner >= 0 && owner < GameConfig.MaxPlayers)
                {
                    payouts[owner] += b.incomePerTick;
                    counts[owner]++;
                }
            }

            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
            {
                if (payouts[companyId] <= 0 || companyId >= _companyCash.Count)
                    continue;

                int newCash = _companyCash[companyId] + payouts[companyId];
                _companyCash[companyId] = newCash;
                Debug.Log($"[Gabagool][Economy] IncomeTick companyId={companyId} payout={payouts[companyId]} owned={counts[companyId]} newCash={newCash}");
            }
        }

        public int GetCash(int companyId)
        {
            if (companyId < 0 || companyId >= _companyCash.Count)
                return 0;
            return _companyCash[companyId];
        }

        public bool TrySpendCashServer(int companyId, int amount)
        {
            if (!IsServer || !IsSpawned) return false;
            if (amount < 0) return false;
            if (companyId < 0 || companyId >= _companyCash.Count) return false;

            int current = _companyCash[companyId];
            if (current < amount) return false;

            _companyCash[companyId] = current - amount;
            return true;
        }

        public int GetOwnedBusinessCount(int companyId)
        {
            if (companyId < 0) return 0;
            int count = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].OwnerCompanyId.Value == companyId)
                    count++;
            }
            return count;
        }

        public int GetTotalIncomePerTick(int companyId)
        {
            if (companyId < 0) return 0;
            int total = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].OwnerCompanyId.Value == companyId)
                    total += businesses[i].incomePerTick;
            }
            return total;
        }
    }
}
