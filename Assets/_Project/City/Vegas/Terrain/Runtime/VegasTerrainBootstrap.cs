using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City.Vegas.Terrain
{
    /// <summary>
    /// Loads the valley terrain scene up front and applies the desert HDRI sky
    /// plus linear haze. Does not edit City_Bootstrap or gameplay scripts.
    /// </summary>
    public static class VegasTerrainBootstrap
    {
        public const string SceneName = "Vegas_Terrain";
        static bool _started;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Install()
        {
            if (_started)
                return;
            _started = true;
            ApplyAtmosphere(night: false);
            if (!IsSceneLoaded(SceneName))
            {
                try
                {
                    SceneManager.LoadSceneAsync(SceneName, LoadSceneMode.Additive);
                }
                catch (System.Exception)
                {
                    // Scene may be absent from Build Settings until the coordinator adds it.
                }
            }
        }

        public static void ApplyAtmosphere(bool night)
        {
            Material sky = Resources.Load<Material>(night ? "VegasTerrain/M_Vegas_SkyNight" : "VegasTerrain/M_Vegas_SkyDay");
            if (sky != null)
            {
                RenderSettings.skybox = sky;
                RenderSettings.defaultReflectionMode = UnityEngine.Rendering.DefaultReflectionMode.Skybox;
            }

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = night
                ? new Color(0.08f, 0.09f, 0.14f)
                : new Color(0.78f, 0.70f, 0.58f);
            RenderSettings.fogStartDistance = night ? 900f : 1800f;
            RenderSettings.fogEndDistance = night ? 16000f : 28000f;
            DynamicGI.UpdateEnvironment();
        }

        static bool IsSceneLoaded(string name)
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                if (SceneManager.GetSceneAt(i).name == name)
                    return true;
            }
            return false;
        }
    }
}
