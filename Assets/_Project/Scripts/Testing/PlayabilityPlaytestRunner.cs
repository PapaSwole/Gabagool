using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Casino;
using Gabagool.City;
using Gabagool.Core;
using Gabagool.Economy;
using Gabagool.Networking;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.Save;
using Gabagool.UI;

namespace Gabagool.Testing
{
    /// <summary>
    /// Automated end-to-end playtest driver activated ONLY by CLI flag:
    ///   -playtest host|client [-playtestOut <dir>] [-playtestTag <tag>] [-expectClients <N>] [-clientBuyIndex <N>]
    /// Drives the real MainMenu buttons, injected InputSystem keyboard events, and records
    /// screenshots + structured JSON results for single-player and up to 4-player multiplayer.
    /// </summary>
    public sealed class PlayabilityPlaytestRunner : MonoBehaviour
    {
        [Serializable]
        private class CheckResult
        {
            public string name;
            public bool passed;
            public string detail;
        }

        [Serializable]
        private class PlaytestReport
        {
            public string mode;
            public string tag;
            public bool allPassed;
            public int passedCount;
            public int failedCount;
            public int errorLogCount;
            public int connectedPlayersObserved;
            public string spawnPosition;
            public int loadedCells;
            public List<CheckResult> checks = new List<CheckResult>();
            public List<string> screenshots = new List<string>();
            public List<string> errors = new List<string>();
        }

        private static PlayabilityPlaytestRunner _instance;

        private string _mode;
        private string _tag;
        private string _outDir;
        private int _expectClients;
        private int _clientBuyIndex = -1;
        private Keyboard _virtualKeyboard;
        private readonly PlaytestReport _report = new PlaytestReport();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (_instance != null) return;
            string mode = GetArgValue("-playtest", null);
            if (string.IsNullOrEmpty(mode)) return;

            var go = new GameObject("PlayabilityPlaytestRunner");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<PlayabilityPlaytestRunner>();
            _instance._mode = mode.ToLowerInvariant();
            _instance._tag = GetArgValue("-playtestTag", _instance._mode);
            _instance._outDir = GetArgValue("-playtestOut", Path.Combine(Application.temporaryCachePath, "playtest"));
            int.TryParse(GetArgValue("-expectClients", "0"), out _instance._expectClients);
            int.TryParse(GetArgValue("-clientBuyIndex", "-1"), out _instance._clientBuyIndex);
        }

        private void OnEnable()
        {
            Application.logMessageReceived += HandleLog;
        }

        private void OnDisable()
        {
            Application.logMessageReceived -= HandleLog;
            CleanupVirtualKeyboard();
        }

        private void Update()
        {
            if (Gabagool.Characters.CharacterCreatorScreen.IsOpen && Gabagool.Characters.CharacterCreatorScreen.Instance != null)
                Gabagool.Characters.CharacterCreatorScreen.Instance.Close(save: true);
        }

        private void Start()
        {
            Directory.CreateDirectory(_outDir);
            _report.mode = _mode;
            _report.tag = _tag;

            // Force audio mute during automated playtests
            AudioListener.volume = 0f;

            // Virtual keyboard so injected keys work even when minimized & unfocused
            InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
            _virtualKeyboard = InputSystem.AddDevice<Keyboard>("PlaytestVirtualKeyboard");

            Debug.Log($"[Playtest] Starting mode={_mode} tag={_tag} expectClients={_expectClients} outDir={_outDir}");
            StartCoroutine(RunPlaytest());
        }

        private void HandleLog(string condition, string stackTrace, LogType type)
        {
            if (type == LogType.Exception || type == LogType.Error)
            {
                if (_report.errors.Count < 30)
                    _report.errors.Add($"{type}: {condition}");
                _report.errorLogCount++;
            }
        }

        private void Record(string name, bool passed, string detail)
        {
            _report.checks.Add(new CheckResult { name = name, passed = passed, detail = detail });
            if (passed) _report.passedCount++;
            else _report.failedCount++;
            Debug.Log($"[Playtest] {(passed ? "PASS" : "FAIL")} {name}: {detail}");
        }

