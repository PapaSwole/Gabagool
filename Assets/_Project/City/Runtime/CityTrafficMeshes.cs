using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Loads shared static meshes for parked cars and traffic props.
/// Meshes are exported from CC0 Quaternius FBX files and kept in StreamingAssets
/// so the dresser does not depend on empty Art wrapper prefabs.
/// </summary>
public static class CityTrafficMeshes
{
    public const string FolderName = "GabagoolCity/Traffic";

    static readonly Dictionary<string, Mesh> Meshes = new Dictionary<string, Mesh>();
    static readonly Dictionary<string, Material> Materials = new Dictionary<string, Material>();
    static bool _loaded;
    static Shader _lit;

    public static Mesh CarNormal1 => GetMesh("car_normal1");
    public static Mesh CarNormal2 => GetMesh("car_normal2");
    public static Mesh CarSuv => GetMesh("car_suv");
    public static Mesh CarTaxi => GetMesh("car_taxi");
    public static Mesh TrafficCone => GetMesh("traffic_cone");
    public static Mesh TrafficLight => GetMesh("traffic_light");
    public static Mesh StopSign => GetMesh("stop_sign");
    public static Mesh Barrier { get; private set; }

    public static Material[] MaterialsFor(Mesh mesh)
    {
        EnsureLoaded();
        if (mesh == null)
            return Array.Empty<Material>();
        if (_meshMaterials.TryGetValue(mesh, out Material[] mats))
            return mats;
        return Array.Empty<Material>();
    }

    static readonly Dictionary<Mesh, Material[]> _meshMaterials = new Dictionary<Mesh, Material[]>();

    public static void EnsureLoaded()
    {
        if (_loaded)
            return;
        _loaded = true;
        _lit = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard") ?? Shader.Find("Diffuse");

        LoadMesh("car_normal1");
        LoadMesh("car_normal2");
        LoadMesh("car_suv");
        LoadMesh("car_taxi");
        LoadMesh("traffic_cone");
        LoadMesh("traffic_light");
        LoadMesh("stop_sign");
        Barrier = BuildBarrierMesh();
        _meshMaterials[Barrier] = new[] { GetMaterial("BarrierOrange"), GetMaterial("BarrierWhite") };
    }

    public static Mesh GetMesh(string id)
    {
        EnsureLoaded();
        return Meshes.TryGetValue(id, out Mesh mesh) ? mesh : null;
    }

    public static Mesh PickCar(int seed, out string kind)
    {
        int pick = Mathf.Abs(seed) % 10;
        if (pick == 0)
        {
            kind = "taxi";
            return CarTaxi;
        }

        if (pick <= 2)
        {
            kind = "suv";
            return CarSuv;
        }

        if (pick <= 6)
        {
            kind = "sedan";
            return CarNormal1;
        }

        kind = "compact";
        return CarNormal2;
    }

