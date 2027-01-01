using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Core
{
    public static class GameFlow
    {
        public const string MainMenuSceneName = "MainMenu";
        public const string PlaySceneName = "Block01_Play";
        public const string SandboxSceneName = "Sandbox_Core";
        public const string CityDistrictSceneName = "Vegas_R00_District";

        public static bool ProductFlowActive { get; private set; }

        public static void MarkProductFlow()
        {
            ProductFlowActive = true;
        }

        public static bool IsMainMenuScene(Scene scene)
        {
            return scene.IsValid() && scene.name == MainMenuSceneName;
        }

        public static bool IsPlayScene(Scene scene)
        {
            return scene.IsValid() && (scene.name == PlaySceneName || scene.name == SandboxSceneName);
        }

        public static bool CanLoadPlayScene()
        {
            return Application.CanStreamedLevelBeLoaded(PlaySceneName);
        }

        public static void LoadPlaySceneFromMenu()
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && nm.IsListening && nm.IsServer && nm.NetworkConfig.EnableSceneManagement && nm.SceneManager != null)
            {
                SceneEventProgressStatus status = nm.SceneManager.LoadScene(PlaySceneName, LoadSceneMode.Single);
                if (status != SceneEventProgressStatus.Started)
                {
                    Debug.LogError("[Gabagool] NGO LoadScene failed: " + status + ". Falling back to local load.");
                    SceneManager.LoadScene(PlaySceneName, LoadSceneMode.Single);
                }
                return;
            }

            SceneManager.LoadScene(PlaySceneName, LoadSceneMode.Single);
        }

        public static void ReturnToMainMenu()
        {
            Cursor.lockState = CursorLockMode.None;
            Cursor.visible = true;

            if (!Application.CanStreamedLevelBeLoaded(MainMenuSceneName))
            {
                Debug.LogWarning("[Gabagool] MainMenu scene is not in Build Settings. Stay in the current scene.");
                return;
            }

            SceneManager.LoadScene(MainMenuSceneName, LoadSceneMode.Single);
        }
    }
}
