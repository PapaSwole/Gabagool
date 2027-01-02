using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Gabagool.UI
{
    /// <summary>
    /// Makes every UI canvas scale with the screen size from a 1920x1080 reference,
    /// matching height so ultrawide (32:9) screens keep readable UI.
    /// </summary>
    public class UiScaleGuard : MonoBehaviour
    {
        private static UiScaleGuard _instance;
        private float _next;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (_instance != null)
                return;
            var go = new GameObject("UiScaleGuard");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<UiScaleGuard>();
            SceneManager.sceneLoaded += (scene, mode) => ApplyAll();
            ApplyAll();
        }

        private void LateUpdate()
        {
            if (Time.unscaledTime < _next)
                return;
            _next = Time.unscaledTime + 1f;
            ApplyAll();
        }

        public static void ApplyAll()
        {
            CanvasScaler[] scalers = FindObjectsByType<CanvasScaler>(FindObjectsInactive.Include);
            for (int i = 0; i < scalers.Length; i++)
                Apply(scalers[i]);
        }

        public static void Apply(CanvasScaler scaler)
        {
            if (scaler == null)
                return;
            Canvas canvas = scaler.GetComponent<Canvas>();
            if (canvas != null && canvas.renderMode == RenderMode.WorldSpace)
                return;
            if (scaler.uiScaleMode != CanvasScaler.ScaleMode.ScaleWithScreenSize)
                scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            if (scaler.referenceResolution != new Vector2(1920f, 1080f))
                scaler.referenceResolution = new Vector2(1920f, 1080f);
            if (scaler.screenMatchMode != CanvasScaler.ScreenMatchMode.MatchWidthOrHeight)
                scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            if (!Mathf.Approximately(scaler.matchWidthOrHeight, 1f))
                scaler.matchWidthOrHeight = 1f;
        }
    }
}
