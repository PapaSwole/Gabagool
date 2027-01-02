using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// City pipeline drops this on each storefront door anchor. At load it
    /// picks a kit from the registry and snaps a plain prefab instance.
    /// The door anchor's +Z (forward) must point into the building.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAStorefrontInteriorSlot : MonoBehaviour
    {
        public LAInteriorCategory category;
        public Vector3 availableFootprint = new Vector3(10f, 3.6f, 14f);
        public int seed;
        public LAInteriorRegistry registry;
        public Transform interiorParent;
        public bool snapOnLoad = true;

        public GameObject SpawnedInterior { get; private set; }
        public LAInteriorKit PickedKit { get; private set; }

        private void Start()
        {
            if (snapOnLoad)
                SnapNow();
        }

        public GameObject SnapNow()
        {
            if (SpawnedInterior != null)
                return SpawnedInterior;

            LAInteriorRegistry source = registry != null ? registry : LAInteriorRegistry.Active;
            if (source == null)
                source = LAInteriorRegistry.LoadDefault();
            if (source == null)
            {
                Debug.LogError("[LAStorefrontInteriorSlot] No LAInteriorRegistry assigned on " + name);
                return null;
            }

            PickedKit = source.Pick(category, availableFootprint, seed);
            if (PickedKit == null)
            {
                Debug.LogWarning("[LAStorefrontInteriorSlot] No kit fits " + category + " footprint " + availableFootprint);
                return null;
            }

            Transform parent = interiorParent != null ? interiorParent : transform;
            SpawnedInterior = LAInteriorSnapper.Snap(transform, PickedKit, parent);
            if (SpawnedInterior != null)
            {
                LAInteriorLookRandomizer look = SpawnedInterior.GetComponent<LAInteriorLookRandomizer>();
                if (look == null)
                    look = SpawnedInterior.GetComponentInChildren<LAInteriorLookRandomizer>(true);
                if (look != null)
                    look.Apply(seed);
            }

            return SpawnedInterior;
        }
    }
}
