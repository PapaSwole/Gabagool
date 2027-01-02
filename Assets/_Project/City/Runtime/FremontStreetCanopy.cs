using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City
{
    /// <summary>
    /// Real-scale Fremont Street Experience barrel-vault canopy from Main Street
    /// to 4th Street. The LED underside is an emissive light show with no extra
    /// realtime lights, so night Downtown stays cheap to render.
    /// </summary>
    public sealed class FremontStreetCanopy : MonoBehaviour
    {
        public const string RootName = "FremontStreetCanopy";

        // Official canopy: 1,375 ft long, 90 ft wide, 90 ft peak. OSM roof
        // way/1428180251 sits on the same Main Street–4th Street span.
        public const float LengthMeters = 419.1f;
        public const float WidthMeters = 27.432f;
        public const float PeakHeightMeters = 27.432f;
        public const float EdgeHeightMeters = 24.384f;
        public const int ColumnCount = 16;
        public const int LedBayCount = 20;

        // Roof-derived centerline in Ring 0 local meters, west (Main) to east (4th).
        private static readonly Vector2[] Centerline =
        {
            new Vector2(-412.585f, 170.722f),
            new Vector2(-389.948f, 158.747f),
            new Vector2(-366.569f, 146.461f),
            new Vector2(-343.176f, 134.204f),
            new Vector2(-319.025f, 123.360f),
            new Vector2(-296.520f, 109.446f),
            new Vector2(-273.214f, 97.024f),
            new Vector2(-250.211f, 84.040f),
            new Vector2(-226.896f, 71.635f),
            new Vector2(-203.478f, 59.423f),
            new Vector2(-180.256f, 46.846f),
            new Vector2(-157.082f, 34.180f),
            new Vector2(-132.972f, 23.260f),
            new Vector2(-109.648f, 10.873f),
            new Vector2(-86.388f, -1.632f),
            new Vector2(-63.045f, -13.985f),
            new Vector2(-40.457f, -26.052f),
        };

        private const int ArcSegments = 10;
        private const float FrameStepMeters = 8.4f;
        private const float LedInsetMeters = 0.12f;
        private const float ShowStepSeconds = 0.05f;

        private static readonly int EmissionColorId = Shader.PropertyToID("_EmissionColor");
        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        private readonly MaterialPropertyBlock _block = new MaterialPropertyBlock();
        private readonly System.Collections.Generic.List<Mesh> _ownedMeshes = new System.Collections.Generic.List<Mesh>(32);
        private readonly System.Collections.Generic.List<Material> _ownedMaterials = new System.Collections.Generic.List<Material>(4);
        private MeshRenderer[] _ledBays;
        private float _showTimer;
        private float _showTime;
        private int _pattern;

        public static FremontStreetCanopy Spawn()
        {
            var existing = FindAnyObjectByType<FremontStreetCanopy>();
            if (existing != null)
                return existing;

            var root = new GameObject(RootName);
            DontDestroyOnLoad(root);
            var canopy = root.AddComponent<FremontStreetCanopy>();
            canopy.Build();
            return canopy;
        }

        private void Update()
        {
            if (_ledBays == null || _ledBays.Length == 0)
                return;

            _showTimer += Time.deltaTime;
            if (_showTimer < ShowStepSeconds)
                return;

            _showTime += _showTimer;
            _showTimer = 0f;
            if (_showTime > 18f)
            {
                _showTime = 0f;
                _pattern = (_pattern + 1) % 4;
            }

            float night = NightFactor();
            float glow = Mathf.Lerp(0.22f, 1f, night);
            for (int i = 0; i < _ledBays.Length; i++)
            {
                MeshRenderer bay = _ledBays[i];
                if (bay == null)
                    continue;

                Color rgb = SampleShow(i, _showTime, _pattern);
                Color emission = rgb * (glow * Mathf.Lerp(1.4f, 5.6f, night));
                bay.GetPropertyBlock(_block);
                _block.SetColor(BaseColorId, Color.Lerp(new Color(0.08f, 0.09f, 0.12f), rgb * 0.35f, glow));
                _block.SetColor(EmissionColorId, emission);
                bay.SetPropertyBlock(_block);
            }
        }

        private void OnDestroy()
        {
            for (int i = 0; i < _ownedMeshes.Count; i++)
            {
                if (_ownedMeshes[i] != null)
                    Destroy(_ownedMeshes[i]);
            }

            for (int i = 0; i < _ownedMaterials.Count; i++)
            {
                if (_ownedMaterials[i] != null)
                    Destroy(_ownedMaterials[i]);
            }
        }

        private void Build()
        {
            Vector3[] samples = Resample(TrimToLength(Centerline, LengthMeters), FrameStepMeters);
            Material frameMat = MakeLit("M_FremontCanopyFrame", new Color(0.78f, 0.80f, 0.82f), Color.black, 0.45f, 0.55f);
            Material columnMat = MakeLit("M_FremontCanopyColumn", new Color(0.86f, 0.87f, 0.88f), Color.black, 0.35f, 0.4f);
            Material shellMat = MakeLit("M_FremontCanopyShell", new Color(0.18f, 0.19f, 0.22f), Color.black, 0.2f, 0.15f);
            Material ledMaterial = MakeLit("M_FremontCanopyLed", new Color(0.05f, 0.06f, 0.08f), new Color(0.4f, 0.5f, 0.8f), 0.7f, 0.05f);
            ledMaterial.SetFloat("_Cull", 0f);
            ledMaterial.EnableKeyword("_EMISSION");
            ledMaterial.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;

            Mesh shell = BuildVaultShell(samples, WidthMeters, PeakHeightMeters, EdgeHeightMeters, 0.18f);
            CreateMeshObject("CanopyShell", shell, shellMat, false);

            Mesh frame = BuildSpaceFrame(samples, WidthMeters, PeakHeightMeters, EdgeHeightMeters);
            CreateMeshObject("CanopyFrame", frame, frameMat, false);

            BuildColumns(samples, columnMat);
            BuildLedBays(samples, ledMaterial);
            BuildEndPortal(samples[0], samples[1], frameMat, true);
            BuildEndPortal(samples[samples.Length - 1], samples[samples.Length - 2], frameMat, false);
        }

        private void BuildLedBays(Vector3[] samples, Material ledMaterial)
        {
            _ledBays = new MeshRenderer[LedBayCount];
            int last = samples.Length - 1;
            for (int bay = 0; bay < LedBayCount; bay++)
            {
                int i0 = Mathf.RoundToInt(bay * last / (float)LedBayCount);
                int i1 = Mathf.RoundToInt((bay + 1) * last / (float)LedBayCount);
                if (i1 <= i0)
                    i1 = Mathf.Min(last, i0 + 1);

                var slice = new Vector3[i1 - i0 + 1];
                for (int i = 0; i < slice.Length; i++)
                    slice[i] = samples[i0 + i];

                Mesh mesh = BuildLedBayMesh(slice, WidthMeters - 0.8f, PeakHeightMeters - LedInsetMeters, EdgeHeightMeters - LedInsetMeters);
                GameObject go = CreateMeshObject("LedBay_" + bay.ToString("00"), mesh, ledMaterial, false);
                MeshRenderer renderer = go.GetComponent<MeshRenderer>();
                renderer.shadowCastingMode = ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                _ledBays[bay] = renderer;
            }
        }

        private void BuildColumns(Vector3[] samples, Material material)
        {
            int pairs = ColumnCount / 2;
            float half = WidthMeters * 0.5f - 0.35f;
            for (int i = 0; i < pairs; i++)
            {
                float t = (i + 0.5f) / pairs;
                SampleAt(samples, t, out Vector3 point, out Vector3 tangent);
                Vector3 right = Vector3.Cross(Vector3.up, tangent).normalized;
                for (int side = -1; side <= 1; side += 2)
                {
                    Vector3 pos = point + right * (half * side);
                    pos.y = 0f;
                    var column = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                    column.name = "CanopyColumn";
                    column.transform.SetParent(transform, false);
                    column.transform.position = pos + Vector3.up * (EdgeHeightMeters * 0.5f);
                    column.transform.localScale = new Vector3(0.85f, EdgeHeightMeters * 0.5f, 0.85f);
                    column.GetComponent<MeshRenderer>().sharedMaterial = material;
                    column.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
                }
            }
        }

        private void BuildEndPortal(Vector3 end, Vector3 inward, Material material, bool west)
        {
            Vector3 tangent = (inward - end);
            tangent.y = 0f;
            tangent.Normalize();
            Vector3 right = Vector3.Cross(Vector3.up, tangent).normalized;
            var portal = new GameObject(west ? "CanopyPortalWest" : "CanopyPortalEast");
            portal.transform.SetParent(transform, false);

            Mesh mesh = BuildPortalMesh(end, tangent, right);
            _ownedMeshes.Add(mesh);
            var filter = portal.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = portal.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
        }

        private GameObject CreateMeshObject(string name, Mesh mesh, Material material, bool collider)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            _ownedMeshes.Add(mesh);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            if (collider)
                go.AddComponent<MeshCollider>().sharedMesh = mesh;
            return go;
        }

        private static Mesh BuildVaultShell(Vector3[] samples, float width, float peakY, float edgeY, float thickness)
        {
            int rings = samples.Length;
            int cols = ArcSegments + 1;
            var verts = new Vector3[rings * cols * 2];
            var norms = new Vector3[verts.Length];
            var uvs = new Vector2[verts.Length];

            for (int r = 0; r < rings; r++)
            {
                Vector3 tangent = TangentAt(samples, r);
                Vector3 right = Vector3.Cross(Vector3.up, tangent).normalized;
                for (int c = 0; c < cols; c++)
                {
                    float t = c / (float)ArcSegments;
                    Vector3 inner = VaultPoint(samples[r], right, t, width, peakY, edgeY);
                    Vector3 radial = (inner - samples[r]);
                    radial.y = inner.y - edgeY;
                    radial.Normalize();
                    int iInner = r * cols + c;
                    int iOuter = rings * cols + iInner;
                    verts[iInner] = inner;
                    verts[iOuter] = inner + radial * thickness;
                    norms[iInner] = -radial;
                    norms[iOuter] = radial;
                    uvs[iInner] = new Vector2(t, r / (float)(rings - 1));
                    uvs[iOuter] = uvs[iInner];
                }
            }

            var tris = new int[(rings - 1) * ArcSegments * 12];
            int ti = 0;
            for (int r = 0; r < rings - 1; r++)
            {
                for (int c = 0; c < ArcSegments; c++)
                {
                    int i00 = r * cols + c;
                    int i10 = (r + 1) * cols + c;
                    int i01 = i00 + 1;
                    int i11 = i10 + 1;
                    ti = AddQuad(tris, ti, i00, i10, i11, i01);
                    int o00 = rings * cols + i00;
                    int o10 = rings * cols + i10;
                    int o01 = rings * cols + i01;
                    int o11 = rings * cols + i11;
                    ti = AddQuad(tris, ti, o00, o01, o11, o10);
                }
            }

            return FinishMesh("FremontCanopyShell", verts, norms, uvs, tris);
        }

        private static Mesh BuildLedBayMesh(Vector3[] samples, float width, float peakY, float edgeY)
        {
            int rings = samples.Length;
            int cols = ArcSegments + 1;
            var verts = new Vector3[rings * cols];
            var norms = new Vector3[verts.Length];
            var uvs = new Vector2[verts.Length];
            for (int r = 0; r < rings; r++)
            {
                Vector3 tangent = TangentAt(samples, r);
                Vector3 right = Vector3.Cross(Vector3.up, tangent).normalized;
                for (int c = 0; c < cols; c++)
                {
                    float t = c / (float)ArcSegments;
                    Vector3 p = VaultPoint(samples[r], right, t, width, peakY, edgeY);
                    int i = r * cols + c;
                    verts[i] = p;
                    norms[i] = Vector3.down;
                    uvs[i] = new Vector2(t, r / (float)Mathf.Max(1, rings - 1));
                }
            }

            var tris = new int[(rings - 1) * ArcSegments * 6];
            int ti = 0;
            for (int r = 0; r < rings - 1; r++)
            {
                for (int c = 0; c < ArcSegments; c++)
                {
                    int i00 = r * cols + c;
                    int i10 = (r + 1) * cols + c;
                    int i01 = i00 + 1;
                    int i11 = i10 + 1;
                    // Wind so the underside is visible from the street.
                    tris[ti++] = i00;
                    tris[ti++] = i01;
                    tris[ti++] = i11;
                    tris[ti++] = i00;
                    tris[ti++] = i11;
                    tris[ti++] = i10;
                }
            }

            return FinishMesh("FremontCanopyLed", verts, norms, uvs, tris);
        }

        private static Mesh BuildSpaceFrame(Vector3[] samples, float width, float peakY, float edgeY)
        {
            var verts = new System.Collections.Generic.List<Vector3>(4096);
            var norms = new System.Collections.Generic.List<Vector3>(4096);
            var uvs = new System.Collections.Generic.List<Vector2>(4096);
            var tris = new System.Collections.Generic.List<int>(8192);

            int ribCount = 5;
            for (int rib = 0; rib < ribCount; rib++)
            {
                float t = rib / (float)(ribCount - 1);
                Vector3 prev = Vector3.zero;
                for (int r = 0; r < samples.Length; r++)
                {
                    Vector3 tangent = TangentAt(samples, r);
                    Vector3 right = Vector3.Cross(Vector3.up, tangent).normalized;
                    Vector3 p = VaultPoint(samples[r], right, t, width, peakY + 0.22f, edgeY + 0.22f);
                    if (r > 0)
                        AddBeam(verts, norms, uvs, tris, prev, p, 0.11f);
                    prev = p;
                }
            }

            for (int r = 0; r < samples.Length; r += 1)
            {
                Vector3 tangent = TangentAt(samples, r);
                Vector3 right = Vector3.Cross(Vector3.up, tangent).normalized;
                Vector3 left = VaultPoint(samples[r], right, 0f, width, peakY + 0.22f, edgeY + 0.22f);
                Vector3 mid = VaultPoint(samples[r], right, 0.5f, width, peakY + 0.22f, edgeY + 0.22f);
                Vector3 rite = VaultPoint(samples[r], right, 1f, width, peakY + 0.22f, edgeY + 0.22f);
                AddBeam(verts, norms, uvs, tris, left, mid, 0.09f);
                AddBeam(verts, norms, uvs, tris, mid, rite, 0.09f);

                if (r + 1 < samples.Length)
                {
                    Vector3 nextT = TangentAt(samples, r + 1);
                    Vector3 nextR = Vector3.Cross(Vector3.up, nextT).normalized;
                    Vector3 nLeft = VaultPoint(samples[r + 1], nextR, 0f, width, peakY + 0.22f, edgeY + 0.22f);
                    Vector3 nRight = VaultPoint(samples[r + 1], nextR, 1f, width, peakY + 0.22f, edgeY + 0.22f);
                    Vector3 nMid = VaultPoint(samples[r + 1], nextR, 0.5f, width, peakY + 0.22f, edgeY + 0.22f);
                    AddBeam(verts, norms, uvs, tris, left, nMid, 0.07f);
                    AddBeam(verts, norms, uvs, tris, rite, nMid, 0.07f);
                    AddBeam(verts, norms, uvs, tris, mid, nLeft, 0.07f);
                    AddBeam(verts, norms, uvs, tris, mid, nRight, 0.07f);
                }
            }

            return FinishMesh("FremontCanopyFrame", verts.ToArray(), norms.ToArray(), uvs.ToArray(), tris.ToArray());
        }

        private static Mesh BuildPortalMesh(Vector3 end, Vector3 tangent, Vector3 right)
        {
            var verts = new System.Collections.Generic.List<Vector3>(256);
            var norms = new System.Collections.Generic.List<Vector3>(256);
            var uvs = new System.Collections.Generic.List<Vector2>(256);
            var tris = new System.Collections.Generic.List<int>(512);
            Vector3 prev = Vector3.zero;
            for (int c = 0; c <= ArcSegments; c++)
            {
                float t = c / (float)ArcSegments;
                Vector3 p = VaultPoint(end, right, t, WidthMeters, PeakHeightMeters + 0.15f, EdgeHeightMeters + 0.15f);
                p += tangent * 0.15f;
                if (c > 0)
                    AddBeam(verts, norms, uvs, tris, prev, p, 0.16f);
                prev = p;
            }

            Vector3 leftBase = end - right * (WidthMeters * 0.5f);
            Vector3 rightBase = end + right * (WidthMeters * 0.5f);
            leftBase.y = 0.05f;
            rightBase.y = 0.05f;
            Vector3 leftTop = VaultPoint(end, right, 0f, WidthMeters, PeakHeightMeters, EdgeHeightMeters);
            Vector3 rightTop = VaultPoint(end, right, 1f, WidthMeters, PeakHeightMeters, EdgeHeightMeters);
            AddBeam(verts, norms, uvs, tris, leftBase, leftTop, 0.22f);
            AddBeam(verts, norms, uvs, tris, rightBase, rightTop, 0.22f);
            return FinishMesh("FremontCanopyPortal", verts.ToArray(), norms.ToArray(), uvs.ToArray(), tris.ToArray());
        }

        private static Vector3 VaultPoint(Vector3 origin, Vector3 right, float t, float width, float peakY, float edgeY)
        {
            float across = (t - 0.5f) * width;
            float arch = Mathf.Sin(t * Mathf.PI);
            return new Vector3(origin.x, 0f, origin.z) + right * across + Vector3.up * Mathf.Lerp(edgeY, peakY, arch);
        }

        private static void AddBeam(
            System.Collections.Generic.List<Vector3> verts,
            System.Collections.Generic.List<Vector3> norms,
            System.Collections.Generic.List<Vector2> uvs,
            System.Collections.Generic.List<int> tris,
            Vector3 a,
            Vector3 b,
            float radius)
        {
            Vector3 dir = b - a;
            float len = dir.magnitude;
            if (len < 0.05f)
                return;
            dir /= len;
            Vector3 n1 = Vector3.Cross(dir, Mathf.Abs(dir.y) > 0.9f ? Vector3.right : Vector3.up).normalized;
            Vector3 n2 = Vector3.Cross(dir, n1).normalized;
            int start = verts.Count;
            Vector3[] offsets = { n1 * radius, n2 * radius, -n1 * radius, -n2 * radius };
            for (int i = 0; i < 4; i++)
            {
                verts.Add(a + offsets[i]);
                verts.Add(b + offsets[i]);
                norms.Add(offsets[i].normalized);
                norms.Add(offsets[i].normalized);
                uvs.Add(new Vector2(0f, i * 0.25f));
                uvs.Add(new Vector2(1f, i * 0.25f));
            }

            for (int i = 0; i < 4; i++)
            {
                int i0 = start + i * 2;
                int i1 = start + ((i + 1) % 4) * 2;
                tris.Add(i0);
                tris.Add(i1);
                tris.Add(i1 + 1);
                tris.Add(i0);
                tris.Add(i1 + 1);
                tris.Add(i0 + 1);
            }
        }

        private static int AddQuad(int[] tris, int ti, int i00, int i10, int i11, int i01)
        {
            tris[ti++] = i00;
            tris[ti++] = i10;
            tris[ti++] = i11;
            tris[ti++] = i00;
            tris[ti++] = i11;
            tris[ti++] = i01;
            return ti;
        }

        private static Mesh FinishMesh(string name, Vector3[] verts, Vector3[] norms, Vector2[] uvs, int[] tris)
        {
            var mesh = new Mesh { name = name };
            if (verts.Length > 65000)
                mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.vertices = verts;
            mesh.normals = norms;
            mesh.uv = uvs;
            mesh.triangles = tris;
            mesh.RecalculateBounds();
            mesh.RecalculateNormals();
            return mesh;
        }

        private static Vector2[] TrimToLength(Vector2[] line, float targetLength)
        {
            float length = 0f;
            for (int i = 1; i < line.Length; i++)
                length += Vector2.Distance(line[i - 1], line[i]);
            if (length <= targetLength + 0.05f)
                return line;

            float trim = (length - targetLength) * 0.5f;
            Vector3 start = PointAlong(line, trim);
            Vector3 end = PointAlong(line, length - trim);
            var trimmed = new System.Collections.Generic.List<Vector2>(line.Length + 2)
            {
                new Vector2(start.x, start.z)
            };
            float walked = 0f;
            for (int i = 1; i < line.Length; i++)
            {
                walked += Vector2.Distance(line[i - 1], line[i]);
                if (walked > trim && walked < length - trim)
                    trimmed.Add(line[i]);
            }

            trimmed.Add(new Vector2(end.x, end.z));
            return trimmed.ToArray();
        }

        private static Vector3[] Resample(Vector2[] line, float step)
        {
            float length = 0f;
            for (int i = 1; i < line.Length; i++)
                length += Vector2.Distance(line[i - 1], line[i]);

            int count = Mathf.Max(2, Mathf.CeilToInt(length / step) + 1);
            var samples = new Vector3[count];
            for (int i = 0; i < count; i++)
            {
                float d = length * (i / (float)(count - 1));
                samples[i] = PointAlong(line, d);
            }

            return samples;
        }

        private static Vector3 PointAlong(Vector2[] line, float distance)
        {
            float remaining = distance;
            for (int i = 1; i < line.Length; i++)
            {
                float seg = Vector2.Distance(line[i - 1], line[i]);
                if (remaining <= seg || i == line.Length - 1)
                {
                    float t = seg < 1e-4f ? 0f : Mathf.Clamp01(remaining / seg);
                    Vector2 p = Vector2.Lerp(line[i - 1], line[i], t);
                    return new Vector3(p.x, 0f, p.y);
                }

                remaining -= seg;
            }

            Vector2 last = line[line.Length - 1];
            return new Vector3(last.x, 0f, last.y);
        }

        private static void SampleAt(Vector3[] samples, float t, out Vector3 point, out Vector3 tangent)
        {
            float f = Mathf.Clamp01(t) * (samples.Length - 1);
            int i = Mathf.Min(samples.Length - 2, Mathf.FloorToInt(f));
            float u = f - i;
            point = Vector3.Lerp(samples[i], samples[i + 1], u);
            tangent = (samples[i + 1] - samples[i]).normalized;
        }

        private static Vector3 TangentAt(Vector3[] samples, int index)
        {
            if (index <= 0)
                return (samples[1] - samples[0]).normalized;
            if (index >= samples.Length - 1)
                return (samples[index] - samples[index - 1]).normalized;
            return (samples[index + 1] - samples[index - 1]).normalized;
        }

        private static Color SampleShow(int bay, float time, int pattern)
        {
            float u = bay / (float)Mathf.Max(1, LedBayCount - 1);
            switch (pattern)
            {
                case 0:
                {
                    float wave = 0.5f + 0.5f * Mathf.Sin((u * 6.2f - time * 1.7f) * Mathf.PI * 2f);
                    return Color.HSVToRGB(Mathf.Repeat(0.78f + u * 0.35f + time * 0.04f, 1f), 0.72f, 0.55f + 0.45f * wave);
                }
                case 1:
                {
                    float chase = Mathf.Repeat(u - time * 0.22f, 1f);
                    float band = Mathf.SmoothStep(0.0f, 1.0f, 1f - Mathf.Abs(chase - 0.5f) * 4.5f);
                    Color baseCol = Color.HSVToRGB(Mathf.Repeat(time * 0.07f, 1f), 0.65f, 0.35f);
                    Color hot = Color.HSVToRGB(Mathf.Repeat(0.12f + time * 0.05f, 1f), 0.35f, 1f);
                    return Color.Lerp(baseCol, hot, band);
                }
                case 2:
                {
                    float pulse = 0.45f + 0.55f * Mathf.Sin(time * 3.4f + bay * 0.55f);
                    float hue = Mathf.Repeat(0.55f + 0.18f * Mathf.Sin(time * 0.6f + u * 4f), 1f);
                    return Color.HSVToRGB(hue, 0.8f, pulse);
                }
                default:
                {
                    float spark = Mathf.PerlinNoise(bay * 0.37f, time * 1.8f);
                    float hue = Mathf.Repeat(0.0f + spark * 0.85f + time * 0.03f, 1f);
                    return Color.HSVToRGB(hue, 0.7f, 0.4f + 0.6f * spark);
                }
            }
        }

        private static float NightFactor()
        {
            Gabagool.World.TimeOfDayManager clock = Gabagool.World.TimeOfDayManager.Instance;
            if (clock != null)
                return clock.NightFactor;

            // City_Bootstrap preview has no clock; keep the canopy readable after dusk lighting.
            return 0.85f;
        }

        private Material MakeLit(string name, Color baseColor, Color emission, float smoothness, float metallic)
        {
            Shader shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null)
                shader = Shader.Find("Standard");
            var mat = new Material(shader) { name = name, enableInstancing = true };
            _ownedMaterials.Add(mat);
            if (mat.HasProperty(BaseColorId))
                mat.SetColor(BaseColorId, baseColor);
            if (mat.HasProperty("_Color"))
                mat.SetColor("_Color", baseColor);
            if (mat.HasProperty("_Smoothness"))
                mat.SetFloat("_Smoothness", smoothness);
            if (mat.HasProperty("_Metallic"))
                mat.SetFloat("_Metallic", metallic);
            if (emission.maxColorComponent > 0.001f)
            {
                mat.EnableKeyword("_EMISSION");
                mat.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                if (mat.HasProperty(EmissionColorId))
                    mat.SetColor(EmissionColorId, emission);
            }

            return mat;
        }
    }
}
