using UnityEngine;
using Gabagool.Audio;
using Gabagool.Characters;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Lightweight idle / work loop. Uses the catalog idle clip through
    /// CharacterLocomotionAnimator, then overlays small bone motions per role.
    /// </summary>
    [DefaultExecutionOrder(95)]
    public class LAInteriorIdleAnimator : MonoBehaviour
    {
        public LAInteriorStaffRole role = LAInteriorStaffRole.Patron;
        public float barkInterval = 11f;

        private CharacterVisualHost _host;
        private FaceAnimator _face;
        private Transform _chest;
        private Transform _head;
        private Transform _leftArm;
        private Transform _rightArm;
        private Transform _hips;
        private Quaternion _chest0;
        private Quaternion _head0;
        private Quaternion _left0;
        private Quaternion _right0;
        private Quaternion _hips0;
        private float _phase;
        private float _barkTimer;
        private int _seed;
        private bool _bound;
        private GameObject _boundVisual;

        public void Bind(LAInteriorStaffRole staffRole, int seed, CharacterVisualHost host)
        {
            role = staffRole;
            _seed = seed;
            _host = host;
            _phase = (Mathf.Abs(seed) % 1000) * 0.017f;
            _barkTimer = 3.5f + (Mathf.Abs(seed) % 7);
            barkInterval = role == LAInteriorStaffRole.Patron ? 14f : 10f;
            _face = FaceAnimator.EnsureOn(gameObject);
            if (_face != null)
                _face.SetExpression(role == LAInteriorStaffRole.Guard ? FaceExpression.Neutral : FaceExpression.Happy);
        }

        private void LateUpdate()
        {
            Camera cam = Camera.main;
            if (cam != null && Vector3.Distance(cam.transform.position, transform.position) > 26f)
            {
                Restore();
                return;
            }

            EnsureBound();
            if (!_bound)
                return;

            _phase += Time.deltaTime;
            float breathe = Mathf.Sin(_phase * 1.7f) * 2.2f;
            float sway = Mathf.Sin(_phase * 0.9f) * 3.4f;
            float work = WorkAmount();

            if (_hips != null)
                _hips.localRotation = _hips0 * Quaternion.Euler(0f, sway * 0.35f, sway * 0.15f);
            if (_chest != null)
                _chest.localRotation = _chest0 * Quaternion.Euler(breathe, sway * 0.4f, 0f);
            if (_head != null)
                _head.localRotation = _head0 * Quaternion.Euler(Mathf.Sin(_phase * 0.6f) * 4f, Mathf.Sin(_phase * 0.45f) * 10f, 0f);

            ApplyRolePose(work);
            TickBark();
        }

        private void OnDisable()
        {
            Restore();
        }

        private float WorkAmount()
        {
            switch (role)
            {
                case LAInteriorStaffRole.DJ: return Mathf.Sin(_phase * 6.2f);
                case LAInteriorStaffRole.Cook: return Mathf.Sin(_phase * 3.4f);
                case LAInteriorStaffRole.Bartender: return Mathf.Sin(_phase * 2.6f);
                case LAInteriorStaffRole.Cashier: return Mathf.Sin(_phase * 2.1f);
                case LAInteriorStaffRole.Teller: return Mathf.Sin(_phase * 1.8f);
                case LAInteriorStaffRole.Clerk: return Mathf.Sin(_phase * 1.5f);
                case LAInteriorStaffRole.Worker: return Mathf.Sin(_phase * 1.3f);
                case LAInteriorStaffRole.Guard: return Mathf.Sin(_phase * 0.7f);
                case LAInteriorStaffRole.Dealer: return Mathf.Sin(_phase * 2.4f);
                case LAInteriorStaffRole.PitBoss: return Mathf.Sin(_phase * 0.8f);
                case LAInteriorStaffRole.CageCashier: return Mathf.Sin(_phase * 2.0f);
                case LAInteriorStaffRole.Showgirl: return Mathf.Sin(_phase * 3.1f);
                case LAInteriorStaffRole.Performer: return Mathf.Sin(_phase * 2.8f);
                case LAInteriorStaffRole.Officiant: return Mathf.Sin(_phase * 0.9f);
                case LAInteriorStaffRole.PawnBroker: return Mathf.Sin(_phase * 1.6f);
                case LAInteriorStaffRole.BuffetAttendant: return Mathf.Sin(_phase * 1.9f);
                default: return Mathf.Sin(_phase * 1.1f);
            }
        }

        private void ApplyRolePose(float work)
        {
            switch (role)
            {
                case LAInteriorStaffRole.DJ:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-25f + work * 18f, 0f, 12f);
                    if (_leftArm != null)
                        _leftArm.localRotation = _left0 * Quaternion.Euler(-18f - work * 14f, 0f, -10f);
                    if (_chest != null)
                        _chest.localRotation *= Quaternion.Euler(work * 4f, 0f, 0f);
                    break;
                case LAInteriorStaffRole.Cook:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-35f, work * 22f, 8f);
                    if (_leftArm != null)
                        _leftArm.localRotation = _left0 * Quaternion.Euler(-20f, 0f, -6f);
                    break;
                case LAInteriorStaffRole.Bartender:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-28f, work * 26f, 10f);
                    break;
                case LAInteriorStaffRole.Cashier:
                case LAInteriorStaffRole.Teller:
                case LAInteriorStaffRole.Clerk:
                case LAInteriorStaffRole.Dealer:
                case LAInteriorStaffRole.CageCashier:
                case LAInteriorStaffRole.PawnBroker:
                case LAInteriorStaffRole.BuffetAttendant:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-22f + work * 8f, work * 10f, 6f);
                    if (_leftArm != null)
                        _leftArm.localRotation = _left0 * Quaternion.Euler(-16f, 0f, -4f);
                    break;
                case LAInteriorStaffRole.Worker:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-12f + work * 10f, 0f, 8f);
                    break;
                case LAInteriorStaffRole.Guard:
                case LAInteriorStaffRole.PitBoss:
                    if (_head != null)
                        _head.localRotation = _head0 * Quaternion.Euler(0f, Mathf.Sin(_phase * 0.35f) * 18f, 0f);
                    break;
                case LAInteriorStaffRole.Showgirl:
                case LAInteriorStaffRole.Performer:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-20f + work * 16f, 0f, 14f);
                    if (_leftArm != null)
                        _leftArm.localRotation = _left0 * Quaternion.Euler(-16f - work * 12f, 0f, -12f);
                    if (_hips != null)
                        _hips.localRotation *= Quaternion.Euler(0f, work * 8f, 0f);
                    break;
                case LAInteriorStaffRole.Officiant:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-10f + work * 6f, 0f, 4f);
                    break;
                default:
                    if (_rightArm != null)
                        _rightArm.localRotation = _right0 * Quaternion.Euler(-8f + work * 6f, 0f, 4f);
                    if (_face != null && Mathf.Abs(work) > 0.92f)
                        _face.SetSpeaking(true);
                    else if (_face != null)
                        _face.SetSpeaking(false);
                    break;
            }
        }

        private void TickBark()
        {
            _barkTimer -= Time.deltaTime;
            if (_barkTimer > 0f)
                return;
            _barkTimer = barkInterval + (Mathf.Abs(_seed + (int)_phase) % 5);

            Camera cam = Camera.main;
            if (cam != null && Vector3.Distance(cam.transform.position, transform.position) > 14f)
                return;

            string line = BarkLine();
            if (_face != null)
            {
                _face.SetSpeaking(true);
                _face.SetExpression(role == LAInteriorStaffRole.Guard ? FaceExpression.Neutral : FaceExpression.Happy);
            }

            CharacterVoice.Speak(gameObject, line);
        }

        private string BarkLine()
        {
            switch (role)
            {
                case LAInteriorStaffRole.Teller: return "Next, please.";
                case LAInteriorStaffRole.Bartender: return "What can I pour you?";
                case LAInteriorStaffRole.DJ: return "Keep it moving.";
                case LAInteriorStaffRole.Cook: return "Order up.";
                case LAInteriorStaffRole.Cashier: return "I can ring you up.";
                case LAInteriorStaffRole.Clerk: return "Need a hand?";
                case LAInteriorStaffRole.Guard: return "Keep it easy.";
                case LAInteriorStaffRole.Worker: return "On it.";
                case LAInteriorStaffRole.Dealer: return "Place your bets.";
                case LAInteriorStaffRole.PitBoss: return "Table's open.";
                case LAInteriorStaffRole.CageCashier: return "Chips or cash?";
                case LAInteriorStaffRole.Showgirl: return "Enjoy the show.";
                case LAInteriorStaffRole.Performer: return "Thank you, Vegas.";
                case LAInteriorStaffRole.Officiant: return "Right this way.";
                case LAInteriorStaffRole.PawnBroker: return "What are we looking at?";
                case LAInteriorStaffRole.BuffetAttendant: return "Plates are fresh.";
                default: return "Busy night.";
            }
        }

        private void EnsureBound()
        {
            if (_host == null)
                _host = GetComponent<CharacterVisualHost>();
            GameObject visual = _host != null ? _host.VisualRoot : null;
            if (visual == null)
            {
                _bound = false;
                return;
            }

            if (_bound && visual == _boundVisual)
                return;

            Restore();
            _boundVisual = visual;
            Transform root = visual.transform;
            _hips = FindBone(root, "Hips", "hips");
            _chest = FindBone(root, "Chest", "Spine", "Torso");
            _head = FindBone(root, "Head", "head");
            _leftArm = FindBone(root, "UpperArm.L", "LeftArm", "Shoulder.L");
            _rightArm = FindBone(root, "UpperArm.R", "RightArm", "Shoulder.R");
            if (_hips != null) _hips0 = _hips.localRotation;
            if (_chest != null) _chest0 = _chest.localRotation;
            if (_head != null) _head0 = _head.localRotation;
            if (_leftArm != null) _left0 = _leftArm.localRotation;
            if (_rightArm != null) _right0 = _rightArm.localRotation;
            _bound = _chest != null || _head != null;
        }

        private void Restore()
        {
            if (!_bound)
                return;
            if (_hips != null) _hips.localRotation = _hips0;
            if (_chest != null) _chest.localRotation = _chest0;
            if (_head != null) _head.localRotation = _head0;
            if (_leftArm != null) _leftArm.localRotation = _left0;
            if (_rightArm != null) _rightArm.localRotation = _right0;
        }

        private static Transform FindBone(Transform root, params string[] names)
        {
            if (root == null)
                return null;
            Transform[] all = root.GetComponentsInChildren<Transform>(true);
            for (int n = 0; n < names.Length; n++)
            {
                for (int i = 0; i < all.Length; i++)
                {
                    if (all[i] != null && all[i].name == names[n])
                        return all[i];
                }
            }
            return null;
        }
    }
}
