using System.Collections;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.City;
using Gabagool.Networking;
using Gabagool.Player;

namespace Gabagool.Core
{
    /// <summary>
    /// After Host/Join loads Block01_Play, additive-loads Vegas_R00_District,
    /// holds players until plaza ground is present, then hides the greybox block.
    /// Cell scenes stay local through CityCellStreamer and are not NGO-synced.
    /// </summary>
    public class CityPlayFlow : MonoBehaviour
    {
        public const string DistrictSceneName = "Vegas_R00_District";
        public const float CellSizeMeters = 128f;

        public static CityPlayFlow Instance { get; private set; }
        public static bool HoldPlayers { get; private set; }
        public static bool CityReady { get; private set; }

        private Coroutine _session;
        private readonly HashSet<Transform> _heldPlayers = new HashSet<Transform>();

        public static bool ShouldLoadCity()
        {
            GameSettings.EnsureLoaded();
            if (HasBlock01Override())
                return false;
            return GameSettings.UseVegasCity;
        }

        public static bool IsCitySceneLoaded()
        {
            return IsSceneLoaded(DistrictSceneName);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (Instance != null)
                return;

            var go = new GameObject("CityPlayFlow");
            DontDestroyOnLoad(go);
            Instance = go.AddComponent<CityPlayFlow>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            if (IsPlaySceneLoaded())
                BeginSessionIfNeeded();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
            HoldPlayers = false;
            CityReady = false;
        }

        private void Update()
        {
            if (!ShouldLoadCity() || !IsPlaySceneLoaded())
                return;

            RegisterPlayerAnchors();
            if (CityReady && _businessesPlaced)
                MaintainCityBusinesses();
            if (HoldPlayers)
                HoldSpawnedPlayers();
            else if (CityReady)
                HoldPlayersWithoutGround();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (GameFlow.IsMainMenuScene(scene) && mode == LoadSceneMode.Single)
            {
                StopSession();
                RestoreGreybox();
                return;
            }

            if (GameFlow.IsPlayScene(scene))
                BeginSessionIfNeeded();
        }

        private void BeginSessionIfNeeded()
        {
            if (!ShouldLoadCity())
            {
                HoldPlayers = false;
                CityReady = false;
                return;
            }

            if (_session != null)
                return;

            HoldPlayers = true;
            CityReady = false;
            _session = StartCoroutine(RunCitySession());
        }

        private void StopSession()
        {
            if (_session != null)
            {
                StopCoroutine(_session);
                _session = null;
            }

            ReleaseHeldPlayers();
            HoldPlayers = false;
            CityReady = false;
        }

        private IEnumerator RunCitySession()
        {
            HoldSpawnedPlayers();

            yield return LoadDistrictScene();
            if (!IsCitySceneLoaded())
            {
                Debug.LogError("[Gabagool] Vegas_R00_District failed to load. Leaving the Block01 greybox active.");
                HoldPlayers = false;
                ReleaseHeldPlayers();
                _session = null;
                yield break;
            }

            CityPerformanceBootstrap.TryInstall();
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null)
            {
                streamer.includeFremont = false;
                streamer.includeVegas = true;
            }

            RegisterPlayerAnchors();
            List<Transform> plazaSlots = FindPlazaSlots();
            if (streamer != null && plazaSlots.Count > 0)
                streamer.RegisterAnchor(plazaSlots[0]);

            float deadline = Time.realtimeSinceStartup + 20f;
            while (Time.realtimeSinceStartup < deadline && !IsSpawnGroundReady())
            {
                HoldSpawnedPlayers();
                RegisterPlayerAnchors();
                yield return null;
            }

            if (!IsSpawnGroundReady())
                Debug.LogWarning("[Gabagool] Plaza ground/cell was not ready before timeout. Spawning anyway.");

            if (GabagoolNetworkController.Instance != null)
            {
                GabagoolNetworkController.Instance.CacheSpawnPoints();
                var nm = NetworkManager.Singleton;
                if (nm != null && nm.IsServer)
                    GabagoolNetworkController.Instance.PlaceConnectedPlayersAtSpawns();
            }

