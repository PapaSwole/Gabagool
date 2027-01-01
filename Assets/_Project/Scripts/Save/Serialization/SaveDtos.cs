using System;

namespace Gabagool.Save
{
    /// <summary>
    /// Root save document. Arrays only — Unity JsonUtility cannot serialize Dictionary.
    /// Steam IDs are strings because JsonUtility historically mishandles ulong.
    /// </summary>
    [Serializable]
    public class SaveFileDto
    {
        public int formatVersion = SaveFormat.CurrentVersion;
        public SaveSlotMetadataDto metadata = new SaveSlotMetadataDto();
        public SaveBlobDto[] blobs = Array.Empty<SaveBlobDto>();
        public PlayerCompanyBindingDto[] players = Array.Empty<PlayerCompanyBindingDto>();
    }

    [Serializable]
    public class SaveSlotMetadataDto
    {
        public string slotId = string.Empty;
        public string displayName = string.Empty;
        public string savedAtUtc = string.Empty;
        public float playTimeSeconds;
        public string[] playerCompanyNames = Array.Empty<string>();
        public string sceneName = string.Empty;
        public int connectedPlayerCount;
    }

    [Serializable]
    public class SaveBlobDto
    {
        public string key = string.Empty;
        public string json = "{}";
    }

    [Serializable]
    public class PlayerCompanyBindingDto
    {
        public int companyId;
        public string companyName = string.Empty;
        public string steamId = string.Empty;
        public int joinOrder;
        public int slotIndex;
        public string clientId = string.Empty;
    }

    [Serializable]
    public class SessionPlayersSaveDto
    {
        public PlayerCompanyBindingDto[] players = Array.Empty<PlayerCompanyBindingDto>();
    }

    [Serializable]
    public class SessionClockSaveDto
    {
        public float playTimeSeconds;
    }

    [Serializable]
    public class SaveConfigDto
    {
        public bool autosaveEnabled = true;
        public float autosaveIntervalMinutes = 5f;
        public string quicksaveSlotId = SaveFormat.QuicksaveSlotId;
        public string autosaveSlotId = SaveFormat.AutosaveSlotId;
        public string defaultDisplayName = "Gabagool Session";
    }

    [Serializable]
    public class DebugTestSaveDto
    {
        public int tickCount;
        public string note = string.Empty;
        public float capturedPlayTimeSeconds;
    }
}
