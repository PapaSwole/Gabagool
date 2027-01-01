using System;
using System.Collections;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Networking;

namespace Gabagool.Save
{
    /// <summary>
    /// Host-authoritative save/load coordinator. Clients never write save files.
    /// </summary>
    public sealed class SaveManager : MonoBehaviour
    {
        public static SaveManager Instance { get; private set; }

        public SaveableRegistry Registry { get; } = new SaveableRegistry();
        public SaveFileStore Store { get; private set; }
        public SaveConfigDto Config { get; private set; } = new SaveConfigDto();
        public string LastStatus { get; private set; } = "Save system ready";
        public bool IsBusy { get; private set; }

        public bool IsHostSessionActive
        {
            get
            {
                var nm = NetworkManager.Singleton;
                return nm != null && nm.IsServer && nm.IsListening;
            }
        }

        private SessionClockSaveable _clock;
        private SessionPlayersSaveable _players;
        private PlayerCompanyMapper _mapper;
        private string _pendingLoadSlotId;
        private float _autosaveElapsed;
        private bool _networkHooked;
        private Coroutine _loadRoutine;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            DontDestroyOnLoad(gameObject);

            Store = SaveFileStore.CreateDefault();
            Store.EnsureDirectory();
            Config = Store.LoadConfigOrDefault();
            ClampConfig();

            _clock = gameObject.GetComponent<SessionClockSaveable>() ?? gameObject.AddComponent<SessionClockSaveable>();
            _mapper = gameObject.GetComponent<PlayerCompanyMapper>() ?? gameObject.AddComponent<PlayerCompanyMapper>();
            _players = gameObject.GetComponent<SessionPlayersSaveable>() ?? gameObject.AddComponent<SessionPlayersSaveable>();
            var debugSaveable = gameObject.GetComponent<DebugTestSaveable>() ?? gameObject.AddComponent<DebugTestSaveable>();
            _players.Mapper = _mapper;

            Registry.Register(_clock);
            Registry.Register(_players);
            Registry.Register(debugSaveable);
        }

        private void OnEnable()
        {
            TryHookNetwork();
        }

        private void OnDestroy()
        {
            UnhookNetwork();
            if (Instance == this)
                Instance = null;
        }

        private void Update()
        {
            TryHookNetwork();

            if (!IsHostSessionActive)
                return;

            _clock.AddPlayTime(Time.unscaledDeltaTime);

            if (!Config.autosaveEnabled || Config.autosaveIntervalMinutes <= 0f)
                return;

            _autosaveElapsed += Time.unscaledDeltaTime;
            float intervalSeconds = Config.autosaveIntervalMinutes * 60f;
            if (_autosaveElapsed >= intervalSeconds)
            {
                _autosaveElapsed = 0f;
                SaveSlot(Config.autosaveSlotId, "Autosave");
            }
        }

        public void Register(ISaveable saveable)
        {
            Registry.Register(saveable);
        }

        public void Unregister(ISaveable saveable)
        {
            Registry.Unregister(saveable);
        }

        public bool SaveQuicksave()
        {
            return SaveSlot(Config.quicksaveSlotId, "Quicksave");
        }

        public bool SaveSlot(string slotId, string displayName)
        {
            if (!IsHostSessionActive)
            {
                SetStatus("Save ignored: only the host can write session files.");
                return false;
            }

            try
            {
                PlayerCompanyBindingDto[] bindings = _mapper.CaptureBindings();
                var metadata = new SaveSlotMetadataDto
                {
                    slotId = SaveSlotId.Sanitize(slotId),
                    displayName = string.IsNullOrWhiteSpace(displayName) ? Config.defaultDisplayName : displayName,
                    savedAtUtc = DateTime.UtcNow.ToString("o"),
                    playTimeSeconds = _clock.PlayTimeSeconds,
                    playerCompanyNames = _mapper.CaptureCompanyNames(bindings),
                    sceneName = SceneManager.GetActiveScene().name,
                    connectedPlayerCount = bindings.Length
                };

                Dictionary<string, string> blobs = Registry.CaptureAll();
                blobs[SaveFormat.SessionPlayersKey] = SaveSerializer.ToJson(new SessionPlayersSaveDto { players = bindings });
                blobs[SaveFormat.SessionClockKey] = _clock.CaptureJson();

                var saveFile = new SaveFileDto
                {
                    formatVersion = SaveFormat.CurrentVersion,
                    metadata = metadata,
                    blobs = SaveBlobMap.ToArray(blobs),
                    players = bindings
                };

                Store.WriteSlot(saveFile);
                SetStatus($"Saved '{metadata.displayName}' ({metadata.slotId}) playTime={metadata.playTimeSeconds:0}s");
                Debug.Log($"[Gabagool][Save] Wrote slot={metadata.slotId} path={Store.GetSlotPath(metadata.slotId)} players={bindings.Length}");
                return true;
            }
            catch (Exception ex)
            {
                SetStatus("Save failed: " + ex.Message);
                Debug.LogError("[Gabagool][Save] Save failed: " + ex);
                return false;
            }
        }

