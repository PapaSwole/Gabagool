using System.Collections.Generic;
using Gabagool.Core;

namespace Gabagool.Casino
{
    /// <summary>
    /// Temporary server-side wallet so slots are playable before CompanyManager exists.
    /// Not networked: only the listen-server / host mutates it. Clients read replicated
    /// spin results, and the local HUD asks the server for a cash snapshot.
    /// </summary>
    public sealed class InMemoryCasinoWallet : ICasinoWallet
    {
        public const int DefaultStartingCash = 500;

        private readonly Dictionary<int, int> _cashByCompany = new Dictionary<int, int>();
        private readonly int _startingCash;

        public InMemoryCasinoWallet(int startingCash = DefaultStartingCash)
        {
            _startingCash = startingCash < 0 ? 0 : startingCash;
            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
                _cashByCompany[companyId] = _startingCash;
        }

        public int GetBalance(int companyId)
        {
            return _cashByCompany.TryGetValue(companyId, out int cash) ? cash : 0;
        }

        public bool TryDebit(int companyId, int amount)
        {
            if (amount <= 0) return false;
            if (!IsKnownCompany(companyId)) return false;

            int cash = GetBalance(companyId);
            if (cash < amount) return false;

            _cashByCompany[companyId] = cash - amount;
            return true;
        }

        public void Credit(int companyId, int amount)
        {
            if (amount <= 0) return;
            if (!IsKnownCompany(companyId)) return;

            _cashByCompany[companyId] = GetBalance(companyId) + amount;
        }

        public void ResetToStartingCash()
        {
            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
                _cashByCompany[companyId] = _startingCash;
        }

        private static bool IsKnownCompany(int companyId)
        {
            return companyId >= 0 && companyId < GameConfig.MaxPlayers;
        }
    }
}
