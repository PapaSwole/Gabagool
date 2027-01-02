using UnityEngine;
using Gabagool.Player;

namespace Gabagool.Progression
{
    /// <summary>
    /// Applies Hustle to the local player's public walk/sprint speeds.
    /// Other effects stay query-only so economy and casino scripts remain unchanged.
    /// </summary>
    public sealed class ProgressionEffectApplier : MonoBehaviour
    {
        private PlayerController _bound;
        private float _baseWalk = 6f;
        private float _baseSprint = 10.5f;
        private bool _captured;

        private void LateUpdate()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || !local.IsSpawned)
            {
                Restore();
                return;
            }

            if (_bound != local)
            {
                Restore();
                _bound = local;
                _baseWalk = local.walkSpeed;
                _baseSprint = local.sprintSpeed;
                _captured = true;
            }

            if (!_captured)
                return;

            float multiplier = ProgressionQuery.GetLocalMoveSpeedMultiplier();
            local.walkSpeed = _baseWalk * multiplier;
            local.sprintSpeed = _baseSprint * multiplier;
        }

        private void OnDisable()
        {
            Restore();
        }

        private void Restore()
        {
            if (_bound != null && _captured)
            {
                _bound.walkSpeed = _baseWalk;
                _bound.sprintSpeed = _baseSprint;
            }

            _bound = null;
            _captured = false;
        }
    }
}
