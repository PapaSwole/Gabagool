using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Gabagool.Save
{
    /// <summary>
    /// Host-only JSON slot storage under a Saves directory.
    /// Runtime uses Application.persistentDataPath/Saves. Tests may inject a temp path.
    /// </summary>
    public sealed class SaveFileStore
    {
        public string SavesDirectory { get; }

        public SaveFileStore(string savesDirectory)
        {
            if (string.IsNullOrWhiteSpace(savesDirectory))
                throw new ArgumentException("Saves directory is required.", nameof(savesDirectory));
            SavesDirectory = savesDirectory;
        }

        public static SaveFileStore CreateDefault()
        {
            string dir = Path.Combine(Application.persistentDataPath, SaveFormat.SavesFolderName);
            return new SaveFileStore(dir);
        }

        public void EnsureDirectory()
        {
            Directory.CreateDirectory(SavesDirectory);
        }

        public string GetSlotPath(string slotId)
        {
            return Path.Combine(SavesDirectory, SaveSlotId.Sanitize(slotId) + SaveFormat.FileExtension);
        }

        public string GetConfigPath()
        {
            return Path.Combine(SavesDirectory, SaveFormat.ConfigFileName);
        }

        public void WriteSlot(SaveFileDto saveFile)
        {
            if (saveFile == null)
                throw new ArgumentNullException(nameof(saveFile));
            if (saveFile.metadata == null)
                saveFile.metadata = new SaveSlotMetadataDto();

            string slotId = SaveSlotId.Sanitize(saveFile.metadata.slotId);
            saveFile.metadata.slotId = slotId;
            EnsureDirectory();

            string path = GetSlotPath(slotId);
            string tempPath = path + ".tmp";
            string json = SaveSerializer.ToJson(saveFile, true);
            File.WriteAllText(tempPath, json);
            if (File.Exists(path))
                File.Delete(path);
            File.Move(tempPath, path);
        }

        public bool TryReadSlot(string slotId, out SaveFileDto saveFile, out string error)
        {
            saveFile = null;
            error = null;
            string path = GetSlotPath(slotId);
            if (!File.Exists(path))
            {
                error = "Save slot not found: " + SaveSlotId.Sanitize(slotId);
                return false;
            }

            try
            {
                saveFile = SaveSerializer.FromJson(File.ReadAllText(path));
                return true;
            }
            catch (Exception ex)
            {
                error = ex.Message;
                return false;
            }
        }

        public List<SaveSlotMetadataDto> ListSlots()
        {
            var slots = new List<SaveSlotMetadataDto>();
            if (!Directory.Exists(SavesDirectory))
                return slots;

            string[] files = Directory.GetFiles(SavesDirectory, "*" + SaveFormat.FileExtension);
            for (int i = 0; i < files.Length; i++)
            {
                string fileName = Path.GetFileName(files[i]);
                if (string.Equals(fileName, SaveFormat.ConfigFileName, StringComparison.OrdinalIgnoreCase))
                    continue;

                try
                {
                    SaveFileDto saveFile = SaveSerializer.FromJson(File.ReadAllText(files[i]));
                    if (saveFile.metadata == null)
                        saveFile.metadata = new SaveSlotMetadataDto();
                    if (string.IsNullOrEmpty(saveFile.metadata.slotId))
                        saveFile.metadata.slotId = Path.GetFileNameWithoutExtension(files[i]);
                    slots.Add(saveFile.metadata);
                }
                catch (Exception)
                {
                    // Skip unreadable slots so one corrupt file cannot hide the rest.
                }
            }

            slots.Sort(CompareSavedAtDescending);
            return slots;
        }

        public bool TryGetMostRecentSlotId(out string slotId)
        {
            slotId = null;
            List<SaveSlotMetadataDto> slots = ListSlots();
            if (slots.Count == 0)
                return false;
            slotId = slots[0].slotId;
            return !string.IsNullOrEmpty(slotId);
        }

        public SaveConfigDto LoadConfigOrDefault()
        {
            string path = GetConfigPath();
            if (!File.Exists(path))
                return new SaveConfigDto();

            try
            {
                SaveConfigDto config = JsonUtility.FromJson<SaveConfigDto>(File.ReadAllText(path));
                return config ?? new SaveConfigDto();
            }
            catch (Exception)
            {
                return new SaveConfigDto();
            }
        }

        public void WriteConfig(SaveConfigDto config)
        {
            EnsureDirectory();
            File.WriteAllText(GetConfigPath(), JsonUtility.ToJson(config ?? new SaveConfigDto(), true));
        }

        private static int CompareSavedAtDescending(SaveSlotMetadataDto a, SaveSlotMetadataDto b)
        {
            string left = a != null ? a.savedAtUtc : string.Empty;
            string right = b != null ? b.savedAtUtc : string.Empty;
            return string.CompareOrdinal(right, left);
        }
    }
}
