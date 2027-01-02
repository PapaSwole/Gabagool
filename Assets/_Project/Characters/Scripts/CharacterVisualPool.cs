using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Reuses assembled pedestrian visuals so crowds do not Instantiate/Destroy
    /// a full modular person on every spawn. Colors stay on MaterialPropertyBlocks.
    /// </summary>
    public static class CharacterVisualPool
    {
        private const int MaxPerKey = 24;
        private static readonly Dictionary<string, Stack<GameObject>> Pools = new Dictionary<string, Stack<GameObject>>();
        private static Transform _root;

        public static string KeyFor(CharacterAppearance look)
        {
            if (look == null)
                return "null";
            return (look.UseCompleteOutfit ? "c:" : "m:") +
                   look.Gender + ":" +
                   (look.CompleteSourceId ?? "") + ":" +
                   (look.BodySourceId ?? "") + ":" +
                   (look.HeadSourceId ?? "") + ":" +
                   (look.LegsSourceId ?? "") + ":" +
                   (look.FeetSourceId ?? "") + ":" +
                   (look.Headwear ?? "") + ":" +
                   (look.Eyewear ?? "") + ":" +
                   (look.Accessory ?? "") + ":" +
                   (look.HairStyle ?? "") + ":" +
                   (look.FacialHair ?? "") + ":" +
                   look.HeightScale.ToString("0.00") + ":" +
                   look.WidthScale.ToString("0.00");
        }

        public static GameObject Rent(CharacterAppearance look, CharacterCatalog catalog, Transform parent)
        {
            string key = KeyFor(look);
            GameObject visual = null;
            if (Pools.TryGetValue(key, out Stack<GameObject> stack))
            {
                while (stack.Count > 0 && visual == null)
                    visual = stack.Pop();
            }

            if (visual == null)
                visual = CharacterModularAssembler.Build(look, catalog, parent);
            else
            {
                visual.transform.SetParent(parent, false);
                visual.transform.localPosition = Vector3.zero;
                visual.transform.localRotation = Quaternion.identity;
                visual.SetActive(true);
                CharacterModularAssembler.ApplyColors(visual, look);
            }

            if (visual != null)
            {
                var tag = visual.GetComponent<CharacterVisualPoolTag>();
                if (tag == null)
                    tag = visual.AddComponent<CharacterVisualPoolTag>();
                tag.Key = key;
            }

            return visual;
        }

        public static void Return(GameObject visual)
        {
            if (visual == null)
                return;

            var tag = visual.GetComponent<CharacterVisualPoolTag>();
            string key = tag != null ? tag.Key : "unknown";
            if (!Pools.TryGetValue(key, out Stack<GameObject> stack))
            {
                stack = new Stack<GameObject>();
                Pools[key] = stack;
            }

            if (stack.Count >= MaxPerKey)
            {
                Object.Destroy(visual);
                return;
            }

            EnsureRoot();
            visual.SetActive(false);
            visual.transform.SetParent(_root, false);
            stack.Push(visual);
        }

        private static void EnsureRoot()
        {
            if (_root != null)
                return;
            var go = new GameObject("CharacterVisualPool");
            Object.DontDestroyOnLoad(go);
            _root = go.transform;
        }
    }

    public class CharacterVisualPoolTag : MonoBehaviour
    {
        public string Key;
    }
}
