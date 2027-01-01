using UnityEngine;

namespace Gabagool.Casino
{
    /// <summary>
    /// Process-wide wallet binding. Slot machines call <see cref="Current"/> on the server.
    ///
    /// Wiring to CompanyManager later:
    /// 1. Make CompanyManager implement <see cref="ICasinoWallet"/> using per-company cash.
    /// 2. On server spawn, call <see cref="Bind"/> with that instance.
    /// 3. Leave this stub in place as the fallback when nothing is bound.
    /// House profit stays on each <see cref="SlotMachine"/> so a casino owner can collect it
    /// after property ownership exists.
    /// </summary>
    public static class CasinoWallet
    {
        private static ICasinoWallet _current;
        private static InMemoryCasinoWallet _stub;

        public static ICasinoWallet Current
        {
            get
            {
                EnsureStub();
                return _current;
            }
        }

        public static bool IsUsingStub => _current == null || ReferenceEquals(_current, _stub);

        public static InMemoryCasinoWallet Stub
        {
            get
            {
                EnsureStub();
                return _stub;
            }
        }

        public static void Bind(ICasinoWallet wallet)
        {
            _current = wallet ?? EnsureStub();
            Debug.Log("[Gabagool] CasinoWallet bound to " + _current.GetType().Name);
        }

        public static void Unbind(ICasinoWallet wallet)
        {
            if (wallet != null && ReferenceEquals(_current, wallet))
                _current = EnsureStub();
        }

        public static InMemoryCasinoWallet EnsureStub()
        {
            if (_stub == null)
                _stub = new InMemoryCasinoWallet();

            if (_current == null)
                _current = _stub;

            return _stub;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            _current = null;
            _stub = null;
        }
    }
}
