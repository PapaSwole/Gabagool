using System.Collections.Generic;
using UnityEngine;
using Gabagool.Characters;
using Gabagool.NPC;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// Attaches roster identity to dressed pedestrians and proxies.
    /// Runs at a low scan rate so streamed crowds stay cheap.
    /// </summary>
    public sealed class NpcPersonaBinder : MonoBehaviour
    {
        private readonly List<byte> _ids = new List<byte>(64);
        private float _scanTimer;

        private void Update()
        {
            _scanTimer -= Time.deltaTime;
            if (_scanTimer > 0f)
                return;
            _scanTimer = 0.25f;
            BindAll();
        }

        public static void BindAll()
        {
            var binder = Object.FindAnyObjectByType<NpcPersonaBinder>();
            if (binder != null)
                binder.BindInternal();
        }

        private void BindInternal()
        {
            _ids.Clear();
            var walkers = FindObjectsByType<PedestrianWalker>(FindObjectsSortMode.None);
            for (int i = 0; i < walkers.Length; i++)
            {
                if (walkers[i] != null && walkers[i].WalkerId != 0)
                    AddId(walkers[i].WalkerId);
            }

            var proxies = FindObjectsByType<PedestrianProxy>(FindObjectsSortMode.None);
            for (int i = 0; i < proxies.Length; i++)
            {
                if (proxies[i] != null && proxies[i].WalkerId != 0)
                    AddId(proxies[i].WalkerId);
            }

            NpcPersonaCatalog.RebuildLive(_ids);

            for (int i = 0; i < walkers.Length; i++)
                BindObject(walkers[i] != null ? walkers[i].gameObject : null, walkers[i] != null ? walkers[i].WalkerId : (byte)0);

            for (int i = 0; i < proxies.Length; i++)
                BindObject(proxies[i] != null ? proxies[i].gameObject : null, proxies[i] != null ? proxies[i].WalkerId : (byte)0);
        }

        private void AddId(byte id)
        {
            if (!_ids.Contains(id))
                _ids.Add(id);
        }

        private static void BindObject(GameObject go, byte walkerId)
        {
            if (go == null || walkerId == 0)
                return;

            NpcPersona persona = NpcPersonaCatalog.ForWalker(walkerId);
            var identity = go.GetComponent<NpcIdentity>();
            if (identity == null)
                identity = go.AddComponent<NpcIdentity>();
            identity.ApplyPersona(persona, walkerId);

            var tag = go.GetComponent<NpcPersonaTag>();
            if (tag == null)
                tag = go.AddComponent<NpcPersonaTag>();
            tag.Bind(persona, walkerId);
        }
    }

    /// <summary>
    /// Runtime handle used by nameplates, talk, and routines.
    /// </summary>
    public sealed class NpcPersonaTag : MonoBehaviour
    {
        public byte WalkerId { get; private set; }
        public NpcPersona Persona { get; private set; }

        public void Bind(NpcPersona persona, byte walkerId)
        {
            Persona = persona;
            WalkerId = walkerId;
        }
    }
}
