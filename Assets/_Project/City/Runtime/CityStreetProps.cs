using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.World;

namespace Gabagool.City
{
    /// <summary>
    /// Ring 1 sidewalk dressing: fills cells that shipped without lamps, palms,
    /// benches, or trash cans, and drives shared lamp emission from the day/night clock.
    /// Existing dressed cells keep their committed prefab instances.
    /// </summary>
    [DefaultExecutionOrder(-180)]
    public class CityStreetProps : MonoBehaviour
    {
        public const string RootName = "Ring1StreetProps";

        private static CityStreetProps _instance;

        [SerializeField] private float lampSpacing = 32f;
        [SerializeField] private float palmSpacing = 36f;
        [SerializeField] private float benchSpacing = 52f;
        [SerializeField] private float trashSpacing = 44f;
        [SerializeField] private float endInset = 4.5f;
        [SerializeField] private float doorClearance = 3.4f;
        [SerializeField] private float spawnClearance = 7f;
        [SerializeField] private float sidewalkEdgeInset = 0.42f;

        private readonly HashSet<string> _dressedScenes = new HashSet<string>();
        private readonly List<Vector3> _blockers = new List<Vector3>(64);
        private readonly List<Transform> _sidewalks = new List<Transform>(64);
        private readonly List<Transform> _streets = new List<Transform>(64);
        private readonly List<Vector3> _placed = new List<Vector3>(64);
        private readonly List<string> _placedKinds = new List<string>(64);

        private Material _metal;
        private Material _painted;
        private Material _lamp;
        private Material _trunk;
        private Material _foliage;
        private Material _sharedLamp;
        private float _nextNightTick;
        private float _appliedNight = -1f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (_instance != null)
                return;

            var go = new GameObject("CityStreetProps");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<CityStreetProps>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            DressLoadedRing1Cells();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
        }

        private void OnDestroy()
        {
            if (_instance == this)
                _instance = null;
            DestroyMaterial(_metal);
            DestroyMaterial(_painted);
            DestroyMaterial(_lamp);
            DestroyMaterial(_trunk);
            DestroyMaterial(_foliage);
        }

        private void LateUpdate()
        {
            if (Time.unscaledTime < _nextNightTick)
                return;
            _nextNightTick = Time.unscaledTime + 0.2f;
            ApplyNightGlow();
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (!scene.IsValid() || !scene.isLoaded)
                return;
            if (IsRing1Cell(scene.name))
                DressCell(scene);
            ApplyNightGlow();
        }

        private void OnSceneUnloaded(Scene scene)
        {
            if (scene.IsValid())
                _dressedScenes.Remove(scene.name);
        }