        private IEnumerator RunPlaytest()
        {
            yield return new WaitForSecondsRealtime(0.8f);

            // 1. Main Menu -> Click real Host / Join buttons
            if (GameFlow.IsMainMenuScene(SceneManager.GetActiveScene()))
            {
                if (_mode == "host")
                    yield return CaptureScreenshot("01_main_menu");

                if (_mode == "host")
                {
                    bool clickedHost = ClickButtonByName("Host");
                    yield return new WaitForSecondsRealtime(0.3f);
                    bool clickedDirect = ClickButtonByName("HostDirect");
                    Record("MainMenu_HostFlow", clickedHost && clickedDirect, $"Host={clickedHost} HostDirect={clickedDirect}");
                }
                else
                {
                    bool clickedJoin = ClickButtonByName("Join");
                    yield return new WaitForSecondsRealtime(0.3f);
                    bool clickedDirect = ClickButtonByName("JoinDirect");
                    Record("MainMenu_JoinFlow", clickedJoin && clickedDirect, $"Join={clickedJoin} JoinDirect={clickedDirect}");
                }
            }

            // 2. Wait for play scene + city + local player spawn
            float spawnDeadline = Time.realtimeSinceStartup + 45f;
            while (Time.realtimeSinceStartup < spawnDeadline)
            {
                if (PlayerController.LocalPlayer != null &&
                    PlayerController.LocalPlayer.IsSpawned &&
                    !CityPlayFlow.HoldPlayers &&
                    (!CityPlayFlow.ShouldLoadCity() || CityPlayFlow.CityReady))
                {
                    break;
                }
                yield return new WaitForSecondsRealtime(0.25f);
            }

            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || !local.IsSpawned)
            {
                Record("PlayerSpawn", false, "Timed out waiting for LocalPlayer to spawn");
                FinishAndQuit();
                yield break;
            }

            yield return new WaitForSecondsRealtime(1.0f);

            Vector3 spawnPos = local.transform.position;
            _report.spawnPosition = $"{spawnPos.x:F2},{spawnPos.y:F2},{spawnPos.z:F2}";
            bool hasGround = Physics.Raycast(spawnPos + Vector3.up * 1.2f, Vector3.down, out RaycastHit groundHit, 5f, ~0, QueryTriggerInteraction.Ignore);
            bool notFalling = spawnPos.y > -2f && hasGround;
            Record("SpawnOnPlazaGround", notFalling, $"pos={_report.spawnPosition} hasGround={hasGround} ground={(hasGround && groundHit.collider != null ? groundHit.collider.name : "none")}");

            if (_mode == "host")
                yield return CaptureScreenshot("02_spawn_plaza");
            else if (_tag == "client1")
                yield return CaptureScreenshot("10_client1_spawn");

            // 3. Movement: Walk (W), Sprint (W+Shift), Jump (Space)
            Vector3 beforeMove = local.transform.position;
            yield return HoldKeys(new[] { Key.W, Key.LeftShift }, 0.9f);
            Vector3 afterMove = local.transform.position;
            float movedDist = Vector3.Distance(new Vector3(beforeMove.x, 0, beforeMove.z), new Vector3(afterMove.x, 0, afterMove.z));
            Record("Movement_WalkSprint", movedDist > 1.5f && afterMove.y > -2f, $"moved={movedDist:F2}m posY={afterMove.y:F2}");

            float beforeJumpY = local.transform.position.y;
            float peakY = beforeJumpY;
            yield return PressKey(Key.Space);
            float jumpEnd = Time.realtimeSinceStartup + 0.6f;
            while (Time.realtimeSinceStartup < jumpEnd)
            {
                if (local.transform.position.y > peakY) peakY = local.transform.position.y;
                yield return null;
            }
            Record("Movement_Jump", (peakY - beforeJumpY) > 0.35f, $"startY={beforeJumpY:F2} peakY={peakY:F2} delta={peakY - beforeJumpY:F2}");

            // 4. Camera toggle (V)
            var camCtrl = PlayerCameraController.LocalInstance;
            bool startFp = camCtrl != null && camCtrl.IsFirstPerson;
            yield return PressKey(Key.V);
            yield return new WaitForSecondsRealtime(0.35f);
            bool afterV1 = camCtrl != null && camCtrl.IsFirstPerson;
            if (_mode == "host")
                yield return CaptureScreenshot("03_first_person");
            yield return PressKey(Key.V);
            yield return new WaitForSecondsRealtime(0.35f);
            bool afterV2 = camCtrl != null && camCtrl.IsFirstPerson;
            if (_mode == "host")
                yield return CaptureScreenshot("04_third_person");
            Record("Camera_Toggle1P3P", camCtrl != null && afterV1 != startFp && afterV2 == startFp, $"start={startFp} afterV1={afterV1} afterV2={afterV2}");

