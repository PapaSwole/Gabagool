using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Optional speaking flag. Drop this on a character, or call
    /// <see cref="FaceAnimator.SetSpeaking"/>, and the face will mouth-flap.
    /// </summary>
    public class FaceSpeakingSignal : MonoBehaviour
    {
        public bool Speaking;

        public bool IsSpeaking => Speaking;

        public void SetSpeaking(bool speaking)
        {
            Speaking = speaking;
        }
    }
}