            HideGreybox();
            CityReady = true;
            HoldPlayers = false;
            ReleaseHeldPlayers();
            RegisterPlayerAnchors();
            Debug.Log("[Gabagool] Vegas city ready. Players held until plaza ground loaded.");
            _session = null;
        }

        private IEnumerator LoadDistrictScene()
        {
            if (IsCitySceneLoaded())
                yield break;

            if (!Application.CanStreamedLevelBeLoaded(DistrictSceneName))
            {
                Debug.LogError("[Gabagool] Vegas_R00_District is not in Build Settings.");
                yield break;
            }

            var nm = NetworkManager.Singleton;
            bool ngo = nm != null && nm.IsListening && nm.NetworkConfig.EnableSceneManagement && nm.SceneManager != null;

            if (ngo && nm.IsServer)
            {
                float startDeadline = Time.realtimeSinceStartup + 15f;
                SceneEventProgressStatus status = SceneEventProgressStatus.SceneEventInProgress;
                while (Time.realtimeSinceStartup < startDeadline)
                {
                    status = nm.SceneManager.LoadScene(DistrictSceneName, LoadSceneMode.Additive);
                    if (status == SceneEventProgressStatus.Started)
                        break;
                    if (status != SceneEventProgressStatus.SceneEventInProgress)
                        break;
                    yield return null;
                }

                if (status != SceneEventProgressStatus.Started)
                {
                    Debug.LogWarning("[Gabagool] NGO additive load of " + DistrictSceneName + " returned " + status + ". Falling back to local load.");
                    yield return LoadDistrictLocally();
                }
            }
            else if (ngo && nm.IsClient)
            {
                float waitDeadline = Time.realtimeSinceStartup + 30f;
                while (Time.realtimeSinceStartup < waitDeadline && !IsCitySceneLoaded())
                    yield return null;

                if (!IsCitySceneLoaded())
                {
                    Debug.LogWarning("[Gabagool] Client did not receive " + DistrictSceneName + " from NGO. Loading locally.");
                    yield return LoadDistrictLocally();
                }
            }
            else
            {
                yield return LoadDistrictLocally();
            }

            float loadedDeadline = Time.realtimeSinceStartup + 20f;
            while (Time.realtimeSinceStartup < loadedDeadline && !IsCitySceneLoaded())
                yield return null;
        }

        private static IEnumerator LoadDistrictLocally()
        {
            if (IsCitySceneLoaded())
                yield break;

            AsyncOperation op = SceneManager.LoadSceneAsync(DistrictSceneName, LoadSceneMode.Additive);
            if (op != null)
                yield return op;
        }

