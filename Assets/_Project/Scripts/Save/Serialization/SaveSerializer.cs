using System;
using UnityEngine;

namespace Gabagool.Save
{
    public static class SaveSerializer
    {
        public static string ToJson(SaveFileDto saveFile, bool prettyPrint = true)
        {
            if (saveFile == null)
                throw new ArgumentNullException(nameof(saveFile));

            saveFile.formatVersion = SaveFormat.CurrentVersion;
            if (saveFile.metadata == null)
                saveFile.metadata = new SaveSlotMetadataDto();
            if (saveFile.blobs == null)
                saveFile.blobs = Array.Empty<SaveBlobDto>();
            if (saveFile.players == null)
                saveFile.players = Array.Empty<PlayerCompanyBindingDto>();
            return JsonUtility.ToJson(saveFile, prettyPrint);
        }

        public static SaveFileDto FromJson(string json)
        {
            if (string.IsNullOrWhiteSpace(json))
                throw new ArgumentException("Save JSON is empty.", nameof(json));

            SaveFileDto saveFile = JsonUtility.FromJson<SaveFileDto>(json);
            if (saveFile == null)
                throw new InvalidOperationException("Save JSON could not be parsed.");

            return SaveMigrationPipeline.MigrateToCurrent(saveFile);
        }

        public static string ToJson<T>(T dto, bool prettyPrint = false)
        {
            return JsonUtility.ToJson(dto, prettyPrint);
        }

        public static T FromJson<T>(string json)
        {
            if (string.IsNullOrWhiteSpace(json))
                return default;
            return JsonUtility.FromJson<T>(json);
        }
    }
}
