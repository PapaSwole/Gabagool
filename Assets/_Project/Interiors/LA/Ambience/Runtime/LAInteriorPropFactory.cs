using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Builds animated interior props from CC0 PBR materials and bevelled
    /// procedural geometry. Colliders stay off so doors and walk paths remain clear.
    /// </summary>
    public static class LAInteriorPropFactory
    {
        private static Material _metal;
        private static Material _plaster;
        private static Material _concrete;
        private static Material _neon;

        public static GameObject BuildCeilingFan(Transform parent)
        {
            EnsureMaterials();
            var root = new GameObject("CeilingFan");
            root.transform.SetParent(parent, false);

            GameObject canopy = Prim(root.transform, "Canopy", PrimitiveType.Cylinder, new Vector3(0f, 0.22f, 0f), new Vector3(0.22f, 0.035f, 0.22f), _plaster, true);
            GameObject rod = Prim(root.transform, "Rod", PrimitiveType.Cylinder, new Vector3(0f, 0.12f, 0f), new Vector3(0.035f, 0.10f, 0.035f), _metal, true);
            GameObject hub = Prim(root.transform, "Hub", PrimitiveType.Cylinder, Vector3.zero, new Vector3(0.18f, 0.045f, 0.18f), _metal, true);
            GameObject hubCap = Prim(root.transform, "HubCap", PrimitiveType.Sphere, new Vector3(0f, -0.04f, 0f), new Vector3(0.10f, 0.06f, 0.10f), _metal, false);

            var blades = new GameObject("Blades");
            blades.transform.SetParent(root.transform, false);
            var bladeRenderers = new Renderer[4];
            for (int i = 0; i < 4; i++)
            {
                GameObject blade = Prim(blades.transform, "Blade" + i, PrimitiveType.Cube,
                    Quaternion.Euler(0f, i * 90f, 0f) * new Vector3(0.46f, -0.01f, 0f),
                    new Vector3(0.78f, 0.018f, 0.14f), _metal, false);
                blade.transform.localRotation = Quaternion.Euler(0f, i * 90f, 9f);
                GameObject tip = Prim(blade.transform, "Tip", PrimitiveType.Cube, new Vector3(0.48f, 0f, 0f), new Vector3(0.08f, 1.1f, 1.05f), _metal, false);
                bladeRenderers[i] = blade.GetComponent<Renderer>();
            }

            var lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[]
            {
                new LOD(0.22f, root.GetComponentsInChildren<Renderer>()),
                new LOD(0.08f, bladeRenderers),
                new LOD(0.02f, new[] { hub.GetComponent<Renderer>(), canopy.GetComponent<Renderer>() })
            });
            lod.RecalculateBounds();

            var anim = root.AddComponent<LAInteriorPropAnimator>();
            anim.kind = LAInteriorPropKind.CeilingFan;
            anim.spinTarget = blades.transform;
            MarkStatic(canopy);
            MarkStatic(rod);
            MarkStatic(hub);
            return root;
        }

        public static GameObject BuildNeon(Transform parent, Color color)
        {
            EnsureMaterials();
            var root = new GameObject("NeonFlicker");
            root.transform.SetParent(parent, false);
            GameObject housing = Prim(root.transform, "Housing", PrimitiveType.Cube, new Vector3(0f, 0f, 0.05f), new Vector3(1.78f, 0.18f, 0.08f), _metal, true);
            GameObject lip = Prim(root.transform, "Lip", PrimitiveType.Cube, new Vector3(0f, 0.10f, 0.01f), new Vector3(1.82f, 0.03f, 0.10f), _metal, true);
            GameObject tube = Prim(root.transform, "Tube", PrimitiveType.Cylinder, Vector3.zero, new Vector3(0.07f, 0.78f, 0.07f), _neon, false);
            tube.transform.localRotation = Quaternion.Euler(0f, 0f, 90f);
            GameObject bracketL = Prim(root.transform, "BracketL", PrimitiveType.Cube, new Vector3(-0.82f, 0f, 0.08f), new Vector3(0.06f, 0.16f, 0.06f), _metal, true);
            GameObject bracketR = Prim(root.transform, "BracketR", PrimitiveType.Cube, new Vector3(0.82f, 0f, 0.08f), new Vector3(0.06f, 0.16f, 0.06f), _metal, true);

            var anim = root.AddComponent<LAInteriorPropAnimator>();
            anim.kind = LAInteriorPropKind.NeonFlicker;
            anim.neonColor = color;
            anim.neonTargets = new[] { tube.GetComponent<Renderer>() };

            var lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[]
            {
                new LOD(0.16f, root.GetComponentsInChildren<Renderer>()),
                new LOD(0.05f, new[] { tube.GetComponent<Renderer>(), housing.GetComponent<Renderer>() }),
                new LOD(0.015f, new[] { tube.GetComponent<Renderer>() })
            });
            lod.RecalculateBounds();
            MarkStatic(housing);
            MarkStatic(lip);
            MarkStatic(bracketL);
            MarkStatic(bracketR);
            return root;
        }

        public static GameObject BuildRegister(Transform parent)
        {
            EnsureMaterials();
            var root = new GameObject("Register");
            root.transform.SetParent(parent, false);
            GameObject body = Prim(root.transform, "Body", PrimitiveType.Cube, Vector3.zero, new Vector3(0.46f, 0.20f, 0.36f), _concrete, true);
            GameObject bevel = Prim(root.transform, "Bevel", PrimitiveType.Cube, new Vector3(0f, 0.11f, 0f), new Vector3(0.48f, 0.03f, 0.38f), _metal, true);
            GameObject screen = Prim(root.transform, "Screen", PrimitiveType.Cube, new Vector3(0f, 0.20f, 0.06f), new Vector3(0.28f, 0.16f, 0.03f), _metal, false);
            GameObject keys = Prim(root.transform, "Keys", PrimitiveType.Cube, new Vector3(0f, 0.13f, -0.08f), new Vector3(0.34f, 0.025f, 0.16f), _metal, false);
            GameObject drawer = Prim(root.transform, "Drawer", PrimitiveType.Cube, new Vector3(0f, -0.08f, -0.17f), new Vector3(0.40f, 0.08f, 0.18f), _metal, false);
            GameObject lip = Prim(drawer.transform, "Lip", PrimitiveType.Cube, new Vector3(0f, 0f, -0.52f), new Vector3(1.02f, 0.35f, 0.12f), _metal, false);

            var anim = root.AddComponent<LAInteriorPropAnimator>();
            anim.kind = LAInteriorPropKind.Register;
            anim.drawer = drawer.transform;

            var lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[]
            {
                new LOD(0.14f, root.GetComponentsInChildren<Renderer>()),
                new LOD(0.05f, new[] { body.GetComponent<Renderer>(), drawer.GetComponent<Renderer>() }),
                new LOD(0.015f, new[] { body.GetComponent<Renderer>() })
            });
            lod.RecalculateBounds();
            MarkStatic(body);
            MarkStatic(bevel);
            MarkStatic(keys);
            return root;
        }

        private static GameObject Prim(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 scale, Material material, bool keepStatic)
        {
            GameObject go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            go.transform.localScale = scale;
            Collider collider = go.GetComponent<Collider>();
            if (collider != null)
            {
                if (Application.isPlaying)
                    Object.Destroy(collider);
                else
                    Object.DestroyImmediate(collider);
            }

            var renderer = go.GetComponent<MeshRenderer>();
            if (renderer != null)
            {
                if (material != null)
                    renderer.sharedMaterial = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            }

            if (keepStatic)
                go.isStatic = true;
            return go;
        }

        private static void MarkStatic(GameObject go)
        {
            if (go != null)
                go.isStatic = true;
        }

        private static void EnsureMaterials()
        {
            if (_metal != null)
                return;
            _metal = LoadMat("M_LA_Amb_BrushedMetal", "M_Pbr_Aluminum_Brushed", new Color(0.55f, 0.56f, 0.58f));
            _plaster = LoadMat("M_LA_Amb_Plaster", "M_Pbr_Stucco_Cream", new Color(0.82f, 0.78f, 0.70f));
            _concrete = LoadMat("M_LA_Amb_Concrete", "M_Pbr_Concrete_Board", new Color(0.42f, 0.41f, 0.39f));
            _neon = LoadMat("M_Lounge_Neon", "M_Lounge_Neon", new Color(1f, 0.25f, 0.55f));
            EnableInstancing(_metal);
            EnableInstancing(_plaster);
            EnableInstancing(_concrete);
            EnableInstancing(_neon);
        }

        private static Material LoadMat(string preferred, string fallbackName, Color fallback)
        {
            Material mat = Resources.Load<Material>("LAInteriorAmbience/" + preferred);
            if (mat != null)
                return mat;

#if UNITY_EDITOR
            string[] names = { preferred, fallbackName };
            for (int n = 0; n < names.Length; n++)
            {
                string[] guids = UnityEditor.AssetDatabase.FindAssets(names[n] + " t:Material");
                for (int i = 0; i < (guids != null ? guids.Length : 0); i++)
                {
                    string path = UnityEditor.AssetDatabase.GUIDToAssetPath(guids[i]);
                    mat = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>(path);
                    if (mat != null)
                        return mat;
                }
            }
#endif
            var created = new Material(Shader.Find("Gabagool/Weathered PBR") ?? Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));
            created.name = preferred + "_Runtime";
            created.color = fallback;
            created.hideFlags = HideFlags.HideAndDontSave;
            created.enableInstancing = true;
            return created;
        }

        private static void EnableInstancing(Material material)
        {
            if (material != null)
                material.enableInstancing = true;
        }
    }
}
