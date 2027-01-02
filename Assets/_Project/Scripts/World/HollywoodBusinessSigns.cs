using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Gabagool.Core;

namespace Gabagool.World
{
    public class HollywoodBusinessSigns : MonoBehaviour
    {
        private static HollywoodBusinessSigns _instance;
        private static readonly string[] SignFiles =
        {
            "sign_lucky7_diner",
            "sign_neon_lounge",
            "sign_high_roller_pawn",
            "sign_golden_gabagool_club"
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Boot()
        {
            if (_instance != null) return;
            var go = new GameObject("HollywoodBusinessSigns");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<HollywoodBusinessSigns>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            Scene active = SceneManager.GetActiveScene();
            if (active.name == GameFlow.PlaySceneName)
                StartCoroutine(Install());
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.name == GameFlow.PlaySceneName)
            {
                StopAllCoroutines();
                StartCoroutine(Install());
            }
        }

        private IEnumerator Install()
        {
            // Wait until the existing neon dressing and city placement have finished.
            float deadline = Time.realtimeSinceStartup + 60f;
            yield return null;
            yield return null;
            while (Time.realtimeSinceStartup < deadline)
            {
                Scene current = SceneManager.GetSceneByName(GameFlow.PlaySceneName);
                if (!current.IsValid() || !current.isLoaded) yield break;
                bool cityReady = !CityPlayFlow.ShouldLoadCity() || CityPlayFlow.CityReady;
                if (cityReady && (GameObject.Find(NeonSignDresser.RootName) != null || !CityPlayFlow.ShouldLoadCity()))
                    break;
                if (CityPlayFlow.ShouldLoadCity() && !CityPlayFlow.HoldPlayers && !CityPlayFlow.CityReady &&
                    Time.realtimeSinceStartup > deadline - 55f)
                    break;
                yield return null;
            }

            Scene play = SceneManager.GetSceneByName(GameFlow.PlaySceneName);
            if (!play.IsValid() || !play.isLoaded) yield break;

            Shader shader = Shader.Find("Gabagool/Art Business Sign");
            if (shader == null)
                shader = Resources.Load<Shader>("GabagoolArtSigns/GabagoolBusinessSign");
            if (shader == null)
            {
                Debug.LogError("[GabagoolArt] Business sign shader is missing.");
                yield break;
            }

            Transform buildings = null;
            foreach (GameObject root in play.GetRootGameObjects())
            {
                if (root.name == "Block01_Environment")
                    buildings = root.transform.Find("Buildings");
            }
            if (buildings == null)
            {
                Debug.LogWarning("[GabagoolArt] Block01 buildings not found.");
                yield break;
            }

            GameObject neonRoot = GameObject.Find(NeonSignDresser.RootName);
            int installed = 0;
            for (int i = 0; i < SignFiles.Length; i++)
            {
                string buildingName = "Building_0" + (i + 1);
                Transform building = buildings.Find(buildingName);
                if (building == null)
                {
                    foreach (Transform t in buildings.GetComponentsInChildren<Transform>(true))
                    {
                        if (t.name == buildingName) { building = t; break; }
                    }
                }
                if (building == null) continue;

                string signName = "HollywoodSign_" + buildingName;
                if (building.Find(signName) != null) continue;

                Texture2D texture = Resources.Load<Texture2D>("GabagoolArtSigns/" + SignFiles[i]);
                Transform header = building.Find("Wall_Front_Header");
                if (texture == null || header == null)
                {
                    Debug.LogWarning("[GabagoolArt] Cannot place sign on " + buildingName);
                    continue;
                }

                Vector3 outward = -building.forward;
                outward.y = 0f;
                outward.Normalize();
                Vector3 center = header.position;
                Renderer headerRenderer = header.GetComponent<Renderer>();
                if (headerRenderer != null)
                {
                    Bounds b = headerRenderer.bounds;
                    float extent = Mathf.Abs(outward.x) * b.extents.x + Mathf.Abs(outward.z) * b.extents.z;
                    center = b.center + outward * extent;
                }

                float aspect = (float)texture.width / texture.height;
                float height = 4.2f;
                float width = height * aspect;
                if (width > 6.2f)
                {
                    width = 6.2f;
                    height = width / aspect;
                }

                Transform floor = building.Find("Floor");
                float baseY = building.position.y;
                if (floor != null && floor.GetComponent<Renderer>() != null)
                    baseY = Mathf.Min(baseY, floor.GetComponent<Renderer>().bounds.min.y);

                center += outward * 0.32f;
                center.y = Mathf.Max(building.position.y, baseY) + 3.05f + height * 0.5f;

                var sign = new GameObject(signName);
                SceneManager.MoveGameObjectToScene(sign, play);
                sign.transform.position = center;
                sign.transform.rotation = Quaternion.LookRotation(-outward, Vector3.up);
                sign.transform.localScale = new Vector3(width, height, 1f);
                // Child of the building, so the sign follows it into the city.
                sign.transform.SetParent(building, true);

                var mesh = new Mesh { name = signName };
                mesh.vertices = new[]
                {
                    new Vector3(-0.5f, -0.5f, 0f),
                    new Vector3(-0.5f, 0.5f, 0f),
                    new Vector3(0.5f, 0.5f, 0f),
                    new Vector3(0.5f, -0.5f, 0f)
                };
                mesh.uv = new[] { new Vector2(0f, 0f), new Vector2(0f, 1f), new Vector2(1f, 1f), new Vector2(1f, 0f) };
                mesh.triangles = new[] { 0, 1, 2, 0, 2, 3 };
                mesh.normals = new[] { Vector3.back, Vector3.back, Vector3.back, Vector3.back };
                mesh.RecalculateBounds();
                sign.AddComponent<MeshFilter>().sharedMesh = mesh;

                var material = new Material(shader) { name = signName };
                material.SetTexture("_MainTex", texture);
                material.SetFloat("_Intensity", 1.2f);
                var renderer = sign.AddComponent<MeshRenderer>();
                renderer.sharedMaterial = material;
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                sign.AddComponent<HollywoodBusinessSignCleanup>().Init(mesh, material, renderer);

                // Hide only the old generic decorative marquee; purchase objects are untouched.
                if (neonRoot != null)
                {
                    foreach (Transform neon in neonRoot.transform)
                    {
                        if (neon.name != buildingName + "_Neon") continue;
                        foreach (Renderer old in neon.GetComponentsInChildren<Renderer>(true))
                            old.enabled = false;
                    }
                }

                installed++;
                Debug.Log("[GabagoolArt] Placed " + SignFiles[i] + " on " + buildingName + " at " + center);
            }
            Debug.Log("[GabagoolArt] Business signs installed: " + installed);
        }
    }

    public class HollywoodBusinessSignCleanup : MonoBehaviour
    {
        private Mesh _mesh;
        private Material _material;

        public void Init(Mesh mesh, Material material, Renderer renderer)
        {
            _mesh = mesh;
            _material = material;
        }

        private void Update()
        {
            if (_material == null) return;
            float night = TimeOfDayManager.Instance != null ? TimeOfDayManager.Instance.NightFactor : 1f;
            _material.SetFloat("_Intensity", Mathf.Lerp(1f, 1.25f, night));
        }

        private void OnDestroy()
        {
            if (_mesh != null) Destroy(_mesh);
            if (_material != null) Destroy(_material);
        }
    }
}
