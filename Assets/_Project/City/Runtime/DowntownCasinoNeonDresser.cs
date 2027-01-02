using System.Collections.Generic;
using Gabagool.World;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.City
{
    /// <summary>
    /// Places original neon casino signs on the big Downtown casino buildings
    /// when Ring 0 cells stream in. Signs use shared emissive materials, no
    /// realtime lights, and follow the day/night clock.
    /// </summary>
    [DefaultExecutionOrder(-120)]
    public class DowntownCasinoNeonDresser : MonoBehaviour
    {
        public const string RootName = "DowntownCasinoNeon";
        public const int BuildingLayer = 8;

        private static DowntownCasinoNeonDresser _instance;

        private readonly Dictionary<string, GameObject> _signsByBuilding = new Dictionary<string, GameObject>();
        private readonly List<Material> _ownedMaterials = new List<Material>();
        private Material _housingMaterial;
        private Material _faceMaterial;
        private readonly Dictionary<int, Material> _neonByColor = new Dictionary<int, Material>();
        private readonly Dictionary<int, Color> _neonHues = new Dictionary<int, Color>();
        private Font _font;
        private float _nextScan;
        private float _lastOnAmount = -1f;
        private bool _hooked;

        private struct CasinoSign
        {
            public string BuildingName;
            public string SignText;
            public Color Neon;
            public Vector3 StreetHint;
            public bool Blade;
            public bool RoofCrown;
        }

        // Layout names are the project's parody labels for the Downtown casino blocks.
        private static readonly CasinoSign[] Casinos =
        {
            new CasinoSign { BuildingName = "Bld_way_206151453", SignText = "GILDED NUGGET", Neon = new Color(1.00f, 0.78f, 0.18f), StreetHint = new Vector3(-329.0f, 0f, -100.0f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_316174415", SignText = "GILDED NUGGET", Neon = new Color(1.00f, 0.80f, 0.22f), StreetHint = new Vector3(-383.5f, 0f, 143.2f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_316174413", SignText = "GILDED NUGGET", Neon = new Color(1.00f, 0.76f, 0.16f), StreetHint = new Vector3(-266.1f, 0f, 108.4f), Blade = false, RoofCrown = false },
            new CasinoSign { BuildingName = "Bld_way_316174408", SignText = "BENNY'S HALL", Neon = new Color(1.00f, 0.22f, 0.28f), StreetHint = new Vector3(-183.3f, 0f, 156.7f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_544016653", SignText = "BENNY'S HALL", Neon = new Color(1.00f, 0.28f, 0.22f), StreetHint = new Vector3(-131.5f, 0f, 263.5f), Blade = false, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_206291994", SignText = "FOUR JACKS", Neon = new Color(0.18f, 0.92f, 1.00f), StreetHint = new Vector3(-180.8f, 0f, 35.0f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_206291995", SignText = "FOUR JACKS", Neon = new Color(0.22f, 0.78f, 1.00f), StreetHint = new Vector3(-244.3f, 0f, -83.9f), Blade = false, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_699874292", SignText = "FREMONT LODGE", Neon = new Color(1.00f, 0.32f, 0.82f), StreetHint = new Vector3(-107.2f, 0f, 78.9f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_257865725", SignText = "GOLDEN ARCH", Neon = new Color(1.00f, 0.84f, 0.22f), StreetHint = new Vector3(-407.3f, 0f, 105.9f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_316174410", SignText = "CIRCLE RESORT", Neon = new Color(0.35f, 0.95f, 1.00f), StreetHint = new Vector3(-399.5f, 0f, 233.7f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_902340300", SignText = "CIRCLE RESORT", Neon = new Color(0.28f, 0.72f, 1.00f), StreetHint = new Vector3(-434.4f, 0f, 344.4f), Blade = false, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_204346639", SignText = "EL CORTEJO", Neon = new Color(1.00f, 0.38f, 0.18f), StreetHint = new Vector3(213.6f, 0f, -82.3f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_227014225", SignText = "EL CORTEJO", Neon = new Color(1.00f, 0.42f, 0.20f), StreetHint = new Vector3(355.3f, 0f, -126.7f), Blade = false, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_ms_ms_023013100.csv_301", SignText = "CIRCLE RESORT", Neon = new Color(0.30f, 0.90f, 1.00f), StreetHint = new Vector3(-380.9f, 0f, -70.0f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_33967431", SignText = "PIAZZA HOTEL", Neon = new Color(1.00f, 0.42f, 0.72f), StreetHint = new Vector3(-461.2f, 0f, 140.2f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_132157010", SignText = "THE ACE", Neon = new Color(0.32f, 1.00f, 0.48f), StreetHint = new Vector3(-134.3f, 0f, -30.0f), Blade = true, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_544016661", SignText = "CALIFORNIAN", Neon = new Color(1.00f, 0.70f, 0.20f), StreetHint = new Vector3(-326.2f, 0f, 373.9f), Blade = false, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_206128520", SignText = "DOWNTOWN GRANDE", Neon = new Color(0.72f, 0.38f, 1.00f), StreetHint = new Vector3(-20.2f, 0f, 218.8f), Blade = false, RoofCrown = true },
            new CasinoSign { BuildingName = "Bld_way_106228873", SignText = "DEPOT STATION", Neon = new Color(0.20f, 0.88f, 0.92f), StreetHint = new Vector3(-301.2f, 0f, 443.6f), Blade = false, RoofCrown = true }
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (_instance != null)
                return;

            var go = new GameObject("DowntownCasinoNeonDresser");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<DowntownCasinoNeonDresser>();
        }

        private void OnEnable()
        {
            if (_hooked)
                return;
            SceneManager.sceneLoaded += OnSceneLoaded;
            SceneManager.sceneUnloaded += OnSceneUnloaded;
            _hooked = true;
            ScanLoadedScenes();
        }

        private void OnDisable()
        {
            if (!_hooked)
                return;
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneUnloaded -= OnSceneUnloaded;
            _hooked = false;
        }

        private void OnDestroy()
        {
            for (int i = 0; i < _ownedMaterials.Count; i++)
            {
                if (_ownedMaterials[i] != null)
                    Destroy(_ownedMaterials[i]);
            }
            _ownedMaterials.Clear();
            if (_instance == this)
                _instance = null;
        }

        private void Update()
        {
            if (Time.unscaledTime >= _nextScan)
            {
                _nextScan = Time.unscaledTime + 0.75f;
                ScanLoadedScenes();
                CullOrphanSigns();
            }

            ApplyNightGlow(EvaluateOnAmount(CurrentHours()));
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (IsCityScene(scene.name))
                ScanScene(scene);
        }

        private void OnSceneUnloaded(Scene scene)
        {
            if (!IsCityScene(scene.name))
                return;

            var stale = new List<string>();
            foreach (var pair in _signsByBuilding)
            {
                if (pair.Value == null)
                    stale.Add(pair.Key);
            }
            for (int i = 0; i < stale.Count; i++)
                _signsByBuilding.Remove(stale[i]);
        }

        private void ScanLoadedScenes()
        {
            int count = SceneManager.sceneCount;
            for (int i = 0; i < count; i++)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.IsValid() && scene.isLoaded && IsCityScene(scene.name))
                    ScanScene(scene);
            }
        }

        private void ScanScene(Scene scene)
        {
            GameObject[] roots = scene.GetRootGameObjects();
            for (int r = 0; r < roots.Length; r++)
                ScanTransform(roots[r].transform, scene);
        }

        private void ScanTransform(Transform t, Scene scene)
        {
            if (t == null)
                return;

            if (TryGetCasino(t.name, out CasinoSign spec))
            {
                DressBuilding(t, spec, scene);
                return;
            }

            for (int i = 0; i < t.childCount; i++)
                ScanTransform(t.GetChild(i), scene);
        }

        private static bool TryGetCasino(string buildingName, out CasinoSign spec)
        {
            for (int i = 0; i < Casinos.Length; i++)
            {
                if (Casinos[i].BuildingName == buildingName)
                {
                    spec = Casinos[i];
                    return true;
                }
            }

            spec = default;
            return false;
        }

        private void DressBuilding(Transform building, CasinoSign spec, Scene scene)
        {
            if (_signsByBuilding.TryGetValue(spec.BuildingName, out GameObject existing) && existing != null)
                return;

            EnsureMaterials();
            Obb obb = EstimateObb(building);
            Vector3 street = spec.StreetHint;
            street.y = obb.Center.y;
            Vector3 toStreet = street - obb.Center;
            toStreet.y = 0f;
            if (toStreet.sqrMagnitude < 0.01f)
                toStreet = -building.forward;
            toStreet.Normalize();

            Vector3 faceNormal = PickFaceNormal(obb, toStreet);
            Vector3 faceCenter = FaceCenter(obb, faceNormal);
            float faceWidth = FaceWidth(obb, faceNormal);
            float signWidth = Mathf.Clamp(faceWidth * 0.42f, 6.5f, 16f);
            float signHeight = Mathf.Clamp(obb.Size.y * 0.12f, 1.6f, 3.4f);
            float signY = obb.Size.y < 6.2f
                ? obb.MaxY + 0.9f
                : Mathf.Clamp(obb.MinY + Mathf.Max(4.6f, obb.Size.y * 0.58f), obb.MinY + 4.2f, obb.MaxY - 1.1f);

            var root = new GameObject("DowntownCasinoSign_" + spec.BuildingName);
            SceneManager.MoveGameObjectToScene(root, scene);
            root.layer = BuildingLayer;
            root.transform.SetPositionAndRotation(
                new Vector3(faceCenter.x, signY, faceCenter.z) + faceNormal * 0.42f,
                Quaternion.LookRotation(-faceNormal, Vector3.up));

            Material neon = NeonMaterial(spec.Neon);
            BuildMarquee(root.transform, spec.SignText, signWidth, signHeight, neon, spec.Neon);

            if (spec.Blade && obb.Size.y >= 8f)
                BuildBlade(root.transform, spec.SignText, obb, faceNormal, neon, spec.Neon);

            if (spec.RoofCrown && Mathf.Max(obb.Size.x, obb.Size.z) <= 140f)
                BuildRoofCrown(root.transform, obb, neon);

            if (obb.Size.y >= 36f)
                BuildTowerBand(root.transform, spec.SignText, obb, faceNormal, neon, spec.Neon);

            SetLayerRecursive(root.transform, BuildingLayer);
            _signsByBuilding[spec.BuildingName] = root;
            ApplyNightGlow(EvaluateOnAmount(CurrentHours()));
        }

        private void BuildMarquee(Transform parent, string text, float width, float height, Material neon, Color neonColor)
        {
            CreateBox(parent, "Housing", Vector3.zero, new Vector3(width, height, 0.28f), _housingMaterial);
            CreateBox(parent, "Face", new Vector3(0f, 0f, -0.12f), new Vector3(width - 0.28f, height - 0.28f, 0.06f), _faceMaterial);

            float tube = 0.11f;
            float z = -0.18f;
            CreateBox(parent, "NeonTop", new Vector3(0f, height * 0.5f - tube, z), new Vector3(width, tube, tube), neon);
            CreateBox(parent, "NeonBottom", new Vector3(0f, -height * 0.5f + tube, z), new Vector3(width, tube, tube), neon);
            CreateBox(parent, "NeonLeft", new Vector3(-width * 0.5f + tube, 0f, z), new Vector3(tube, height, tube), neon);
            CreateBox(parent, "NeonRight", new Vector3(width * 0.5f - tube, 0f, z), new Vector3(tube, height, tube), neon);

            CreateLabel(parent, "MarqueeText", text, new Vector3(0f, 0f, -0.22f), 0f, Mathf.Clamp(width / Mathf.Max(6f, text.Length) * 0.42f, 0.18f, 0.42f), neonColor);
        }

        private void BuildBlade(Transform parent, string text, Obb obb, Vector3 faceNormal, Material neon, Color neonColor)
        {
            float bladeH = Mathf.Clamp(obb.Size.y * 0.38f, 5.5f, 14f);
            float bladeW = 1.15f;
            var blade = new GameObject("Blade");
            blade.transform.SetParent(parent, false);
            blade.transform.localPosition = new Vector3(Mathf.Clamp(FaceWidth(obb, faceNormal) * 0.28f, 4f, 10f), bladeH * 0.15f, -0.55f);
            blade.transform.localRotation = Quaternion.Euler(0f, 90f, 0f);

            CreateBox(blade.transform, "BladeHousing", Vector3.zero, new Vector3(bladeW, bladeH, 0.22f), _housingMaterial);
            CreateBox(blade.transform, "BladeNeon", new Vector3(0f, 0f, -0.14f), new Vector3(bladeW - 0.18f, bladeH - 0.18f, 0.06f), neon);
            CreateLabel(blade.transform, "BladeText", ShortLabel(text), new Vector3(0f, 0f, -0.2f), 0f, 0.16f, neonColor);
        }

        private void BuildRoofCrown(Transform parent, Obb obb, Material neon)
        {
            var crown = new GameObject("RoofCrown");
            crown.transform.SetParent(parent, true);
            crown.transform.SetPositionAndRotation(Vector3.zero, Quaternion.identity);

            float y = obb.MaxY + 0.18f;
            float hx = Mathf.Min(obb.Size.x * 0.48f, 52f);
            float hz = Mathf.Min(obb.Size.z * 0.48f, 52f);
            Vector3 c = obb.Center;
            Vector3 r = obb.Right;
            Vector3 f = obb.Forward;
            float tube = 0.16f;

            PlaceWorldBox(crown.transform, "CrownFront", c + f * hz + Vector3.up * (y - c.y), Quaternion.LookRotation(f, Vector3.up), new Vector3(hx * 2f, tube, tube), neon);
            PlaceWorldBox(crown.transform, "CrownBack", c - f * hz + Vector3.up * (y - c.y), Quaternion.LookRotation(f, Vector3.up), new Vector3(hx * 2f, tube, tube), neon);
            PlaceWorldBox(crown.transform, "CrownLeft", c - r * hx + Vector3.up * (y - c.y), Quaternion.LookRotation(r, Vector3.up), new Vector3(hz * 2f, tube, tube), neon);
            PlaceWorldBox(crown.transform, "CrownRight", c + r * hx + Vector3.up * (y - c.y), Quaternion.LookRotation(r, Vector3.up), new Vector3(hz * 2f, tube, tube), neon);
        }

        private void BuildTowerBand(Transform parent, string text, Obb obb, Vector3 faceNormal, Material neon, Color neonColor)
        {
            float y = Mathf.Min(obb.MaxY - 3.5f, obb.MinY + Mathf.Min(obb.Size.y * 0.82f, 48f));
            Vector3 faceCenter = FaceCenter(obb, faceNormal);
            var band = new GameObject("TowerBand");
            band.transform.SetParent(parent, true);
            band.transform.SetPositionAndRotation(
                new Vector3(faceCenter.x, y, faceCenter.z) + faceNormal * 0.5f,
                Quaternion.LookRotation(-faceNormal, Vector3.up));

            float width = Mathf.Clamp(FaceWidth(obb, faceNormal) * 0.5f, 8f, 18f);
            CreateBox(band.transform, "BandHousing", Vector3.zero, new Vector3(width, 2.2f, 0.24f), _housingMaterial);
            CreateBox(band.transform, "BandNeon", new Vector3(0f, 0f, -0.14f), new Vector3(width - 0.2f, 0.12f, 0.08f), neon);
            CreateLabel(band.transform, "BandText", text, new Vector3(0f, 0f, -0.2f), 0f, 0.28f, neonColor);
        }

        private void CreateLabel(Transform parent, string name, string text, Vector3 localPos, float yaw, float charSize, Color color)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localRotation = Quaternion.Euler(0f, yaw, 0f);
            var tm = go.AddComponent<TextMesh>();
            tm.text = text;
            tm.font = _font;
            tm.fontSize = 64;
            tm.characterSize = charSize;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.fontStyle = FontStyle.Bold;
            tm.color = color;
            var renderer = go.GetComponent<MeshRenderer>();
            if (renderer != null)
            {
                renderer.sharedMaterial = LabelMaterial(color);
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }
        }

        private static string ShortLabel(string text)
        {
            if (string.IsNullOrEmpty(text))
                return "CASINO";
            string[] parts = text.Split(' ');
            return parts[0];
        }

        private Transform CreateBox(Transform parent, string name, Vector3 localPos, Vector3 scale, Material material)
        {
            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = name;
            box.transform.SetParent(parent, false);
            box.transform.localPosition = localPos;
            box.transform.localRotation = Quaternion.identity;
            box.transform.localScale = scale;
            var col = box.GetComponent<Collider>();
            if (col != null)
                Destroy(col);
            var renderer = box.GetComponent<Renderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            renderer.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            return box.transform;
        }

        private void PlaceWorldBox(Transform parent, string name, Vector3 worldPos, Quaternion worldRot, Vector3 scale, Material material)
        {
            Transform box = CreateBox(parent, name, Vector3.zero, scale, material);
            box.SetPositionAndRotation(worldPos, worldRot);
            box.localScale = scale;
        }

        private void EnsureMaterials()
        {
            if (_housingMaterial != null)
                return;

            _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            _housingMaterial = Track(UrpEmissionUtil.CreateLitMaterial("M_DowntownCasinoHousing", new Color(0.06f, 0.06f, 0.07f), Color.black, 0.35f));
            _faceMaterial = Track(UrpEmissionUtil.CreateLitMaterial("M_DowntownCasinoFace", new Color(0.08f, 0.05f, 0.07f), Color.black, 0.2f));
            _housingMaterial.enableInstancing = true;
            _faceMaterial.enableInstancing = true;
        }

        private Material NeonMaterial(Color color)
        {
            int key = ColorKey(color);
            if (_neonByColor.TryGetValue(key, out Material existing) && existing != null)
                return existing;

            Material mat = Track(UrpEmissionUtil.CreateLitMaterial("M_DowntownCasinoNeon_" + key, color * 0.35f, color * 0.2f, 0.72f));
            mat.enableInstancing = true;
            _neonByColor[key] = mat;
            _neonHues[key] = color;
            _lastOnAmount = -1f;
            return mat;
        }

        private Material LabelMaterial(Color color)
        {
            int key = ColorKey(color) ^ 0x51f15e;
            if (_neonByColor.TryGetValue(key, out Material existing) && existing != null)
                return existing;

            Shader shader = Shader.Find("Universal Render Pipeline/Unlit");
            if (shader == null)
                shader = Shader.Find("Unlit/Transparent");
            if (shader == null)
                shader = Shader.Find("Unlit/Color");
            if (shader == null)
                shader = UrpEmissionUtil.FindLitShader();
            var mat = new Material(shader) { name = "M_DowntownCasinoLabel_" + key };
            if (_font != null && _font.material != null && _font.material.mainTexture != null)
            {
                if (mat.HasProperty("_BaseMap"))
                    mat.SetTexture("_BaseMap", _font.material.mainTexture);
                if (mat.HasProperty("_MainTex"))
                    mat.SetTexture("_MainTex", _font.material.mainTexture);
            }
            UrpEmissionUtil.SetBaseColor(mat, color);
            Track(mat);
            _neonByColor[key] = mat;
            return mat;
        }

        private Material Track(Material mat)
        {
            _ownedMaterials.Add(mat);
            return mat;
        }

        private static int ColorKey(Color color)
        {
            Color32 c = color;
            return (c.r << 16) | (c.g << 8) | c.b;
        }

        private void ApplyNightGlow(float onAmount)
        {
            if (Mathf.Abs(onAmount - _lastOnAmount) < 0.002f && _lastOnAmount >= 0f)
                return;
            _lastOnAmount = onAmount;

            if (_faceMaterial != null)
            {
                Color faceEmission = new Color(0.35f, 0.12f, 0.18f) * (0.15f + 1.4f * onAmount);
                UrpEmissionUtil.ApplyEmission(_faceMaterial, faceEmission);
            }

            foreach (var pair in _neonHues)
            {
                if (!_neonByColor.TryGetValue(pair.Key, out Material mat) || mat == null)
                    continue;

                Color hue = pair.Value;
                hue.a = 1f;
                float intensity = Mathf.Lerp(0.05f, 6.2f, onAmount);
                UrpEmissionUtil.SetBaseColor(mat, Color.Lerp(hue * 0.18f, hue * 0.55f, onAmount));
                UrpEmissionUtil.ApplyEmission(mat, hue * intensity);
            }
        }

        private void CullOrphanSigns()
        {
            var stale = new List<string>();
            foreach (var pair in _signsByBuilding)
            {
                if (pair.Value == null)
                    stale.Add(pair.Key);
            }
            for (int i = 0; i < stale.Count; i++)
                _signsByBuilding.Remove(stale[i]);
        }

        private static bool IsCityScene(string sceneName)
        {
            return !string.IsNullOrEmpty(sceneName) &&
                   (sceneName.StartsWith("Vegas_R00") || sceneName.StartsWith("Vegas_R01"));
        }

        private static float CurrentHours()
        {
            return TimeOfDayManager.Instance != null
                ? TimeOfDayManager.Instance.TimeOfDayHours
                : TimeOfDayManager.DefaultStartHour;
        }

        private static float EvaluateOnAmount(float hours)
        {
            hours = TimeOfDayManager.RepeatHours(hours);
            const float duskOnHour = 17.25f;
            const float dawnOffHour = 6.5f;
            const float fade = 0.6f;

            if (hours >= duskOnHour)
                return Mathf.Clamp01((hours - duskOnHour) / fade);
            if (hours < dawnOffHour)
                return 1f;
            if (hours < dawnOffHour + fade)
                return 1f - Mathf.Clamp01((hours - dawnOffHour) / fade);
            return 0f;
        }

        private static void SetLayerRecursive(Transform t, int layer)
        {
            t.gameObject.layer = layer;
            for (int i = 0; i < t.childCount; i++)
                SetLayerRecursive(t.GetChild(i), layer);
        }

        private struct Obb
        {
            public Vector3 Center;
            public Vector3 Right;
            public Vector3 Forward;
            public Vector3 Size;
            public float MinY;
            public float MaxY;
        }

        private static Obb EstimateObb(Transform building)
        {
            var obb = new Obb
            {
                Right = building.right,
                Forward = building.forward,
                Center = building.position
            };

            bool cube = building.childCount == 0 && building.GetComponent<Renderer>() != null;
            if (cube)
            {
                Vector3 scale = building.lossyScale;
                obb.Size = new Vector3(Mathf.Abs(scale.x), Mathf.Abs(scale.y), Mathf.Abs(scale.z));
                obb.Center = building.position;
                obb.MinY = obb.Center.y - obb.Size.y * 0.5f;
                obb.MaxY = obb.Center.y + obb.Size.y * 0.5f;
                return obb;
            }

            Renderer[] renderers = building.GetComponentsInChildren<Renderer>();
            if (renderers.Length == 0)
            {
                obb.Size = new Vector3(24f, 12f, 24f);
                obb.MinY = building.position.y;
                obb.MaxY = building.position.y + 12f;
                return obb;
            }

            Bounds local = new Bounds(building.InverseTransformPoint(renderers[0].bounds.center), Vector3.zero);
            for (int i = 0; i < renderers.Length; i++)
            {
                if (renderers[i] == null)
                    continue;
                EncapsulateWorldBounds(ref local, building, renderers[i].bounds);
            }

            Vector3 lossy = building.lossyScale;
            obb.Size = new Vector3(
                Mathf.Abs(local.size.x * lossy.x),
                Mathf.Abs(local.size.y * lossy.y),
                Mathf.Abs(local.size.z * lossy.z));
            obb.Center = building.TransformPoint(local.center);
            Bounds world = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
            {
                if (renderers[i] != null)
                    world.Encapsulate(renderers[i].bounds);
            }
            obb.MinY = world.min.y;
            obb.MaxY = world.max.y;
            obb.Center.y = (obb.MinY + obb.MaxY) * 0.5f;
            obb.Size.y = Mathf.Max(3f, obb.MaxY - obb.MinY);
            return obb;
        }

        private static void EncapsulateWorldBounds(ref Bounds local, Transform building, Bounds world)
        {
            Vector3 c = world.center;
            Vector3 e = world.extents;
            for (int ix = -1; ix <= 1; ix += 2)
            for (int iy = -1; iy <= 1; iy += 2)
            for (int iz = -1; iz <= 1; iz += 2)
            {
                Vector3 corner = c + new Vector3(e.x * ix, e.y * iy, e.z * iz);
                local.Encapsulate(building.InverseTransformPoint(corner));
            }
        }

        private static Vector3 PickFaceNormal(Obb obb, Vector3 toStreet)
        {
            Vector3[] normals =
            {
                obb.Forward, -obb.Forward, obb.Right, -obb.Right
            };
            Vector3 best = normals[0];
            float bestDot = float.NegativeInfinity;
            for (int i = 0; i < normals.Length; i++)
            {
                Vector3 n = normals[i];
                n.y = 0f;
                if (n.sqrMagnitude < 0.001f)
                    continue;
                n.Normalize();
                float d = Vector3.Dot(n, toStreet);
                if (d > bestDot)
                {
                    bestDot = d;
                    best = n;
                }
            }
            return best;
        }

        private static Vector3 FaceCenter(Obb obb, Vector3 faceNormal)
        {
            float depth = Mathf.Abs(Vector3.Dot(faceNormal, obb.Forward)) > 0.7f
                ? obb.Size.z * 0.5f
                : obb.Size.x * 0.5f;
            Vector3 center = obb.Center;
            center.y = obb.MinY;
            return center + faceNormal * depth;
        }

        private static float FaceWidth(Obb obb, Vector3 faceNormal)
        {
            return Mathf.Abs(Vector3.Dot(faceNormal, obb.Forward)) > 0.7f ? obb.Size.x : obb.Size.z;
        }
    }
}
