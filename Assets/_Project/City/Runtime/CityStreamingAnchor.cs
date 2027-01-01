using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Optional marker so a camera, player, or debug pawn is treated as a streaming focus.
    /// CityCellStreamer also finds cameras and local players without this component.
    /// </summary>
    public class CityStreamingAnchor : MonoBehaviour
    {
        [Tooltip("When true, host/standalone streaming keeps cells around this transform.")]
        public bool contributeOnHost = true;

        [Tooltip("When true, client streaming keeps cells around this transform if it is local.")]
        public bool contributeOnClient = true;
    }
}
