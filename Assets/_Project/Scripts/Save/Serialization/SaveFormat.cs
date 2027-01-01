namespace Gabagool.Save
{
    public static class SaveFormat
    {
        public const int CurrentVersion = 1;
        public const string FileExtension = ".json";
        public const string SavesFolderName = "Saves";
        public const string ConfigFileName = "save_config.json";
        public const string QuicksaveSlotId = "quicksave";
        public const string AutosaveSlotId = "autosave";
        public const string SessionPlayersKey = "session.players";
        public const string SessionClockKey = "session.clock";
        public const string DebugTestSaveableKey = "debug.testSaveable";
    }
}