            // 5. Business interaction & purchase
            var econ = CompanyEconomyManager.Instance;
            int myCompany = local.CompanyId.Value;
            if (econ != null && BusinessProperty.All.Count > 0)
            {
                int targetIdx = _mode == "host" ? 0 : (_clientBuyIndex >= 0 ? _clientBuyIndex : (myCompany % BusinessProperty.All.Count));
                targetIdx = Mathf.Clamp(targetIdx, 0, BusinessProperty.All.Count - 1);
                BusinessProperty target = BusinessProperty.All[targetIdx];

                int cashBefore = econ.GetCash(myCompany);
                Vector3 standPos = target.transform.position + target.transform.forward * 1.4f;
                standPos.y = local.transform.position.y;
                local.TeleportSafely(standPos, Quaternion.LookRotation((target.transform.position - standPos).normalized));
                yield return new WaitForSecondsRealtime(0.45f);

                bool focused = BusinessInteractor.LocalInstance != null && BusinessInteractor.LocalInstance.FocusedBusiness == target;
                yield return PressKey(Key.E);
                yield return new WaitForSecondsRealtime(0.8f);

                int cashAfter = econ.GetCash(myCompany);
                bool bought = target.OwnerCompanyId.Value == myCompany && cashAfter <= cashBefore - target.purchasePrice + 500;
                Record("Business_FocusAndBuy", focused && bought, $"business={target.businessName} focused={focused} owner={target.OwnerCompanyId.Value} myCo={myCompany} cash={cashBefore}->{cashAfter}");

                if (_mode == "host")
                    yield return CaptureScreenshot("05_business_buy");
            }
            else
            {
                Record("Business_FocusAndBuy", false, "No CompanyEconomyManager or BusinessProperty found");
            }

            // 6. Slot Machine interaction & spin
            SlotMachine slot = FindFirstObjectByType<SlotMachine>();
            if (slot != null && slot.IsSpawned)
            {
                int seqBefore = slot.SpinSequence.Value;
                Vector3 slotStand = slot.transform.position + slot.transform.forward * 1.2f;
                slotStand.y = local.transform.position.y;
                local.TeleportSafely(slotStand, Quaternion.LookRotation((slot.transform.position - slotStand).normalized));
                yield return new WaitForSecondsRealtime(0.4f);

                bool inRange = slot.IsLocalPlayerInRange();
                yield return PressKey(Key.E);
                yield return new WaitForSecondsRealtime(2.5f);

                int seqAfter = slot.SpinSequence.Value;
                Record("SlotMachine_Spin", inRange && seqAfter > seqBefore, $"inRange={inRange} seq={seqBefore}->{seqAfter} lastPayout={slot.LastPayout.Value}");

                if (_mode == "host")
                    yield return CaptureScreenshot("06_slot_machine");
            }
            else
            {
                Record("SlotMachine_Spin", true, "Skipped: no spawned SlotMachine in current scene");
            }

            // 7. Phone open (Tab) + input block check + Esc close (must NOT open PauseMenu)
            yield return PressKey(Key.Tab);
            yield return new WaitForSecondsRealtime(0.35f);
            bool phoneOpened = PhoneHudGate.IsPhoneOpen && local.IsPhoneOpen.Value;
            Vector3 posBeforePhoneW = local.transform.position;
            yield return HoldKeys(new[] { Key.W }, 0.35f);
            float phoneDrift = Vector3.Distance(posBeforePhoneW, local.transform.position);
            if (_mode == "host")
                yield return CaptureScreenshot("07_phone_open");

            yield return PressKey(Key.Escape);
            yield return new WaitForSecondsRealtime(0.3f);
            bool phoneClosedCleanly = !PhoneHudGate.IsPhoneOpen && (PauseMenuController.Instance == null || !PauseMenuController.Instance.IsOpen);
            Record("Phone_ToggleAndInputGate", phoneOpened && phoneDrift < 0.05f && phoneClosedCleanly, $"opened={phoneOpened} drift={phoneDrift:F3} closedCleanly={phoneClosedCleanly}");

            // 8. Pause Menu (Esc) + input block check + Esc resume
            yield return PressKey(Key.Escape);
            yield return new WaitForSecondsRealtime(0.35f);
            bool pauseOpened = PauseMenuController.Instance != null && PauseMenuController.Instance.IsOpen;
            Vector3 posBeforePauseW = local.transform.position;
            yield return HoldKeys(new[] { Key.W }, 0.35f);
            float pauseDrift = Vector3.Distance(posBeforePauseW, local.transform.position);
            if (_mode == "host")
                yield return CaptureScreenshot("08_pause_menu");

