using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// ScriptableObject wardrobe item. JSON records use the same field names so the
    /// creator can load either this asset or <see cref="WardrobeItemRecord"/>.
    /// </summary>
    [CreateAssetMenu(menuName = "Gabagool/Wardrobe Item", fileName = "WardrobeItem")]
    public class WardrobeItem : ScriptableObject
    {
        public string id;
        public string displayName;
        public WardrobeSlot slot = WardrobeSlot.Top;
        public int price = 25;
        public string meshId;
        public Mesh mesh;
        public string attachBone = "Chest";
        public string attachBoneAlt;
        public WardrobeAttachMode attachMode = WardrobeAttachMode.SingleBone;
        public Vector3 localPosition;
        public Vector3 localEuler;
        public Vector3 localScale = Vector3.one;
        public WardrobeGenderFit genderFit = WardrobeGenderFit.Any;
        public bool hidesHair;
        public bool hidesFacialHair;
        public WardrobeTintChannel[] tintChannels;
        public string[] tags;
        public string[] rosterAliases;
        [TextArea] public string description;

        public WardrobeItemRecord ToRecord()
        {
            return new WardrobeItemRecord
            {
                id = id,
                displayName = displayName,
                slot = slot.ToString(),
                price = price,
                meshId = meshId,
                attachBone = attachBone,
                attachBoneAlt = attachBoneAlt,
                attachMode = attachMode.ToString(),
                localPosition = new[] { localPosition.x, localPosition.y, localPosition.z },
                localEuler = new[] { localEuler.x, localEuler.y, localEuler.z },
                localScale = new[] { localScale.x, localScale.y, localScale.z },
                genderFit = genderFit.ToString(),
                hidesHair = hidesHair,
                hidesFacialHair = hidesFacialHair,
                tintChannels = tintChannels,
                tags = tags,
                rosterAliases = rosterAliases,
                description = description
            };
        }

        public void ApplyRecord(WardrobeItemRecord record)
        {
            if (record == null)
                return;
            id = record.id;
            displayName = record.displayName;
            slot = record.SlotEnum;
            price = record.price;
            meshId = record.meshId;
            attachBone = record.attachBone;
            attachBoneAlt = record.attachBoneAlt;
            attachMode = record.AttachModeEnum;
            localPosition = record.LocalPosition;
            localEuler = record.LocalEuler;
            localScale = record.LocalScale;
            genderFit = record.GenderEnum;
            hidesHair = record.hidesHair;
            hidesFacialHair = record.hidesFacialHair;
            tintChannels = record.tintChannels;
            tags = record.tags;
            rosterAliases = record.rosterAliases;
            description = record.description;
        }
    }
}
