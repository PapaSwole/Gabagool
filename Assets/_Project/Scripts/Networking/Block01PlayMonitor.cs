using System.Collections;
using UnityEngine;

namespace Gabagool.Networking
{
    public class Block01PlayMonitor : MonoBehaviour
    {
        private IEnumerator Start()
        {
            int buildings = 0;
            foreach (var root in gameObject.scene.GetRootGameObjects())
            {
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                {
                    if (t.name == "Building_01" || t.name == "Building_02" ||
                        t.name == "Building_03" || t.name == "Building_04")
                        buildings++;
                }
            }
            Debug.Log("[Gabagool] EnvironmentReady scene=" + gameObject.scene.name + " buildings=" + buildings);

            yield return new WaitForSeconds(3f);
            foreach (var sp in FindObjectsByType<SpawnPoint>(FindObjectsSortMode.None))
            {
                RaycastHit hit;
                bool grounded = Physics.Raycast(sp.transform.position + Vector3.up * 0.3f, Vector3.down, out hit, 3f);
                Debug.Log("[Gabagool] SpawnCheck slot=" + sp.slotIndex + " scene=" + sp.gameObject.scene.name + " ground=" + (grounded ? hit.collider.name : "NONE") + " pos=" + sp.transform.position);
            }

            int previousCount = -1;
            while (true)
            {
                var players = FindObjectsByType<Gabagool.Player.PlayerController>(FindObjectsSortMode.None);
                if (players.Length != previousCount)
                {
                    previousCount = players.Length;
                    yield return new WaitForSeconds(1f);
                    players = FindObjectsByType<Gabagool.Player.PlayerController>(FindObjectsSortMode.None);
                    previousCount = players.Length;
                    foreach (var p in players)
                        Debug.Log("[Gabagool] PlayerPositionCheck clientId=" + p.OwnerClientId + " pos=" + p.transform.position + " scene=" + gameObject.scene.name);
                }
                yield return new WaitForSeconds(0.5f);
            }
        }
    }
}
