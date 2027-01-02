using System.Reflection;
using Unity.Netcode;
using UnityEngine;

namespace Gabagool.Networking
{
    /// <summary>
    /// Gives runtime-created network prefabs a stable, unique GlobalObjectIdHash.
    /// A NetworkObject added with AddComponent at runtime keeps hash 0, so every runtime prefab
    /// collided on hash 0 ("duplicate GlobalObjectIdHash source entry value of: 0") and only the
    /// first one registered. Clients resolve dynamically spawned objects by this hash, so the
    /// others could never spawn on clients. The field is internal to NGO, hence reflection.
    /// Each peer derives the same value from the same constant, so ForceSamePrefabs still matches.
    /// </summary>
    public static class RuntimeNetworkPrefabHash
    {
        public const uint PelicanMeals = 0x4B500001;
        public const uint TimeOfDayRig = 0x4B500002;
        public const uint ProgressionHub = 0x4B500003;
        public const uint RivalDirector = 0x4B500004;
        public const uint RivalAgent = 0x4B500005;

        private static readonly FieldInfo HashField =
            typeof(NetworkObject).GetField("GlobalObjectIdHash", BindingFlags.Instance | BindingFlags.NonPublic);

        private static bool _warned;

        public static void Assign(GameObject prefab, uint hash)
        {
            if (prefab == null || hash == 0)
                return;

            NetworkObject networkObject = prefab.GetComponent<NetworkObject>();
            if (networkObject == null)
                return;

            if (HashField == null)
            {
                if (!_warned)
                {
                    _warned = true;
                    Debug.LogError("[Gabagool] NetworkObject.GlobalObjectIdHash field not found; runtime prefab hashes stay 0.");
                }
                return;
            }

            if (networkObject.PrefabIdHash == hash)
                return;

            HashField.SetValue(networkObject, hash);
        }
    }
}
