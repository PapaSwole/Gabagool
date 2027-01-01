using UnityEngine;

namespace Gabagool.Networking
{
    public class SpawnPoint : MonoBehaviour
    {
        [Range(0, 3)]
        public int slotIndex;

        private void OnDrawGizmos()
        {
            Gizmos.color = Color.green;
            Gizmos.DrawWireSphere(transform.position + Vector3.up, 0.5f);
            Gizmos.DrawRay(transform.position + Vector3.up, transform.forward * 1.5f);
        }
    }
}
