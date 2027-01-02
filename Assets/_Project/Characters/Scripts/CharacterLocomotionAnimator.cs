using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Playables;
using UnityEngine.Animations;

namespace Gabagool.Characters
{
    /// <summary>
    /// Drives idle / walk / run / jump from movement speed and grounded state.
    /// Uses the catalog AnimatorController when present, otherwise AnimationPlayables.
    /// </summary>
    public class CharacterLocomotionAnimator : MonoBehaviour
    {
        public float walkThreshold = 0.15f;
        public float runThreshold = 4.2f;

        private Animator _animator;
        private CharacterCatalog _catalog;
        private CharacterController _controller;
        private NavMeshAgent _agent;
        private Vector3 _lastPosition;
        private PlayableGraph _graph;
        private AnimationMixerPlayable _mixer;
        private AnimationClipPlayable[] _clipPlayables;
        private int _activeClip = -1;
        private bool _usePlayables;
        private float _smoothedSpeed;
        private float _ungroundedTime;
        private float _lastY;
        private bool _hasLastY;
        private Transform _root;

        public void Bind(Animator animator, CharacterCatalog catalog)
        {
            _animator = animator;
            _catalog = catalog;
            _controller = GetComponent<CharacterController>() ?? GetComponentInParent<CharacterController>();
            _agent = GetComponent<NavMeshAgent>() ?? GetComponentInParent<NavMeshAgent>();
            _lastPosition = transform.position;
            _smoothedSpeed = 0f;
            var pc = GetComponentInParent<Gabagool.Player.PlayerController>();
            _root = pc != null ? pc.transform : (transform.parent != null ? transform.parent : transform);
            _hasLastY = false;
            _ungroundedTime = 0f;

            if (_animator == null)
                return;

            _animator.applyRootMotion = false;
            // CullUpdateTransforms stops writing bone poses whenever Unity thinks the
            // skinned meshes are off-screen, which froze the legs mid-stride. Keep animating.
            _animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            _animator.speed = 1f;
            if (_catalog != null && _catalog.locomotionController != null)
            {
                _animator.runtimeAnimatorController = _catalog.locomotionController;
                _usePlayables = false;
            }
            else
            {
                BuildPlayables();
            }
        }

        private void Update()
        {
            if (_animator == null)
                return;

            float speed = MeasureSpeed();
            // Smooth so a single zero-delta frame (network interpolation, frame hitches)
            // does not drop a remote player back to idle.
            _smoothedSpeed = Mathf.Lerp(_smoothedSpeed, speed, 1f - Mathf.Exp(-12f * Time.deltaTime));
            if (speed > _smoothedSpeed)
                _smoothedSpeed = speed;
            float driveSpeed = Mathf.Max(speed, _smoothedSpeed * 0.5f);

            bool grounded = MeasureGrounded();
            bool jumping = !grounded;

            if (!_usePlayables && _animator.runtimeAnimatorController != null)
            {
                if (_animator.speed <= 0f)
                    _animator.speed = 1f;
                _animator.SetFloat("Speed", driveSpeed);
                _animator.SetBool("Grounded", grounded);
                _animator.SetBool("Jump", jumping);
                KeepLocomotionLooping(driveSpeed);
            }
            else if (_usePlayables)
            {
                int clip = 0;
                if (jumping)
                    clip = 3;
                else if (driveSpeed >= runThreshold)
                    clip = 2;
                else if (driveSpeed >= walkThreshold)
                    clip = 1;
                SetActiveClip(clip);
                KeepPlayableLooping(clip);
            }

            _lastPosition = transform.position;
        }

        /// <summary>
        /// Safety net: if a locomotion clip was imported without Loop Time it stops on its
        /// last frame while the player keeps moving. Restart it so the legs keep cycling.
        /// </summary>
        private void KeepLocomotionLooping(float speed)
        {
            if (_animator.IsInTransition(0))
                return;
            AnimatorStateInfo info = _animator.GetCurrentAnimatorStateInfo(0);
            AnimatorClipInfo[] clips = _animator.GetCurrentAnimatorClipInfo(0);
            if (clips == null || clips.Length == 0 || clips[0].clip == null)
                return;
            if (clips[0].clip.isLooping)
                return;
            if (info.normalizedTime < 1f)
                return;
            bool moving = speed >= walkThreshold;
            bool idle = info.IsName("Idle");
            if (!moving && !idle)
                return;
            _animator.Play(info.fullPathHash, 0, info.normalizedTime % 1f);
        }

        private void KeepPlayableLooping(int clip)
        {
            if (_clipPlayables == null || clip < 0 || clip >= _clipPlayables.Length)
                return;
            AnimationClipPlayable playable = _clipPlayables[clip];
            if (!playable.IsValid())
                return;
            AnimationClip animation = playable.GetAnimationClip();
            if (animation == null || animation.isLooping || animation.length <= 0f)
                return;
            double t = playable.GetTime();
            if (t >= animation.length)
                playable.SetTime(t % animation.length);
        }

