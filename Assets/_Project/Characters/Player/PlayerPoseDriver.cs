using UnityEngine;

namespace Gabagool.Characters
{
    public enum PlayerEmoteId : byte
    {
        None = 0,
        Wave = 1,
        Cheer = 2,
        Dance = 3,
        ThumbsUp = 4
    }

    /// <summary>
    /// Overlays sit, phone-out, emotes, and fallback locomotion on the player rig after the Animator.
    /// </summary>
    [DefaultExecutionOrder(80)]
    public class PlayerPoseDriver : MonoBehaviour
    {
        public PlayerEmoteId Emote;
        public bool Sitting;
        public bool PhoneOut;

        private Animator _animator;
        private CharacterController _controller;
        private Transform _hips;
        private Transform _spine;
        private Transform _chest;
        private Transform _head;
        private Transform _lUpperArm;
        private Transform _rUpperArm;
        private Transform _lLowerArm;
        private Transform _rLowerArm;
        private Transform _lUpperLeg;
        private Transform _rUpperLeg;
        private Transform _lLowerLeg;
        private Transform _rLowerLeg;
        private Vector3 _hipsRest;
        private float _emoteUntil;
        private float _cycle;
        private bool _bound;
        private bool _proceduralLocomotion;

        public void Bind(GameObject visual)
        {
            _animator = visual != null
                ? visual.GetComponent<Animator>() ?? visual.GetComponentInChildren<Animator>()
                : null;
            _controller = GetComponent<CharacterController>() ?? GetComponentInParent<CharacterController>();
            CacheBones(visual != null ? visual.transform : transform);
            _bound = _hips != null;
            _proceduralLocomotion = _animator == null || _animator.runtimeAnimatorController == null;
            if (_hips != null)
                _hipsRest = _hips.localPosition;
        }

        public void PlayEmote(PlayerEmoteId emote, float duration = 2.2f)
        {
            Emote = emote;
            _emoteUntil = Time.time + duration;
        }

        private void LateUpdate()
        {
            if (!_bound)
                return;

            if (Emote != PlayerEmoteId.None && Time.time >= _emoteUntil)
                Emote = PlayerEmoteId.None;

            float speed = 0f;
            bool grounded = true;
            if (_controller != null)
            {
                Vector3 v = _controller.velocity;
                v.y = 0f;
                speed = v.magnitude;
                grounded = _controller.isGrounded;
                // isGrounded reads false while standing still or while the controller is
                // disabled (city spawn hold), which showed the airborne pose on idle players.
                if (!grounded && (!_controller.enabled || Mathf.Abs(_controller.velocity.y) < 0.35f))
                    grounded = true;
            }

            _cycle += Time.deltaTime * Mathf.Lerp(1.4f, 8.5f, Mathf.Clamp01(speed / 8f));

            if (_proceduralLocomotion)
                ApplyLocomotion(speed, grounded);

            if (Sitting)
                ApplySit();
            if (PhoneOut)
                ApplyPhone();
            if (Emote != PlayerEmoteId.None)
                ApplyEmote();
        }

        private void ApplyLocomotion(float speed, bool grounded)
        {
            float swing = Mathf.Sin(_cycle) * Mathf.Clamp01(speed / 4f) * 28f;
            if (!grounded)
            {
                SetLocal(_lUpperLeg, new Vector3(-18f, 0f, 0f));
                SetLocal(_rUpperLeg, new Vector3(-12f, 0f, 0f));
                SetLocal(_lLowerLeg, new Vector3(28f, 0f, 0f));
                SetLocal(_rLowerLeg, new Vector3(22f, 0f, 0f));
                SetLocal(_lUpperArm, new Vector3(0f, 0f, 18f));
                SetLocal(_rUpperArm, new Vector3(0f, 0f, -18f));
                return;
            }

            if (speed < 0.15f)
            {
                float breathe = Mathf.Sin(Time.time * 1.6f) * 2f;
                SetLocal(_spine, new Vector3(breathe, 0f, 0f));
                SetLocal(_lUpperArm, new Vector3(0f, 0f, 8f));
                SetLocal(_rUpperArm, new Vector3(0f, 0f, -8f));
                return;
            }

            SetLocal(_lUpperLeg, new Vector3(swing, 0f, 0f));
            SetLocal(_rUpperLeg, new Vector3(-swing, 0f, 0f));
            SetLocal(_lLowerLeg, new Vector3(Mathf.Max(0f, -swing) * 0.6f, 0f, 0f));
            SetLocal(_rLowerLeg, new Vector3(Mathf.Max(0f, swing) * 0.6f, 0f, 0f));
            SetLocal(_lUpperArm, new Vector3(-swing * 0.7f, 0f, 8f));
            SetLocal(_rUpperArm, new Vector3(swing * 0.7f, 0f, -8f));
        }