        private void DressLoadedRing1Cells()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && IsRing1Cell(scene.name))
                    DressCell(scene);
            }
        }

        private static bool IsRing1Cell(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) && sceneName.StartsWith("Vegas_R01_Cell_");
        }

        private void DressCell(Scene scene)
        {
            if (_dressedScenes.Contains(scene.name))
                return;

            CollectScene(scene);
            if (_sidewalks.Count == 0)
            {
                _dressedScenes.Add(scene.name);
                return;
            }

            bool needLamps = !SceneHasKind(scene, "street_light") && !SceneHasKind(scene, "Dress_StreetLight");
            bool needPalms = !SceneHasKind(scene, "palm") && !SceneHasKind(scene, "Dress_Palm");
            bool needBenches = !SceneHasKind(scene, "bench") && !SceneHasKind(scene, "Dress_Bench");
            bool needTrash = !SceneHasKind(scene, "trash") && !SceneHasKind(scene, "Dress_TrashCan");
            if (!needLamps && !needPalms && !needBenches && !needTrash)
            {
                _dressedScenes.Add(scene.name);
                return;
            }

            EnsureMaterials();
            Transform dressRoot = FindDressingRoot(scene);
            var holder = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(holder, scene);
            if (dressRoot != null)
                holder.transform.SetParent(dressRoot, false);

            _placed.Clear();
            _placedKinds.Clear();
            int lamps = 0, palms = 0, benches = 0, cans = 0;
            for (int i = 0; i < _sidewalks.Count; i++)
            {
                Transform walk = _sidewalks[i];
                if (walk == null)
                    continue;

                float length = Mathf.Abs(walk.lossyScale.z);
                float width = Mathf.Abs(walk.lossyScale.x);
                if (length < 6f || width < 1.4f)
                    continue;

                Vector3 along = walk.forward;
                along.y = 0f;
                if (along.sqrMagnitude < 0.001f)
                    continue;
                along.Normalize();

                Vector3 right = walk.right;
                right.y = 0f;
                right.Normalize();

                float streetSign = StreetSideSign(walk, right);
                float halfW = width * 0.5f;
                float curb = streetSign * Mathf.Max(0.25f, halfW - sidewalkEdgeInset);
                float building = -streetSign * Mathf.Max(0.25f, halfW - sidewalkEdgeInset);
                float topY = walk.position.y + Mathf.Abs(walk.lossyScale.y) * 0.5f;
                float inset = Mathf.Min(endInset, length * 0.22f);
                float usable = length - inset * 2f;
                if (usable < 1.6f)
                    continue;

                Quaternion alongRot = Quaternion.LookRotation(along, Vector3.up);
                Quaternion faceStreet = Quaternion.LookRotation(-right * streetSign, Vector3.up);

                if (needLamps)
                    lamps += PlaceAlong(holder.transform, walk, along, right, topY, usable, lampSpacing, curb, alongRot, "street_light", CreateLamp);
                if (needPalms)
                    palms += PlaceAlong(holder.transform, walk, along, right, topY, usable, palmSpacing, building, alongRot, "palm", CreatePalm);
                if (needBenches)
                    benches += PlaceAlong(holder.transform, walk, along, right, topY, usable, benchSpacing, building, faceStreet, "bench", CreateBench);
                if (needTrash)
                    cans += PlaceAlong(holder.transform, walk, along, right, topY, usable, trashSpacing, curb, alongRot, "trash", CreateTrash);
            }

            _dressedScenes.Add(scene.name);
            if (lamps + palms + benches + cans > 0)
            {
                Debug.Log($"[Gabagool] Ring 1 street props in {scene.name}: {lamps} lamps, {palms} palms, {benches} benches, {cans} trash cans.");
            }
        }

        private delegate GameObject PropFactory(Transform parent, Vector3 position, Quaternion rotation, string name);

        private int PlaceAlong(
            Transform parent,
            Transform walk,
            Vector3 along,
            Vector3 right,
            float topY,
            float usable,
            float spacing,
            float sideOffset,
            Quaternion rotation,
            string kind,
            PropFactory factory)
        {
            int placed = 0;
            float start = -usable * 0.5f;
            int slots = usable < spacing * 0.65f ? 1 : Mathf.Max(1, Mathf.FloorToInt(usable / Mathf.Max(8f, spacing)) + 1);
            for (int i = 0; i < slots; i++)
            {
                float t = slots == 1 ? 0f : start + (usable * i / (slots - 1));
                Vector3 pos = walk.position + along * t + right * sideOffset;
                pos.y = topY;
                if (!IsSafeSpot(walk, pos, kind))
                    continue;
                factory(parent, pos, rotation, $"{kind}_fill_{parent.gameObject.scene.name}_{placed}");
                _placed.Add(pos);
                _placedKinds.Add(kind);
                placed++;
            }

            return placed;
        }

        private bool IsSafeSpot(Transform walk, Vector3 pos, string kind)
        {
            if (!IsOnSidewalk(walk, pos))
                return false;
            if (IsOnRoad(pos))
                return false;
            if (NearBlocker(pos, kind == "palm" ? doorClearance + 0.6f : doorClearance))
                return false;
            if (NearAny(_placed, pos, 1.2f))
                return false;
            float separation = 1.6f;
            if (kind == "street_light") separation = 22f;
            else if (kind == "palm") separation = 16f;
            else if (kind == "bench") separation = 26f;
            else if (kind == "trash") separation = 18f;
            if (NearSameKind(kind, pos, separation))
                return false;
            if (HitsBuilding(pos, kind))
                return false;
            return true;
        }

        private static bool IsOnSidewalk(Transform walk, Vector3 pos)
        {
            Vector3 local = walk.InverseTransformPoint(pos);
            return Mathf.Abs(local.x) <= 0.52f && Mathf.Abs(local.z) <= 0.52f;
        }

        private bool IsOnRoad(Vector3 pos)
        {
            for (int i = 0; i < _streets.Count; i++)
            {
                Transform street = _streets[i];
                if (street == null)
                    continue;
                Vector3 local = street.InverseTransformPoint(new Vector3(pos.x, street.position.y, pos.z));
                if (Mathf.Abs(local.x) <= 0.48f && Mathf.Abs(local.z) <= 0.48f)
                    return true;
            }

            return false;
        }

        private bool HitsBuilding(Vector3 pos, string kind)
        {
            float radius = kind == "palm" ? 0.7f : 0.38f;
            Vector3 center = pos + Vector3.up * (kind == "palm" ? 1.4f : 0.6f);
            Collider[] hits = Physics.OverlapSphere(center, radius, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < hits.Length; i++)
            {
                Collider hit = hits[i];
                if (hit == null)
                    continue;
                string n = hit.gameObject.name;
                if (n.StartsWith("Sidewalk_") || n.StartsWith("Street_") || n.StartsWith("Curb_") || n.StartsWith("Lane_"))
                    continue;
                if (n.StartsWith("Ring1StreetProps") || n.Contains("_fill_"))
                    continue;
                if (n.StartsWith("Bld_") || n.StartsWith("Building") || n == "Doorway" || n.StartsWith("Wall"))
                    return true;
            }

            return false;
        }

        private float StreetSideSign(Transform walk, Vector3 right)
        {
            Transform nearest = null;
            float best = float.MaxValue;
            for (int i = 0; i < _streets.Count; i++)
            {
                Transform street = _streets[i];
                if (street == null)
                    continue;
                float d = (street.position - walk.position).sqrMagnitude;
                if (d < best)
                {
                    best = d;
                    nearest = street;
                }
            }

            if (nearest == null)
                return 1f;
            float side = Vector3.Dot(nearest.position - walk.position, right);
            return side >= 0f ? 1f : -1f;
        }

        private void CollectScene(Scene scene)
        {
            _sidewalks.Clear();
            _streets.Clear();
            _blockers.Clear();
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
                CollectRecursive(roots[i].transform);

            CollectWorldBlockers();
        }

        private void CollectRecursive(Transform t)
        {
            if (t == null)
                return;
            string n = t.name;
            if (n.StartsWith("Sidewalk_"))
                _sidewalks.Add(t);
            else if (n.StartsWith("Street_"))
                _streets.Add(t);
            else if (IsBlockerName(n))
                _blockers.Add(t.position);

            for (int i = 0; i < t.childCount; i++)
                CollectRecursive(t.GetChild(i));
        }

        private void CollectWorldBlockers()
        {
            int count = SceneManager.sceneCount;
            for (int s = 0; s < count; s++)
            {
                Scene scene = SceneManager.GetSceneAt(s);
                if (!scene.IsValid() || !scene.isLoaded)
                    continue;
                GameObject[] roots = scene.GetRootGameObjects();
                for (int i = 0; i < roots.Length; i++)
                    CollectBlockersRecursive(roots[i].transform);
            }
        }

        private void CollectBlockersRecursive(Transform t)
        {
            if (t == null)
                return;
            if (IsBlockerName(t.name))
                _blockers.Add(t.position);
            for (int i = 0; i < t.childCount; i++)
                CollectBlockersRecursive(t.GetChild(i));
        }

        private static bool IsBlockerName(string name)
        {
            if (string.IsNullOrEmpty(name))
                return false;
            return name == "Doorway" ||
                   name == "RegisterPoint" ||
                   name == "SpawnPoint" ||
                   name.StartsWith("SpawnSlot_") ||
                   name.StartsWith("BusinessSlot_") ||
                   name == "FastTravelPoint";
        }

        private bool NearBlocker(Vector3 pos, float doorRadius)
        {
            for (int i = 0; i < _blockers.Count; i++)
            {
                Vector3 d = _blockers[i] - pos;
                d.y = 0f;
                float radius = d.sqrMagnitude <= spawnClearance * spawnClearance && IsNearSpawn(_blockers[i])
                    ? spawnClearance
                    : doorRadius;
                if (d.sqrMagnitude <= radius * radius)
                    return true;
            }

            return false;
        }

        private static bool IsNearSpawn(Vector3 point)
        {
            // Spawn markers sit on Downtown Plaza; keep a wider berth than doorways.
            return Mathf.Abs(point.x + 35.932f) < 24f && Mathf.Abs(point.z + 14.566f) < 24f;
        }

        private bool NearSameKind(string kind, Vector3 pos, float radius)
        {
            float r2 = radius * radius;
            for (int i = 0; i < _placed.Count; i++)
            {
                if (_placedKinds[i] != kind)
                    continue;
                Vector3 d = _placed[i] - pos;
                d.y = 0f;
                if (d.sqrMagnitude <= r2)
                    return true;
            }

            return false;
        }

        private static bool NearAny(List<Vector3> points, Vector3 pos, float radius)
        {
            float r2 = radius * radius;
            for (int i = 0; i < points.Count; i++)
            {
                Vector3 d = points[i] - pos;
                d.y = 0f;
                if (d.sqrMagnitude <= r2)
                    return true;
            }

            return false;
        }

        private static bool SceneHasKind(Scene scene, string token)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                if (HierarchyHasToken(roots[i].transform, token))
                    return true;
            }

            return false;
        }

        private static bool HierarchyHasToken(Transform t, string token)
        {
            if (t.name.IndexOf(token, System.StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            for (int i = 0; i < t.childCount; i++)
            {
                if (HierarchyHasToken(t.GetChild(i), token))
                    return true;
            }

            return false;
        }

        private static Transform FindDressingRoot(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int i = 0; i < roots.Length; i++)
            {
                Transform found = FindNamed(roots[i].transform, "Dressing");
                if (found != null)
                    return found;
            }

            return roots.Length > 0 ? roots[0].transform : null;
        }

        private static Transform FindNamed(Transform t, string name)
        {
            if (t.name == name)
                return t;
            for (int i = 0; i < t.childCount; i++)
            {
                Transform found = FindNamed(t.GetChild(i), name);
                if (found != null)
                    return found;
            }

            return null;
        }

        private void EnsureMaterials()
        {
            if (_metal != null)
                return;
            _metal = MakeLit("M_Ring1_PropMetal", new Color(0.18f, 0.19f, 0.2f), Color.black, 0.45f, 0.55f);
            _painted = MakeLit("M_Ring1_PropPaint", new Color(0.22f, 0.28f, 0.24f), Color.black, 0.2f, 0.4f);
            _lamp = MakeLit("M_Ring1_LampHead", new Color(1f, 0.92f, 0.72f), new Color(1f, 0.84f, 0.55f) * 2.4f, 0.05f, 0.7f);
            _trunk = MakeLit("M_Ring1_PalmTrunk", new Color(0.42f, 0.3f, 0.18f), Color.black, 0.02f, 0.22f);
            _foliage = MakeLit("M_Ring1_PalmFrond", new Color(0.18f, 0.42f, 0.16f), Color.black, 0.0f, 0.18f);
        }

        private static Material MakeLit(string name, Color color, Color emission, float metallic, float smoothness)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            var mat = new Material(shader) { name = name, enableInstancing = true };
            if (mat.HasProperty("_BaseColor"))
                mat.SetColor("_BaseColor", color);
            if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", color);
            if (mat.HasProperty("_Metallic"))
                mat.SetFloat("_Metallic", metallic);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", smoothness);
            ApplyEmission(mat, emission);
            return mat;
        }

        private GameObject CreateLamp(Transform parent, Vector3 position, Quaternion rotation, string name)
        {
            GameObject root = NewRoot(parent, position, rotation, name);
            AddPrim(root.transform, "Base", PrimitiveType.Cube, new Vector3(0f, 0.08f, 0f), new Vector3(0.32f, 0.16f, 0.32f), _metal, true);
            AddPrim(root.transform, "Pole", PrimitiveType.Cylinder, new Vector3(0f, 2.4f, 0f), new Vector3(0.12f, 2.4f, 0.12f), _metal, true);
            AddPrim(root.transform, "Arm", PrimitiveType.Cube, new Vector3(0.42f, 4.62f, 0f), new Vector3(0.84f, 0.08f, 0.08f), _metal, false);
            AddPrim(root.transform, "Head", PrimitiveType.Cube, new Vector3(0.82f, 4.48f, 0f), new Vector3(0.38f, 0.16f, 0.26f), _lamp, false);
            return root;
        }

        private GameObject CreatePalm(Transform parent, Vector3 position, Quaternion rotation, string name)
        {
            GameObject root = NewRoot(parent, position, rotation, name);
            AddPrim(root.transform, "Trunk", PrimitiveType.Cylinder, new Vector3(0f, 2.3f, 0f), new Vector3(0.28f, 2.3f, 0.28f), _trunk, true);
            AddPrim(root.transform, "Crown", PrimitiveType.Sphere, new Vector3(0f, 4.55f, 0f), new Vector3(1.15f, 0.38f, 1.15f), _foliage, false);
            AddPrim(root.transform, "FrondA", PrimitiveType.Cube, new Vector3(0.85f, 4.45f, 0f), new Vector3(1.7f, 0.08f, 0.38f), _foliage, false);
            AddPrim(root.transform, "FrondB", PrimitiveType.Cube, new Vector3(-0.85f, 4.45f, 0f), new Vector3(1.7f, 0.08f, 0.38f), _foliage, false);
            AddPrim(root.transform, "FrondC", PrimitiveType.Cube, new Vector3(0f, 4.45f, 0.85f), new Vector3(0.38f, 0.08f, 1.7f), _foliage, false);
            AddPrim(root.transform, "FrondD", PrimitiveType.Cube, new Vector3(0f, 4.45f, -0.85f), new Vector3(0.38f, 0.08f, 1.7f), _foliage, false);
            return root;
        }

        private GameObject CreateBench(Transform parent, Vector3 position, Quaternion rotation, string name)
        {
            GameObject root = NewRoot(parent, position, rotation, name);
            AddPrim(root.transform, "Seat", PrimitiveType.Cube, new Vector3(0f, 0.42f, 0f), new Vector3(1.6f, 0.08f, 0.45f), _painted, true);
            AddPrim(root.transform, "Back", PrimitiveType.Cube, new Vector3(0f, 0.72f, -0.18f), new Vector3(1.6f, 0.42f, 0.08f), _painted, true);
            AddPrim(root.transform, "LegL", PrimitiveType.Cube, new Vector3(-0.68f, 0.2f, 0f), new Vector3(0.08f, 0.4f, 0.4f), _metal, true);
            AddPrim(root.transform, "LegR", PrimitiveType.Cube, new Vector3(0.68f, 0.2f, 0f), new Vector3(0.08f, 0.4f, 0.4f), _metal, true);
            return root;
        }

        private GameObject CreateTrash(Transform parent, Vector3 position, Quaternion rotation, string name)
        {
            GameObject root = NewRoot(parent, position, rotation, name);
            AddPrim(root.transform, "Can", PrimitiveType.Cylinder, new Vector3(0f, 0.42f, 0f), new Vector3(0.42f, 0.42f, 0.42f), _painted, true);
            AddPrim(root.transform, "Lid", PrimitiveType.Cylinder, new Vector3(0f, 0.88f, 0f), new Vector3(0.46f, 0.06f, 0.46f), _metal, false);
            return root;
        }

        private static GameObject NewRoot(Transform parent, Vector3 position, Quaternion rotation, string name)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, true);
            go.transform.SetPositionAndRotation(position, rotation);
            return go;
        }

        private static void AddPrim(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 scale, Material mat, bool collider)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = scale;
            var renderer = go.GetComponent<Renderer>();
            if (renderer != null)
                renderer.sharedMaterial = mat;
            if (!collider)
            {
                Collider col = go.GetComponent<Collider>();
                if (col != null)
                    Object.Destroy(col);
            }
        }

        private void ApplyNightGlow()
        {
            EnsureMaterials();
            float night = CurrentNightFactor();
            if (Mathf.Abs(night - _appliedNight) < 0.01f)
                return;
            _appliedNight = night;

            Color emission = new Color(1f, 0.84f, 0.55f) * Mathf.Lerp(0.08f, 3.4f, night);
            ApplyEmission(_lamp, emission);

            if (_sharedLamp == null)
                _sharedLamp = FindSharedLampMaterial();
            if (_sharedLamp != null)
                ApplyEmission(_sharedLamp, emission);
        }

        private static Material FindSharedLampMaterial()
        {
            Material[] materials = Resources.FindObjectsOfTypeAll<Material>();
            for (int i = 0; i < materials.Length; i++)
            {
                Material mat = materials[i];
                if (mat != null && mat.name == "M_City_Lamp")
                    return mat;
            }

            return null;
        }

        private static float CurrentNightFactor()
        {
            if (TimeOfDayManager.Instance != null)
                return TimeOfDayManager.Instance.NightFactor;

            Light sun = RenderSettings.sun;
            if (sun == null)
            {
                Light[] lights = FindObjectsByType<Light>(FindObjectsSortMode.None);
                for (int i = 0; i < lights.Length; i++)
                {
                    if (lights[i] != null && lights[i].type == LightType.Directional)
                    {
                        sun = lights[i];
                        break;
                    }
                }
            }

            if (sun != null)
            {
                float elevation = Vector3.Dot(sun.transform.forward, Vector3.down);
                return Mathf.Clamp01(Mathf.InverseLerp(0.12f, -0.05f, elevation));
            }

            return 1f;
        }

        private static void ApplyEmission(Material mat, Color emission)
        {
            if (mat == null)
                return;
            bool lit = emission.maxColorComponent > 0.001f;
            if (lit)
                mat.EnableKeyword("_EMISSION");
            else
                mat.DisableKeyword("_EMISSION");
            if (mat.HasProperty("_EmissionColor"))
                mat.SetColor("_EmissionColor", emission);
            mat.globalIlluminationFlags = lit
                ? MaterialGlobalIlluminationFlags.RealtimeEmissive
                : MaterialGlobalIlluminationFlags.EmissiveIsBlack;
        }

        private static void DestroyMaterial(Material mat)
        {
            if (mat != null)
                Destroy(mat);
        }
    }
}
