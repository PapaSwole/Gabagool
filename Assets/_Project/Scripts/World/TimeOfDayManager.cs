using System;
using Unity.Netcode;
using UnityEngine;

namespace Gabagool.World
{
    /// <summary>
    /// Server-owned game clock for the Las Vegas day/night cycle.
    ///
    /// Other systems (economy ticks, NPC schedules, shop hours) should read this
    /// singleton instead of running a private timer:
    /// <list type="bullet">
    /// <item><see cref="TimeOfDayHours"/> — interpolated clock in hours, range [0, 24).</item>
    /// <item><see cref="Hour"/> / <see cref="Minute"/> — whole clock fields.</item>
    /// <item><see cref="DayIndex"/> — in-game days elapsed since the session started at 6 PM.</item>
    /// <item><see cref="IsNight"/> — true from 7:00 PM through 5:59 AM.</item>
    /// <item><see cref="IsDusk"/> — true from 5:00 PM through 7:00 PM (neon and street lights ramp on).</item>
    /// <item><see cref="OnHourChanged"/> — fired on every peer when the whole hour changes. Argument is the new hour 0–23.</item>
    /// <item><see cref="OnIsNightChanged"/> — fired when <see cref="IsNight"/> flips. Argument is the new night state.</item>
    /// <item><see cref="OnDayChanged"/> — fired at midnight. Argument is the new <see cref="DayIndex"/>.</item>
    /// </list>
    ///
    /// Default pace is 24 real minutes per game day (1 real minute = 1 game hour).
    /// The session starts at 6:00 PM so the first minutes already feel like Vegas evening.
    /// The server writes <see cref="SyncedTimeOfDayHours"/>; clients advance locally at the
    /// same rate and ease toward the replicated value so the sun and HUD stay smooth.
    /// </summary>
    public class TimeOfDayManager : NetworkBehaviour
    {
        public static TimeOfDayManager Instance { get; private set; }

        public const float DefaultRealMinutesPerGameDay = 24f;
        public const float DefaultStartHour = 18f;
        public const float NightStartHour = 19f;
        public const float NightEndHour = 6f;
        public const float DuskStartHour = 17f;
        public const float DuskEndHour = 19f;

        [Header("Clock")]
        [Tooltip("Real-world minutes that equal one full 24-hour game day.")]
        [SerializeField] private float realMinutesPerGameDay = DefaultRealMinutesPerGameDay;

        [Tooltip("Hour the session starts at, in 24-hour time. 18 = 6 PM.")]
        [SerializeField] private float startHour = DefaultStartHour;

        [SerializeField] private float networkSyncInterval = 0.25f;
        [SerializeField] private float clientCatchUpSpeed = 2.5f;

        /// <summary>Replicated clock in hours [0, 24). Server-write only.</summary>
        public NetworkVariable<float> SyncedTimeOfDayHours = new NetworkVariable<float>(
            DefaultStartHour,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        /// <summary>Replicated day length so late joiners interpolate at the host's pace.</summary>
        public NetworkVariable<float> SyncedRealMinutesPerGameDay = new NetworkVariable<float>(
            DefaultRealMinutesPerGameDay,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        /// <summary>Replicated in-game day counter. Increments at midnight.</summary>
        public NetworkVariable<int> SyncedDayIndex = new NetworkVariable<int>(
            0,
            NetworkVariableReadPermission.Everyone,
            NetworkVariableWritePermission.Server);

        /// <summary>Fired on every peer when the whole hour changes. Argument is the new hour (0–23).</summary>
        public event Action<int> OnHourChanged;

        /// <summary>Fired when <see cref="IsNight"/> changes. Argument is the new night state.</summary>
        public event Action<bool> OnIsNightChanged;

        /// <summary>Fired at midnight. Argument is the new <see cref="DayIndex"/>.</summary>
        public event Action<int> OnDayChanged;

        private float _displayHours;
        private int _displayDayIndex;
        private int _lastHour = -1;
        private bool _lastNight;
        private bool _eventsPrimed;
        private float _syncTimer;
        private bool _localClockActive = true;

        /// <summary>Interpolated time of day in hours, range [0, 24).</summary>
        public float TimeOfDayHours => _displayHours;

        /// <summary>Normalized time of day in [0, 1), where 0 is midnight and 0.75 is 6 PM.</summary>
        public float NormalizedTime => _displayHours / 24f;

        public int Hour => Mathf.FloorToInt(_displayHours) % 24;

        public int Minute => Mathf.FloorToInt((_displayHours - Mathf.Floor(_displayHours)) * 60f) % 60;

        public int DayIndex => _displayDayIndex;

        /// <summary>True from 7:00 PM inclusive until 6:00 AM exclusive.</summary>
        public bool IsNight => IsNightHour(_displayHours);

        /// <summary>True from 5:00 PM inclusive until 7:00 PM exclusive.</summary>
        public bool IsDusk => _displayHours >= DuskStartHour && _displayHours < DuskEndHour;

        public float RealMinutesPerGameDay =>
            IsSpawned ? Mathf.Max(0.1f, SyncedRealMinutesPerGameDay.Value) : Mathf.Max(0.1f, realMinutesPerGameDay);

        /// <summary>0 at full day, 1 at full night. Useful for lighting and neon ramps.</summary>
        public float NightFactor
        {
            get
            {
                float h = _displayHours;
                if (h >= NightStartHour || h < NightEndHour) return 1f;
                if (h >= DuskStartHour && h < NightStartHour)
                    return Mathf.InverseLerp(DuskStartHour, NightStartHour, h);
                if (h >= NightEndHour && h < NightEndHour + 1.5f)
                    return 1f - Mathf.InverseLerp(NightEndHour, NightEndHour + 1.5f, h);
                return 0f;
            }
        }

        public static bool IsNightHour(float hours)
        {
            float h = RepeatHours(hours);
            return h >= NightStartHour || h < NightEndHour;
        }

        public string FormatClock(bool twelveHour = true)
        {
            int hour24 = Hour;
            int minute = Minute;
            if (!twelveHour)
                return $"{hour24:00}:{minute:00}";

            string suffix = hour24 >= 12 ? "PM" : "AM";
            int hour12 = hour24 % 12;
            if (hour12 == 0) hour12 = 12;
            return $"{hour12}:{minute:00} {suffix}";
        }

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                if (Instance.IsSpawned && !IsSpawned)
                {
                    Destroy(gameObject);
                    return;
                }

                if (!Instance.IsSpawned)
                    Destroy(Instance.gameObject);
            }

            Instance = this;
            _displayHours = RepeatHours(startHour);
            _displayDayIndex = 0;
            realMinutesPerGameDay = Mathf.Max(0.1f, realMinutesPerGameDay);
        }

