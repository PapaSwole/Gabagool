using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Builds a bespoke CharacterAppearance from story-cast JSON, using the
    /// existing modular/complete character library.
    /// </summary>
    public static class StoryCastAppearance
    {
        public static CharacterAppearance Build(StoryCastCharacter source)
        {
            var look = new CharacterAppearance();
            if (source == null)
                return look;

            look.Seed = CharacterSeed.HashString(source.id ?? source.displayName ?? "cast", 41);
            look.Gender = string.Equals(source.gender, "Female", System.StringComparison.OrdinalIgnoreCase)
                ? CharacterGender.Female
                : CharacterGender.Male;
            look.BodyType = string.IsNullOrEmpty(source.bodyType) ? "average" : source.bodyType;
            look.UseCompleteOutfit = source.useCompleteOutfit && !string.IsNullOrEmpty(source.completeSourceId);
            look.CompleteSourceId = source.completeSourceId;
            look.HeadSourceId = source.headSourceId;
            look.BodySourceId = source.bodySourceId;
            look.LegsSourceId = source.legsSourceId;
            look.FeetSourceId = source.feetSourceId;
            look.Skin = ParseHex(source.skinHex, new Color(0.80f, 0.58f, 0.40f));
            look.Hair = ParseHex(source.hairHex, new Color(0.12f, 0.08f, 0.06f));
            look.Primary = ParseHex(source.primaryHex, new Color(0.25f, 0.38f, 0.62f));
            look.Secondary = ParseHex(source.secondaryHex, new Color(0.18f, 0.18f, 0.20f));
            look.Accent = ParseHex(source.accentHex, new Color(0.83f, 0.69f, 0.22f));
            look.HairStyle = source.hairStyle;
            look.FacialHair = string.IsNullOrEmpty(source.facialHair) ? "none" : source.facialHair;
            look.Headwear = string.IsNullOrEmpty(source.headwear) ? "none" : source.headwear;
            look.Eyewear = string.IsNullOrEmpty(source.eyewear) ? "none" : source.eyewear;
            look.Accessory = string.IsNullOrEmpty(source.accessory) ? "none" : source.accessory;
            look.DisplayName = source.displayName;
            look.Tagline = source.role;
            look.Barks = source.signatureLines;
            look.ArchetypeId = "story_cast";
            look.HeightScale = source.heightScale > 0.1f ? source.heightScale : ScaleHeight(look.BodyType);
            look.WidthScale = source.widthScale > 0.1f ? source.widthScale : ScaleWidth(look.BodyType);
            return look;
        }

        public static GameObject BuildVisual(StoryCastCharacter source, Transform parent)
        {
            CharacterAppearance look = Build(source);
            CharacterCatalog catalog = CharacterCatalog.Load();
            GameObject visual = null;
            if (catalog != null)
                visual = CharacterModularAssembler.Build(look, catalog, parent);

            if (visual == null)
                visual = BuildFallback(look, parent);

            if (visual != null)
            {
                visual.name = "StoryCastVisual_" + (source != null ? source.id : "unknown");
                Animator animator = visual.GetComponent<Animator>() ?? visual.GetComponentInChildren<Animator>();
                var locomotion = visual.GetComponent<CharacterLocomotionAnimator>();
                if (locomotion == null)
                    locomotion = visual.AddComponent<CharacterLocomotionAnimator>();
                locomotion.Bind(animator, catalog);
            }

            return visual;
        }

        private static GameObject BuildFallback(CharacterAppearance look, Transform parent)
        {
            GameObject root = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            root.name = "StoryCastFallback";
            Object.Destroy(root.GetComponent<Collider>());
            root.transform.SetParent(parent, false);
            root.transform.localPosition = new Vector3(0f, look.HeightScale, 0f);
            root.transform.localRotation = Quaternion.identity;
            root.transform.localScale = new Vector3(0.7f * look.WidthScale, look.HeightScale, 0.7f * look.WidthScale);

            Shader shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
            var material = new Material(shader) { name = "M_StoryCastFallback" };
            material.SetColor("_BaseColor", look.Primary);
            material.SetColor("_Color", look.Primary);
            root.GetComponent<Renderer>().sharedMaterial = material;
            return root;
        }

        private static Color ParseHex(string hex, Color fallback)
        {
            return CharacterSeed.ParseHex(hex, fallback);
        }

        private static float ScaleHeight(string bodyType)
        {
            switch (bodyType)
            {
                case "short": return 0.94f;
                case "tall": return 1.05f;
                case "heavy": return 0.98f;
                case "muscular": return 1.02f;
                default: return 1f;
            }
        }

        private static float ScaleWidth(string bodyType)
        {
            switch (bodyType)
            {
                case "slim": return 0.92f;
                case "tall": return 0.98f;
                case "heavy": return 1.10f;
                case "muscular": return 1.06f;
                default: return 1f;
            }
        }
    }
}
