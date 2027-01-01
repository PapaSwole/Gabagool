using UnityEngine;

namespace Gabagool.Save
{
    /// <summary>
    /// Pipeline proof ISaveable. Increments a counter while the host session is live
    /// so F5/F9 can show that capture and restore actually round-trip.
    /// </summary>
    public sealed class DebugTestSaveable : MonoBehaviour, ISaveable
    {
        public string SaveKey => SaveFormat.DebugTestSaveableKey;
        public int RestoreOrder => 1000;

        public int TickCount { get; private set; }
        public string Note { get; private set; } = "pipeline-ready";

        private float _accum;

        public string CaptureJson()
        {
            var clock = GetComponent<SessionClockSaveable>();
            var dto = new DebugTestSaveDto
            {
                tickCount = TickCount,
                note = Note,
                capturedPlayTimeSeconds = clock != null ? clock.PlayTimeSeconds : 0f
            };
            Debug.Log($"[Gabagool][Save] DebugTestSaveable captured tickCount={TickCount}");
            return SaveSerializer.ToJson(dto);
        }

        public void RestoreJson(string json)
        {
            DebugTestSaveDto dto = SaveSerializer.FromJson<DebugTestSaveDto>(json) ?? new DebugTestSaveDto();
            TickCount = dto.tickCount;
            Note = string.IsNullOrEmpty(dto.note) ? "restored" : dto.note;
            Debug.Log($"[Gabagool][Save] DebugTestSaveable restored tickCount={TickCount} note={Note}");
        }

        private void Update()
        {
            var manager = SaveManager.Instance;
            if (manager == null || !manager.IsHostSessionActive)
                return;

            _accum += Time.unscaledDeltaTime;
            if (_accum < 1f)
                return;

            int whole = Mathf.FloorToInt(_accum);
            _accum -= whole;
            TickCount += whole;
        }
    }
}
