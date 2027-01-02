using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Adds readable human faces, hair, hands, and clothing layers on top of the player body.
    /// </summary>
    public static class PlayerHumanDetailer
    {
        public static void Apply(GameObject visual, CharacterAppearance look)
        {
            if (visual == null || look == null || !look.PlayerDetailed)
                return;

            Transform root = visual.transform;
            Transform head = FindBone(visual, HumanBodyBones.Head, "Head");
            Transform chest = FindBone(visual, HumanBodyBones.Chest, "Chest") ?? FindBone(visual, HumanBodyBones.Spine, "Spine");
            Transform hips = FindBone(visual, HumanBodyBones.Hips, "Hips");
            Transform leftHand = FindBone(visual, HumanBodyBones.LeftHand, "LeftHand");
            Transform rightHand = FindBone(visual, HumanBodyBones.RightHand, "RightHand");
            Transform leftFoot = FindBone(visual, HumanBodyBones.LeftFoot, "LeftFoot");
            Transform rightFoot = FindBone(visual, HumanBodyBones.RightFoot, "RightFoot");
            Transform neck = FindBone(visual, HumanBodyBones.Neck, "Neck") ?? head;

            HideExistingHair(visual);
            ClearOldDetails(root);

            if (head != null)
            {
                BuildFace(head, look);
                BuildHair(head, look);
                BuildFacialHair(head, look);
                BuildHat(head, look);
                BuildEyewear(head, look);
            }

            BuildHands(leftHand, look, true);
            BuildHands(rightHand, look, false);
            BuildClothing(chest, hips, look);
            BuildShoes(leftFoot, rightFoot, look);
            BuildAccessory(neck, chest, look);
            ApplyBodyBones(visual, look);
        }

        private static void ClearOldDetails(Transform root)
        {
            var doomed = new System.Collections.Generic.List<GameObject>();
            CollectPrefixed(root, "PD_", doomed);
            for (int i = 0; i < doomed.Count; i++)
            {
                if (doomed[i] != null)
                    Object.Destroy(doomed[i]);
            }
        }

        private static void CollectPrefixed(Transform t, string prefix, System.Collections.Generic.List<GameObject> list)
        {
            if (t.name.StartsWith(prefix))
            {
                list.Add(t.gameObject);
                return;
            }

            for (int i = 0; i < t.childCount; i++)
                CollectPrefixed(t.GetChild(i), prefix, list);
        }

        private static void HideExistingHair(GameObject visual)
        {
            var renderers = visual.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                string n = renderers[i].name;
                if (n.IndexOf("Hair", System.StringComparison.OrdinalIgnoreCase) >= 0 ||
                    n.IndexOf("Moustache", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    renderers[i].enabled = false;
            }
        }

        private static void BuildFace(Transform head, CharacterAppearance look)
        {
            int face = look.FaceIndex;
            float eyeSpread = face == 4 ? 0.048f : face == 3 ? 0.034f : 0.040f;
            float eyeY = face == 5 ? 0.055f : 0.062f;
            float eyeZ = 0.092f;
            float eyeW = face == 2 ? 0.038f : 0.034f;
            Color white = new Color(0.95f, 0.94f, 0.92f);
            Color iris = face == 1 ? new Color(0.18f, 0.28f, 0.22f) : new Color(0.22f, 0.16f, 0.10f);
            Color pupil = new Color(0.05f, 0.04f, 0.04f);
            Color brow = look.Hair * 0.85f;
            Color lip = Color.Lerp(look.Skin, new Color(0.55f, 0.22f, 0.22f), 0.45f);

            MakeEye(head, "PD_EyeL", new Vector3(-eyeSpread, eyeY, eyeZ), eyeW, white, iris, pupil);
            MakeEye(head, "PD_EyeR", new Vector3(eyeSpread, eyeY, eyeZ), eyeW, white, iris, pupil);

            float browTilt = face == 1 ? 12f : face == 5 ? -6f : 4f;
            CharacterMeshFactory.Primitive(head, "PD_BrowL", PrimitiveType.Cube, new Vector3(-eyeSpread, eyeY + 0.028f, eyeZ + 0.004f), new Vector3(0.046f, 0.008f, 0.012f), brow, new Vector3(0f, 0f, browTilt));
            CharacterMeshFactory.Primitive(head, "PD_BrowR", PrimitiveType.Cube, new Vector3(eyeSpread, eyeY + 0.028f, eyeZ + 0.004f), new Vector3(0.046f, 0.008f, 0.012f), brow, new Vector3(0f, 0f, -browTilt));

            float noseW = face == 4 ? 0.028f : 0.022f;
            CharacterMeshFactory.Primitive(head, "PD_Nose", PrimitiveType.Cube, new Vector3(0f, 0.038f, 0.108f), new Vector3(noseW, 0.036f, 0.028f), Color.Lerp(look.Skin, Color.black, 0.08f));

            float mouthW = face == 2 ? 0.055f : 0.046f;
            CharacterMeshFactory.Primitive(head, "PD_Mouth", PrimitiveType.Cube, new Vector3(0f, 0.012f, 0.100f), new Vector3(mouthW, 0.010f, 0.012f), lip);
            CharacterMeshFactory.Primitive(head, "PD_Lip", PrimitiveType.Cube, new Vector3(0f, 0.004f, 0.098f), new Vector3(mouthW * 0.9f, 0.008f, 0.010f), Color.Lerp(lip, look.Skin, 0.25f));

            CharacterMeshFactory.Primitive(head, "PD_EarL", PrimitiveType.Sphere, new Vector3(-0.095f, 0.05f, 0f), new Vector3(0.03f, 0.05f, 0.025f), look.Skin);
            CharacterMeshFactory.Primitive(head, "PD_EarR", PrimitiveType.Sphere, new Vector3(0.095f, 0.05f, 0f), new Vector3(0.03f, 0.05f, 0.025f), look.Skin);
        }

        private static void MakeEye(Transform head, string name, Vector3 pos, float width, Color white, Color iris, Color pupil)
        {
            CharacterMeshFactory.Primitive(head, name, PrimitiveType.Sphere, pos, new Vector3(width, width * 0.72f, 0.018f), white);
            CharacterMeshFactory.Primitive(head, name + "Iris", PrimitiveType.Sphere, pos + new Vector3(0f, 0f, 0.008f), new Vector3(width * 0.55f, width * 0.50f, 0.012f), iris);
            CharacterMeshFactory.Primitive(head, name + "Pupil", PrimitiveType.Sphere, pos + new Vector3(0f, 0f, 0.012f), new Vector3(width * 0.26f, width * 0.26f, 0.010f), pupil);
        }

        private static void BuildHair(Transform head, CharacterAppearance look)
        {
            string style = look.HairStyle ?? "short";
            Color hair = look.Hair;
            if (style == "bald")
                return;

            if (style == "buzz")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hair", PrimitiveType.Sphere, new Vector3(0f, 0.11f, -0.01f), new Vector3(0.205f, 0.12f, 0.21f), hair);
                return;
            }

            if (style == "afro")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hair", PrimitiveType.Sphere, new Vector3(0f, 0.14f, -0.01f), new Vector3(0.30f, 0.28f, 0.30f), hair);
                return;
            }

            if (style == "mohawk")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hair", PrimitiveType.Cube, new Vector3(0f, 0.16f, -0.01f), new Vector3(0.04f, 0.12f, 0.20f), hair);
                return;
            }

            CharacterMeshFactory.Primitive(head, "PD_Hair", PrimitiveType.Sphere, new Vector3(0f, 0.12f, -0.015f), new Vector3(0.22f, 0.16f, 0.23f), hair);

            if (style == "long")
                CharacterMeshFactory.Primitive(head, "PD_HairLong", PrimitiveType.Capsule, new Vector3(0f, -0.02f, -0.08f), new Vector3(0.18f, 0.16f, 0.10f), hair);
            else if (style == "ponytail")
                CharacterMeshFactory.Primitive(head, "PD_HairTail", PrimitiveType.Capsule, new Vector3(0f, 0.02f, -0.14f), new Vector3(0.07f, 0.14f, 0.07f), hair, new Vector3(55f, 0f, 0f));
            else if (style == "bun")
                CharacterMeshFactory.Primitive(head, "PD_HairBun", PrimitiveType.Sphere, new Vector3(0f, 0.16f, -0.10f), new Vector3(0.10f, 0.10f, 0.10f), hair);
            else if (style == "sidepart")
                CharacterMeshFactory.Primitive(head, "PD_HairPart", PrimitiveType.Sphere, new Vector3(-0.05f, 0.13f, 0.02f), new Vector3(0.16f, 0.08f, 0.16f), hair);
        }

        private static void BuildFacialHair(Transform head, CharacterAppearance look)
        {
            string style = look.FacialHair ?? "none";
            if (style == "none" || look.Gender == CharacterGender.Female)
                return;

            Color hair = look.Hair;
            if (style == "stubble")
            {
                CharacterMeshFactory.Primitive(head, "PD_Stubble", PrimitiveType.Sphere, new Vector3(0f, 0.02f, 0.07f), new Vector3(0.14f, 0.08f, 0.08f), Color.Lerp(look.Skin, hair, 0.35f));
                return;
            }

            if (style == "mustache" || style == "goatee" || style == "beard")
                CharacterMeshFactory.Primitive(head, "PD_Mustache", PrimitiveType.Cube, new Vector3(0f, 0.022f, 0.108f), new Vector3(0.07f, 0.012f, 0.016f), hair);
            if (style == "goatee" || style == "beard")
                CharacterMeshFactory.Primitive(head, "PD_Goatee", PrimitiveType.Cube, new Vector3(0f, -0.01f, 0.09f), new Vector3(0.04f, 0.04f, 0.03f), hair);
            if (style == "beard")
                CharacterMeshFactory.Primitive(head, "PD_Beard", PrimitiveType.Sphere, new Vector3(0f, 0.01f, 0.05f), new Vector3(0.16f, 0.10f, 0.10f), hair);
        }

        private static void BuildHat(Transform head, CharacterAppearance look)
        {
            string hat = look.Headwear ?? "none";
            if (hat == "none")
                return;

            Color color = look.HasCompanyTint ? Color.Lerp(look.Accent, look.CompanyTint, 0.45f) : look.Accent;
            if (hat == "cap")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hat", PrimitiveType.Sphere, new Vector3(0f, 0.14f, 0f), new Vector3(0.22f, 0.10f, 0.22f), color);
                CharacterMeshFactory.Primitive(head, "PD_HatBrim", PrimitiveType.Cube, new Vector3(0f, 0.11f, 0.10f), new Vector3(0.16f, 0.012f, 0.10f), color);
            }
            else if (hat == "fedora")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hat", PrimitiveType.Cylinder, new Vector3(0f, 0.16f, 0f), new Vector3(0.18f, 0.05f, 0.18f), color);
                CharacterMeshFactory.Primitive(head, "PD_HatBrim", PrimitiveType.Cylinder, new Vector3(0f, 0.12f, 0f), new Vector3(0.28f, 0.01f, 0.28f), color);
            }
            else if (hat == "cowboy")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hat", PrimitiveType.Cylinder, new Vector3(0f, 0.17f, 0f), new Vector3(0.16f, 0.06f, 0.16f), color);
                CharacterMeshFactory.Primitive(head, "PD_HatBrim", PrimitiveType.Cylinder, new Vector3(0f, 0.12f, 0f), new Vector3(0.34f, 0.012f, 0.30f), color);
            }
            else if (hat == "beanie")
            {
                CharacterMeshFactory.Primitive(head, "PD_Hat", PrimitiveType.Sphere, new Vector3(0f, 0.13f, -0.01f), new Vector3(0.23f, 0.16f, 0.23f), color);
            }
        }

        private static void BuildEyewear(Transform head, CharacterAppearance look)
        {
            string glasses = look.Eyewear ?? "none";
            if (glasses == "none")
                return;

            Color frame = glasses == "sunglasses" || glasses == "aviators"
                ? new Color(0.08f, 0.08f, 0.09f)
                : new Color(0.25f, 0.22f, 0.18f);
            Color lens = glasses == "glasses"
                ? new Color(0.55f, 0.70f, 0.80f, 1f)
                : new Color(0.08f, 0.10f, 0.12f);
            float w = glasses == "aviators" ? 0.055f : 0.048f;
            CharacterMeshFactory.Primitive(head, "PD_LensL", PrimitiveType.Cube, new Vector3(-0.040f, 0.062f, 0.108f), new Vector3(w, 0.028f, 0.012f), lens);
            CharacterMeshFactory.Primitive(head, "PD_LensR", PrimitiveType.Cube, new Vector3(0.040f, 0.062f, 0.108f), new Vector3(w, 0.028f, 0.012f), lens);
            CharacterMeshFactory.Primitive(head, "PD_Bridge", PrimitiveType.Cube, new Vector3(0f, 0.064f, 0.108f), new Vector3(0.03f, 0.008f, 0.010f), frame);
        }

        private static void BuildHands(Transform hand, CharacterAppearance look, bool left)
        {
            if (hand == null)
                return;

            float side = left ? -1f : 1f;
            Color skin = look.Skin;
            CharacterMeshFactory.Primitive(hand, left ? "PD_PalmL" : "PD_PalmR", PrimitiveType.Cube, new Vector3(side * 0.03f, 0f, 0.01f), new Vector3(0.07f, 0.025f, 0.08f), skin);
            for (int i = 0; i < 4; i++)
            {
                float z = -0.03f + i * 0.02f;
                CharacterMeshFactory.Primitive(hand, (left ? "PD_FingerL" : "PD_FingerR") + i, PrimitiveType.Capsule,
                    new Vector3(side * 0.075f, 0f, z), new Vector3(0.016f, 0.028f, 0.016f), skin, new Vector3(0f, 0f, 90f));
            }

            CharacterMeshFactory.Primitive(hand, left ? "PD_ThumbL" : "PD_ThumbR", PrimitiveType.Capsule,
                new Vector3(side * 0.02f, 0.01f, 0.045f), new Vector3(0.016f, 0.024f, 0.016f), skin, new Vector3(0f, 0f, 40f * side));
        }

        private static void BuildClothing(Transform chest, Transform hips, CharacterAppearance look)
        {
            Color top = look.HasCompanyTint ? Color.Lerp(look.Primary, look.CompanyTint, 0.62f) : look.Primary;
            Color bottom = look.Secondary;
            string topName = PlayerLookCatalog.NameOf(PlayerLookCatalog.Tops, look.TopIndex);
            string bottomName = PlayerLookCatalog.NameOf(PlayerLookCatalog.Bottoms, look.BottomIndex);

            if (chest != null)
            {
                float bulk = topName == "hoodie" || topName == "jacket" || topName == "suit" ? 0.34f : 0.30f;
                CharacterMeshFactory.Primitive(chest, "PD_Top", PrimitiveType.Capsule, new Vector3(0f, -0.02f, 0.01f), new Vector3(bulk, 0.16f, 0.20f), top);
                if (topName == "jacket" || topName == "suit")
                {
                    CharacterMeshFactory.Primitive(chest, "PD_LapelL", PrimitiveType.Cube, new Vector3(-0.06f, 0.04f, 0.10f), new Vector3(0.06f, 0.12f, 0.02f), Color.Lerp(top, Color.black, 0.15f));
                    CharacterMeshFactory.Primitive(chest, "PD_LapelR", PrimitiveType.Cube, new Vector3(0.06f, 0.04f, 0.10f), new Vector3(0.06f, 0.12f, 0.02f), Color.Lerp(top, Color.black, 0.15f));
                }

                if (topName == "suit" || topName == "shirt")
                    CharacterMeshFactory.Primitive(chest, "PD_Collar", PrimitiveType.Cube, new Vector3(0f, 0.10f, 0.08f), new Vector3(0.12f, 0.04f, 0.04f), Color.Lerp(top, Color.white, 0.35f));

                if (look.HasCompanyTint)
                    CharacterMeshFactory.Primitive(chest, "PD_Accent", PrimitiveType.Cube, new Vector3(0f, 0.02f, 0.11f), new Vector3(0.04f, 0.10f, 0.015f), look.CompanyTint);
            }

            if (hips != null)
            {
                float length = bottomName == "shorts" ? 0.10f : bottomName == "skirt" ? 0.16f : 0.12f;
                CharacterMeshFactory.Primitive(hips, "PD_Bottom", PrimitiveType.Capsule, new Vector3(0f, -0.04f, 0f), new Vector3(0.30f, length, 0.20f), bottom);
                CharacterMeshFactory.Primitive(hips, "PD_Belt", PrimitiveType.Cylinder, new Vector3(0f, 0.04f, 0f), new Vector3(0.28f, 0.015f, 0.20f), look.HasCompanyTint ? look.CompanyTint : new Color(0.15f, 0.12f, 0.08f));
            }
        }

        private static void BuildShoes(Transform leftFoot, Transform rightFoot, CharacterAppearance look)
        {
            Color shoes = look.ShoeColor.a > 0.01f ? look.ShoeColor : look.Secondary;
            string shoe = PlayerLookCatalog.NameOf(PlayerLookCatalog.Shoes, look.ShoesIndex);
            float length = shoe == "boots" ? 0.22f : 0.18f;
            float height = shoe == "boots" ? 0.10f : 0.06f;
            if (leftFoot != null)
                CharacterMeshFactory.Primitive(leftFoot, "PD_ShoeL", PrimitiveType.Cube, new Vector3(0f, -0.02f, 0.05f), new Vector3(0.10f, height, length), shoes);
            if (rightFoot != null)
                CharacterMeshFactory.Primitive(rightFoot, "PD_ShoeR", PrimitiveType.Cube, new Vector3(0f, -0.02f, 0.05f), new Vector3(0.10f, height, length), shoes);
        }

        private static void BuildAccessory(Transform neck, Transform chest, CharacterAppearance look)
        {
            string accessory = look.Accessory ?? "none";
            Color gold = look.HasCompanyTint ? look.CompanyTint : new Color(0.86f, 0.70f, 0.22f);
            if (accessory.IndexOf("chain", System.StringComparison.OrdinalIgnoreCase) >= 0 && neck != null)
                CharacterMeshFactory.Primitive(neck, "PD_Chain", PrimitiveType.Cylinder, new Vector3(0f, -0.02f, 0.04f), new Vector3(0.14f, 0.012f, 0.12f), gold);
            if (accessory.IndexOf("watch", System.StringComparison.OrdinalIgnoreCase) >= 0 && chest != null)
            {
                Transform hand = FindBone(chest.root.gameObject, HumanBodyBones.LeftHand, "LeftHand");
                if (hand != null)
                    CharacterMeshFactory.Primitive(hand, "PD_Watch", PrimitiveType.Cylinder, new Vector3(-0.01f, 0.01f, 0f), new Vector3(0.04f, 0.012f, 0.04f), gold, new Vector3(0f, 0f, 90f));
            }

            if (accessory == "scarf" && neck != null)
                CharacterMeshFactory.Primitive(neck, "PD_Scarf", PrimitiveType.Cylinder, new Vector3(0f, -0.01f, 0.02f), new Vector3(0.16f, 0.03f, 0.14f), look.Accent);
        }

        private static void ApplyBodyBones(GameObject visual, CharacterAppearance look)
        {
            Transform chest = FindBone(visual, HumanBodyBones.Chest, "Chest");
            Transform hips = FindBone(visual, HumanBodyBones.Hips, "Hips");
            if (look.BodyType == "heavy")
            {
                if (chest != null) chest.localScale = new Vector3(1.12f, 1.04f, 1.12f);
                if (hips != null) hips.localScale = new Vector3(1.10f, 1.00f, 1.10f);
            }
            else if (look.BodyType == "athletic")
            {
                if (chest != null) chest.localScale = new Vector3(1.10f, 1.02f, 1.06f);
            }
            else if (look.BodyType == "slim")
            {
                if (chest != null) chest.localScale = new Vector3(0.92f, 1.00f, 0.92f);
            }
        }

        private static Transform FindBone(GameObject visual, HumanBodyBones human, string fallbackName)
        {
            Animator animator = visual.GetComponent<Animator>() ?? visual.GetComponentInChildren<Animator>();
            if (animator != null && animator.avatar != null && animator.isHuman)
            {
                Transform bone = animator.GetBoneTransform(human);
                if (bone != null)
                    return bone;
            }

            return PlayerProceduralHuman.FindNamed(visual.transform, fallbackName);
        }
    }
}
