using System;
using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Data plus events for lease / purchase. Economy wiring lives in
    /// Docs/KOTA_DIFFS.md so Kota can hook CompanyEconomyManager without this
    /// assembly referencing gameplay scripts.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorOwnershipHook : MonoBehaviour
    {
        public string businessId;
        public LAInteriorCategory category;
        public int leasePerDay;
        public int purchasePrice;
        public bool leasable = true;
        public bool purchasable = true;

        public event Action<LAInteriorOwnershipHook> OnLeased;
        public event Action<LAInteriorOwnershipHook> OnPurchased;

        public int TenantCompanyId { get; private set; } = -1;
        public int LandlordCompanyId { get; private set; } = -1;
        public bool IsLeased { get; private set; }
        public bool IsPurchased { get; private set; }

        public void NotifyLeased(int tenantCompanyId, int landlordCompanyId)
        {
            if (!leasable)
                return;
            TenantCompanyId = tenantCompanyId;
            LandlordCompanyId = landlordCompanyId;
            IsLeased = true;
            Action<LAInteriorOwnershipHook> handler = OnLeased;
            if (handler != null)
                handler(this);
        }

        public void NotifyPurchased(int ownerCompanyId)
        {
            if (!purchasable)
                return;
            TenantCompanyId = ownerCompanyId;
            LandlordCompanyId = ownerCompanyId;
            IsPurchased = true;
            IsLeased = false;
            Action<LAInteriorOwnershipHook> handler = OnPurchased;
            if (handler != null)
                handler(this);
        }
    }
}
