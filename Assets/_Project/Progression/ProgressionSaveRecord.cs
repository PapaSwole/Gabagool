using System;

namespace Gabagool.Progression
{
    [Serializable]
    public sealed class ProgressionSaveRecord
    {
        public string steamId = string.Empty;
        public string clientId = string.Empty;
        public int companyId;
        public int joinOrder = -1;
        public int level = ProgressionIds.StartingLevel;
        public int xp;
        public int unspentSkillPoints;
        public int unspentPerkPicks;
        public int charisma = ProgressionIds.StartingSkillRank;
        public int businessSavvy = ProgressionIds.StartingSkillRank;
        public int luck = ProgressionIds.StartingSkillRank;
        public int hustle = ProgressionIds.StartingSkillRank;
        public int streetSmarts = ProgressionIds.StartingSkillRank;
        public int perkMask;
        public int levelUpSerial;
    }

    [Serializable]
    public sealed class ProgressionSaveDto
    {
        public ProgressionSaveRecord[] players = Array.Empty<ProgressionSaveRecord>();
    }
}
