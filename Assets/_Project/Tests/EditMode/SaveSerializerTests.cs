using System.Collections.Generic;
using System.IO;
using Gabagool.Save;
using NUnit.Framework;
using UnityEngine;

namespace Gabagool.Save.Tests
{
    public class SaveSerializerTests
    {
        [SetUp]
        public void SetUp()
        {
            SaveMigrationPipeline.ResetToDefaults();
        }

        [Test]
        public void RoundTrip_PreservesMetadataBlobsAndPlayers()
        {
            var original = CreateSampleSave();
            string json = SaveSerializer.ToJson(original, true);
            SaveFileDto loaded = SaveSerializer.FromJson(json);

            Assert.AreEqual(SaveFormat.CurrentVersion, loaded.formatVersion);
            Assert.AreEqual("quicksave", loaded.metadata.slotId);
            Assert.AreEqual("Quicksave", loaded.metadata.displayName);
            Assert.AreEqual("2027-01-01T20:00:00.0000000Z", loaded.metadata.savedAtUtc);
            Assert.AreEqual(125.5f, loaded.metadata.playTimeSeconds);
            Assert.AreEqual(2, loaded.metadata.playerCompanyNames.Length);
            Assert.AreEqual("Company 0 (Gold)", loaded.metadata.playerCompanyNames[0]);
            Assert.AreEqual("Block01_Play", loaded.metadata.sceneName);
            Assert.AreEqual(2, loaded.blobs.Length);
            Assert.AreEqual(2, loaded.players.Length);
            Assert.AreEqual("76561198000000001", loaded.players[0].steamId);
            Assert.AreEqual(1, loaded.players[1].joinOrder);
        }

        [Test]
        public void BlobMap_RoundTripsDictionaryThroughJsonUtilityArray()
        {
            var blobs = new Dictionary<string, string>
            {
                { "economy.companies", "{\"cash\":10}" },
                { "debug.testSaveable", "{\"tickCount\":4}" }
            };

            SaveBlobDto[] array = SaveBlobMap.ToArray(blobs);
            Assert.AreEqual(2, array.Length);
            Assert.AreEqual("debug.testSaveable", array[0].key);

            var file = new SaveFileDto
            {
                metadata = new SaveSlotMetadataDto { slotId = "quicksave", displayName = "Quicksave" },
                blobs = array
            };

            SaveFileDto loaded = SaveSerializer.FromJson(SaveSerializer.ToJson(file));
            Dictionary<string, string> restored = SaveBlobMap.FromArray(loaded.blobs);
            Assert.AreEqual("{\"cash\":10}", restored["economy.companies"]);
            Assert.AreEqual("{\"tickCount\":4}", restored["debug.testSaveable"]);
        }

        [Test]
        public void DebugTestSaveDto_RoundTripsWithJsonUtility()
        {
            var dto = new DebugTestSaveDto
            {
                tickCount = 17,
                note = "pipeline-ready",
                capturedPlayTimeSeconds = 42.25f
            };

            string json = SaveSerializer.ToJson(dto);
            DebugTestSaveDto loaded = SaveSerializer.FromJson<DebugTestSaveDto>(json);
            Assert.AreEqual(17, loaded.tickCount);
            Assert.AreEqual("pipeline-ready", loaded.note);
            Assert.AreEqual(42.25f, loaded.capturedPlayTimeSeconds);
        }

        [Test]
        public void FromJson_MigratesVersionZeroAndFillsMissingArrays()
        {
            const string legacy = "{\"formatVersion\":0,\"metadata\":{\"slotId\":\"legacy\",\"displayName\":\"\"}}";
            SaveFileDto loaded = SaveSerializer.FromJson(legacy);

            Assert.AreEqual(1, loaded.formatVersion);
            Assert.AreEqual("legacy", loaded.metadata.slotId);
            Assert.AreEqual("Migrated Save", loaded.metadata.displayName);
            Assert.NotNull(loaded.blobs);
            Assert.NotNull(loaded.players);
            Assert.NotNull(loaded.metadata.playerCompanyNames);
        }

        [Test]
        public void FromJson_RejectsFutureFormatVersion()
        {
            var future = CreateSampleSave();
            future.formatVersion = SaveFormat.CurrentVersion + 3;
            string json = JsonUtility.ToJson(future);

            Assert.Throws<System.InvalidOperationException>(() => SaveSerializer.FromJson(json));
        }

        [Test]
        public void MigrationHook_CanReplaceDefaultStep()
        {
            SaveMigrationPipeline.Register(new RecordingMigrator());
            const string legacy = "{\"formatVersion\":0,\"metadata\":{\"slotId\":\"hook\"}}";
            SaveFileDto loaded = SaveSerializer.FromJson(legacy);
            Assert.AreEqual("hooked", loaded.metadata.displayName);
        }

