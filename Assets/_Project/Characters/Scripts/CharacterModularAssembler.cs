using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Instantiates a Quaternius modular person and swaps head/body/legs/feet meshes
    /// across characters that share a gender rig.
    /// </summary>
    public static class CharacterModularAssembler
    {
        public static GameObject Build(CharacterAppearance look, CharacterCatalog catalog, Transform parent)
        {
            if (look == null)
                return null;
            if (catalog == null)
            {
                if (look.PlayerDetailed)
                    return PlayerProceduralHuman.Build(look, parent);
                return null;
            }

            GameObject root;
            if (look.UseCompleteOutfit)
                root = BuildComplete(look, catalog);
            else
                root = BuildModular(look, catalog);

            if (root == null && look.PlayerDetailed)
                return PlayerProceduralHuman.Build(look, parent);
            if (root == null)
                return null;

            root.name = "CharacterVisual";
            root.transform.SetParent(parent, false);
            root.transform.localPosition = Vector3.zero;
            root.transform.localRotation = Quaternion.identity;
            FitHeight(root, catalog.targetHeight * look.HeightScale, look.WidthScale);
            ApplyColors(root, look);
            if (!look.PlayerDetailed)
                AttachAccessories(root, look);
            EnsureAnimator(root, catalog);
            return root;
        }

        private static GameObject BuildComplete(CharacterAppearance look, CharacterCatalog catalog)
        {
            CompleteCharacterSource source = FindComplete(catalog, look.CompleteSourceId);
            if (source == null || source.model == null)
                return BuildModular(look, catalog);
            return Object.Instantiate(source.model);
        }

        private static GameObject BuildModular(CharacterAppearance look, CharacterCatalog catalog)
        {
            ModularCharacterSource body = FindModular(catalog, look.BodySourceId) ?? FirstModular(catalog, look.Gender);
            if (body == null || body.model == null)
                return null;

            GameObject host = Object.Instantiate(body.model);
            SwapPart(host, FindModular(catalog, look.HeadSourceId), "Head");
            SwapPart(host, FindModular(catalog, look.LegsSourceId), "Legs");
            SwapPart(host, FindModular(catalog, look.FeetSourceId), "Feet");
            return host;
        }

        private static void SwapPart(GameObject host, ModularCharacterSource donorSource, string partToken)
        {
            if (host == null || donorSource == null || donorSource.model == null)
                return;

            SkinnedMeshRenderer hostPart = FindPart(host, partToken);
            if (hostPart == null)
                return;

            GameObject donorRoot = Object.Instantiate(donorSource.model);
            donorRoot.hideFlags = HideFlags.HideAndDontSave;
            SkinnedMeshRenderer donorPart = FindPart(donorRoot, partToken);
            if (donorPart == null || donorPart.sharedMesh == null)
            {
                Object.Destroy(donorRoot);
                return;
            }

            hostPart.sharedMesh = donorPart.sharedMesh;
            hostPart.sharedMaterials = donorPart.sharedMaterials;
            hostPart.bones = RemapBones(host.transform, donorPart.bones, hostPart.bones);
            if (donorPart.rootBone != null)
            {
                Transform mapped = FindBone(host.transform, donorPart.rootBone.name);
                if (mapped != null)
                    hostPart.rootBone = mapped;
            }

            Object.Destroy(donorRoot);
        }

        private static Transform[] RemapBones(Transform hostRoot, Transform[] donorBones, Transform[] fallback)
        {
            if (donorBones == null || donorBones.Length == 0)
                return fallback;

            var mapped = new Transform[donorBones.Length];
            for (int i = 0; i < donorBones.Length; i++)
            {
                if (donorBones[i] == null)
                    continue;
                mapped[i] = FindBone(hostRoot, donorBones[i].name);
                if (mapped[i] == null && fallback != null && i < fallback.Length)
                    mapped[i] = fallback[i];
            }
            return mapped;
        }

        private static SkinnedMeshRenderer FindPart(GameObject root, string token)
        {
            var renderers = root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i].name.IndexOf(token, System.StringComparison.OrdinalIgnoreCase) >= 0)
                    return renderers[i];
            }
            return null;
        }

        private static Transform FindBone(Transform root, string name)
        {
            if (root.name == name)
                return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindBone(root.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }

        private static readonly MaterialPropertyBlock ColorBlock = new MaterialPropertyBlock();
        private static Material _accessoryMaterial;

        public static void ApplyColors(GameObject root, CharacterAppearance look)
        {
            var renderers = root.GetComponentsInChildren<Renderer>(true);
            for (int r = 0; r < renderers.Length; r++)
            {
                Renderer renderer = renderers[r];
                Material[] shared = renderer.sharedMaterials;
                for (int i = 0; i < shared.Length; i++)
                {
                    Material source = shared[i];
                    Color color = ColorForMaterial(source != null ? source.name : string.Empty, look);
                    renderer.GetPropertyBlock(ColorBlock, i);
                    ColorBlock.SetColor("_BaseColor", color);
                    ColorBlock.SetColor("_Color", color);
                    renderer.SetPropertyBlock(ColorBlock, i);
                }
            }
        }

        private static Color ColorForMaterial(string materialName, CharacterAppearance look)
        {
            string name = materialName ?? string.Empty;
            if (Contains(name, "Skin"))
                return look.Skin;
            if (Contains(name, "Hair") || Contains(name, "Moustache") || Contains(name, "Eyebrow"))
                return look.Hair;
            if (Contains(name, "Eye") && !Contains(name, "Eyebrow"))
                return new Color(0.08f, 0.07f, 0.06f);
            if (Contains(name, "Face"))
                return Color.Lerp(look.Skin, Color.white, 0.15f);
            if (Contains(name, "Tie") || Contains(name, "Accent") || Contains(name, "Gold"))
                return look.HasCompanyTint ? look.CompanyTint : look.Accent;
            if (Contains(name, "Pants") || Contains(name, "Suit") || Contains(name, "Belt") || Contains(name, "Black") || Contains(name, "Brown"))
                return look.Secondary;
            if (look.HasCompanyTint && (Contains(name, "Shirt") || Contains(name, "Purple") || Contains(name, "Orange") || Contains(name, "Worker") || Contains(name, "Casual")))
                return look.CompanyTint;
            return look.Primary;
        }

        private static bool Contains(string value, string token)
        {
            return value.IndexOf(token, System.StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private static Material AccessoryMaterial()
        {
            if (_accessoryMaterial != null)
                return _accessoryMaterial;

            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            _accessoryMaterial = new Material(shader) { name = "M_CharacterAccessory", enableInstancing = true };
            return _accessoryMaterial;
        }

        private static void FitHeight(GameObject root, float targetHeight, float widthScale)
        {
            var renderers = root.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0)
                return;

            Bounds bounds = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                bounds.Encapsulate(renderers[i].bounds);

            float height = Mathf.Max(0.01f, bounds.size.y);
            float scale = Mathf.Clamp(targetHeight / height, 0.2f, 4f);
            root.transform.localScale = new Vector3(scale * widthScale, scale, scale * widthScale);

            bounds = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                bounds.Encapsulate(renderers[i].bounds);
            float parentY = root.transform.parent != null ? root.transform.parent.position.y : 0f;
            Vector3 local = root.transform.localPosition;
            local.y += parentY - bounds.min.y;
            root.transform.localPosition = local;
        }

        private static void AttachAccessories(GameObject root, CharacterAppearance look)
        {
            Transform head = FindBone(root.transform, "Head") ?? root.transform;
            if (!IsNone(look.Headwear))
                CreateAccessory(head, "Headwear", PrimitiveType.Cylinder, new Vector3(0f, 0.16f, 0f), new Vector3(0.22f, 0.05f, 0.22f), look.Accent);
            if (!IsNone(look.Eyewear))
                CreateAccessory(head, "Eyewear", PrimitiveType.Cube, new Vector3(0f, 0.06f, 0.10f), new Vector3(0.16f, 0.04f, 0.04f), look.Secondary);
            if (!IsNone(look.Accessory) && look.Accessory.IndexOf("bag", System.StringComparison.OrdinalIgnoreCase) >= 0)
            {
                Transform chest = FindBone(root.transform, "Chest") ?? root.transform;
                CreateAccessory(chest, "Accessory", PrimitiveType.Cube, new Vector3(0.16f, 0f, -0.08f), new Vector3(0.12f, 0.16f, 0.08f), look.Accent);
            }
        }

        private static void CreateAccessory(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 localScale, Color color)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = localScale;
            var renderer = go.GetComponent<Renderer>();
            renderer.sharedMaterial = AccessoryMaterial();
            renderer.GetPropertyBlock(ColorBlock);
            ColorBlock.SetColor("_BaseColor", color);
            ColorBlock.SetColor("_Color", color);
            renderer.SetPropertyBlock(ColorBlock);
        }

        private static bool IsNone(string value)
        {
            return string.IsNullOrEmpty(value) || value.Equals("none", System.StringComparison.OrdinalIgnoreCase);
        }

        private static void EnsureAnimator(GameObject root, CharacterCatalog catalog)
        {
            Animator animator = root.GetComponent<Animator>();
            if (animator == null)
                animator = root.GetComponentInChildren<Animator>();
            if (animator == null)
                animator = root.AddComponent<Animator>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            if (catalog.locomotionController != null)
                animator.runtimeAnimatorController = catalog.locomotionController;
        }

        private static ModularCharacterSource FindModular(CharacterCatalog catalog, string id)
        {
            if (catalog.modularSources == null || string.IsNullOrEmpty(id))
                return null;
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                if (catalog.modularSources[i] != null && catalog.modularSources[i].id == id)
                    return catalog.modularSources[i];
            }
            return null;
        }

        private static CompleteCharacterSource FindComplete(CharacterCatalog catalog, string id)
        {
            if (catalog.completeSources == null || string.IsNullOrEmpty(id))
                return null;
            for (int i = 0; i < catalog.completeSources.Length; i++)
            {
                if (catalog.completeSources[i] != null && catalog.completeSources[i].id == id)
                    return catalog.completeSources[i];
            }
            return null;
        }

        private static ModularCharacterSource FirstModular(CharacterCatalog catalog, CharacterGender gender)
        {
            if (catalog.modularSources == null)
                return null;
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source != null && source.model != null && source.gender == gender)
                    return source;
            }
            return null;
        }
    }
}
