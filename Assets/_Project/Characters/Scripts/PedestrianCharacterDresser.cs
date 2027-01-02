using UnityEngine;
using Gabagool.NPC;

namespace Gabagool.Characters
{
    /// <summary>
    /// Replaces capsule pedestrians with roster-driven people. Seeds come from the
    /// synced walker id and color index so every client builds the same look.
    /// </summary>
    public class PedestrianCharacterDresser : MonoBehaviour
    {
        private float _scanTimer;

        private void Update()
        {
            _scanTimer -= Time.deltaTime;
            if (_scanTimer > 0f)
                return;
            _scanTimer = 0.2f;
            DressAll();
        }

        public static void DressAll()
        {
            CharacterCatalog catalog = CharacterCatalog.Load();
            if (catalog == null)
                return;

            var walkers = FindObjectsByType<PedestrianWalker>(FindObjectsSortMode.None);
            for (int i = 0; i < walkers.Length; i++)
                DressWalker(walkers[i], catalog);

            var proxies = FindObjectsByType<PedestrianProxy>(FindObjectsSortMode.None);
            for (int i = 0; i < proxies.Length; i++)
                DressProxy(proxies[i], catalog);
        }

        private static void DressWalker(PedestrianWalker walker, CharacterCatalog catalog)
        {
            if (walker == null || walker.WalkerId == 0)
                return;
            var host = walker.GetComponent<CharacterVisualHost>();
            if (host != null && host.Appearance != null)
                return;

            if (host == null)
                host = walker.gameObject.AddComponent<CharacterVisualHost>();

            CharacterAppearance look = CharacterAppearanceBuilder.ForPedestrian(walker.WalkerId, 0, catalog);
            host.Apply(look, catalog);
            AttachIdentity(walker.gameObject, look);
        }

        private static void DressProxy(PedestrianProxy proxy, CharacterCatalog catalog)
        {
            if (proxy == null || proxy.WalkerId == 0)
                return;
            var host = proxy.GetComponent<CharacterVisualHost>();
            if (host != null && host.Appearance != null)
                return;

            if (host == null)
                host = proxy.gameObject.AddComponent<CharacterVisualHost>();

            // Color index is not stored on the proxy; recover a stable stand-in from the walker id.
            // Host and clients both know WalkerId. ColorIndex is only on the server walker, so
            // clients derive appearance from WalkerId alone. Use a matching seed on the host too
            // by hashing WalkerId with a constant when dressing proxies, and on walkers use the
            // same WalkerId-only seed so both sides match.
            CharacterAppearance look = CharacterAppearanceBuilder.ForPedestrian(proxy.WalkerId, 0, catalog);
            host.Apply(look, catalog);
            AttachIdentity(proxy.gameObject, look);
        }

        private static void AttachIdentity(GameObject go, CharacterAppearance look)
        {
            var identity = go.GetComponent<NpcIdentity>();
            if (identity == null)
                identity = go.AddComponent<NpcIdentity>();
            identity.Apply(look);
        }
    }

    /// <summary>
    /// Stores roster identity and barks for later dialogue systems.
    /// </summary>
    public class NpcIdentity : MonoBehaviour
    {
        public string ArchetypeId;
        public string DisplayName;
        public string Tagline;
        public string[] Barks;
        public string NpcId;
        public string Job;
        public string HomeDistrict;
        public string[] Traits;
        public byte WalkerId;

        public void Apply(CharacterAppearance look)
        {
            if (look == null)
                return;
            ArchetypeId = look.ArchetypeId;
            DisplayName = look.DisplayName;
            Tagline = look.Tagline;
            Barks = look.Barks;
        }

        public void ApplyPersona(Gabagool.NpcLife.NpcPersona persona, byte walkerId)
        {
            if (persona == null)
                return;
            WalkerId = walkerId;
            NpcId = persona.NpcId;
            ArchetypeId = persona.ArchetypeId;
            DisplayName = persona.DisplayName;
            Tagline = persona.Tagline;
            Barks = persona.Catchphrases;
            Job = persona.Job;
            HomeDistrict = persona.HomeDistrict;
            Traits = persona.Traits;
        }
    }
}