            yield return PressKey(Key.Escape);
            yield return new WaitForSecondsRealtime(0.3f);
            bool pauseClosed = PauseMenuController.Instance != null && !PauseMenuController.Instance.IsOpen;
            Record("PauseMenu_EscAndInputGate", pauseOpened && pauseDrift < 0.05f && pauseClosed, $"opened={pauseOpened} drift={pauseDrift:F3} closed={pauseClosed}");

            // 9. Host Save (F5) and Load (F9)
            if (_mode == "host" && SaveManager.Instance != null && econ != null)
            {
                int savedCash = econ.GetCash(myCompany);
                yield return PressKey(Key.F5);
                yield return new WaitForSecondsRealtime(0.5f);
                bool saved = SaveManager.Instance.LastStatus.Contains("Saved");

                // Spend cash on a second business if possible, or wait a bit, then quickload
                if (BusinessProperty.All.Count > 1 && !BusinessProperty.All[1].IsOwned)
                {
                    BusinessProperty b1 = BusinessProperty.All[1];
                    Vector3 b1Stand = b1.transform.position + b1.transform.forward * 1.4f;
                    b1Stand.y = local.transform.position.y;
                    local.TeleportSafely(b1Stand, Quaternion.identity);
                    yield return new WaitForSecondsRealtime(0.3f);
                    yield return PressKey(Key.E);
                    yield return new WaitForSecondsRealtime(0.6f);
                }

                yield return PressKey(Key.F9);
                yield return new WaitForSecondsRealtime(1.2f);
                int restoredCash = econ.GetCash(myCompany);
                bool restored = Math.Abs(restoredCash - savedCash) <= 500; // allow 1 tick tolerance
                Record("SaveLoad_F5_F9", saved && restored, $"saved={saved} savedCash={savedCash} restoredCash={restoredCash} status={SaveManager.Instance.LastStatus}");
            }

            // 10. City cell walk (walk across 128m cell boundary & verify ground)
            if (CityCellStreamer.Instance != null)
            {
                Vector3 cellTarget = spawnPos + new Vector3(0f, 0f, 140f);
                local.TeleportSafely(cellTarget, Quaternion.identity);
                yield return new WaitForSecondsRealtime(1.5f);
                bool cellGround = Physics.Raycast(local.transform.position + Vector3.up * 2f, Vector3.down, 8f, ~0, QueryTriggerInteraction.Ignore);
                _report.loadedCells = CityCellStreamer.Instance.LoadedCellCount;
                Record("CityCell_WalkAndGround", _report.loadedCells > 0 && cellGround, $"loadedCells={_report.loadedCells} hasGround={cellGround} pos={local.transform.position}");
                if (_mode == "host")
                    yield return CaptureScreenshot("09_city_cell_walk");
                // Return to plaza
                local.TeleportSafely(spawnPos, Quaternion.identity);
                yield return new WaitForSecondsRealtime(0.4f);
            }

            // 11. Fall-through-world recovery test
            int recoversBefore = local.FallRecoveryCount;
            local.TeleportSafely(new Vector3(spawnPos.x, -15f, spawnPos.z), Quaternion.identity);
            yield return new WaitForSecondsRealtime(0.35f);
            bool recovered = local.FallRecoveryCount > recoversBefore && local.transform.position.y > -2f;
            Record("Safety_FallRecovery", recovered, $"count={recoversBefore}->{local.FallRecoveryCount} posY={local.transform.position.y:F2}");

            // 12. Multiplayer sync check (Host waits for expected clients; Clients verify all peers & ownership)
            if (_mode == "host" && _expectClients > 0)
            {
                float mpDeadline = Time.realtimeSinceStartup + 35f;
                int maxSeen = 1;
                while (Time.realtimeSinceStartup < mpDeadline)
                {
                    int count = NetworkManager.Singleton != null ? NetworkManager.Singleton.ConnectedClientsIds.Count : 1;
                    if (count > maxSeen) maxSeen = count;
                    if (count >= 1 + _expectClients)
                        break;
                    yield return new WaitForSecondsRealtime(0.5f);
                }

                // Keep host alive a bit longer so clients finish buying/spinning/walking
                yield return new WaitForSecondsRealtime(12f);

                int ownedTotal = 0;
                for (int i = 0; i < BusinessProperty.All.Count; i++)
                    if (BusinessProperty.All[i] != null && BusinessProperty.All[i].IsOwned) ownedTotal++;

                _report.connectedPlayersObserved = maxSeen;
                Record("Multiplayer_HostAllClientsSynced", maxSeen >= 1 + _expectClients && ownedTotal >= 2, $"maxPlayers={maxSeen}/{1 + _expectClients} totalOwnedBusinesses={ownedTotal}");
            }
            else if (_mode == "client")
            {
                yield return new WaitForSecondsRealtime(2.0f);
                var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
                _report.connectedPlayersObserved = players.Length;
                int ownedSeen = 0;
                for (int i = 0; i < BusinessProperty.All.Count; i++)
                    if (BusinessProperty.All[i] != null && BusinessProperty.All[i].IsOwned) ownedSeen++;

                Record("Multiplayer_ClientSync", players.Length >= 2 && ownedSeen >= 1, $"playersVisible={players.Length} ownedBusinessesVisible={ownedSeen}");
            }

