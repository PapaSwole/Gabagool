using System;
using Unity.Netcode;
using UnityEngine;
using Gabagool.Casino.Math;
using Gabagool.Player;

namespace Gabagool.Casino
{
    /// <summary>
    /// Networked slot cabinet. Clients request a spin; the server debits the company wallet,
    /// rolls with a securely seeded System.Random, evaluates the paytable, then replicates
    /// the landed symbols so every peer sees the same result.
    ///
    /// NGO 3.3 removed legacy ServerRpc compile support for ownership flags, so the spin
    /// request uses [Rpc(SendTo.Server)] — the 3.3 equivalent of ServerRpc.
    /// </summary>
    public class SlotMachine : NetworkBehaviour
    {
        public const float DefaultInteractRange = 2.5f;
        public const int DefaultBet = 10;

        [Header("Rules")]
        public SlotPaytable paytable;
        public int betAmount = DefaultBet;
        public float interactRange = DefaultInteractRange;
        public float spinDuration = 2.1f;

        [Header("Ownership")]
        [Tooltip("Company that owns this cabinet / casino. -1 means unowned. House profit still accrues.")]
        public int ownerCompanyId = -1;

        [Header("Optional presentation")]
        public AudioClip winClip;
        public AudioClip loseClip;
        public AudioClip spinClip;

