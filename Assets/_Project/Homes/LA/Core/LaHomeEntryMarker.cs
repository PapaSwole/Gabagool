using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Front-door / unit-entry hook. Local +Z of this transform faces out of the home
    /// (street side). Pipeline placement yaws the house so this marker faces the sidewalk.
    /// </summary>
    [DisallowMultipleComponent]
    public class LaHomeEntryMarker : MonoBehaviour
    {
        public string markerId = "front_door";
        public float doorWidthMeters = LaHomeIds.FrontDoorWidthMeters;
        public float doorHeightMeters = LaHomeIds.FrontDoorHeightMeters;
        public bool isPrimaryEntry = true;
        public int unitIndex;

        public Vector3 ThresholdPosition => transform.position;
        public Vector3 Outward => transform.forward;
        public Vector3 Inward => -transform.forward;

        void OnDrawGizmos()
        {
            Gizmos.color = isPrimaryEntry ? Color.cyan : new Color(0.4f, 0.8f, 1f, 0.7f);
            Gizmos.DrawWireCube(transform.position + Vector3.up * (doorHeightMeters * 0.5f),
                new Vector3(doorWidthMeters, doorHeightMeters, 0.12f));
            Gizmos.DrawLine(transform.position, transform.position + transform.forward * 1.25f);
        }
    }
}
