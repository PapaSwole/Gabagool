using System.Collections.Generic;
using System.IO;
using Gabagool.Art;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

/// <summary>
/// Batch-mode preview: renders Ring 0 streets before and after the realistic
/// facade applier runs. Never saves scenes.
/// -executeMethod RealisticFacadePreview.RenderBatch -previewOut &lt;folder&gt;
/// </summary>
public static class RealisticFacadePreview
{
    const string CellsDir = "Assets/_Project/City/Vegas/Vegas_R00/Cells";

    static string Arg(string name, string fallback)
    {
        var a = System.Environment.GetCommandLineArgs();
        for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
        return fallback;
    }

    public static void RenderBatch()
    {
        string outDir = Arg("-previewOut", "PreviewOut");
        Directory.CreateDirectory(outDir);
        var lib = Resources.Load<RealisticFacadeLibrary>("RealisticFacadeLibrary");
        if (lib == null) { Debug.LogError("[Preview] library missing"); EditorApplication.Exit(2); return; }

        // Load the cells around the Downtown Plaza (origin) additively.
        var loaded = new List<Scene>();
        for (int x = -2; x <= 1; x++)
        for (int z = -2; z <= 1; z++)
        {
            string p = CellsDir + "/Vegas_R00_Cell_" + x + "_" + z + ".unity";
            if (!File.Exists(p)) continue;
            loaded.Add(EditorSceneManager.OpenScene(p, OpenSceneMode.Additive));
        }
        Debug.Log("[Preview] loaded cells: " + loaded.Count);

        // Stats
        int buildings = 0, renderers = 0;
        var names = new Dictionary<string, int>();
        foreach (var s in loaded)
        foreach (var root in s.GetRootGameObjects())
        {
            var b = FindBuildings(root.transform);
            if (b == null) continue;
            buildings += b.childCount;
            foreach (var r in b.GetComponentsInChildren<MeshRenderer>(true))
            {
                renderers++;
                string key = r.name;
                names[key] = names.ContainsKey(key) ? names[key] + 1 : 1;
            }
        }
        var sb = new System.Text.StringBuilder();
        sb.AppendLine("buildings " + buildings + " renderers " + renderers);
        foreach (var kv in names) sb.AppendLine(kv.Value + " " + kv.Key + " mat=" );
        File.WriteAllText(Path.Combine(outDir, "stats.txt"), sb.ToString());

        var camGo = new GameObject("PreviewCam");
        var cam = camGo.AddComponent<Camera>();
        cam.fieldOfView = 60f;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 1500f;
        cam.clearFlags = CameraClearFlags.Skybox;

        // Street level view near the plaza looking north-east, and an elevated view.
        var views = new (string name, Vector3 pos, Vector3 look)[]
        {
            ("street", new Vector3(-30f, 2.2f, -45f), new Vector3(30f, 8f, 25f)),
            ("street2", new Vector3(40f, 2.2f, 10f), new Vector3(-20f, 10f, -40f)),
            ("aerial", new Vector3(-120f, 90f, -140f), new Vector3(0f, 10f, 0f)),
        };

        Shader.SetGlobalFloat("_GabagoolNight", 0f);
        foreach (var v in views)
        {
            cam.transform.position = v.pos;
            cam.transform.LookAt(v.look);
            Capture(cam, Path.Combine(outDir, "before_" + v.name + ".png"));
        }

        int before = RealisticFacadeApplier.RenderersTouched;
        foreach (var s in loaded) RealisticFacadeApplier.ApplyToScene(s);
        // The first draw after the swap can come back black while shader variants finish
        // compiling in batch mode, so draw each view once before saving it.
        foreach (var v in views)
        {
            cam.transform.position = v.pos;
            cam.transform.LookAt(v.look);
            Capture(cam, Path.Combine(outDir, "warmup.png"));
        }

        Debug.Log("[Preview] renderers changed: " + (RealisticFacadeApplier.RenderersTouched - before) + " buildings " + RealisticFacadeApplier.BuildingsTouched);

        foreach (var v in views)
        {
            cam.transform.position = v.pos;
            cam.transform.LookAt(v.look);
            Capture(cam, Path.Combine(outDir, "after_" + v.name + ".png"));
        }

        // Night check
        Shader.SetGlobalFloat("_GabagoolNight", 1f);
        cam.transform.position = views[0].pos;
        cam.transform.LookAt(views[0].look);
        Capture(cam, Path.Combine(outDir, "after_street_nightglow.png"));

        var shaders = Shader.Find("Gabagool/Realistic Facade");
        File.AppendAllText(Path.Combine(outDir, "stats.txt"), "shader found: " + (shaders != null) + " supported: " + (shaders != null && shaders.isSupported) + "\n");
        Debug.Log("[Preview] finished");
        EditorApplication.Exit(0);
    }

    static Transform FindBuildings(Transform t)
    {
        if (t.name == "Buildings") return t;
        for (int i = 0; i < t.childCount; i++)
        {
            var d = FindBuildings(t.GetChild(i));
            if (d != null) return d;
        }
        return null;
    }

    static void Capture(Camera cam, string path)
    {
        int w = 1600, h = 900;
        var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32);
        var req = new RenderPipeline.StandardRequest();
        if (RenderPipeline.SupportsRenderRequest(cam, req))
        {
            req.destination = rt;
            RenderPipeline.SubmitRenderRequest(cam, req);
        }
        else
        {
            cam.targetTexture = rt;
            cam.Render();
            cam.targetTexture = null;
        }
        var prev = RenderTexture.active;
        RenderTexture.active = rt;
        var tex = new Texture2D(w, h, TextureFormat.RGB24, false);
        tex.ReadPixels(new Rect(0, 0, w, h), 0, 0);
        tex.Apply();
        RenderTexture.active = prev;
        File.WriteAllBytes(path, tex.EncodeToPNG());
        Object.DestroyImmediate(tex);
        rt.Release();
    }
}
