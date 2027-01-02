using Unity.Cinemachine;
using UnityEngine;

namespace Gabagool.Player
{
    /// <summary>
    /// Drives the local player's camera directly from the camera pivot with instant wall
    /// pull-in, smooth ease-back-out, smooth 1P/3P blend, and instant snap on spawn/teleport.
    /// </summary>
    [DefaultExecutionOrder(10000)]
    public class LocalPlayerViewGuard : MonoBehaviour
    {
        private static LocalPlayerViewGuard _instance;
        private Camera _view;
        private float _nextScan;
        private bool _logged;
        private bool _snapNextFrame = true;
        private float _currentArmDistance = 3.6f;
        private float _modeBlend = 1f; // 1 = third-person, 0 = first-person
        private readonly RaycastHit[] _hits = new RaycastHit[16];

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null) return;
            var go = new GameObject("LocalPlayerViewGuard");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<LocalPlayerViewGuard>();
        }

        public static void SnapNextFrame()
        {
            if (_instance != null)
                _instance._snapNextFrame = true;
        }

        private void LateUpdate()
        {
            PlayerController player = PlayerController.LocalPlayer;
            PlayerCameraController camCtrl = PlayerCameraController.LocalInstance;
            if (player == null || camCtrl == null || !player.IsSpawned)
            {
                _logged = false;
                _snapNextFrame = true;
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

            CinemachineBrain brain = _view.GetComponent<CinemachineBrain>();
            if (brain != null && brain.enabled) brain.enabled = false;

            Transform pivot = player.cameraPivot != null ? player.cameraPivot : player.transform;
            Transform vt = _view.transform;

            float dt = Mathf.Min(Time.deltaTime, 0.1f);
            float targetMode = camCtrl.IsFirstPerson ? 0f : 1f;
            if (_snapNextFrame)
                _modeBlend = targetMode;
            else
                _modeBlend = Mathf.MoveTowards(_modeBlend, targetMode, dt / 0.22f);

            if (_modeBlend <= 0.001f)
            {
                vt.SetPositionAndRotation(pivot.position, pivot.rotation);
                _currentArmDistance = 0f;
            }
            else
            {
                Vector3 offset = camCtrl.thirdPersonOffset * _modeBlend;
                Vector3 desired = pivot.TransformPoint(offset);
                Vector3 origin = pivot.position;
                Vector3 dir = desired - origin;
                float targetDist = dir.magnitude;
                if (targetDist > 0.01f)
                {
                    dir /= targetDist;
                    int count = Physics.SphereCastNonAlloc(origin, 0.22f, dir, _hits, targetDist, ~0, QueryTriggerInteraction.Ignore);
                    float best = targetDist;
                    for (int i = 0; i < count; i++)
                    {
                        Collider c = _hits[i].collider;
                        if (c == null) continue;
                        if (c.transform.IsChildOf(player.transform)) continue;
                        if (c.GetComponentInParent<PlayerController>() != null) continue;
                        if (_hits[i].distance <= 0.01f) continue;
                        if (_hits[i].distance < best) best = _hits[i].distance;
                    }

                    float safeDist = Mathf.Max(0.35f, best - 0.08f);
                    if (_snapNextFrame || safeDist < _currentArmDistance)
                        _currentArmDistance = safeDist; // Pull in immediately against walls
                    else
                        _currentArmDistance = Mathf.Lerp(_currentArmDistance, safeDist, 1f - Mathf.Exp(-8f * dt));

                    desired = origin + dir * _currentArmDistance;
                }
                vt.position = desired;
                vt.rotation = pivot.rotation;
            }

            _snapNextFrame = false;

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
                c.enabled = false;
                AudioListener listener = c.GetComponent<AudioListener>();
                if (listener != null) listener.enabled = false;
            }
        }
    }
}
