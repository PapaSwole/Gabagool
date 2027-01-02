using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Optional self-install. After the player detailer builds primitive clothes,
    /// swap in wardrobe overlays when a matching item exists. Does nothing if the
    /// registry failed to load.
    /// </summary>
    [DefaultExecutionOrder(80)]
    public class WardrobeRuntimeHook : MonoBehaviour
    {
        private static readonly string[] HiddenDetailPrefixes =
        {
            "PD_Hair", "PD_Top", "PD_Lapel", "PD_Collar", "PD_Bottom",
            "PD_Shoe", "PD_Hat", "PD_Lens", "PD_Bridge", "PD_Chain", "PD_Watch"
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (FindAnyObjectByType<WardrobeRuntimeHook>() != null)
                return;
            var go = new GameObject("WardrobeRuntimeHook");
            DontDestroyOnLoad(go);
            go.AddComponent<WardrobeRuntimeHook>();
            WardrobeRegistry.Load();
        }

        private void LateUpdate()
        {
            CharacterVisualHost[] hosts = FindObjectsByType<CharacterVisualHost>(FindObjectsSortMode.None);
            for (int i = 0; i < hosts.Length; i++)
                DressHost(hosts[i]);
        }

        private static void DressHost(CharacterVisualHost host)
        {
            if (host == null || host.VisualRoot == null || host.Appearance == null)
                return;
            if (!host.Appearance.PlayerDetailed)
                return;

            Transform existing = host.VisualRoot.transform.Find(WardrobeDresser.RootName);
            string signature = Signature(host.Appearance);
            WardrobeAppliedMarker marker = host.VisualRoot.GetComponent<WardrobeAppliedMarker>();
            if (existing != null && marker != null && marker.signature == signature)
                return;

            WardrobeEquip[] loadout = WardrobeLookMapper.FromAppearance(host.Appearance);
            if (loadout == null || loadout.Length == 0)
                return;

            WardrobeDresser.Apply(host.VisualRoot, loadout);
            HideReplacedDetails(host.VisualRoot.transform);
            if (marker == null)
                marker = host.VisualRoot.AddComponent<WardrobeAppliedMarker>();
            marker.signature = signature;
        }

        private static void HideReplacedDetails(Transform root)
        {
            var renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                string n = renderers[i].name;
                for (int p = 0; p < HiddenDetailPrefixes.Length; p++)
                {
                    if (n.StartsWith(HiddenDetailPrefixes[p]))
                    {
                        renderers[i].enabled = false;
                        break;
                    }
                }
            }
        }

        private static string Signature(CharacterAppearance look)
        {
            return (look.HairStyle ?? "") + "|" + look.TopIndex + "|" + look.BottomIndex + "|" + look.ShoesIndex + "|" +
                   (look.Headwear ?? "") + "|" + (look.Eyewear ?? "") + "|" + (look.Accessory ?? "") + "|" +
                   ColorKey(look.Hair) + ColorKey(look.Primary) + ColorKey(look.Secondary);
        }

        private static string ColorKey(Color c)
        {
            Color32 b = c;
            return b.r.ToString("X2") + b.g.ToString("X2") + b.b.ToString("X2");
        }
    }

    public class WardrobeAppliedMarker : MonoBehaviour
    {
        public string signature;
    }
}
