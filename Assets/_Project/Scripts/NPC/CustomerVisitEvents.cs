using System;
using UnityEngine;

namespace Gabagool.NPC
{
    /// <summary>
    /// Hook for the economy / business loop. Ambient walkers raise
    /// <see cref="OnCustomerVisit"/> when they reach a building RegisterPoint and pause.
    /// </summary>
    /// <remarks>
    /// buildingId is the building root name (Building_01 .. Building_04 on Block 01).
    /// The event fires on the listen-server / host when the visit starts. Remote clients
    /// also raise it from a lightweight visit message so local listeners stay aligned.
    /// Economy code should subscribe on the host and treat the host event as authoritative.
    /// Paying, browsing, and leaving are future work; this visit is the arrival signal only.
    /// </remarks>
    public static class CustomerVisitEvents
    {
        /// <summary>
        /// Raised when a pedestrian arrives at a building register.
        /// Argument: buildingId (building GameObject name).
        /// </summary>
        public static event Action<string> OnCustomerVisit;

        /// <summary>
        /// Same visit as <see cref="OnCustomerVisit"/>, plus the walker id so
        /// relationship systems can credit the named NPC who arrived.
        /// </summary>
        public static event Action<string, byte> OnCustomerServed;

        public static void Raise(string buildingId)
        {
            Raise(buildingId, 0);
        }

        public static void Raise(string buildingId, byte walkerId)
        {
            if (string.IsNullOrEmpty(buildingId))
                return;

            Debug.Log("[Gabagool] OnCustomerVisit buildingId=" + buildingId);
            OnCustomerVisit?.Invoke(buildingId);
            OnCustomerServed?.Invoke(buildingId, walkerId);
        }
    }
}