        private float MeasureSpeed()
        {
            float speed = 0f;
            if (_agent != null && _agent.enabled && _agent.isOnNavMesh)
                speed = Mathf.Max(speed, _agent.velocity.magnitude);

            // Remote players are moved by network sync, so their CharacterController is
            // usually disabled and reports zero velocity. Fall back to world displacement.
            if (_controller != null && _controller.enabled)
            {
                Vector3 v = _controller.velocity;
                v.y = 0f;
                speed = Mathf.Max(speed, v.magnitude);
            }

            Vector3 delta = transform.position - _lastPosition;
            delta.y = 0f;
            float dt = Mathf.Max(Time.deltaTime, 0.0001f);
            float positional = delta.magnitude / dt;
            // Ignore teleports (spawn, respawn, scene moves).
            if (positional < 30f)
                speed = Mathf.Max(speed, positional);
            return speed;
        }

        /// <summary>
        /// Standing still must never show the jump/fall pose. CharacterController.isGrounded
        /// is unreliable while idle (no downward Move that frame), remote players are moved by
        /// network sync, and the controller is disabled while the city holds players at spawn.
        /// Treat the character as airborne only when it is clearly off the ground.
        /// </summary>
        private bool MeasureGrounded()
        {
            bool raw = RawGrounded();
            if (raw)
            {
                _ungroundedTime = 0f;
                return true;
            }
            _ungroundedTime += Time.deltaTime;
            // Ride out brief dropouts (steps, slopes, network jitter).
            return _ungroundedTime < 0.2f;
        }

        private bool RawGrounded()
        {
            Transform root = _root != null ? _root : transform;
            float y = root.position.y;
            float dy = _hasLastY ? y - _lastY : 0f;
            _lastY = y;
            _hasLastY = true;
            float dt = Mathf.Max(Time.deltaTime, 0.0001f);
            float verticalSpeed = dy / dt;

            if (_controller != null && _controller.enabled && _controller.isGrounded)
                return true;

            // Not moving vertically: standing, or held in place. Not a fall.
            if (Mathf.Abs(verticalSpeed) < 0.35f)
                return true;

            if (_controller != null && !_controller.enabled)
            {
                // Held by the city loader or driven remotely: only airborne if there is no floor close below.
                return HasFloorBelow(root, 0.6f) || verticalSpeed > -0.35f;
            }

            if (_agent != null && _agent.enabled)
                return _agent.isOnNavMesh || HasFloorBelow(root, 0.6f);

            // Remote player moved by NetworkTransform: grounded if a floor is right below the feet.
            if (HasFloorBelow(root, 0.45f))
                return true;

            return false;
        }

        private bool HasFloorBelow(Transform root, float distance)
        {
            Vector3 origin = root.position + Vector3.up * 0.5f;
            RaycastHit[] hits = Physics.RaycastAll(origin, Vector3.down, 0.5f + distance, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < hits.Length; i++)
            {
                Transform h = hits[i].collider != null ? hits[i].collider.transform : null;
                if (h == null)
                    continue;
                if (h == root || h.IsChildOf(root) || root.IsChildOf(h))
                    continue;
                if (hits[i].collider is CharacterController)
                    continue;
                return true;
            }
            return false;
        }

        private void BuildPlayables()
        {
            if (_catalog == null || _animator == null)
                return;

            AnimationClip[] clips =
            {
                _catalog.idleClip,
                _catalog.walkClip,
                _catalog.runClip != null ? _catalog.runClip : _catalog.sprintClip,
                _catalog.jumpLoopClip != null ? _catalog.jumpLoopClip : _catalog.jumpStartClip
            };

            bool any = false;
            for (int i = 0; i < clips.Length; i++)
            {
                if (clips[i] != null)
                    any = true;
            }
            if (!any)
                return;

            _graph = PlayableGraph.Create("GabagoolCharacterLocomotion");
            _graph.SetTimeUpdateMode(DirectorUpdateMode.GameTime);
            var output = AnimationPlayableOutput.Create(_graph, "Locomotion", _animator);
            _mixer = AnimationMixerPlayable.Create(_graph, clips.Length);
            _clipPlayables = new AnimationClipPlayable[clips.Length];
            for (int i = 0; i < clips.Length; i++)
            {
                AnimationClip clip = clips[i] != null ? clips[i] : clips[0];
                if (clip == null)
                    continue;
                _clipPlayables[i] = AnimationClipPlayable.Create(_graph, clip);
                _graph.Connect(_clipPlayables[i], 0, _mixer, i);
                _mixer.SetInputWeight(i, i == 0 ? 1f : 0f);
            }

            output.SetSourcePlayable(_mixer);
            _graph.Play();
            _usePlayables = true;
            _activeClip = 0;
        }

        private void SetActiveClip(int index)
        {
            if (!_mixer.IsValid() || index == _activeClip)
                return;
            int count = _mixer.GetInputCount();
            for (int i = 0; i < count; i++)
                _mixer.SetInputWeight(i, i == index ? 1f : 0f);
            if (_clipPlayables != null && index >= 0 && index < _clipPlayables.Length && _clipPlayables[index].IsValid())
                _clipPlayables[index].SetTime(0);
            _activeClip = index;
        }

        private void OnDestroy()
        {
            if (_graph.IsValid())
                _graph.Destroy();
        }
    }
}
