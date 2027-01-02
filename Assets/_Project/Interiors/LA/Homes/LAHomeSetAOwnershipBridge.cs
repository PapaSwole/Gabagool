using Gabagool.Homes.LA;
using Gabagool.Homes.Vegas.SetA;
using Gabagool.Interiors.LA;
using UnityEngine;

namespace Gabagool.Interiors.LA.Homes
{
    /// <summary>
    /// Runtime bridge for Homes/LA Set A houses. Those prefabs already expose
    /// buy/rent prices on LaHomeInstance and already contain furnished interiors.
    /// This component copies that data onto LAInteriorOwnershipHook so the
    /// interiors economy path can lease (rent) or buy them. It does not edit
    /// Assets/_Project/Homes/LA.
    /// Set A doors are 1.0 m and face local -Z; they are not LA interior
    /// DoorSocket snaps. This bridge only covers ownership.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAHomeSetAOwnershipBridge : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void AttachExisting()
        {
            LaHomeInstance[] homes = FindObjectsByType<LaHomeInstance>(FindObjectsInactive.Exclude);
            for (int i = 0; i < homes.Length; i++)
                Bind(homes[i]);

            VegasHomeInstance[] vegas = FindObjectsByType<VegasHomeInstance>(FindObjectsInactive.Exclude);
            for (int i = 0; i < vegas.Length; i++)
                BindVegas(vegas[i]);
        }

        public static LAInteriorOwnershipHook BindVegas(VegasHomeInstance home)
        {
            if (home == null)
                return null;

            LAInteriorOwnershipHook hook = home.GetComponent<LAInteriorOwnershipHook>();
            if (hook == null)
                hook = home.gameObject.AddComponent<LAInteriorOwnershipHook>();

            hook.businessId = string.IsNullOrEmpty(home.homeId) ? home.gameObject.name : home.homeId;
            hook.category = LAInteriorCategory.Home;
            hook.purchasePrice = home.suggestedBuyPrice;
            hook.leasePerDay = Mathf.Max(1, Mathf.RoundToInt(home.suggestedMonthlyRent / 30f));
            hook.leasable = home.canRent;
            hook.purchasable = home.canBuy;
            return hook;
        }

        public static LAInteriorOwnershipHook Bind(LaHomeInstance home)
        {
            if (home == null)
                return null;

            LAInteriorOwnershipHook hook = home.GetComponent<LAInteriorOwnershipHook>();
            if (hook == null)
                hook = home.gameObject.AddComponent<LAInteriorOwnershipHook>();

            hook.businessId = string.IsNullOrEmpty(home.homeId) ? home.gameObject.name : home.homeId;
            hook.category = LAInteriorCategory.Home;
            hook.purchasePrice = home.suggestedBuyPrice;
            hook.leasePerDay = Mathf.Max(1, Mathf.RoundToInt(home.suggestedMonthlyRent / 30f));
            hook.leasable = home.canRent;
            hook.purchasable = home.canBuy;
            return hook;
        }
    }
}
