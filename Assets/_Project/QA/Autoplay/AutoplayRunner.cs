using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Casino;
using Gabagool.Economy;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.QA
{
    /// <summary>
    /// Command-line playtest. Created only by AutoplayBootstrap when -autoplay is present.
    /// Each step logs "[AUTOPLAY] PASS <step>" or "[AUTOPLAY] FAIL <step>: <reason>".
    /// </summary>
    public sealed class AutoplayRunner : MonoBehaviour
    {
        private const string IdSpawn = "spawn";
        private const string IdWaitPlayers = "wait-players";
        private const string IdWalk = "walk";
        private const string IdBuy = "buy";
        private const string IdIncome = "income";
        private const string IdSlots = "slots";
        private const string IdSave = "save";
        private const string IdLoad = "load";
        private const string IdPhone = "phone";
        private const string IdKillHeight = "killheight";

        private string _role = "host";
        private int _expectedPlayers = 1;
        private int _clientIndex;
        private float _globalTimeout = 300f;
        private float _spawnTimeout = 90f;
        private float _lobbyTimeout = 120f;
        private float _waypointTimeout = 25f;
        private float _stuckSeconds = 6f;
        private float _incomeTimeout = 20f;
        private float _killY = -5f;
        private float _arriveRadius = 2.4f;
        private int _spinCount = 5;
        private bool _allowTeleport = true;
        private bool _quit = true;
        private bool _cityRoute = true;

        private readonly List<string> _passed = new List<string>();
        private readonly List<string> _failed = new List<string>();
        private bool _finished;
        private bool _killTripped;
        private float _startedAt;
        private PlayerController _player;
        private int _company = -1;

        private void Start()
        {
            ParseArgs();
            _startedAt = Time.realtimeSinceStartup;
            Application.runInBackground = true;
            if (_role == "host")
                AutoplayAdapters.ClearSyncDirectory();
            Info("role=" + _role + " players=" + _expectedPlayers + " clientIndex=" + _clientIndex +
                 " killY=" + _killY.ToString(CultureInfo.InvariantCulture) +
                 " globalTimeout=" + _globalTimeout.ToString(CultureInfo.InvariantCulture));
            StartCoroutine(Run());
        }

        private void Update()
        {
            if (Gabagool.Characters.CharacterCreatorScreen.IsOpen && Gabagool.Characters.CharacterCreatorScreen.Instance != null)
            {
                Gabagool.Characters.CharacterCreatorScreen.Instance.Close(save: true);
                Debug.Log("[AUTOPLAY] INFO auto-confirmed CharacterCreatorScreen");
            }
            if (_finished)
                return;

            if (Time.realtimeSinceStartup - _startedAt > _globalTimeout)
            {
                Fail("global-timeout", "exceeded " + _globalTimeout.ToString(CultureInfo.InvariantCulture) + "s");
                Finish();
                return;
            }

            WatchKillHeight();
        }

        private void ParseArgs()
        {
            string role = AutoplayBootstrap.GetArg("-autoplayRole", null);
            if (string.IsNullOrEmpty(role))
            {
                if (AutoplayBootstrap.HasArg("-client"))
                    role = "client";
                else
                    role = "host";
            }
            _role = role.Trim().ToLowerInvariant() == "client" ? "client" : "host";
            _expectedPlayers = Mathf.Clamp(AutoplayBootstrap.GetIntArg("-autoplayPlayers", _role == "host" && AutoplayBootstrap.HasArg("-client") ? 1 : 1), 1, 4);
            if (!AutoplayBootstrap.HasArg("-autoplayPlayers") && _role == "client")
                _expectedPlayers = 4;
            _clientIndex = Mathf.Max(0, AutoplayBootstrap.GetIntArg("-autoplayClientIndex", 0));
            _globalTimeout = Mathf.Max(30f, AutoplayBootstrap.GetFloatArg("-autoplayTimeout", 300f));
            _spawnTimeout = Mathf.Max(5f, AutoplayBootstrap.GetFloatArg("-autoplaySpawnTimeout", 90f));
            _lobbyTimeout = Mathf.Max(5f, AutoplayBootstrap.GetFloatArg("-autoplayLobbyTimeout", 120f));
            _waypointTimeout = Mathf.Max(3f, AutoplayBootstrap.GetFloatArg("-autoplayWaypointTimeout", 25f));
            _stuckSeconds = Mathf.Max(1f, AutoplayBootstrap.GetFloatArg("-autoplayStuckSeconds", 6f));
            _incomeTimeout = Mathf.Max(6f, AutoplayBootstrap.GetFloatArg("-autoplayIncomeTimeout", 20f));
            _killY = AutoplayBootstrap.GetFloatArg("-autoplayKillY", -5f);
            _spinCount = Mathf.Clamp(AutoplayBootstrap.GetIntArg("-autoplaySpins", 5), 1, 20);
            _allowTeleport = AutoplayBootstrap.HasArg("-autoplayAllowTeleport");
            _quit = !AutoplayBootstrap.HasArg("-autoplayNoQuit");
        }

        private IEnumerator Run()
        {
            yield return IdSpawnAndFindPlayer();
            if (_finished) yield break;
            if (_failed.Contains(IdSpawn))
            {
                Finish();
                yield break;
            }

            yield return StepWaitForPlayers();
            if (_finished) yield break;
            if (_failed.Contains(IdWaitPlayers))
            {
                Finish();
                yield break;
            }

            yield return IdWalkRoute();
            if (_finished) yield break;

            yield return IdBuyBusiness();
            if (_finished) yield break;

            yield return StepWaitForIncome();
            if (_finished) yield break;

            yield return StepSlotSpins();
            if (_finished) yield break;

            yield return IdSaveAndLoad();
            if (_finished) yield break;

            yield return RunPhoneStep();
            if (_finished) yield break;

            if (!_killTripped)
                Pass(IdKillHeight);
            Finish();
        }

        private IEnumerator IdSpawnAndFindPlayer()
        {
            float deadline = Time.realtimeSinceStartup + _spawnTimeout;
            while (Time.realtimeSinceStartup < deadline)
            {
                _player = AutoplayAdapters.LocalPlayer();
                if (_player != null && AutoplayAdapters.SessionListening() && !AutoplayAdapters.PlayersHeld())
                {
                    _company = AutoplayAdapters.CompanyOf(_player);
                    Vector3 p = _player.transform.position;
                    if (p.y < _killY)
                    {
                        Fail(IdSpawn, "spawned below kill height y=" + p.y.ToString("0.00", CultureInfo.InvariantCulture));
                        yield break;
                    }
                    _cityRoute = AutoplayAdapters.CityLoaded();
                    Pass(IdSpawn);
                    Info("player company=" + _company + " pos=" + p + " city=" + _cityRoute);
                    yield break;
                }
                yield return null;
            }
            Fail(IdSpawn, "local player not ready within " + _spawnTimeout.ToString(CultureInfo.InvariantCulture) + "s (start a host/client with -direct -host or -direct -client)");
        }

        private IEnumerator StepWaitForPlayers()
        {
            if (_expectedPlayers <= 1)
            {
                Pass(IdWaitPlayers);
                yield break;
            }

            float deadline = Time.realtimeSinceStartup + _lobbyTimeout;
            if (_role == "host")
            {
                while (Time.realtimeSinceStartup < deadline)
                {
                    int n = AutoplayAdapters.ConnectedPlayers();
                    if (n >= _expectedPlayers)
                    {
                        AutoplayAdapters.WriteSync("go.txt", "go");
                        Pass(IdWaitPlayers);
                        Info("host sees " + n + " players");
                        yield break;
                    }
                    yield return null;
                }
                Fail(IdWaitPlayers, "only " + AutoplayAdapters.ConnectedPlayers() + " of " + _expectedPlayers + " players connected");
                yield break;
            }

            while (Time.realtimeSinceStartup < deadline)
            {
                if (AutoplayAdapters.SyncExists("go.txt") && AutoplayAdapters.LocalPlayer() != null)
                {
                    Pass(IdWaitPlayers);
                    yield break;
                }
                yield return null;
            }
            Fail(IdWaitPlayers, "host did not signal that " + _expectedPlayers + " players were connected");
        }

        private IEnumerator IdWalkRoute()
        {
            _player = AutoplayAdapters.LocalPlayer();
            if (_player == null)
            {
                Fail(IdWalk, "local player disappeared");
                yield break;
            }

            List<Vector3> route = BuildRoute();
            bool usedControllerFallback = false;
            for (int i = 0; i < route.Count; i++)
            {
                Vector3 target = route[i];
                target = OffsetForPlayer(target, i);
                string reason;
                bool reached = false;
                yield return WalkTo(target, result => reached = result.reached, r => { });
                // WalkTo reports through fields because iterator out-params are awkward.
                reached = _lastWalkReached;
                reason = _lastWalkReason;
                usedControllerFallback |= _lastWalkUsedFallback;
                if (!reached)
                {
                    Fail(IdWalk, "waypoint " + (i + 1) + "/" + route.Count + " " + target + ": " + reason);
                    if (_allowTeleport)
                    {
                        Vector3 recover = route[route.Count - 1];
                        AutoplayAdapters.TeleportLocal(_player, recover + Vector3.up * 0.2f);
                        Info("teleported to route end after walk failure so later steps can still run");
                        yield return new WaitForSeconds(0.4f);
                    }
                    AutoplayAdapters.ReleaseKeys();
                    break;
                }
            }

            AutoplayAdapters.ReleaseKeys();
            Pass(IdWalk);
            if (usedControllerFallback)
                Info("walk used CharacterController.Move fallback for at least one waypoint");
        }

        private bool _lastWalkReached;
        private string _lastWalkReason = "";
        private bool _lastWalkUsedFallback;

        private IEnumerator WalkTo(Vector3 target, Action<WalkResult> unused, Action<string> unused2)
        {
            _lastWalkReached = false;
            _lastWalkReason = "timeout";
            float deadline = Time.realtimeSinceStartup + _waypointTimeout;
            float best = Horizontal(_player.transform.position, target);
            float lastProgress = Time.realtimeSinceStartup;
            bool fallback = false;
            float injectCheckAt = Time.realtimeSinceStartup + 1.25f;
            Vector3 injectStart = _player.transform.position;

            while (Time.realtimeSinceStartup < deadline)
            {
                _player = AutoplayAdapters.LocalPlayer();
                if (_player == null)
                {
                    _lastWalkReason = "local player disappeared";
                    AutoplayAdapters.ReleaseKeys();
                    yield break;
                }

                Vector3 pos = _player.transform.position;
                float dist = Horizontal(pos, target);
                if (dist <= _arriveRadius)
                {
                    _lastWalkReached = true;
                    _lastWalkReason = "";
                    AutoplayAdapters.ReleaseKeys();
                    yield break;
                }

                if (dist < best - 0.35f)
                {
                    best = dist;
                    lastProgress = Time.realtimeSinceStartup;
                }
                else if (Time.realtimeSinceStartup - lastProgress > _stuckSeconds)
                {
                    _lastWalkReason = "stuck, distance " + dist.ToString("0.00", CultureInfo.InvariantCulture) + "m";
                    AutoplayAdapters.ReleaseKeys();
                    yield break;
                }

                Vector3 flat = target - pos;
                flat.y = 0f;
                AutoplayAdapters.FaceDirection(_player, flat);

                if (!fallback)
                {
                    AutoplayAdapters.QueueKeys(Key.W);
                    if (Time.realtimeSinceStartup >= injectCheckAt &&
                        Horizontal(injectStart, _player.transform.position) < 0.25f)
                    {
                        fallback = true;
                        _lastWalkUsedFallback = true;
                        AutoplayAdapters.ReleaseKeys();
                        Info("keyboard injection did not move the player; using CharacterController.Move");
                    }
                }

                if (fallback)
                {
                    float speed = _player.walkSpeed > 0.1f ? _player.walkSpeed : 6f;
                    Vector3 delta = flat.normalized * speed * Time.deltaTime;
                    delta.y = -2f * Time.deltaTime;
                    AutoplayAdapters.MoveWithController(_player, delta);
                }

                yield return null;
            }

            AutoplayAdapters.ReleaseKeys();
            _lastWalkReason = "waypoint timeout";
        }

        private struct WalkResult
        {
            public bool reached;
        }

        private List<Vector3> BuildRoute()
        {
            string custom = AutoplayBootstrap.GetArg("-autoplayRoute", null);
            if (!string.IsNullOrEmpty(custom))
            {
                List<Vector3> parsed = ParseRoute(custom);
                if (parsed.Count > 0)
                    return parsed;
            }

            var route = new List<Vector3>();
            if (_cityRoute)
            {
                // Downtown Plaza / Fremont Street Experience, then east toward Neon Plaza,
                // the hall east of the plaza that holds the Block01 businesses in city mode.
                route.Add(new Vector3(-52f, 0.2f, -20f));
                route.Add(new Vector3(-40f, 0.2f, -26.5f));
                route.Add(new Vector3(-28f, 0.2f, -22f));
                route.Add(new Vector3(-12f, 0.2f, -8f));
                route.Add(new Vector3(8f, 0.2f, 4f));
                route.Add(new Vector3(24f, 0.2f, 12f));
                route.Add(new Vector3(36f, 0.2f, 18f));
            }
            else
            {
                route.Add(new Vector3(-12f, 0.2f, 8f));
                route.Add(new Vector3(-19f, 0.2f, 16f));
            }
            return route;
        }

        private static List<Vector3> ParseRoute(string raw)
        {
            var list = new List<Vector3>();
            string[] pts = raw.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries);
            for (int i = 0; i < pts.Length; i++)
            {
                string[] xyz = pts[i].Split(',');
                if (xyz.Length < 3)
                    continue;
                if (float.TryParse(xyz[0], NumberStyles.Float, CultureInfo.InvariantCulture, out float x) &&
                    float.TryParse(xyz[1], NumberStyles.Float, CultureInfo.InvariantCulture, out float y) &&
                    float.TryParse(xyz[2], NumberStyles.Float, CultureInfo.InvariantCulture, out float z))
                    list.Add(new Vector3(x, y, z));
            }
            return list;
        }

        private Vector3 OffsetForPlayer(Vector3 point, int index)
        {
            int lane = _company >= 0 ? _company : _clientIndex;
            if (lane == 0)
                return point;
            float side = (lane % 2 == 0 ? 1f : -1f) * (1.2f + 0.4f * lane);
            return point + new Vector3(side, 0f, side * 0.35f);
        }

        private IEnumerator IdBuyBusiness()
        {
            _player = AutoplayAdapters.LocalPlayer();
            if (_player == null)
            {
                Fail(IdBuy, "local player missing");
                yield break;
            }
            _company = AutoplayAdapters.CompanyOf(_player);

            float readyDeadline = Time.realtimeSinceStartup + 20f;
            while (Time.realtimeSinceStartup < readyDeadline && AutoplayAdapters.Businesses().Count == 0)
                yield return null;
            if (AutoplayAdapters.Businesses().Count == 0)
            {
                Fail(IdBuy, "no spawned businesses found");
                yield break;
            }

            BusinessProperty target = ChooseBusiness();
            if (target == null)
            {
                Fail(IdBuy, "could not choose a business to buy");
                yield break;
            }

            if (_role == "client")
            {
                // Let the host buy Lucky 7 first so clients can also confirm replicated ownership.
                float hostDeadline = Time.realtimeSinceStartup + 25f;
                BusinessProperty diner = AutoplayAdapters.FindBusiness(0, "Lucky 7");
                while (Time.realtimeSinceStartup < hostDeadline && diner != null && AutoplayAdapters.OwnerOf(diner) < 0)
                    yield return null;
            }

            int owner = AutoplayAdapters.OwnerOf(target);
            if (owner == _company)
            {
                Pass(IdBuy);
                Info("already owned by this company: " + target.businessName);
                yield break;
            }
            if (owner >= 0 && owner != _company)
            {
                target = FirstUnownedExcept(null);
                if (target == null)
                {
                    Fail(IdBuy, "target already owned by company " + owner + " and nothing else is unowned");
                    yield break;
                }
            }

            yield return Approach(target.transform.position, 1.6f);
            if (!AutoplayAdapters.InPurchaseRange(target, _player.transform.position))
            {
                Fail(IdBuy, "not within purchase range of " + target.businessName);
                yield break;
            }

            int cashBefore = AutoplayAdapters.Cash(_company);
            int price = target.purchasePrice;
            AutoplayAdapters.RequestPurchase(target);

            float deadline = Time.realtimeSinceStartup + 8f;
            while (Time.realtimeSinceStartup < deadline)
            {
                if (AutoplayAdapters.OwnerOf(target) == _company)
                    break;
                yield return null;
            }

            if (AutoplayAdapters.OwnerOf(target) != _company)
            {
                string feedback = AutoplayAdapters.PurchaseFeedback();
                Fail(IdBuy, "purchase of " + target.businessName + " did not stick; owner=" +
                     AutoplayAdapters.OwnerOf(target) + " feedback=" + feedback);
                yield break;
            }

            int cashAfter = AutoplayAdapters.Cash(_company);
            int spent = cashBefore - cashAfter;
            // Income or a customer visit can land in the same window, so allow the balance
            // to be higher than before-price, but not higher than before, and not below before-price.
            if (cashAfter > cashBefore)
            {
                Fail(IdBuy, "cash increased across purchase: before=" + cashBefore + " after=" + cashAfter);
                yield break;
            }
            if (cashAfter < cashBefore - price)
            {
                Fail(IdBuy, "cash dropped by more than price " + price + ": before=" + cashBefore + " after=" + cashAfter);
                yield break;
            }
            if (spent < 0)
            {
                Fail(IdBuy, "unexpected cash change");
                yield break;
            }

            Pass(IdBuy);
            Info("bought " + target.businessName + " price=" + price + " cash " + cashBefore + " -> " + cashAfter);

            if (_role == "host")
                AutoplayAdapters.WriteSync("host-bought.txt", target.businessName);
        }

        private BusinessProperty ChooseBusiness()
        {
            if (_role == "host" || _company == 0)
                return AutoplayAdapters.FindBusiness(0, "Lucky 7");

            // Clients buy a different business so they do not race the host for Lucky 7.
            int index = _company;
            if (index <= 0)
                index = Mathf.Clamp(_clientIndex + 1, 1, 3);
            BusinessProperty chosen = AutoplayAdapters.FindBusiness(index, null);
            if (chosen != null && AutoplayAdapters.OwnerOf(chosen) < 0)
                return chosen;
            return FirstUnownedExcept(AutoplayAdapters.FindBusiness(0, "Lucky 7"));
        }

        private BusinessProperty FirstUnownedExcept(BusinessProperty except)
        {
            List<BusinessProperty> all = AutoplayAdapters.Businesses();
            for (int i = 0; i < all.Count; i++)
            {
                if (except != null && all[i] == except)
                    continue;
                if (all[i].businessIndex == 0 && _role == "client")
                    continue;
                if (AutoplayAdapters.OwnerOf(all[i]) < 0)
                    return all[i];
            }
            return null;
        }

        private IEnumerator Approach(Vector3 destination, float stopDistance)
        {
            _player = AutoplayAdapters.LocalPlayer();
            if (_player == null)
                yield break;
            if (Horizontal(_player.transform.position, destination) <= stopDistance)
                yield break;

            float deadline = Time.realtimeSinceStartup + _waypointTimeout;
            float best = Horizontal(_player.transform.position, destination);
            float lastProgress = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup < deadline)
            {
                _player = AutoplayAdapters.LocalPlayer();
                if (_player == null)
                    yield break;
                Vector3 pos = _player.transform.position;
                float dist = Horizontal(pos, destination);
                if (dist <= stopDistance)
                    break;
                if (dist < best - 0.3f)
                {
                    best = dist;
                    lastProgress = Time.realtimeSinceStartup;
                }
                else if (Time.realtimeSinceStartup - lastProgress > _stuckSeconds)
                    break;

                Vector3 flat = destination - pos;
                flat.y = 0f;
                AutoplayAdapters.FaceDirection(_player, flat);
                float speed = _player.walkSpeed > 0.1f ? _player.walkSpeed : 6f;
                Vector3 delta = flat.normalized * speed * Time.deltaTime;
                delta.y = -2f * Time.deltaTime;
                AutoplayAdapters.MoveWithController(_player, delta);
                yield return null;
            }
            AutoplayAdapters.ReleaseKeys();

            _player = AutoplayAdapters.LocalPlayer();
            if (_player != null && Horizontal(_player.transform.position, destination) > stopDistance + 1.2f && _allowTeleport)
            {
                Vector3 stand = destination;
                stand.y = _player.transform.position.y;
                AutoplayAdapters.TeleportLocal(_player, stand);
                Info("teleported next to " + destination + " after approach stalled");
                yield return new WaitForSeconds(0.35f);
            }
        }

        private IEnumerator StepWaitForIncome()
        {
            if (AutoplayAdapters.Economy() == null)
            {
                Fail(IdIncome, "CompanyEconomyManager missing");
                yield break;
            }
            int start = AutoplayAdapters.Cash(_company);
            int owned = AutoplayAdapters.OwnedCount(_company);
            float deadline = Time.realtimeSinceStartup + _incomeTimeout;
            while (Time.realtimeSinceStartup < deadline)
            {
                int now = AutoplayAdapters.Cash(_company);
                if (now > start)
                {
                    Pass(IdIncome);
                    Info("cash " + start + " -> " + now + " owned=" + AutoplayAdapters.OwnedCount(_company) +
                         " incomePerTick=" + AutoplayAdapters.IncomePerTick(_company));
                    yield break;
                }
                yield return null;
            }
            Fail(IdIncome, "cash did not increase within " + _incomeTimeout.ToString(CultureInfo.InvariantCulture) +
                 "s (start=" + start + " owned=" + owned + ")");
        }

        private IEnumerator StepSlotSpins()
        {
            List<SlotMachine> machines = AutoplayAdapters.Slots();
            if (machines.Count == 0)
            {
                Fail(IdSlots, "no slot machines spawned");
                yield break;
            }

            SlotMachine machine = machines[Mathf.Abs(_company) % machines.Count];
            yield return Approach(machine.transform.position, 1.1f);
            _player = AutoplayAdapters.LocalPlayer();
            if (!AutoplayAdapters.SlotInRange(machine))
            {
                Fail(IdSlots, "local player is not within range of " + machine.name);
                yield break;
            }

            int completed = 0;
            for (int spin = 1; spin <= _spinCount; spin++)
            {
                float idleDeadline = Time.realtimeSinceStartup + 12f;
                while (Time.realtimeSinceStartup < idleDeadline && machine.IsSpinning.Value)
                    yield return null;
                if (machine.IsSpinning.Value)
                {
                    Fail(IdSlots, "machine still spinning before spin " + spin);
                    yield break;
                }

                int seqBefore = machine.SpinSequence.Value;
                int cashBefore = AutoplayAdapters.Cash(_company);
                int bet = machine.BetAmount;
                AutoplayAdapters.RequestSpin(machine);

                float deadline = Time.realtimeSinceStartup + Mathf.Max(6f, machine.spinDuration + 4f);
                bool sawSpin = false;
                while (Time.realtimeSinceStartup < deadline)
                {
                    if (machine.SpinSequence.Value != seqBefore)
                    {
                        sawSpin = true;
                        if (!machine.IsSpinning.Value)
                            break;
                    }
                    yield return null;
                }

                if (!sawSpin)
                {
                    Fail(IdSlots, "spin " + spin + " was not accepted (sequence stayed " + seqBefore + ")");
                    yield break;
                }

                // Let the server finish crediting and replicating cash.
                yield return new WaitForSeconds(0.35f);
                if (machine.LastCompanyId.Value != _company)
                {
                    Fail(IdSlots, "spin " + spin + " resolved for company " + machine.LastCompanyId.Value + ", expected " + _company);
                    yield break;
                }

                int payout = machine.LastPayout.Value;
                int expectedPayout = AutoplayAdapters.ExpectedPayout(machine);
                if (payout != expectedPayout)
                {
                    Fail(IdSlots, "spin " + spin + " payout " + payout + " != paytable " + expectedPayout +
                         " reels=" + machine.Reel0.Value + "," + machine.Reel1.Value + "," + machine.Reel2.Value);
                    yield break;
                }

                int cashAfter = AutoplayAdapters.Cash(_company);
                int expectedCash = cashBefore - bet + payout;
                int surplus = cashAfter - expectedCash;
                if (surplus < 0)
                {
                    Fail(IdSlots, "spin " + spin + " balance too low: before=" + cashBefore + " bet=" + bet +
                         " payout=" + payout + " after=" + cashAfter);
                    yield break;
                }
                if (surplus > 0)
                    Info("spin " + spin + " balance includes +" + surplus + " from income or customer visits during the spin");

                completed++;
                Info("spin " + spin + " bet=" + bet + " payout=" + payout + " cash " + cashBefore + " -> " + cashAfter);
                yield return new WaitForSeconds(0.25f);
            }

            if (completed == _spinCount)
                Pass(IdSlots);
            else
                Fail(IdSlots, "completed " + completed + " of " + _spinCount + " spins");
        }

        private IEnumerator IdSaveAndLoad()
        {
            string readyName = "save-ready-" + _role + "-" + _company + ".txt";
            AutoplayAdapters.WriteSync(readyName, "ready");

            if (_role == "client")
            {
                float deadline = Time.realtimeSinceStartup + 40f;
                while (Time.realtimeSinceStartup < deadline && !AutoplayAdapters.SyncExists("saved.txt"))
                    yield return null;
                if (!AutoplayAdapters.SyncExists("saved.txt"))
                {
                    Fail(IdSave, "host did not report a save");
                    Fail(IdLoad, "skipped because save did not complete");
                    yield break;
                }

                int[] cashAtSave;
                Dictionary<int, int> ownersAtSave;
                Snapshot(out cashAtSave, out ownersAtSave);
                Pass(IdSave);
                Info("client observed host save; clients cannot write saves");

                deadline = Time.realtimeSinceStartup + 40f;
                while (Time.realtimeSinceStartup < deadline && !AutoplayAdapters.SyncExists("loaded.txt"))
                    yield return null;
                if (!AutoplayAdapters.SyncExists("loaded.txt"))
                {
                    Fail(IdLoad, "host did not report a load");
                    yield break;
                }

                yield return new WaitForSeconds(0.6f);
                string clientMismatch = CompareSnapshot(cashAtSave, ownersAtSave, true);
                if (clientMismatch != null)
                    Fail(IdLoad, clientMismatch);
                else
                    Pass(IdLoad);
                yield break;
            }

            // Host waits briefly for clients to reach the save step, then saves.
            if (_expectedPlayers > 1)
            {
                float waitClients = Time.realtimeSinceStartup + 30f;
                while (Time.realtimeSinceStartup < waitClients && CountReadyClients() < _expectedPlayers - 1)
                    yield return null;
            }

            int[] cashBefore;
            Dictionary<int, int> ownersBefore;
            Snapshot(out cashBefore, out ownersBefore);

            bool saved = AutoplayAdapters.SaveQuicksave();
            if (!saved)
            {
                Fail(IdSave, "SaveManager.SaveQuicksave returned false: " + SaveStatus());
                Fail(IdLoad, "skipped because save failed");
                yield break;
            }

            yield return null;
            int[] fileCash;
            Dictionary<int, int> fileOwners;
            string readError;
            if (!AutoplayAdapters.TryReadQuicksaveEconomy(out fileCash, out fileOwners, out readError))
            {
                Fail(IdSave, "quicksave unreadable: " + readError);
                Fail(IdLoad, "skipped because save file was unreadable");
                yield break;
            }

            string fileMismatch = CompareToFile(cashBefore, ownersBefore, fileCash, fileOwners);
            if (fileMismatch != null)
            {
                Fail(IdSave, fileMismatch);
                Fail(IdLoad, "skipped because saved file did not match live state");
                yield break;
            }
            Pass(IdSave);
            AutoplayAdapters.WriteSync("saved.txt", "saved");

            // Change money so a no-op load cannot pass.
            int cashSaved = AutoplayAdapters.Cash(_company);
            yield return MutateCash();
            int cashMutated = AutoplayAdapters.Cash(_company);
            if (cashMutated == cashSaved)
                Info("could not change cash before load; round-trip still checks equality with the snapshot");

            bool loadStarted = AutoplayAdapters.LoadMostRecent();
            if (!loadStarted)
            {
                Fail(IdLoad, "SaveManager.LoadMostRecent returned false: " + SaveStatus());
                yield break;
            }

            float loadDeadline = Time.realtimeSinceStartup + 20f;
            while (Time.realtimeSinceStartup < loadDeadline)
            {
                SaveManager m = AutoplayAdapters.Saves();
                if (m != null && !m.IsBusy && m.LastStatus != null && m.LastStatus.StartsWith("Loaded", StringComparison.Ordinal))
                    break;
                yield return null;
            }

            yield return new WaitForSeconds(0.4f);
            string mismatch = CompareSnapshot(cashBefore, ownersBefore, false);
            if (mismatch != null)
                Fail(IdLoad, mismatch);
            else
                Pass(IdLoad);
            AutoplayAdapters.WriteSync("loaded.txt", "loaded");
        }

        private int CountReadyClients()
        {
            int n = 0;
            for (int c = 0; c < 4; c++)
            {
                if (AutoplayAdapters.SyncExists("save-ready-client-" + c + ".txt"))
                    n++;
            }
            // Company ids are the stable labels; also count any client ready files by probing known names.
            return n;
        }

        private IEnumerator MutateCash()
        {
            List<SlotMachine> machines = AutoplayAdapters.Slots();
            if (machines.Count == 0)
            {
                yield return new WaitForSeconds(6f);
                yield break;
            }
            SlotMachine machine = machines[Mathf.Abs(_company) % machines.Count];
            yield return Approach(machine.transform.position, 1.1f);
            if (!AutoplayAdapters.SlotInRange(machine))
            {
                yield return new WaitForSeconds(6f);
                yield break;
            }
            int seq = machine.SpinSequence.Value;
            AutoplayAdapters.RequestSpin(machine);
            float deadline = Time.realtimeSinceStartup + 8f;
            while (Time.realtimeSinceStartup < deadline && machine.SpinSequence.Value == seq)
                yield return null;
            yield return new WaitForSeconds(machine.spinDuration + 0.2f);
        }

        private void Snapshot(out int[] cash, out Dictionary<int, int> owners)
        {
            cash = new int[4];
            for (int i = 0; i < 4; i++)
                cash[i] = AutoplayAdapters.Cash(i);
            owners = new Dictionary<int, int>();
            List<BusinessProperty> all = AutoplayAdapters.Businesses();
            for (int i = 0; i < all.Count; i++)
                owners[all[i].businessIndex] = AutoplayAdapters.OwnerOf(all[i]);
        }

        private string CompareSnapshot(int[] cash, Dictionary<int, int> owners, bool allowIncome)
        {
            if (cash == null || owners == null)
                return "missing snapshot";
            foreach (KeyValuePair<int, int> pair in owners)
            {
                BusinessProperty b = AutoplayAdapters.FindBusiness(pair.Key, null);
                int now = AutoplayAdapters.OwnerOf(b);
                if (now != pair.Value)
                    return "business " + pair.Key + " owner " + now + " != saved " + pair.Value;
            }
            for (int i = 0; i < cash.Length; i++)
            {
                int now = AutoplayAdapters.Cash(i);
                if (now == cash[i])
                    continue;
                if (allowIncome && now > cash[i])
                    continue;
                return "company " + i + " cash " + now + " != saved " + cash[i];
            }
            return null;
        }

        private static string CompareToFile(int[] liveCash, Dictionary<int, int> liveOwners, int[] fileCash, Dictionary<int, int> fileOwners)
        {
            if (fileCash == null)
                return "save file has no company cash";
            int n = Mathf.Min(liveCash.Length, fileCash.Length);
            for (int i = 0; i < n; i++)
            {
                if (liveCash[i] != fileCash[i])
                    return "save file cash for company " + i + " is " + fileCash[i] + ", live is " + liveCash[i];
            }
            foreach (KeyValuePair<int, int> pair in liveOwners)
            {
                int saved;
                if (!fileOwners.TryGetValue(pair.Key, out saved))
                    return "save file missing business " + pair.Key;
                if (saved != pair.Value)
                    return "save file owner for business " + pair.Key + " is " + saved + ", live is " + pair.Value;
            }
            return null;
        }

        private static string SaveStatus()
        {
            SaveManager m = AutoplayAdapters.Saves();
            return m != null ? m.LastStatus : "SaveManager missing";
        }

        private IEnumerator RunPhoneStep()
        {
            if (!AutoplayAdapters.PhoneInstalled())
            {
                Fail(IdPhone, "phone runtime not installed");
                yield break;
            }

            bool opened = AutoplayAdapters.SetPhoneOpen(true);
            if (!opened)
            {
                AutoplayAdapters.QueueKeys(Key.Tab);
                yield return null;
                AutoplayAdapters.ReleaseKeys();
            }
            yield return null;
            yield return null;
            if (!AutoplayAdapters.PhoneIsOpen())
            {
                Fail(IdPhone, "phone did not open");
                yield break;
            }

            bool closed = AutoplayAdapters.SetPhoneOpen(false);
            if (!closed)
            {
                AutoplayAdapters.QueueKeys(Key.Escape);
                yield return null;
                AutoplayAdapters.ReleaseKeys();
            }
            yield return null;
            yield return null;
            if (AutoplayAdapters.PhoneIsOpen())
            {
                Fail(IdPhone, "phone did not close");
                yield break;
            }
            Pass(IdPhone);
        }

        private void WatchKillHeight()
        {
            PlayerController p = AutoplayAdapters.LocalPlayer();
            if (p == null)
                return;
            float y = p.transform.position.y;
            if (y < _killY && !_killTripped)
            {
                _killTripped = true;
                Fail(IdKillHeight, "player y=" + y.ToString("0.00", CultureInfo.InvariantCulture) +
                     " below " + _killY.ToString("0.00", CultureInfo.InvariantCulture));
            }
        }

        private void Pass(string step)
        {
            if (_passed.Contains(step) || _failed.Contains(step))
                return;
            _passed.Add(step);
            Debug.Log("[AUTOPLAY] PASS " + step);
        }

        private void Fail(string step, string reason)
        {
            if (_failed.Contains(step))
                return;
            _failed.Add(step);
            Debug.Log("[AUTOPLAY] FAIL " + step + ": " + reason);
        }

        private static void Info(string message)
        {
            Debug.Log("[AUTOPLAY] INFO " + message);
        }

        private void Finish()
        {
            if (_finished)
                return;
            _finished = true;
            AutoplayAdapters.ReleaseKeys();
            bool ok = _failed.Count == 0 && _passed.Count > 0;
            Debug.Log("[AUTOPLAY] SUMMARY role=" + _role + " passed=" + _passed.Count +
                      " failed=" + _failed.Count + " result=" + (ok ? "PASS" : "FAIL") +
                      " failedSteps=" + string.Join(",", _failed.ToArray()));
            if (_quit)
                Application.Quit(ok ? 0 : 1);
        }

        private static float Horizontal(Vector3 a, Vector3 b)
        {
            float dx = a.x - b.x;
            float dz = a.z - b.z;
            return Mathf.Sqrt(dx * dx + dz * dz);
        }
    }
}
