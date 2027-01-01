using Unity.Netcode;
using Unity.Netcode.Transports.UTP;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Gabagool.Core;
using Gabagool.Networking;
using Gabagool.UI;

namespace Gabagool.Editor
{
    public static partial class GabagoolSceneBuilder
    {
        private const string MainMenuScenePath = "Assets/_Project/Scenes/MainMenu.unity";

        [MenuItem("Gabagool/Build Main Menu Scene")]
        public static void BuildMainMenuMenu()
        {
            BuildMainMenu();
        }

        public static void BuildMainMenuBatch()
        {
            BuildMainMenu();
            Debug.Log("[Gabagool] BuildMainMenuBatch completed successfully.");
        }

        public static void BuildMainMenu()
        {
            EnsureFolder("Assets/_Project");
            EnsureFolder(PrefabsFolder);
            EnsureFolder(MaterialsFolder);
            EnsureFolder(ScenesFolder);

            GameObject playerPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PlayerPrefabPath);
            if (playerPrefab == null)
            {
                Debug.Log("[Gabagool] Player prefab missing; building the core sandbox first.");
                BuildCoreSandbox();
                playerPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(PlayerPrefabPath);
            }

            if (playerPrefab == null)
                throw new System.Exception("Player prefab was not created at " + PlayerPrefabPath);

            RegisterPlayerPrefabInDefaultList(playerPrefab);

            Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            var camObj = new GameObject("Main Camera");
            camObj.tag = "MainCamera";
            var cam = camObj.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.04f, 0.03f, 0.05f);
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 80f;
            camObj.AddComponent<AudioListener>();
            camObj.transform.position = new Vector3(0f, 1.6f, -8f);
            camObj.transform.rotation = Quaternion.Euler(8f, 0f, 0f);

            var lightObj = new GameObject("Directional Light");
            var light = lightObj.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 0.55f;
            light.color = new Color(1.0f, 0.86f, 0.55f);
            lightObj.transform.rotation = Quaternion.Euler(35f, -25f, 0f);

            Material floorMat = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_MenuFloor.mat", new Color(0.07f, 0.05f, 0.06f));
            Material goldMat = CreateOrUpdateUrpMaterial($"{MaterialsFolder}/M_MenuGold.mat", new Color(0.82f, 0.64f, 0.22f));
            CreateMenuBox("MenuFloor", new Vector3(0f, -0.5f, 0f), new Vector3(40f, 1f, 40f), floorMat);
            CreateMenuBox("MenuGoldBar", new Vector3(0f, 0.05f, 4f), new Vector3(12f, 0.08f, 0.18f), goldMat);

            var netObj = new GameObject("NetworkManager");
            var nm = netObj.AddComponent<NetworkManager>();
            var utp = netObj.AddComponent<UnityTransport>();
            utp.SetConnectionData(GameConfig.DefaultAddress, GameConfig.DefaultPort, "0.0.0.0");

            nm.NetworkConfig = new NetworkConfig
            {
                NetworkTransport = utp,
                PlayerPrefab = playerPrefab,
                ConnectionApproval = true,
                EnableSceneManagement = true
            };
            nm.NetworkConfig.Prefabs.Add(new NetworkPrefab { Prefab = playerPrefab });

            netObj.AddComponent<SteamBootstrap>();
            netObj.AddComponent<SteamNetworkingSocketsTransport>();
            netObj.AddComponent<GabagoolNetworkController>();
            netObj.AddComponent<LobbyOverlayUI>();

            var menuRoot = new GameObject("MainMenu");
            menuRoot.AddComponent<MainMenuController>();

            var eventSystem = new GameObject("EventSystem");
            eventSystem.AddComponent<EventSystem>();
            eventSystem.AddComponent<InputSystemUIInputModule>();

            // Keep built-in uGUI shader/font referenced so player builds do not strip them.
            CreateUiRetentionCanvas();

            EditorSceneManager.SaveScene(scene, MainMenuScenePath);
            SetGameBuildSettings();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[Gabagool] Built main menu scene at " + MainMenuScenePath);
        }

        private static void CreateMenuBox(string name, Vector3 position, Vector3 scale, Material mat)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.position = position;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = mat;
        }

        private static void CreateUiRetentionCanvas()
        {
            var canvasObj = new GameObject("UiBuildRetention");
            var canvas = canvasObj.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvasObj.AddComponent<CanvasScaler>();
            canvasObj.AddComponent<GraphicRaycaster>();
            canvasObj.SetActive(false);

            var imageObj = new GameObject("RetainImage", typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
            imageObj.transform.SetParent(canvasObj.transform, false);
            imageObj.GetComponent<Image>().color = Color.white;

            var textObj = new GameObject("RetainText", typeof(RectTransform), typeof(CanvasRenderer), typeof(Text));
            textObj.transform.SetParent(canvasObj.transform, false);
            var text = textObj.GetComponent<Text>();
            text.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (text.font == null)
                text.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            text.text = "Gabagool";
            text.color = Color.white;
        }

        internal static void EnsureMainMenuFirstInBuildSettings()
        {
            SetGameBuildSettings();
        }
    }
}
