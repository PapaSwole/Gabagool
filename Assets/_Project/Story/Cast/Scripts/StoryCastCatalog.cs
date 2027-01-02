using UnityEngine;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Loads the story cast and main questline from Resources JSON.
    /// </summary>
    public static class StoryCastCatalog
    {
        public const string CastResourcesPath = "StoryCast/cast";
        public const string QuestResourcesPath = "StoryCast/questline";
        public const string CastAssetPath = "Assets/_Project/Story/Cast/Resources/StoryCast/cast.json";
        public const string QuestAssetPath = "Assets/_Project/Story/Cast/Resources/StoryCast/questline.json";

        private static StoryCastCharacter[] _characters;
        private static StoryQuestlineFile _questline;

        public static StoryCastCharacter[] Characters
        {
            get
            {
                EnsureLoaded();
                return _characters;
            }
        }

        public static StoryQuestlineFile Questline
        {
            get
            {
                EnsureLoaded();
                return _questline;
            }
        }

        public static void EnsureLoaded()
        {
            if (_characters != null && _questline != null)
                return;

            _characters = ParseCast(LoadJson(CastResourcesPath, CastAssetPath));
            _questline = ParseQuestline(LoadJson(QuestResourcesPath, QuestAssetPath));
            Debug.Log("[Gabagool StoryCast] Loaded characters=" + _characters.Length +
                      " beats=" + (_questline.beats != null ? _questline.beats.Length : 0));
        }

        public static bool TryGetCharacter(string id, out StoryCastCharacter character)
        {
            EnsureLoaded();
            character = null;
            if (string.IsNullOrEmpty(id) || _characters == null)
                return false;

            for (int i = 0; i < _characters.Length; i++)
            {
                if (_characters[i] != null && _characters[i].id == id)
                {
                    character = _characters[i];
                    return true;
                }
            }

            return false;
        }

        public static StoryCastCharacter[] ParseCast(string json)
        {
            if (string.IsNullOrEmpty(json))
                return System.Array.Empty<StoryCastCharacter>();

            StoryCastFile file = JsonUtility.FromJson<StoryCastFile>(json);
            return file != null && file.characters != null ? file.characters : System.Array.Empty<StoryCastCharacter>();
        }

        public static StoryQuestlineFile ParseQuestline(string json)
        {
            if (string.IsNullOrEmpty(json))
                return new StoryQuestlineFile { beats = System.Array.Empty<StoryQuestBeat>() };

            StoryQuestlineFile file = JsonUtility.FromJson<StoryQuestlineFile>(json);
            if (file == null)
                return new StoryQuestlineFile { beats = System.Array.Empty<StoryQuestBeat>() };
            if (file.beats == null)
                file.beats = System.Array.Empty<StoryQuestBeat>();
            return file;
        }

        private static string LoadJson(string resourcesPath, string assetPath)
        {
            TextAsset asset = Resources.Load<TextAsset>(resourcesPath);
            if (asset != null && !string.IsNullOrEmpty(asset.text))
                return asset.text;

#if UNITY_EDITOR
            if (System.IO.File.Exists(assetPath))
                return System.IO.File.ReadAllText(assetPath);
#endif
            Debug.LogWarning("[Gabagool StoryCast] Missing JSON at Resources/" + resourcesPath);
            return null;
        }
    }
}
