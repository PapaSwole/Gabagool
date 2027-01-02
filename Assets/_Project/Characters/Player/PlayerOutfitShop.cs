using Unity.Netcode;
using UnityEngine;
using Gabagool.Economy;
using Gabagool.Phone;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Phone-side outfit shop. Opens with the phone Wallet/Business loop and spends company cash.
    /// </summary>
    public class PlayerOutfitShop : MonoBehaviour
    {
        private static PlayerOutfitShop _instance;
        private Rect _window = new Rect(24f, 120f, 320f, 360f);
        private string _status = "Buy clothes with company cash.";

        public static void Ensure()
        {
            if (_instance != null)
                return;
            var go = new GameObject("PlayerOutfitShop");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<PlayerOutfitShop>();
        }

        private void OnGUI()
        {
            if (!PhoneHudGate.IsPhoneOpen)
                return;
            if (CharacterCreatorScreen.IsOpen)
                return;

            _window = GUI.Window(0x0F17C10, _window, DrawWindow, "Outfit shop");
        }

        private void DrawWindow(int id)
        {
            PlayerController local = PlayerController.LocalPlayer;
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            int cash = 0;
            int companyId = 0;
            if (local != null && local.IsSpawned)
                companyId = local.CompanyId.Value;
            if (economy != null && economy.IsSpawned)
                cash = economy.GetCash(companyId);

            GUILayout.Label("Company cash  $" + cash.ToString("N0"));
            GUILayout.Label(_status);
            int unlocks = PlayerLookStore.LoadUnlocks();

            for (int i = 0; i < PlayerLookCatalog.ShopItems.Length; i++)
            {
                PlayerShopItem item = PlayerLookCatalog.ShopItems[i];
                bool owned = PlayerLookStore.IsUnlocked(unlocks, i);
                string caption = owned
                    ? item.Label + "  (owned)"
                    : item.Label + "  $" + item.Price;
                GUI.enabled = !owned;
                if (GUILayout.Button(caption, GUILayout.Height(28f)))
                    TryBuy(i);
                GUI.enabled = true;
            }

            GUI.DragWindow(new Rect(0f, 0f, 10000f, 22f));
        }

        private void TryBuy(int index)
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
            {
                _status = "Spawn in first.";
                return;
            }

            PlayerCharacterAppearance appearance = local.GetComponent<PlayerCharacterAppearance>();
            if (appearance == null)
            {
                _status = "Appearance is not ready.";
                return;
            }

            appearance.RequestBuyOutfit(index);
            _status = "Purchase requested.";
        }
    }
}
