using Unity.Netcode;
using UnityEngine;
using UnityEngine.AI;
using Gabagool.Characters;
using Gabagool.Player;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Visible rival tycoon. Server walks; every client dresses the same bespoke look.
    /// </summary>
    public sealed class RivalAgent : NetworkBehaviour
    {
        public NetworkVariable<int> RivalIndex = new NetworkVariable<int>(
            0,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        private NavMeshAgent _agent;
        private CharacterVisualHost _visual;
        private Transform _fallback;
        private float _nextBarkTime;
        private bool _dressed;
        private TextMesh _nameplate;
        private TextMesh _bark;
        private float _barkUntil;
        private Vector3 _fallbackDestination;
        private bool _hasFallbackDestination;

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            RivalIndex.OnValueChanged += OnIndexChanged;
            EnsureMotor();
            Dress();
            EnsureLabels();
            if (RivalDirector.Instance != null)
                RivalDirector.Instance.RegisterAgent(this);
        }

        public override void OnNetworkDespawn()
        {
            RivalIndex.OnValueChanged -= OnIndexChanged;
            if (RivalDirector.Instance != null)
                RivalDirector.Instance.UnregisterAgent(this);
            base.OnNetworkDespawn();
        }

        private void Update()
        {
            if (!_dressed)
                Dress();

            FaceLabels();
            TickBarkFade();
            TickProximityTrashTalk();

            if (!IsServer)
                return;

            if (_agent != null && _agent.enabled && !_agent.isOnNavMesh)
                TryWarpToNavMesh();

            bool onMesh = _agent != null && _agent.enabled && _agent.isOnNavMesh;
            if (!onMesh && _hasFallbackDestination)
            {
                Vector3 next = Vector3.MoveTowards(transform.position, _fallbackDestination, 1.45f * Time.deltaTime);
                Vector3 delta = next - transform.position;
                delta.y = 0f;
                if (delta.sqrMagnitude > 0.0001f)
                    transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(delta), 8f * Time.deltaTime);
                transform.position = next;
            }
        }

        public void SetRivalIndexServer(int index)
        {
            if (!IsServer)
                return;
            RivalIndex.Value = index;
            gameObject.name = "Rival_" + RivalCatalog.Get(index).ShortName.Replace(" ", string.Empty);
        }

        public void SetDestinationServer(Vector3 destination)
        {
            if (!IsServer)
                return;

            EnsureMotor();
            if (_agent != null && _agent.enabled)
            {
                if (!_agent.isOnNavMesh)
                    TryWarpToNavMesh();
                if (_agent.isOnNavMesh)
                {
                    _agent.SetDestination(destination);
                    return;
                }
            }

            _fallbackDestination = destination;
            _hasFallbackDestination = true;
        }

        public void WarpServer(Vector3 position)
        {
            if (!IsServer)
                return;
            EnsureMotor();
            if (_agent != null && _agent.enabled)
            {
                if (NavMesh.SamplePosition(position, out NavMeshHit hit, 4f, NavMesh.AllAreas))
                    _agent.Warp(hit.position);
                else
                    transform.position = position;
            }
            else
            {
                transform.position = position;
            }
        }

        public void SetWorldVisible(bool visible)
        {
            if (_visual != null)
                _visual.SetVisible(visible);
            if (_fallback != null)
                _fallback.gameObject.SetActive(visible);
            if (_nameplate != null)
                _nameplate.gameObject.SetActive(visible);
            if (_bark != null && !visible)
                _bark.gameObject.SetActive(false);

            Collider[] colliders = GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < colliders.Length; i++)
            {
                if (colliders[i] != null)
                    colliders[i].enabled = visible;
            }
        }

        private void OnIndexChanged(int previous, int current)
        {
            _dressed = false;
            Dress();
            EnsureLabels();
        }

        private void EnsureMotor()
        {
            _agent = GetComponent<NavMeshAgent>();
            if (_agent == null)
                _agent = gameObject.AddComponent<NavMeshAgent>();

            _agent.speed = 1.45f;
            _agent.angularSpeed = 240f;
            _agent.acceleration = 8f;
            _agent.radius = 0.36f;
            _agent.height = 1.8f;
            _agent.stoppingDistance = 0.6f;
            _agent.enabled = IsServer;
        }

        private void TryWarpToNavMesh()
        {
            if (_agent == null)
                return;
            if (NavMesh.SamplePosition(transform.position, out NavMeshHit hit, 6f, NavMesh.AllAreas))
                _agent.Warp(hit.position);
        }

        private void Dress()
        {
            CharacterCatalog catalog = CharacterCatalog.Load();
            CharacterAppearance look = RivalCatalog.BuildLook(RivalIndex.Value, catalog);
            if (_visual == null)
                _visual = GetComponent<CharacterVisualHost>() ?? gameObject.AddComponent<CharacterVisualHost>();

            if (catalog != null)
            {
                _visual.Apply(look, catalog);
                if (_visual.VisualRoot != null)
                {
                    _dressed = true;
                    HideFallback();
                    return;
                }
            }

            EnsureFallback(look);
            _dressed = catalog != null && _visual.VisualRoot != null;
        }

        private void EnsureFallback(CharacterAppearance look)
        {
            if (_fallback != null)
                return;

            var capsule = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            capsule.name = "RivalFallback";
            capsule.transform.SetParent(transform, false);
            capsule.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            capsule.transform.localScale = new Vector3(0.7f, 0.9f, 0.7f);
            Collider col = capsule.GetComponent<Collider>();
            if (col != null)
                Destroy(col);
            var renderer = capsule.GetComponent<Renderer>();
            if (renderer != null)
            {
                renderer.material = new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));
                Color tint = look != null ? look.Accent : Color.gray;
                if (renderer.material.HasProperty("_BaseColor"))
                    renderer.material.SetColor("_BaseColor", tint);
                else
                    renderer.material.color = tint;
            }

            _fallback = capsule.transform;
        }

        private void HideFallback()
        {
            if (_fallback != null)
                _fallback.gameObject.SetActive(false);
        }

        private void EnsureLabels()
        {
            RivalDefinition def = RivalCatalog.Get(RivalIndex.Value);
            if (_nameplate == null)
            {
                var go = new GameObject("Nameplate");
                go.transform.SetParent(transform, false);
                go.transform.localPosition = new Vector3(0f, 2.15f, 0f);
                _nameplate = go.AddComponent<TextMesh>();
                _nameplate.anchor = TextAnchor.LowerCenter;
                _nameplate.alignment = TextAlignment.Center;
                _nameplate.characterSize = 0.08f;
                _nameplate.fontSize = 48;
                _nameplate.color = def.Accent;
            }

            _nameplate.text = def.ShortName + "\n" + def.Title;

            if (_bark == null)
            {
                var go = new GameObject("Bark");
                go.transform.SetParent(transform, false);
                go.transform.localPosition = new Vector3(0f, 2.55f, 0f);
                _bark = go.AddComponent<TextMesh>();
                _bark.anchor = TextAnchor.LowerCenter;
                _bark.alignment = TextAlignment.Center;
                _bark.characterSize = 0.07f;
                _bark.fontSize = 42;
                _bark.color = Color.white;
                go.SetActive(false);
            }
        }

        private void FaceLabels()
        {
            Camera cam = Camera.main;
            if (cam == null)
                return;
            if (_nameplate != null)
                _nameplate.transform.rotation = Quaternion.LookRotation(_nameplate.transform.position - cam.transform.position);
            if (_bark != null)
                _bark.transform.rotation = Quaternion.LookRotation(_bark.transform.position - cam.transform.position);
        }

        private void TickBarkFade()
        {
            if (_bark != null && _bark.gameObject.activeSelf && Time.time >= _barkUntil)
                _bark.gameObject.SetActive(false);
        }

        private void TickProximityTrashTalk()
        {
            if (RivalDirector.Instance != null && !RivalDirector.Instance.SessionEnabled.Value)
                return;

            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return;

            float dist = Vector3.Distance(local.transform.position, transform.position);
            if (dist > 4.2f || Time.time < _nextBarkTime)
                return;

            RivalDefinition def = RivalCatalog.Get(RivalIndex.Value);
            string line = def.TrashTalk[Mathf.Abs(RivalIndex.Value + Time.frameCount) % def.TrashTalk.Length];
            ShowBark(line);
            _nextBarkTime = Time.time + 12f;
        }

        private void ShowBark(string line)
        {
            if (_bark == null)
                return;
            _bark.text = line;
            _bark.gameObject.SetActive(true);
            _barkUntil = Time.time + 3.4f;
        }
    }
}
