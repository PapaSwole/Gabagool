#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace Gabagool.Story.Cast.Editor
{
    public static class StoryCastValidate
    {
        [MenuItem("Gabagool/Validate Story Cast")]
        public static void ValidateMenu()
        {
            string report = Validate();
            Debug.Log(report);
            EditorUtility.DisplayDialog("Story Cast", report, "OK");
        }

        public static string Validate()
        {
            string castJson = System.IO.File.ReadAllText(StoryCastCatalog.CastAssetPath);
            string questJson = System.IO.File.ReadAllText(StoryCastCatalog.QuestAssetPath);
            StoryCastCharacter[] cast = StoryCastCatalog.ParseCast(castJson);
            StoryQuestlineFile quest = StoryCastCatalog.ParseQuestline(questJson);

            int errors = 0;
            if (cast.Length != 10)
                errors++;
            if (quest.beats == null || quest.beats.Length < 8 || quest.beats.Length > 12)
                errors++;

            var ids = new System.Collections.Generic.HashSet<string>();
            for (int i = 0; i < cast.Length; i++)
            {
                StoryCastCharacter c = cast[i];
                if (c == null || string.IsNullOrEmpty(c.id) || !ids.Add(c.id))
                    errors++;
                if (c.signatureLines == null || c.signatureLines.Length < 3)
                    errors++;
                if (string.IsNullOrEmpty(c.backstory) || string.IsNullOrEmpty(c.personality))
                    errors++;
            }

            if (quest.beats != null)
            {
                for (int i = 0; i < quest.beats.Length; i++)
                {
                    StoryQuestBeat beat = quest.beats[i];
                    if (beat == null || !ids.Contains(beat.characterId))
                        errors++;
                }
            }

            return errors == 0
                ? "Story cast valid: " + cast.Length + " characters, " + quest.beats.Length + " beats."
                : "Story cast validation failed with " + errors + " issue(s).";
        }
    }
}
#endif
