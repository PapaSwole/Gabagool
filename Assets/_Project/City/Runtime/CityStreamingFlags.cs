using System;
using UnityEngine;

namespace Gabagool.City
{
    /// <summary>
    /// Command-line switches for city streaming. -nostreaming loads every catalog
    /// cell (the old whole-map path). Other art flags stay on their own appliers.
    /// </summary>
    public static class CityStreamingFlags
    {
        public const string NoStreamingArg = "-nostreaming";

        static bool _read;
        static bool _noStreaming;

        public static bool NoStreaming
        {
            get
            {
                EnsureRead();
                return _noStreaming;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            EnsureRead();
        }

        public static void EnsureRead()
        {
            if (_read)
                return;
            _read = true;
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length; i++)
            {
                if (string.Equals(args[i], NoStreamingArg, StringComparison.OrdinalIgnoreCase))
                {
                    _noStreaming = true;
                    break;
                }
            }
        }
    }
}
