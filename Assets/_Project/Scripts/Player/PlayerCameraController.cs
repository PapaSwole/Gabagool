using Unity.Cinemachine;
using UnityEngine;

namespace Gabagool.Player
{
    public class PlayerCameraController : MonoBehaviour
    {
        public static PlayerCameraController LocalInstance { get; private set; }

        [Header("Third-Person Settings")]
        public Vector3 thirdPersonOffset = new Vector3(0.6f, 2.2f, -4.8f);

        [Header("Top-Down Settings")]
        public Vector3 topDownOffset = new Vector3(0f, 24f, -12f);

        public bool IsTopDown { get; private set; }

        private CinemachineCamera _thirdPersonCam;
        private CinemachineCamera _topDownCam;
        private Transform _followTarget;
        private Transform _lookTarget;

        public string CurrentModeLabel => IsTopDown ? "Top-Down" : "Third-Person";

        public void BindToLocalPlayer(Transform bodyTransform, Transform cameraPivot)
        {
            LocalInstance = this;
            _followTarget = bodyTransform;
            _lookTarget = cameraPivot != null ? cameraPivot : bodyTransform;

            EnsureMainCameraBrain();
            EnsureCinemachineCameras();
            ApplyTargets();
            SetTopDown(false, log: false);

            Debug.Log("[Gabagool] PlayerCameraController bound to local player (mode=Third-Person)");
        }

        public void UnbindLocalPlayer()
        {
            if (LocalInstance == this)
                LocalInstance = null;

            if (_thirdPersonCam != null) Destroy(_thirdPersonCam.gameObject);
            if (_topDownCam != null) Destroy(_topDownCam.gameObject);
        }

        public void ToggleCameraMode()
        {
            SetTopDown(!IsTopDown, log: true);
        }

        public void SetTopDown(bool topDown, bool log = true)
        {
            IsTopDown = topDown;

            if (_thirdPersonCam != null)
                _thirdPersonCam.Priority = topDown ? 10 : 20;

            if (_topDownCam != null)
                _topDownCam.Priority = topDown ? 20 : 10;

            if (log)
                Debug.Log($"[Gabagool] CameraToggled mode={CurrentModeLabel}");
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
                brain.DefaultBlend = new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.EaseInOut, 0.35f);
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
                follow.TrackerSettings.BindingMode = Unity.Cinemachine.TargetTracking.BindingMode.LockToTargetWithWorldUp;
                follow.TrackerSettings.PositionDamping = new Vector3(0.2f, 0.2f, 0.2f);
                follow.TrackerSettings.RotationDamping = new Vector3(0.1f, 0.1f, 0.1f);

                tpObj.AddComponent<CinemachineHardLookAt>();
            }

            if (_topDownCam == null)
            {
                var tdObj = new GameObject("CM_TopDown_Local");
                _topDownCam = tdObj.AddComponent<CinemachineCamera>();
                var follow = tdObj.AddComponent<CinemachineFollow>();
                follow.FollowOffset = topDownOffset;
                follow.TrackerSettings.BindingMode = Unity.Cinemachine.TargetTracking.BindingMode.WorldSpace;
                follow.TrackerSettings.PositionDamping = new Vector3(0.4f, 0.4f, 0.4f);

                tdObj.AddComponent<CinemachineHardLookAt>();
            }
        }

        private void ApplyTargets()
        {
            if (_thirdPersonCam != null)
            {
                _thirdPersonCam.Target.TrackingTarget = _lookTarget;
                _thirdPersonCam.Target.CustomLookAtTarget = true;
                _thirdPersonCam.Target.LookAtTarget = _lookTarget;
            }

            if (_topDownCam != null)
            {
                _topDownCam.Target.TrackingTarget = _followTarget;
                _topDownCam.Target.CustomLookAtTarget = true;
                _topDownCam.Target.LookAtTarget = _followTarget;
            }
        }

        private void OnDestroy()
        {
            UnbindLocalPlayer();
        }
    }
}
