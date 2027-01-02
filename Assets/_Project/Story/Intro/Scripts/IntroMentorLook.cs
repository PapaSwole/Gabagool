using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Bespoke Uncle Sal look built from the existing character catalog parts.
    /// </summary>
    public static class IntroMentorLook
    {
        public static CharacterAppearance Build()
        {
            var look = new CharacterAppearance
            {
                Seed = 0x5A1CAB01,
                Gender = CharacterGender.Male,
                BodyType = "heavy",
                UseCompleteOutfit = true,
                CompleteSourceId = "OldClassy_Male",
                HeadSourceId = "men_suit",
                BodySourceId = "men_suit",
                LegsSourceId = "men_suit",
                FeetSourceId = "men_casual2",
                Skin = new Color(0.86f, 0.68f, 0.52f),
                Hair = new Color(0.78f, 0.76f, 0.72f),
                Primary = new Color(0.18f, 0.16f, 0.20f),
                Secondary = new Color(0.42f, 0.12f, 0.14f),
                Accent = new Color(0.86f, 0.70f, 0.22f),
                HairStyle = "slicked back",
                FacialHair = "mustache",
                Headwear = "fedora",
                Eyewear = "none",
                Accessory = "gold chain",
                DisplayName = IntroTutorialIds.MentorName,
                Tagline = "Downtown uncle, full of advice and gravy.",
                HeightScale = 0.97f,
                WidthScale = 1.12f
            };
            return look;
        }

        public static void ApplyCatalogFallbacks(CharacterAppearance look, CharacterCatalog catalog)
        {
            if (look == null || catalog == null)
                return;

            if (HasComplete(catalog, look.CompleteSourceId))
                return;

            look.UseCompleteOutfit = HasComplete(catalog, "Suit_Male");
            if (look.UseCompleteOutfit)
            {
                look.CompleteSourceId = "Suit_Male";
                return;
            }

            look.UseCompleteOutfit = false;
            if (!HasModular(catalog, look.BodySourceId))
            {
                look.HeadSourceId = FirstModularId(catalog, "men_casual");
                look.BodySourceId = FirstModularId(catalog, "men_suit");
                look.LegsSourceId = look.BodySourceId;
                look.FeetSourceId = FirstModularId(catalog, "men_casual2");
            }
        }

        public static void DressFallbackCapsule(Transform parent)
        {
            if (parent.Find("FallbackBody") != null)
                return;

            GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "FallbackBody";
            Object.Destroy(body.GetComponent<Collider>());
            body.transform.SetParent(parent, false);
            body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            body.transform.localScale = new Vector3(0.7f, 0.9f, 0.55f);
            Tint(body, new Color(0.22f, 0.18f, 0.16f));

            GameObject head = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            head.name = "FallbackHead";
            Object.Destroy(head.GetComponent<Collider>());
            head.transform.SetParent(parent, false);
            head.transform.localPosition = new Vector3(0f, 1.72f, 0f);
            head.transform.localScale = Vector3.one * 0.38f;
            Tint(head, new Color(0.86f, 0.68f, 0.52f));
        }

        public static void AttachSignatureProps(Transform visualRoot)
        {
            if (visualRoot == null)
                return;

            Transform head = FindBone(visualRoot, "Head") ?? visualRoot;
            if (head.Find("SalMustache") == null)
            {
                CreateProp(head, "SalMustache", PrimitiveType.Cube,
                    new Vector3(0f, 0.02f, 0.11f), new Vector3(0.12f, 0.025f, 0.03f),
                    new Color(0.72f, 0.70f, 0.66f));
            }

            Transform chest = FindBone(visualRoot, "Chest") ?? visualRoot;
            if (chest.Find("SalChain") == null)
            {
                CreateProp(chest, "SalChain", PrimitiveType.Cylinder,
                    new Vector3(0f, 0.08f, 0.10f), new Vector3(0.16f, 0.012f, 0.16f),
                    new Color(0.90f, 0.74f, 0.22f));
            }
        }

        private static bool HasComplete(CharacterCatalog catalog, string id)
        {
            if (catalog.completeSources == null || string.IsNullOrEmpty(id))
                return false;
            for (int i = 0; i < catalog.completeSources.Length; i++)
            {
                CompleteCharacterSource source = catalog.completeSources[i];
                if (source != null && source.model != null && source.id == id)
                    return true;
            }

            return false;
        }

        private static bool HasModular(CharacterCatalog catalog, string id)
        {
            if (catalog.modularSources == null || string.IsNullOrEmpty(id))
                return false;
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source != null && source.model != null && source.id == id)
                    return true;
            }

            return false;
        }

        private static string FirstModularId(CharacterCatalog catalog, string preferred)
        {
            if (HasModular(catalog, preferred))
                return preferred;
            if (catalog.modularSources == null)
                return preferred;
            for (int i = 0; i < catalog.modularSources.Length; i++)
            {
                ModularCharacterSource source = catalog.modularSources[i];
                if (source != null && source.model != null && source.gender == CharacterGender.Male)
                    return source.id;
            }

            return preferred;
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

        private static void CreateProp(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 localScale, Color color)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = type == PrimitiveType.Cylinder
                ? Quaternion.Euler(90f, 0f, 0f)
                : Quaternion.identity;
            go.transform.localScale = localScale;
            Tint(go, color);
        }

        private static void Tint(GameObject go, Color color)
        {
            var renderer = go.GetComponent<Renderer>();
            if (renderer == null)
                return;
            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var material = new Material(shader);
            if (material.HasProperty("_BaseColor"))
                material.SetColor("_BaseColor", color);
            if (material.HasProperty("_Color"))
                material.SetColor("_Color", color);
            renderer.sharedMaterial = material;
        }
    }
}
