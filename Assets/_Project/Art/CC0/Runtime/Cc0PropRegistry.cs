using UnityEngine;

namespace Gabagool.Art.CC0
{
    /// <summary>
    /// Shared CC0 street and rooftop models. Other dressers can load this from
    /// Resources as Cc0PropRegistry and call LoadPalm / LoadBench / etc.
    /// </summary>
    public class Cc0PropRegistry : ScriptableObject
    {
        public const string ResourceName = "Cc0PropRegistry";

        public string palm = "Cc0Models/PalmTree_1";
        public string palmAlt = "Cc0Models/PalmTree_2";
        public string palmKenney = "Cc0Models/tree_palmTall";
        public string bench = "Cc0Models/bench";
        public string dumpster = "Cc0Models/dumpster";
        public string utilityPole = "Cc0Models/electricity-pole";
        public string streetLamp = "Cc0Models/light-curved";
        public string streetLampAlt = "Cc0Models/light-square";
        public string hvac = "Cc0Models/detail-tank";
        public string vent = "Cc0Models/chimney-small";
        public string waterTower = "Cc0Models/water-tower";

        public GameObject palmPrefab;
        public GameObject benchPrefab;
        public GameObject dumpsterPrefab;
        public GameObject utilityPolePrefab;
        public GameObject streetLampPrefab;
        public GameObject hvacPrefab;
        public GameObject ventPrefab;
        public GameObject waterTowerPrefab;

        public static Cc0PropRegistry Load()
        {
            return Resources.Load<Cc0PropRegistry>(ResourceName);
        }

        public GameObject LoadPalm() => First(palmPrefab, palm, palmKenney);
        public GameObject LoadBench() => First(benchPrefab, bench);
        public GameObject LoadDumpster() => First(dumpsterPrefab, dumpster);
        public GameObject LoadUtilityPole() => First(utilityPolePrefab, utilityPole);
        public GameObject LoadStreetLamp() => First(streetLampPrefab, streetLamp);
        public GameObject LoadHvac() => First(hvacPrefab, hvac);
        public GameObject LoadVent() => First(ventPrefab, vent);
        public GameObject LoadWaterTower() => First(waterTowerPrefab, waterTower);

        static GameObject First(GameObject prefab, params string[] resources)
        {
            if (prefab != null)
                return prefab;
            if (resources == null)
                return null;
            for (int i = 0; i < resources.Length; i++)
            {
                if (string.IsNullOrEmpty(resources[i]))
                    continue;
                GameObject loaded = Resources.Load<GameObject>(resources[i]);
                if (loaded != null)
                    return loaded;
            }
            return null;
        }
    }
}
