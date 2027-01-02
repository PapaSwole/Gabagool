using System;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Casino;
using Gabagool.Player;
using Gabagool.World;

namespace Gabagool.Economy
{
    [Serializable]
    public class ObjectiveDef
    {
        public string id;
        public string title;
        public string hint;
        public string trigger;
        public string reward;
    }

    [Serializable]
    public class ObjectiveList
    {
        public ObjectiveDef[] objectives;
    }

    /// <summary>
    /// Top-right guided objective tracker (R&amp;D objectives.md). Local to each player.
    /// Objectives come from Resources/Objectives/objectives.json. Objectives whose feature
    /// does not exist yet (co-op pool, build bar, expansion buildings) are skipped so the
    /// tracker never gets stuck. After the list, it shows the next milestone goal.
    /// H hides or shows the panel. Once nearly everything is done it shrinks to a "Next goal" line.
    /// </summary>
    public class ObjectiveTracker : MonoBehaviour
    {
        private const string ResourcePath = "Objectives/objectives";

        private static ObjectiveTracker _instance;
        private readonly List<ObjectiveDef> _defs = new List<ObjectiveDef>();
        private readonly HashSet<string> _done = new HashSet<string>();
        private bool _hidden;
        private bool _loaded;

        private Vector3 _lastPos;
        private bool _hasLastPos;
        private float _moved;
        private float _sprintTime;
        private bool _jumped;
        private bool _cameraToggled;
        private bool _saved;
        private bool _spun;
        private int _lastSpinSeq = -1;
        private bool _phoneOpened;

        private string _toastTitle;
        private string _toastBody;
        private float _toastUntil;

