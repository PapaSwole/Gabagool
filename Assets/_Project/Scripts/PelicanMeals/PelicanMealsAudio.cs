using Unity.Netcode;
using UnityEngine;

namespace Gabagool.PelicanMeals
{
    /// <summary>
    /// CC0 sounds for Pelican Meals (audio/pack2): fridge door open/close, grill sizzle
    /// loop at the warmers, and a pelican squawk when the business is bought or a
    /// player walks up to the statue. Clips live in Resources/PelicanMeals.
    /// </summary>
    public class PelicanMealsAudio : MonoBehaviour
    {
        private AudioClip _fridgeOpen, _fridgeClose, _sizzle, _squawk, _cash;
        private AudioSource _sizzleSource;
        private AudioSource _oneShot;
        private PelicanMealsBusiness _biz;
        private int _lastCounter = -1;
        private int _lastOwner = -99;
        private float _nextSquawkAllowed;
        private bool _wasNearStatue;

        private void Start()
        {
            _biz = GetComponent<PelicanMealsBusiness>();
            _fridgeOpen = Resources.Load<AudioClip>("PelicanMeals/fridge_door_open");
            _fridgeClose = Resources.Load<AudioClip>("PelicanMeals/fridge_door_close");
            _sizzle = Resources.Load<AudioClip>("PelicanMeals/grill_sizzle_loop");
            _squawk = Resources.Load<AudioClip>("PelicanMeals/pelican_squawk");
            _cash = Resources.Load<AudioClip>("PelicanMeals/cash_register");

            _oneShot = gameObject.AddComponent<AudioSource>();
            _oneShot.spatialBlend = 1f;
            _oneShot.rolloffMode = AudioRolloffMode.Linear;
            _oneShot.minDistance = 3f;
            _oneShot.maxDistance = 40f;
            _oneShot.playOnAwake = false;

            var s = new GameObject("WarmerSizzle");
            s.transform.SetParent(transform, false);
            s.transform.localPosition = PelicanMealsBusiness.LocalWarming + Vector3.up * 1.5f;
            _sizzleSource = s.AddComponent<AudioSource>();
            _sizzleSource.clip = _sizzle;
            _sizzleSource.loop = true;
            _sizzleSource.spatialBlend = 1f;
            _sizzleSource.rolloffMode = AudioRolloffMode.Linear;
            _sizzleSource.minDistance = 2f;
            _sizzleSource.maxDistance = 22f;
            _sizzleSource.volume = 0.45f;
            if (_sizzle != null) _sizzleSource.Play();
            Debug.Log("[Pelican] Audio loaded open=" + (_fridgeOpen != null) + " close=" + (_fridgeClose != null) + " sizzle=" + (_sizzle != null) + " squawk=" + (_squawk != null));
        }

        private void Update()
        {
            if (_biz == null || !_biz.IsSpawned) return;

            int owner = _biz.OwnerCompany;
            if (_lastOwner == -99) _lastOwner = owner;
            else if (owner != _lastOwner)
            {
                if (owner >= 0) PlayAt(_squawk, transform.TransformPoint(new Vector3(-6f, 14f, 0f)), 1f);
                _lastOwner = owner;
            }

            int counter = _biz.ActionCounter.Value;
            if (_lastCounter < 0) _lastCounter = counter;
            else if (counter != _lastCounter)
            {
                _lastCounter = counter;
                int kind = _biz.LastActionKind.Value;
                Vector3 fridge = transform.TransformPoint(new Vector3(9.6f, 1.5f, 0f));
                if (kind == 1) { PlayAt(_fridgeOpen, fridge, 0.9f); Invoke(nameof(CloseFridge), 1.2f); }
                else if (kind == 2) PlayAt(_fridgeClose, fridge, 0.9f);
                else if (kind == 4) PlayAt(_cash, _biz.DropOffPosition + Vector3.up, 0.8f);
            }

            var local = Gabagool.Player.PlayerController.LocalPlayer;
            if (local != null && _squawk != null)
            {
                Vector3 statue = transform.TransformPoint(new Vector3(-6f, 0f, 0f));
                Vector3 d = local.transform.position - statue; d.y = 0f;
                bool near = d.magnitude < 25f;
                if (near && !_wasNearStatue && Time.time >= _nextSquawkAllowed)
                {
                    PlayAt(_squawk, statue + Vector3.up * 14f, 0.9f);
                    _nextSquawkAllowed = Time.time + 60f;
                }
                _wasNearStatue = near;
            }
        }

        private void CloseFridge()
        {
            PlayAt(_fridgeClose, transform.TransformPoint(new Vector3(9.6f, 1.5f, 0f)), 0.8f);
        }

        private void PlayAt(AudioClip clip, Vector3 pos, float volume)
        {
            if (clip == null || _oneShot == null) return;
            _oneShot.transform.position = pos;
            _oneShot.PlayOneShot(clip, volume);
        }
    }
}
