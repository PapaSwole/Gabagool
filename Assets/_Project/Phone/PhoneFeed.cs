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
        public bool HasDescription;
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

        private static PhoneFeed _active;
        private struct TransactionDescription
        {
            public int Company;
            public int Delta;
            public string Text;
            public float Time;
        }
        private readonly List<TransactionDescription> _descriptions = new List<TransactionDescription>();

        /// <summary>
        /// Labels a cash change before or shortly after it appears in the phone ledger.
        /// Delta is negative for expenses. Unmatched changes keep their generic label.
        /// </summary>
        public static void DescribeTransaction(int company, int delta, string description)
        {
            if (_active != null) _active.SetTransactionDescription(company, delta, description);
        }

        public void SetTransactionDescription(int company, int delta, string description)
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null || local.CompanyId.Value != company || delta == 0 ||
                string.IsNullOrWhiteSpace(description)) return;

            PruneDescriptions();
            for (int i = 0; i < _ledger.Count; i++)
            {
                PhoneLedgerEntry entry = _ledger[i];
                if (Time.unscaledTime - entry.Time > 3f) break;
                if (!entry.HasDescription && entry.Delta == delta)
                {
                    entry.Label = description;
                    entry.HasDescription = true;
                    _ledger[i] = entry;
                    return;
                }
            }
            if (_descriptions.Count >= MaxLedger) _descriptions.RemoveAt(0);
            _descriptions.Add(new TransactionDescription
            {
                Company = company, Delta = delta, Text = description, Time = Time.unscaledTime
            });
        }

        private void PruneDescriptions()
        {
            for (int i = _descriptions.Count - 1; i >= 0; i--)
                if (Time.unscaledTime - _descriptions[i].Time > 3f) _descriptions.RemoveAt(i);
        }

        public static PhoneFeed ActiveFeed => _active;

        public void TranslateLanguage()
        {
            for (int i = 0; i < _notices.Count; i++)
            {
                PhoneNotice n = _notices[i];
                n.Title = Gabagool.Writing.TextDB.TranslateCurrent(n.Title);
                n.Body = Gabagool.Writing.TextDB.TranslateCurrent(n.Body);
                _notices[i] = n;
            }
            for (int i = 0; i < _ledger.Count; i++)
            {
                PhoneLedgerEntry e = _ledger[i];
                e.Label = Gabagool.Writing.TextDB.TranslateCurrent(e.Label);
                _ledger[i] = e;
            }
            for (int i = 0; i < _descriptions.Count; i++)
            {
                TransactionDescription d = _descriptions[i];
                d.Text = Gabagool.Writing.TextDB.TranslateCurrent(d.Text);
                _descriptions[i] = d;
            }
            if (_hasToast)
            {
                _pendingToast.Title = Gabagool.Writing.TextDB.TranslateCurrent(_pendingToast.Title);
                _pendingToast.Body = Gabagool.Writing.TextDB.TranslateCurrent(_pendingToast.Body);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetActiveFeed() { _active = null; }

        public void Tick()
        {
            _active = this;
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

        /// <summary>Stores a story subtitle in the phone's messages without showing a second toast.</summary>
        public void PushToHistory(string title, string body)
        {
            _notices.Insert(0, new PhoneNotice
            {
                Time = Time.unscaledTime,
                Title = title ?? string.Empty,
                Body = body ?? string.Empty
            });
            if (_notices.Count > MaxNotices)
                _notices.RemoveAt(_notices.Count - 1);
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
            string label = delta > 0
                ? Gabagool.Writing.TextDB.Get("r5_phone_apps_bank_transactions_bank_tx_generic_income", "Income")
                : Gabagool.Writing.TextDB.Get("r5_phone_apps_bank_transactions_bank_tx_generic_expense", "Expense");
            bool described = false;
            PruneDescriptions();
            for (int i = 0; i < _descriptions.Count; i++)
            {
                TransactionDescription d = _descriptions[i];
                if (d.Company != companyId || d.Delta != delta) continue;
                label = d.Text;
                described = true;
                _descriptions.RemoveAt(i);
                break;
            }
            _ledger.Insert(0, new PhoneLedgerEntry
            {
                Time = Time.unscaledTime,
                Delta = delta,
                Balance = cash,
                Label = label,
                HasDescription = described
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
