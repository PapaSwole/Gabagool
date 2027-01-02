using System;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// JSON / runtime form of a wardrobe item. Field names match
    /// <see cref="WardrobeItem"/> so the character creator can copy either shape.
    /// </summary>
    [Serializable]
    public class WardrobeItemRecord
    {
        public string id;
        public string displayName;
        public string slot = "Top";
        public int price = 25;
        public string meshId;
        public string meshResource;
        public string attachBone = "Chest";
        public string attachBoneAlt;
        public string attachMode = "SingleBone";
        public float[] localPosition = new float[] { 0f, 0f, 0f };
        public float[] localEuler = new float[] { 0f, 0f, 0f };
        public float[] localScale = new float[] { 1f, 1f, 1f };
        public string genderFit = "Any";
        public bool hidesHair;
        public bool hidesFacialHair;
        public WardrobeTintChannel[] tintChannels;
        public string[] tags;
        public string[] rosterAliases;
        public string description;

        public WardrobeSlot SlotEnum
        {
            get { return ParseSlot(slot); }
        }

        public WardrobeGenderFit GenderEnum
        {
            get { return ParseGender(genderFit); }
        }

        public WardrobeAttachMode AttachModeEnum
        {
            get { return ParseAttach(attachMode); }
        }

        public Vector3 LocalPosition
        {
            get { return ToVector(localPosition, Vector3.zero); }
        }

        public Vector3 LocalEuler
        {
            get { return ToVector(localEuler, Vector3.zero); }
        }

        public Vector3 LocalScale
        {
            get { return ToVector(localScale, Vector3.one); }
        }

        public static WardrobeSlot ParseSlot(string value)
        {
            WardrobeSlot parsed;
            if (!string.IsNullOrEmpty(value) && Enum.TryParse(value, true, out parsed))
                return parsed;
            return WardrobeSlot.Top;
        }

        public static WardrobeGenderFit ParseGender(string value)
        {
            WardrobeGenderFit parsed;
            if (!string.IsNullOrEmpty(value) && Enum.TryParse(value, true, out parsed))
                return parsed;
            return WardrobeGenderFit.Any;
        }

        public static WardrobeAttachMode ParseAttach(string value)
        {
            WardrobeAttachMode parsed;
            if (!string.IsNullOrEmpty(value) && Enum.TryParse(value, true, out parsed))
                return parsed;
            return WardrobeAttachMode.SingleBone;
        }

        public static Vector3 ToVector(float[] values, Vector3 fallback)
        {
            if (values == null || values.Length < 3)
                return fallback;
            return new Vector3(values[0], values[1], values[2]);
        }
    }

    [Serializable]
    public class WardrobeRegistryFile
    {
        public int schemaVersion = 1;
        public string schemaName = "Gabagool.WardrobeItem";
        public string rig = "Quaternius Ultimate Modular Men/Women (CharacterArmature)";
        public string units = "meters, Unity Y-up, +Z forward, authored against Head/Chest/Hips/Foot.L";
        public string reflectionType = "Gabagool.Characters.Wardrobe.WardrobeRegistry";
        public string resourcesPath = "GabagoolWardrobe/wardrobe_registry";
        public WardrobeItemRecord[] items;
    }

    [Serializable]
    public class WardrobeEquip
    {
        public string itemId;
        public string[] tintHex;
    }
}
