namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Equipment slots for the Vegas wardrobe pack. Hair is separate from hats so a
    /// fedora can hide a pompadour without deleting the hair choice.
    /// </summary>
    public enum WardrobeSlot
    {
        Hair = 0,
        Top = 1,
        Bottom = 2,
        Shoes = 3,
        Hat = 4,
        Eyewear = 5,
        Accessory = 6,
        FullBody = 7
    }

    public enum WardrobeGenderFit
    {
        Any = 0,
        Male = 1,
        Female = 2
    }

    public enum WardrobeAttachMode
    {
        SingleBone = 0,
        PairFeet = 1,
        PairHands = 2
    }
}