        public NetworkVariable<byte> Reel0 = new NetworkVariable<byte>(
            (byte)SlotSymbol.Bar, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<byte> Reel1 = new NetworkVariable<byte>(
            (byte)SlotSymbol.Bar, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<byte> Reel2 = new NetworkVariable<byte>(
            (byte)SlotSymbol.Bar, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<int> SpinSequence = new NetworkVariable<int>(
            0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<int> LastPayout = new NetworkVariable<int>(
            0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<int> LastCompanyId = new NetworkVariable<int>(
            -1, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<int> HouseProfit = new NetworkVariable<int>(
            0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);
        public NetworkVariable<bool> IsSpinning = new NetworkVariable<bool>(
            false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Server);

        public int BetAmount => Mathf.Max(1, betAmount);
        public float InteractRange => interactRange > 0.1f ? interactRange : DefaultInteractRange;

        private Transform[] _reels = new Transform[SlotPaytableData.ReelCount];
        private Renderer[] _reelRenderers = new Renderer[SlotPaytableData.ReelCount];
        private TextMesh[] _reelLabels = new TextMesh[SlotPaytableData.ReelCount];
        private Light _winLight;
        private AudioSource _audio;
        private Material[] _reelMaterials = new Material[SlotPaytableData.ReelCount];

        private bool _localAnimating;
        private float _spinElapsed;
        private int _animatedSequence = -1;
        private SlotSymbol[] _landed = { SlotSymbol.Bar, SlotSymbol.Bar, SlotSymbol.Bar };
        private float _flashUntil;
        private AudioClip _generatedWinClip;
        private AudioClip _generatedLoseClip;
        private float _serverSpinUnlockTime;

        private void Awake()
        {
            SlotMachineFactory.BuildVisuals(transform);
            CacheVisuals();
            SlotMachineLabelVisuals.Install(this);
        }

        public void CacheVisuals()
        {
            for (int i = 0; i < SlotPaytableData.ReelCount; i++)
            {
                Transform reel = transform.Find(SlotMachineFactory.ReelPrefix + i);
                _reels[i] = reel;
                _reelRenderers[i] = reel != null ? reel.GetComponent<Renderer>() : null;
                Transform label = transform.Find("SymbolLabel_" + i);
                if (label == null)
                {
                    // Factory names labels SymbolLabel; find by reel x order.
                    label = FindLabelForReel(i);
                }
                _reelLabels[i] = label != null ? label.GetComponent<TextMesh>() : null;
            }

            Transform lightT = transform.Find("WinLight");
            _winLight = lightT != null ? lightT.GetComponent<Light>() : GetComponentInChildren<Light>();
            _audio = GetComponent<AudioSource>();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            CasinoWallet.EnsureStub();
            SpinSequence.OnValueChanged += OnSpinSequenceChanged;
            ApplyLandedSymbols(Reel0.Value, Reel1.Value, Reel2.Value);
        }

        public override void OnNetworkDespawn()
        {
            SpinSequence.OnValueChanged -= OnSpinSequenceChanged;
            base.OnNetworkDespawn();
        }

        public override void OnDestroy()
        {
            for (int i = 0; i < _reelMaterials.Length; i++)
            {
                if (_reelMaterials[i] != null)
                    Destroy(_reelMaterials[i]);
            }

            if (_generatedWinClip != null) Destroy(_generatedWinClip);
            if (_generatedLoseClip != null) Destroy(_generatedLoseClip);
            base.OnDestroy();
        }

        private void Update()
        {
            if (IsServer && IsSpinning.Value && Time.time >= _serverSpinUnlockTime)
                IsSpinning.Value = false;

            AnimateReels();
            UpdateWinLight();
        }

        public bool IsLocalPlayerInRange()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null) return false;
            return Vector3.Distance(local.transform.position, transform.position) <= InteractRange;
        }

        public void RequestSpinFromLocalPlayer()
        {
            if (!IsSpawned || !IsLocalPlayerInRange()) return;
            if (IsSpinning.Value || _localAnimating) return;
            RequestSpinRpc();
        }

        public void RequestCashSnapshotFromLocalPlayer()
        {
            if (!IsSpawned) return;
            RequestCashRpc();
        }

        /// <summary>
        /// Client -> server spin request. NGO 3.3 Rpc equivalent of ServerRpc(RequireOwnership = false).
        /// </summary>
        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void RequestSpinRpc(RpcParams rpcParams = default)
        {
            if (!IsServer) return;

            ulong senderId = rpcParams.Receive.SenderClientId;
            if (!TryGetPlayer(senderId, out PlayerController player))
            {
                NotifySpinRejectedRpc("No player object", RpcTarget.Single(senderId, RpcTargetUse.Temp));
                return;
            }

            float distance = Vector3.Distance(player.transform.position, transform.position);
            if (distance > InteractRange + 0.35f)
            {
                NotifySpinRejectedRpc("Too far from the machine", RpcTarget.Single(senderId, RpcTargetUse.Temp));
                return;
            }

            if (IsSpinning.Value)
            {
                NotifySpinRejectedRpc("Machine is spinning", RpcTarget.Single(senderId, RpcTargetUse.Temp));
                return;
            }

            SlotPaytableData data = ResolvePaytable();
            if (!SlotPaytableMath.TryValidate(data, out string error))
            {
                Debug.LogError("[Gabagool] Slot paytable invalid: " + error);
                NotifySpinRejectedRpc("Paytable misconfigured", RpcTarget.Single(senderId, RpcTargetUse.Temp));
                return;
            }

            int companyId = player.CompanyId.Value;
            int bet = BetAmount;
            ICasinoWallet wallet = CasinoWallet.Current;
            if (!wallet.TryDebit(companyId, bet))
            {
                NotifySpinRejectedRpc("Not enough cash", RpcTarget.Single(senderId, RpcTargetUse.Temp));
                BroadcastCashRpc(companyId, wallet.GetBalance(companyId));
                return;
            }

            System.Random rng = SlotMachineSecureRng.Create();
            var symbols = new SlotSymbol[SlotPaytableData.ReelCount];

            // Kid-safe table from the economy design (category odds, gross payouts on a $10 bet).
            int payout = KidSafeSlotTable.Spin(rng, bet, symbols, out KidSafeSlotTable.Outcome outcome);
            if (payout > 0)
                wallet.Credit(companyId, payout);

            int houseDelta = bet - payout;
            HouseProfit.Value += houseDelta;
            LastPayout.Value = payout;
            LastCompanyId.Value = companyId;
            Reel0.Value = (byte)symbols[0];
            Reel1.Value = (byte)symbols[1];
            Reel2.Value = (byte)symbols[2];
            IsSpinning.Value = true;
            _serverSpinUnlockTime = Time.time + spinDuration;
            SpinSequence.Value = SpinSequence.Value + 1;

            BroadcastCashRpc(companyId, wallet.GetBalance(companyId));
            PlaySpinRpc(Reel0.Value, Reel1.Value, Reel2.Value, payout, companyId, SpinSequence.Value);

            Debug.Log($"[Gabagool] SlotSpin machine={name} company={companyId} bet={bet} reels={symbols[0]},{symbols[1]},{symbols[2]} payout={payout} outcome={outcome} houseProfit={HouseProfit.Value} cash={wallet.GetBalance(companyId)}");
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void RequestCashRpc(RpcParams rpcParams = default)
        {
            if (!IsServer) return;

            ulong senderId = rpcParams.Receive.SenderClientId;
            if (!TryGetPlayer(senderId, out PlayerController player))
                return;

            int companyId = player.CompanyId.Value;
            int balance = CasinoWallet.Current.GetBalance(companyId);
            BroadcastCashRpc(companyId, balance);
        }

        [Rpc(SendTo.Everyone)]
        private void PlaySpinRpc(byte reel0, byte reel1, byte reel2, int payout, int companyId, int sequence)
        {
            BeginLocalSpin(reel0, reel1, reel2, payout, companyId, sequence);
        }

        [Rpc(SendTo.Everyone)]
        private void BroadcastCashRpc(int companyId, int balance)
        {
            SlotMachineHud.NotifyCash(companyId, balance);
        }

        [Rpc(SendTo.SpecifiedInParams)]
        private void NotifySpinRejectedRpc(string reason, RpcParams rpcParams = default)
        {
            SlotMachineHud.NotifyReject(reason);
        }

        private void OnSpinSequenceChanged(int previous, int current)
        {
            if (current <= 0 || current == _animatedSequence) return;
            if (_localAnimating) return;
            BeginLocalSpin(Reel0.Value, Reel1.Value, Reel2.Value, LastPayout.Value, LastCompanyId.Value, current);
        }

        private void BeginLocalSpin(byte reel0, byte reel1, byte reel2, int payout, int companyId, int sequence)
        {
            _landed[0] = (SlotSymbol)reel0;
            _landed[1] = (SlotSymbol)reel1;
            _landed[2] = (SlotSymbol)reel2;
            _animatedSequence = sequence;
            _localAnimating = true;
            _spinElapsed = 0f;
            PlayClip(spinClip);

            if (PlayerController.LocalPlayer != null && PlayerController.LocalPlayer.CompanyId.Value == companyId)
                SlotMachineHud.NotifySpinStarted(BetAmount);
        }

        private void AnimateReels()
        {
            if (!_localAnimating)
                return;

            _spinElapsed += Time.deltaTime;
            float[] stopAt = { spinDuration * 0.40f, spinDuration * 0.65f, spinDuration * 0.90f };

            for (int i = 0; i < SlotPaytableData.ReelCount; i++)
            {
                if (_spinElapsed < stopAt[i])
                {
                    SlotSymbol flicker = (SlotSymbol)(((int)(_spinElapsed * 18f) + i * 2) % SlotPaytableData.SymbolCount);
                    ApplyReelVisual(i, flicker);
                    if (_reels[i] != null)
                        _reels[i].Rotate(Vector3.up, 720f * Time.deltaTime, Space.Self);
                }
                else
                {
                    ApplyReelVisual(i, _landed[i]);
                }
            }

            if (_spinElapsed >= spinDuration)
            {
                _localAnimating = false;
                ApplyLandedSymbols((byte)_landed[0], (byte)_landed[1], (byte)_landed[2]);
                bool win = LastPayout.Value > 0;
                if (win)
                {
                    _flashUntil = Time.time + 1.1f;
                    PlayClip(winClip != null ? winClip : GetGeneratedWinClip());
                }
                else
                {
                    PlayClip(loseClip != null ? loseClip : GetGeneratedLoseClip());
                }

                SlotMachineHud.NotifySpinFinished(LastPayout.Value, LastCompanyId.Value, HouseProfit.Value);
            }
        }

        private void ApplyLandedSymbols(byte reel0, byte reel1, byte reel2)
        {
            ApplyReelVisual(0, (SlotSymbol)reel0);
            ApplyReelVisual(1, (SlotSymbol)reel1);
            ApplyReelVisual(2, (SlotSymbol)reel2);
        }

        private void ApplyReelVisual(int index, SlotSymbol symbol)
        {
            Color color = SlotMachineFactory.GetSymbolColor(symbol);
            if (_reelRenderers[index] != null)
            {
                if (_reelMaterials[index] == null)
                {
                    _reelMaterials[index] = SlotMachineFactory.CreateLitMaterial("M_SlotReelRuntime_" + index, color);
                    _reelRenderers[index].material = _reelMaterials[index];
                }
                else if (_reelMaterials[index].HasProperty("_BaseColor"))
                {
                    _reelMaterials[index].SetColor("_BaseColor", color);
                }
                else if (_reelMaterials[index].HasProperty("_Color"))
                {
                    _reelMaterials[index].SetColor("_Color", color);
                }
            }

            if (_reelLabels[index] != null)
            {
                _reelLabels[index].text = SlotMachineFactory.GetSymbolLabel(symbol);
                _reelLabels[index].color = color;
            }
        }

        private void UpdateWinLight()
        {
            if (_winLight == null) return;

            bool flashing = Time.time < _flashUntil;
            _winLight.enabled = flashing;
            if (flashing)
            {
                float pulse = 0.55f + 0.45f * Mathf.Abs(Mathf.Sin(Time.time * 18f));
                _winLight.intensity = 4.5f * pulse;
            }
            else
            {
                _winLight.intensity = 0f;
            }
        }

        private SlotPaytableData ResolvePaytable()
        {
            if (paytable != null)
                return paytable.ToData();
            return SlotPaytableDefaults.CreateData();
        }

        private static bool TryGetPlayer(ulong clientId, out PlayerController player)
        {
            player = null;
            NetworkManager nm = NetworkManager.Singleton;
            if (nm == null) return false;
            if (!nm.ConnectedClients.TryGetValue(clientId, out NetworkClient client) || client.PlayerObject == null)
                return false;

            player = client.PlayerObject.GetComponent<PlayerController>();
            return player != null;
        }

        private Transform FindLabelForReel(int reelIndex)
        {
            float targetX = -0.28f + reelIndex * 0.28f;
            TextMesh[] labels = GetComponentsInChildren<TextMesh>(true);
            TextMesh best = null;
            float bestDist = float.MaxValue;
            for (int i = 0; i < labels.Length; i++)
            {
                float dist = Mathf.Abs(labels[i].transform.localPosition.x - targetX);
                if (dist < bestDist)
                {
                    bestDist = dist;
                    best = labels[i];
                }
            }

            return best != null ? best.transform : null;
        }

        private void PlayClip(AudioClip clip)
        {
            if (clip == null || Gabagool.Audio.GameSoundManager.Active) return;
            if (_audio == null) _audio = GetComponent<AudioSource>();
            if (_audio == null) return;
            _audio.PlayOneShot(clip);
        }

        private AudioClip GetGeneratedWinClip()
        {
            if (_generatedWinClip == null)
                _generatedWinClip = BuildToneClip("SlotWin", 880f, 0.28f, 0.35f);
            return _generatedWinClip;
        }

        private AudioClip GetGeneratedLoseClip()
        {
            if (_generatedLoseClip == null)
                _generatedLoseClip = BuildToneClip("SlotLose", 196f, 0.16f, 0.18f);
            return _generatedLoseClip;
        }

        private static AudioClip BuildToneClip(string name, float frequency, float duration, float volume)
        {
            int sampleRate = 22050;
            int samples = Mathf.CeilToInt(sampleRate * duration);
            var clip = AudioClip.Create(name, samples, 1, sampleRate, false);
            var data = new float[samples];
            for (int i = 0; i < samples; i++)
            {
                float t = (float)i / sampleRate;
                float envelope = 1f - (t / duration);
                data[i] = Mathf.Sin(2f * Mathf.PI * frequency * t) * volume * envelope;
            }
            clip.SetData(data, 0);
            return clip;
        }
    }
}
