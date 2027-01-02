using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Homes.LA
{
    /// <summary>
    /// Shared ticker so hundreds of home cullers do not each scan cameras every frame.
    /// </summary>
    [DefaultExecutionOrder(-40)]
    public class LaHomeInteriorCullDirector : MonoBehaviour
    {
        public static LaHomeInteriorCullDirector Instance { get; private set; }

        static readonly List<LaHomeInteriorCuller> Homes = new List<LaHomeInteriorCuller>(512);
        static readonly Vector3[] ProbeBuf = new Vector3[8];

        public float tickSeconds = 0.2f;
        float _nextTick;
        int _cursor;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (Instance != null)
                return;
            var go = new GameObject("LaHomeInteriorCullDirector");
            DontDestroyOnLoad(go);
            go.AddComponent<LaHomeInteriorCullDirector>();
        }

        public static void Register(LaHomeInteriorCuller culler)
        {
            if (culler != null && !Homes.Contains(culler))
                Homes.Add(culler);
        }

        public static void Unregister(LaHomeInteriorCuller culler)
        {
            Homes.Remove(culler);
        }

        void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
        }

        void OnDestroy()
        {
            if (Instance == this)
                Instance = null;
        }

        void Update()
        {
            if (Time.unscaledTime < _nextTick)
                return;
            _nextTick = Time.unscaledTime + Mathf.Max(0.05f, tickSeconds);

            int probes = CollectProbes();
            int count = Homes.Count;
            if (count == 0)
                return;

            // Spread work: evaluate every home at least every few ticks, nearest first not required.
            int budget = Mathf.Max(32, count);
            for (int n = 0; n < budget; n++)
            {
                if (_cursor >= Homes.Count)
                    _cursor = 0;
                if (Homes.Count == 0)
                    break;
                LaHomeInteriorCuller home = Homes[_cursor++];
                if (home != null)
                    home.Evaluate(ProbeBuf, probes);
            }
        }

        static int CollectProbes()
        {
            int n = 0;
            Camera[] cameras = Camera.allCameras;
            for (int i = 0; i < cameras.Length && n < ProbeBuf.Length; i++)
            {
                Camera cam = cameras[i];
                if (cam == null || !cam.isActiveAndEnabled)
                    continue;
                ProbeBuf[n++] = cam.transform.position;
            }

            if (n == 0 && Camera.main != null)
                ProbeBuf[n++] = Camera.main.transform.position;

            if (n == 0)
            {
                CharacterController body = FindAnyObjectByType<CharacterController>();
                if (body != null)
                    ProbeBuf[n++] = body.transform.position;
            }

            return n;
        }
    }
}
