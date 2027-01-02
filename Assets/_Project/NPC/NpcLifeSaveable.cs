using UnityEngine;
using Gabagool.Save;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Host save blob for per-player NPC affinity and favors.
    /// </summary>
    public sealed class NpcLifeSaveable : MonoBehaviour, ISaveable
    {
        public string SaveKey => "npc.life";
        public int RestoreOrder => 40;

        public string CaptureJson()
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return "{}";

            NpcPlayerSave[] players = runtime.Relationships.Capture();
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] == null)
                    continue;
                players[i].quests = runtime.Quests.Capture(players[i].companyId);
            }

            return JsonUtility.ToJson(new NpcLifeSaveDto { players = players });
        }

        public void RestoreJson(string json)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;
            if (string.IsNullOrEmpty(json) || json == "{}")
            {
                runtime.Relationships.Restore(null);
                runtime.Quests.Restore(null);
                return;
            }

            NpcLifeSaveDto dto = JsonUtility.FromJson<NpcLifeSaveDto>(json);
            runtime.Relationships.Restore(dto != null ? dto.players : null);
            runtime.Quests.Restore(dto != null ? dto.players : null);
        }
    }
}
