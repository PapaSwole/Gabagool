
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text.RegularExpressions;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Casino;
using Gabagool.City;
using Gabagool.Economy;
using Gabagool.PelicanMeals;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.Writing
{
    public sealed partial class TextIntegration
    {
        private const string PlayedBeforeKey = "Gabagool.Text.PlayedBefore";
        private static readonly FieldInfoCache ReturnFields = new FieldInfoCache();
        private sealed class FieldInfoCache
        {
            public readonly System.Reflection.FieldInfo PelicanFeedback =
                typeof(PelicanMealsBusiness).GetField("_feedback", Private);
            public readonly System.Reflection.FieldInfo PelicanUntil =
                typeof(PelicanMealsBusiness).GetField("_feedbackUntil", Private);
        }

        private sealed class RegionCell
        {
            public float minX, maxX, minZ, maxZ;
            public string region;
        }

        private List<RegionCell> _regionCells;
        private bool _useRegionBark;
        private string _lastWelcome;
        private readonly Queue<string> _welcomeQueue = new Queue<string>();
        private float _nextPlayerScan;
        private bool _returnBaseline;
        private bool _localWasPlaying;
        private bool _localLeft;
        private float _localLeftAt;
        private PhoneFeed _returnFeed;
        private CompanyEconomyManager _returnEconomy;
        private readonly Dictionary<BusinessProperty, int> _transactionOwners = new Dictionary<BusinessProperty, int>();
        private readonly Dictionary<PlayerController, string> _onlinePlayers = new Dictionary<PlayerController, string>();
        private readonly HashSet<string> _departedPlayers = new HashSet<string>(StringComparer.Ordinal);
        private readonly HashSet<PlayerController> _seenPlayers = new HashSet<PlayerController>();
        private readonly List<PlayerController> _removedPlayers = new List<PlayerController>();
        private PelicanMealsBusiness _txPelican;
        private string _txPelicanFeedback;
        private float _txPelicanUntil;
        private string _txSlotStatus = "";
        private int _txSlotBet;

        private void LateRoundFive()
        {
            PlayerController player = PlayerController.LocalPlayer;
            NetworkManager nm = NetworkManager.Singleton;
            if (player == null || !player.IsSpawned)
            {
                if (_localWasPlaying && (nm == null || !nm.IsListening || (!nm.IsServer && !nm.IsConnectedClient)))
                {
                    _localWasPlaying = false;
                    _localLeft = true;
                    _localLeftAt = Time.unscaledTime;
                }
                return;
            }
            if (!_started || _restoring) return;

            PhoneFeed feed = GetPhoneFeed();
            if (feed == null) return;
            if (_returnFeed != feed || !_returnBaseline)
            {
                ResetRoundFive(false);
                _returnFeed = feed;
                _returnBaseline = true;
                _returnEconomy = CompanyEconomyManager.Instance;
                if (_returnEconomy != null) _returnEconomy.OnCompanyCashChanged += OnTransactionCashChanged;
                CaptureTransactionBaseline();

                var intro = Gabagool.Story.Intro.IntroTutorialDirector.Instance;
                bool tutorial = intro != null && ReadFlag(IntroRunningField, intro);
                bool returning = _localLeft || IntroReturning() || PlayerPrefs.GetInt(PlayedBeforeKey, 0) == 1;
                if (returning && (!tutorial || _localLeft || IntroReturning())) EnqueueWelcome(null);
                if (PlayerPrefs.GetInt(PlayedBeforeKey, 0) != 1)
                {
                    PlayerPrefs.SetInt(PlayedBeforeKey, 1);
                    PlayerPrefs.Save();
                }
                _localLeft = false;
                _localWasPlaying = true;
            }

            if (_returnEconomy != CompanyEconomyManager.Instance)
            {
                if (_returnEconomy != null) _returnEconomy.OnCompanyCashChanged -= OnTransactionCashChanged;
                _returnEconomy = CompanyEconomyManager.Instance;
                if (_returnEconomy != null) _returnEconomy.OnCompanyCashChanged += OnTransactionCashChanged;
            }

            TrackTransactionBusinesses(player.CompanyId.Value);
            TrackTransactionFeedback(player.CompanyId.Value);

            if (Time.unscaledTime >= _nextPlayerScan)
            {
                _nextPlayerScan = Time.unscaledTime + 1f;
                TrackReturningPlayers(player, nm);
            }

            DescribeBusinessIncome(player.CompanyId.Value);

            var tutorialDirector = Gabagool.Story.Intro.IntroTutorialDirector.Instance;
            bool inTutorial = tutorialDirector != null && ReadFlag(IntroRunningField, tutorialDirector);
            if (_welcomeQueue.Count > 0 && !inTutorial && !Gabagool.UI.HollywoodArtUI.IsLoading)
            {
                string body = _welcomeQueue.Dequeue();
                feed.Push("Uncle Sal", body);
            }
        }

        private static bool IntroReturning()
        {
            return Gabagool.Story.Intro.IntroProgressStore.LoadedFromSave;
        }

        private void EnqueueWelcome(string playerName)
        {
            string line = TextDB.RandomFrom("r5_welcome_back", "");
            if (string.IsNullOrEmpty(line)) return;
            if (line == _lastWelcome)
            {
                string alternative = TextDB.RandomFrom("r5_welcome_back", line);
                if (alternative == line)
                {
                    int index = Array.FindIndex(WelcomeLines(), x => x == line);
                    string[] lines = WelcomeLines();
                    if (lines.Length > 0) alternative = lines[(index + 1) % lines.Length];
                }
                line = alternative;
            }
            _lastWelcome = line;
            _welcomeQueue.Enqueue(string.IsNullOrEmpty(playerName) ? line : line + " (" + playerName + ")");
        }

        private static string[] WelcomeLines()
        {
            var lines = new List<string>();
            for (int i = 1; i <= 15; i++)
            {
                string line = TextDB.Get("r5_welcome_back_" + i.ToString("00"), "");
                if (!string.IsNullOrEmpty(line)) lines.Add(line);
            }
            return lines.ToArray();
        }

        private static string PlayerIdentity(PlayerController p)
        {
            ulong steam = 0;
            try { steam = SteamClientIdentity.GetSteamId(p.OwnerClientId); }
            catch (Exception) { steam = 0; }
            if (steam != 0) return "steam:" + steam.ToString(CultureInfo.InvariantCulture);
            // Reconnecting clients receive a new client id; companies retain their assigned slot.
            return "company:" + p.CompanyId.Value.ToString(CultureInfo.InvariantCulture) + ":" + p.GetDisplayName();
        }

        private bool _playersBaselined;

        private void TrackReturningPlayers(PlayerController local, NetworkManager nm)
        {
            if (nm == null || !nm.IsListening) return;
            _seenPlayers.Clear();
            PlayerController[] players = FindObjectsByType<PlayerController>();
            foreach (PlayerController p in players)
            {
                if (p == null || !p.IsSpawned || p == local) continue;
                if (p.CompanyId.Value < 0) continue;
                _seenPlayers.Add(p);
                string identity = PlayerIdentity(p);
                if (!_onlinePlayers.ContainsKey(p))
                {
                    _onlinePlayers[p] = identity;
                    if (_playersBaselined && RemoveDeparted(p, identity))
                        EnqueueWelcome(p.GetDisplayName());
                }
                else
                {
                    // Display names can synchronize after the player spawns.
                    _onlinePlayers[p] = identity;
                }
            }

            _removedPlayers.Clear();
            foreach (KeyValuePair<PlayerController, string> pair in _onlinePlayers)
                if (!ReferenceEquals(pair.Key, null) && (pair.Key == null || !_seenPlayers.Contains(pair.Key)))
                    _removedPlayers.Add(pair.Key);

            foreach (PlayerController p in _removedPlayers)
            {
                _departedPlayers.Add(_onlinePlayers[p]);
                _onlinePlayers.Remove(p);
            }
            _playersBaselined = true;
        }

        private bool RemoveDeparted(PlayerController p, string identity)
        {
            if (_departedPlayers.Remove(identity)) return true;
            // The old player object may disappear and the new one appear between scans.
            foreach (KeyValuePair<PlayerController, string> pair in _onlinePlayers)
            {
                if (!ReferenceEquals(pair.Key, p) && pair.Value == identity &&
                    (pair.Key == null || !pair.Key.IsSpawned))
                    return true;
            }
            return false;
        }

        private void CaptureTransactionBaseline()
        {
            foreach (BusinessProperty b in BusinessProperty.All)
                if (b != null && b.IsSpawned) _transactionOwners[b] = b.OwnerCompanyId.Value;

            PelicanMealsBusiness p = PelicanMealsBusiness.Instance;
            _txPelican = p;
            _txPelicanFeedback = p != null && ReturnFields.PelicanFeedback != null
                ? ReturnFields.PelicanFeedback.GetValue(p) as string : "";
            _txPelicanUntil = p != null && ReturnFields.PelicanUntil != null
                ? (float)ReturnFields.PelicanUntil.GetValue(p) : 0f;
            _txSlotStatus = SlotMachineHud.Instance != null ? SlotMachineHud.Instance.CurrentStatus : "";
            _txSlotBet = 0;
        }

        private void TrackTransactionBusinesses(int company)
        {
            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null || !b.IsSpawned) continue;
                int owner = b.OwnerCompanyId.Value;
                if (_transactionOwners.TryGetValue(b, out int previous))
                {
                    if (owner == previous) continue;
                    _transactionOwners[b] = owner;
                    if (owner == company)
                    {
                        string description = TextDB.Format("r5_phone_apps_bank_transactions_bank_tx_purchase", "Bought {name}.", "name", b.businessName);
                        if (PhoneLabelRecentExpense(company, description)) continue;
                        if (b.purchasePrice > 0)
                            PhoneFeed.DescribeTransaction(company, -b.purchasePrice, description);
                    }
                }
                else _transactionOwners[b] = owner;
            }
        }

        // Rival buyouts can cost more than the original purchase price.
        private bool PhoneLabelRecentExpense(int company, string description)
        {
            PhoneFeed feed = GetPhoneFeed();
            if (feed == null) return false;
            IReadOnlyList<PhoneLedgerEntry> ledger = feed.Ledger;
            for (int i = 0; i < ledger.Count; i++)
            {
                PhoneLedgerEntry e = ledger[i];
                if (Time.unscaledTime - e.Time > 3f) break;
                if (!e.HasDescription && e.Delta < 0)
                {
                    feed.SetTransactionDescription(company, e.Delta, description);
                    return true;
                }
            }
            return false;
        }

        private void TrackTransactionFeedback(int company)
        {
            PelicanMealsBusiness p = PelicanMealsBusiness.Instance;
            if (p != null && p.IsSpawned && ReturnFields.PelicanFeedback != null && ReturnFields.PelicanUntil != null)
            {
                string feedback = ReturnFields.PelicanFeedback.GetValue(p) as string ?? "";
                float until = (float)ReturnFields.PelicanUntil.GetValue(p);
                if (_txPelican != p)
                {
                    _txPelican = p;
                }
                else if ((_txPelicanFeedback != feedback || _txPelicanUntil != until) && !string.IsNullOrEmpty(feedback))
                {
                    DescribePelicanTransaction(p, company, feedback);
                }
                _txPelicanFeedback = feedback;
                _txPelicanUntil = until;
            }

            string slot = SlotMachineHud.Instance != null ? SlotMachineHud.Instance.CurrentStatus : "";
            if (slot == _txSlotStatus) return;
            _txSlotStatus = slot;
            Match bet = Regex.Match(slot ?? "", @"^Bet \$(\d+)\.\.\.$");
            if (bet.Success && ParseMoney(bet.Groups[1].Value, out int wager))
            {
                _txSlotBet = wager;
                // The server applies the wager and any payout together; wait for the result.
                return;
            }
            Match win = Regex.Match(slot ?? "", @"^Won \$(\d+)!$");
            if (win.Success && ParseMoney(win.Groups[1].Value, out int payout))
            {
                int net = payout - _txSlotBet;
                if (net > 0)
                    PhoneFeed.DescribeTransaction(company, net, TextDB.Get("r5_phone_apps_bank_transactions_bank_tx_slot_win", "Slot winnings"));
                else if (net < 0 && _txSlotBet > 0)
                    PhoneFeed.DescribeTransaction(company, net, TextDB.Get("r5_phone_apps_bank_transactions_bank_tx_slot_wager", "Slot machine wager"));
                _txSlotBet = 0;
            }
            else if (slot == "No win" && _txSlotBet > 0)
            {
                PhoneFeed.DescribeTransaction(company, -_txSlotBet, TextDB.Get("r5_phone_apps_bank_transactions_bank_tx_slot_wager", "Slot machine wager"));
                _txSlotBet = 0;
            }
        }

        private static bool ParseMoney(string value, out int amount)
        {
            return int.TryParse(value.Replace(",", ""), NumberStyles.Integer, CultureInfo.InvariantCulture, out amount);
        }

        private static void DescribePelicanTransaction(PelicanMealsBusiness p, int company, string feedback)
        {
            string upgrade = TextDB.Format("r5_phone_apps_bank_transactions_bank_tx_upgrade", "Upgraded {name}.", "name", "Pelican Meals");
            Match m;
            if (feedback.StartsWith("Bought fridge upgrade ", StringComparison.Ordinal) ||
                feedback.StartsWith("Bought warmer ", StringComparison.Ordinal))
            {
                m = Regex.Match(feedback, @" for \$([0-9,]+)\.");
                if (m.Success && ParseMoney(m.Groups[1].Value, out int cost))
                    PhoneFeed.DescribeTransaction(company, -cost, upgrade);
            }
            else if (feedback.StartsWith("Upgraded to tier ", StringComparison.Ordinal))
            {
                m = Regex.Match(feedback, @"^Upgraded to tier (\d+)");
                if (m.Success && int.TryParse(m.Groups[1].Value, out int tier))
                {
                    int index = tier - 1;
                    if (index >= 0 && index < PelicanMealsBusiness.TierUpgradeCost.Length)
                        PhoneFeed.DescribeTransaction(company, -PelicanMealsBusiness.TierUpgradeCost[index], upgrade);
                }
            }
            else if (feedback.StartsWith("Delivered! ", StringComparison.Ordinal))
            {
                m = Regex.Match(feedback, @"\+\$([0-9,]+)$");
                if (m.Success && ParseMoney(m.Groups[1].Value, out int payout))
                {
                    int amount = p.OwnerCompany == company ? payout : Mathf.FloorToInt(payout * 0.4f);
                    PhoneFeed.DescribeTransaction(company, amount, TextDB.Get("r5_phone_apps_bank_transactions_bank_tx_pelican_payout", "Pelican Meals payout"));
                }
            }
        }

        private void OnTransactionCashChanged(int company, int cash)
        {
            PlayerController player = PlayerController.LocalPlayer;
            if (player == null || player.CompanyId.Value != company || !_started || _restoring) return;
            // Business income is identified from the ledger below, after the phone records the change.
            _incomeCheckPending = true;
        }

        private bool _incomeCheckPending;

        private void DescribeBusinessIncome(int company)
        {
            if (!_incomeCheckPending || _returnEconomy == null) return;
            PhoneFeed feed = GetPhoneFeed();
            if (feed == null || feed.Ledger.Count == 0) return;
            PhoneLedgerEntry entry = feed.Ledger[0];
            if (entry.Balance != _returnEconomy.GetCash(company)) return;
            _incomeCheckPending = false;
            int income = _returnEconomy.GetTotalIncomePerTick(company);
            if (income <= 0) return;
            if (entry.HasDescription || entry.Delta != income) return;

            string name = null;
            int count = 0;
            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null || !b.IsSpawned || b.OwnerCompanyId.Value != company) continue;
                name = b.businessName;
                count++;
            }
            if (count == 0) return;
            if (count > 1) name = "your businesses";
            feed.SetTransactionDescription(company, income,
                TextDB.Format("r5_phone_apps_bank_transactions_bank_tx_business_income", "Business income from {name}.", "name", name));
        }

        private void ResetRoundFive(bool full)
        {
            if (_returnEconomy != null) _returnEconomy.OnCompanyCashChanged -= OnTransactionCashChanged;
            _returnEconomy = null;
            _returnFeed = null;
            _returnBaseline = false;
            _transactionOwners.Clear();
            _welcomeQueue.Clear();
            _incomeCheckPending = false;
            _nextPlayerScan = 0f;
            if (full)
            {
                _onlinePlayers.Clear();
                _departedPlayers.Clear();
                _playersBaselined = false;
            }
        }

        private string RegionBark(Vector3 position)
        {
            string region = CurrentRegion(position);
            return region != null ? TextDB.RandomFrom("r5_region_barks." + region, "") : "";
        }

        /// <summary>Approximate neighborhood used only to choose local street dialogue.</summary>
        public static string CurrentRegion(Vector3 position)
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer == null) return null;
            if (_instance != null)
            {
                string mapped = _instance.MappedRegion(position, streamer);
                if (mapped != null) return mapped;
            }

            const float fremontLat = 36.17005f, fremontLon = -115.14155f;
            Vector3 origin = Vector3.zero;
            Vector3 strip = new Vector3((-115.1728f - fremontLon) * 89969.807f, 0f,
                (36.1147f - fremontLat) * 110962.131f);
            float lat = fremontLat + (position.z - origin.z) / 110962.131f;
            float lon = fremontLon + (position.x - origin.x) / 89969.807f;

            if (lat < 36.185f && lat > 36.156f &&
                (lon > -115.165f && lon < -115.130f)) return "downtown";
            if (lat >= 36.185f && lon > -115.230f && lon < -115.080f) return "north_las_vegas";
            if (lat < 36.085f && lon > -115.125f) return "henderson";

            float t = Mathf.Abs(strip.z - origin.z) > 1f ? (position.z - origin.z) / (strip.z - origin.z) : 0f;
            float stripX = Mathf.LerpUnclamped(origin.x, strip.x, t);
            if (lat <= 36.150f && lat >= 36.080f && Mathf.Abs(position.x - stripX) < 1100f)
            {
                if (lat > 36.130f) return "north_strip";
                if (lat >= 36.106f) return "center_strip";
                return "south_strip";
            }
            if (lon >= -115.130f) return "east";
            if (lon <= -115.165f) return "west_summerlin";
            if (lat >= 36.150f) return "downtown";
            return "east";
        }

        private string MappedRegion(Vector3 position, CityCellStreamer streamer)
        {
            if (_regionCells == null)
            {
                _regionCells = new List<RegionCell>();
                // The streamer's catalog is shared data; read it only if the city has loaded it.
                var field = typeof(CityCellStreamer).GetField("_catalog", Private);
                var catalog = field != null ? field.GetValue(streamer) as CityStreamingCatalogData : null;
                if (catalog == null || catalog.districts == null)
                {
                    _regionCells = null;
                    return null;
                }
                foreach (CityStreamingDistrict d in catalog.districts)
                {
                    if (d == null || d.cells == null) continue;
                    string region = null;
                    string id = d.id ?? "";
                    if (id == "vegas_r00") region = "downtown";
                    else if (id == "vegas_r02") region = "north_strip";
                    else if (id == "vegas_r03") region = "center_strip";
                    else if (id == "vegas_r04") region = "south_strip";
                    else if (TextDB.TryGet("r5_regions." + id + ".name", out _)) region = id;
                    if (region == null) continue;
                    // Streamer applies world offsets to these same cells.
                    foreach (CityStreamingCell cell in d.cells)
                        if (cell != null)
                            _regionCells.Add(new RegionCell { minX = cell.minX, maxX = cell.maxX, minZ = cell.minZ, maxZ = cell.maxZ, region = region });
                }
            }
            foreach (RegionCell cell in _regionCells)
                if (position.x >= cell.minX && position.x < cell.maxX && position.z >= cell.minZ && position.z < cell.maxZ)
                    return cell.region;
            return null;
        }
    }
}