        [Test]
        public void SlotId_SanitizesUnsafeCharacters()
        {
            Assert.AreEqual("slot_1", SaveSlotId.Sanitize("slot_1"));
            Assert.AreEqual("ab", SaveSlotId.Sanitize("a/b"));
            Assert.AreEqual(SaveFormat.QuicksaveSlotId, SaveSlotId.Sanitize("???"));
        }

        [Test]
        public void FileStore_WritesListsAndReadsSlotMetadata()
        {
            string dir = Path.Combine(Application.temporaryCachePath, "GabagoolSaveTests", Path.GetRandomFileName());
            var store = new SaveFileStore(dir);
            SaveFileDto save = CreateSampleSave();
            store.WriteSlot(save);

            Assert.IsTrue(store.TryReadSlot("quicksave", out SaveFileDto loaded, out string error), error);
            Assert.AreEqual("Quicksave", loaded.metadata.displayName);
            Assert.AreEqual(125.5f, loaded.metadata.playTimeSeconds);
            CollectionAssert.AreEqual(save.metadata.playerCompanyNames, loaded.metadata.playerCompanyNames);

            var slots = store.ListSlots();
            Assert.AreEqual(1, slots.Count);
            Assert.AreEqual("quicksave", slots[0].slotId);
            Assert.IsTrue(store.TryGetMostRecentSlotId(out string recent));
            Assert.AreEqual("quicksave", recent);

            Directory.Delete(dir, true);
        }

        [Test]
        public void PlayerCompanyResolver_PrefersSteamIdThenJoinOrder()
        {
            var saved = new[]
            {
                new PlayerCompanyBindingDto { companyId = 2, steamId = "111", joinOrder = 0, companyName = "Gold" },
                new PlayerCompanyBindingDto { companyId = 0, steamId = "222", joinOrder = 1, companyName = "Cyan" }
            };

            var assigned = new HashSet<int>();
            int steamCompany = PlayerCompanyResolver.ResolveCompanyId(saved, "222", 0, assigned, 0, 4);
            Assert.AreEqual(0, steamCompany);
            assigned.Add(steamCompany);

            int joinCompany = PlayerCompanyResolver.ResolveCompanyId(saved, string.Empty, 0, assigned, 1, 4);
            Assert.AreEqual(2, joinCompany);
        }

        [Test]
        public void PlayerCompanyResolver_FallsBackWhenCompanyAlreadyTaken()
        {
            var saved = new[]
            {
                new PlayerCompanyBindingDto { companyId = 1, steamId = "111", joinOrder = 0 }
            };

            var assigned = new HashSet<int> { 1 };
            int resolved = PlayerCompanyResolver.ResolveCompanyId(saved, "111", 0, assigned, 3, 4);
            Assert.AreEqual(3, resolved);
        }

        private static SaveFileDto CreateSampleSave()
        {
            return new SaveFileDto
            {
                formatVersion = SaveFormat.CurrentVersion,
                metadata = new SaveSlotMetadataDto
                {
                    slotId = "quicksave",
                    displayName = "Quicksave",
                    savedAtUtc = "2027-01-01T20:00:00.0000000Z",
                    playTimeSeconds = 125.5f,
                    playerCompanyNames = new[] { "Company 0 (Gold)", "Company 1 (Cyan)" },
                    sceneName = "Block01_Play",
                    connectedPlayerCount = 2
                },
                blobs = new[]
                {
                    new SaveBlobDto { key = "debug.testSaveable", json = "{\"tickCount\":9,\"note\":\"pipeline-ready\"}" },
                    new SaveBlobDto { key = "session.clock", json = "{\"playTimeSeconds\":125.5}" }
                },
                players = new[]
                {
                    new PlayerCompanyBindingDto
                    {
                        companyId = 0,
                        companyName = "Company 0 (Gold)",
                        steamId = "76561198000000001",
                        joinOrder = 0,
                        slotIndex = 0,
                        clientId = "0"
                    },
                    new PlayerCompanyBindingDto
                    {
                        companyId = 1,
                        companyName = "Company 1 (Cyan)",
                        steamId = "76561198000000002",
                        joinOrder = 1,
                        slotIndex = 1,
                        clientId = "1"
                    }
                }
            };
        }

        private sealed class RecordingMigrator : ISaveMigrator
        {
            public int FromVersion => 0;
            public int ToVersion => 1;

            public void Migrate(SaveFileDto saveFile)
            {
                if (saveFile.metadata == null)
                    saveFile.metadata = new SaveSlotMetadataDto();
                saveFile.metadata.displayName = "hooked";
                saveFile.formatVersion = 1;
            }
        }
    }
}
