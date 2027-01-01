using UnityEngine;

namespace Gabagool.Characters
{
    public enum CharacterGender
    {
        Male = 0,
        Female = 1
    }

    [System.Serializable]
    public class ModularCharacterSource
    {
        public string id;
        public CharacterGender gender;
        public GameObject model;
        public string[] outfitTags;
    }

    [System.Serializable]
    public class CompleteCharacterSource
    {
        public string id;
        public CharacterGender gender;
        public GameObject model;
        public string[] outfitTags;
        public float importHeight = 1.8f;
    }

    [CreateAssetMenu(menuName = "Gabagool/Character Catalog", fileName = "CharacterCatalog")]
    public class CharacterCatalog : ScriptableObject
    {
        public ModularCharacterSource[] modularSources;
        public CompleteCharacterSource[] completeSources;
        public AnimationClip idleClip;
        public AnimationClip walkClip;
        public AnimationClip runClip;
        public AnimationClip sprintClip;
        public AnimationClip jumpStartClip;
        public AnimationClip jumpLoopClip;
        public AnimationClip jumpLandClip;
        public RuntimeAnimatorController locomotionController;
        public TextAsset rosterJson;
        public float targetHeight = 1.8f;

        public static CharacterCatalog Load()
        {
            return Resources.Load<CharacterCatalog>("GabagoolCharacters/CharacterCatalog");
        }
    }
}
