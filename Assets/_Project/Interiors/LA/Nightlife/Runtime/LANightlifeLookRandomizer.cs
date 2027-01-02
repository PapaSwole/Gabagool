using UnityEngine;

namespace Gabagool.Interiors.LA.Nightlife
{
    /// <summary>
    /// Per-instance nightlife dressing. Reads LAStorefrontInteriorSlot.seed from
    /// the snapped parent and picks one of three looks, then jitters clutter.
    /// Distant cameras swap the dressed room for a parallax window card.
    /// </summary>
    [DisallowMultipleComponent]
    public class LANightlifeLookRandomizer : MonoBehaviour
    {
        public int lookCount = 3;
        public float windowCardDistance = 28f;
        public int appliedSeed;
        public int appliedLook;

        private Transform[] looks;
        private Transform[] clutter;
        private Vector3[] clutterBase;
        private GameObject windowCard;
        private Renderer[] roomRenderers;
        private bool cardShowing;

        private void Start()
        {
            Cache();
            ApplySeed(ResolveSeed());
        }

        private void LateUpdate()
        {
            Camera cam = Camera.main;
            if (cam == null || windowCard == null)
                return;

            float dist = Vector3.Distance(cam.transform.position, transform.position);
            bool showCard = dist >= windowCardDistance;
            if (showCard == cardShowing)
                return;
            cardShowing = showCard;
            windowCard.SetActive(showCard);
            if (roomRenderers == null)
                return;
            for (int i = 0; i < roomRenderers.Length; i++)
            {
                if (roomRenderers[i] != null)
                    roomRenderers[i].enabled = !showCard;
            }
        }

        public void ApplySeed(int seed)
        {
            Cache();
            appliedSeed = seed;
            int count = lookCount < 1 ? 1 : lookCount;
            appliedLook = seed == int.MinValue ? 0 : Mathf.Abs(seed) % count;
            if (looks != null)
            {
                for (int i = 0; i < looks.Length; i++)
                {
                    if (looks[i] != null)
                        looks[i].gameObject.SetActive(i == appliedLook);
                }
            }

            if (clutter == null)
                return;
            for (int i = 0; i < clutter.Length; i++)
            {
                if (clutter[i] == null)
                    continue;
                int h = seed * 73856093 ^ (i + 1) * 19349663;
                float jx = ((h & 255) / 255f - 0.5f) * 0.08f;
                float jz = (((h >> 8) & 255) / 255f - 0.5f) * 0.08f;
                float yaw = (((h >> 16) & 255) / 255f - 0.5f) * 18f;
                clutter[i].localPosition = clutterBase[i] + new Vector3(jx, 0f, jz);
                clutter[i].localRotation = Quaternion.Euler(0f, yaw, 0f);
            }
        }

        private int ResolveSeed()
        {
            LAStorefrontInteriorSlot slot = GetComponentInParent<LAStorefrontInteriorSlot>();
            if (slot != null)
                return slot.seed;

            Vector3 p = transform.position;
            return Mathf.RoundToInt(p.x * 10f) * 73856093 ^ Mathf.RoundToInt(p.z * 10f) * 19349663;
        }

        private void Cache()
        {
            if (looks != null)
                return;

            looks = new Transform[lookCount < 1 ? 1 : lookCount];
            for (int i = 0; i < looks.Length; i++)
                looks[i] = transform.Find("Look_" + i);

            var clutterList = new System.Collections.Generic.List<Transform>();
            CollectClutter(transform, clutterList);
            clutter = clutterList.ToArray();
            clutterBase = new Vector3[clutter.Length];
            for (int i = 0; i < clutter.Length; i++)
                clutterBase[i] = clutter[i].localPosition;

            Transform card = transform.Find("WindowCard");
            windowCard = card != null ? card.gameObject : null;
            if (windowCard != null)
                windowCard.SetActive(false);

            Renderer[] all = GetComponentsInChildren<Renderer>(true);
            var rooms = new System.Collections.Generic.List<Renderer>();
            for (int i = 0; i < all.Length; i++)
            {
                if (all[i] == null)
                    continue;
                if (windowCard != null && all[i].transform.IsChildOf(windowCard.transform))
                    continue;
                if (all[i].transform == transform)
                    continue;
                rooms.Add(all[i]);
            }
            roomRenderers = rooms.ToArray();
        }

        private static void CollectClutter(Transform node, System.Collections.Generic.List<Transform> into)
        {
            for (int i = 0; i < node.childCount; i++)
            {
                Transform child = node.GetChild(i);
                if (child.name.StartsWith("Clutter_"))
                    into.Add(child);
                CollectClutter(child, into);
            }
        }
    }
}
