using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Instantiates a kit prefab and aligns its main DoorSocket to a storefront
    /// door anchor. No Addressables and no additive scene streaming.
    /// Socket position equals the anchor position; socket +Z equals anchor.forward
    /// (into the building).
    /// </summary>
    public static class LAInteriorSnapper
    {
        public static GameObject Snap(Transform storefrontDoorAnchor, LAInteriorKit kit, Transform parent)
        {
            if (storefrontDoorAnchor == null)
            {
                Debug.LogError("[LAInteriorSnapper] storefrontDoorAnchor is null.");
                return null;
            }

            if (kit == null || kit.prefab == null)
            {
                Debug.LogError("[LAInteriorSnapper] kit or kit.prefab is null.");
                return null;
            }

            GameObject instance = UnityEngine.Object.Instantiate(kit.prefab, parent);
            instance.name = kit.prefab.name;
            AlignInstance(instance.transform, storefrontDoorAnchor);
            ApplyOwnershipDefaults(instance, kit);
            return instance;
        }

        public static LAInteriorDoorSocket FindMainSocket(Transform kitRoot)
        {
            if (kitRoot == null)
                return null;

            LAInteriorDoorSocket[] sockets = kitRoot.GetComponentsInChildren<LAInteriorDoorSocket>(true);
            LAInteriorDoorSocket named = null;
            for (int i = 0; i < sockets.Length; i++)
            {
                LAInteriorDoorSocket socket = sockets[i];
                if (socket == null)
                    continue;
                if (socket.isMainEntrance)
                    return socket;
                if (named == null && socket.gameObject.name == "DoorSocket")
                    named = socket;
            }

            return named;
        }

        public static void AlignInstance(Transform instance, Transform storefrontDoorAnchor)
        {
            LAInteriorDoorSocket socket = FindMainSocket(instance);
            if (socket == null)
            {
                instance.SetPositionAndRotation(storefrontDoorAnchor.position, storefrontDoorAnchor.rotation);
                Debug.LogWarning("[LAInteriorSnapper] Kit has no main DoorSocket; snapped root to the anchor.");
                return;
            }

            Transform socketTx = socket.transform;
            Quaternion rotationDelta = storefrontDoorAnchor.rotation * Quaternion.Inverse(socketTx.rotation);
            instance.rotation = rotationDelta * instance.rotation;
            instance.position += storefrontDoorAnchor.position - socketTx.position;
        }

        private static void ApplyOwnershipDefaults(GameObject instance, LAInteriorKit kit)
        {
            LAInteriorOwnershipHook hook = instance.GetComponent<LAInteriorOwnershipHook>();
            if (hook == null)
                hook = instance.GetComponentInChildren<LAInteriorOwnershipHook>(true);
            if (hook == null)
                return;

            hook.category = kit.category;
            if (hook.leasePerDay <= 0)
                hook.leasePerDay = kit.defaultLeasePerDay;
            if (hook.purchasePrice <= 0)
                hook.purchasePrice = kit.defaultPurchasePrice;
            if (string.IsNullOrEmpty(hook.businessId))
            {
                Vector3 p = instance.transform.position;
                hook.businessId = kit.category + "_" + kit.size + "_" + kit.variantId + "_" +
                    Mathf.RoundToInt(p.x) + "_" + Mathf.RoundToInt(p.z);
            }
        }
    }
}
