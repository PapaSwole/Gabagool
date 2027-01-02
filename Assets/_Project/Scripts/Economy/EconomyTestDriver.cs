using System;
using System.Collections;
using System.Text;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using Gabagool.Casino;
using Gabagool.Player;

namespace Gabagool.Economy
{
    /// <summary>
    /// Test-only driver, enabled with -economytest. Host buys and upgrades businesses and spins slots;
    /// every peer logs synced cash, ownership, tiers and milestone masks.
    /// </summary>
    public class EconomyTestDriver : MonoBehaviour
    {
        private static bool HasArg(string name)
        {
            foreach (string a in Environment.GetCommandLineArgs())
                if (string.Equals(a, name, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (!HasArg("-economytest")) return;
            var go = new GameObject("EconomyTestDriver");
            DontDestroyOnLoad(go);
            go.AddComponent<EconomyTestDriver>();
        }

        private void Start()
        {
            StartCoroutine(Run());
            StartCoroutine(LogLoop());
        }

        private static PlayerController Local()
        {
            return PlayerController.LocalPlayer;
        }

        private IEnumerator WaitForReady()
        {
            float deadline = Time.realtimeSinceStartup + 90f;
            while (Time.realtimeSinceStartup < deadline)
            {
                if (Local() != null && Local().IsSpawned &&
                    CompanyEconomyManager.Instance != null && CompanyEconomyManager.Instance.IsSpawned &&
                    BusinessProperty.All.Count >= 4)
                    yield break;
                yield return new WaitForSeconds(0.5f);
            }
            Debug.LogWarning("[Gabagool][EconTest] Timed out waiting for session.");
        }

        private static void Teleport(PlayerController p, Vector3 pos)
        {
            var cc = p.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            p.transform.position = pos;
            if (cc != null) cc.enabled = true;
            // Position is set directly above; NetworkTransform.Teleport logs an error for owner-authoritative transforms.
        }

        private static BusinessProperty FindBusiness(int index)
        {
            foreach (var b in BusinessProperty.All)
                if (b != null && b.businessIndex == index) return b;
            return null;
        }

        private IEnumerator StandAtBusiness(int index)
        {
            BusinessProperty b = FindBusiness(index);
            PlayerController p = Local();
            if (b == null || p == null) yield break;
            Vector3 stand = b.transform.position + b.transform.forward * 0.8f;
            stand.y = p.transform.position.y;
            Teleport(p, stand);
            yield return new WaitForSeconds(0.8f);
        }

        private IEnumerator Run()
        {
            yield return WaitForReady();
            yield return new WaitForSeconds(4f);

            var nm = NetworkManager.Singleton;
            bool isHost = nm != null && nm.IsServer;
            int company = Local() != null ? Local().CompanyId.Value : -1;
            Debug.Log("[Gabagool][EconTest] Start isHost=" + isHost + " company=" + company + " businesses=" + BusinessProperty.All.Count);
            if (!isHost) yield break;

            var econ = CompanyEconomyManager.Instance;

            // 1. Buy Lucky 7 Diner.
            yield return StandAtBusiness(0);
            BusinessProperty diner = FindBusiness(0);
            Debug.Log("[Gabagool][EconTest] BuyDiner before cash=" + econ.GetCash(company) + " price=" + diner.purchasePrice);
            diner.RequestPurchase();
            yield return new WaitForSeconds(2.5f);
            yield return Shot("after_buy_diner");
            Debug.Log("[Gabagool][EconTest] BuyDiner after cash=" + econ.GetCash(company) + " owner=" + diner.OwnerCompanyId.Value + " tier=" + diner.CurrentTier + " incomePerDay=" + diner.IncomePerDay + " milestones=" + econ.GetMilestoneMask(company));

            // 2. Income ticks for ~20 s.
            int cashBeforeIncome = econ.GetCash(company);
            yield return new WaitForSeconds(20f);
            Debug.Log("[Gabagool][EconTest] IncomeWindow cashBefore=" + cashBeforeIncome + " cashAfter=" + econ.GetCash(company) + " delta=" + (econ.GetCash(company) - cashBeforeIncome));

            // 5. Buy Neon Lounge and High Roller Pawn to reach 3 businesses (Neon Nights).
            foreach (int idx in new[] { 1, 2 })
            {
                yield return StandAtBusiness(idx);
                BusinessProperty b = FindBusiness(idx);
                int before = econ.GetCash(company);
                b.RequestPurchase();
                yield return new WaitForSeconds(2.5f);
                Debug.Log("[Gabagool][EconTest] Buy name=" + b.businessName + " cashBefore=" + before + " cashAfter=" + econ.GetCash(company) + " owner=" + b.OwnerCompanyId.Value + " owned=" + econ.GetOwnedBusinessCount(company) + " milestones=" + econ.GetMilestoneMask(company));
            }

            // 3. Upgrade diner tier 1 -> 2 -> 3.
            for (int u = 0; u < 2; u++)
            {
                yield return StandAtBusiness(0);
                int tierBefore = diner.CurrentTier;
                int cost = diner.NextUpgradeCost;
                int cashBefore = econ.GetCash(company);
                diner.RequestUpgrade();
                yield return new WaitForSeconds(1.5f);
                Debug.Log("[Gabagool][EconTest] UpgradeDiner tierBefore=" + tierBefore + " cost=" + cost + " cashBefore=" + cashBefore + " tierAfter=" + diner.CurrentTier + " cashAfter=" + econ.GetCash(company) + " incomePerDay=" + diner.IncomePerDay);
            }

            // 4. Slots.
            SlotMachine slot = FindFirstObjectByType<SlotMachine>();
            if (slot != null)
            {
                PlayerController p = Local();
                Vector3 stand = slot.transform.position + slot.transform.forward * 0.9f;
                stand.y = p.transform.position.y;
                Teleport(p, stand);
                yield return new WaitForSeconds(1f);
                for (int s = 0; s < 14; s++)
                {
                    int before = econ.GetCash(company);
                    slot.RequestSpinFromLocalPlayer();
                    yield return new WaitForSeconds(slot.spinDuration + 0.8f);
                    Debug.Log("[Gabagool][EconTest] SlotSpin n=" + (s + 1) + " cashBefore=" + before + " cashAfter=" + econ.GetCash(company) + " payout=" + slot.LastPayout.Value + " reels=" + (Gabagool.Casino.Math.SlotSymbol)slot.Reel0.Value + "," + (Gabagool.Casino.Math.SlotSymbol)slot.Reel1.Value + "," + (Gabagool.Casino.Math.SlotSymbol)slot.Reel2.Value + " seq=" + slot.SpinSequence.Value);
                }
            }
            else
            {
                Debug.LogWarning("[Gabagool][EconTest] No slot machine found.");
            }

            // 6. Back to the diner so the upgrade prompt is on screen for a screenshot.
            yield return StandAtBusiness(0);
            Debug.Log("[Gabagool][EconTest] Done");
            yield return new WaitForSeconds(1f);
            yield return Shot("final_diner_prompt");
        }

        private IEnumerator Shot(string name)
        {
            string dir = ArgValue("-econshots");
            if (string.IsNullOrEmpty(dir)) yield break;
            yield return new WaitForEndOfFrame();
            string path = System.IO.Path.Combine(dir, name + (NetworkManager.Singleton != null && NetworkManager.Singleton.IsServer ? "_host" : "_client") + ".png");
            ScreenCapture.CaptureScreenshot(path);
            Debug.Log("[Gabagool][EconTest] Screenshot " + path);
            yield return new WaitForSeconds(0.5f);
        }

        private static string ArgValue(string name)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
                if (string.Equals(args[i], name, StringComparison.OrdinalIgnoreCase)) return args[i + 1];
            return null;
        }

        private IEnumerator LogLoop()
        {
            yield return WaitForReady();
            while (true)
            {
                var nm = NetworkManager.Singleton;
                var econ = CompanyEconomyManager.Instance;
                PlayerController p = Local();
                if (nm != null && econ != null && p != null)
                {
                    var sb = new StringBuilder();
                    sb.Append("[Gabagool][EconTest] Sync role=" + (nm.IsServer ? "server" : "client") + " localCompany=" + p.CompanyId.Value + " cash=[");
                    for (int c = 0; c < 4; c++) sb.Append(econ.GetCash(c)).Append(c < 3 ? "," : "");
                    sb.Append("] milestones=[");
                    for (int c = 0; c < 4; c++) sb.Append(econ.GetMilestoneMask(c)).Append(c < 3 ? "," : "");
                    sb.Append("] biz=[");
                    foreach (var b in BusinessProperty.All)
                        if (b != null) sb.Append(b.businessIndex + ":" + b.OwnerCompanyId.Value + ":T" + b.CurrentTier + ":" + b.IncomePerDay + "/day ");
                    sb.Append("]");
                    Debug.Log(sb.ToString());
                }
                yield return new WaitForSeconds(3f);
            }
        }
    }
}
