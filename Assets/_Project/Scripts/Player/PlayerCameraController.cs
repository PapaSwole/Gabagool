using Unity.Cinemachine;
using UnityEngine;

namespace Gabagool.Player
{
    public class PlayerCameraController : MonoBehaviour
    {
        public static PlayerCameraController LocalInstance { get; private set; }

        [Header("Third-Person Over-the-Shoulder Settings")]
        public Vector3 thirdPersonOffset = new Vector3(0.65f, 0.35f, -3.6f);

        public bool IsFirstPerson { get; private set; }

        private CinemachineCamera _thirdPersonCam;
        private CinemachineCamera _firstPersonCam;
        private Transform _bodyTransform;
        private Transform _cameraPivot;
        private Renderer[] _localBodyRenderers = System.Array.Empty<Renderer>();

        public string CurrentModeLabel => IsFirstPerson ? "First-Person" : "Third-Person (Over-the-Shoulder)";

        public void BindToLocalPlayer(Transform bodyTransform, Transform cameraPivot, Renderer[] localBodyRenderers)
        {
            LocalInstance = this;
            _bodyTransform = bodyTransform;
            _cameraPivot = cameraPivot != null ? cameraPivot : bodyTransform;
            _localBodyRenderers = localBodyRenderers ?? System.Array.Empty<Renderer>();

            EnsureMainCameraBrain();
            EnsureCinemachineCameras();
            ApplyTargets();
            SetFirstPerson(false, log: false);

            Debug.Log("[Gabagool] PlayerCameraController bound to local player (mode=Third-Person Over-the-Shoulder)");
        }

        public void UnbindLocalPlayer()
        {
            SetLocalBodyVisible(true);

            if (LocalInstance == this)
                LocalInstance = null;

            if (_thirdPersonCam != null) Destroy(_thirdPersonCam.gameObject);
            if (_firstPersonCam != null) Destroy(_firstPersonCam.gameObject);
        }

        public void ToggleCameraMode()
        {
            SetFirstPerson(!IsFirstPerson, log: true);
        }

        public void SetFirstPerson(bool firstPerson, bool log = true)
        {
            IsFirstPerson = firstPerson;

            if (_thirdPersonCam != null)
                _thirdPersonCam.Priority = firstPerson ? 10 : 20;

            if (_firstPersonCam != null)
                _firstPersonCam.Priority = firstPerson ? 20 : 10;

            // Refresh renderers so asynchronously attached modular character meshes are hidden in First-Person
            if (_bodyTransform != null)
                _localBodyRenderers = _bodyTransform.GetComponentsInChildren<Renderer>(true);
            SetLocalBodyVisible(!firstPerson);

            if (log)
                Debug.Log($"[Gabagool] CameraToggled mode={CurrentModeLabel}");
        }

        private void SetLocalBodyVisible(bool visible)
        {
            for (int i = 0; i < _localBodyRenderers.Length; i++)
            {
                if (_localBodyRenderers[i] != null)
                    _localBodyRenderers[i].enabled = visible;
            }
        }

        private void EnsureMainCameraBrain()
        {
            Camera mainCam = Camera.main;
            if (mainCam == null)
            {
                var camObj = new GameObject("Main Camera");
                camObj.tag = "MainCamera";
                mainCam = camObj.AddComponent<Camera>();
                camObj.AddComponent<AudioListener>();
            }

            if (mainCam.GetComponent<CinemachineBrain>() == null)
            {
                var brain = mainCam.gameObject.AddComponent<CinemachineBrain>();
                brain.DefaultBlend = new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.EaseInOut, 0.2f);
            }
        }

        private void EnsureCinemachineCameras()
        {
            if (_thirdPersonCam == null)
            {
                var tpObj = new GameObject("CM_ThirdPerson_Local");
                _thirdPersonCam = tpObj.AddComponent<CinemachineCamera>();
                var follow = tpObj.AddComponent<CinemachineFollow>();
                follow.FollowOffset = thirdPersonOffset;
                follow.TrackerSettings.BindingMode = Unity.Cinemachine.TargetTracking.BindingMode.LockToTarget;
                follow.TrackerSettings.PositionDamping = new Vector3(0.12f, 0.12f, 0.12f);
                follow.TrackerSettings.RotationDamping = new Vector3(0.05f, 0.05f, 0.05f);

                tpObj.AddComponent<CinemachineRotateWithFollowTarget>();
            }

            if (_firstPersonCam == null)
            {
                var fpObj = new GameObject("CM_FirstPerson_Local");
                _firstPersonCam = fpObj.AddComponent<CinemachineCamera>();
                fpObj.AddComponent<CinemachineHardLockToTarget>();
                fpObj.AddComponent<CinemachineRotateWithFollowTarget>();
            }
        }

        private void ApplyTargets()
        {
            if (_thirdPersonCam != null)
            {
                _thirdPersonCam.Target.TrackingTarget = _cameraPivot;
                _thirdPersonCam.Target.CustomLookAtTarget = false;
            }

            if (_firstPersonCam != null)
            {
                _firstPersonCam.Target.TrackingTarget = _cameraPivot;
                _firstPersonCam.Target.CustomLookAtTarget = false;
            }
        }

        private void OnDestroy()
        {
            UnbindLocalPlayer();
        }
    }
}
