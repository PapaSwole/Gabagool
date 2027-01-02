using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Casino
{
    /// <summary>
    /// Orients reel labels toward the playable front of existing and newly created
    /// slot machines, and renders them only from that side.
    /// </summary>
    public class SlotMachineLabelVisuals : MonoBehaviour
    {
        private static readonly Dictionary<Material, Material> Materials = new Dictionary<Material, Material>();
        private static bool _warned;
        private readonly List<Renderer> _labels = new List<Renderer>();
        private readonly List<Material> _sources = new List<Material>();
        private readonly List<Material> _targets = new List<Material>();

        public static void Install(SlotMachine machine)
        {
            if (machine.GetComponent<SlotMachineLabelVisuals>() == null)
                machine.gameObject.AddComponent<SlotMachineLabelVisuals>();
        }

        private void Start()
        {
            Shader shader = Resources.Load<Shader>("GabagoolSlotFrontText");
            if (shader == null)
            {
                if (!_warned) Debug.LogWarning("[Gabagool] Slot front text shader is missing.");
                _warned = true;
                return;
            }

            Transform screen = transform.Find("Screen");
            float front = screen != null && screen.localPosition.z < 0f ? -1f : 1f;
            Quaternion facing = Quaternion.Euler(0f, front > 0f ? 180f : 0f, 0f);

            foreach (TextMesh label in GetComponentsInChildren<TextMesh>(true))
            {
                if (!label.name.StartsWith("SymbolLabel_")) continue;
                Renderer r = label.GetComponent<Renderer>();
                if (r == null || r.sharedMaterial == null) continue;

                Material source = r.sharedMaterial;
                Material target;
                if (!Materials.TryGetValue(source, out target) || target == null)
                {
                    target = new Material(shader) { name = "M_SlotFrontText" };
                    target.mainTexture = GetTexture(label, source);
                    Materials[source] = target;
                }

                label.transform.localRotation = facing;
                // Keep each reel's word within its own reel instead of overlapping its neighbours.
                label.characterSize = Mathf.Min(label.characterSize, 0.028f);
                r.sharedMaterial = target;
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.receiveShadows = false;
                _labels.Add(r);
                _sources.Add(source);
                _targets.Add(target);
            }
            SyncTextures();
        }

        private static Texture GetTexture(TextMesh label, Material source)
        {
            if (label.font != null && label.font.material != null)
                return label.font.material.mainTexture;
            return source.mainTexture;
        }

        private void LateUpdate()
        {
            SyncTextures();
        }

        private void SyncTextures()
        {
            // Dynamic font atlases can be replaced when new glyphs are added.
            for (int i = 0; i < _labels.Count; i++)
            {
                if (_labels[i] == null || _sources[i] == null || _targets[i] == null) continue;
                Texture tex = GetTexture(_labels[i].GetComponent<TextMesh>(), _sources[i]);
                if (tex != null && _targets[i].mainTexture != tex)
                    _targets[i].mainTexture = tex;
            }
        }
    }
}
