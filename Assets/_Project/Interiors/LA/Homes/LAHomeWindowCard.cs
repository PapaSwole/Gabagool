using UnityEngine;

namespace Gabagool.Interiors.LA.Homes
{
    /// <summary>
    /// Distant LOD fallback: show a lit interior card in the front glass and
    /// hide dressed props. No streaming; the card texture is already loaded.
    /// </summary>
    [DisallowMultipleComponent]
    public class LAHomeWindowCard : MonoBehaviour
    {
        public GameObject windowCard;
        public GameObject[] hideWhenFar = new GameObject[0];
        public float showDistance = 28f;

        private void LateUpdate()
        {
            Camera cam = Camera.main;
            if (cam == null || windowCard == null)
                return;

            bool far = (cam.transform.position - transform.position).sqrMagnitude > showDistance * showDistance;
            if (windowCard.activeSelf != far)
                windowCard.SetActive(far);

            if (hideWhenFar == null)
                return;
            for (int i = 0; i < hideWhenFar.Length; i++)
            {
                if (hideWhenFar[i] != null && hideWhenFar[i].activeSelf == far)
                    hideWhenFar[i].SetActive(!far);
            }
        }
    }
}
