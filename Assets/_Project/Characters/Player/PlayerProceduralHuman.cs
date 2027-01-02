using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Fallback stylized human with a humanoid bone layout when catalog models are missing.
    /// </summary>
    public static class PlayerProceduralHuman
    {
        public static GameObject Build(CharacterAppearance look, Transform parent)
        {
            if (look == null)
                return null;

            var root = new GameObject("CharacterVisual");
            root.transform.SetParent(parent, false);

            float height = 1.78f * look.HeightScale;
            float width = look.WidthScale;
            bool female = look.Gender == CharacterGender.Female;
            Color skin = look.Skin;
            Color shirt = look.HasCompanyTint ? Color.Lerp(look.Primary, look.CompanyTint, 0.55f) : look.Primary;
            Color pants = look.Secondary;
            Color shoes = look.ShoeColor.a > 0.01f ? look.ShoeColor : look.Secondary;

            Transform hips = CharacterMeshFactory.Bone(root.transform, "Hips", new Vector3(0f, height * 0.52f, 0f));
            Transform spine = CharacterMeshFactory.Bone(hips, "Spine", new Vector3(0f, height * 0.08f, 0f));
            Transform chest = CharacterMeshFactory.Bone(spine, "Chest", new Vector3(0f, height * 0.10f, 0f));
            Transform neck = CharacterMeshFactory.Bone(chest, "Neck", new Vector3(0f, height * 0.10f, 0f));
            Transform head = CharacterMeshFactory.Bone(neck, "Head", new Vector3(0f, height * 0.07f, 0f));

            Transform lShoulder = CharacterMeshFactory.Bone(chest, "LeftShoulder", new Vector3(-0.08f * width, height * 0.08f, 0f));
            Transform rShoulder = CharacterMeshFactory.Bone(chest, "RightShoulder", new Vector3(0.08f * width, height * 0.08f, 0f));
            Transform lUpperArm = CharacterMeshFactory.Bone(lShoulder, "LeftUpperArm", new Vector3(-0.12f * width, 0f, 0f));
            Transform rUpperArm = CharacterMeshFactory.Bone(rShoulder, "RightUpperArm", new Vector3(0.12f * width, 0f, 0f));
            Transform lLowerArm = CharacterMeshFactory.Bone(lUpperArm, "LeftLowerArm", new Vector3(-0.26f * width, 0f, 0f));
            Transform rLowerArm = CharacterMeshFactory.Bone(rUpperArm, "RightLowerArm", new Vector3(0.26f * width, 0f, 0f));
            Transform lHand = CharacterMeshFactory.Bone(lLowerArm, "LeftHand", new Vector3(-0.22f * width, 0f, 0f));
            Transform rHand = CharacterMeshFactory.Bone(rLowerArm, "RightHand", new Vector3(0.22f * width, 0f, 0f));

            Transform lUpperLeg = CharacterMeshFactory.Bone(hips, "LeftUpperLeg", new Vector3(-0.09f * width, 0f, 0f));
            Transform rUpperLeg = CharacterMeshFactory.Bone(hips, "RightUpperLeg", new Vector3(0.09f * width, 0f, 0f));
            Transform lLowerLeg = CharacterMeshFactory.Bone(lUpperLeg, "LeftLowerLeg", new Vector3(0f, -height * 0.24f, 0f));
            Transform rLowerLeg = CharacterMeshFactory.Bone(rUpperLeg, "RightLowerLeg", new Vector3(0f, -height * 0.24f, 0f));
            Transform lFoot = CharacterMeshFactory.Bone(lLowerLeg, "LeftFoot", new Vector3(0f, -height * 0.24f, 0.02f));
            Transform rFoot = CharacterMeshFactory.Bone(rLowerLeg, "RightFoot", new Vector3(0f, -height * 0.24f, 0.02f));

            float chestW = (female ? 0.28f : 0.32f) * width;
            CharacterMeshFactory.Primitive(hips, "PelvisMesh", PrimitiveType.Sphere, Vector3.zero, new Vector3(0.28f * width, 0.16f, 0.18f), pants);
            CharacterMeshFactory.Primitive(spine, "StomachMesh", PrimitiveType.Capsule, new Vector3(0f, 0.02f, 0f), new Vector3(chestW * 0.85f, 0.10f, 0.16f), shirt);
            CharacterMeshFactory.Primitive(chest, "ChestMesh", PrimitiveType.Capsule, new Vector3(0f, 0.02f, 0f), new Vector3(chestW, 0.12f, 0.18f), shirt);
            CharacterMeshFactory.Primitive(neck, "NeckMesh", PrimitiveType.Capsule, Vector3.zero, new Vector3(0.08f, 0.05f, 0.08f), skin);
            CharacterMeshFactory.Primitive(head, "HeadMesh", PrimitiveType.Sphere, new Vector3(0f, 0.08f, 0.01f), new Vector3(0.20f, 0.24f, 0.22f), skin);

            Limb(lUpperArm, "LeftUpperArmMesh", new Vector3(-0.13f, 0f, 0f), new Vector3(0.26f, 0.08f, 0.08f), shirt, true);
            Limb(rUpperArm, "RightUpperArmMesh", new Vector3(0.13f, 0f, 0f), new Vector3(0.26f, 0.08f, 0.08f), shirt, true);
            Limb(lLowerArm, "LeftLowerArmMesh", new Vector3(-0.11f, 0f, 0f), new Vector3(0.22f, 0.07f, 0.07f), skin, true);
            Limb(rLowerArm, "RightLowerArmMesh", new Vector3(0.11f, 0f, 0f), new Vector3(0.22f, 0.07f, 0.07f), skin, true);
            CharacterMeshFactory.Primitive(lHand, "LeftHandMesh", PrimitiveType.Cube, new Vector3(-0.04f, 0f, 0.01f), new Vector3(0.08f, 0.03f, 0.10f), skin);
            CharacterMeshFactory.Primitive(rHand, "RightHandMesh", PrimitiveType.Cube, new Vector3(0.04f, 0f, 0.01f), new Vector3(0.08f, 0.03f, 0.10f), skin);

            Limb(lUpperLeg, "LeftUpperLegMesh", new Vector3(0f, -height * 0.12f, 0f), new Vector3(0.11f * width, height * 0.24f, 0.12f), pants, false);
            Limb(rUpperLeg, "RightUpperLegMesh", new Vector3(0f, -height * 0.12f, 0f), new Vector3(0.11f * width, height * 0.24f, 0.12f), pants, false);
            Limb(lLowerLeg, "LeftLowerLegMesh", new Vector3(0f, -height * 0.12f, 0f), new Vector3(0.09f * width, height * 0.24f, 0.10f), pants, false);
            Limb(rLowerLeg, "RightLowerLegMesh", new Vector3(0f, -height * 0.12f, 0f), new Vector3(0.09f * width, height * 0.24f, 0.10f), pants, false);
            CharacterMeshFactory.Primitive(lFoot, "LeftFootMesh", PrimitiveType.Cube, new Vector3(0f, -0.02f, 0.06f), new Vector3(0.09f, 0.06f, 0.20f), shoes);
            CharacterMeshFactory.Primitive(rFoot, "RightFootMesh", PrimitiveType.Cube, new Vector3(0f, -0.02f, 0.06f), new Vector3(0.09f, 0.06f, 0.20f), shoes);

            Animator animator = root.AddComponent<Animator>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            Avatar avatar = BuildAvatar(root);
            if (avatar != null && avatar.isValid)
                animator.avatar = avatar;

            return root;
        }

        private static void Limb(Transform bone, string name, Vector3 localPos, Vector3 scale, Color color, bool alongX)
        {
            Vector3 euler = alongX ? new Vector3(0f, 0f, 90f) : Vector3.zero;
            CharacterMeshFactory.Primitive(bone, name, PrimitiveType.Capsule, localPos, scale, color, euler);
        }

        private static Avatar BuildAvatar(GameObject root)
        {
            var human = new List<HumanBone>();
            Map(human, root.transform, "Hips", HumanBodyBones.Hips);
            Map(human, root.transform, "Spine", HumanBodyBones.Spine);
            Map(human, root.transform, "Chest", HumanBodyBones.Chest);
            Map(human, root.transform, "Neck", HumanBodyBones.Neck);
            Map(human, root.transform, "Head", HumanBodyBones.Head);
            Map(human, root.transform, "LeftShoulder", HumanBodyBones.LeftShoulder);
            Map(human, root.transform, "RightShoulder", HumanBodyBones.RightShoulder);
            Map(human, root.transform, "LeftUpperArm", HumanBodyBones.LeftUpperArm);
            Map(human, root.transform, "RightUpperArm", HumanBodyBones.RightUpperArm);
            Map(human, root.transform, "LeftLowerArm", HumanBodyBones.LeftLowerArm);
            Map(human, root.transform, "RightLowerArm", HumanBodyBones.RightLowerArm);
            Map(human, root.transform, "LeftHand", HumanBodyBones.LeftHand);
            Map(human, root.transform, "RightHand", HumanBodyBones.RightHand);
            Map(human, root.transform, "LeftUpperLeg", HumanBodyBones.LeftUpperLeg);
            Map(human, root.transform, "RightUpperLeg", HumanBodyBones.RightUpperLeg);
            Map(human, root.transform, "LeftLowerLeg", HumanBodyBones.LeftLowerLeg);
            Map(human, root.transform, "RightLowerLeg", HumanBodyBones.RightLowerLeg);
            Map(human, root.transform, "LeftFoot", HumanBodyBones.LeftFoot);
            Map(human, root.transform, "RightFoot", HumanBodyBones.RightFoot);

            var skeleton = new List<SkeletonBone>();
            CollectSkeleton(root.transform, skeleton);

            var description = new HumanDescription
            {
                human = human.ToArray(),
                skeleton = skeleton.ToArray(),
                armStretch = 0.05f,
                legStretch = 0.05f,
                feetSpacing = 0f,
                upperArmTwist = 0.5f,
                lowerArmTwist = 0.5f,
                upperLegTwist = 0.5f,
                lowerLegTwist = 0.5f
            };

            try
            {
                return AvatarBuilder.BuildHumanAvatar(root, description);
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool Characters] Procedural avatar failed: " + ex.Message);
                return null;
            }
        }

        private static void Map(List<HumanBone> human, Transform root, string boneName, HumanBodyBones bone)
        {
            Transform found = FindNamed(root, boneName);
            if (found == null)
                return;
            human.Add(new HumanBone
            {
                boneName = found.name,
                humanName = HumanTrait.BoneName[(int)bone],
                limit = new HumanLimit { useDefaultValues = true }
            });
        }

        private static void CollectSkeleton(Transform t, List<SkeletonBone> skeleton)
        {
            skeleton.Add(new SkeletonBone
            {
                name = t.name,
                position = t.localPosition,
                rotation = t.localRotation,
                scale = t.localScale
            });
            for (int i = 0; i < t.childCount; i++)
                CollectSkeleton(t.GetChild(i), skeleton);
        }

        public static Transform FindNamed(Transform root, string name)
        {
            if (root.name == name)
                return root;
            for (int i = 0; i < root.childCount; i++)
            {
                Transform found = FindNamed(root.GetChild(i), name);
                if (found != null)
                    return found;
            }
            return null;
        }
    }
}
