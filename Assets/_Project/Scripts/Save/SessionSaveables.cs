using UnityEngine;

namespace Gabagool.Save
{
    /// <summary>
    /// Persists session clock and player-company bindings through the same ISaveable pipeline.
    /// </summary>
    public sealed class SessionClockSaveable : MonoBehaviour, ISaveable
    {
        public string SaveKey => SaveFormat.SessionClockKey;
        public int RestoreOrder => -100;
        public float PlayTimeSeconds { get; private set; }

        public void AddPlayTime(float deltaSeconds)
        {
            if (deltaSeconds > 0f)
                PlayTimeSeconds += deltaSeconds;
        }

        public void ResetClock(float playTimeSeconds = 0f)
        {
            PlayTimeSeconds = Mathf.Max(0f, playTimeSeconds);
        }

        public string CaptureJson()
        {
            return SaveSerializer.ToJson(new SessionClockSaveDto { playTimeSeconds = PlayTimeSeconds });
        }

        public void RestoreJson(string json)
        {
            SessionClockSaveDto dto = SaveSerializer.FromJson<SessionClockSaveDto>(json);
            PlayTimeSeconds = dto != null ? Mathf.Max(0f, dto.playTimeSeconds) : 0f;
        }
    }

    public sealed class SessionPlayersSaveable : MonoBehaviour, ISaveable
    {
        public string SaveKey => SaveFormat.SessionPlayersKey;
        public int RestoreOrder => -90;

        public PlayerCompanyMapper Mapper { get; set; }
        public PlayerCompanyBindingDto[] LastRestoredPlayers { get; private set; } =
            System.Array.Empty<PlayerCompanyBindingDto>();

        public string CaptureJson()
        {
            PlayerCompanyBindingDto[] players = Mapper != null
                ? Mapper.CaptureBindings()
                : System.Array.Empty<PlayerCompanyBindingDto>();
            return SaveSerializer.ToJson(new SessionPlayersSaveDto { players = players });
        }

        public void RestoreJson(string json)
        {
            SessionPlayersSaveDto dto = SaveSerializer.FromJson<SessionPlayersSaveDto>(json);
            LastRestoredPlayers = dto != null && dto.players != null
                ? dto.players
                : System.Array.Empty<PlayerCompanyBindingDto>();

            if (Mapper != null)
                Mapper.BeginLoadedSession(LastRestoredPlayers);
        }
    }
}
