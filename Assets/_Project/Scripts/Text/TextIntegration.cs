using System;
using System.Collections.Generic;
using System.Reflection;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Homes.Vegas.SetA;
using Gabagool.Interiors.LA;
using Gabagool.NpcLife;
using Gabagool.PelicanMeals;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.Save;
using Gabagool.Story.Cast;
using Gabagool.Story.Intro;
using Gabagool.UI;

namespace Gabagool.Writing
{
    /// <summary>Connects written text to the existing gameplay systems without changing their files.</summary>
    [DefaultExecutionOrder(500)]
    public sealed partial class TextIntegration : MonoBehaviour
    {
        private static TextIntegration _instance;
        private const BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
        private static readonly FieldInfo PhoneFeedField = typeof(PhoneRuntime).GetField("_feed", Private);
        private static readonly FieldInfo IntroRunningField = typeof(IntroTutorialDirector).GetField("_running", Private);
        private static readonly FieldInfo IntroDecidedField = typeof(IntroTutorialDirector).GetField("_decided", Private);

        private float _nextTick;
        private float _nextDiscovery;
        private bool _started;
        private float _readySince = -1f;
        private bool _restoring;
        private string _lastSaveStatus = "";
        private int _company = -1;
        private int _lastCash;
        private int _lastPelicanTier;
        private CompanyEconomyManager _economy;
        private PhoneRuntime _phone;
        private NetworkManager _network;

        private readonly HashSet<string> _handled = new HashSet<string>(StringComparer.Ordinal);
        private readonly List<TextDB.Mentor> _pending = new List<TextDB.Mentor>();
        private bool _friendRegistered;
        private float _nextMessage;
        private readonly Dictionary<BusinessProperty, int> _owners = new Dictionary<BusinessProperty, int>();
        private StoryCastQuestDirector _story;
        private int _lastBeat = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (_instance != null) return;
            var go = new GameObject("GabagoolText");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<TextIntegration>();
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void LoadText()
        {
            TextDB.EnsureLoaded();
        }

        private void Awake()
        {
            ApplyCatalogs();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            TextDB.LanguageChanged += OnLanguageChanged;
            Canvas.willRenderCanvases += BeforeCanvasRender;
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            TextDB.LanguageChanged -= OnLanguageChanged;
            Canvas.willRenderCanvases -= BeforeCanvasRender;
        }

        private void OnDestroy()
        {
            UnbindProgress();
            ResetRoundFive(true);
            ClearVenues();
            if (_sceneCanvas != null) Destroy(_sceneCanvas.gameObject);
            if (_instance == this) _instance = null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            ApplyCatalogs();
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
                ResetSession();
        }

        /// <summary>
        /// Delivers the Uncle Sal messages defined for a progression trigger.
        /// Future mission, upgrade, home and region events can call this.
        /// </summary>
        public static void Notify(string trigger)
        {
            if (_instance != null && !string.IsNullOrEmpty(trigger))
                _instance.QueueTrigger(trigger, false);
        }

        private void Update()
        {
            float now = Time.unscaledTime;
            if (now < _nextTick) return;
            _nextTick = now + 0.25f;

            PlayerController player = PlayerController.LocalPlayer;
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (player == null || !player.IsSpawned || economy == null || !economy.IsSpawned)
                return;

            int company = player.CompanyId.Value;
            if (company < 0) return;

            SaveManager save = SaveManager.Instance;
            string status = save != null ? save.LastStatus ?? "" : "";
            bool loading = status.StartsWith("Waiting for host and scene before load", StringComparison.Ordinal) ||
                           status.StartsWith("Starting host so the saved session", StringComparison.Ordinal);
            bool loaded = status != _lastSaveStatus && status.StartsWith("Loaded '", StringComparison.Ordinal);
            _lastSaveStatus = status;

            if (loading || loaded)
            {
                _pending.Clear();
                ResetStoryScenes();
                ResetRoundFive(false);
                if (!_restoring) _handled.Clear();
                _restoring = true;
                _started = false;
                _readySince = -1f;
            }
            if (loading || (save != null && save.IsBusy && _restoring)) return;

            if (_restoring && (status.StartsWith("Load failed:", StringComparison.Ordinal) ||
                               status.StartsWith("Load ignored:", StringComparison.Ordinal)))
            {
                // Start again from the current state without replaying progress messages.
                _readySince = -1f;
            }

            if (_economy != economy || (_company >= 0 && _company != company))
            {
                if (_started)
                {
                    ResetSession();
                }
                BindEconomy(economy);
                _company = company;
            }

            if (_started)
                TrackBusinesses(company);

            bool hidden = HollywoodArtUI.IsLoading || IntroWorldLookup.WorldHeld() || IntroWorldLookup.SessionOverlayOpen();
            IntroTutorialDirector intro = IntroTutorialDirector.Instance;
            if (hidden) return;

            if (!_started)
            {
                if (_readySince < 0f) _readySince = now;
                if (now - _readySince < 2f) return;
                if (intro != null && !ReadFlag(IntroDecidedField, intro)) return;
                BeginSession(economy, company);
            }

            BindNetwork();
            if (now >= _nextDiscovery) DiscoverVenues();
            TrackStory(company);
            TrackFriends();
            TrackPelican(company);
            int cash = economy.GetCash(company);
            TrackCashThresholds(cash, false);
            _lastCash = cash;
            DeliverMessages(intro);
        }

