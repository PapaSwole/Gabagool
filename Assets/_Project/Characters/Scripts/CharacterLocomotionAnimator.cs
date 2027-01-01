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

        public void Bind(Animator animator, CharacterCatalog catalog)
        {
            _animator = animator;
            _catalog = catalog;
            _controller = GetComponent<CharacterController>() ?? GetComponentInParent<CharacterController>();
            _agent = GetComponent<NavMeshAgent>() ?? GetComponentInParent<NavMeshAgent>();
            _lastPosition = transform.position;

            if (_animator == null)
                return;

            _animator.applyRootMotion = false;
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
            bool grounded = MeasureGrounded();
            bool jumping = !grounded;

            if (!_usePlayables && _animator.runtimeAnimatorController != null)
            {
                _animator.SetFloat("Speed", speed);
                _animator.SetBool("Grounded", grounded);
                _animator.SetBool("Jump", jumping);
            }
            else if (_usePlayables)
            {
                int clip = 0;
                if (jumping)
                    clip = 3;
                else if (speed >= runThreshold)
                    clip = 2;
                else if (speed >= walkThreshold)
                    clip = 1;
                SetActiveClip(clip);
            }

            _lastPosition = transform.position;
        }

        private float MeasureSpeed()
        {
            if (_agent != null && _agent.enabled)
                return _agent.velocity.magnitude;
            if (_controller != null)
            {
                Vector3 v = _controller.velocity;
                v.y = 0f;
                return v.magnitude;
            }

            Vector3 delta = transform.position - _lastPosition;
            delta.y = 0f;
            return delta.magnitude / Mathf.Max(Time.deltaTime, 0.0001f);
        }

        private bool MeasureGrounded()
        {
            if (_controller != null)
                return _controller.isGrounded;
            if (_agent != null)
                return _agent.isOnNavMesh && Mathf.Abs(_agent.velocity.y) < 0.4f;
            return true;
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
            _activeClip = index;
        }

        private void OnDestroy()
        {
            if (_graph.IsValid())
                _graph.Destroy();
        }
    }
}
