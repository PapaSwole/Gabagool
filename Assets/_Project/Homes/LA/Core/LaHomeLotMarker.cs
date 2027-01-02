using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Lot footprint at ground level. Width is local X, depth is local Z, pivot at lot center.
    /// </summary>
    [DisallowMultipleComponent]
    public class LaHomeLotMarker : MonoBehaviour
    {
        public float widthMeters = 16f;
        public float depthMeters = 22f;

        public Vector2 SizeMeters => new Vector2(widthMeters, depthMeters);

        public Bounds LocalBounds =>
            new Bounds(Vector3.zero, new Vector3(widthMeters, 0.1f, depthMeters));

        void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(0.2f, 0.85f, 0.45f, 0.8f);
            Gizmos.matrix = transform.localToWorldMatrix;
            Gizmos.DrawWireCube(Vector3.zero, new Vector3(widthMeters, 0.05f, depthMeters));
        }
    }
}
