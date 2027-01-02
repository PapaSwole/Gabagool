using UnityEngine;
using UnityEngine.Rendering;
using Gabagool.City;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Distance LOD for one pedestrian: full mesh, simplified mesh, impostor, then cull.
    /// Animation update rate drops with distance; LOD2 disables the Animator.
    /// </summary>
    public class CharacterLodController : MonoBehaviour
    {
        public const int CityCharacterLayer = 11;

        public byte WalkerId;
        public int CurrentLod { get; private set; } = -1;

        private CharacterVisualHost _host;
        private CharacterImpostor _impostor;
        private CharacterAppearance _look;
        private Transform _visualRoot;
        private Renderer[] _visualRenderers = System.Array.Empty<Renderer>();
        private SkinnedMeshRenderer[] _skinned = System.Array.Empty<SkinnedMeshRenderer>();
        private Animator _animator;
        private CharacterLocomotionAnimator _locomotion;
        private GameObject _boundVisual;
        private Material[][] _originalMaterials;
        private bool _paletteApplied;

        public void Bind(CharacterVisualHost host, byte walkerId, CharacterAppearance look)
        {
            WalkerId = walkerId;
            _host = host;
            _look = look;
            SetLayerRecursive(transform, CityCharacterLayer);

            if (_impostor == null)
                _impostor = GetComponent<CharacterImpostor>() ?? gameObject.AddComponent<CharacterImpostor>();
            _impostor.EnsureBuilt();
            _impostor.Apply(look);

            GameObject visual = host != null ? host.VisualRoot : null;
            if (visual != _boundVisual)
            {
                RestoreOriginalMaterials();
                _boundVisual = visual;
                CacheVisual(visual);
                _paletteApplied = false;
            }

            CurrentLod = -1;
        }

        public void Tick(Vector3 cameraPosition, CityQualityTier tier, float cullMeters)
        {
            if (_host == null)
                return;

            float distance = Vector3.Distance(cameraPosition, transform.position);
            int lod = ResolveLod(distance, tier, cullMeters);
            if (lod != CurrentLod)
                ApplyLod(lod, tier);

            ApplyAnimation(lod, tier);
        }

        private int ResolveLod(float distance, CityQualityTier tier, float cullMeters)
        {
            if (distance >= cullMeters)
                return 3;
            if (distance >= CrowdLodBudgets.Lod1EndMeters(tier))
                return 2;
            if (distance >= CrowdLodBudgets.Lod0EndMeters(tier))
                return 1;
            return 0;
        }

        private void ApplyLod(int lod, CityQualityTier tier)
        {
            CurrentLod = lod;
            bool showFull = lod <= 1;
            bool showImpostor = lod == 2;
            bool culled = lod >= 3;

            if (_host != null)
                _host.SetVisible(showFull && !culled);

            if (_impostor != null)
                _impostor.SetVisible(showImpostor);

            SetAccessoriesVisible(lod == 0);
            SetShadowMode(CrowdLodBudgets.CastShadows(tier, lod));
            SetSkinQuality(lod);

            GameObject visual = _host != null ? _host.VisualRoot : null;
            if (visual == null)
                return;

            if (lod == 1)
            {
                if (!_paletteApplied)
                {
                    CharacterCrowdMaterials.MakeBatchFriendly(visual, snapToPalette: true, _look);
                    _paletteApplied = true;
                }
            }
            else
            {
                if (_paletteApplied)
                {
                    RestoreOriginalMaterials();
                    CharacterCrowdMaterials.RestorePropertyBlocks(visual, _look);
                    _paletteApplied = false;
                }
                CharacterCrowdMaterials.MakeBatchFriendly(visual, snapToPalette: false, _look);
            }
        }

        private void ApplyAnimation(int lod, CityQualityTier tier)
        {
            int stride = CrowdLodBudgets.AnimStride(tier, lod);
            bool skeletal = lod <= 1;
            bool tick = stride > 0 && ((Time.frameCount + WalkerId) % stride) == 0;

            if (_animator != null)
            {
                if (!skeletal)
                {
                    _animator.cullingMode = AnimatorCullingMode.CullCompletely;
                    _animator.enabled = false;
                }
                else
                {
                    _animator.enabled = true;
                    if (lod == 0)
                        _animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
                    else
                        _animator.cullingMode = AnimatorCullingMode.CullCompletely;
                }
            }

            if (_locomotion != null)
                _locomotion.enabled = skeletal && tick;
        }

        private void CacheVisual(GameObject visual)
        {
            _visualRoot = visual != null ? visual.transform : null;
            if (visual == null)
            {
                _visualRenderers = System.Array.Empty<Renderer>();
                _skinned = System.Array.Empty<SkinnedMeshRenderer>();
                _originalMaterials = null;
                _animator = null;
                _locomotion = null;
                return;
            }

            SetLayerRecursive(visual.transform, CityCharacterLayer);
            _visualRenderers = visual.GetComponentsInChildren<Renderer>(true);
            _skinned = visual.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            _originalMaterials = new Material[_visualRenderers.Length][];
            for (int i = 0; i < _visualRenderers.Length; i++)
            {
                if (_visualRenderers[i] != null)
                    _originalMaterials[i] = _visualRenderers[i].sharedMaterials;
            }
            _animator = visual.GetComponent<Animator>() ?? visual.GetComponentInChildren<Animator>();
            _locomotion = visual.GetComponent<CharacterLocomotionAnimator>() ??
                          visual.GetComponentInChildren<CharacterLocomotionAnimator>();
            CharacterCrowdMaterials.MakeBatchFriendly(visual, snapToPalette: false, _look);
        }

        private void SetAccessoriesVisible(bool visible)
        {
            if (_visualRoot == null)
                return;
            SetNamedChildVisible(_visualRoot, "Headwear", visible);
            SetNamedChildVisible(_visualRoot, "Eyewear", visible);
            SetNamedChildVisible(_visualRoot, "Accessory", visible);
        }

        private static void SetNamedChildVisible(Transform root, string name, bool visible)
        {
            Transform[] children = root.GetComponentsInChildren<Transform>(true);
            for (int i = 0; i < children.Length; i++)
            {
                if (children[i] != null && children[i].name == name && children[i].gameObject.activeSelf != visible)
                    children[i].gameObject.SetActive(visible);
            }
        }

        private void SetShadowMode(bool cast)
        {
            ShadowCastingMode mode = cast ? ShadowCastingMode.On : ShadowCastingMode.Off;
            for (int i = 0; i < _visualRenderers.Length; i++)
            {
                if (_visualRenderers[i] != null)
                    _visualRenderers[i].shadowCastingMode = mode;
            }
        }

        private void SetSkinQuality(int lod)
        {
            SkinQuality quality = lod <= 0 ? SkinQuality.Bone4 : SkinQuality.Bone2;
            for (int i = 0; i < _skinned.Length; i++)
            {
                SkinnedMeshRenderer skin = _skinned[i];
                if (skin == null)
                    continue;
                skin.quality = quality;
                skin.updateWhenOffscreen = false;
                skin.skinnedMotionVectors = false;
            }
        }

        private void RestoreOriginalMaterials()
        {
            if (_originalMaterials == null)
                return;
            for (int i = 0; i < _visualRenderers.Length && i < _originalMaterials.Length; i++)
            {
                if (_visualRenderers[i] != null && _originalMaterials[i] != null)
                    _visualRenderers[i].sharedMaterials = _originalMaterials[i];
            }
        }

        private void OnDestroy()
        {
            RestoreOriginalMaterials();
        }

        private static void SetLayerRecursive(Transform root, int layer)
        {
            if (root == null)
                return;
            root.gameObject.layer = layer;
            for (int i = 0; i < root.childCount; i++)
                SetLayerRecursive(root.GetChild(i), layer);
        }
    }
}
