using UnityEngine;
using Gabagool.Save;

namespace Gabagool.Progression
{
    /// <summary>
    /// Host save blob for per-player skills. Gathered automatically because this
    /// component implements <see cref="ISaveable"/> and also registers with SaveManager.
    /// </summary>
    public sealed class ProgressionSaveable : MonoBehaviour, ISaveable
    {
        public string SaveKey => "progression.players";
        public int RestoreOrder => 20;

        private bool _registered;

        private void OnEnable()
        {
            TryRegister();
        }

        private void Update()
        {
            TryRegister();
        }

        private void OnDisable()
        {
            if (!_registered)
                return;
            if (SaveManager.Instance != null)
                SaveManager.Instance.Unregister(this);
            _registered = false;
        }

        public string CaptureJson()
        {
            var dto = new ProgressionSaveDto();
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            dto.players = hub != null ? hub.CaptureSaveRecords() : System.Array.Empty<ProgressionSaveRecord>();
            return JsonUtility.ToJson(dto);
        }

        public void RestoreJson(string json)
        {
            ProgressionSaveDto dto = string.IsNullOrEmpty(json)
                ? null
                : JsonUtility.FromJson<ProgressionSaveDto>(json);
            ProgressionNetworkHub hub = ProgressionNetworkHub.Instance;
            if (hub == null)
            {
                ProgressionRuntime.QueueRestore(dto != null ? dto.players : null);
                return;
            }

            hub.RestoreSaveRecords(dto != null ? dto.players : null);
        }

        private void TryRegister()
        {
            if (_registered || SaveManager.Instance == null)
                return;
            SaveManager.Instance.Register(this);
            _registered = true;
        }
    }
}