        private GUIStyle _box, _title, _hint, _small, _toastStyle, _toastBodyStyle;
        private Texture2D _bg, _toastBg;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null) return;
            var go = new GameObject("ObjectiveTracker");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<ObjectiveTracker>();
        }

        private void Awake()
        {
            LoadObjectives();
        }

        private void LoadObjectives()
        {
            _defs.Clear();
            TextAsset asset = Resources.Load<TextAsset>(ResourcePath);
            ObjectiveList list = null;
            if (asset != null)
            {
                try { list = JsonUtility.FromJson<ObjectiveList>(asset.text); }
                catch (Exception ex) { Debug.LogWarning("[Gabagool][Objectives] JSON parse failed: " + ex.Message); }
            }
            if (list != null && list.objectives != null)
                _defs.AddRange(list.objectives);
            _loaded = true;
            Debug.Log("[Gabagool][Objectives] Loaded objectives count=" + _defs.Count + " source=" + (asset != null ? "json" : "none"));
        }

        private static int LocalCompany()
        {
            PlayerController p = PlayerController.LocalPlayer;
            return p != null && p.IsSpawned ? p.CompanyId.Value : -1;
        }

        private static bool ExpansionBuildingsExist()
        {
            foreach (var b in BusinessProperty.All)
                if (b != null && b.businessIndex >= EconomyCatalog.ExistingBusinessCount) return true;
            return false;
        }

        private static bool FeatureExists(string trigger)
        {
            switch (trigger)
            {
                case "coop_pool":
                case "build_bar":
                    return false;
                case "own_expansion":
                    return ExpansionBuildingsExist();
                default:
                    return true;
            }
        }

        private int OwnedCount(int company)
        {
            int n = 0;
            foreach (var b in BusinessProperty.All)
                if (b != null && b.OwnerCompanyId.Value == company) n++;
            return n;
        }

        private bool OwnsIndex(int company, int index)
        {
            foreach (var b in BusinessProperty.All)
                if (b != null && b.businessIndex == index && b.OwnerCompanyId.Value == company) return true;
            return false;
        }

        private bool AnyUpgraded(int company)
        {
            foreach (var b in BusinessProperty.All)
                if (b != null && b.OwnerCompanyId.Value == company && b.CurrentTier > 1) return true;
            return false;
        }

        private static float HorizontalDistance(Vector3 a, Vector3 b)
        {
            float dx = a.x - b.x;
            float dz = a.z - b.z;
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        private bool NearBillboard(Vector3 pos)
        {
            TimmyBillboard[] boards = FindObjectsByType<TimmyBillboard>(FindObjectsSortMode.None);
            for (int i = 0; i < boards.Length; i++)
                if (boards[i] != null && HorizontalDistance(pos, boards[i].transform.position) <= 16f) return true;
            return false;
        }

        private bool InBusinessHall(Vector3 pos)
        {
            foreach (var b in BusinessProperty.All)
                if (b != null && HorizontalDistance(pos, b.transform.position) <= 28f) return true;
            return false;
        }

        private bool IsComplete(ObjectiveDef d)
        {
            PlayerController p = PlayerController.LocalPlayer;
            int company = LocalCompany();
            var econ = CompanyEconomyManager.Instance;
            switch (d.trigger)
            {
                case "move": return _moved >= 15f;
                case "sprint": return _sprintTime >= 2f;
                case "jump": return _jumped;
                case "camera": return _cameraToggled;
                case "billboard": return p != null && p.transform.position.x > 40f && NearBillboard(p.transform.position);
                case "hall": return p != null && p.transform.position.x > 10f && InBusinessHall(p.transform.position);
                case "own_diner": return company >= 0 && OwnsIndex(company, 0);
                case "income": return company >= 0 && econ != null && econ.GetIncomeTickCount(company) > 0;
                case "slot": return _spun;
                case "phone": return _phoneOpened || (p != null && p.IsSpawned && p.IsPhoneOpen.Value);
                case "own_two": return company >= 0 && OwnedCount(company) >= 2;
                case "upgrade": return company >= 0 && AnyUpgraded(company);
                case "save": return _saved;
                case "own_three": return company >= 0 && OwnedCount(company) >= 3;
                case "cash_50k": return company >= 0 && econ != null && econ.GetCash(company) >= 50000;
                case "own_expansion": return company >= 0 && OwnsIndex(company, EconomyCatalog.ExistingBusinessCount);
                default: return false;
            }
        }

        private void TrackInputAndMotion()
        {
            PlayerController p = PlayerController.LocalPlayer;
            if (p == null || !p.IsSpawned)
            {
                _hasLastPos = false;
                return;
            }

            // Only count keys while this game window has focus, so typing elsewhere never completes objectives.
            var kb = Application.isFocused ? Keyboard.current : null;
            Vector3 pos = p.transform.position;
            if (_hasLastPos)
            {
                float step = HorizontalDistance(pos, _lastPos);
                bool walking = kb != null && (kb.wKey.isPressed || kb.aKey.isPressed || kb.sKey.isPressed || kb.dKey.isPressed);
                var padNow = Gamepad.current;
                if (padNow != null && padNow.leftStick.ReadValue().sqrMagnitude > 0.1f) walking = true;
                if (step < 5f && walking) _moved += step; // only count real walking, not teleports or network corrections
            }
            _lastPos = pos;
            _hasLastPos = true;

            if (kb != null)
            {
                bool moving = kb.wKey.isPressed || kb.aKey.isPressed || kb.sKey.isPressed || kb.dKey.isPressed;
                if (moving && (kb.leftShiftKey.isPressed || kb.rightShiftKey.isPressed))
                    _sprintTime += Time.deltaTime;
                if (kb.spaceKey.wasPressedThisFrame) _jumped = true;
                if (kb.f5Key.wasPressedThisFrame) _saved = true;
                if (kb.hKey.wasPressedThisFrame)
                {
                    _hidden = !_hidden;
                    Debug.Log("[Gabagool][Objectives] Panel hidden=" + _hidden);
                }
            }

            var cam = PlayerCameraController.LocalInstance;
            if (cam != null && cam.IsFirstPerson) _cameraToggled = true;

            if (p.IsPhoneOpen.Value && !_phoneOpened)
            {
                _phoneOpened = true;
                Debug.Log("[Gabagool][Objectives] Phone opened detected");
            }

            int company = LocalCompany();
            SlotMachine[] slots = FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            int seqSum = 0;
            bool mineSpun = false;
            for (int i = 0; i < slots.Length; i++)
            {
                if (slots[i] == null || !slots[i].IsSpawned) continue;
                seqSum += slots[i].SpinSequence.Value;
                if (slots[i].SpinSequence.Value > 0 && slots[i].LastCompanyId.Value == company) mineSpun = true;
            }
            if (_lastSpinSeq < 0) _lastSpinSeq = seqSum;
            if (mineSpun && seqSum != _lastSpinSeq) _spun = true;
            if (mineSpun && slots.Length > 0 && _lastSpinSeq == 0 && seqSum > 0) _spun = true;
            _lastSpinSeq = seqSum;
        }

        private int _activeCount;
        private int _doneCount;

        private void Update()
        {
            if (!_loaded) return;
            PlayerController p = PlayerController.LocalPlayer;
            if (p == null || !p.IsSpawned) return;

            TrackInputAndMotion();

            _activeCount = 0;
            _doneCount = 0;
            foreach (var d in _defs)
            {
                if (!FeatureExists(d.trigger)) continue;
                _activeCount++;
                if (_done.Contains(d.id)) { _doneCount++; continue; }
                if (IsComplete(d))
                {
                    _done.Add(d.id);
                    _doneCount++;
                    ShowToast("OBJECTIVE COMPLETE!", d.title + (string.IsNullOrEmpty(d.reward) ? "" : "   Reward: " + d.reward));
                    Debug.Log("[Gabagool][Objectives] Complete id=" + d.id + " title=\"" + d.title + "\" done=" + _doneCount + "/" + _activeCount);
                }
            }
        }

        private ObjectiveDef CurrentObjective()
        {
            foreach (var d in _defs)
            {
                if (!FeatureExists(d.trigger)) continue;
                if (!_done.Contains(d.id)) return d;
            }
            return null;
        }

        private void NextMilestoneGoal(out string title, out string hint)
        {
            title = "Keep building your Vegas empire!";
            hint = "Upgrade your businesses and grow your cash";
            int company = LocalCompany();
            var econ = CompanyEconomyManager.Instance;
            if (company < 0 || econ == null) return;

            // Milestone chain in design order.
            int[] order =
            {
                MilestoneCatalog.FirstBuck, MilestoneCatalog.DinerDynasty, MilestoneCatalog.NeonNights,
                MilestoneCatalog.HighRoller, MilestoneCatalog.FremontFamous, MilestoneCatalog.StripStar,
                MilestoneCatalog.SphereOfInfluence, MilestoneCatalog.CasinoKing, MilestoneCatalog.GabagoolLegend
            };
            bool expansion = ExpansionBuildingsExist();
            foreach (int id in order)
            {
                if (econ.HasMilestone(company, id)) continue;
                bool needsExpansion = id >= MilestoneCatalog.FremontFamous;
                MilestoneDef m = MilestoneCatalog.All[id];
                if (needsExpansion && !expansion)
                {
                    title = m.Name + " (coming soon)";
                    hint = m.Description + " - new buildings arrive in a future update";
                    return;
                }
                title = m.Name;
                hint = m.Description + (m.Bonus > 0 ? " (+$" + m.Bonus.ToString("N0") + ")" : "");
                return;
            }
            title = "Gabagool Legend!";
            hint = "You completed every goal. Enjoy your city!";
        }

        private void ShowToast(string title, string body)
        {
            _toastTitle = title;
            _toastBody = body;
            _toastUntil = Time.unscaledTime + 4f;
        }

        private static FieldInfo _introRunningField;
        private static bool _introFieldLookedUp;

        /// <summary>
        /// True while Fabio's Uncle Sal intro tutorial is running for the local player.
        /// Reads the director's private running flag so his files stay untouched.
        /// </summary>
        private static bool IntroTutorialActive()
        {
            var director = Gabagool.Story.Intro.IntroTutorialDirector.Instance;
            if (director == null || !director.isActiveAndEnabled) return false;
            if (!_introFieldLookedUp)
            {
                _introFieldLookedUp = true;
                _introRunningField = typeof(Gabagool.Story.Intro.IntroTutorialDirector).GetField("_running", BindingFlags.NonPublic | BindingFlags.Instance);
            }
            if (_introRunningField == null || _introRunningField.FieldType != typeof(bool)) return false;
            try { return (bool)_introRunningField.GetValue(director); }
            catch (Exception) { return false; }
        }

        private void OnGUI()
        {
            if (!_loaded || _defs.Count == 0) return;
            PlayerController p = PlayerController.LocalPlayer;
            if (p == null || !p.IsSpawned) return;
            EnsureStyles();

            if (!_hidden && !IntroTutorialActive())
                DrawPanel();

            if (!string.IsNullOrEmpty(_toastTitle) && Time.unscaledTime <= _toastUntil && !IntroTutorialActive())
            {
                float w = 520f;
                float x = (Screen.width - w) * 0.5f;
                float y = 162f;
                GUI.DrawTexture(new Rect(x, y, w, 62f), _toastBg);
                GUI.Label(new Rect(x + 10f, y + 4f, w - 20f, 30f), _toastTitle, _toastStyle);
                GUI.Label(new Rect(x + 10f, y + 32f, w - 20f, 26f), _toastBody, _toastBodyStyle);
            }
        }

        private void DrawPanel()
        {
            float w = 330f;
            float x = Screen.width - w - 16f;
            int bizCount = BusinessProperty.All.Count;
            float y = 16f + 44f + Mathf.Max(1, bizCount) * 26f + 12f; // below the businesses panel

            ObjectiveDef current = CurrentObjective();
            bool nearlyDone = _activeCount > 0 && _doneCount >= _activeCount - 1;

            if (current == null || nearlyDone)
            {
                NextMilestoneGoal(out string title, out string hint);
                if (current != null)
                {
                    // One objective left: keep it visible but compact.
                    GUI.DrawTexture(new Rect(x, y, w, 62f), _bg);
                    GUI.Label(new Rect(x + 10f, y + 4f, w - 20f, 22f), "OBJECTIVE: " + current.title, _title);
                    GUI.Label(new Rect(x + 10f, y + 26f, w - 20f, 20f), current.hint, _hint);
                    GUI.Label(new Rect(x + 10f, y + 44f, w - 20f, 16f), _doneCount + "/" + _activeCount + " done   (H hides)", _small);
                    return;
                }
                GUI.DrawTexture(new Rect(x, y, w, 44f), _bg);
                GUI.Label(new Rect(x + 10f, y + 3f, w - 20f, 20f), "NEXT GOAL: " + title, _title);
                GUI.Label(new Rect(x + 10f, y + 23f, w - 20f, 18f), hint + "   (H)", _hint);
                return;
            }

            float h = 104f;
            GUI.DrawTexture(new Rect(x, y, w, h), _bg);
            GUI.Label(new Rect(x + 10f, y + 4f, w - 20f, 18f), "OBJECTIVES  " + _doneCount + "/" + _activeCount + "   (H hides)", _small);
            GUI.Label(new Rect(x + 10f, y + 22f, w - 20f, 24f), current.title, _title);

            // Wrapped hint.
            GUI.Label(new Rect(x + 10f, y + 46f, w - 20f, 36f), current.hint, _hint);
            if (!string.IsNullOrEmpty(current.reward))
                GUI.Label(new Rect(x + 10f, y + 82f, w - 20f, 18f), "Reward: " + current.reward, _small);
        }

        private void EnsureStyles()
        {
            if (_box != null) return;
            _bg = Solid(new Color(0.05f, 0.04f, 0.1f, 0.82f));
            _toastBg = Solid(new Color(0.05f, 0.25f, 0.12f, 0.9f));
            _box = new GUIStyle(GUI.skin.box);
            _title = new GUIStyle(GUI.skin.label) { fontSize = 16, fontStyle = FontStyle.Bold, wordWrap = true };
            _title.normal.textColor = new Color(1f, 0.85f, 0.3f);
            _hint = new GUIStyle(GUI.skin.label) { fontSize = 13, wordWrap = true };
            _hint.normal.textColor = Color.white;
            _small = new GUIStyle(GUI.skin.label) { fontSize = 11 };
            _small.normal.textColor = new Color(0.75f, 0.8f, 0.9f);
            _toastStyle = new GUIStyle(GUI.skin.label) { fontSize = 20, fontStyle = FontStyle.Bold, alignment = TextAnchor.MiddleCenter };
            _toastStyle.normal.textColor = new Color(0.6f, 1f, 0.6f);
            _toastBodyStyle = new GUIStyle(GUI.skin.label) { fontSize = 15, alignment = TextAnchor.MiddleCenter };
            _toastBodyStyle.normal.textColor = Color.white;
        }

        private static Texture2D Solid(Color c)
        {
            var t = new Texture2D(1, 1);
            t.SetPixel(0, 0, c);
            t.Apply();
            return t;
        }
    }
}