        public static bool IsSpawnGroundReady()
        {
            List<Transform> slots = FindPlazaSlots();
            if (slots.Count == 0)
                return false;

            Transform probe = slots[0];
            if (!HasGround(probe.position))
                return false;

            string cellName = CellSceneNameAt(probe.position);
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null && streamer.IsCellLoaded(cellName))
                return true;
            return IsSceneLoaded(cellName);
        }

        private static bool IsNearPlaza(Vector3 position)
        {
            List<Transform> slots = FindPlazaSlots();
            for (int i = 0; i < slots.Count; i++)
            {
                Vector3 delta = slots[i].position - position;
                delta.y = 0f;
                if (delta.sqrMagnitude <= 24f * 24f)
                    return true;
            }

            return false;
        }

        public static bool HasGround(Vector3 position)
        {
            return Physics.Raycast(position + Vector3.up * 1.5f, Vector3.down, 6f);
        }

        public static string CellSceneNameAt(Vector3 world)
        {
            int x = Mathf.FloorToInt(world.x / CellSizeMeters);
            int z = Mathf.FloorToInt(world.z / CellSizeMeters);
            return "Vegas_R00_Cell_" + x + "_" + z;
        }

        public static List<Transform> FindPlazaSlots()
        {
            var slots = new List<Transform>();
            SpawnPoint[] points = FindObjectsByType<SpawnPoint>(FindObjectsSortMode.None);
            for (int i = 0; i < points.Length; i++)
            {
                SpawnPoint point = points[i];
                if (point == null)
                    continue;
                if (!point.name.StartsWith("SpawnSlot_"))
                    continue;
                if (point.gameObject.scene.name != DistrictSceneName)
                    continue;
                slots.Add(point.transform);
            }

            if (slots.Count == 0)
            {
                Transform[] transforms = FindObjectsByType<Transform>(FindObjectsSortMode.None);
                for (int i = 0; i < transforms.Length; i++)
                {
                    Transform t = transforms[i];
                    if (t != null && t.name.StartsWith("SpawnSlot_") && t.gameObject.scene.name == DistrictSceneName)
                        slots.Add(t);
                }
            }

            slots.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            return slots;
        }

        private void HoldSpawnedPlayers()
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null)
                    continue;
                CharacterController cc = player.GetComponent<CharacterController>();
                if (cc != null && cc.enabled)
                    cc.enabled = false;
                _heldPlayers.Add(player.transform);
            }
        }

        private void HoldPlayersWithoutGround()
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null)
                    continue;

                CharacterController cc = player.GetComponent<CharacterController>();
                if (cc == null)
                    continue;

                if (!IsNearPlaza(player.transform.position))
                {
                    if (!cc.enabled && _heldPlayers.Contains(player.transform))
                        cc.enabled = true;
                    _heldPlayers.Remove(player.transform);
                    continue;
                }

                bool grounded = HasGround(player.transform.position);
                string cellName = CellSceneNameAt(player.transform.position);
                bool cellReady = IsSceneLoaded(cellName);
                CityCellStreamer streamer = CityCellStreamer.Instance;
                if (streamer != null && streamer.IsCellLoaded(cellName))
                    cellReady = true;

                if (grounded && cellReady)
                {
                    if (!cc.enabled)
                        cc.enabled = true;
                    _heldPlayers.Remove(player.transform);
                    continue;
                }

                if (cc.enabled)
                    cc.enabled = false;
                _heldPlayers.Add(player.transform);
            }
        }

        private void ReleaseHeldPlayers()
        {
            foreach (Transform held in _heldPlayers)
            {
                if (held == null)
                    continue;
                CharacterController cc = held.GetComponent<CharacterController>();
                if (cc != null)
                    cc.enabled = true;
            }

            _heldPlayers.Clear();
        }

        public static void RegisterPlayerAnchors()
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer == null)
                return;

            NetworkManager nm = NetworkManager.Singleton;
            bool hostOrStandalone = nm == null || !nm.IsListening || nm.IsServer;

            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                PlayerController player = players[i];
                if (player == null)
                    continue;
                if (!hostOrStandalone && !player.IsOwner)
                    continue;
                streamer.RegisterAnchor(player.transform);
            }
        }

        public static void UnregisterPlayerAnchor(Transform player)
        {
            CityCellStreamer streamer = CityCellStreamer.Instance;
            if (streamer != null)
                streamer.UnregisterAnchor(player);
        }

        // City mode keeps the Block01 businesses, furnished interiors, slots,
        // Timmy's billboard and flyers, and pedestrians. The business group is
        // moved into the large clear hall east of Downtown Plaza. Only the
        // Block01 ground, street, and scale marker are hidden.
        private static readonly Vector3 CityBusinessOffset = new Vector3(55f, 0f, 2f);
        private const float CitySidewalkLength = 54f;
        private const string HallBuildingName = "Bld_relation_18772105";

        private static bool _businessesPlaced;
        private static readonly List<Transform> _movedTransforms = new List<Transform>();
        private static readonly List<Vector3> _movedPositions = new List<Vector3>();
        private static readonly List<Vector3> _movedScales = new List<Vector3>();
        private static readonly List<Renderer> _hiddenHallRoofRenderers = new List<Renderer>();
        private static readonly List<Collider> _hiddenHallRoofColliders = new List<Collider>();

        private static void PlaceBusinessesInCity()
        {
            Scene play = SceneManager.GetSceneByName(GameFlow.PlaySceneName);
            if (!play.IsValid() || !play.isLoaded)
                return;

            if (!_businessesPlaced)
            {
                _movedTransforms.Clear();
                _movedPositions.Clear();
                _movedScales.Clear();

                GameObject[] roots = play.GetRootGameObjects();
                for (int i = 0; i < roots.Length; i++)
                {
                    GameObject root = roots[i];
                    if (root == null)
                        continue;

                    if (root.name == "Block01_Environment")
                    {
                        Transform env = root.transform;
                        for (int c = 0; c < env.childCount; c++)
                        {
                            Transform child = env.GetChild(c);
                            if (child.name == "Ground" || child.name == "Street" || child.name.StartsWith("ScaleCheck"))
                            {
                                child.gameObject.SetActive(false);
                            }
                            else if (child.name == "Buildings" || child.name.StartsWith("Sidewalk_"))
                            {
                                child.gameObject.SetActive(true);
                                RememberAndMove(child, child.name.StartsWith("Sidewalk_"));
                            }
                            else if (child.name == "Lighting")
                            {
                                for (int l = 0; l < child.childCount; l++)
                                {
                                    Transform light = child.GetChild(l);
                                    if (light.name.StartsWith("Building_") && light.name.EndsWith("_InteriorLight"))
                                        RememberAndMove(light, false);
                                }
                            }
                        }
                    }
                    else if (root.name == "TimmyBillboard" ||
                             root.name == "PedestrianSystems" ||
                             root.name == "GabagoolInteriors" ||
                             root.name == "TimmySidewalkFlyers" ||
                             root.name == "TimeOfDayNeonSigns" ||
                             root.name == "TimeOfDayStreetLights" ||
                             root.name.StartsWith("Business_") ||
                             root.name.StartsWith("SlotMachine_"))
                    {
                        root.SetActive(true);
                        if (root.name.StartsWith("Business_"))
                            ShowRenderersAndColliders(root);
                        if (root.name != "PedestrianSystems")
                            RememberAndMove(root.transform, false);
                    }
                }

                _businessesPlaced = true;
            }

            HideHallRoof();
            RebakeNavMesh();
            Debug.Log("[Gabagool] City mode: businesses, interiors, slots, billboard, and pedestrians placed at offset " + CityBusinessOffset + ".");
        }

        private static void RememberAndMove(Transform t, bool shortenSidewalk)
        {
            _movedTransforms.Add(t);
            _movedPositions.Add(t.position);
            _movedScales.Add(t.localScale);
            t.position = t.position + CityBusinessOffset;
            if (shortenSidewalk)
            {
                Vector3 scale = t.localScale;
                if (scale.x > CitySidewalkLength)
                    scale.x = CitySidewalkLength;
                t.localScale = scale;
            }
        }

        private static void HideHallRoof()
        {
            Transform[] all = FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < all.Length; i++)
            {
                Transform t = all[i];
                if (t == null || t.name != "Roof")
                    continue;
                if (!t.gameObject.scene.name.StartsWith("Vegas_"))
                    continue;
                Transform building = t.parent != null ? t.parent.parent : null;
                if (building == null || building.name != HallBuildingName)
                    continue;

                Renderer[] renderers = t.GetComponentsInChildren<Renderer>(true);
                for (int r = 0; r < renderers.Length; r++)
                {
                    if (renderers[r] != null && renderers[r].enabled)
                    {
                        renderers[r].enabled = false;
                        _hiddenHallRoofRenderers.Add(renderers[r]);
                    }
                }

                Collider[] colliders = t.GetComponentsInChildren<Collider>(true);
                for (int c = 0; c < colliders.Length; c++)
                {
                    if (colliders[c] != null && colliders[c].enabled)
                    {
                        colliders[c].enabled = false;
                        _hiddenHallRoofColliders.Add(colliders[c]);
                    }
                }
            }
        }

        private static void RebakeNavMesh()
        {
            Gabagool.NPC.Block01NavMeshBaker[] bakers = FindObjectsByType<Gabagool.NPC.Block01NavMeshBaker>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < bakers.Length; i++)
            {
                if (bakers[i] != null && bakers[i].isActiveAndEnabled)
                    bakers[i].Bake();
            }
        }


        private static void MaintainCityBusinesses()
        {
            MoveLateDressing("TimeOfDayNeonSigns");
            MoveLateDressing("TimeOfDayStreetLights");
            HideStreetLightsOutsideSidewalk();
            HideHallRoof();
        }

        private static void MoveLateDressing(string rootName)
        {
            for (int i = 0; i < _movedTransforms.Count; i++)
            {
                if (_movedTransforms[i] != null && _movedTransforms[i].name == rootName)
                    return;
            }

            GameObject found = GameObject.Find(rootName);
            if (found == null)
                return;
            RememberAndMove(found.transform, false);
        }

        private static void HideStreetLightsOutsideSidewalk()
        {
            GameObject root = GameObject.Find("TimeOfDayStreetLights");
            if (root == null)
                return;

            float minX = 55f - CitySidewalkLength * 0.5f - 1f;
            float maxX = 55f + CitySidewalkLength * 0.5f + 1f;
            for (int i = 0; i < root.transform.childCount; i++)
            {
                Transform lamp = root.transform.GetChild(i);
                if (lamp == null)
                    continue;
                float x = lamp.position.x;
                if (x < minX || x > maxX)
                    lamp.gameObject.SetActive(false);
            }
        }

        private static void RestoreStreetLights()
        {
            GameObject root = GameObject.Find("TimeOfDayStreetLights");
            if (root == null)
                return;
            for (int i = 0; i < root.transform.childCount; i++)
            {
                Transform lamp = root.transform.GetChild(i);
                if (lamp != null)
                    lamp.gameObject.SetActive(true);
            }
        }

        private static void HideGreybox()
        {
            PlaceBusinessesInCity();
        }

        private static void RestoreGreybox()
        {
            for (int i = 0; i < _movedTransforms.Count; i++)
            {
                Transform t = _movedTransforms[i];
                if (t == null)
                    continue;
                t.position = _movedPositions[i];
                t.localScale = _movedScales[i];
            }

            _movedTransforms.Clear();
            _movedPositions.Clear();
            _movedScales.Clear();
            _businessesPlaced = false;
            RestoreStreetLights();

            for (int i = 0; i < _hiddenHallRoofRenderers.Count; i++)
            {
                if (_hiddenHallRoofRenderers[i] != null)
                    _hiddenHallRoofRenderers[i].enabled = true;
            }

            for (int i = 0; i < _hiddenHallRoofColliders.Count; i++)
            {
                if (_hiddenHallRoofColliders[i] != null)
                    _hiddenHallRoofColliders[i].enabled = true;
            }

            _hiddenHallRoofRenderers.Clear();
            _hiddenHallRoofColliders.Clear();

            Scene play = SceneManager.GetSceneByName(GameFlow.PlaySceneName);
            if (!play.IsValid() || !play.isLoaded)
                return;

            GameObject[] roots = play.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                GameObject root = roots[i];
                if (root == null || root.name != "Block01_Environment")
                    continue;
                Transform env = root.transform;
                for (int c = 0; c < env.childCount; c++)
                    env.GetChild(c).gameObject.SetActive(true);
            }
        }

        private static void HideRenderersAndColliders(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                    renderers[i].enabled = false;
            }

            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                if (colliders[i] != null)
                    colliders[i].enabled = false;
            }
        }

        private static void ShowRenderersAndColliders(GameObject root)
        {
            Renderer[] renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                    renderers[i].enabled = true;
            }

            Collider[] colliders = root.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                if (colliders[i] != null)
                    colliders[i].enabled = true;
            }
        }

        private static bool HasBlock01Override()
        {
            string[] args = System.Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], "-block01", System.StringComparison.OrdinalIgnoreCase))
                    return true;
            }

            return false;
        }

        private static bool IsPlaySceneLoaded()
        {
            Scene play = SceneManager.GetSceneByName(GameFlow.PlaySceneName);
            return play.IsValid() && play.isLoaded;
        }

        private static bool IsSceneLoaded(string sceneName)
        {
            Scene scene = SceneManager.GetSceneByName(sceneName);
            return scene.IsValid() && scene.isLoaded;
        }
    }
}
