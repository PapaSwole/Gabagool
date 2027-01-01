using Unity.Netcode;
using UnityEngine;
using Gabagool.Networking;

namespace Gabagool.Save
{
    /// <summary>
    /// Resolves a Steam ID for a connected NGO client when Steam is active.
    /// Direct IP sessions return 0 and the save system falls back to join order.
    /// </summary>
    public static class SteamClientIdentity
    {
        public static ulong GetSteamId(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null)
                return 0UL;

            if (clientId == nm.LocalClientId || clientId == NetworkManager.ServerClientId)
            {
                if (SteamBootstrap.Instance != null && SteamBootstrap.Instance.IsInitialized)
                    return SteamBootstrap.Instance.LocalSteamId;
            }

            SteamNetworkingSocketsTransport transport = nm.GetComponent<SteamNetworkingSocketsTransport>();
            if (transport != null && transport.TryGetClientSteamId(clientId, out ulong steamId))
                return steamId;

            return 0UL;
        }

        public static string GetSteamIdString(ulong clientId)
        {
            ulong steamId = GetSteamId(clientId);
            return steamId == 0UL ? string.Empty : steamId.ToString();
        }
    }
}
