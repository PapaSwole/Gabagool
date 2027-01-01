namespace Gabagool.Casino
{
    /// <summary>
    /// Economy seam for casino games. Company cash lives on CompanyId (0-3), not on a client.
    /// The live implementation will be CompanyManager on feature/business-loop.
    /// Until that lands, <see cref="CasinoWallet"/> binds <see cref="InMemoryCasinoWallet"/>.
    /// </summary>
    public interface ICasinoWallet
    {
        /// <summary>Current cash for a company. Missing companies read as 0.</summary>
        int GetBalance(int companyId);

        /// <summary>
        /// Debit <paramref name="amount"/> if the company can afford it.
        /// Returns false and leaves the balance unchanged when funds are insufficient
        /// or the arguments are invalid.
        /// </summary>
        bool TryDebit(int companyId, int amount);

        /// <summary>Credit <paramref name="amount"/> to the company. Non-positive amounts are ignored.</summary>
        void Credit(int companyId, int amount);
    }
}
