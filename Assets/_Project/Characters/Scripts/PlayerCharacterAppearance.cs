using Unity.Netcode;
using UnityEngine;
using Gabagool.Economy;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Gives each networked player a unique look, replicates it to everyone, and keeps
    /// the company color visible. Hides the local body in first person even if meshes
    /// appear after camera bind.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class PlayerCharacterAppearance : NetworkBehaviour
    {
        public NetworkVariable<PlayerLookNet> SyncedLook = new NetworkVariable<PlayerLookNet>(
            default,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Owner);

        public NetworkVariable<byte> SyncedEmote = new NetworkVariable<byte>(
            0,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Owner);

        public NetworkVariable<byte> SyncedPose = new NetworkVariable<byte>(
            0,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Owner);

        private PlayerController _player;
        private CharacterVisualHost _host;
        private PlayerPoseDriver _pose;
        private int _appliedCompany = int.MinValue;
        private ulong _appliedClient = ulong.MaxValue;
        private PlayerLookNet _appliedLook;
        private bool _built;
        private bool _eventsHooked;

        public bool IsLocalOwner => _player != null && _player.IsSpawned && _player.IsOwner;

        private void Awake()
        {
            _player = GetComponent<PlayerController>();
            _host = GetComponent<CharacterVisualHost>();
            if (_host == null)
                _host = gameObject.AddComponent<CharacterVisualHost>();
            _pose = GetComponent<PlayerPoseDriver>();
            if (_pose == null)
                _pose = gameObject.AddComponent<PlayerPoseDriver>();
            if (GetComponent<PlayerEmoteInput>() == null)
                gameObject.AddComponent<PlayerEmoteInput>();
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            HookEvents();
            if (IsOwner)
                PushSavedLook();
            TryBuild();
        }

        public override void OnNetworkDespawn()
        {
            UnhookEvents();
            base.OnNetworkDespawn();
        }

        private void OnEnable()
        {
            TryBuild();
        }

        private void Update()
        {
            TryBuild();
            ApplyFirstPersonHide();
            ApplyPoseState();
        }

        private void LateUpdate()
        {
            // PlayerCameraController.BindToLocalPlayer re-enables every renderer under the player
            // (including the brown capsule placeholder) after this component may already have built
            // the human model. Keep the placeholder hidden whenever a human model is showing.
            if (_host == null || _host.VisualRoot == null)
                return;
            if (_player != null && _player.IsSpawned && _player.IsOwner)
            {
                PlayerCameraController camera = PlayerCameraController.LocalInstance;
                if (camera != null && camera.IsFirstPerson)
                    return;
            }
            HidePlaceholder();
        }

        public void ApplyLocalLook(PlayerLookData look)
        {
            look.Clamp();
            look.Flags |= PlayerLookData.FlagCustom;
            PlayerLookStore.Save(look);
            if (IsSpawned && IsOwner)
                SyncedLook.Value = PlayerLookNet.From(look);
            _built = false;
            TryBuild();
        }

        public void PlayLocalEmote(PlayerEmoteId emote)
        {
            if (_pose != null)
                _pose.PlayEmote(emote);
            if (IsSpawned && IsOwner)
                SyncedEmote.Value = (byte)emote;
        }

        public void RequestBuyOutfit(int shopIndex)
        {
            if (!IsSpawned)
                return;
            BuyOutfitRpc(shopIndex);
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        private void BuyOutfitRpc(int shopIndex, RpcParams rpcParams = default)
        {
            if (!IsServer)
                return;
            if (shopIndex < 0 || shopIndex >= PlayerLookCatalog.ShopItems.Length)
                return;
            if (_player == null)
                _player = GetComponent<PlayerController>();
            if (_player == null)
                return;
            if (rpcParams.Receive.SenderClientId != OwnerClientId)
                return;

            PlayerShopItem item = PlayerLookCatalog.ShopItems[shopIndex];
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (economy == null || !economy.TrySpendCashServer(_player.CompanyId.Value, item.Price))
            {
                NotifyBuyRpc(false, shopIndex, RpcTarget.Single(OwnerClientId, RpcTargetUse.Temp));
                return;
            }

            NotifyBuyRpc(true, shopIndex, RpcTarget.Single(OwnerClientId, RpcTargetUse.Temp));
        }

        [Rpc(SendTo.SpecifiedInParams)]
        private void NotifyBuyRpc(bool success, int shopIndex, RpcParams rpcParams = default)
        {
            if (!success)
            {
                Debug.Log("[Gabagool Characters] Outfit purchase failed index=" + shopIndex);
                return;
            }

            int mask = PlayerLookStore.LoadUnlocks();
            mask |= 1 << shopIndex;
            PlayerLookStore.SaveUnlocks(mask);

            PlayerLookData look = PlayerLookStore.LoadOrDefault(_player != null ? _player.OwnerClientId : 0UL);
            PlayerShopItem item = PlayerLookCatalog.ShopItems[shopIndex];
            switch (item.Slot)
            {
                case PlayerShopSlot.Top:
                    look.Top = item.OptionIndex;
                    break;
                case PlayerShopSlot.Hat:
                    look.Hat = item.OptionIndex;
                    break;
                case PlayerShopSlot.Eyewear:
                    look.Eyewear = item.OptionIndex;
                    break;
                case PlayerShopSlot.Accessory:
                    look.Accessory = item.OptionIndex;
                    break;
                case PlayerShopSlot.Shoes:
                    look.Shoes = item.OptionIndex;
                    break;
            }

            ApplyLocalLook(look);
            Debug.Log("[Gabagool Characters] Outfit purchased " + item.Label);
        }

        public void SetLocalPose(bool sitting, bool phoneOut)
        {
            if (_pose != null)
            {
                _pose.Sitting = sitting;
                _pose.PhoneOut = phoneOut;
            }

            if (!IsSpawned || !IsOwner)
                return;

            byte pose = 0;
            if (sitting) pose |= 1;
            if (phoneOut) pose |= 2;
            if (SyncedPose.Value != pose)
                SyncedPose.Value = pose;
        }

        private void PushSavedLook()
        {
            ulong clientId = _player != null ? _player.OwnerClientId : 0UL;
            PlayerLookData look = PlayerLookStore.LoadOrDefault(clientId);
            SyncedLook.Value = PlayerLookNet.From(look);
        }

        private void HookEvents()
        {
            if (_eventsHooked)
                return;
            SyncedLook.OnValueChanged += OnLookChanged;
            SyncedEmote.OnValueChanged += OnEmoteChanged;
            _eventsHooked = true;
        }

        private void UnhookEvents()
        {
            if (!_eventsHooked)
                return;
            SyncedLook.OnValueChanged -= OnLookChanged;
            SyncedEmote.OnValueChanged -= OnEmoteChanged;
            _eventsHooked = false;
        }

        private void OnLookChanged(PlayerLookNet previous, PlayerLookNet current)
        {
            _built = false;
            TryBuild();
        }

        private void OnEmoteChanged(byte previous, byte current)
        {
            if (_pose != null && current != 0)
                _pose.PlayEmote((PlayerEmoteId)current);
        }

        private void HidePlaceholder()
        {
            Transform visual = transform.Find("Visual");
            if (visual == null)
                return;
            var renderers = visual.GetComponentsInChildren<Renderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] != null && renderers[i].enabled)
                    renderers[i].enabled = false;
            }
        }

        private void TryBuild()
        {
            if (_player == null)
                _player = GetComponent<PlayerController>();
            if (_player == null)
                return;

            CharacterCatalog catalog = CharacterCatalog.Load();
            ulong clientId = _player.IsSpawned ? _player.OwnerClientId : 0UL;
            int companyId = _player.IsSpawned ? _player.CompanyId.Value : 0;
            PlayerLookData lookData = ResolveLook(clientId);
            PlayerLookNet packed = PlayerLookNet.From(lookData);

            if (_built && clientId == _appliedClient && companyId == _appliedCompany && packed.Equals(_appliedLook))
                return;

            CharacterAppearance look = lookData.ToAppearance(clientId, companyId, catalog);
            _host.Apply(look, catalog);
            if (_pose != null && _host.VisualRoot != null)
                _pose.Bind(_host.VisualRoot);
            if (!_built)
                Debug.Log("[Gabagool Characters] Player appearance applied clientId=" + clientId + " visual=" + (_host.VisualRoot != null ? _host.VisualRoot.name : "null"));
            _appliedClient = clientId;
            _appliedCompany = companyId;
            _appliedLook = packed;
            _built = true;
        }

        private PlayerLookData ResolveLook(ulong clientId)
        {
            if (IsSpawned)
            {
                PlayerLookNet net = SyncedLook.Value;
                if (net.Version != 0 || net.Flags != 0)
                    return net.ToLook();
            }

            if (_player != null && _player.IsOwner)
                return PlayerLookStore.LoadOrDefault(clientId);

            return PlayerLookData.DefaultForClient(clientId);
        }

        private void ApplyPoseState()
        {
            if (_pose == null)
                return;

            bool phone = _player != null && _player.IsSpawned && _player.IsPhoneOpen.Value;
            bool sitting = false;
            if (IsSpawned)
            {
                sitting = (SyncedPose.Value & 1) != 0;
                phone = phone || (SyncedPose.Value & 2) != 0;
            }

            if (_player != null && _player.IsOwner)
                return;

            _pose.Sitting = sitting;
            _pose.PhoneOut = phone;
        }

        private void ApplyFirstPersonHide()
        {
            if (_player == null || !_player.IsSpawned || !_player.IsOwner || _host == null)
                return;

            PlayerCameraController camera = PlayerCameraController.LocalInstance;
            bool hide = camera != null && camera.IsFirstPerson;
            _host.SetVisible(!hide);
        }
    }
}