        private void ApplySit()
        {
            if (_hips != null)
                _hips.localPosition = _hipsRest + new Vector3(0f, -0.38f, 0.04f);
            SetLocal(_lUpperLeg, new Vector3(-78f, 0f, 0f));
            SetLocal(_rUpperLeg, new Vector3(-78f, 0f, 0f));
            SetLocal(_lLowerLeg, new Vector3(82f, 0f, 0f));
            SetLocal(_rLowerLeg, new Vector3(82f, 0f, 0f));
            SetLocal(_spine, new Vector3(8f, 0f, 0f));
            SetLocal(_lUpperArm, new Vector3(-12f, 0f, 12f));
            SetLocal(_rUpperArm, new Vector3(-12f, 0f, -12f));
        }

        private void ApplyPhone()
        {
            SetLocal(_rUpperArm, new Vector3(-42f, 18f, -28f));
            SetLocal(_rLowerArm, new Vector3(-55f, 0f, 0f));
            if (_head != null)
                _head.localRotation *= Quaternion.Euler(12f, 8f, 0f);
        }

        private void ApplyEmote()
        {
            float wave = Mathf.Sin(Time.time * 10f);
            switch (Emote)
            {
                case PlayerEmoteId.Wave:
                    SetLocal(_rUpperArm, new Vector3(-20f, 0f, -140f));
                    SetLocal(_rLowerArm, new Vector3(0f, 0f, wave * 28f));
                    break;
                case PlayerEmoteId.Cheer:
                    SetLocal(_lUpperArm, new Vector3(-10f, 0f, 150f));
                    SetLocal(_rUpperArm, new Vector3(-10f, 0f, -150f));
                    SetLocal(_lLowerArm, new Vector3(0f, 0f, 12f));
                    SetLocal(_rLowerArm, new Vector3(0f, 0f, -12f));
                    break;
                case PlayerEmoteId.Dance:
                    float sway = Mathf.Sin(Time.time * 6f);
                    SetLocal(_hips, new Vector3(0f, sway * 12f, sway * 6f));
                    SetLocal(_lUpperArm, new Vector3(sway * 25f, 0f, 40f + sway * 20f));
                    SetLocal(_rUpperArm, new Vector3(-sway * 25f, 0f, -40f + sway * 20f));
                    SetLocal(_spine, new Vector3(0f, sway * 10f, 0f));
                    break;
                case PlayerEmoteId.ThumbsUp:
                    SetLocal(_rUpperArm, new Vector3(-50f, 10f, -20f));
                    SetLocal(_rLowerArm, new Vector3(-70f, 0f, 0f));
                    break;
            }
        }

        private void CacheBones(Transform root)
        {
            _hips = Bone(root, HumanBodyBones.Hips, "Hips");
            _spine = Bone(root, HumanBodyBones.Spine, "Spine");
            _chest = Bone(root, HumanBodyBones.Chest, "Chest");
            _head = Bone(root, HumanBodyBones.Head, "Head");
            _lUpperArm = Bone(root, HumanBodyBones.LeftUpperArm, "LeftUpperArm");
            _rUpperArm = Bone(root, HumanBodyBones.RightUpperArm, "RightUpperArm");
            _lLowerArm = Bone(root, HumanBodyBones.LeftLowerArm, "LeftLowerArm");
            _rLowerArm = Bone(root, HumanBodyBones.RightLowerArm, "RightLowerArm");
            _lUpperLeg = Bone(root, HumanBodyBones.LeftUpperLeg, "LeftUpperLeg");
            _rUpperLeg = Bone(root, HumanBodyBones.RightUpperLeg, "RightUpperLeg");
            _lLowerLeg = Bone(root, HumanBodyBones.LeftLowerLeg, "LeftLowerLeg");
            _rLowerLeg = Bone(root, HumanBodyBones.RightLowerLeg, "RightLowerLeg");
        }

        private Transform Bone(Transform root, HumanBodyBones human, string fallback)
        {
            if (_animator != null && _animator.avatar != null && _animator.isHuman)
            {
                Transform bone = _animator.GetBoneTransform(human);
                if (bone != null)
                    return bone;
            }

            return PlayerProceduralHuman.FindNamed(root, fallback);
        }

        private static void SetLocal(Transform bone, Vector3 euler)
        {
            if (bone != null)
                bone.localRotation = Quaternion.Euler(euler);
        }
    }
}