        private void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        public override void OnNetworkSpawn()
        {
            base.OnNetworkSpawn();
            _localClockActive = false;

            if (Instance != null && Instance != this)
                Destroy(Instance.gameObject);
            Instance = this;

            SyncedTimeOfDayHours.OnValueChanged += OnSyncedHoursChanged;
            SyncedDayIndex.OnValueChanged += OnSyncedDayChanged;

            if (IsServer)
            {
                SyncedRealMinutesPerGameDay.Value = Mathf.Max(0.1f, realMinutesPerGameDay);
                SyncedTimeOfDayHours.Value = RepeatHours(startHour);
                SyncedDayIndex.Value = 0;
            }

            _displayHours = RepeatHours(SyncedTimeOfDayHours.Value);
            _displayDayIndex = SyncedDayIndex.Value;
            PrimeEvents();
            Debug.Log($"[Gabagool] TimeOfDay spawned server={IsServer} clock={FormatClock()} day={DayIndex} minutesPerDay={RealMinutesPerGameDay}");
        }

        public override void OnNetworkDespawn()
        {
            SyncedTimeOfDayHours.OnValueChanged -= OnSyncedHoursChanged;
            SyncedDayIndex.OnValueChanged -= OnSyncedDayChanged;
            _localClockActive = true;
            base.OnNetworkDespawn();
        }

        private void Update()
        {
            float dt = Time.deltaTime;
            float hoursPerSecond = 24f / (RealMinutesPerGameDay * 60f);

            if (!IsSpawned || _localClockActive)
            {
                AdvanceLocal(hoursPerSecond * dt);
            }
            else if (IsServer)
            {
                AdvanceLocal(hoursPerSecond * dt);
                _syncTimer += dt;
                if (_syncTimer >= networkSyncInterval)
                {
                    _syncTimer = 0f;
                    SyncedTimeOfDayHours.Value = _displayHours;
                    SyncedDayIndex.Value = _displayDayIndex;
                }
            }
            else
            {
                AdvanceLocal(hoursPerSecond * dt);
                float error = DeltaHours(_displayHours, SyncedTimeOfDayHours.Value);
                _displayHours = RepeatHours(_displayHours + error * Mathf.Clamp01(clientCatchUpSpeed * dt));
                _displayDayIndex = SyncedDayIndex.Value;
            }

            DispatchEvents();
        }

        private void AdvanceLocal(float deltaHours)
        {
            float next = _displayHours + deltaHours;
            if (next >= 24f)
            {
                int wraps = Mathf.FloorToInt(next / 24f);
                next -= wraps * 24f;
                // Clients take DayIndex from the server so midnight does not double-fire.
                if (!IsSpawned || IsServer)
                {
                    _displayDayIndex += wraps;
                    if (IsServer && IsSpawned)
                        SyncedDayIndex.Value = _displayDayIndex;
                    OnDayChanged?.Invoke(_displayDayIndex);
                }
            }

            _displayHours = RepeatHours(next);
        }

        private void OnSyncedHoursChanged(float previous, float current)
        {
            if (IsServer) return;
            if (Mathf.Abs(DeltaHours(_displayHours, current)) > 0.35f)
                _displayHours = RepeatHours(current);
        }

        private void OnSyncedDayChanged(int previous, int current)
        {
            if (IsServer) return;
            if (current != _displayDayIndex)
            {
                _displayDayIndex = current;
                OnDayChanged?.Invoke(current);
            }
        }

        private void PrimeEvents()
        {
            _lastHour = Hour;
            _lastNight = IsNight;
            _eventsPrimed = true;
        }

        private void DispatchEvents()
        {
            int hour = Hour;
            bool night = IsNight;

            if (!_eventsPrimed)
            {
                PrimeEvents();
                return;
            }

            if (hour != _lastHour)
            {
                _lastHour = hour;
                OnHourChanged?.Invoke(hour);
            }

            if (night != _lastNight)
            {
                _lastNight = night;
                OnIsNightChanged?.Invoke(night);
            }
        }

        public static float RepeatHours(float hours)
        {
            hours %= 24f;
            if (hours < 0f) hours += 24f;
            return hours;
        }

        public static float DeltaHours(float from, float to)
        {
            float d = RepeatHours(to) - RepeatHours(from);
            if (d > 12f) d -= 24f;
            if (d < -12f) d += 24f;
            return d;
        }
    }
}
