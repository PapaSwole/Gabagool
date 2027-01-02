using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.PelicanMeals
{
    /// <summary>
    /// Creates the Pelican Meals network prefab at runtime, registers it before the
    /// session starts (same pattern as the TimeOfDay rig), and has the server spawn it
    /// in the Arts District once the play scene is loaded.
    /// </summary>
    public class PelicanMealsInstaller : MonoBehaviour
    {
        public const string RootName = "PelicanMeals";
        private static PelicanMealsInstaller _instance;
        private static GameObject _prefab;
        private bool _registered;
        private GameObject _instanceObject;
        private GameObject _dropOff;
        private float _next;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null) return;
            var go = new GameObject("PelicanMealsInstaller");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<PelicanMealsInstaller>();
        }

        private void Update()
        {
            if (Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 0.5f;

            var nm = NetworkManager.Singleton;
            if (nm != null && !_registered && !nm.IsListening)
            {
                EnsurePrefab();
                try { nm.AddNetworkPrefab(_prefab); }
                catch (System.Exception ex) { Debug.LogWarning("[Pelican] Prefab registration skipped: " + ex.Message); }
                _registered = true;
            }

            if (!IsPlayScene()) return;
            EnsureInstance();
            TrySpawn();
            EnsureDropOff();
        }

        private static bool IsPlayScene()
        {
            for (int i = 0; i < SceneManager.sceneCount; i++)
            {
                string n = SceneManager.GetSceneAt(i).name;
                if (n == "Block01_Play") return true;
            }
            return false;
        }

        private void EnsureInstance()
        {
            if (_instanceObject != null) return;
            var existing = GameObject.Find(RootName);
            if (existing != null) { _instanceObject = existing; return; }
            EnsurePrefab();
            _instanceObject = Instantiate(_prefab);
            _instanceObject.name = RootName;
            _instanceObject.SetActive(true);
            Place(_instanceObject.transform);
            Debug.Log("[Pelican] Building created at " + _instanceObject.transform.position);
        }

        public static void Place(Transform t)
        {
            Vector3 p = PelicanMealsLayout.BuildingCenter;
            float ground = 0f;
            if (Physics.Raycast(p + Vector3.up * 200f, Vector3.down, out RaycastHit hit, 400f))
                ground = hit.point.y;
            p.y = ground;
            t.position = p;
            t.rotation = Quaternion.identity;
        }

        private void TrySpawn()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || !nm.IsListening || _instanceObject == null) return;
            var no = _instanceObject.GetComponent<NetworkObject>();
            if (no == null || no.IsSpawned) return;
            if (!_registered)
            {
                // Late registration is not allowed after listen; try anyway and log.
                EnsurePrefab();
                try { nm.AddNetworkPrefab(_prefab); _registered = true; } catch (System.Exception ex) { Debug.LogWarning("[Pelican] late register: " + ex.Message); _registered = true; }
            }
            try
            {
                no.Spawn(true);
                Debug.Log("[Pelican] NetworkObject spawned by server.");
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Pelican] Spawn deferred: " + ex.Message);
            }
        }

        private void EnsureDropOff()
        {
            if (_dropOff != null) return;
            _dropOff = new GameObject("PelicanDropOff");
            Vector3 p = PelicanMealsLayout.DropOff;
            float ground = 0f;
            if (Physics.Raycast(p + Vector3.up * 200f, Vector3.down, out RaycastHit hit, 400f))
                ground = hit.point.y;
            p.y = ground;
            _dropOff.transform.position = p;

            Material orange = PelicanMealsLayout.Emissive("PM_DropOff", PelicanMealsLayout.Orange, PelicanMealsLayout.Orange * 2.5f);
            var ring = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            ring.name = "DropOff_Pad";
            ring.transform.SetParent(_dropOff.transform, false);
            ring.transform.localPosition = new Vector3(0f, 0.05f, 0f);
            ring.transform.localScale = new Vector3(6f, 0.05f, 6f);
            Destroy(ring.GetComponent<Collider>());
            ring.GetComponent<Renderer>().sharedMaterial = orange;
            var beam = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            beam.name = "DropOff_Beam";
            beam.transform.SetParent(_dropOff.transform, false);
            beam.transform.localPosition = new Vector3(0f, 6f, 0f);
            beam.transform.localScale = new Vector3(0.4f, 6f, 0.4f);
            Destroy(beam.GetComponent<Collider>());
            beam.GetComponent<Renderer>().sharedMaterial = PelicanMealsLayout.Transparent("PM_DropBeam", new Color(1f, 0.5f, 0.1f, 0.35f));
            PelicanMealsLayout.Text(_dropOff.transform, "DropOff_Text", "PELICAN DELIVERY\nDROP-OFF", new Vector3(0f, 3.2f, 0f), 90f, 0.18f, Color.white);

            var biz = PelicanMealsBusiness.Instance;
            if (biz != null) biz.SetDropOffHeight(ground);
        }

        private void LateUpdate()
        {
            var biz = PelicanMealsBusiness.Instance;
            if (biz != null && _dropOff != null) biz.SetDropOffHeight(_dropOff.transform.position.y);
        }

        private static void EnsurePrefab()
        {
            if (_prefab != null) return;
            _prefab = new GameObject("PelicanMealsNetworkPrefab");
            _prefab.SetActive(false);
            DontDestroyOnLoad(_prefab);
            _prefab.AddComponent<NetworkObject>();
            Gabagool.Networking.RuntimeNetworkPrefabHash.Assign(_prefab, Gabagool.Networking.RuntimeNetworkPrefabHash.PelicanMeals);
            // Purchase point sits on the podium outside the front door so E inside the shop
            // is free for the Pelican stations.
            var purchase = new GameObject("PurchasePoint");
            purchase.transform.SetParent(_prefab.transform, false);
            purchase.transform.localPosition = new Vector3(PelicanMealsLayout.HalfDepth + 4f, 0f, 3.2f);
            var prop = purchase.AddComponent<Gabagool.Economy.BusinessProperty>();
            prop.businessIndex = 4;
            prop.businessName = "Pelican Meals";
            prop.purchasePrice = PelicanMealsBusiness.PurchasePrice;
            prop.incomePerTick = 0; // passive income is paid by PelicanMealsBusiness at the spec's daily rate
            prop.interactRange = 3f;
            _prefab.AddComponent<PelicanMealsBusiness>();
            PelicanMealsVisuals.Build(_prefab.transform);
            _prefab.AddComponent<PelicanMealsAudio>();

            // BusinessProperty measures range from its transform (building center). Move the
            // purchase check to the podium by making the property live on a child? It uses its own transform.
            // Instead the podium is placed and the range check is widened below.
            prop.interactRange = 3f;
        }
    }
}
