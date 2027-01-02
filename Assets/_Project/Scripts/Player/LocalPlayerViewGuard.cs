using Unity.Cinemachine;
using UnityEngine;

namespace Gabagool.Player
{
    /// <summary>
    /// Makes sure the local player's view is the camera that renders.
    /// Block01_Play's Main Camera is a fixed high overview shot driven by a CinemachineBrain.
    /// If the brain never picks up the runtime player cameras, the overview stays on screen.
    /// This guard drives the view camera directly from the local player's camera pivot and
    /// switches off any other camera or extra audio listener.
    /// </summary>
    [DefaultExecutionOrder(10000)]
    public class LocalPlayerViewGuard : MonoBehaviour
    {
        private static LocalPlayerViewGuard _instance;
        private Camera _view;
        private float _nextScan;
        private bool _logged;
        private readonly RaycastHit[] _hits = new RaycastHit[16];

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null) return;
            var go = new GameObject("LocalPlayerViewGuard");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<LocalPlayerViewGuard>();
        }

        private void LateUpdate()
        {
            PlayerController player = PlayerController.LocalPlayer;
            PlayerCameraController camCtrl = PlayerCameraController.LocalInstance;
            if (player == null || camCtrl == null || !player.IsSpawned)
            {
                _logged = false;
                return;
            }

            if (_view == null || !_view.isActiveAndEnabled || Time.unscaledTime >= _nextScan)
            {
                _nextScan = Time.unscaledTime + 0.5f;
                _view = ChooseViewCamera();
                if (_view != null)
                    DisableOtherCameras(_view);
            }

            if (_view == null) return;

            // Stop the brain from fighting this camera if it ever starts driving it elsewhere.
            CinemachineBrain brain = _view.GetComponent<CinemachineBrain>();
            if (brain != null && brain.enabled) brain.enabled = false;

            Transform pivot = player.cameraPivot != null ? player.cameraPivot : player.transform;
            Transform vt = _view.transform;

            if (camCtrl.IsFirstPerson)
            {
                vt.SetPositionAndRotation(pivot.position, pivot.rotation);
            }
            else
            {
                Vector3 offset = camCtrl.thirdPersonOffset;
                Vector3 desired = pivot.TransformPoint(offset);
                Vector3 origin = pivot.position;
                Vector3 dir = desired - origin;
                float dist = dir.magnitude;
                if (dist > 0.01f)
                {
                    dir /= dist;
                    int count = Physics.SphereCastNonAlloc(origin, 0.2f, dir, _hits, dist, ~0, QueryTriggerInteraction.Ignore);
                    float best = dist;
                    for (int i = 0; i < count; i++)
                    {
                        Collider c = _hits[i].collider;
                        if (c == null) continue;
                        if (c.transform.IsChildOf(player.transform)) continue;
                        if (c.GetComponentInParent<PlayerController>() != null) continue;
                        if (_hits[i].distance <= 0.01f) continue;
                        if (_hits[i].distance < best) best = _hits[i].distance;
                    }
                    desired = origin + dir * Mathf.Max(0.4f, best - 0.05f);
                }
                vt.position = desired;
                vt.rotation = pivot.rotation;
            }

            if (!_logged)
            {
                _logged = true;
                Debug.Log("[Gabagool] LocalPlayerViewGuard driving camera '" + _view.name + "' scene=" + _view.gameObject.scene.name + " mode=" + camCtrl.CurrentModeLabel);
            }
        }

        private static Camera ChooseViewCamera()
        {
            Camera main = Camera.main;
            if (main != null && main.targetTexture == null && main.gameObject.scene.name != "MainMenu")
                return main;

            Camera[] cams = Camera.allCameras;
            Camera best = null;
            for (int i = 0; i < cams.Length; i++)
            {
                Camera c = cams[i];
                if (c == null || c.targetTexture != null) continue;
                if (c.gameObject.scene.name == "MainMenu") continue;
                if (c.GetComponent<CinemachineBrain>() != null) return c;
                if (best == null || c.depth > best.depth) best = c;
            }
            return best;
        }

        private static void DisableOtherCameras(Camera view)
        {
            Camera[] cams = Camera.allCameras;
            for (int i = 0; i < cams.Length; i++)
            {
                Camera c = cams[i];
                if (c == null || c == view || c.targetTexture != null) continue;
                if (c.gameObject.scene.name == "MainMenu") continue;
                Debug.Log("[Gabagool] LocalPlayerViewGuard disabling extra camera '" + c.name + "' scene=" + c.gameObject.scene.name + " depth=" + c.depth);
                c.enabled = false;
                AudioListener other = c.GetComponent<AudioListener>();
                if (other != null) other.enabled = false;
            }

            AudioListener keep = view.GetComponent<AudioListener>();
            if (keep == null) keep = view.gameObject.AddComponent<AudioListener>();
            keep.enabled = true;
            AudioListener[] listeners = FindObjectsByType<AudioListener>(FindObjectsSortMode.None);
            for (int i = 0; i < listeners.Length; i++)
            {
                if (listeners[i] != null && listeners[i] != keep && listeners[i].enabled)
                    listeners[i].enabled = false;
            }
        }
    }
}
