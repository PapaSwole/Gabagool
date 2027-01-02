using System;
using UnityEngine;

namespace Gabagool.Story.Cast
{
    [Serializable]
    public class StoryCastFile
    {
        public StoryCastCharacter[] characters;
    }

    [Serializable]
    public class StoryCastCharacter
    {
        public string id;
        public string displayName;
        public string role;
        public string homeLocation;
        public string homeDistrict;
        public string personality;
        public string backstory;
        public string[] signatureLines;
        public string anchorName;
        public float anchorOffsetX;
        public float anchorOffsetY;
        public float anchorOffsetZ;
        public float block01X;
        public float block01Y;
        public float block01Z;
        public float cityX;
        public float cityY;
        public float cityZ;
        public float yawDegrees;
        public string gender;
        public string bodyType;
        public bool useCompleteOutfit;
        public string completeSourceId;
        public string headSourceId;
        public string bodySourceId;
        public string legsSourceId;
        public string feetSourceId;
        public string skinHex;
        public string hairHex;
        public string primaryHex;
        public string secondaryHex;
        public string accentHex;
        public string hairStyle;
        public string facialHair;
        public string headwear;
        public string eyewear;
        public string accessory;
        public float heightScale = 1f;
        public float widthScale = 1f;

        public Vector3 AnchorOffset => new Vector3(anchorOffsetX, anchorOffsetY, anchorOffsetZ);
        public Vector3 Block01Position => new Vector3(block01X, block01Y, block01Z);
        public Vector3 CityPosition => new Vector3(cityX, cityY, cityZ);
    }

    [Serializable]
    public class StoryQuestlineFile
    {
        public string id;
        public string title;
        public string summary;
        public StoryQuestBeat[] beats;
    }

    [Serializable]
    public class StoryQuestBeat
    {
        public string id;
        public string title;
        public string characterId;
        public string objective;
        public bool requireTalk = true;
        public int requireOwnCount;
        public int requireBusinessIndex = -1;
        public int requireIncomePerTick;
        public bool requireBusinessOrCount;
        public bool requireIncomeOrCount;
        public string[] dialogue;
        public string incompleteHint;
        public int rewardCash;
        public string messageTitle;
        public string messageBody;
    }

    [Serializable]
    public class StoryCastSaveDto
    {
        public int beatIndex;
        public string[] completedBeatIds;
        public string[] talkedCharacterIds;
        public int grantedCash;
    }
}
