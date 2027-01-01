using System;
using System.Collections.Generic;

namespace Gabagool.Save
{
    public static class SaveMigrationPipeline
    {
        private static readonly List<ISaveMigrator> Migrators = new List<ISaveMigrator>();
        private static bool _defaultsRegistered;

        public static void Register(ISaveMigrator migrator)
        {
            if (migrator == null)
                throw new ArgumentNullException(nameof(migrator));
            if (migrator.ToVersion != migrator.FromVersion + 1)
                throw new ArgumentException("Migrators must advance exactly one format version.");

            EnsureDefaults();
            for (int i = 0; i < Migrators.Count; i++)
            {
                if (Migrators[i].FromVersion == migrator.FromVersion)
                {
                    Migrators[i] = migrator;
                    return;
                }
            }

            Migrators.Add(migrator);
        }

        public static void ResetToDefaults()
        {
            Migrators.Clear();
            _defaultsRegistered = false;
            EnsureDefaults();
        }

        public static SaveFileDto MigrateToCurrent(SaveFileDto saveFile)
        {
            if (saveFile == null)
                throw new ArgumentNullException(nameof(saveFile));

            EnsureDefaults();
            Normalize(saveFile);

            if (saveFile.formatVersion > SaveFormat.CurrentVersion)
            {
                throw new InvalidOperationException(
                    $"Save format version {saveFile.formatVersion} is newer than this build ({SaveFormat.CurrentVersion}).");
            }

            int guard = 0;
            while (saveFile.formatVersion < SaveFormat.CurrentVersion)
            {
                ISaveMigrator migrator = FindMigrator(saveFile.formatVersion);
                if (migrator == null)
                {
                    throw new InvalidOperationException(
                        $"No save migrator registered from version {saveFile.formatVersion}.");
                }

                migrator.Migrate(saveFile);
                if (saveFile.formatVersion != migrator.ToVersion)
                    saveFile.formatVersion = migrator.ToVersion;

                Normalize(saveFile);
                guard++;
                if (guard > 32)
                    throw new InvalidOperationException("Save migration exceeded the step limit.");
            }

            return saveFile;
        }

        private static void EnsureDefaults()
        {
            if (_defaultsRegistered)
                return;

            _defaultsRegistered = true;
            Migrators.Add(new SaveMigratorV0ToV1());
        }

        private static ISaveMigrator FindMigrator(int fromVersion)
        {
            for (int i = 0; i < Migrators.Count; i++)
            {
                if (Migrators[i].FromVersion == fromVersion)
                    return Migrators[i];
            }

            return null;
        }

        private static void Normalize(SaveFileDto saveFile)
        {
            if (saveFile.metadata == null)
                saveFile.metadata = new SaveSlotMetadataDto();
            if (saveFile.metadata.playerCompanyNames == null)
                saveFile.metadata.playerCompanyNames = Array.Empty<string>();
            if (saveFile.blobs == null)
                saveFile.blobs = Array.Empty<SaveBlobDto>();
            if (saveFile.players == null)
                saveFile.players = Array.Empty<PlayerCompanyBindingDto>();
        }
    }

    /// <summary>
    /// Unversioned or pre-release files land on version 0. This hook fills
    /// missing arrays so version 1 readers can load them.
    /// </summary>
    public sealed class SaveMigratorV0ToV1 : ISaveMigrator
    {
        public int FromVersion => 0;
        public int ToVersion => 1;

        public void Migrate(SaveFileDto saveFile)
        {
            if (saveFile.metadata == null)
                saveFile.metadata = new SaveSlotMetadataDto();
            if (saveFile.blobs == null)
                saveFile.blobs = Array.Empty<SaveBlobDto>();
            if (saveFile.players == null)
                saveFile.players = Array.Empty<PlayerCompanyBindingDto>();
            if (string.IsNullOrEmpty(saveFile.metadata.displayName))
                saveFile.metadata.displayName = "Migrated Save";
            saveFile.formatVersion = 1;
        }
    }
}
