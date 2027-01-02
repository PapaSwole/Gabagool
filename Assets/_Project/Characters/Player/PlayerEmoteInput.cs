using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Phone;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Local input for sit, emotes, and the emote radial. Writes synced pose through PlayerCharacterAppearance.
    /// </summary>
    public class PlayerEmoteInput : MonoBehaviour
    {
        public static bool RadialOpen { get; private set; }

        private PlayerCharacterAppearance _appearance;
        private bool _sitting;
        private Rect _radial = new Rect(0f, 0f, 280f, 180f);

        private void Awake()
        {
            _appearance = GetComponent<PlayerCharacterAppearance>();
        }

        private void Update()
        {
            if (_appearance == null)
                _appearance = GetComponent<PlayerCharacterAppearance>();
            if (_appearance == null || !_appearance.IsLocalOwner)
                return;
            if (CharacterCreatorScreen.IsOpen || PhoneHudGate.BlocksMouseLook)
            {
                RadialOpen = false;
                return;
            }

            Keyboard kb = Keyboard.current;
            Gamepad pad = Gamepad.current;

            if (kb != null)
            {
                if (kb.digit1Key.wasPressedThisFrame) Play(PlayerEmoteId.Wave);
                if (kb.digit2Key.wasPressedThisFrame) Play(PlayerEmoteId.Cheer);
                if (kb.digit3Key.wasPressedThisFrame) Play(PlayerEmoteId.Dance);
                if (kb.digit4Key.wasPressedThisFrame) Play(PlayerEmoteId.ThumbsUp);
                if (kb.cKey.wasPressedThisFrame) ToggleSit();
                RadialOpen = kb.qKey.isPressed;
            }

            if (pad != null)
            {
                if (pad.dpad.up.wasPressedThisFrame) Play(PlayerEmoteId.Wave);
                if (pad.dpad.right.wasPressedThisFrame) Play(PlayerEmoteId.Cheer);
                if (pad.dpad.down.wasPressedThisFrame) Play(PlayerEmoteId.Dance);
                if (pad.dpad.left.wasPressedThisFrame) Play(PlayerEmoteId.ThumbsUp);
                if (pad.leftShoulder.wasPressedThisFrame) ToggleSit();
            }

            bool phone = false;
            PlayerController player = GetComponent<PlayerController>();
            if (player != null && player.IsSpawned)
                phone = player.IsPhoneOpen.Value;
            _appearance.SetLocalPose(_sitting, phone);
        }

        private void OnGUI()
        {
            if (!RadialOpen)
                return;

            _radial.x = (Screen.width - _radial.width) * 0.5f;
            _radial.y = Screen.height - _radial.height - 48f;
            GUI.Box(_radial, "Emotes  (hold Q)");
            GUILayout.BeginArea(new Rect(_radial.x + 12f, _radial.y + 28f, _radial.width - 24f, _radial.height - 36f));
            if (GUILayout.Button("1  Wave")) Play(PlayerEmoteId.Wave);
            if (GUILayout.Button("2  Cheer")) Play(PlayerEmoteId.Cheer);
            if (GUILayout.Button("3  Dance")) Play(PlayerEmoteId.Dance);
            if (GUILayout.Button("4  Thumbs up")) Play(PlayerEmoteId.ThumbsUp);
            GUILayout.EndArea();
        }

        private void Play(PlayerEmoteId emote)
        {
            if (_appearance != null)
                _appearance.PlayLocalEmote(emote);
        }

        private void ToggleSit()
        {
            _sitting = !_sitting;
        }
    }
}
