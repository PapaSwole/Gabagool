using System.Collections.Generic;
using System.Text;
using UnityEngine;
using Gabagool.Economy;
using Gabagool.NPC;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Session hub for identity, dialogue, routines, affinity, and favors.
    /// </summary>
    public sealed class NpcLifeRuntime : MonoBehaviour
    {
        public static NpcLifeRuntime Instance { get; private set; }

        public NpcRelationshipStore Relationships { get; } = new NpcRelationshipStore();
        public NpcQuestDirector Quests { get; } = new NpcQuestDirector();
        public NpcNameplateHud Nameplates { get; private set; }
        public NpcDialogueUi Dialogue { get; private set; }
        public NpcTalkInteractor Talk { get; private set; }
        public bool DialogueOpen => Dialogue != null && Dialogue.IsOpen;

        private readonly List<PhoneNote> _phoneNotes = new List<PhoneNote>();
        private NpcLifeSaveable _saveable;
        private bool _saveRegistered;

        private struct PhoneNote
        {
            public string Title;
            public string Body;
        }

        private void Awake()
        {
            Instance = this;
            Nameplates = gameObject.AddComponent<NpcNameplateHud>();
            Dialogue = gameObject.AddComponent<NpcDialogueUi>();
            Talk = gameObject.AddComponent<NpcTalkInteractor>();
            gameObject.AddComponent<NpcPersonaBinder>();
            gameObject.AddComponent<NpcRoutineDirector>();
            gameObject.AddComponent<NpcLifeNet>();
            _saveable = gameObject.AddComponent<NpcLifeSaveable>();
            Dialogue.OnChoice = choice => Talk.HandleChoice(choice);
        }

        private void OnEnable()
        {
            CustomerVisitEvents.OnCustomerServed += HandleCustomerServed;
        }

        private void OnDisable()
        {
            CustomerVisitEvents.OnCustomerServed -= HandleCustomerServed;
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
            if (_saveRegistered && SaveManager.Instance != null)
                SaveManager.Instance.Unregister(_saveable);
        }

        private void Update()
        {
            TryRegisterSave();
            Quests.TickLocalPlayer();
            NotifyQuestProgress();
        }

        public void OpenDialogue(NpcPersona persona, string line, int affinity)
        {
            if (Dialogue != null)
                Dialogue.Show(persona, line, affinity);
        }

        public void CloseDialogue()
        {
            if (Talk != null)
                Talk.EndTalk();
            if (Dialogue != null)
                Dialogue.Close();
        }

        public void PushPhone(string title, string body)
        {
            _phoneNotes.Insert(0, new PhoneNote { Title = title ?? "", Body = body ?? "" });
            if (_phoneNotes.Count > 12)
                _phoneNotes.RemoveAt(_phoneNotes.Count - 1);
        }

        public void AppendPhoneMessages(StringBuilder sb)
        {
            if (sb == null)
                return;

            PlayerController local = PlayerController.LocalPlayer;
            int companyId = local != null ? local.CompanyId.Value : 0;

            sb.AppendLine("Favors");
            IReadOnlyListNpc(companyId, sb);

            sb.AppendLine();
            sb.AppendLine("Contacts");
            AppendContacts(companyId, sb);

            if (_phoneNotes.Count > 0)
            {
                sb.AppendLine();
                sb.AppendLine("NPC notes");
                int n = Mathf.Min(6, _phoneNotes.Count);
                for (int i = 0; i < n; i++)
                    sb.AppendLine(_phoneNotes[i].Title + "  ·  " + _phoneNotes[i].Body);
            }
        }

        private void IReadOnlyListNpc(int companyId, StringBuilder sb)
        {
            var quests = Quests.ForCompany(companyId);
            int shown = 0;
            for (int i = 0; i < quests.Count; i++)
            {
                NpcQuestProgress quest = quests[i];
                if (quest == null)
                    continue;
                string state = quest.state == NpcQuestState.Complete ? "done" :
                    quest.state == NpcQuestState.Active ? "active" : "offered";
                sb.AppendLine(quest.title + "  [" + state + "]");
                sb.AppendLine("  " + quest.npcName + ": " + quest.body);
                shown++;
            }

            if (shown == 0)
                sb.AppendLine("Talk to someone and ask for a favor.");
        }

        private void AppendContacts(int companyId, StringBuilder sb)
        {
            var tags = FindObjectsByType<NpcPersonaTag>(FindObjectsSortMode.None);
            int shown = 0;
            for (int i = 0; i < tags.Length && shown < 10; i++)
            {
                if (tags[i] == null || tags[i].Persona == null)
                    continue;
                NpcPersona persona = tags[i].Persona;
                int affinity = Relationships.Get(companyId, persona.NpcId);
                sb.AppendLine(persona.DisplayName + "  ·  " + persona.Job);
                sb.AppendLine("  affinity " + affinity + "  ·  " + persona.HomeDistrict);
                shown++;
            }

            if (shown == 0)
                sb.AppendLine("No named locals nearby.");
        }

        private void HandleCustomerServed(string buildingId, byte walkerId)
        {
            var nm = Unity.Netcode.NetworkManager.Singleton;
            if (nm != null && nm.IsListening && !nm.IsServer)
                return;

            if (walkerId == 0)
                return;

            NpcPersona persona = NpcPersonaCatalog.ForWalker(walkerId);
            if (persona == null)
                return;

            int owner = OwnerOfBuilding(buildingId);
            if (owner < 0)
                return;

            int value = Relationships.Add(owner, persona.NpcId, 3);
            NpcLifeNet.BroadcastAffinity(owner, persona.NpcId, value);

            if (Relationships.HasPerks(owner, persona.NpcId))
            {
                CompanyEconomyManager economy = CompanyEconomyManager.Instance;
                if (economy != null)
                    economy.Credit(owner, 8);
            }
            else if (Relationships.IsRegular(owner, persona.NpcId))
            {
                CompanyEconomyManager economy = CompanyEconomyManager.Instance;
                if (economy != null)
                    economy.Credit(owner, 4);
            }
        }

        private static int OwnerOfBuilding(string buildingId)
        {
            if (string.IsNullOrEmpty(buildingId) || !buildingId.StartsWith("Building_"))
                return -1;
            if (!int.TryParse(buildingId.Substring("Building_".Length), out int parsed) || parsed < 1)
                return -1;
            int index = parsed - 1;
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                if (businesses[i] != null && businesses[i].businessIndex == index)
                    return businesses[i].OwnerCompanyId.Value;
            }
            return -1;
        }

        private void TryRegisterSave()
        {
            if (_saveRegistered || SaveManager.Instance == null || _saveable == null)
                return;
            SaveManager.Instance.Register(_saveable);
            _saveRegistered = true;
        }

        private int _lastQuestNotice;
        private void NotifyQuestProgress()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return;
            NpcQuestProgress quest = Quests.ActiveOrOffered(local.CompanyId.Value);
            if (quest == null)
                return;
            int stamp = quest.state * 10 + quest.step;
            if (stamp == _lastQuestNotice)
                return;
            _lastQuestNotice = stamp;
            if (quest.state == NpcQuestState.Active)
                PushPhone("Favor", quest.title + "  ·  " + quest.body);
        }
    }
}
