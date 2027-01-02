using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using Gabagool.Casino;
using Gabagool.Casino.Math;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.QA
{
    /// <summary>
    /// Every call from the autoplay runner into game code goes through this file.
    /// Direct calls use public APIs that exist at commit 955d2e1.
    /// Reflection is used only where the game keeps the action private (phone open/close).
    /// If a future commit renames something, fix it here.
    ///
    /// TODO adapters (none are required to compile against 955d2e1):
    /// - Phone open/close are private methods on PhoneRuntime. Reflection calls them.
    ///   If those methods disappear, the adapter falls back to queueing a Tab key press.
    /// - There is no public "teleport" on PlayerController. Recovery teleports copy the
    ///   game's own -autobuy pattern: disable CharacterController, set position, re-enable,
    ///   then NetworkTransform.Teleport.
    /// </summary>
    public static class AutoplayAdapters
    {
        // ---------- session ----------

        public static bool SessionListening()
        {
            NetworkManager nm = NetworkManager.Singleton;
            return nm != null && nm.IsListening;
        }

        public static bool IsServer()
        {
            NetworkManager nm = NetworkManager.Singleton;
            return nm != null && nm.IsServer;
        }

        public static bool IsClientOnly()
        {
            NetworkManager nm = NetworkManager.Singleton;
            return nm != null && nm.IsClient && !nm.IsServer;
        }

        public static int ConnectedPlayers()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsListening)
                return 0;
            if (nm.IsServer)
                return nm.ConnectedClientsIds.Count;
            return nm.IsConnectedClient ? 1 : 0;
        }

        public static PlayerController LocalPlayer()
        {
            PlayerController p = PlayerController.LocalPlayer;
            if (p == null || !p.IsSpawned || !p.IsOwner)
                return null;
            return p;
        }

        public static int CompanyOf(PlayerController player)
        {
            return player != null ? player.CompanyId.Value : -1;
        }

        public static bool PlayersHeld()
        {
            return CityPlayFlow.HoldPlayers;
        }

        public static bool CityLoaded()
        {
            return CityPlayFlow.IsCitySceneLoaded();
        }

        // ---------- movement ----------

        public static CharacterController ControllerOf(PlayerController player)
        {
            return player != null ? player.GetComponent<CharacterController>() : null;
        }

        /// <summary>
        /// Moves the local player with CharacterController.Move, the same call
        /// PlayerController.HandleMovement uses. Used only when keyboard injection
        /// produced no movement.
        /// </summary>
        public static void MoveWithController(PlayerController player, Vector3 worldDelta)
        {
            CharacterController cc = ControllerOf(player);
            if (cc == null || !cc.enabled)
                return;
            cc.Move(worldDelta);
        }

        public static void FaceDirection(PlayerController player, Vector3 flatDirection)
        {
            if (player == null)
                return;
            flatDirection.y = 0f;
            if (flatDirection.sqrMagnitude < 0.0001f)
                return;
            player.transform.rotation = Quaternion.LookRotation(flatDirection.normalized, Vector3.up);
        }

        public static void TeleportLocal(PlayerController player, Vector3 position)
        {
            if (player == null)
                return;
            CharacterController cc = ControllerOf(player);
            bool wasEnabled = cc != null && cc.enabled;
            if (cc != null)
                cc.enabled = false;
            player.transform.position = position;
            if (cc != null)
                cc.enabled = wasEnabled;
            NetworkTransform nt = player.GetComponent<NetworkTransform>();
            if (nt != null && player.IsOwner)
                nt.Teleport(position, player.transform.rotation, player.transform.localScale);
        }

        // ---------- keyboard injection (real input path) ----------

        private static Keyboard s_keyboard;

        public static Keyboard EnsureKeyboard()
        {
            if (Keyboard.current != null)
            {
                s_keyboard = Keyboard.current;
                return s_keyboard;
            }
            if (s_keyboard != null && s_keyboard.added)
                return s_keyboard;
            try
            {
                s_keyboard = InputSystem.AddDevice<Keyboard>();
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AUTOPLAY] INFO could not add a virtual keyboard: " + ex.Message);
                s_keyboard = null;
            }
            return s_keyboard;
        }

        public static bool QueueKeys(params Key[] pressed)
        {
            Keyboard kb = EnsureKeyboard();
            if (kb == null)
                return false;
            try
            {
                InputSystem.QueueStateEvent(kb, new KeyboardState(pressed));
                return true;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AUTOPLAY] INFO keyboard injection failed: " + ex.Message);
                return false;
            }
        }

        public static void ReleaseKeys()
        {
            QueueKeys();
        }

        // ---------- economy ----------

        public static CompanyEconomyManager Economy()
        {
            CompanyEconomyManager e = CompanyEconomyManager.Instance;
            return e != null && e.IsSpawned ? e : null;
        }

        public static int Cash(int companyId)
        {
            CompanyEconomyManager e = Economy();
            return e != null ? e.GetCash(companyId) : int.MinValue;
        }

        public static int OwnedCount(int companyId)
        {
            CompanyEconomyManager e = Economy();
            return e != null ? e.GetOwnedBusinessCount(companyId) : 0;
        }

        public static int IncomePerTick(int companyId)
        {
            CompanyEconomyManager e = Economy();
            return e != null ? e.GetTotalIncomePerTick(companyId) : 0;
        }

        public static List<BusinessProperty> Businesses()
        {
            var list = new List<BusinessProperty>();
            IReadOnlyList<BusinessProperty> all = BusinessProperty.All;
            for (int i = 0; i < all.Count; i++)
            {
                if (all[i] != null && all[i].IsSpawned)
                    list.Add(all[i]);
            }
            return list;
        }

        public static BusinessProperty FindBusiness(int businessIndex, string nameContains)
        {
            List<BusinessProperty> all = Businesses();
            if (!string.IsNullOrEmpty(nameContains))
            {
                for (int i = 0; i < all.Count; i++)
                {
                    if (all[i].businessName != null &&
                        all[i].businessName.IndexOf(nameContains, StringComparison.OrdinalIgnoreCase) >= 0)
                        return all[i];
                }
            }
            for (int i = 0; i < all.Count; i++)
            {
                if (all[i].businessIndex == businessIndex)
                    return all[i];
            }
            return null;
        }

        public static int OwnerOf(BusinessProperty business)
        {
            return business != null ? business.OwnerCompanyId.Value : BusinessProperty.UnownedCompanyId;
        }

        public static bool InPurchaseRange(BusinessProperty business, Vector3 playerPos)
        {
            return business != null && business.IsPlayerInRange(playerPos, 0.5f);
        }

        /// <summary>Same public entry the E key uses after BusinessInteractor focuses a register.</summary>
        public static void RequestPurchase(BusinessProperty business)
        {
            if (business != null)
                business.RequestPurchase();
        }

        public static string PurchaseFeedback()
        {
            BusinessInteractor interactor = BusinessInteractor.LocalInstance;
            return interactor != null ? interactor.FeedbackMessage : string.Empty;
        }

        // ---------- slots ----------

        public static List<SlotMachine> Slots()
        {
            var list = new List<SlotMachine>();
            SlotMachine[] found = UnityEngine.Object.FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            for (int i = 0; i < found.Length; i++)
            {
                if (found[i] != null && found[i].IsSpawned)
                    list.Add(found[i]);
            }
            list.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            return list;
        }

        /// <summary>Same public entry SlotMachineHud calls when E is pressed near a machine.</summary>
        public static void RequestSpin(SlotMachine machine)
        {
            if (machine != null)
                machine.RequestSpinFromLocalPlayer();
        }

        public static bool SlotInRange(SlotMachine machine)
        {
            return machine != null && machine.IsLocalPlayerInRange();
        }

        public static int ExpectedPayout(SlotMachine machine)
        {
            if (machine == null)
                return 0;
            SlotPaytableData data = machine.paytable != null
                ? machine.paytable.ToData()
                : SlotPaytableDefaults.CreateData();
            return SlotPaytableMath.EvaluatePayout(
                (SlotSymbol)machine.Reel0.Value,
                (SlotSymbol)machine.Reel1.Value,
                (SlotSymbol)machine.Reel2.Value,
                machine.BetAmount,
                data);
        }

        // ---------- save ----------

        public static SaveManager Saves()
        {
            return SaveManager.Instance;
        }

        /// <summary>F5 calls SaveManager.SaveQuicksave from SaveDebugInput.Update.</summary>
        public static bool SaveQuicksave()
        {
            SaveManager m = SaveManager.Instance;
            return m != null && m.SaveQuicksave();
        }

        /// <summary>F9 calls SaveManager.LoadMostRecent from SaveDebugInput.Update.</summary>
        public static bool LoadMostRecent()
        {
            SaveManager m = SaveManager.Instance;
            return m != null && m.LoadMostRecent();
        }

        public static string QuicksavePath()
        {
            SaveManager m = SaveManager.Instance;
            if (m == null || m.Store == null)
                return null;
            string slot = m.Config != null && !string.IsNullOrEmpty(m.Config.quicksaveSlotId)
                ? m.Config.quicksaveSlotId
                : SaveFormat.QuicksaveSlotId;
            return m.Store.GetSlotPath(slot);
        }

        public static bool TryReadQuicksaveEconomy(out int[] cash, out Dictionary<int, int> owners, out string error)
        {
            cash = null;
            owners = new Dictionary<int, int>();
            error = null;
            SaveManager m = SaveManager.Instance;
            if (m == null || m.Store == null)
            {
                error = "SaveManager missing";
                return false;
            }
            string slot = m.Config != null && !string.IsNullOrEmpty(m.Config.quicksaveSlotId)
                ? m.Config.quicksaveSlotId
                : SaveFormat.QuicksaveSlotId;
            if (!m.Store.TryReadSlot(slot, out SaveFileDto file, out string readError))
            {
                error = readError;
                return false;
            }
            if (file == null || file.blobs == null)
            {
                error = "save has no blobs";
                return false;
            }
            for (int i = 0; i < file.blobs.Length; i++)
            {
                SaveBlobDto blob = file.blobs[i];
                if (blob == null || blob.key != "economy.companies")
                    continue;
                EconomySaveView view = JsonUtility.FromJson<EconomySaveView>(blob.json);
                if (view == null)
                {
                    error = "economy blob did not parse";
                    return false;
                }
                cash = view.companyCash;
                if (view.businesses != null)
                {
                    for (int b = 0; b < view.businesses.Length; b++)
                    {
                        if (view.businesses[b] != null)
                            owners[view.businesses[b].businessIndex] = view.businesses[b].ownerCompanyId;
                    }
                }
                return true;
            }
            error = "economy.companies blob missing";
            return false;
        }

        [Serializable]
        private class EconomySaveView
        {
            public int[] companyCash;
            public BusinessOwnerView[] businesses;
        }

        [Serializable]
        private class BusinessOwnerView
        {
            public int businessIndex;
            public int ownerCompanyId;
        }

        // ---------- phone ----------

        public static bool PhoneIsOpen()
        {
            return PhoneHudGate.IsPhoneOpen;
        }

        public static bool PhoneInstalled()
        {
            return PhoneHudGate.Installed || UnityEngine.Object.FindAnyObjectByType<PhoneRuntime>() != null;
        }

        /// <summary>
        /// Opens or closes the phone through PhoneRuntime's private OpenPhone / ClosePhone,
        /// which are what Tab, P, View, and Esc call. Returns false if reflection cannot find them.
        /// </summary>
        public static bool SetPhoneOpen(bool open)
        {
            PhoneRuntime runtime = UnityEngine.Object.FindAnyObjectByType<PhoneRuntime>();
            if (runtime == null)
                return false;
            string methodName = open ? "OpenPhone" : "ClosePhone";
            MethodInfo method = typeof(PhoneRuntime).GetMethod(methodName, BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
            if (method == null)
                return false;
            try
            {
                if (open)
                    method.Invoke(runtime, null);
                else
                    method.Invoke(runtime, new object[] { true });
                return true;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AUTOPLAY] INFO phone reflection failed: " + ex.Message);
                return false;
            }
        }

        // ---------- sync files (same machine) ----------

        public static string SyncDirectory()
        {
            string custom = AutoplayBootstrap.GetArg("-autoplaySyncDir", null);
            if (!string.IsNullOrEmpty(custom))
                return custom;
            return Path.Combine(Application.persistentDataPath, "AutoplaySync");
        }

        public static void WriteSync(string name, string contents)
        {
            try
            {
                string dir = SyncDirectory();
                Directory.CreateDirectory(dir);
                File.WriteAllText(Path.Combine(dir, name), contents ?? string.Empty);
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AUTOPLAY] INFO sync write failed: " + ex.Message);
            }
        }

        public static bool SyncExists(string name)
        {
            try
            {
                return File.Exists(Path.Combine(SyncDirectory(), name));
            }
            catch
            {
                return false;
            }
        }

        public static string ReadSync(string name)
        {
            try
            {
                string path = Path.Combine(SyncDirectory(), name);
                return File.Exists(path) ? File.ReadAllText(path) : null;
            }
            catch
            {
                return null;
            }
        }

        public static void ClearSyncDirectory()
        {
            try
            {
                string dir = SyncDirectory();
                if (Directory.Exists(dir))
                    Directory.Delete(dir, true);
                Directory.CreateDirectory(dir);
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[AUTOPLAY] INFO sync clear failed: " + ex.Message);
            }
        }
    }
}