    static void LoadMesh(string id)
    {
        string path = Path.Combine(Application.streamingAssetsPath, FolderName, id + ".bytes");
        if (!File.Exists(path))
        {
            Debug.LogWarning("[CityTraffic] Missing mesh " + path);
            return;
        }

        try
        {
            using (var stream = File.OpenRead(path))
            using (var reader = new BinaryReader(stream))
            {
                string magic = new string(reader.ReadChars(4));
                if (magic != "GTRF")
                    throw new InvalidDataException("bad magic");
                int version = reader.ReadInt32();
                if (version != 1)
                    throw new InvalidDataException("bad version");
                int subCount = reader.ReadInt32();
                var vertices = new List<Vector3>(4096);
                var normals = new List<Vector3>(4096);
                var subIndices = new List<int[]>(subCount);
                var mats = new Material[subCount];
                for (int s = 0; s < subCount; s++)
                {
                    int nameLen = reader.ReadUInt16();
                    string matName = new string(reader.ReadChars(nameLen));
                    int vCount = reader.ReadInt32();
                    int iCount = reader.ReadInt32();
                    int baseIndex = vertices.Count;
                    for (int i = 0; i < vCount; i++)
                        vertices.Add(new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle()));
                    for (int i = 0; i < vCount; i++)
                        normals.Add(new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle()));
                    var indices = new int[iCount];
                    for (int i = 0; i < iCount; i++)
                        indices[i] = reader.ReadInt32() + baseIndex;
                    subIndices.Add(indices);
                    mats[s] = GetMaterial(matName);
                }

                var mesh = new Mesh { name = "Traffic_" + id };
                mesh.indexFormat = vertices.Count > 65000 ? IndexFormat.UInt32 : IndexFormat.UInt16;
                mesh.SetVertices(vertices);
                mesh.SetNormals(normals);
                mesh.subMeshCount = subCount;
                for (int s = 0; s < subCount; s++)
                    mesh.SetTriangles(subIndices[s], s, true);
                mesh.RecalculateBounds();
                mesh.UploadMeshData(true);
                Meshes[id] = mesh;
                _meshMaterials[mesh] = mats;
            }
        }
        catch (Exception ex)
        {
            Debug.LogWarning("[CityTraffic] Failed to load " + id + ": " + ex.Message);
        }
    }

    public static Material GetMaterial(string name)
    {
        if (Materials.TryGetValue(name, out Material existing) && existing != null)
            return existing;

        Color color = ColorFor(name);
        var mat = new Material(_lit != null ? _lit : Shader.Find("Sprites/Default"))
        {
            name = "Traffic_" + name,
            enableInstancing = true
        };
        if (mat.HasProperty("_BaseColor"))
            mat.SetColor("_BaseColor", color);
        if (mat.HasProperty("_Color"))
            mat.SetColor("_Color", color);
        if (mat.HasProperty("_Metallic"))
            mat.SetFloat("_Metallic", name.IndexOf("Grey", StringComparison.OrdinalIgnoreCase) >= 0 || name == "Black" ? 0.35f : 0.05f);
        if (mat.HasProperty("_Smoothness"))
            mat.SetFloat("_Smoothness", name.IndexOf("Window", StringComparison.OrdinalIgnoreCase) >= 0 ? 0.72f : 0.28f);
        if (IsEmissive(name) && mat.HasProperty("_EmissionColor"))
        {
            mat.EnableKeyword("_EMISSION");
            mat.SetColor("_EmissionColor", color * 1.4f);
        }

        Materials[name] = mat;
        return mat;
    }

    static bool IsEmissive(string name)
    {
        return name.IndexOf("Headlight", StringComparison.OrdinalIgnoreCase) >= 0
            || name.IndexOf("TailLight", StringComparison.OrdinalIgnoreCase) >= 0
            || name.StartsWith("Red", StringComparison.OrdinalIgnoreCase)
            || name.StartsWith("Yellow", StringComparison.OrdinalIgnoreCase)
            || name.StartsWith("Green", StringComparison.OrdinalIgnoreCase);
    }

    static Color ColorFor(string name)
    {
        switch (name)
        {
            case "Blue": return new Color(0.16f, 0.32f, 0.62f);
            case "LightBlue": return new Color(0.38f, 0.58f, 0.78f);
            case "White": return new Color(0.90f, 0.90f, 0.88f);
            case "Yellow": return new Color(0.93f, 0.78f, 0.12f);
            case "Windows": return new Color(0.12f, 0.16f, 0.20f);
            case "Black": return new Color(0.07f, 0.07f, 0.08f);
            case "Grey": return new Color(0.42f, 0.43f, 0.45f);
            case "DarkGrey": return new Color(0.22f, 0.23f, 0.24f);
            case "Headlights": return new Color(0.95f, 0.95f, 0.82f);
            case "TailLights": return new Color(0.72f, 0.08f, 0.08f);
            case "DarkOrange": return new Color(0.72f, 0.32f, 0.08f);
            case "Orange": return new Color(0.92f, 0.42f, 0.08f);
            case "Pole": return new Color(0.35f, 0.36f, 0.38f);
            case "BarrierOrange": return new Color(0.90f, 0.38f, 0.08f);
            case "BarrierWhite": return new Color(0.92f, 0.92f, 0.90f);
            case "Material.007": return new Color(0.55f, 0.18f, 0.16f);
            default:
                if (name.StartsWith("Red", StringComparison.OrdinalIgnoreCase))
                    return new Color(0.78f, 0.10f, 0.10f);
                if (name.StartsWith("Yellow", StringComparison.OrdinalIgnoreCase))
                    return new Color(0.93f, 0.78f, 0.12f);
                if (name.StartsWith("Green", StringComparison.OrdinalIgnoreCase))
                    return new Color(0.12f, 0.62f, 0.22f);
                return new Color(0.55f, 0.55f, 0.55f);
        }
    }

    static Mesh BuildBarrierMesh()
    {
        // Two striped boards on short posts. Local +Z is the long axis.
        var verts = new List<Vector3>();
        var norms = new List<Vector3>();
        var orange = new List<int>();
        var white = new List<int>();

        void Box(Vector3 center, Vector3 size, List<int> dest)
        {
            Vector3 h = size * 0.5f;
            Vector3[] c =
            {
                center + new Vector3(-h.x, -h.y, -h.z),
                center + new Vector3(h.x, -h.y, -h.z),
                center + new Vector3(h.x, h.y, -h.z),
                center + new Vector3(-h.x, h.y, -h.z),
                center + new Vector3(-h.x, -h.y, h.z),
                center + new Vector3(h.x, -h.y, h.z),
                center + new Vector3(h.x, h.y, h.z),
                center + new Vector3(-h.x, h.y, h.z)
            };
            int[][] faces =
            {
                new[] { 0, 3, 2, 1 },
                new[] { 5, 6, 7, 4 },
                new[] { 4, 7, 3, 0 },
                new[] { 1, 2, 6, 5 },
                new[] { 3, 7, 6, 2 },
                new[] { 4, 0, 1, 5 }
            };
            Vector3[] faceN =
            {
                Vector3.back, Vector3.forward, Vector3.left, Vector3.right, Vector3.up, Vector3.down
            };
            for (int f = 0; f < faces.Length; f++)
            {
                int start = verts.Count;
                for (int i = 0; i < 4; i++)
                {
                    verts.Add(c[faces[f][i]]);
                    norms.Add(faceN[f]);
                }

                dest.Add(start);
                dest.Add(start + 1);
                dest.Add(start + 2);
                dest.Add(start);
                dest.Add(start + 2);
                dest.Add(start + 3);
            }
        }

        Box(new Vector3(-0.85f, 0.45f, 0f), new Vector3(0.08f, 0.9f, 0.08f), orange);
        Box(new Vector3(0.85f, 0.45f, 0f), new Vector3(0.08f, 0.9f, 0.08f), orange);
        Box(new Vector3(0f, 0.72f, 0f), new Vector3(1.9f, 0.16f, 0.08f), orange);
        Box(new Vector3(-0.45f, 0.72f, 0.01f), new Vector3(0.42f, 0.16f, 0.09f), white);
        Box(new Vector3(0.45f, 0.72f, 0.01f), new Vector3(0.42f, 0.16f, 0.09f), white);

        var mesh = new Mesh { name = "Traffic_Barrier" };
        mesh.SetVertices(verts);
        mesh.SetNormals(norms);
        mesh.subMeshCount = 2;
        mesh.SetTriangles(orange, 0, true);
        mesh.SetTriangles(white, 1, true);
        mesh.RecalculateBounds();
        mesh.UploadMeshData(true);
        return mesh;
    }
}
