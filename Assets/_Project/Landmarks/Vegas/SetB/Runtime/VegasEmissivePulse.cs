using UnityEngine;

namespace Gabagool.Landmarks.Vegas.SetB
{
    /// <summary>
    /// Cheap emissive pulse for the Luxor sky beam and Fremont canopy.
    /// Uses a material property block so shared materials stay intact.
    /// </summary>
    public sealed class VegasEmissivePulse : MonoBehaviour
    {
        public Renderer target;
        public Color colorA = new Color(0.4f, 0.8f, 1f);
        public Color colorB = new Color(1f, 0.3f, 0.7f);
        public float speed = 0.35f;
        public float intensity = 2.2f;

        static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");
        MaterialPropertyBlock _block;

        void LateUpdate()
        {
            if (target == null)
            {
                target = GetComponent<Renderer>();
            }

            if (target == null)
            {
                return;
            }

            if (_block == null)
            {
                _block = new MaterialPropertyBlock();
            }

            float t = 0.5f + 0.5f * Mathf.Sin(Time.time * speed * Mathf.PI * 2f);
            Color c = Color.Lerp(colorA, colorB, t) * intensity;
            target.GetPropertyBlock(_block);
            _block.SetColor(EmissionId, c);
            target.SetPropertyBlock(_block);
        }
    }
}
