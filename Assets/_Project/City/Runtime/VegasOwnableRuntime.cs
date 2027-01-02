using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Economy;

/// <summary>
/// Builds BusinessProperty records from the Vegas ownable registry.
/// Lives outside Assets/_Project/Scripts/. Does not change purchase rules.
/// </summary>
public class VegasOwnableRuntime : MonoBehaviour
{
    const string RegistryRelative = "Assets/_Project/City/Data/vegas/vegas_ownable_registry.json";

    static VegasOwnableRuntime _instance;
    readonly List<NetworkObject> _spawned = new List<NetworkObject>();
    bool _built;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Boot()
    {
        if (_instance != null)
            return;
        var go = new GameObject("VegasOwnableRuntime");
        DontDestroyOnLoad(go);
        _instance = go.AddComponent<VegasOwnableRuntime>();
    }

    void Start()
    {
        StartCoroutine(BuildWhenReady());
    }

    IEnumerator BuildWhenReady()
    {
        if (_built)
            yield break;

        string path = Path.Combine(Directory.GetParent(Application.dataPath)!.FullName, RegistryRelative);
        if (!File.Exists(path))
        {
            string streaming = Path.Combine(Application.streamingAssetsPath, "GabagoolCity/vegas_ownable_registry.json");
            if (File.Exists(streaming))
                path = streaming;
        }

        if (!File.Exists(path))
            yield break;

        Registry registry = JsonUtility.FromJson<Registry>(File.ReadAllText(path));
        if (registry == null || registry.records == null)
            yield break;

        _built = true;
        int built = 0;
        for (int i = 0; i < registry.records.Length; i++)
        {
            CreateRecord(registry.records[i]);
            built++;
            if (built % 64 == 0)
                yield return null;
        }

        Debug.Log("[VegasOwnable] Created " + built + " BusinessProperty records.");
        StartCoroutine(SpawnWhenServerReady());
    }

    void CreateRecord(Record record)
    {
        if (record == null || string.IsNullOrEmpty(record.stableId))
            return;
        if (GameObject.Find(record.stableId) != null)
            return;

        var go = new GameObject(record.stableId);
        DontDestroyOnLoad(go);
        go.transform.position = new Vector3(record.x, record.y, record.z);
        go.transform.rotation = Quaternion.Euler(0f, record.yawDeg, 0f);
        go.AddComponent<NetworkObject>();

        var prop = go.AddComponent<BusinessProperty>();
        prop.businessIndex = record.businessIndex;
        prop.businessName = record.businessName;
        prop.purchasePrice = record.purchasePrice;
        prop.incomePerTick = record.incomePerTick;

        var beacon = GameObject.CreatePrimitive(PrimitiveType.Cube);
        beacon.name = "OwnerBeacon";
        var col = beacon.GetComponent<Collider>();
        if (col != null)
            Destroy(col);
        beacon.transform.SetParent(go.transform, false);
        beacon.transform.localPosition = new Vector3(0f, 0.65f, 0f);
        beacon.transform.localScale = new Vector3(0.35f, 0.35f, 0.35f);
        prop.ownerBeaconRenderer = beacon.GetComponent<Renderer>();
    }

    IEnumerator SpawnWhenServerReady()
    {
        float until = Time.realtimeSinceStartup + 30f;
        while (Time.realtimeSinceStartup < until)
        {
            NetworkManager nm = NetworkManager.Singleton;
            if (nm != null && nm.IsServer && nm.IsListening)
            {
                SpawnAll();
                yield break;
            }
            yield return null;
        }
    }

    void SpawnAll()
    {
        var objects = FindObjectsByType<NetworkObject>(FindObjectsSortMode.None);
        int spawned = 0;
        for (int i = 0; i < objects.Length; i++)
        {
            NetworkObject net = objects[i];
            if (net == null || net.IsSpawned)
                continue;
            if (net.GetComponent<BusinessProperty>() == null)
                continue;
            if (!net.gameObject.name.StartsWith("vegas.", StringComparison.Ordinal))
                continue;
            try
            {
                net.Spawn(true);
                _spawned.Add(net);
                spawned++;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[VegasOwnable] Spawn deferred for " + net.gameObject.name + ": " + ex.Message);
            }
        }
        Debug.Log("[VegasOwnable] Spawned " + spawned + " ownable NetworkObjects.");
    }

    [Serializable]
    class Registry
    {
        public Record[] records;
    }

    [Serializable]
    class Record
    {
        public string stableId;
        public int businessIndex;
        public string businessName;
        public int purchasePrice;
        public int incomePerTick;
        public float x;
        public float y;
        public float z;
        public float yawDeg;
    }
}
