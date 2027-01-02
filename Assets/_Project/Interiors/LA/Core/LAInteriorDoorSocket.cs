using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Floor-center of a doorway opening. Local +Z points into the interior.
    /// The child GameObject must be named "DoorSocket" for the main entrance.
    /// Secondary doors use extra sockets with <see cref="isMainEntrance"/> false.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAInteriorDoorSocket : MonoBehaviour
    {
        public Vector2 openingSize = new Vector2(2.4f, 2.8f);
        public bool isMainEntrance = true;

        private void OnDrawGizmos()
        {
            Gizmos.color = isMainEntrance ? new Color(0.2f, 0.85f, 0.35f, 0.9f) : new Color(0.95f, 0.7f, 0.15f, 0.9f);
            Vector3 origin = transform.position;
            Vector3 right = transform.right * (openingSize.x * 0.5f);
            Vector3 up = transform.up * openingSize.y;
            Gizmos.DrawLine(origin - right, origin + right);
            Gizmos.DrawLine(origin - right, origin - right + up);
            Gizmos.DrawLine(origin + right, origin + right + up);
            Gizmos.DrawLine(origin - right + up, origin + right + up);
            Gizmos.DrawRay(origin + Vector3.up * 0.05f, transform.forward * 1.5f);
        }
    }
}
