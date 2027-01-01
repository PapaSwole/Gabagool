using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Owns the spawned character meshes for one player or pedestrian.
    /// </summary>
    public class CharacterVisualHost : MonoBehaviour
    {
        public CharacterAppearance Appearance { get; private set; }
        public GameObject VisualRoot { get; private set; }

        public void Apply(CharacterAppearance look, CharacterCatalog catalog)
        {
            Appearance = look;
            if (VisualRoot != null)
                Destroy(VisualRoot);

            HidePlaceholderBodies();
            VisualRoot = CharacterModularAssembler.Build(look, catalog, transform);
            if (VisualRoot == null)
                return;

            Animator animator = VisualRoot.GetComponent<Animator>() ?? VisualRoot.GetComponentInChildren<Animator>();
            var locomotion = VisualRoot.GetComponent<CharacterLocomotionAnimator>();
            if (locomotion == null)
                locomotion = VisualRoot.AddComponent<CharacterLocomotionAnimator>();
            locomotion.Bind(animator, catalog);
        }

        public Renderer[] CollectRenderers()
        {
            if (VisualRoot == null)
                return System.Array.Empty<Renderer>();
            return VisualRoot.GetComponentsInChildren<Renderer>(true);
        }

        public void SetVisible(bool visible)
        {
            if (VisualRoot == null)
                return;
            var renderers = VisualRoot.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                    renderers[i].enabled = visible;
            }
        }

        private void HidePlaceholderBodies()
        {
            Transform visual = transform.Find("Visual");
            if (visual != null)
            {
                var renderers = visual.GetComponentsInChildren<Renderer>(true);
                for (int i = 0; i < renderers.Length; i++)
                    renderers[i].enabled = false;
            }

            Transform visor = transform.Find("Visual/Visor");
            if (visor != null)
                visor.gameObject.SetActive(false);
        }
    }
}
