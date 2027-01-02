using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Economy;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Tracks the main story questline against business ownership and conversations.
    /// </summary>
    public class StoryCastQuestDirector : MonoBehaviour, ISaveable
    {
        public static StoryCastQuestDirector Instance { get; private set; }

        public string SaveKey => "story.cast.questline";
        public int RestoreOrder => 40;

        public int BeatIndex { get; private set; }
        public string LastMessageTitle { get; private set; }
        public string LastMessageBody { get; private set; }
        public int GrantedCash { get; private set; }

        private readonly HashSet<string> _completed = new HashSet<string>();
        private readonly HashSet<string> _talked = new HashSet<string>();
        private readonly List<string> _localInbox = new List<string>();

        public IReadOnlyList<string> LocalInbox => _localInbox;

        public StoryQuestBeat CurrentBeat
        {
            get
            {
                StoryQuestlineFile quest = StoryCastCatalog.Questline;
                if (quest == null || quest.beats == null || BeatIndex < 0 || BeatIndex >= quest.beats.Length)
                    return null;
                return quest.beats[BeatIndex];
            }
        }

        public bool QuestComplete
        {
            get
            {
                StoryQuestlineFile quest = StoryCastCatalog.Questline;
                return quest == null || quest.beats == null || BeatIndex >= quest.beats.Length;
            }
        }

        private void Awake()
        {
            Instance = this;
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        public bool RequirementsMet(StoryQuestBeat beat, int companyId)
        {
            if (beat == null)
                return false;

            bool ownsCount = beat.requireOwnCount <= 0 || OwnedCount(companyId) >= beat.requireOwnCount;
            bool ownsBusiness = beat.requireBusinessIndex < 0 || OwnsBusiness(companyId, beat.requireBusinessIndex);
            bool incomeOk = beat.requireIncomePerTick <= 0 || IncomePerTick(companyId) >= beat.requireIncomePerTick;

            if (beat.requireBusinessOrCount)
            {
                bool businessGate = beat.requireBusinessIndex < 0 || ownsBusiness;
                bool countGate = beat.requireOwnCount <= 0 || OwnedCount(companyId) >= beat.requireOwnCount;
                if (beat.requireBusinessIndex >= 0 && beat.requireOwnCount > 0)
                    return businessGate || countGate;
            }

            if (beat.requireIncomeOrCount)
            {
                bool countGate = beat.requireOwnCount <= 0 || OwnedCount(companyId) >= beat.requireOwnCount;
                bool incomeGate = beat.requireIncomePerTick <= 0 || incomeOk;
                if (beat.requireOwnCount > 0 && beat.requireIncomePerTick > 0)
                    return countGate || incomeGate;
            }

            return ownsCount && ownsBusiness && incomeOk;
        }

        public string StatusLine(int companyId)
        {
            if (QuestComplete)
                return "Questline complete: Four Roofs and a Handshake.";

            StoryQuestBeat beat = CurrentBeat;
            if (beat == null)
                return "No active story beat.";

            if (!RequirementsMet(beat, companyId))
                return beat.incompleteHint ?? beat.objective;

            return beat.objective;
        }

        public bool TryTalk(StoryCastCharacter character, int companyId, out string[] lines, out bool completedBeat)
        {
            lines = character != null ? character.signatureLines : null;
            completedBeat = false;
            if (character == null)
                return false;

            _talked.Add(character.id);

            StoryQuestBeat beat = CurrentBeat;
            if (beat == null || beat.characterId != character.id)
                return true;

            if (!RequirementsMet(beat, companyId))
            {
                lines = new[]
                {
                    beat.incompleteHint ?? "Not yet.",
                    character.signatureLines != null && character.signatureLines.Length > 0
                        ? character.signatureLines[0]
                        : "Come back when the work is done."
                };
                return true;
            }

            lines = beat.dialogue != null && beat.dialogue.Length > 0 ? beat.dialogue : character.signatureLines;
            CompleteBeat(beat, companyId);
            completedBeat = true;
            return true;
        }

        public string CaptureJson()
        {
            var dto = new StoryCastSaveDto
            {
                beatIndex = BeatIndex,
                completedBeatIds = ToArray(_completed),
                talkedCharacterIds = ToArray(_talked),
                grantedCash = GrantedCash
            };
            return JsonUtility.ToJson(dto);
        }

        public void RestoreJson(string json)
        {
            if (string.IsNullOrEmpty(json))
                return;

            StoryCastSaveDto dto = JsonUtility.FromJson<StoryCastSaveDto>(json);
            if (dto == null)
                return;

            BeatIndex = Mathf.Max(0, dto.beatIndex);
            GrantedCash = Mathf.Max(0, dto.grantedCash);
            _completed.Clear();
            _talked.Clear();
            AddAll(_completed, dto.completedBeatIds);
            AddAll(_talked, dto.talkedCharacterIds);
        }

        private void CompleteBeat(StoryQuestBeat beat, int companyId)
        {
            if (beat == null || _completed.Contains(beat.id))
                return;

            _completed.Add(beat.id);
            BeatIndex++;
            GrantReward(beat, companyId);
            PushMessage(beat);
        }

        private void GrantReward(StoryQuestBeat beat, int companyId)
        {
            if (beat.rewardCash <= 0)
                return;

            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy == null || !economy.IsSpawned)
                return;

            NetworkManager nm = NetworkManager.Singleton;
            bool server = nm == null || !nm.IsListening || economy.IsServer;
            if (!server)
                return;

            economy.Credit(companyId, beat.rewardCash);
            GrantedCash += beat.rewardCash;
            Debug.Log("[Gabagool StoryCast] Reward beat=" + beat.id + " cash=" + beat.rewardCash + " companyId=" + companyId);
        }

        private void PushMessage(StoryQuestBeat beat)
        {
            string title = string.IsNullOrEmpty(beat.messageTitle) ? beat.title : beat.messageTitle;
            string body = string.IsNullOrEmpty(beat.messageBody) ? beat.objective : beat.messageBody;
            LastMessageTitle = title;
            LastMessageBody = body;
            _localInbox.Insert(0, title + "  ·  " + body);
            if (_localInbox.Count > 16)
                _localInbox.RemoveAt(_localInbox.Count - 1);

            bool pushed = StoryCastPhoneBridge.TryPush(title, body);
            if (!pushed)
                Debug.Log("[Gabagool StoryCast] Messages app unavailable; kept local inbox entry.");
        }

        private static int LocalCompanyId()
        {
            PlayerController local = PlayerController.LocalPlayer;
            return local != null ? local.CompanyId.Value : 0;
        }

        public int ResolveCompanyId()
        {
            return LocalCompanyId();
        }

        private static int OwnedCount(int companyId)
        {
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy != null && economy.IsSpawned)
                return economy.GetOwnedBusinessCount(companyId);

            int count = 0;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].OwnerCompanyId.Value == companyId)
                    count++;
            }

            return count;
        }

        private static bool OwnsBusiness(int companyId, int businessIndex)
        {
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business != null && business.businessIndex == businessIndex && business.OwnerCompanyId.Value == companyId)
                    return true;
            }

            return false;
        }

        private static int IncomePerTick(int companyId)
        {
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy != null && economy.IsSpawned)
                return economy.GetTotalIncomePerTick(companyId);
            return 0;
        }

        private static string[] ToArray(HashSet<string> set)
        {
            var list = new string[set.Count];
            set.CopyTo(list);
            return list;
        }

        private static void AddAll(HashSet<string> set, string[] values)
        {
            if (values == null)
                return;
            for (int i = 0; i < values.Length; i++)
            {
                if (!string.IsNullOrEmpty(values[i]))
                    set.Add(values[i]);
            }
        }
    }
}
