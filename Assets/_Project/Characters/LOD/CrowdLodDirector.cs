using System.Collections.Generic;
using UnityEngine;
using Gabagool.City;
using Gabagool.NPC;
using Gabagool.Player;

namespace Gabagool.Characters.Lod
{
    /// <summary>
    /// Installs crowd variety, LOD, density, and material batching without editing
    /// Kota's pedestrian scripts. Density follows CityQualityPresets; cull distance
    /// follows CityRenderBudget.
    /// </summary>
    [DefaultExecutionOrder(80)]
    public class CrowdLodDirector : MonoBehaviour
    {
        private readonly List<CrowdMember> _members = new List<CrowdMember>(64);
        private readonly Dictionary<int, CharacterLodController> _controllers = new Dictionary<int, CharacterLodController>();
        private float _scanTimer;
        private CityQualityTier _tier = CityQualityTier.High;
        private bool _hookedQuality;

        private struct CrowdMember
        {
            public int Key;
            public byte WalkerId;
            public Transform Transform;
            public CharacterVisualHost Host;
            public CharacterLodController Lod;
            public CharacterAppearance Look;
        }

        private void OnEnable()
        {
            _tier = CrowdLodBudgets.ResolveTier();
            if (!_hookedQuality)
            {
                CityQualityPresets.Changed += OnQualityChanged;
                _hookedQuality = true;
            }

            CharacterCrowdMaterials.EnsureReady();
            ApplyDensity();
        }

        private void OnDisable()
        {
            if (_hookedQuality)
            {
                CityQualityPresets.Changed -= OnQualityChanged;
                _hookedQuality = false;
            }
        }

        private void Update()
        {
            _scanTimer -= Time.deltaTime;
            if (_scanTimer > 0f)
                return;
            _scanTimer = 0.2f;
            ScanAndDress();
            ApplyDensity();
        }

        private void LateUpdate()
        {
            Camera camera = Camera.main;
            if (camera == null)
            {
                Camera[] cameras = Camera.allCameras;
                if (cameras.Length > 0)
                    camera = cameras[0];
            }

            if (camera == null)
                return;

            float cull = CrowdLodBudgets.CullMeters(_tier);
            Vector3 origin = camera.transform.position;
            for (int i = 0; i < _members.Count; i++)
            {
                CharacterLodController lod = _members[i].Lod;
                if (lod != null)
                    lod.Tick(origin, _tier, cull);
            }
        }

        private void OnQualityChanged(CityQualityTier tier)
        {
            _tier = tier;
            ApplyDensity();
            for (int i = 0; i < _members.Count; i++)
            {
                if (_members[i].Lod != null)
                    _members[i].Lod.Bind(_members[i].Host, _members[i].WalkerId, _members[i].Look);
            }
        }

        private void ScanAndDress()
        {
            CharacterCatalog catalog = CharacterCatalog.Load();
            if (catalog == null)
                return;

            _members.Clear();
            CollectWalkers();
            CollectProxies();
            PruneControllers();
            _members.Sort(CompareMembers);
            ResolveNearbyUniqueness(catalog);
            BindLods();
        }

        private void PruneControllers()
        {
            if (_controllers.Count == 0)
                return;

            var stale = new List<int>();
            foreach (var pair in _controllers)
            {
                if (pair.Value == null)
                    stale.Add(pair.Key);
            }

            for (int i = 0; i < stale.Count; i++)
                _controllers.Remove(stale[i]);
        }

        private void CollectWalkers()
        {
            var walkers = FindObjectsByType<PedestrianWalker>(FindObjectsSortMode.None);
            for (int i = 0; i < walkers.Length; i++)
            {
                PedestrianWalker walker = walkers[i];
                if (walker == null || walker.WalkerId == 0)
                    continue;
                if (walker.GetComponent<PlayerController>() != null)
                    continue;
                TryAddMember(walker.gameObject, walker.WalkerId);
            }
        }

