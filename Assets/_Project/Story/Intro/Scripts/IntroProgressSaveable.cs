using UnityEngine;
using Gabagool.Save;

namespace Gabagool.Story.Intro
{
    /// <summary>
    /// Host save blob for tutorial completion. Capture/restore stay on the listen server.
    /// </summary>
    public sealed class IntroProgressSaveable : MonoBehaviour, ISaveable
    {
        public string SaveKey => IntroTutorialIds.SaveKey;
        public int RestoreOrder => 40;

        private void OnEnable()
        {
            if (SaveManager.Instance != null)
                SaveManager.Instance.Register(this);
        }

        private void Start()
        {
            if (SaveManager.Instance != null)
                SaveManager.Instance.Register(this);
        }

        private void OnDisable()
        {
            if (SaveManager.Instance != null)
                SaveManager.Instance.Unregister(this);
        }

        public string CaptureJson()
        {
            return JsonUtility.ToJson(IntroProgressStore.Capture());
        }

        public void RestoreJson(string json)
        {
            IntroProgressDto dto = null;
            if (!string.IsNullOrEmpty(json))
                dto = JsonUtility.FromJson<IntroProgressDto>(json);
            IntroProgressStore.Restore(dto ?? new IntroProgressDto());
            Debug.Log("[Gabagool][Intro] Restored tutorial flags from save.");
        }
    }
}
