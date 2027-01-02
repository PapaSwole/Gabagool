using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Resolved look for one person. Built from a seed, optionally constrained by a roster archetype.
    /// </summary>
    public class CharacterAppearance
    {
        public int Seed;
        public CharacterGender Gender;
        public string BodyType = "average";
        public string HeadSourceId;
        public string BodySourceId;
        public string LegsSourceId;
        public string FeetSourceId;
        public string CompleteSourceId;
        public bool UseCompleteOutfit;
        public Color Skin;
        public Color Hair;
        public Color Primary;
        public Color Secondary;
        public Color Accent;
        public Color CompanyTint;
        public bool HasCompanyTint;
        public string HairStyle;
        public string FacialHair;
        public string Headwear;
        public string Eyewear;
        public string Accessory;
        public string ArchetypeId;
        public string DisplayName;
        public string Tagline;
        public string[] Barks;
        public float HeightScale = 1f;
        public float WidthScale = 1f;
        public int FaceIndex;
        public int TopIndex;
        public int BottomIndex;
        public int ShoesIndex;
        public Color ShoeColor = Color.black;
        public bool PlayerDetailed;
    }
}
