using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.City
{
    /// <summary>
    /// Applies the facade module system to one building. Archetype bots can call
    /// Apply with a custom FacadeArchetypeParams instance. Collision, doorways,
    /// interiors, neon, canopy, cars, and props stay on the original objects.
    /// </summary>
    public static class FacadeModuleSystem
    {
        public const string FacadeRootName = "FacadeGeometry";
        public const string RoofAnchorName = "RoofAnchor";

        static Material[] _sharedMats;

        public static bool AlreadyApplied(Transform building)
        {
            if (building == null)
                return false;
            if (building.Find(FacadeRootName) != null)
                return true;
            Transform parent = building.parent;
            return parent != null && parent.Find(building.name + "_" + FacadeRootName) != null;
        }

        public static Transform Apply(Transform building, FacadeArchetypeParams parameters = null)
        {
            if (building == null || AlreadyApplied(building) || OwnedByAnotherFacadePass(building))
                return null;

            if (!TryMeasure(building, out FacadeBuildingSpec spec, out bool solidCube, out Material sourceWall))
                return null;

            Material realisticWall = Gabagool.Art.RealisticFacadeApplier.CaptureWallMaterial(building);
            if (realisticWall != null)
                sourceWall = realisticWall;

            if (parameters == null)
                parameters = FacadeArchetypeParams.For(spec.archetype);
            spec.archetype = parameters.archetype;

            Transform holder = CreateHolder(building, spec, solidCube);
            Material[] mats = ResolveMaterials(sourceWall);
            var lodRenderers = new Renderer[3];
            Mesh interiorMesh = FacadeMeshBuilder.BuildInterior(spec);
            var meshes = interiorMesh != null ? new Mesh[4] : new Mesh[3];
            for (int lod = 0; lod < 3; lod++)
            {
                meshes[lod] = FacadeMeshBuilder.Build(spec, parameters, lod);
                lodRenderers[lod] = CreateLodNode(holder, meshes[lod], mats, lod);
            }
            Renderer interiorRenderer = null;
            if (interiorMesh != null)
            {
                meshes[3] = interiorMesh;
                interiorRenderer = CreateInteriorNode(holder, interiorMesh, mats[FacadeMeshBuilder.SlotInterior]);
            }
            var owner = holder.gameObject.AddComponent<FacadeMeshOwner>();
            owner.meshes = meshes;

            var lodGroup = holder.gameObject.AddComponent<LODGroup>();
            float size = Mathf.Max(spec.width, spec.depth, spec.height);
            Renderer[] lod0 = interiorRenderer != null
                ? new[] { lodRenderers[0], interiorRenderer }
                : new[] { lodRenderers[0] };
            lodGroup.SetLODs(new[]
            {
                new LOD(ScreenRelative(size, 0.28f), lod0),
                new LOD(ScreenRelative(size, 0.10f), new[] { lodRenderers[1] }),
                new LOD(ScreenRelative(size, 0.02f), new[] { lodRenderers[2] })
            });
            lodGroup.RecalculateBounds();

            var anchorGo = new GameObject(RoofAnchorName);
            anchorGo.transform.SetParent(holder, false);
            anchorGo.transform.localPosition = new Vector3(0f, spec.height, 0f);
            var anchor = anchorGo.AddComponent<RoofAnchor>();
            anchor.width = spec.width;
            anchor.depth = spec.depth;
            anchor.height = spec.height;
            anchor.archetype = spec.archetype;
            anchor.enterable = spec.enterable;
            anchor.buildingId = spec.id;

            HideBoxVisuals(building, solidCube);
            HookRooftopProps(building, anchorGo.transform, spec);
            return holder;
        }

        static bool OwnedByAnotherFacadePass(Transform building)
        {
            if (building.Find("FabioBot15Downtown") != null)
                return true;
            if (building.Find("FabioBot16_CommercialStrip") != null)
                return true;
            if (building.Find("RickyBot1Facade") != null || building.Find("Ricky-bot-1") != null)
                return true;
            Transform parent = building.parent;
            if (parent != null && parent.Find(building.name + "_RickyBot1Facade") != null)
                return true;
            return false;
        }

        static void HookRooftopProps(Transform building, Transform anchor, FacadeBuildingSpec spec)
        {
            if (anchor == null)
                return;
            Transform buildings = building.parent;
            if (buildings != null && buildings.Find("RooftopHolder_" + building.name) != null)
                return;
            if (building.Find("RooftopProps") != null || anchor.Find("RooftopProps") != null)
                return;

            var footprint = new Gabagool.City.RooftopProps.RoofFootprint
            {
                Width = spec.width,
                Depth = spec.depth,
                Height = spec.height,
                Archetype = spec.archetype,
                Seed = StableHash(building.name),
                Enterable = spec.enterable,
                ReserveFacadeClutter = false
            };
            Gabagool.City.RooftopProps.RooftopPropPlacer.PlaceOnRoof(anchor, footprint);
        }

        static uint StableHash(string s)
        {
            unchecked
            {
                uint h = 2166136261u;
                if (s != null)
                {
                    for (int i = 0; i < s.Length; i++)
                    {
                        h ^= s[i];
                        h *= 16777619u;
                    }
                }
                return h;
            }
        }

        static float ScreenRelative(float size, float fallback)
        {
            return Mathf.Clamp(fallback * Mathf.Clamp(size / 12f, 0.65f, 2.4f), 0.015f, 0.6f);
        }

        static Transform CreateHolder(Transform building, FacadeBuildingSpec spec, bool solidCube)
        {
            var go = new GameObject(solidCube ? building.name + "_" + FacadeRootName : FacadeRootName);
            Transform holder = go.transform;
            if (solidCube)
            {
                holder.SetParent(building.parent, false);
                Vector3 ground = building.position - building.up * (spec.height * 0.5f);
                holder.SetPositionAndRotation(ground, building.rotation);
                holder.localScale = Vector3.one;
            }
            else
            {
                holder.SetParent(building, false);
                holder.localPosition = Vector3.zero;
                holder.localRotation = Quaternion.identity;
                holder.localScale = Vector3.one;
            }
            go.isStatic = true;
            return holder;
        }

        static Renderer CreateLodNode(Transform holder, Mesh mesh, Material[] mats, int lod)
        {
            var go = new GameObject("LOD" + lod);
            go.transform.SetParent(holder, false);
            go.isStatic = true;
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = mats;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            renderer.receiveShadows = true;
            renderer.lightProbeUsage = LightProbeUsage.BlendProbes;
            return renderer;
        }

        static Renderer CreateInteriorNode(Transform holder, Mesh mesh, Material interior)
        {
            var go = new GameObject("InteriorLining");
            go.transform.SetParent(holder, false);
            go.isStatic = true;
            var filter = go.AddComponent<MeshFilter>();
            filter.sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = interior;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = true;
            return renderer;
        }

        static bool TryMeasure(Transform building, out FacadeBuildingSpec spec, out bool solidCube, out Material sourceWall)
        {
            spec = new FacadeBuildingSpec
            {
                id = building.name,
                doorWidth = FacadeMeshBuilder.DoorWidth,
                doorHeight = FacadeMeshBuilder.DoorHeight
            };
            solidCube = false;
            sourceWall = null;

            Transform visual = building.Find("Visual");
            Transform doorway = building.Find("Doorway");
            spec.enterable = doorway != null || visual != null && HasChildPrefix(visual, "Wall_");

            if (spec.enterable && visual != null)
            {
                Transform roof = visual.Find("Roof");
                Transform upper = visual.Find("UpperFacade");
                if (roof != null)
                {
                    spec.width = Mathf.Abs(roof.localScale.x);
                    spec.depth = Mathf.Abs(roof.localScale.z);
                    spec.height = roof.localPosition.y + Mathf.Abs(roof.localScale.y) * 0.5f;
                    var roofRenderer = roof.GetComponent<MeshRenderer>();
                    if (roofRenderer != null)
                        sourceWall = roofRenderer.sharedMaterial;
                }
                if (upper != null)
                    spec.height = Mathf.Max(spec.height, upper.localPosition.y + Mathf.Abs(upper.localScale.y) * 0.5f);
                if (spec.width < 1f || spec.depth < 1f)
                    EncapsulateLocalSize(visual, ref spec);
                var wall = visual.Find("Wall_Back");
                if (wall != null)
                {
                    var wr = wall.GetComponent<MeshRenderer>();
                    if (wr != null && wr.sharedMaterial != null)
                        sourceWall = wr.sharedMaterial;
                }
            }
            else
            {
                var filter = building.GetComponent<MeshFilter>();
                var renderer = building.GetComponent<MeshRenderer>();
                if (filter == null || renderer == null)
                    return false;
                solidCube = true;
                spec.enterable = false;
                Vector3 scale = building.lossyScale;
                spec.width = Mathf.Abs(scale.x);
                spec.height = Mathf.Max(3.2f, Mathf.Abs(scale.y));
                spec.depth = Mathf.Abs(scale.z);
                sourceWall = renderer.sharedMaterial;
            }

            if (spec.width < 2f || spec.depth < 2f || spec.height < 2.5f)
                return false;

            spec.stories = Mathf.Max(1, Mathf.RoundToInt(spec.height / 3.4f));
            spec.archetype = FacadeArchetypeParams.Infer(spec.enterable, spec.height, visual != null && visual.Find("UpperFacade") != null);
            return true;
        }

        static void EncapsulateLocalSize(Transform visual, ref FacadeBuildingSpec spec)
        {
            var renderers = visual.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0)
                return;
            Bounds b = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++)
                b.Encapsulate(renderers[i].bounds);
            spec.width = Mathf.Max(spec.width, b.size.x);
            spec.depth = Mathf.Max(spec.depth, b.size.z);
            spec.height = Mathf.Max(spec.height, b.size.y);
        }

        static bool HasChildPrefix(Transform root, string prefix)
        {
            for (int i = 0; i < root.childCount; i++)
            {
                if (root.GetChild(i).name.StartsWith(prefix))
                    return true;
            }
            return false;
        }

        static void HideBoxVisuals(Transform building, bool solidCube)
        {
            if (solidCube)
            {
                var renderer = building.GetComponent<MeshRenderer>();
                if (renderer != null)
                    renderer.enabled = false;
                return;
            }

            var renderers = building.GetComponentsInChildren<MeshRenderer>(true);
            for (int i = 0; i < renderers.Length; i++)
            {
                string n = renderers[i].name;
                if (n.StartsWith("Wall_") || n == "UpperFacade" || n == "Roof" || n == "Body")
                    renderers[i].enabled = false;
            }
        }

        static Material[] ResolveMaterials(Material sourceWall)
        {
            EnsureSharedMaterials();
            if (sourceWall == null)
                return _sharedMats;
            var mats = new Material[FacadeMeshBuilder.SlotCount];
            for (int i = 0; i < mats.Length; i++)
                mats[i] = _sharedMats[i];
            mats[FacadeMeshBuilder.SlotWall] = sourceWall;
            return mats;
        }

        static void EnsureSharedMaterials()
        {
            if (_sharedMats != null)
                return;
            _sharedMats = new Material[FacadeMeshBuilder.SlotCount];
            var lib = Resources.Load<Gabagool.Art.FabioPbrWeathered.FabioPbrWeatheredLibrary>("FabioPbrWeatheredLibrary");
            _sharedMats[FacadeMeshBuilder.SlotWall] = FirstMaterial(lib != null ? lib.stuccoTints : null, lib != null ? lib.boardConcrete : null)
                ?? MakeLit("M_City_Stucco", new Color(0.72f, 0.68f, 0.6f), 0.04f, 0.28f);
            _sharedMats[FacadeMeshBuilder.SlotTrim] = (lib != null ? lib.terracotta : null)
                ?? MakeLit("M_City_Trim", new Color(0.62f, 0.6f, 0.56f), 0.02f, 0.22f);
            _sharedMats[FacadeMeshBuilder.SlotGlass] = (lib != null ? lib.curtainGlass : null)
                ?? MakeLit("M_City_Glass", new Color(0.18f, 0.28f, 0.34f, 1f), 0.05f, 0.82f);
            _sharedMats[FacadeMeshBuilder.SlotMetal] = (lib != null ? lib.brushedAluminum : null)
                ?? MakeLit("M_City_Metal", new Color(0.45f, 0.47f, 0.48f), 0.7f, 0.55f);
            _sharedMats[FacadeMeshBuilder.SlotRoof] = (lib != null ? lib.weatheredRoof : null)
                ?? MakeLit("M_City_Roof", new Color(0.22f, 0.21f, 0.2f), 0.02f, 0.18f);
            _sharedMats[FacadeMeshBuilder.SlotInterior] = MakeLit("M_City_Interior", new Color(0.55f, 0.52f, 0.48f), 0.0f, 0.2f);
            for (int i = 0; i < _sharedMats.Length; i++)
            {
                if (_sharedMats[i] != null)
                    _sharedMats[i].enableInstancing = true;
            }
        }

        static Material FirstMaterial(Material[] set, Material fallback)
        {
            if (set != null)
            {
                for (int i = 0; i < set.Length; i++)
                {
                    if (set[i] != null)
                        return set[i];
                }
            }
            return fallback;
        }

        static Material MakeLit(string name, Color color, float metallic, float smoothness)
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
            return mat;
        }
    }
}