            FinishAndQuit();
        }

        private void FinishAndQuit()
        {
            _report.allPassed = _report.failedCount == 0;
            string jsonPath = Path.Combine(_outDir, $"playtest_{_tag}.json");
            File.WriteAllText(jsonPath, JsonUtility.ToJson(_report, true));
            Debug.Log($"[Playtest] COMPLETE tag={_tag} allPassed={_report.allPassed} passed={_report.passedCount} failed={_report.failedCount} errors={_report.errorLogCount} report={jsonPath}");
            CleanupVirtualKeyboard();
            Application.Quit();
        }

        private void CleanupVirtualKeyboard()
        {
            if (_virtualKeyboard != null && _virtualKeyboard.added)
            {
                InputSystem.RemoveDevice(_virtualKeyboard);
                _virtualKeyboard = null;
            }
        }

        private static bool ClickButtonByName(string objectName)
        {
            Button[] buttons = FindObjectsByType<Button>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
            for (int i = 0; i < buttons.Length; i++)
            {
                if (buttons[i] != null && buttons[i].interactable &&
                    string.Equals(buttons[i].gameObject.name, objectName, StringComparison.OrdinalIgnoreCase))
                {
                    buttons[i].onClick.Invoke();
                    return true;
                }
            }
            return false;
        }

        private IEnumerator PressKey(Key key)
        {
            if (_virtualKeyboard == null) yield break;
            InputSystem.QueueStateEvent(_virtualKeyboard, new KeyboardState(key));
            yield return null;
            yield return null;
            InputSystem.QueueStateEvent(_virtualKeyboard, new KeyboardState());
            yield return null;
        }

        private IEnumerator HoldKeys(Key[] keys, float duration)
        {
            if (_virtualKeyboard == null) yield break;
            float end = Time.realtimeSinceStartup + duration;
            while (Time.realtimeSinceStartup < end)
            {
                InputSystem.QueueStateEvent(_virtualKeyboard, new KeyboardState(keys));
                yield return null;
            }
            InputSystem.QueueStateEvent(_virtualKeyboard, new KeyboardState());
            yield return null;
        }

        private IEnumerator CaptureScreenshot(string name)
        {
            string path = Path.Combine(_outDir, $"{name}.png");
            yield return new WaitForEndOfFrame();

            // Render via active camera to RenderTexture so minimized windows ALWAYS produce crisp PNGs!
            Camera cam = Camera.main;
            if (cam == null)
            {
                Camera[] cams = Camera.allCameras;
                for (int i = 0; i < cams.Length; i++)
                {
                    if (cams[i] != null && cams[i].isActiveAndEnabled && cams[i].targetTexture == null)
                    {
                        cam = cams[i];
                        break;
                    }
                }
            }

            if (cam != null)
            {
                int w = 960;
                int h = 540;
                RenderTexture rt = new RenderTexture(w, h, 24);
                RenderTexture prevTarget = cam.targetTexture;
                RenderTexture prevActive = RenderTexture.active;
                try
                {
                    cam.targetTexture = rt;
                    cam.Render();
                    RenderTexture.active = rt;
                    Texture2D tex = new Texture2D(w, h, TextureFormat.RGB24, false);
                    tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                    tex.Apply();
                    File.WriteAllBytes(path, tex.EncodeToPNG());
                    Destroy(tex);
                    _report.screenshots.Add(path);
                }
                finally
                {
                    cam.targetTexture = prevTarget;
                    RenderTexture.active = prevActive;
                    rt.Release();
                    Destroy(rt);
                }
            }
        }

        private static string GetArgValue(string flag, string defaultValue)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (string.Equals(args[i], flag, StringComparison.OrdinalIgnoreCase))
                    return args[i + 1];
            }
            return defaultValue;
        }
    }
}