        private static bool ReadFlag(FieldInfo field, object target)
        {
            return field != null && target != null && field.GetValue(target) is bool value && value;
        }

        private void BindEconomy(CompanyEconomyManager economy)
        {
            if (_economy != null) _economy.OnCompanyCashChanged -= OnCashChanged;
            _economy = economy;
            if (_economy != null) _economy.OnCompanyCashChanged += OnCashChanged;
        }

        private void BindNetwork()
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (_network == nm) return;
            if (_network != null) _network.OnClientConnectedCallback -= OnClientConnected;
            _network = nm;
            if (_network != null) _network.OnClientConnectedCallback += OnClientConnected;
        }

        private void OnClientConnected(ulong clientId)
        {
            if (!_started || _network == null) return;
            if (_network.IsServer && _network.ConnectedClientsIds.Count > 1)
                MarkFriend();
            else if (!_network.IsServer && !_network.IsHost)
                MarkFriend();
        }

        private void MarkFriend()
        {
            if (_friendRegistered) return;
            _friendRegistered = true;
            QueueTrigger("friend_joined", false);
        }

        private void TrackFriends()
        {
            if (_friendRegistered) return;
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsListening) return;
            if (nm.IsServer)
            {
                if (nm.ConnectedClientsIds.Count > 1) MarkFriend();
            }
            else if (nm.IsConnectedClient)
            {
                MarkFriend();
            }
        }

        private void BeginSession(CompanyEconomyManager economy, int company)
        {
            BindEconomy(economy);
            _company = company;
            _owners.Clear();
            _lastCash = economy.GetCash(company);
            bool restored = _restoring || IntroProgressStore.LoadedFromSave;
            int owned = 0;

            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null || !b.IsSpawned) continue;
                _owners[b] = b.OwnerCompanyId.Value;
                if (b.OwnerCompanyId.Value != company) continue;
                owned++;
                string id = TextDB.BusinessId(b);
                if (id != null) QueueTrigger("business_purchased:" + id, true);
            }
            SuppressBusinessCounts();
            TrackCashThresholds(_lastCash, true);

            PelicanMealsBusiness pelican = PelicanMealsBusiness.Instance;
            _lastPelicanTier = pelican != null && pelican.IsSpawned ? pelican.Tier.Value : 0;
            if (restored)
            {
                _handled.Add("game_start");
                if (owned > 0) _handled.Add("first_cash");
            }
            _restoring = false;
            _story = StoryCastQuestDirector.Instance;
            _lastBeat = _story != null ? _story.BeatIndex : -1;
            _started = true;
            _nextDiscovery = 0f;
            DiscoverVenues();

            IntroTutorialDirector intro = IntroTutorialDirector.Instance;
            bool tutorial = intro != null && ReadFlag(IntroRunningField, intro);
            if (tutorial)
            {
                // The existing tutorial says the welcome; don't also send it to the phone.
                _handled.Add("game_start");
                
            }
            else
            {
                QueueTrigger("game_start", false);
            }
        }

        private void TrackBusinesses(int company)
        {
            int changed = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty b = businesses[i];
                if (b == null || !b.IsSpawned) continue;
                int owner = b.OwnerCompanyId.Value;
                if (!_owners.TryGetValue(b, out int previous))
                {
                    // A newly synchronized business establishes a baseline.
                    _owners[b] = owner;
                    if (owner == company)
                    {
                        string existing = TextDB.BusinessId(b);
                        if (existing != null) QueueTrigger("business_purchased:" + existing, true);
                    }
                    continue;
                }
                if (owner == previous) continue;
                _owners[b] = owner;
                TrackRivalChange(b, PlayerController.LocalPlayer, previous, owner, company);
                if (owner != company) continue;
                changed++;
                string id = TextDB.BusinessId(b);
                if (id != null) QueueTrigger("business_purchased:" + id, false);
            }
            if (changed > 0)
            {
                int count = MainBusinessCount(company);
                foreach (TextDB.Mentor m in TextDB.Mentors)
                {
                    if (m != null && TryThreshold(m.trigger, "businesses_owned:", out int n) && count >= n)
                        QueueTrigger(m.trigger, false);
                }
            }
        }

        private static bool IsMainBusiness(string id)
        {
            return id != null && int.TryParse(id, out int index) && index >= 0 && index < 14;
        }

        private static int MainBusinessCount(int company)
        {
            var ids = new HashSet<string>();
            foreach (BusinessProperty b in BusinessProperty.All)
            {
                if (b == null || !b.IsSpawned || b.OwnerCompanyId.Value != company) continue;
                string id = TextDB.BusinessId(b);
                if (IsMainBusiness(id)) ids.Add(id);
            }
            return ids.Count;
        }

        private void SuppressBusinessCounts()
        {
            int count = MainBusinessCount(_company);
            foreach (TextDB.Mentor m in TextDB.Mentors)
                if (m != null && TryThreshold(m.trigger, "businesses_owned:", out int n) && count >= n)
                    _handled.Add(m.trigger);
        }

        private static bool TryThreshold(string trigger, string prefix, out int value)
        {
            value = 0;
            return trigger != null && trigger.StartsWith(prefix, StringComparison.Ordinal) &&
                   int.TryParse(trigger.Substring(prefix.Length), out value);
        }

        private void OnCashChanged(int company, int cash)
        {
            if (company != _company) return;
            int previous = _lastCash;
            _lastCash = cash;
            if (!_started || _restoring || cash <= previous) return;
            TrackCashThresholds(cash, false);
            if (_economy != null && _economy.GetOwnedBusinessCount(company) > 0)
            {
                int payout = _economy.GetTotalIncomePerTick(company);
                int delta = cash - previous;
                if ((payout > 0 && delta >= payout && delta % payout == 0) ||
                    delta == CompanyEconomyManager.CustomerVisitPayout)
                    QueueTrigger("first_cash", false);
            }
        }

        private void TrackCashThresholds(int cash, bool suppress)
        {
            foreach (TextDB.Mentor m in TextDB.Mentors)
                if (m != null && TryThreshold(m.trigger, "cash_reached:", out int n) && cash >= n)
                    QueueTrigger(m.trigger, suppress);
        }

        private void TrackPelican(int company)
        {
            PelicanMealsBusiness p = PelicanMealsBusiness.Instance;
            if (p == null || !p.IsSpawned) return;
            int tier = p.Tier.Value;
            if (_lastPelicanTier > 0 && tier > _lastPelicanTier && p.OwnerCompany == company)
                QueueTrigger("first_upgrade", false);
            _lastPelicanTier = tier;
        }

        private void TrackStory(int company)
        {
            StoryCastQuestDirector story = StoryCastQuestDirector.Instance;
            if (story == null) return;
            if (_story != story)
            {
                _story = story;
                _lastBeat = story.BeatIndex;
                return;
            }
            int current = story.BeatIndex;
            if (current > _lastBeat && _lastBeat >= 0)
            {
                StoryQuestlineFile q = StoryCastCatalog.Questline;
                if (q != null && q.beats != null)
                {
                    for (int i = _lastBeat; i < current && i < q.beats.Length; i++)
                    {
                        StoryQuestBeat beat = q.beats[i];
                        if (beat == null) continue;
                        string completed = TextDB.MissionId(beat.id, beat.title);
                        if (completed != null) QueueTrigger("mission_completed:" + completed, false);
                    }
                    if (current < q.beats.Length && q.beats[current] != null)
                    {
                        StoryQuestBeat next = q.beats[current];
                        string started = TextDB.MissionId(next.id, next.title);
                        if (started != null) QueueTrigger("mission_started:" + started, false);
                    }
                }
            }
            _lastBeat = current;
        }

        private void QueueTrigger(string trigger, bool suppress)
        {
            if (string.IsNullOrEmpty(trigger) || _handled.Contains(trigger)) return;
            bool found = false;
            foreach (TextDB.Mentor m in TextDB.Mentors)
            {
                if (m == null || m.trigger != trigger) continue;
                found = true;
                if (!suppress && !string.IsNullOrWhiteSpace(m.text) && TextDB.IsWired(m.text)) _pending.Add(m);
            }
            if (found && !suppress && trigger.StartsWith("region_unlocked:", StringComparison.Ordinal))
            {
                string region = trigger.Substring("region_unlocked:".Length);
                string announcement = TextDB.Get("region." + region + ".unlock_announcement", "");
                if (!string.IsNullOrEmpty(announcement))
                    _pending.Insert(_pending.Count - 1, new TextDB.Mentor
                    {
                        id = "announcement_" + region,
                        trigger = trigger,
                        sender = "Las Vegas",
                        text = announcement
                    });
            }
            // Also collapse equivalent triggers if two messages describe the same purchase.
            if (found || suppress) _handled.Add(trigger);
        }

        private PhoneFeed GetPhoneFeed()
        {
            if (_phone == null) _phone = FindAnyObjectByType<PhoneRuntime>();
            if (_phone == null || PhoneFeedField == null) return null;
            return PhoneFeedField.GetValue(_phone) as PhoneFeed;
        }

        private static bool CoveredByTutorial(TextDB.Mentor m, bool tutorial)
        {
            if (m.trigger == "game_start") return tutorial;
            if (!tutorial) return false;
            if (m.trigger == "first_cash") return true;
            if (m.trigger != null && m.trigger.StartsWith("business_purchased:", StringComparison.Ordinal))
            {
                PlayerController p = PlayerController.LocalPlayer;
                CompanyEconomyManager e = CompanyEconomyManager.Instance;
                return p != null && e != null && e.GetOwnedBusinessCount(p.CompanyId.Value) <= 1;
            }
            return false;
        }

        private void DeliverMessages(IntroTutorialDirector intro)
        {
            // Remove tutorial duplicates immediately, before the tutorial can finish.
            bool tutorial = intro != null && ReadFlag(IntroRunningField, intro);
            if (tutorial)
            {
                for (int i = _pending.Count - 1; i >= 0; i--)
                    if (CoveredByTutorial(_pending[i], true)) _pending.RemoveAt(i);
            }
            if (_pending.Count == 0 || tutorial || Time.unscaledTime < _nextMessage) return;

            PhoneFeed feed = GetPhoneFeed();
            if (feed == null) return;

            string trigger = _pending[0].trigger;
            while (_pending.Count > 0 && _pending[0].trigger == trigger)
            {
                TextDB.Mentor m = _pending[0];
                _pending.RemoveAt(0);
                string sender = string.IsNullOrEmpty(m.sender) ? "Uncle Sal" : m.sender;
                bool duplicate = false;
                IReadOnlyList<PhoneNotice> notices = feed.Notices;
                for (int i = 0; i < notices.Count; i++)
                {
                    if (notices[i].Body == m.text &&
                        (notices[i].Title ?? "").StartsWith("Uncle Sal", StringComparison.Ordinal))
                    {
                        duplicate = true;
                        break;
                    }
                }
                if (!duplicate) feed.Push(sender, m.text);
            }
            _nextMessage = Time.unscaledTime + 3f;
        }

        private void UnbindProgress()
        {
            if (_economy != null) _economy.OnCompanyCashChanged -= OnCashChanged;
            if (_network != null) _network.OnClientConnectedCallback -= OnClientConnected;
            _economy = null;
            _network = null;
        }

        private void ResetSession()
        {
            UnbindProgress();
            ResetStoryScenes();
            ResetRoundFive(true);
            _started = false;
            _readySince = -1f;
            _restoring = false;
            _company = -1;
            _lastPelicanTier = 0;
            _handled.Clear();
            _pending.Clear();
            _owners.Clear();
            _friendRegistered = false;
            _story = null;
            _lastBeat = -1;
            _nextMessage = 0f;
            ClearVenues();
            _nextDiscovery = 0f;
        }
    }
}
