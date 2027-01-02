using System;
using Unity.Netcode;

namespace Gabagool.Progression
{
    /// <summary>
    /// Unmanaged snapshot replicated through <see cref="NetworkList{T}"/>.
    /// NGO 3.3 NetworkList requires T : unmanaged, IEquatable&lt;T&gt;.
    /// </summary>
    public struct PlayerProgressNet : INetworkSerializable, IEquatable<PlayerProgressNet>
    {
        public ulong ClientId;
        public int CompanyId;
        public int Level;
        public int Xp;
        public int UnspentSkillPoints;
        public int UnspentPerkPicks;
        public int Charisma;
        public int BusinessSavvy;
        public int Luck;
        public int Hustle;
        public int StreetSmarts;
        public int PerkMask;
        public int LevelUpSerial;
        public int PendingPerk0;
        public int PendingPerk1;
        public int PendingPerk2;

        public static PlayerProgressNet CreateDefault(ulong clientId, int companyId)
        {
            return new PlayerProgressNet
            {
                ClientId = clientId,
                CompanyId = companyId,
                Level = ProgressionIds.StartingLevel,
                Xp = 0,
                UnspentSkillPoints = 0,
                UnspentPerkPicks = 0,
                Charisma = ProgressionIds.StartingSkillRank,
                BusinessSavvy = ProgressionIds.StartingSkillRank,
                Luck = ProgressionIds.StartingSkillRank,
                Hustle = ProgressionIds.StartingSkillRank,
                StreetSmarts = ProgressionIds.StartingSkillRank,
                PerkMask = 0,
                LevelUpSerial = 0,
                PendingPerk0 = 0,
                PendingPerk1 = 0,
                PendingPerk2 = 0
            };
        }

        public int GetSkill(SkillId skill)
        {
            switch (skill)
            {
                case SkillId.Charisma: return Charisma;
                case SkillId.BusinessSavvy: return BusinessSavvy;
                case SkillId.Luck: return Luck;
                case SkillId.Hustle: return Hustle;
                case SkillId.StreetSmarts: return StreetSmarts;
                default: return ProgressionIds.StartingSkillRank;
            }
        }

        public void SetSkill(SkillId skill, int rank)
        {
            rank = ClampRank(rank);
            switch (skill)
            {
                case SkillId.Charisma: Charisma = rank; break;
                case SkillId.BusinessSavvy: BusinessSavvy = rank; break;
                case SkillId.Luck: Luck = rank; break;
                case SkillId.Hustle: Hustle = rank; break;
                case SkillId.StreetSmarts: StreetSmarts = rank; break;
            }
        }

        public bool HasPerk(PerkId perk)
        {
            int id = (int)perk;
            if (id <= 0 || id > ProgressionIds.MaxPerkId)
                return false;
            return (PerkMask & (1 << id)) != 0;
        }

        public void AddPerk(PerkId perk)
        {
            int id = (int)perk;
            if (id <= 0 || id > ProgressionIds.MaxPerkId)
                return;
            PerkMask |= 1 << id;
        }

        public int GetPendingPerk(int index)
        {
            if (index == 0) return PendingPerk0;
            if (index == 1) return PendingPerk1;
            if (index == 2) return PendingPerk2;
            return 0;
        }

        public void SetPendingPerks(int a, int b, int c)
        {
            PendingPerk0 = a;
            PendingPerk1 = b;
            PendingPerk2 = c;
        }

        public void ClearPendingPerks()
        {
            PendingPerk0 = 0;
            PendingPerk1 = 0;
            PendingPerk2 = 0;
        }

        public bool HasPendingPerk(int perkId)
        {
            return perkId > 0 && (PendingPerk0 == perkId || PendingPerk1 == perkId || PendingPerk2 == perkId);
        }

        public static int ClampRank(int rank)
        {
            if (rank < ProgressionIds.StartingSkillRank)
                return ProgressionIds.StartingSkillRank;
            if (rank > ProgressionIds.MaxSkillRank)
                return ProgressionIds.MaxSkillRank;
            return rank;
        }

        public void NetworkSerialize<T>(BufferSerializer<T> serializer) where T : IReaderWriter
        {
            serializer.SerializeValue(ref ClientId);
            serializer.SerializeValue(ref CompanyId);
            serializer.SerializeValue(ref Level);
            serializer.SerializeValue(ref Xp);
            serializer.SerializeValue(ref UnspentSkillPoints);
            serializer.SerializeValue(ref UnspentPerkPicks);
            serializer.SerializeValue(ref Charisma);
            serializer.SerializeValue(ref BusinessSavvy);
            serializer.SerializeValue(ref Luck);
            serializer.SerializeValue(ref Hustle);
            serializer.SerializeValue(ref StreetSmarts);
            serializer.SerializeValue(ref PerkMask);
            serializer.SerializeValue(ref LevelUpSerial);
            serializer.SerializeValue(ref PendingPerk0);
            serializer.SerializeValue(ref PendingPerk1);
            serializer.SerializeValue(ref PendingPerk2);
        }

        public bool Equals(PlayerProgressNet other)
        {
            return ClientId == other.ClientId &&
                   CompanyId == other.CompanyId &&
                   Level == other.Level &&
                   Xp == other.Xp &&
                   UnspentSkillPoints == other.UnspentSkillPoints &&
                   UnspentPerkPicks == other.UnspentPerkPicks &&
                   Charisma == other.Charisma &&
                   BusinessSavvy == other.BusinessSavvy &&
                   Luck == other.Luck &&
                   Hustle == other.Hustle &&
                   StreetSmarts == other.StreetSmarts &&
                   PerkMask == other.PerkMask &&
                   LevelUpSerial == other.LevelUpSerial &&
                   PendingPerk0 == other.PendingPerk0 &&
                   PendingPerk1 == other.PendingPerk1 &&
                   PendingPerk2 == other.PendingPerk2;
        }

        public override bool Equals(object obj)
        {
            return obj is PlayerProgressNet other && Equals(other);
        }

        public override int GetHashCode()
        {
            unchecked
            {
                int hash = ClientId.GetHashCode();
                hash = (hash * 397) ^ CompanyId;
                hash = (hash * 397) ^ Level;
                hash = (hash * 397) ^ Xp;
                hash = (hash * 397) ^ PerkMask;
                hash = (hash * 397) ^ LevelUpSerial;
                return hash;
            }
        }
    }
}
