using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Loads Ring 0 at city start and keeps held Fremont cells unloaded.
/// Lives outside Assets/_Project/Scripts/ so gameplay ownership stays unchanged.
/// </summary>
public class CityStartLoader : MonoBehaviour
{
    static bool _hooked;
    static CityStartLoader _instance;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Boot()
    {
        if (!_hooked)
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            _hooked = true;
        }

        EnsureLoader();
        if (_instance != null)
        {
            _instance.HandleScene(SceneManager.GetActiveScene());
        }
    }

    static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
    {
        EnsureLoader();
        if (_instance != null)
        {
            _instance.HandleScene(scene);
        }
    }

    static void EnsureLoader()
    {
        if (_instance != null)
        {
            return;
        }

        var go = new GameObject("CityStartLoader");
        DontDestroyOnLoad(go);
        _instance = go.AddComponent<CityStartLoader>();
    }

    void HandleScene(Scene scene)
    {
        if (!scene.IsValid())
        {
            return;
        }

        CityLoadConfig config = CityLoadConfig.Load();
        if (scene.name == config.bootstrapScene || scene.name == "City_Bootstrap")
        {
            StopAllCoroutines();
            StartCoroutine(LoadStartDistrict(config));
        }
        else if (scene.name == "Block01_Play" && config.attachCityToPlayScene)
        {
            StopAllCoroutines();
            StartCoroutine(LoadStartDistrict(config));
        }

        UnloadExcludedDistricts(config);
    }

    IEnumerator LoadStartDistrict(CityLoadConfig config)
    {
        if (!config.loadRing0AtStart || config.loadFremontAtStart)
        {
            if (config.loadFremontAtStart)
            {
                Debug.LogWarning("[CityStartLoader] Fremont start-load is disabled. Ring 0 is the 1:1 downtown.");
            }
        }

        if (!config.loadRing0AtStart)
        {
            yield break;
        }

        yield return LoadIfNeeded("Vegas_R00_District");
        // CityCellStreamer owns nearby cell loads. Do not pull every Ring 0 cell,
        // and never enable held Fremont cells on the same downtown ground.
        Gabagool.City.CityCellStreamer streamer = Gabagool.City.CityCellStreamer.Instance;
        if (streamer != null)
        {
            streamer.includeFremont = false;
            streamer.includeVegas = true;
        }
        else
        {
            foreach (string cell in config.ring0Cells ?? new string[0])
            {
                yield return LoadIfNeeded(cell);
            }
        }

        PlaceBootstrapCamera();
        Debug.Log("[CityStartLoader] Loaded Ring 0 only. Held Fremont cells stayed unloaded.");
    }

    static IEnumerator LoadIfNeeded(string sceneName)
    {
        if (IsLoaded(sceneName))
        {
            yield break;
        }

        if (!Application.CanStreamedLevelBeLoaded(sceneName))
        {
            Debug.LogWarning("[CityStartLoader] Scene is not in Build Settings: " + sceneName);
            yield break;
        }

        AsyncOperation op = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Additive);
        if (op != null)
        {
            yield return op;
        }
    }

    static void UnloadExcludedDistricts(CityLoadConfig config)
    {
        if (config.loadFremontAtStart)
        {
            return;
        }

        for (int i = 0; i < SceneManager.sceneCount; i++)
        {
            Scene scene = SceneManager.GetSceneAt(i);
            if (!scene.IsValid() || !scene.isLoaded)
            {
                continue;
            }

            if (scene.name == "Fremont_District" || scene.name.StartsWith("Fremont_Cell_"))
            {
                SceneManager.UnloadSceneAsync(scene);
                Debug.Log("[CityStartLoader] Unloaded overlapping held district scene " + scene.name);
            }

            bool cityVisible = false;
            for (int j = 0; j < SceneManager.sceneCount; j++)
            {
                Scene other = SceneManager.GetSceneAt(j);
                if (other.IsValid() && other.isLoaded && (other.name == "City_Bootstrap" || other.name.StartsWith("Vegas_R")))
                {
                    cityVisible = true;
                    break;
                }
            }

            if (cityVisible && scene.name == "Block01_Play")
            {
                SceneManager.UnloadSceneAsync(scene);
                Debug.Log("[CityStartLoader] Unloaded Block01_Play so it cannot sit on top of the 1:1 city.");
            }
        }
    }

    static bool IsLoaded(string sceneName)
    {
        for (int i = 0; i < SceneManager.sceneCount; i++)
        {
            Scene scene = SceneManager.GetSceneAt(i);
            if (scene.IsValid() && scene.isLoaded && scene.name == sceneName)
            {
                return true;
            }
        }

        return false;
    }

    static void PlaceBootstrapCamera()
    {
        Camera cam = Camera.main;
        if (cam == null)
        {
            return;
        }

        Transform plaza = FindNamed("SpawnPlaza");
        if (plaza == null)
        {
            return;
        }

        Vector3 look = plaza.position;
        cam.transform.position = look + new Vector3(0f, 2.2f, -10f);
        cam.transform.LookAt(look + Vector3.up * 1.2f);
    }

    static Transform FindNamed(string name)
    {
        foreach (Transform t in FindObjectsByType<Transform>(FindObjectsSortMode.None))
        {
            if (t.name == name)
            {
                return t;
            }
        }

        return null;
    }

}

[System.Serializable]
public class CityLoadConfig
{
    public string startDistrict = "ring00";
    public bool loadRing0AtStart = true;
    public bool loadFremontAtStart = false;
    public string bootstrapScene = "City_Bootstrap";
    public bool attachCityToPlayScene = false;
    public string defaultSpawn = "downtown_plaza";
    public string[] ring0Cells = new string[0];

    public static CityLoadConfig Load()
    {
        string full = Path.Combine(Directory.GetParent(Application.dataPath)!.FullName, "Assets/_Project/City/Data/city_load_config.json");
        if (File.Exists(full))
        {
            CityLoadConfig parsed = JsonUtility.FromJson<CityLoadConfig>(File.ReadAllText(full));
            if (parsed != null)
            {
                return parsed;
            }
        }

        return new CityLoadConfig();
    }
}
