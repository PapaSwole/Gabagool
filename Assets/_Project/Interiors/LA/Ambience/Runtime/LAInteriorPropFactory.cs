using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Builds cheap animated props from existing interior materials and builtin
    /// meshes. Used at runtime when a kit has no authored ambience dressing.
    /// </summary>
    public static class LAInteriorPropFactory
    {
        private static Material _steel;
        private static Material _chrome;
        private static Material _neon;
        private static Material _gold;
        private static Material _slot;
        private static Material _ceiling;

        public static GameObject BuildCeilingFan(Transform parent)
        {
            EnsureMaterials();
            var root = new GameObject("CeilingFan");
            root.transform.SetParent(parent, false);

            GameObject rod = Prim(root.transform, "Rod", PrimitiveType.Cylinder, new Vector3(0f, 0.12f, 0f), new Vector3(0.04f, 0.12f, 0.04f), _steel);
            GameObject hub = Prim(root.transform, "Hub", PrimitiveType.Cylinder, Vector3.zero, new Vector3(0.16f, 0.04f, 0.16f), _chrome);

            var blades = new GameObject("Blades");
            blades.transform.SetParent(root.transform, false);
            for (int i = 0; i < 4; i++)
            {
                GameObject blade = Prim(blades.transform, "Blade" + i, PrimitiveType.Cube,
                    Quaternion.Euler(0f, i * 90f, 0f) * new Vector3(0.42f, 0f, 0f),
                    new Vector3(0.72f, 0.02f, 0.12f), _steel);
                blade.transform.localRotation = Quaternion.Euler(0f, i * 90f, 8f);
            }

            var lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[]
            {
                new LOD(0.18f, root.GetComponentsInChildren<Renderer>()),
                new LOD(0.04f, new[] { hub.GetComponent<Renderer>(), rod.GetComponent<Renderer>() })
            });
            lod.RecalculateBounds();

            var anim = root.AddComponent<LAInteriorPropAnimator>();
            anim.kind = LAInteriorPropKind.CeilingFan;
            anim.spinTarget = blades.transform;
            MarkStatic(rod);
            MarkStatic(hub);
            return root;
        }

        public static GameObject BuildNeon(Transform parent, Color color)
        {
            EnsureMaterials();
            var root = new GameObject("NeonFlicker");
            root.transform.SetParent(parent, false);
            GameObject tube = Prim(root.transform, "Tube", PrimitiveType.Cube, Vector3.zero, new Vector3(1.6f, 0.08f, 0.08f), _neon);
            GameObject back = Prim(root.transform, "Housing", PrimitiveType.Cube, new Vector3(0f, 0f, 0.04f), new Vector3(1.7f, 0.14f, 0.04f), _steel);
            var anim = root.AddComponent<LAInteriorPropAnimator>();
            anim.kind = LAInteriorPropKind.NeonFlicker;
            anim.neonColor = color;
            anim.neonTargets = new[] { tube.GetComponent<Renderer>() };
            MarkStatic(back);

            var lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[] { new LOD(0.12f, root.GetComponentsInChildren<Renderer>()) });
            lod.RecalculateBounds();
            return root;
        }

        public static GameObject BuildRegister(Transform parent)
        {
            EnsureMaterials();
            var root = new GameObject("Register");
            root.transform.SetParent(parent, false);
            GameObject body = Prim(root.transform, "Body", PrimitiveType.Cube, Vector3.zero, new Vector3(0.42f, 0.22f, 0.34f), _slot);
            GameObject keys = Prim(root.transform, "Keys", PrimitiveType.Cube, new Vector3(0f, 0.12f, -0.04f), new Vector3(0.34f, 0.04f, 0.18f), _gold);
            GameObject drawer = Prim(root.transform, "Drawer", PrimitiveType.Cube, new Vector3(0f, -0.08f, -0.16f), new Vector3(0.38f, 0.08f, 0.18f), _chrome);
            var anim = root.AddComponent<LAInteriorPropAnimator>();
            anim.kind = LAInteriorPropKind.Register;
            anim.drawer = drawer.transform;
            MarkStatic(body);
            MarkStatic(keys);

            var lod = root.AddComponent<LODGroup>();
            lod.SetLODs(new[] { new LOD(0.1f, root.GetComponentsInChildren<Renderer>()) });
            lod.RecalculateBounds();
            return root;
        }

        private static GameObject Prim(Transform parent, string name, PrimitiveType type, Vector3 localPos, Vector3 scale, Material material)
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
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            return go;
        }

        private static void MarkStatic(GameObject go)
        {
            if (go == null)
                return;
            go.isStatic = true;
        }

        private static void EnsureMaterials()
        {
            if (_steel != null)
                return;
            _steel = LoadMat("M_Steel", new Color(0.35f, 0.36f, 0.38f));
            _chrome = LoadMat("M_Chrome", new Color(0.72f, 0.74f, 0.76f));
            _neon = LoadMat("M_Lounge_Neon", new Color(1f, 0.2f, 0.55f));
            _gold = LoadMat("M_Casino_Gold", new Color(0.83f, 0.69f, 0.22f));
            _slot = LoadMat("M_Casino_SlotBody", new Color(0.12f, 0.12f, 0.14f));
            _ceiling = LoadMat("M_Ceiling", new Color(0.8f, 0.8f, 0.78f));
            EnableInstancing(_steel);
            EnableInstancing(_chrome);
            EnableInstancing(_neon);
            EnableInstancing(_gold);
            EnableInstancing(_slot);
            EnableInstancing(_ceiling);
        }

        private static Material LoadMat(string name, Color fallback)
        {
            Material mat = Resources.Load<Material>("LAInteriorAmbience/" + name);
            if (mat != null)
                return mat;

#if UNITY_EDITOR
            string[] guids = UnityEditor.AssetDatabase.FindAssets(name + " t:Material");
            for (int i = 0; i < (guids != null ? guids.Length : 0); i++)
            {
                string path = UnityEditor.AssetDatabase.GUIDToAssetPath(guids[i]);
                if (path.IndexOf("/Interiors/", System.StringComparison.OrdinalIgnoreCase) < 0)
                    continue;
                mat = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>(path);
                if (mat != null)
                    return mat;
            }
#endif
            var created = new Material(Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard"));
            created.name = name + "_Runtime";
            created.color = fallback;
            created.hideFlags = HideFlags.HideAndDontSave;
            return created;
        }

        private static void EnableInstancing(Material material)
        {
            if (material != null)
                material.enableInstancing = true;
        }
    }
}