        private void CollectProxies()
        {
            var proxies = FindObjectsByType<PedestrianProxy>(FindObjectsSortMode.None);
            for (int i = 0; i < proxies.Length; i++)
            {
                PedestrianProxy proxy = proxies[i];
                if (proxy == null || proxy.WalkerId == 0)
                    continue;
                TryAddMember(proxy.gameObject, proxy.WalkerId);
            }
        }

        private void TryAddMember(GameObject go, byte walkerId)
        {
            var host = go.GetComponent<CharacterVisualHost>();
            if (host == null || host.Appearance == null)
                return;

            int key = go.GetInstanceID();
            if (!_controllers.TryGetValue(key, out CharacterLodController lod) || lod == null)
            {
                lod = go.GetComponent<CharacterLodController>();
                if (lod == null)
                    lod = go.AddComponent<CharacterLodController>();
                _controllers[key] = lod;
            }

            _members.Add(new CrowdMember
            {
                Key = key,
                WalkerId = walkerId,
                Transform = go.transform,
                Host = host,
                Lod = lod,
                Look = host.Appearance
            });
        }

        private void ResolveNearbyUniqueness(CharacterCatalog catalog)
        {
            float radiusSq = CrowdLodBudgets.NearbyUniquenessMeters * CrowdLodBudgets.NearbyUniquenessMeters;
            for (int i = 0; i < _members.Count; i++)
            {
                CrowdMember member = _members[i];
                CharacterAppearance look = CrowdVariety.Build(member.WalkerId, catalog, 0);
                CopyIdentity(member.Host.Appearance, look);

                int salt = 0;
                while (salt < 8 && CollidesNearby(i, look, radiusSq))
                {
                    salt++;
                    look = CrowdVariety.Build(member.WalkerId, catalog, salt);
                    CopyIdentity(member.Host.Appearance, look);
                }

                if (CrowdVariety.Fingerprint(member.Host.Appearance) != CrowdVariety.Fingerprint(look) ||
                    member.Host.Appearance.Seed != look.Seed)
                {
                    member.Host.Apply(look, catalog);
                    var identity = member.Transform.GetComponent<NpcIdentity>();
                    if (identity != null)
                        identity.Apply(look);
                }

                member.Look = member.Host.Appearance;
                _members[i] = member;
            }
        }

        private bool CollidesNearby(int index, CharacterAppearance look, float radiusSq)
        {
            CrowdMember self = _members[index];
            for (int j = 0; j < index; j++)
            {
                CrowdMember other = _members[j];
                if (other.Look == null || other.Transform == null || self.Transform == null)
                    continue;
                if ((other.Transform.position - self.Transform.position).sqrMagnitude > radiusSq)
                    continue;
                if (CrowdVariety.LooksAlike(look, other.Look))
                    return true;
            }
            return false;
        }

        private void BindLods()
        {
            for (int i = 0; i < _members.Count; i++)
            {
                CrowdMember member = _members[i];
                if (member.Lod != null)
                    member.Lod.Bind(member.Host, member.WalkerId, member.Look);
            }
        }

        private void ApplyDensity()
        {
            PedestrianSpawner spawner = FindAnyObjectByType<PedestrianSpawner>();
            if (spawner == null)
                return;

            int max = CrowdLodBudgets.MaxDensity(_tier);
            if (spawner.maxCount < max)
                spawner.maxCount = max;
            spawner.SetTargetCount(CrowdLodBudgets.Density(_tier));
        }

        private static void CopyIdentity(CharacterAppearance from, CharacterAppearance to)
        {
            if (from == null || to == null)
                return;
            to.ArchetypeId = from.ArchetypeId;
            to.DisplayName = from.DisplayName;
            to.Tagline = from.Tagline;
            to.Barks = from.Barks;
        }

        private static int CompareMembers(CrowdMember a, CrowdMember b)
        {
            int cmp = a.WalkerId.CompareTo(b.WalkerId);
            if (cmp != 0)
                return cmp;
            return a.Key.CompareTo(b.Key);
        }
    }
}
