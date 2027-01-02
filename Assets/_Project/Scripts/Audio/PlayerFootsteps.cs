using UnityEngine;
using Gabagool.Player;

namespace Gabagool.Audio
{
    /// <summary>
    /// Plays footsteps from horizontal speed while grounded, plus jump and land cues.
    /// The local owner hears 2D-ish footsteps; remote players are fully 3D.
    /// </summary>
    public class PlayerFootsteps : MonoBehaviour
    {
        public float minMoveSpeed = 0.55f;
        public float walkStrideMeters = 2.15f;
        public float sprintStrideMeters = 2.55f;
        public float sprintSpeedThreshold = 8.2f;
        public float groundProbeDistance = 0.45f;
        public float landMinAirTime = 0.12f;

        private PlayerController _player;
        private CharacterController _cc;
        private Vector3 _lastPosition;
        private bool _wasGrounded = true;
        private bool _hasLastPosition;
        private float _strideAccum;
        private float _airTime;
        private float _spawnMuteUntil;

        public static PlayerFootsteps Attach(PlayerController player)
        {
            if (player == null) return null;
            var footsteps = player.GetComponent<PlayerFootsteps>();
            if (footsteps == null)
                footsteps = player.gameObject.AddComponent<PlayerFootsteps>();
            footsteps.Bind(player);
            return footsteps;
        }

        public void Bind(PlayerController player)
        {
            _player = player;
            _cc = player != null ? player.GetComponent<CharacterController>() : GetComponent<CharacterController>();
            _lastPosition = transform.position;
            _hasLastPosition = true;
            _wasGrounded = ProbeGrounded();
            _strideAccum = 0f;
            _airTime = 0f;
            _spawnMuteUntil = Time.time + 0.35f;
        }

        private void Awake()
        {
            if (_player == null)
                _player = GetComponent<PlayerController>();
            if (_cc == null)
                _cc = GetComponent<CharacterController>();
        }

        private void OnEnable()
        {
            _lastPosition = transform.position;
            _hasLastPosition = true;
            _wasGrounded = ProbeGrounded();
        }

        private void Update()
        {
            if (_player != null && !_player.IsSpawned)
                return;

            Vector3 position = transform.position;
            float dt = Time.deltaTime;
            if (dt <= 0f) return;

            Vector3 delta = _hasLastPosition ? position - _lastPosition : Vector3.zero;
            _lastPosition = position;
            _hasLastPosition = true;

            Vector3 planar = new Vector3(delta.x, 0f, delta.z);
            float speed = planar.magnitude / dt;
            bool grounded = ProbeGrounded();
            bool muted = Time.time < _spawnMuteUntil;

            if (!grounded)
            {
                _airTime += dt;
                if (_wasGrounded && delta.y > 0.02f && !muted)
                    PlayLocalOr3D(SoundId.Jump);
                _strideAccum = 0f;
            }
            else
            {
                if (!_wasGrounded && _airTime >= landMinAirTime && !muted)
                    PlayLocalOr3D(SoundId.Land);

                _airTime = 0f;

                if (!muted && speed >= minMoveSpeed)
                {
                    float stride = speed >= sprintSpeedThreshold ? sprintStrideMeters : walkStrideMeters;
                    _strideAccum += planar.magnitude;
                    if (_strideAccum >= stride)
                    {
                        _strideAccum = 0f;
                        PlayLocalOr3D(SoundId.FootstepConcrete);
                    }
                }
                else
                {
                    _strideAccum = 0f;
                }
            }

            _wasGrounded = grounded;
        }

        private bool ProbeGrounded()
        {
            if (_cc != null && _cc.enabled && _cc.isGrounded)
                return true;

            Vector3 origin = transform.position + Vector3.up * 0.2f;
            return Physics.Raycast(origin, Vector3.down, groundProbeDistance, ~0, QueryTriggerInteraction.Ignore);
        }

        private void PlayLocalOr3D(SoundId id)
        {
            if (id == SoundId.FootstepConcrete && GameSoundManager.Active) return;
            AudioManager audio = AudioManager.EnsureExists();
            bool local = IsLocalOwner();
            if (local)
                audio.PlayFollow(id, transform, force2D: true);
            else
                audio.PlayFollow(id, transform, force2D: false);
        }

        private bool IsLocalOwner()
        {
            if (_player != null && _player.IsSpawned)
                return _player.IsOwner;
            return PlayerController.LocalPlayer == _player;
        }
    }
}
