using System.Collections.Generic;
using UnityEngine;
using Gabagool.Casino;
using Gabagool.Economy;
using Gabagool.Player;
using Gabagool.Save;

namespace Gabagool.Phone
{
    public struct PhoneNotice
    {
        public float Time;
        public string Title;
        public string Body;
    }

    public struct PhoneLedgerEntry
    {
        public float Time;
        public int Delta;
        public int Balance;
        public string Label;
    }

    /// <summary>
    /// Collects cash deltas, save status, buy feedback, and slot results for the phone.
    /// </summary>
    public sealed class PhoneFeed
    {
        public const int MaxNotices = 40;
        public const int MaxLedger = 24;

        private readonly List<PhoneNotice> _notices = new List<PhoneNotice>(MaxNotices);
        private readonly List<PhoneLedgerEntry> _ledger = new List<PhoneLedgerEntry>(MaxLedger);
        private readonly int[] _lastCash = { int.MinValue, int.MinValue, int.MinValue, int.MinValue };
        private string _lastSaveStatus = string.Empty;
        private string _lastBuyFeedback = string.Empty;
        private string _lastSlotStatus = string.Empty;
        private int _noticeSerial;
        private PhoneNotice _pendingToast;
        private bool _hasToast;

        public IReadOnlyList<PhoneNotice> Notices => _notices;
        public IReadOnlyList<PhoneLedgerEntry> Ledger => _ledger;
        public int NoticeSerial => _noticeSerial;

        public void Tick()
        {
            TrackCash();
            TrackSave();
            TrackBuyFeedback();
            TrackSlotStatus();
        }

        public bool TryConsumeToast(out PhoneNotice notice)
        {
            notice = _pendingToast;
            if (!_hasToast)
                return false;
            _hasToast = false;
            return true;
        }

        public void Push(string title, string body)
        {
            var notice = new PhoneNotice
            {
                Time = Time.unscaledTime,
                Title = title ?? string.Empty,
                Body = body ?? string.Empty
            };
            _notices.Insert(0, notice);
            if (_notices.Count > MaxNotices)
                _notices.RemoveAt(_notices.Count - 1);
            _pendingToast = notice;
            _hasToast = true;
            _noticeSerial++;
        }

        private void TrackCash()
        {
            PlayerController local = PlayerController.LocalPlayer;
            CompanyEconomyManager economy = CompanyEconomyManager.Instance;
            if (local == null || economy == null || !economy.IsSpawned)
                return;

            int companyId = local.CompanyId.Value;
            if (companyId < 0 || companyId >= _lastCash.Length)
                return;

            int cash = economy.GetCash(companyId);
            int previous = _lastCash[companyId];
            _lastCash[companyId] = cash;
            if (previous == int.MinValue || previous == cash)
                return;

            int delta = cash - previous;
            string label = delta > 0 ? "Income" : "Expense";
            _ledger.Insert(0, new PhoneLedgerEntry
            {
                Time = Time.unscaledTime,
                Delta = delta,
                Balance = cash,
                Label = label
            });
            if (_ledger.Count > MaxLedger)
                _ledger.RemoveAt(_ledger.Count - 1);

            string sign = delta > 0 ? "+" : "";
            Push("Wallet", sign + "$" + delta.ToString("N0") + "  ·  balance $" + cash.ToString("N0"));
        }

        private void TrackSave()
        {
            SaveManager save = SaveManager.Instance;
            if (save == null)
                return;

            string status = save.LastStatus ?? string.Empty;
            if (status == _lastSaveStatus)
                return;

            bool first = string.IsNullOrEmpty(_lastSaveStatus);
            _lastSaveStatus = status;
            if (first || string.IsNullOrEmpty(status) || status == "Save system ready")
                return;

            Push("Save", status);
        }

        private void TrackBuyFeedback()
        {
            BusinessInteractor interactor = BusinessInteractor.LocalInstance;
            string feedback = interactor != null ? interactor.FeedbackMessage : string.Empty;
            if (string.IsNullOrEmpty(feedback) || feedback == _lastBuyFeedback)
            {
                if (string.IsNullOrEmpty(feedback))
                    _lastBuyFeedback = string.Empty;
                return;
            }

            _lastBuyFeedback = feedback;
            Push("Business", feedback);
        }

        private void TrackSlotStatus()
        {
            SlotMachineHud hud = SlotMachineHud.Instance;
            if (hud == null)
                return;

            string status = hud.CurrentStatus;
            if (string.IsNullOrEmpty(status) || status == _lastSlotStatus)
            {
                if (string.IsNullOrEmpty(status))
                    _lastSlotStatus = string.Empty;
                return;
            }

            _lastSlotStatus = status;
            Push("Casino", status);
        }
    }
}
