using UnityEngine;
using Gabagool.Audio;
using Gabagool.NPC;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Blink, look-at, expression presets, and a simple speaking mouth flap.
    /// Uses blendshapes when the mesh has them, otherwise moves face parts.
    /// </summary>
    [DefaultExecutionOrder(90)]
    public class FaceAnimator : MonoBehaviour
    {
        public const float FullRateDistance = 12f;
        public const float MaxAnimateDistance = 25f;

        public FaceExpression Expression => _expression;
        public bool IsSpeaking => _speaking;
        public Transform Head => _head;

        private CharacterVisualHost _host;
        private FaceSpeakingSignal _signal;
        private PedestrianWalker _walker;
        private AudioSource _audio;
        private readonly FaceBlendshapeDriver _blend = new FaceBlendshapeDriver();
        private readonly FacePartRig _parts = new FacePartRig();
        private GameObject _boundVisual;
        private Transform _head;
        private Renderer[] _renderers = System.Array.Empty<Renderer>();
        private float _logicAccum;
        private FaceExpression _expression = FaceExpression.Neutral;
        private FaceExpression _appliedExpression = FaceExpression.Neutral;
        private float _expressionWeight = 1f;
        private bool _manualSpeaking;
        private bool _speaking;
        private float _blink;
        private float _blinkTimer;
        private float _blinkPhase;
        private int _blinksLeft;
        private float _lookX;
        private float _lookY;
        private float _headYaw;
        private float _headPitch;
        private float _jaw;
        private float _saccadeX;
        private float _saccadeY;
        private float _saccadeTimer;
        private float _logicTimer;
        private int _frameOffset;
        private bool _bound;
        private System.Reflection.PropertyInfo[] _speakProps;
        private System.Reflection.FieldInfo[] _speakFields;
        private bool _hooksCached;

        public static FaceAnimator EnsureOn(GameObject go)
        {
            if (go == null)
                return null;
            FaceAnimator face = go.GetComponent<FaceAnimator>();
            if (face == null)
                face = go.AddComponent<FaceAnimator>();
            return face;
        }

        public void SetSpeaking(bool speaking)
        {
            _manualSpeaking = speaking;
            _speaking = speaking || ReadAutoSpeaking();
        }

        public void SetExpression(FaceExpression expression)
        {
            _expression = expression;
        }

        private void Awake()
        {
            _host = GetComponent<CharacterVisualHost>();
            _signal = GetComponent<FaceSpeakingSignal>();
            _walker = GetComponent<PedestrianWalker>();
            _audio = GetComponent<AudioSource>();
            _frameOffset = Mathf.Abs(GetInstanceID()) % 4;
            _blinkTimer = Random.Range(0.4f, 2.8f);
            FaceRuntimeBootstrap.Register(this);
        }

        private void OnEnable()
        {
            FaceRuntimeBootstrap.Register(this);
        }

        private void OnDisable()
        {
            RestoreAll();
            FaceRuntimeBootstrap.Unregister(this);
        }

        private void OnDestroy()
        {
            RestoreAll();
            FaceRuntimeBootstrap.Unregister(this);
        }

        private void LateUpdate()
        {
            EnsureBound();
            if (!_bound)
                return;

            Camera cam = FaceRuntimeBootstrap.ViewCamera;
            if (cam == null)
                return;

            float distance = Vector3.Distance(cam.transform.position, transform.position);
            if (distance > MaxAnimateDistance || !IsVisible())
            {
                RestoreAll();
                return;
            }

            _logicAccum += Time.deltaTime;
            _logicTimer -= Time.deltaTime;
            bool reduced = distance > FullRateDistance;
            if (!reduced || _logicTimer <= 0f)
            {
                if (reduced)
                    _logicTimer = 0.12f;
                TickLogic(distance, Mathf.Max(_logicAccum, 0.0001f));
                _logicAccum = 0f;
            }

            ApplyPose();
        }

        private void TickLogic(float distance, float dt)
        {
            _speaking = _manualSpeaking || ReadAutoSpeaking();
            TickBlink(dt);
            TickLook(distance, dt);
            TickJaw(dt);
            if (_appliedExpression != _expression)
            {
                _expressionWeight = 0f;
                _appliedExpression = _expression;
            }
            _expressionWeight = Mathf.MoveTowards(_expressionWeight, 1f, dt * 6f);
        }

        private void TickBlink(float dt)
        {
            dt = Mathf.Max(dt, 0.0001f);
            if (_blinkPhase > 0f)
            {
                _blinkPhase -= dt;
                float t = 1f - Mathf.Clamp01(_blinkPhase / 0.12f);
                _blink = t < 0.5f ? t * 2f : (1f - t) * 2f;
                if (_blinkPhase <= 0f)
                {
                    _blink = 0f;
                    if (_blinksLeft > 0)
                    {
                        _blinksLeft--;
                        _blinkPhase = 0.10f;
                    }
                    else
                    {
                        _blinkTimer = Random.Range(2.1f, 6.2f);
                    }
                }
                return;
            }

            _blink = 0f;
            _blinkTimer -= dt;
            if (_blinkTimer <= 0f)
            {
                _blinkPhase = Random.Range(0.09f, 0.14f);
                _blinksLeft = Random.value < 0.18f ? 1 : 0;
            }
        }

        private void TickLook(float distance, float dt)
        {
            Vector3 target;
            float weight;
            if (!TryPickLookTarget(out target, out weight))
            {
                _saccadeTimer -= dt;
                if (_saccadeTimer <= 0f)
                {
                    _saccadeX = Random.Range(-0.35f, 0.35f);
                    _saccadeY = Random.Range(-0.18f, 0.22f);
                    _saccadeTimer = Random.Range(0.7f, 2.4f);
                }
                _lookX = Mathf.Lerp(_lookX, _saccadeX, 0.18f);
                _lookY = Mathf.Lerp(_lookY, _saccadeY, 0.18f);
                _headYaw = Mathf.Lerp(_headYaw, _saccadeX * 8f, 0.12f);
                _headPitch = Mathf.Lerp(_headPitch, -_saccadeY * 6f, 0.12f);
                return;
            }

            Transform head = _head != null ? _head : transform;
            Vector3 local = head.InverseTransformDirection((target - head.position).normalized);
            float yaw = Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg;
            float pitch = -Mathf.Atan2(local.y, new Vector2(local.x, local.z).magnitude) * Mathf.Rad2Deg;
            yaw = Mathf.Clamp(yaw, -32f, 32f);
            pitch = Mathf.Clamp(pitch, -18f, 16f);
            float lookScale = distance > FullRateDistance ? 0.7f : 1f;
            _lookX = Mathf.Lerp(_lookX, Mathf.Clamp(yaw / 32f, -1f, 1f) * lookScale, 0.28f);
            _lookY = Mathf.Lerp(_lookY, Mathf.Clamp(-pitch / 18f, -1f, 1f) * lookScale, 0.28f);
            _headYaw = Mathf.Lerp(_headYaw, yaw * 0.45f * weight, 0.22f);
            _headPitch = Mathf.Lerp(_headPitch, pitch * 0.40f * weight, 0.22f);
        }

        private bool TryPickLookTarget(out Vector3 target, out float weight)
        {
            target = Vector3.zero;
            weight = 1f;

            FaceAnimator speaker = FaceRuntimeBootstrap.FindNearbySpeaker(this, 8.5f);
            if (speaker != null)
            {
                target = speaker.LookPoint();
                return true;
            }

            GameObject voiceSpeaker = CharacterVoice.ActiveSpeaker;
            if (voiceSpeaker != null && voiceSpeaker != gameObject &&
                Vector3.Distance(voiceSpeaker.transform.position, transform.position) < 8.5f)
            {
                FaceAnimator voiceFace = voiceSpeaker.GetComponent<FaceAnimator>();
                target = voiceFace != null ? voiceFace.LookPoint() : voiceSpeaker.transform.position + Vector3.up * 1.55f;
                return true;
            }

            Transform dialogue = FaceRuntimeBootstrap.DialogueSpeaker;
            if (dialogue != null && dialogue != transform && Vector3.Distance(dialogue.position, transform.position) < 6.5f)
            {
                target = dialogue.position + Vector3.up * 1.55f;
                return true;
            }

            PlayerController local = PlayerController.LocalPlayer;
            bool isPlayer = GetComponent<PlayerController>() != null;
            if (!isPlayer && local != null)
            {
                float d = Vector3.Distance(local.transform.position, transform.position);
                if (d < 10f)
                {
                    target = local.transform.position + Vector3.up * 1.55f;
                    weight = 0.9f;
                    return true;
                }
            }

            Camera cam = FaceRuntimeBootstrap.ViewCamera;
            if (cam != null)
            {
                target = cam.transform.position;
                weight = isPlayer ? 0.35f : 0.7f;
                return true;
            }

            return false;
        }

        private void TickJaw(float dt)
        {
            if (!_speaking)
            {
                _jaw = Mathf.MoveTowards(_jaw, 0f, dt * 8f);
                return;
            }

            float t = Time.time * 11.5f + _frameOffset;
            float flap = 0.18f + 0.55f * Mathf.Abs(Mathf.Sin(t)) * (0.65f + 0.35f * Mathf.Sin(t * 0.37f));
            _jaw = Mathf.Lerp(_jaw, flap, 0.45f);
        }

        private void ApplyPose()
        {
            _blend.Apply(_blink, _lookX, _lookY, _jaw, _appliedExpression, _expressionWeight);
            _parts.Apply(_blink, _lookX, _lookY, _jaw, _appliedExpression, _expressionWeight);
            ApplyHeadLook();
        }

        private void ApplyHeadLook()
        {
            if (_head == null)
                return;
            _head.localRotation = _head.localRotation * Quaternion.Euler(_headPitch, _headYaw, 0f);
        }

        private void EnsureBound()
        {
            if (_host == null)
                _host = GetComponent<CharacterVisualHost>();

            GameObject visual = ResolveVisual();
            if (visual == null)
            {
                if (_bound)
                    RestoreAll();
                _bound = false;
                _boundVisual = null;
                return;
            }

            bool visualChanged = visual != _boundVisual;
            bool authoredReady = FaceMeshUtil.FindNamed(visual.transform, "PD_EyeL") != null &&
                                 FaceMeshUtil.FindNamed(visual.transform, "FA_LidL") == null;
            if (!visualChanged && !authoredReady && _bound)
                return;

            RestoreAll();
            _boundVisual = visual;
            _head = FaceMeshUtil.FindHead(visual);
            CharacterAppearance look = _host != null ? _host.Appearance : null;
            FaceOverlayFactory.Ensure(visual, _head, look);
            _blend.Bind(visual);
            _parts.Bind(visual.transform, _head);
            _renderers = visual.GetComponentsInChildren<Renderer>(true);
            _bound = _head != null;
            CacheSpeakingHooks();
        }

        private GameObject ResolveVisual()
        {
            if (_host != null && _host.VisualRoot != null)
                return _host.VisualRoot;

            CharacterLocomotionAnimator locomotion = GetComponentInChildren<CharacterLocomotionAnimator>();
            if (locomotion != null)
                return locomotion.gameObject;

            Transform named = FaceMeshUtil.FindNamed(transform, "CharacterVisual");
            return named != null ? named.gameObject : null;
        }

        private void RestoreAll()
        {
            _parts.Restore();
            _blend.ResetWeights();
        }

        private bool IsVisible()
        {
            if (_renderers != null && _renderers.Length > 0)
            {
                for (int i = 0; i < _renderers.Length; i++)
                {
                    Renderer renderer = _renderers[i];
                    if (renderer != null && renderer.enabled && renderer.isVisible)
                        return true;
                }
                return false;
            }

            var self = GetComponentInChildren<Renderer>();
            return self != null && self.isVisible;
        }

        public Vector3 LookPoint()
        {
            if (_head != null)
                return _head.position;
            return transform.position + Vector3.up * 1.55f;
        }

        private bool ReadAutoSpeaking()
        {
            if (_signal == null)
                _signal = GetComponent<FaceSpeakingSignal>();
            if (_signal != null && _signal.Speaking)
                return true;

            if (_walker == null)
                _walker = GetComponent<PedestrianWalker>();
            if (_walker != null && _walker.ConversationHold)
                return true;

            if (FaceRuntimeBootstrap.IsDialogueSpeaker(this))
                return true;

            if (CharacterVoice.IsSpeaking(gameObject))
                return true;
            if (CharacterVoice.ActiveSpeaker == gameObject)
                return true;

            CharacterVoiceSession session = GetComponent<CharacterVoiceSession>();
            if (session != null && session.IsActive)
                return true;

            if (_audio == null)
                _audio = GetComponent<AudioSource>() ?? GetComponentInChildren<AudioSource>();
            if (_audio != null && _audio.isPlaying)
                return true;

            return ReadReflectedSpeaking();
        }

        private void CacheSpeakingHooks()
        {
            if (_hooksCached)
                return;
            _hooksCached = true;
            var props = new System.Collections.Generic.List<System.Reflection.PropertyInfo>();
            var fields = new System.Collections.Generic.List<System.Reflection.FieldInfo>();
            MonoBehaviour[] behaviours = GetComponents<MonoBehaviour>();
            for (int i = 0; i < behaviours.Length; i++)
            {
                MonoBehaviour behaviour = behaviours[i];
                if (behaviour == null || behaviour == this)
                    continue;
                System.Type type = behaviour.GetType();
                CollectSpeakMembers(type, props, fields);
            }
            _speakProps = props.ToArray();
            _speakFields = fields.ToArray();
        }

        private static void CollectSpeakMembers(System.Type type, System.Collections.Generic.List<System.Reflection.PropertyInfo> props, System.Collections.Generic.List<System.Reflection.FieldInfo> fields)
        {
            const System.Reflection.BindingFlags flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
            string[] names = { "IsSpeaking", "Speaking", "IsTalking", "Talking" };
            for (int i = 0; i < names.Length; i++)
            {
                var prop = type.GetProperty(names[i], flags);
                if (prop != null && prop.PropertyType == typeof(bool) && prop.CanRead)
                    props.Add(prop);
                var field = type.GetField(names[i], flags);
                if (field != null && field.FieldType == typeof(bool))
                    fields.Add(field);
            }
        }

        private bool ReadReflectedSpeaking()
        {
            CacheSpeakingHooks();
            MonoBehaviour[] behaviours = null;
            if ((_speakProps != null && _speakProps.Length > 0) || (_speakFields != null && _speakFields.Length > 0))
                behaviours = GetComponents<MonoBehaviour>();
            if (behaviours == null)
                return false;

            if (_speakProps != null)
            {
                for (int i = 0; i < _speakProps.Length; i++)
                {
                    object value = ReadMember(_speakProps[i], behaviours);
                    if (value is bool flag && flag)
                        return true;
                }
            }

            if (_speakFields != null)
            {
                for (int i = 0; i < _speakFields.Length; i++)
                {
                    object value = ReadField(_speakFields[i], behaviours);
                    if (value is bool flag && flag)
                        return true;
                }
            }

            return false;
        }

        private static object ReadMember(System.Reflection.PropertyInfo prop, MonoBehaviour[] behaviours)
        {
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] != null && prop.DeclaringType.IsInstanceOfType(behaviours[i]))
                    return prop.GetValue(behaviours[i], null);
            }
            return null;
        }

        private static object ReadField(System.Reflection.FieldInfo field, MonoBehaviour[] behaviours)
        {
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] != null && field.DeclaringType.IsInstanceOfType(behaviours[i]))
                    return field.GetValue(behaviours[i]);
            }
            return null;
        }
    }
}
