using System.Collections.Generic;
using UnityEngine;
using Gabagool.Casino;
using Gabagool.Economy;
using Gabagool.Player;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Small favors: visit a business, deliver between two stops, or win a slot spin.
    /// Host validates completion and pays cash.
    /// </summary>
    public sealed class NpcQuestDirector
    {
        private readonly Dictionary<int, List<NpcQuestProgress>> _byCompany =
            new Dictionary<int, List<NpcQuestProgress>>();
        private readonly int[] _lastSpinSequence = { -1, -1, -1, -1 };

        public IReadOnlyList<NpcQuestProgress> ForCompany(int companyId)
        {
            if (!_byCompany.TryGetValue(companyId, out List<NpcQuestProgress> list))
            {
                list = new List<NpcQuestProgress>();
                _byCompany[companyId] = list;
            }
            return list;
        }

        public NpcQuestProgress ActiveOrOffered(int companyId)
        {
            IReadOnlyList<NpcQuestProgress> list = ForCompany(companyId);
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i] != null && list[i].state != NpcQuestState.Complete)
                    return list[i];
            }
            return null;
        }

        public NpcQuestProgress Offer(int companyId, NpcPersona persona, int salt)
        {
            NpcQuestProgress existing = ActiveOrOffered(companyId);
            if (existing != null)
                return existing;

            NpcQuestDefinition[] quests = NpcDialogueCatalog.AllQuests;
            if (quests == null || quests.Length == 0 || persona == null)
                return null;

            NpcQuestDefinition def = quests[Mathf.Abs(salt) % quests.Length];
            var progress = new NpcQuestProgress
            {
                questId = def.id,
                npcId = persona.NpcId,
                npcName = persona.DisplayName,
                kind = def.kind,
                target = def.target,
                targetB = def.targetB,
                title = def.title,
                body = def.body,
                cash = def.cash,
                affinity = def.affinity,
                state = NpcQuestState.Offered,
                step = 0
            };

            List<NpcQuestProgress> list = (List<NpcQuestProgress>)ForCompany(companyId);
            list.Add(progress);
            return progress;
        }

        public bool Accept(int companyId, string questId)
        {
            NpcQuestProgress quest = Find(companyId, questId);
            if (quest == null || quest.state != NpcQuestState.Offered)
                return false;
            quest.state = NpcQuestState.Active;
            quest.step = 0;
            return true;
        }

        public void TickLocalPlayer()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return;

            int companyId = local.CompanyId.Value;
            NpcQuestProgress quest = ActiveOrOffered(companyId);
            if (quest == null || quest.state != NpcQuestState.Active)
                return;

            if (quest.kind == "slots")
            {
                if (LocalWonSlot(companyId))
                    NpcLifeNet.SendCompleteQuest(quest.questId);
                return;
            }

            if (quest.kind == "visit")
            {
                if (PlayerNearBuilding(local.transform.position, quest.target))
                    NpcLifeNet.SendCompleteQuest(quest.questId);
                return;
            }

            if (quest.kind == "deliver")
            {
                if (quest.step <= 0 && PlayerNearBuilding(local.transform.position, quest.target))
                    NpcLifeNet.SendQuestStep(quest.questId, 1);
                else if (quest.step >= 1 && PlayerNearBuilding(local.transform.position, quest.targetB))
                    NpcLifeNet.SendCompleteQuest(quest.questId);
            }
        }

        public bool TryCompleteServer(int companyId, string questId, out NpcQuestProgress completed)
        {
            completed = Find(companyId, questId);
            if (completed == null || completed.state != NpcQuestState.Active)
                return false;

            if (completed.kind == "deliver" && completed.step < 1)
                return false;

            completed.state = NpcQuestState.Complete;
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy != null && completed.cash > 0)
                economy.Credit(companyId, completed.cash);
            return true;
        }

        public bool TryStepServer(int companyId, string questId, int step)
        {
            NpcQuestProgress quest = Find(companyId, questId);
            if (quest == null || quest.state != NpcQuestState.Active)
                return false;
            quest.step = Mathf.Max(quest.step, step);
            return true;
        }

        public NpcQuestProgress[] Capture(int companyId)
        {
            IReadOnlyList<NpcQuestProgress> list = ForCompany(companyId);
            var copy = new NpcQuestProgress[list.Count];
            for (int i = 0; i < list.Count; i++)
                copy[i] = list[i];
            return copy;
        }

        public void Restore(NpcPlayerSave[] players)
        {
            _byCompany.Clear();
            if (players == null)
                return;
            for (int i = 0; i < players.Length; i++)
            {
                NpcPlayerSave player = players[i];
                if (player == null)
                    continue;
                var list = new List<NpcQuestProgress>();
                if (player.quests != null)
                {
                    for (int q = 0; q < player.quests.Length; q++)
                    {
                        if (player.quests[q] != null)
                            list.Add(player.quests[q]);
                    }
                }
                _byCompany[player.companyId] = list;
            }
        }

        public void ReplaceCompany(int companyId, NpcQuestProgress[] quests)
        {
            var list = new List<NpcQuestProgress>();
            if (quests != null)
            {
                for (int i = 0; i < quests.Length; i++)
                {
                    if (quests[i] != null)
                        list.Add(quests[i]);
                }
            }
            _byCompany[companyId] = list;
        }

        private NpcQuestProgress Find(int companyId, string questId)
        {
            IReadOnlyList<NpcQuestProgress> list = ForCompany(companyId);
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i] != null && list[i].questId == questId)
                    return list[i];
            }
            return null;
        }

        private bool LocalWonSlot(int companyId)
        {
            var machines = Object.FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            for (int i = 0; i < machines.Length; i++)
            {
                SlotMachine machine = machines[i];
                if (machine == null || !machine.IsSpawned)
                    continue;
                int seq = machine.SpinSequence.Value;
                if (companyId >= 0 && companyId < _lastSpinSequence.Length && seq == _lastSpinSequence[companyId])
                    continue;
                if (machine.LastCompanyId.Value == companyId && machine.LastPayout.Value > 0 && !machine.IsSpinning.Value)
                {
                    if (companyId >= 0 && companyId < _lastSpinSequence.Length)
                        _lastSpinSequence[companyId] = seq;
                    return true;
                }
            }
            return false;
        }

        public static bool PlayerNearBuilding(Vector3 playerPos, string buildingId)
        {
            if (string.IsNullOrEmpty(buildingId))
                return false;

            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business == null)
                    continue;
                if (!BuildingMatches(business, buildingId))
                    continue;
                if (business.IsPlayerInRange(playerPos, 1.6f))
                    return true;
            }

            GameObject building = GameObject.Find(buildingId);
            if (building == null)
                return false;
            Vector3 delta = building.transform.position - playerPos;
            delta.y = 0f;
            return delta.sqrMagnitude <= 36f;
        }

        private static bool BuildingMatches(BusinessProperty business, string buildingId)
        {
            if (business.businessIndex >= 0 && buildingId == "Building_0" + (business.businessIndex + 1))
                return true;
            if (!string.IsNullOrEmpty(business.businessName) &&
                buildingId.IndexOf(business.businessName, System.StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            return false;
        }
    }
}
