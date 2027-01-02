using UnityEngine;
using Gabagool.Player;

namespace Gabagool.Audio
{
    /// <summary>
    /// Stride-based 3D footsteps for players and NPCs. Surface comes from a
    /// downward probe; shoe type comes from appearance / roster / optional fields.
    /// Distant walkers are culled before a voice is acquired.
    /// </summary>
    public class CharacterFootsteps : MonoBehaviour
    {
        public float minMoveSpeed = 0.45f;
        public float walkStrideMeters = 1.85f;
        public float sprintStrideMeters = 2.35f;
        public float sprintSpeedThreshold = 7.4f;
        public float groundProbeDistance = 0.7f;
        public float landMinAirTime = 0.12f;
        public bool playJumpAndLand = true;

        private CharacterController _cc;
        private PlayerController _player;
        private PlayerFootsteps _legacyPlayerSteps;
        private Vector3 _lastPosition;
        private bool _hasLastPosition;
        private bool _wasGrounded = true;
        private float _strideAccum;
        private float _airTime;
        private float _spawnMuteUntil;
        private int _stepIndex;
        private ShoeType _shoe = ShoeType.Sneaker;
        private float _shoeRefresh;

        public static CharacterFootsteps Attach(GameObject go)
        {
            if (go == null)
                return null;

            var steps = go.GetComponent<CharacterFootsteps>();
            if (steps == null)
            {
                steps = go.AddComponent<CharacterFootsteps>();
                steps.Bind();
            }
            else
            {
                steps.RefreshBindings();
            }

            return steps;
        }

        public void Bind()
        {
            RefreshBindings();
            _lastPosition = transform.position;
            _hasLastPosition = true;
            _wasGrounded = ProbeGrounded();
            _strideAccum = 0f;
            _airTime = 0f;
            _spawnMuteUntil = Time.time + 0.3f;
        }

        public void RefreshBindings()
        {
            _cc = GetComponent<CharacterController>();
            _player = GetComponent<PlayerController>();
            _legacyPlayerSteps = GetComponent<PlayerFootsteps>();
            if (_legacyPlayerSteps != null)
                _legacyPlayerSteps.enabled = false;

            _shoe = FootstepBank.ResolveShoe(gameObject);
            playJumpAndLand = _player != null;
        }

        private void Awake()
        {
            Bind();
        }

        private void OnEnable()
        {
            _lastPosition = transform.position;
            _hasLastPosition = true;
            _wasGrounded = ProbeGrounded();
        }

        private void Update()
        {
            Vector3 position = transform.position;
            float dt = Time.deltaTime;
            if (dt <= 0f)
                return;

            Vector3 delta = _hasLastPosition ? position - _lastPosition : Vector3.zero;
            _lastPosition = position;
            _hasLastPosition = true;

            Vector3 planar = new Vector3(delta.x, 0f, delta.z);
            float speed = planar.magnitude / dt;
            bool grounded = ProbeGrounded();
            bool muted = Time.time < _spawnMuteUntil;

            _shoeRefresh -= dt;
            if (_shoeRefresh <= 0f)
            {
                _shoeRefresh = 1.5f;
                _shoe = FootstepBank.ResolveShoe(gameObject);
            }

            if (!grounded)
            {
                _airTime += dt;
                if (_wasGrounded && delta.y > 0.02f && !muted && playJumpAndLand)
                    PlayJumpOrLand(SoundId.Jump);
                _strideAccum = 0f;
            }
            else
            {
                if (!_wasGrounded && _airTime >= landMinAirTime && !muted && playJumpAndLand)
                    PlayJumpOrLand(SoundId.Land);

                _airTime = 0f;
                if (!muted && speed >= minMoveSpeed)
                {
                    float stride = speed >= sprintSpeedThreshold ? sprintStrideMeters : walkStrideMeters;
                    _strideAccum += planar.magnitude;
                    if (_strideAccum >= stride)
                    {
                        _strideAccum = 0f;
                        PlayStep();
                    }
                }
                else
                {
                    _strideAccum = 0f;
                }
            }

            _wasGrounded = grounded;
        }