        public bool LoadMostRecent()
        {
            if (!Store.TryGetMostRecentSlotId(out string slotId))
            {
                SetStatus("Load ignored: no save slots found.");
                return false;
            }

            return RequestLoad(slotId);
        }

        public bool RequestLoad(string slotId)
        {
            string sanitized = SaveSlotId.Sanitize(slotId);
            var nm = NetworkManager.Singleton;

            if (nm != null && nm.IsClient && !nm.IsServer)
            {
                SetStatus("Load ignored: only the host can restore a session.");
                return false;
            }

            _pendingLoadSlotId = sanitized;

            if (nm == null || !nm.IsServer)
            {
                if (!TryStartHostForLoad())
                    return false;
            }

            if (_loadRoutine != null)
                StopCoroutine(_loadRoutine);
            _loadRoutine = StartCoroutine(LoadWhenReady(sanitized));
            return true;
        }

        public List<SaveSlotMetadataDto> ListSlots()
        {
            return Store.ListSlots();
        }

        private IEnumerator LoadWhenReady(string slotId)
        {
            IsBusy = true;
            SetStatus("Waiting for host and scene before load...");

            float timeout = 20f;
            while (timeout > 0f && !IsHostSessionActive)
            {
                timeout -= Time.unscaledDeltaTime;
                yield return null;
            }

            if (!IsHostSessionActive)
            {
                IsBusy = false;
                SetStatus("Load failed: host session did not start.");
                yield break;
            }

            yield return WaitForSceneReady();

            if (!Store.TryReadSlot(slotId, out SaveFileDto saveFile, out string error))
            {
                IsBusy = false;
                SetStatus("Load failed: " + error);
                yield break;
            }

            Dictionary<string, string> blobs = SaveBlobMap.FromArray(saveFile.blobs);
            if (saveFile.players != null && saveFile.players.Length > 0 &&
                !blobs.ContainsKey(SaveFormat.SessionPlayersKey))
            {
                blobs[SaveFormat.SessionPlayersKey] = SaveSerializer.ToJson(
                    new SessionPlayersSaveDto { players = saveFile.players });
            }

            Registry.RestoreAll(blobs);
            _autosaveElapsed = 0f;
            _pendingLoadSlotId = null;
            IsBusy = false;

            string name = saveFile.metadata != null ? saveFile.metadata.displayName : slotId;
            SetStatus($"Loaded '{name}' ({slotId}). Friends keep companies by Steam ID, else join order.");
            Debug.Log($"[Gabagool][Save] Restored slot={slotId} version={saveFile.formatVersion} blobs={blobs.Count}");
            _loadRoutine = null;
        }

        private IEnumerator WaitForSceneReady()
        {
            // Host start can hitch a frame; wait until the play scene is loaded and Start has run.
            yield return null;
            yield return null;

            float timeout = 10f;
            while (timeout > 0f)
            {
                Scene scene = SceneManager.GetActiveScene();
                if (scene.IsValid() && scene.isLoaded && IsHostSessionActive)
                    yield break;

                timeout -= Time.unscaledDeltaTime;
                yield return null;
            }
        }

        private bool TryStartHostForLoad()
        {
            var net = GabagoolNetworkController.Instance;
            if (net == null)
            {
                SetStatus("Load failed: GabagoolNetworkController missing.");
                return false;
            }

            SetStatus("Starting host so the saved session can be restored...");
            bool started = net.useSteam && net.IsSteamAvailable
                ? net.StartSteamHostSession()
                : net.StartHostSession();

            if (!started)
                SetStatus("Load failed: could not start host.");
            return started;
        }

        private void TryHookNetwork()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || _networkHooked)
                return;

            nm.OnServerStarted += HandleServerStarted;
            nm.OnServerStopped += HandleServerStopped;
            _mapper.BindNetworkCallbacks();
            _networkHooked = true;
        }

        private void UnhookNetwork()
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && _networkHooked)
            {
                nm.OnServerStarted -= HandleServerStarted;
                nm.OnServerStopped -= HandleServerStopped;
            }

            if (_mapper != null)
                _mapper.UnbindNetworkCallbacks();
            _networkHooked = false;
        }

        private void HandleServerStarted()
        {
            _autosaveElapsed = 0f;
            if (string.IsNullOrEmpty(_pendingLoadSlotId))
            {
                _clock.ResetClock();
                _mapper.BeginFreshSession();
            }
        }

        private void HandleServerStopped(bool _)
        {
            _mapper.BeginFreshSession();
            _clock.ResetClock();
        }

        private void ClampConfig()
        {
            if (Config.autosaveIntervalMinutes < 0.1f && Config.autosaveEnabled)
                Config.autosaveIntervalMinutes = 0.1f;
            if (string.IsNullOrWhiteSpace(Config.quicksaveSlotId))
                Config.quicksaveSlotId = SaveFormat.QuicksaveSlotId;
            if (string.IsNullOrWhiteSpace(Config.autosaveSlotId))
                Config.autosaveSlotId = SaveFormat.AutosaveSlotId;
        }

        private void SetStatus(string status)
        {
            LastStatus = status;
            Debug.Log("[Gabagool][Save] " + status);
        }
    }
}
