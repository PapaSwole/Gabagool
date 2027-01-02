using Unity.Collections;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Player;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Named NGO messages for talk, affinity, quests, and conversation holds.
    /// Dialogue text stays local; rewards and affinity stay on the server.
    /// Host applies the same handlers locally so listen-server play does not
    /// depend on sending a message to self.
    /// </summary>
    public sealed class NpcLifeNet : MonoBehaviour
    {
        public const string TalkMessage = "GabagoolNpcTalk";
        public const string HoldMessage = "GabagoolNpcHold";
        public const string AffinityMessage = "GabagoolNpcAffinity";
        public const string QuestOfferMessage = "GabagoolNpcQuestOffer";
        public const string QuestAcceptMessage = "GabagoolNpcQuestAccept";
        public const string QuestStepMessage = "GabagoolNpcQuestStep";
        public const string QuestCompleteMessage = "GabagoolNpcQuestDone";
        public const string QuestSyncMessage = "GabagoolNpcQuestSync";

        private NetworkManager _hooked;
        private bool _handlers;

        private void OnEnable()
        {
            TryHook();
        }

        private void OnDisable()
        {
            Unhook();
        }

        private void Update()
        {
            TryHook();
        }

        public static void SendTalk(byte walkerId, string npcId)
        {
            var nm = NetworkManager.Singleton;
            if (IsServerOrOffline(nm))
            {
                ApplyTalk(LocalClientId(nm), walkerId, npcId);
                return;
            }

            SendNamed(TalkMessage, writer =>
            {
                writer.WriteValueSafe(walkerId);
                writer.WriteValueSafe(npcId ?? string.Empty);
            });
        }

        public static void SendHold(byte walkerId, bool hold)
        {
            var nm = NetworkManager.Singleton;
            if (IsServerOrOffline(nm))
            {
                NpcRoutineDirector.SetConversationHold(walkerId, hold);
                return;
            }

            SendNamed(HoldMessage, writer =>
            {
                writer.WriteValueSafe(walkerId);
                writer.WriteValueSafe(hold);
            });
        }

        public static void SendOfferQuest(byte walkerId, string npcId, int salt)
        {
            var nm = NetworkManager.Singleton;
            if (IsServerOrOffline(nm))
            {
                ApplyOffer(LocalClientId(nm), walkerId, npcId, salt);
                return;
            }

            SendNamed(QuestOfferMessage, writer =>
            {
                writer.WriteValueSafe(walkerId);
                writer.WriteValueSafe(npcId ?? string.Empty);
                writer.WriteValueSafe(salt);
            });
        }

        public static void SendAcceptQuest(string questId)
        {
            var nm = NetworkManager.Singleton;
            if (IsServerOrOffline(nm))
            {
                ApplyAccept(LocalClientId(nm), questId);
                return;
            }

            SendNamed(QuestAcceptMessage, writer => writer.WriteValueSafe(questId ?? string.Empty));
        }

        public static void SendQuestStep(string questId, int step)
        {
            var nm = NetworkManager.Singleton;
            if (IsServerOrOffline(nm))
            {
                ApplyStep(LocalClientId(nm), questId, step);
                return;
            }

            SendNamed(QuestStepMessage, writer =>
            {
                writer.WriteValueSafe(questId ?? string.Empty);
                writer.WriteValueSafe(step);
            });
        }

        public static void SendCompleteQuest(string questId)
        {
            var nm = NetworkManager.Singleton;
            if (IsServerOrOffline(nm))
            {
                ApplyComplete(LocalClientId(nm), questId);
                return;
            }

            SendNamed(QuestCompleteMessage, writer => writer.WriteValueSafe(questId ?? string.Empty));
        }

        public static void BroadcastAffinity(int companyId, string npcId, int value)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime != null)
                runtime.Relationships.Set(companyId, npcId, value);

            var nm = NetworkManager.Singleton;
            if (nm == null || !nm.IsServer || nm.CustomMessagingManager == null)
                return;
            if (!HasRemoteClients(nm))
                return;

            var writer = new FastBufferWriter(128, Allocator.Temp);
            using (writer)
            {
                writer.WriteValueSafe(companyId);
                writer.WriteValueSafe(npcId ?? string.Empty);
                writer.WriteValueSafe(value);
                nm.CustomMessagingManager.SendNamedMessageToAll(
                    AffinityMessage, writer, NetworkDelivery.ReliableSequenced);
            }
        }

        public static void SendQuestSync(ulong clientId, int companyId, NpcQuestProgress[] quests)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            var nm = NetworkManager.Singleton;
            if (runtime != null && (nm == null || clientId == nm.LocalClientId || !nm.IsListening))
                runtime.Quests.ReplaceCompany(companyId, quests);

            if (nm == null || !nm.IsServer || nm.CustomMessagingManager == null)
                return;
            if (clientId == nm.LocalClientId)
                return;

            string json = JsonUtility.ToJson(new QuestSyncDto
            {
                companyId = companyId,
                quests = quests ?? System.Array.Empty<NpcQuestProgress>()
            });
            var writer = new FastBufferWriter(json.Length * 2 + 32, Allocator.Temp);
            using (writer)
            {
                writer.WriteValueSafe(json);
                nm.CustomMessagingManager.SendNamedMessage(
                    QuestSyncMessage, clientId, writer, NetworkDelivery.ReliableSequenced);
            }
        }

        private void HandleTalk(ulong senderId, FastBufferReader reader)
        {
            if (!IsServerNow())
                return;
            reader.ReadValueSafe(out byte walkerId);
            reader.ReadValueSafe(out string npcId);
            ApplyTalk(senderId, walkerId, npcId);
        }

        private void HandleHold(ulong senderId, FastBufferReader reader)
        {
            if (!IsServerNow())
                return;
            reader.ReadValueSafe(out byte walkerId);
            reader.ReadValueSafe(out bool hold);
            NpcRoutineDirector.SetConversationHold(walkerId, hold);
        }

        private void HandleAffinity(ulong senderId, FastBufferReader reader)
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && nm.IsServer)
                return;
            reader.ReadValueSafe(out int companyId);
            reader.ReadValueSafe(out string npcId);
            reader.ReadValueSafe(out int value);
            if (NpcLifeRuntime.Instance != null)
                NpcLifeRuntime.Instance.Relationships.Set(companyId, npcId, value);
        }

        private void HandleQuestOffer(ulong senderId, FastBufferReader reader)
        {
            if (!IsServerNow())
                return;
            reader.ReadValueSafe(out byte walkerId);
            reader.ReadValueSafe(out string npcId);
            reader.ReadValueSafe(out int salt);
            ApplyOffer(senderId, walkerId, npcId, salt);
        }

        private void HandleQuestAccept(ulong senderId, FastBufferReader reader)
        {
            if (!IsServerNow())
                return;
            reader.ReadValueSafe(out string questId);
            ApplyAccept(senderId, questId);
        }

        private void HandleQuestStep(ulong senderId, FastBufferReader reader)
        {
            if (!IsServerNow())
                return;
            reader.ReadValueSafe(out string questId);
            reader.ReadValueSafe(out int step);
            ApplyStep(senderId, questId, step);
        }

        private void HandleQuestComplete(ulong senderId, FastBufferReader reader)
        {
            if (!IsServerNow())
                return;
            reader.ReadValueSafe(out string questId);
            ApplyComplete(senderId, questId);
        }

        private void HandleQuestSync(ulong senderId, FastBufferReader reader)
        {
            var nm = NetworkManager.Singleton;
            if (nm != null && nm.IsServer)
                return;
            reader.ReadValueSafe(out string json);
            if (string.IsNullOrEmpty(json) || NpcLifeRuntime.Instance == null)
                return;
            QuestSyncDto dto = JsonUtility.FromJson<QuestSyncDto>(json);
            if (dto != null)
                NpcLifeRuntime.Instance.Quests.ReplaceCompany(dto.companyId, dto.quests);
        }

        private static void ApplyTalk(ulong clientId, byte walkerId, string npcId)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;
            if (string.IsNullOrEmpty(npcId))
            {
                NpcPersona persona = NpcPersonaCatalog.ForWalker(walkerId);
                npcId = persona != null ? persona.NpcId : string.Empty;
            }

            int companyId = CompanyForClient(clientId);
            int value = runtime.Relationships.Add(companyId, npcId, 2);
            BroadcastAffinity(companyId, npcId, value);
        }

        private static void ApplyOffer(ulong clientId, byte walkerId, string npcId, int salt)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;
            NpcPersona persona = NpcPersonaCatalog.ForWalker(walkerId);
            if (persona == null && !string.IsNullOrEmpty(npcId))
            {
                persona = new NpcPersona { NpcId = npcId, DisplayName = npcId };
            }
            int companyId = CompanyForClient(clientId);
            NpcQuestProgress offered = runtime.Quests.Offer(companyId, persona, salt);
            if (offered != null && offered.state == NpcQuestState.Offered)
                runtime.Quests.Accept(companyId, offered.questId);
            SendQuestSync(clientId, companyId, runtime.Quests.Capture(companyId));
            if (offered != null)
                runtime.PushPhone(offered.npcName, offered.body);
        }

        private static void ApplyAccept(ulong clientId, string questId)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;
            int companyId = CompanyForClient(clientId);
            if (runtime.Quests.Accept(companyId, questId))
                SendQuestSync(clientId, companyId, runtime.Quests.Capture(companyId));
        }

        private static void ApplyStep(ulong clientId, string questId, int step)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;
            int companyId = CompanyForClient(clientId);
            if (runtime.Quests.TryStepServer(companyId, questId, step))
                SendQuestSync(clientId, companyId, runtime.Quests.Capture(companyId));
        }

        private static void ApplyComplete(ulong clientId, string questId)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;
            int companyId = CompanyForClient(clientId);
            if (!runtime.Quests.TryCompleteServer(companyId, questId, out NpcQuestProgress done) || done == null)
                return;

            int value = runtime.Relationships.Add(companyId, done.npcId, done.affinity);
            BroadcastAffinity(companyId, done.npcId, value);
            SendQuestSync(clientId, companyId, runtime.Quests.Capture(companyId));
            runtime.PushPhone("Favor done", done.title + "  ·  +$" + done.cash.ToString("N0"));
        }

        private void TryHook()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null)
                return;
            if (_hooked == nm && _handlers)
                return;

            Unhook();
            _hooked = nm;
            nm.OnClientStarted += Register;
            nm.OnServerStarted += Register;
            nm.OnClientConnectedCallback += HandleClientConnected;
            Register();
        }

        private void HandleClientConnected(ulong clientId)
        {
            var nm = NetworkManager.Singleton;
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (nm == null || !nm.IsServer || runtime == null)
                return;
            int companyId = CompanyForClient(clientId);
            SendQuestSync(clientId, companyId, runtime.Quests.Capture(companyId));
            var entries = new System.Collections.Generic.List<NpcAffinityEntry>();
            runtime.Relationships.CopyCompany(companyId, entries);
            for (int i = 0; i < entries.Count; i++)
                BroadcastAffinity(companyId, entries[i].npcId, entries[i].value);
        }

        private void Register()
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || nm.CustomMessagingManager == null || _handlers)
                return;

            nm.CustomMessagingManager.RegisterNamedMessageHandler(TalkMessage, HandleTalk);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(HoldMessage, HandleHold);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(AffinityMessage, HandleAffinity);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(QuestOfferMessage, HandleQuestOffer);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(QuestAcceptMessage, HandleQuestAccept);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(QuestStepMessage, HandleQuestStep);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(QuestCompleteMessage, HandleQuestComplete);
            nm.CustomMessagingManager.RegisterNamedMessageHandler(QuestSyncMessage, HandleQuestSync);
            _handlers = true;
        }

        private void Unhook()
        {
            if (_hooked != null)
            {
                _hooked.OnClientStarted -= Register;
                _hooked.OnServerStarted -= Register;
                _hooked.OnClientConnectedCallback -= HandleClientConnected;
                if (_hooked.CustomMessagingManager != null && _handlers)
                {
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(TalkMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(HoldMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(AffinityMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(QuestOfferMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(QuestAcceptMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(QuestStepMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(QuestCompleteMessage);
                    _hooked.CustomMessagingManager.UnregisterNamedMessageHandler(QuestSyncMessage);
                }
            }

            _hooked = null;
            _handlers = false;
        }

        private static void SendNamed(string message, System.Action<FastBufferWriter> write)
        {
            var nm = NetworkManager.Singleton;
            if (nm == null || nm.CustomMessagingManager == null)
                return;

            var writer = new FastBufferWriter(256, Allocator.Temp);
            using (writer)
            {
                write(writer);
                nm.CustomMessagingManager.SendNamedMessage(
                    message, NetworkManager.ServerClientId, writer, NetworkDelivery.ReliableSequenced);
            }
        }

        public static int CompanyForClient(ulong clientId)
        {
            var players = Object.FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] != null && players[i].OwnerClientId == clientId)
                    return players[i].CompanyId.Value;
            }

            PlayerController local = PlayerController.LocalPlayer;
            return local != null ? local.CompanyId.Value : 0;
        }

        private static bool IsServerNow()
        {
            var nm = NetworkManager.Singleton;
            return nm != null && nm.IsServer;
        }

        private static bool IsServerOrOffline(NetworkManager nm)
        {
            return nm == null || !nm.IsListening || nm.IsServer;
        }

        private static ulong LocalClientId(NetworkManager nm)
        {
            return nm != null ? nm.LocalClientId : 0UL;
        }

        private static bool HasRemoteClients(NetworkManager nm)
        {
            foreach (ulong id in nm.ConnectedClientsIds)
            {
                if (id != nm.LocalClientId)
                    return true;
            }
            return false;
        }

        [System.Serializable]
        private class QuestSyncDto
        {
            public int companyId;
            public NpcQuestProgress[] quests;
        }
    }
}
