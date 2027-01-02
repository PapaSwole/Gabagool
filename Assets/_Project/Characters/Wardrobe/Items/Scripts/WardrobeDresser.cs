using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Parents wardrobe overlays onto a Quaternius modular character.
    /// Looks up bones by the pack names: Head, Chest, Hips, Neck, Foot.L, Foot.R,
    /// Hand.L, Hand.R, Pinky2.L / Pinky1.L, LowerArm.L.
    /// Safe to call even when the creator is not present.
    /// </summary>
    public static class WardrobeDresser
    {
        public const string RootName = "WardrobeRoot";
        private static readonly MaterialPropertyBlock Block = new MaterialPropertyBlock();

        public static GameObject Apply(GameObject characterRoot, WardrobeEquip[] loadout)
        {
            if (characterRoot == null)
                return null;

            Transform existing = characterRoot.transform.Find(RootName);
            if (existing != null)
                Object.Destroy(existing.gameObject);

            var root = new GameObject(RootName);
            root.transform.SetParent(characterRoot.transform, false);

            if (loadout == null)
                return root;

            bool hideHair = false;
            for (int i = 0; i < loadout.Length; i++)
            {
                WardrobeEquip equip = loadout[i];
                if (equip == null)
                    continue;
                WardrobeItemRecord item = WardrobeRegistry.Find(equip.itemId);
                if (item == null)
                    continue;
                if (item.SlotEnum == WardrobeSlot.Hat && item.hidesHair)
                    hideHair = true;
            }

            for (int i = 0; i < loadout.Length; i++)
            {
                WardrobeEquip equip = loadout[i];
                if (equip == null)
                    continue;
                WardrobeItemRecord item = WardrobeRegistry.Find(equip.itemId);
                if (item == null)
                    continue;
                if (hideHair && item.SlotEnum == WardrobeSlot.Hair)
                    continue;
                Attach(characterRoot.transform, root.transform, item, equip.tintHex);
            }

            return root;
        }

        public static GameObject Attach(Transform characterRoot, Transform wardrobeRoot, WardrobeItemRecord item, string[] tintHex)
        {
            if (characterRoot == null || item == null)
                return null;

            Mesh mesh = ResolveMesh(item);
            if (mesh == null)
                return null;

            if (item.AttachModeEnum == WardrobeAttachMode.PairFeet)
            {
                GameObject left = SpawnPiece(wardrobeRoot, item, mesh, FindBone(characterRoot, "LeftFoot", "Foot.L"), tintHex, false);
                GameObject right = SpawnPiece(wardrobeRoot, item, mesh, FindBone(characterRoot, "RightFoot", "Foot.R"), tintHex, true);
                return left != null ? left : right;
            }

            Transform bone = FindBone(characterRoot, item.attachBone, item.attachBoneAlt);
            if (bone == null)
                bone = characterRoot;
            return SpawnPiece(wardrobeRoot, item, mesh, bone, tintHex, false);
        }

        public static Transform FindBone(Transform root, string name, string alt)
        {
            Transform found = FindBone(root, name);
            if (found != null)
                return found;
            if (!string.IsNullOrEmpty(alt))
                return FindBone(root, alt);
            return null;
        }

        public static Transform FindBone(Transform root, string name)
        {
            if (root == null || string.IsNullOrEmpty(name))
                return null;

            Transform humanoid = FindHumanoidBone(root, name);
            if (humanoid != null)
                return humanoid;

            Transform named = FindNamed(root, name);
            if (named != null)
                return named;

            string[] aliases = AliasesFor(name);
            for (int i = 0; i < aliases.Length; i++)
            {
                named = FindNamed(root, aliases[i]);
                if (named != null)
                    return named;
            }
            return null;
        }

        private static Transform FindNamed(Transform root, string name)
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

        private static Transform FindHumanoidBone(Transform root, string name)
        {
            Animator animator = root.GetComponent<Animator>() ?? root.GetComponentInChildren<Animator>();
            if (animator == null || animator.avatar == null || !animator.isHuman)
                return null;

            HumanBodyBones bone;
            if (!TryHumanBone(name, out bone))
                return null;
            return animator.GetBoneTransform(bone);
        }

        private static bool TryHumanBone(string name, out HumanBodyBones bone)
        {
            switch (name)
            {
                case "Head": bone = HumanBodyBones.Head; return true;
                case "Chest": bone = HumanBodyBones.Chest; return true;
                case "Hips": bone = HumanBodyBones.Hips; return true;
                case "Neck": bone = HumanBodyBones.Neck; return true;
                case "Torso": bone = HumanBodyBones.Spine; return true;
                case "Foot.L":
                case "LeftFoot": bone = HumanBodyBones.LeftFoot; return true;
                case "Foot.R":
                case "RightFoot": bone = HumanBodyBones.RightFoot; return true;
                case "Hand.L":
                case "LeftHand": bone = HumanBodyBones.LeftHand; return true;
                case "Hand.R":
                case "RightHand": bone = HumanBodyBones.RightHand; return true;
                case "LowerArm.L":
                case "LeftLowerArm": bone = HumanBodyBones.LeftLowerArm; return true;
                case "LowerArm.R":
                case "RightLowerArm": bone = HumanBodyBones.RightLowerArm; return true;
                default:
                    bone = HumanBodyBones.Hips;
                    return false;
            }
        }

        private static string[] AliasesFor(string name)
        {
            switch (name)
            {
                case "Foot.L": return new[] { "LeftFoot" };
                case "Foot.R": return new[] { "RightFoot" };
                case "Hand.L": return new[] { "LeftHand" };
                case "Hand.R": return new[] { "RightHand" };
                case "LowerArm.L": return new[] { "LeftLowerArm" };
                case "LowerArm.R": return new[] { "RightLowerArm" };
                case "LeftFoot": return new[] { "Foot.L" };
                case "RightFoot": return new[] { "Foot.R" };
                case "Pinky2.L": return new[] { "Pinky1.L", "LeftHand", "Hand.L" };
                case "Pinky1.L": return new[] { "Pinky2.L", "LeftHand", "Hand.L" };
                default: return System.Array.Empty<string>();
            }
        }

        private static Mesh ResolveMesh(WardrobeItemRecord item)
        {
            if (!string.IsNullOrEmpty(item.meshResource))
            {
                Mesh loaded = Resources.Load<Mesh>(item.meshResource);
                if (loaded != null)
                    return loaded;
            }

            return WardrobeMeshFactory.GetOrBuild(item.meshId);
        }

        private static GameObject SpawnPiece(Transform wardrobeRoot, WardrobeItemRecord item, Mesh mesh, Transform bone, string[] tintHex, bool mirrorX)
        {
            if (bone == null)
                return null;

            var go = new GameObject("Wardrobe_" + item.id + (mirrorX ? "_R" : string.Empty));
            go.transform.SetParent(bone, false);
            Vector3 pos = item.LocalPosition;
            Vector3 scale = item.LocalScale;
            if (mirrorX)
            {
                pos.x = -pos.x;
                scale.x = -Mathf.Abs(scale.x);
            }
            go.transform.localPosition = pos;
            go.transform.localRotation = Quaternion.Euler(item.LocalEuler);
            go.transform.localScale = scale;

            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = WardrobeMaterials.ForItem(item);
            ApplyTints(renderer, item, tintHex);

            if (wardrobeRoot != null)
            {
                // Keep a lookup handle without breaking bone parenting.
                var marker = go.AddComponent<WardrobePieceMarker>();
                marker.itemId = item.id;
                marker.slot = item.slot;
            }

            return go;
        }

        private static void ApplyTints(Renderer renderer, WardrobeItemRecord item, string[] tintHex)
        {
            if (item.tintChannels == null)
                return;
            for (int i = 0; i < item.tintChannels.Length; i++)
            {
                WardrobeTintChannel channel = item.tintChannels[i];
                if (channel == null)
                    continue;
                Color color = channel.DefaultColor;
                if (tintHex != null && i < tintHex.Length && !string.IsNullOrEmpty(tintHex[i]))
                    color = WardrobeTint.ParseHex(tintHex[i], color);
                WardrobeTint.Apply(renderer, channel.submesh, color, Block);
            }
        }
    }

    public class WardrobePieceMarker : MonoBehaviour
    {
        public string itemId;
        public string slot;
    }
}
