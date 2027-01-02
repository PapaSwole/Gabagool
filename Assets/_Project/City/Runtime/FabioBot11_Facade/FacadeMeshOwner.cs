using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Destroys runtime facade meshes when a streamed cell unloads.
    /// </summary>
    public class FacadeMeshOwner : MonoBehaviour
    {
        public Mesh[] meshes;

        void OnDestroy()
        {
            if (meshes == null)
                return;
            for (int i = 0; i < meshes.Length; i++)
            {
                if (meshes[i] != null)
                    Destroy(meshes[i]);
            }
            meshes = null;
        }
    }
}
