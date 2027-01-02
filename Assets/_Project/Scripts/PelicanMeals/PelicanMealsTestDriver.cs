using System;
using System.Collections;
using System.IO;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using Gabagool.Economy;
using Gabagool.Player;
using Gabagool.World;

namespace Gabagool.PelicanMeals
{
    /// <summary>
    /// Command-line test driver (-pelicantest host|client). Host buys Pelican Meals,
    /// warms an order, delivers it, checks income; client checks the same state synced.
    /// Screenshots are rendered by an offscreen camera to PNG files.
    /// </summary>
    public class PelicanMealsTestDriver : MonoBehaviour
    {
        private string _role;
        private string _shotDir;
        private string _resultPath;
        private int _fails;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            string[] args = Environment.GetCommandLineArgs();
            string role = null, shots = null;
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "-pelicantest", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length) role = args[i + 1];
                if (string.Equals(args[i], "-pelicanshots", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length) shots = args[i + 1];
            }
            if (role == null) return;
            var go = new GameObject("PelicanMealsTestDriver");
            DontDestroyOnLoad(go);
            var d = go.AddComponent<PelicanMealsTestDriver>();
            d._role = role.ToLowerInvariant();
            d._shotDir = shots ?? Path.Combine(Application.persistentDataPath, "pelican-shots");
        }

        private void Start()
        {
            Directory.CreateDirectory(_shotDir);
            _resultPath = Path.Combine(_shotDir, "result_" + _role + ".txt");
            File.WriteAllText(_resultPath, "start " + _role + "\n");
            Application.logMessageReceived += OnLog;
            AudioListener.volume = 0f;
            AudioListener.pause = true;
            StartCoroutine(_role == "client" ? RunClient() : RunHost());
        }

        private void OnLog(string condition, string stackTrace, LogType type)
        {
            if (type == LogType.Exception || type == LogType.Error || type == LogType.Assert)
                Append("ERRORLOG " + type + ": " + condition);
        }

        private void Append(string s)
        {
            try { File.AppendAllText(_resultPath, s + "\n"); } catch { }
            Debug.Log("[PelicanTest] " + s);
        }

        private void Check(bool ok, string what)
        {
            if (!ok) _fails++;
            Append((ok ? "PASS " : "FAIL ") + what);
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
                var nm = NetworkManager.Singleton;
                if (nm != null && nm.IsListening && Local() != null && Local().IsSpawned &&
                    PelicanMealsBusiness.Instance != null && PelicanMealsBusiness.Instance.IsSpawned &&
                    CompanyEconomyManager.Instance != null && CompanyEconomyManager.Instance.IsSpawned)
                    yield break;
                yield return new WaitForSeconds(0.5f);
            }
        }

        private static void Teleport(PlayerController p, Vector3 pos, Vector3 lookAt)
        {
            var cc = p.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            p.transform.position = pos;
            Vector3 dir = lookAt - pos; dir.y = 0f;
            if (dir.sqrMagnitude > 0.01f) p.transform.rotation = Quaternion.LookRotation(dir);
            if (cc != null) cc.enabled = true;
            var nt = p.GetComponent<NetworkTransform>();
            if (nt != null) nt.Teleport(pos, p.transform.rotation, p.transform.localScale);
        }

        private static float GroundY(Vector3 p, float fallback)
        {
            if (Physics.Raycast(p + Vector3.up * 200f, Vector3.down, out RaycastHit hit, 400f)) return hit.point.y;
            return fallback;
        }

        private static Vector3 WarmSpot(Transform b)
        {
            Vector3 w = b.TransformPoint(PelicanMealsBusiness.LocalWarming + new Vector3(2f, 0f, 0f));
            w.y = b.position.y + 0.3f;
            return w;
        }

        private IEnumerator RunHost()
        {
            yield return WaitForReady();
            var biz = PelicanMealsBusiness.Instance;
            var me = Local();
            if (biz == null || me == null)
            {
                Append("FAIL setup: pelican spawned=" + (biz != null) + " player=" + (me != null));
                Append("DONE fails=1");
                yield break;
            }
            yield return new WaitForSeconds(6f); // let city cells stream around spawn
            Transform b = biz.transform;
            Append("INFO building=" + b.position + " company=" + me.CompanyId.Value);

            // Stand near the shop so the Arts District streams in.
            Vector3 front = b.TransformPoint(new Vector3(PelicanMealsLayout.HalfDepth + 12f, 0f, 0f));
            front.y = b.position.y + 0.3f;
            Teleport(me, front, b.position);
            yield return new WaitForSeconds(8f);
            Append("INFO ground near shop y=" + GroundY(front, -999f) + " building y=" + b.position.y);

            // Screenshots: day exterior, night exterior.
            var tod = TimeOfDayManager.Instance;
            if (tod != null && tod.IsServer) tod.SyncedTimeOfDayHours.Value = 12f;
            yield return new WaitForSeconds(3f);
            Shot("exterior_day", b.TransformPoint(new Vector3(48f, 17f, 30f)), b.TransformPoint(new Vector3(-4f, 9f, 0f)));
            Shot("exterior_day_front", b.TransformPoint(new Vector3(40f, 6f, -4f)), b.TransformPoint(new Vector3(0f, 8f, 0f)));
            yield return null;
            if (tod != null && tod.IsServer) tod.SyncedTimeOfDayHours.Value = 22.5f;
            yield return new WaitForSeconds(4f);
            Shot("exterior_night", b.TransformPoint(new Vector3(48f, 17f, 30f)), b.TransformPoint(new Vector3(-4f, 9f, 0f)));
            Shot("exterior_night_front", b.TransformPoint(new Vector3(40f, 6f, -4f)), b.TransformPoint(new Vector3(0f, 8f, 0f)));

            // Interior shots from just inside the door and from the kitchen side.
            Shot("fridge_wall", b.TransformPoint(new Vector3(13.8f, 1.9f, 0f)), b.TransformPoint(new Vector3(8f, 1.9f, 0f)));
            Shot("fridge_wall_angle", b.TransformPoint(new Vector3(13.5f, 2.2f, 6.5f)), b.TransformPoint(new Vector3(8f, 1.8f, -2f)));
            Shot("kitchen_warmers", b.TransformPoint(new Vector3(-3.5f, 2.0f, 1.5f)), b.TransformPoint(new Vector3(-11f, 1.4f, 7f)));
            Shot("kitchen_ovens", b.TransformPoint(new Vector3(-9.5f, 1.8f, 8f)), b.TransformPoint(new Vector3(-13.6f, 1.2f, 8f)));
            Shot("interior_overview", b.TransformPoint(new Vector3(12f, 3.6f, -12f)), b.TransformPoint(new Vector3(-10f, 1f, 6f)));

            var economy = CompanyEconomyManager.Instance;
            int company = me.CompanyId.Value;
            var prop = biz.Property;

            // Buy with E at the podium.
            Vector3 podium = b.TransformPoint(new Vector3(PelicanMealsLayout.HalfDepth + 4f, 0f, 3.2f));
            podium.y = b.position.y + 0.3f;
            Teleport(me, podium + new Vector3(1.2f, 0f, 0f), podium);
            yield return new WaitForSeconds(1f);
            int cashBefore = economy.GetCash(company);
            prop.RequestPurchase();
            yield return new WaitForSeconds(1.5f);
            int cashAfterBuy = economy.GetCash(company);
            Check(prop.OwnerCompanyId.Value == company, "buy: owner=" + prop.OwnerCompanyId.Value + " company=" + company);
            Check(cashBefore - cashAfterBuy == PelicanMealsBusiness.PurchasePrice, "buy: cash " + cashBefore + " -> " + cashAfterBuy);
            File.WriteAllText(Path.Combine(_shotDir, "phase_bought.txt"), "bought");

            // Income over ~16 s.
            int passive0 = biz.PassiveIncomePaid.Value;
            int stock0 = biz.FridgeStock.Value;
            yield return new WaitForSeconds(16f);
            int passive1 = biz.PassiveIncomePaid.Value;
            Append("INFO passive paid " + passive0 + " -> " + passive1 + " cash=" + economy.GetCash(company) + " stock " + stock0 + " -> " + biz.FridgeStock.Value);
            Check(passive1 - passive0 >= 20, "income: passive +" + (passive1 - passive0) + " in 16s (expect ~26)");

            // Fridge: take a cold meal and eat it (buff).
            Vector3 fridge = b.TransformPoint(new Vector3(10.5f, 0f, 0f));
            fridge.y = b.position.y + 0.3f;
            Teleport(me, fridge, b.TransformPoint(new Vector3(8f, 0f, 0f)));
            yield return new WaitForSeconds(0.8f);
            int stockBefore = biz.FridgeStock.Value;
            biz.RequestAction(PelicanMealsBusiness.ActBuyCold);
            yield return new WaitForSeconds(0.8f);
            Check(biz.GetCarry(me.OwnerClientId).Kind == 1 && biz.FridgeStock.Value == stockBefore - 1, "fridge: cold meal taken, stock " + stockBefore + " -> " + biz.FridgeStock.Value);
            biz.RequestAction(PelicanMealsBusiness.ActEat);
            yield return new WaitForSeconds(0.8f);
            Check(biz.HasBuff(me.OwnerClientId), "eat buff active");
            Shot("fridge_wall_player", b.TransformPoint(new Vector3(13.8f, 1.9f, 0f)), b.TransformPoint(new Vector3(8f, 1.9f, 0f)));

            // Restock tray.
            Vector3 staging = b.TransformPoint(PelicanMealsBusiness.LocalStaging + new Vector3(1.5f, 0f, 0f));
            staging.y = b.position.y + 0.3f;
            Teleport(me, staging, b.TransformPoint(PelicanMealsBusiness.LocalStaging));
            yield return new WaitForSeconds(0.8f);
            biz.RequestAction(PelicanMealsBusiness.ActTakeTray);
            yield return new WaitForSeconds(0.8f);
            bool gotTray = biz.GetCarry(me.OwnerClientId).Kind == 3;
            Teleport(me, fridge, b.TransformPoint(new Vector3(8f, 0f, 0f)));
            yield return new WaitForSeconds(0.8f);
            int stockPre = biz.FridgeStock.Value;
            biz.RequestAction(PelicanMealsBusiness.ActStockFridge);
            yield return new WaitForSeconds(0.8f);
            Check(gotTray && biz.FridgeStock.Value > stockPre, "restock: tray=" + gotTray + " stock " + stockPre + " -> " + biz.FridgeStock.Value);

            // Equipment: buy fridge upgrade 1 ($200) and warmer 1 ($120) as owner.
            int cashEq = economy.GetCash(company);
            biz.RequestAction(PelicanMealsBusiness.ActBuyFridge);
            yield return new WaitForSeconds(0.8f);
            Check(biz.BoughtFridges.Value == 1 && cashEq - economy.GetCash(company) >= 200 && cashEq - economy.GetCash(company) < 230, "fridge upgrade bought: count=" + biz.BoughtFridges.Value + " spent=" + (cashEq - economy.GetCash(company)) + " capacity=" + biz.FridgeCapacityTotal);
            Teleport(me, WarmSpot(b), b.TransformPoint(PelicanMealsBusiness.LocalWarming));
            yield return new WaitForSeconds(0.8f);
            cashEq = economy.GetCash(company);
            biz.RequestAction(PelicanMealsBusiness.ActBuyWarmer);
            yield return new WaitForSeconds(0.8f);
            Check(biz.BoughtWarmers.Value == 1 && cashEq - economy.GetCash(company) >= 120 && cashEq - economy.GetCash(company) < 150, "warmer upgrade bought: count=" + biz.BoughtWarmers.Value + " spent=" + (cashEq - economy.GetCash(company)));

            // Hot order: take, warm, pick up.
            Vector3 board = b.TransformPoint(PelicanMealsBusiness.LocalOrderBoard + new Vector3(1.5f, 0f, 0f));
            board.y = b.position.y + 0.3f;
            Teleport(me, board, b.TransformPoint(PelicanMealsBusiness.LocalOrderBoard));
            yield return new WaitForSeconds(0.8f);
            biz.RequestAction(PelicanMealsBusiness.ActTakeOrder);
            yield return new WaitForSeconds(0.8f);
            Check(biz.GetCarry(me.OwnerClientId).Kind == 2, "order taken (kind=" + biz.GetCarry(me.OwnerClientId).Kind + ")");

            Vector3 warm = b.TransformPoint(PelicanMealsBusiness.LocalWarming + new Vector3(2f, 0f, 0f));
            warm.y = b.position.y + 0.3f;
            Teleport(me, warm, b.TransformPoint(PelicanMealsBusiness.LocalWarming));
            yield return new WaitForSeconds(0.8f);
            biz.RequestAction(PelicanMealsBusiness.ActWarm);
            yield return new WaitForSeconds(0.8f);
            Check(biz.GetCarry(me.OwnerClientId).Kind == 0 && biz.OvenOrders.Value >= 1, "warming started oven=" + biz.OvenOrders.Value);
            Shot("kitchen_warmers_active", b.TransformPoint(new Vector3(-3.5f, 2.0f, 1.5f)), b.TransformPoint(new Vector3(-11f, 1.4f, 7f)));
            yield return new WaitForSeconds(13f);
            Check(biz.WarmReady.Value >= 1, "order warmed, ready=" + biz.WarmReady.Value);

            Vector3 pickup = b.TransformPoint(PelicanMealsBusiness.LocalWarmerPickup + new Vector3(1.5f, 0f, 0f));
            pickup.y = b.position.y + 0.3f;
            Teleport(me, pickup, b.TransformPoint(PelicanMealsBusiness.LocalWarmerPickup));
            yield return new WaitForSeconds(0.8f);
            int cashPrePick = economy.GetCash(company);
            biz.RequestAction(PelicanMealsBusiness.ActPickupWarm);
            yield return new WaitForSeconds(0.8f);
            Check(biz.LastDeliveryCost.Value == 24 && cashPrePick - economy.GetCash(company) >= 24 && cashPrePick - economy.GetCash(company) < 30, "delivery cost charged: " + biz.LastDeliveryCost.Value + " cash " + cashPrePick + " -> " + economy.GetCash(company));
            var carry = biz.GetCarry(me.OwnerClientId);
            Check(carry.Kind == 4, "warm order collected kind=" + carry.Kind + " heat=" + biz.CurrentHeat(carry).ToString("F1"));

            // Let it cool a little so the heat decay is visible, then deliver.
            yield return new WaitForSeconds(10f);
            carry = biz.GetCarry(me.OwnerClientId);
            float heat = biz.CurrentHeat(carry);
            Check(heat < 100f && heat > 90f, "heat decayed to " + heat.ToString("F1") + " after 10s");

            Vector3 drop = biz.DropOffPosition;
            drop.y += 0.3f;
            Teleport(me, drop + new Vector3(1.5f, 0f, 0f), drop);
            yield return new WaitForSeconds(1.5f);
            Shot("dropoff", drop + new Vector3(8f, 4f, 8f), drop + Vector3.up * 1.5f);
            int cashPre = economy.GetCash(company);
            carry = biz.GetCarry(me.OwnerClientId);
            heat = biz.CurrentHeat(carry);
            string label;
            int expected = biz.DeliveryPayout(heat, out label);
            biz.RequestAction(PelicanMealsBusiness.ActDeliver);
            yield return new WaitForSeconds(1.5f);
            int cashPost = economy.GetCash(company);
            Check(biz.DeliveriesCompleted.Value == 1, "delivery completed count=" + biz.DeliveriesCompleted.Value);
            Check(biz.LastDeliveryPayout.Value == expected, "delivery payout=" + biz.LastDeliveryPayout.Value + " expected=" + expected + " heat=" + heat.ToString("F1") + " " + label);
            Append("INFO cash before delivery " + cashPre + " after " + cashPost + " (includes passive income)");
            Check(cashPost - cashPre >= expected, "delivery paid: cash delta " + (cashPost - cashPre) + " >= " + expected);
            Check(biz.GetCarry(me.OwnerClientId).Kind == 0, "carry cleared after delivery");

            File.WriteAllText(Path.Combine(_shotDir, "phase_delivered.txt"), "delivered");
            // Wait for the client to record its synced view.
            float deadline = Time.realtimeSinceStartup + 40f;
            while (Time.realtimeSinceStartup < deadline && !File.Exists(Path.Combine(_shotDir, "client_done.txt")))
                yield return new WaitForSeconds(1f);
            Append("INFO final owner=" + prop.OwnerCompanyId.Value + " tier=" + biz.Tier.Value + " stock=" + biz.FridgeStock.Value + " deliveries=" + biz.DeliveriesCompleted.Value + " cash=" + economy.GetCash(company));
            Append("DONE fails=" + _fails);
            yield return new WaitForSeconds(2f);
            Application.Quit();
        }

        private IEnumerator RunClient()
        {
            yield return WaitForReady();
            var biz = PelicanMealsBusiness.Instance;
            if (biz == null)
            {
                Append("FAIL client: pelican not spawned");
                Append("DONE fails=1");
                yield break;
            }
            Append("INFO client sees building at " + biz.transform.position + " spawned=" + biz.IsSpawned);
            float deadline = Time.realtimeSinceStartup + 240f;
            bool sawOwned = false, sawDelivery = false;
            while (Time.realtimeSinceStartup < deadline)
            {
                var prop = biz.Property;
                if (!sawOwned && prop != null && prop.OwnerCompanyId.Value >= 0)
                {
                    sawOwned = true;
                    Append("SYNC client sees owner=" + prop.OwnerCompanyId.Value);
                }
                if (File.Exists(Path.Combine(_shotDir, "phase_delivered.txt")))
                {
                    sawDelivery = true;
                    break;
                }
                yield return new WaitForSeconds(0.5f);
            }
            yield return new WaitForSeconds(1f);
            var p = biz.Property;
            Check(sawOwned && p != null && p.OwnerCompanyId.Value >= 0, "client sync: owner=" + (p != null ? p.OwnerCompanyId.Value : -99));
            Check(sawDelivery && biz.DeliveriesCompleted.Value >= 1, "client sync: deliveries=" + biz.DeliveriesCompleted.Value + " lastPayout=" + biz.LastDeliveryPayout.Value);
            Append("INFO client stock=" + biz.FridgeStock.Value + " tier=" + biz.Tier.Value + " passive=" + biz.PassiveIncomePaid.Value + " cash0=" + CompanyEconomyManager.Instance.GetCash(0));
            Append("DONE fails=" + _fails);
            File.WriteAllText(Path.Combine(_shotDir, "client_done.txt"), "done");
            yield return new WaitForSeconds(2f);
            Application.Quit();
        }

        private void Shot(string name, Vector3 camPos, Vector3 lookAt)
        {
            try
            {
                var go = new GameObject("PelicanShotCam");
                var cam = go.AddComponent<Camera>();
                cam.transform.position = camPos;
                cam.transform.LookAt(lookAt);
                cam.fieldOfView = 60f;
                cam.nearClipPlane = 0.1f;
                cam.farClipPlane = 1500f;
                var main = Camera.main;
                if (main != null)
                {
                    cam.clearFlags = main.clearFlags;
                    cam.backgroundColor = main.backgroundColor;
                    cam.cullingMask = main.cullingMask;
                }
                var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32);
                cam.targetTexture = rt;
                cam.Render();
                var prev = RenderTexture.active;
                RenderTexture.active = rt;
                var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0);
                tex.Apply();
                RenderTexture.active = prev;
                cam.targetTexture = null;
                string path = Path.Combine(_shotDir, name + ".png");
                File.WriteAllBytes(path, tex.EncodeToPNG());
                Destroy(tex);
                rt.Release();
                Destroy(go);
                Append("SHOT " + path);
            }
            catch (Exception ex)
            {
                Append("SHOT FAIL " + name + " " + ex.Message);
            }
        }
    }
}
