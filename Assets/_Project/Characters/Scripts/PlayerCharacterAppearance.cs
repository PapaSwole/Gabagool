using Unity.Netcode;
using UnityEngine;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Gives each networked player a unique, seed-stable look and keeps the company color visible.
    /// Hides the local body in first person even if meshes appear after camera bind.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class PlayerCharacterAppearance : MonoBehaviour
    {
        private PlayerController _player;
        private CharacterVisualHost _host;
        private int _appliedCompany = int.MinValue;
        private ulong _appliedClient = ulong.MaxValue;
        private bool _built;

        private void Awake()
        {
            _player = GetComponent<PlayerController>();
            _host = GetComponent<CharacterVisualHost>();
            if (_host == null)
                _host = gameObject.AddComponent<CharacterVisualHost>();
        }

        private void OnEnable()
        {
            TryBuild();
        }

        private void Update()
        {
            TryBuild();
            ApplyFirstPersonHide();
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
            if (catalog == null)
                return;

            ulong clientId = _player.IsSpawned ? _player.OwnerClientId : 0UL;
            int companyId = _player.IsSpawned ? _player.CompanyId.Value : 0;
            if (_built && clientId == _appliedClient && companyId == _appliedCompany)
                return;

            CharacterAppearance look = CharacterAppearanceBuilder.ForPlayer(clientId, companyId, catalog);
            _host.Apply(look, catalog);
            if (!_built)
                Debug.Log("[Gabagool Characters] Player appearance applied clientId=" + clientId + " visual=" + (_host.VisualRoot != null ? _host.VisualRoot.name : "null"));
            _appliedClient = clientId;
            _appliedCompany = companyId;
            _built = true;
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
