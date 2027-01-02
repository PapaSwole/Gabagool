using System.Reflection;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Casino;
using Gabagool.Characters;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Performance;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Optional lookups into systems that already live on main. Every call is
    /// null-safe so the tutorial still compiles and runs if a play scene is thin.
    /// </summary>
    public static class IntroWorldLookup
    {
        public static bool IsMainMenu()
        {
            Scene scene = SceneManager.GetActiveScene();
            return GameFlow.IsMainMenuScene(scene);
        }

        public static bool IsPlayReady()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (GameFlow.IsPlayScene(scene))
                return true;

            NetworkManager nm = NetworkManager.Singleton;
            return nm != null && (nm.IsListening || nm.IsClient);
        }

        public static bool WorldHeld()
        {
            if (!CityPlayFlow.ShouldLoadCity())
                return false;
            return CityPlayFlow.HoldPlayers || !CityPlayFlow.CityReady;
        }

        public static bool CharacterCreatorOpen()
        {
            return CharacterCreatorScreen.IsOpen;
        }

        public static bool GraphicsPickerOpen()
        {
            CityGraphicsPicker picker = Object.FindAnyObjectByType<CityGraphicsPicker>();
            if (picker == null)
                return false;

            FieldInfo field = typeof(CityGraphicsPicker).GetField("_open", BindingFlags.Instance | BindingFlags.NonPublic);
            if (field == null)
                return false;
            object value = field.GetValue(picker);
            return value is bool open && open;
        }

        public static bool SessionOverlayOpen()
        {
            return CharacterCreatorOpen() || GraphicsPickerOpen();
        }

        public static bool TalkPressed()
        {
            Keyboard kb = Keyboard.current;
            if (kb != null && kb.eKey.wasPressedThisFrame)
                return true;
            Gamepad pad = Gamepad.current;
            return pad != null && pad.buttonWest.wasPressedThisFrame;
        }

        public static bool InteractKeyBusy(Vector3 playerPos)
        {
            BusinessInteractor interactor = BusinessInteractor.LocalInstance;
            if (interactor != null && interactor.FocusedBusiness != null)
                return true;
            return LocalPlayerNearSlot(playerPos);
        }

        public static bool NearMentor(PlayerController player, Transform mentor, float range = 3.6f)
        {
            if (player == null || mentor == null)
                return false;
            Vector3 delta = player.transform.position - mentor.position;
            delta.y = 0f;
            return delta.magnitude <= range;
        }

        public static PlayerController LocalPlayer()
        {
            return PlayerController.LocalPlayer;
        }

        public static Vector3 PlazaAnchor()
        {
            var slots = CityPlayFlow.FindPlazaSlots();
            if (slots != null && slots.Count > 0 && slots[0] != null)
                return slots[0].position;

            PlayerController local = LocalPlayer();
            return local != null ? local.transform.position : Vector3.zero;
        }

        public static bool PhoneOpen()
        {
            return PhoneHudGate.Installed && PhoneHudGate.IsPhoneOpen;
        }

        public static bool WalletAppOpen()
        {
            if (!PhoneOpen())
                return false;

            Text[] labels = Object.FindObjectsByType<Text>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
            for (int i = 0; i < labels.Length; i++)
            {
                Text label = labels[i];
                if (label == null || !label.isActiveAndEnabled)
                    continue;
                if (label.gameObject.name == "AppTitle" && label.text == "Wallet")
                    return true;
                if (!string.IsNullOrEmpty(label.text) && label.text.IndexOf("Balance  $", System.StringComparison.Ordinal) >= 0)
                    return true;
            }

            return false;
        }

        public static int LocalCompanyId()
        {
            PlayerController local = LocalPlayer();
            if (local == null || !local.IsSpawned)
                return -1;
            return local.CompanyId.Value;
        }

        public static int LocalCash()
        {
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            int companyId = LocalCompanyId();
            if (economy == null || !economy.IsSpawned || companyId < 0)
                return 0;
            return economy.GetCash(companyId);
        }

        public static int LocalOwnedCount()
        {
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            int companyId = LocalCompanyId();
            if (economy == null || !economy.IsSpawned || companyId < 0)
                return 0;
            return economy.GetOwnedBusinessCount(companyId);
        }

        public static bool SessionLooksFresh()
        {
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy == null || !economy.IsSpawned)
                return true;

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].IsOwned)
                    return false;
            }

            for (int companyId = 0; companyId < GameConfig.MaxPlayers; companyId++)
            {
                int cash = economy.GetCash(companyId);
                if (cash != 0 && cash != GameConfig.StartingCash)
                    return false;
            }

            SaveManager save = SaveManager.Instance;
            if (save != null && !string.IsNullOrEmpty(save.LastStatus) &&
                save.LastStatus.IndexOf("Loaded", System.StringComparison.OrdinalIgnoreCase) >= 0)
                return false;

            return true;
        }

        public static BusinessProperty FindBuyTarget()
        {
            BusinessProperty best = null;
            int bestPrice = int.MaxValue;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business == null || !business.IsSpawned || business.IsOwned)
                    continue;
                if (business.purchasePrice < bestPrice)
                {
                    bestPrice = business.purchasePrice;
                    best = business;
                }
            }

            return best;
        }

        public static BusinessProperty FindOwnedBusiness()
        {
            int companyId = LocalCompanyId();
            if (companyId < 0)
                return null;

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business != null && business.IsSpawned && business.OwnerCompanyId.Value == companyId)
                    return business;
            }

            return null;
        }

        public static bool OwnsBuilding(string buildingId)
        {
            if (string.IsNullOrEmpty(buildingId))
                return false;

            int index = -1;
            if (buildingId.StartsWith("Building_", System.StringComparison.OrdinalIgnoreCase))
            {
                int parsed;
                if (int.TryParse(buildingId.Substring("Building_".Length), out parsed) && parsed >= 1)
                    index = parsed - 1;
            }

            int companyId = LocalCompanyId();
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business == null || !business.IsSpawned)
                    continue;
                if (index >= 0 && business.businessIndex != index)
                    continue;
                if (business.OwnerCompanyId.Value == companyId)
                    return true;
            }

            return false;
        }

        public static SlotMachine FindNearestSlot(Vector3 from)
        {
            SlotMachine[] machines = Object.FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            SlotMachine best = null;
            float bestDist = float.MaxValue;
            for (int i = 0; i < machines.Length; i++)
            {
                SlotMachine machine = machines[i];
                if (machine == null)
                    continue;
                float dist = (machine.transform.position - from).sqrMagnitude;
                if (dist < bestDist)
                {
                    bestDist = dist;
                    best = machine;
                }
            }

            return best;
        }

        public static int SlotSpinSerial()
        {
            SlotMachine[] machines = Object.FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            int serial = 0;
            for (int i = 0; i < machines.Length; i++)
            {
                if (machines[i] != null && machines[i].IsSpawned)
                    serial += machines[i].SpinSequence.Value;
            }

            return serial;
        }

        public static bool LocalPlayerNearSlot(Vector3 from)
        {
            SlotMachine machine = FindNearestSlot(from);
            if (machine == null)
                return false;
            return Vector3.Distance(from, machine.transform.position) <= machine.InteractRange + 1.6f;
        }

        public static string SaveStatus()
        {
            SaveManager save = SaveManager.Instance;
            return save != null ? (save.LastStatus ?? string.Empty) : string.Empty;
        }

        public static bool SaveJustWrote()
        {
            string status = SaveStatus();
            return status.StartsWith("Saved", System.StringComparison.OrdinalIgnoreCase);
        }

        public static bool IsHost()
        {
            NetworkManager nm = NetworkManager.Singleton;
            return nm == null || !nm.IsListening || nm.IsServer;
        }

        public static string LocalPlayerKey()
        {
            PlayerController local = LocalPlayer();
            ulong clientId = local != null && local.IsSpawned ? local.OwnerClientId : 0UL;
            string steam = string.Empty;
            try
            {
                steam = SteamClientIdentity.GetSteamIdString(clientId);
            }
            catch (System.Exception)
            {
                steam = string.Empty;
            }

            if (!string.IsNullOrEmpty(steam))
                return "steam:" + steam;

            GameSettings.EnsureLoaded();
            int company = LocalCompanyId();
            string name = GameSettings.DisplayName ?? "Boss";
            return "local:" + name + ":c" + company + ":id" + clientId;
        }

        public static string LocalCompanyKey()
        {
            int company = LocalCompanyId();
            return company >= 0 ? "company:" + company : string.Empty;
        }
    }
}