        private void PlayStep()
        {
            CharacterAudioRuntime runtime = CharacterAudioRuntime.EnsureExists();
            bool local = IsLocalOwner();
            Vector3 pos = transform.position;
            if (!local && runtime.IsBeyond(pos, runtime.footstepCullDistance))
                return;
            if (!runtime.TryBeginFootstep())
                return;

            FootstepSurface surface = FootstepBank.DetectSurface(transform, groundProbeDistance);
            _stepIndex++;
            int salt = _stepIndex * 17 + GetInstanceID();
            AudioClip clip = FootstepBank.Pick(surface, _shoe, salt);
            float pitch = FootstepBank.PitchFor(_shoe, salt);
            float gain = FootstepBank.GainFor(surface, _shoe);
            if (local)
                gain *= 0.92f;

            runtime.Play(
                clip,
                pos,
                transform,
                pitch,
                gain,
                spatial3D: !local,
                minDistance: 1.1f,
                maxDistance: runtime.footstepCullDistance,
                spatialBlend: local ? 0.2f : 1f);
        }

        private void PlayJumpOrLand(SoundId id)
        {
            AudioManager audio = AudioManager.EnsureExists();
            bool local = IsLocalOwner();
            if (local)
                audio.PlayFollow(id, transform, force2D: true);
            else
                audio.PlayFollow(id, transform, force2D: false);
        }

        private bool ProbeGrounded()
        {
            if (_cc != null && _cc.enabled && _cc.isGrounded)
                return true;

            Vector3 origin = transform.position + Vector3.up * 0.2f;
            return Physics.Raycast(origin, Vector3.down, groundProbeDistance, ~0, QueryTriggerInteraction.Ignore);
        }

        private bool IsLocalOwner()
        {
            if (_player == null)
                return false;
            if (_player.IsSpawned)
                return _player.IsOwner;
            return PlayerController.LocalPlayer == _player;
        }
    }

    /// <summary>
    /// Periodically attaches <see cref="CharacterFootsteps"/> to players and
    /// pedestrians without editing Kota's gameplay scripts.
    /// </summary>
    public class CharacterFootstepScanner : MonoBehaviour
    {
        private float _timer;

        public static CharacterFootstepScanner EnsureOn(GameObject host)
        {
            if (host == null)
                return null;
            var scanner = host.GetComponent<CharacterFootstepScanner>();
            if (scanner == null)
                scanner = host.AddComponent<CharacterFootstepScanner>();
            return scanner;
        }

        private void OnEnable()
        {
            Scan();
        }

        private void Update()
        {
            _timer -= Time.unscaledDeltaTime;
            if (_timer > 0f)
                return;
            _timer = 0.2f;
            Scan();
        }

        public static void Scan()
        {
            PlayerController[] players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] != null)
                    CharacterFootsteps.Attach(players[i].gameObject);
            }

            Gabagool.NPC.PedestrianWalker[] walkers =
                FindObjectsByType<Gabagool.NPC.PedestrianWalker>(FindObjectsSortMode.None);
            for (int i = 0; i < walkers.Length; i++)
            {
                if (walkers[i] != null)
                    CharacterFootsteps.Attach(walkers[i].gameObject);
            }

            Gabagool.NPC.PedestrianProxy[] proxies =
                FindObjectsByType<Gabagool.NPC.PedestrianProxy>(FindObjectsSortMode.None);
            for (int i = 0; i < proxies.Length; i++)
            {
                if (proxies[i] != null)
                    CharacterFootsteps.Attach(proxies[i].gameObject);
            }

            Gabagool.Characters.CharacterVisualHost[] hosts =
                FindObjectsByType<Gabagool.Characters.CharacterVisualHost>(FindObjectsSortMode.None);
            for (int i = 0; i < hosts.Length; i++)
            {
                if (hosts[i] != null)
                    CharacterFootsteps.Attach(hosts[i].gameObject);
            }
        }
    }
}
