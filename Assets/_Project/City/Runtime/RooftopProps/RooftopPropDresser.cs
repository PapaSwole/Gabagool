using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City.RooftopProps
{
    /// <summary>
    /// When a Vegas or Fremont cell streams in, dress every building roof with
    /// the shared rooftop prop kit. Holders stay unscaled so solid cube
    /// buildings do not squash the equipment.
    /// </summary>
    [DefaultExecutionOrder(-140)]
    public class RooftopPropDresser : MonoBehaviour
    {
        public const string HolderPrefix = "RooftopHolder_";

        static RooftopPropDresser _instance;
        readonly HashSet<string> _dressed = new HashSet<string>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("RooftopPropDresser");
            DontDestroyOnLoad(go);
            go.hideFlags = HideFlags.DontSave;
            _instance = go.AddComponent<RooftopPropDresser>();
        }

        void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            DressLoaded();
        }

        void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
        }

        void OnDestroy()
        {
            if (_instance == this)
                _instance = null;
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            TryDress(scene);
        }

        void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _dressed.Remove(scene.name);
        }

        void DressLoaded()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
                TryDress(SceneManager.GetSceneAt(i));
        }

        static bool IsCityCell(Scene scene)
        {
            if (!scene.IsValid())
                return false;
            string n = scene.name ?? "";
            string p = scene.path ?? "";
            if (n.StartsWith("Vegas_R") || n.StartsWith("Fremont_Cell_"))
                return true;
            p = p.Replace('\\', '/');
            return p.Contains("/City/Vegas/") || p.Contains("/City/Fremont/Cells/");
        }

        void TryDress(Scene scene)
        {
            if (!scene.isLoaded || !IsCityCell(scene) || _dressed.Contains(scene.name))
                return;

            Transform buildings = FindBuildings(scene);
            if (buildings == null)
            {
                _dressed.Add(scene.name);
                return;
            }

            int dressed = 0;
            for (int i = 0; i < buildings.childCount; i++)
            {
                Transform building = buildings.GetChild(i);
                if (building == null || !building.name.StartsWith("Bld_"))
                    continue;
                if (DressBuilding(buildings, building))
                    dressed++;
            }

            _dressed.Add(scene.name);
            if (dressed > 0)
                Debug.Log("[Gabagool] Rooftop props on " + dressed + " buildings in " + scene.name + ".");
        }

        static bool DressBuilding(Transform buildingsRoot, Transform building)
        {
            string holderName = HolderPrefix + building.name;
            if (buildingsRoot.Find(holderName) != null)
                return false;
            if (building.Find(RooftopPropPlacer.RootName) != null)
                return false;

            RoofFootprint fp = RooftopPropPlacer.FootprintFromBuilding(building);
            if (fp.Width < 2.4f || fp.Depth < 2.4f)
                return false;

            RooftopPropPlacer.RoofPose(building, out Vector3 center, out Quaternion rotation);
            var holder = new GameObject(holderName);
            holder.transform.SetParent(buildingsRoot, true);
            holder.transform.SetPositionAndRotation(center, rotation);
            holder.transform.localScale = Vector3.one;
            return RooftopPropPlacer.PlaceOnRoof(holder.transform, fp) != null;
        }

        static Transform FindBuildings(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (roots[i].name == "Buildings")
                    return roots[i].transform;
                Transform found = FindNamed(roots[i].transform, "Buildings");
                if (found != null)
                    return found;
            }
            return null;
        }

        static Transform FindNamed(Transform t, string name)
        {
            if (t.name == name)
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform found = FindNamed(t.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }
    }
}
