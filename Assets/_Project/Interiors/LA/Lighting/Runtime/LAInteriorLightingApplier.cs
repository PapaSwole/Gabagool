using System;
using System.Reflection;
using UnityEngine;
using UnityEngine.Rendering;

namespace Gabagool.Interiors.LA.Lighting
{
    /// <summary>
    /// Applies a category lighting preset to an instantiated interior kit.
    /// Reads the Core ownership hook by name so this script compiles before Core lands
    /// and never duplicates Core types. No streaming, no F-key bindings.
    /// </summary>
    [DisallowMultipleComponent]
    public sealed class LAInteriorLightingApplier : MonoBehaviour
    {
        public const string CatalogResourcePath = "GabagoolLA/LAInteriorLightingCatalog";
        public const string OwnershipHookTypeName = "LAInteriorOwnershipHook";

        [SerializeField] LAInteriorLightingCatalog catalog;
        [SerializeField] string categoryOverride;
        [SerializeField] Volume volume;
        [SerializeField] ReflectionProbe reflectionProbe;
        [SerializeField] int maxRealtimeLights = 2;

        public LAInteriorLightingPreset AppliedPreset { get; private set; }

        void OnEnable()
        {
            Apply();
        }

        public void Apply()
        {
            LAInteriorLightingCatalog resolvedCatalog = catalog != null
                ? catalog
                : Resources.Load<LAInteriorLightingCatalog>(CatalogResourcePath);

            string category = ResolveCategoryName();
            LAInteriorLightingPreset preset = resolvedCatalog != null
                ? resolvedCatalog.Find(category)
                : null;

            AppliedPreset = preset;
            if (preset == null)
            {
                CapRealtimeLights(maxRealtimeLights);
                return;
            }

            if (volume == null)
                volume = GetComponentInChildren<Volume>(true);

            if (volume != null && preset.volumeProfile != null)
            {
                volume.isGlobal = false;
                volume.sharedProfile = preset.volumeProfile;
                volume.priority = 10f;
                volume.weight = 1f;
            }

            if (reflectionProbe == null)
                reflectionProbe = GetComponentInChildren<ReflectionProbe>(true);

            if (reflectionProbe != null)
            {
                reflectionProbe.intensity = preset.reflectionIntensity;
                reflectionProbe.mode = UnityEngine.Rendering.ReflectionProbeMode.Baked;
            }

            CapRealtimeLights(Mathf.Max(0, preset.maxRealtimeLights));
        }

        string ResolveCategoryName()
        {
            if (!string.IsNullOrEmpty(categoryOverride))
                return categoryOverride;

            Component hook = FindOwnershipHook(transform);
            if (hook == null)
                return "Retail";

            FieldInfo field = hook.GetType().GetField("category", BindingFlags.Instance | BindingFlags.Public);
            if (field == null)
                return "Retail";

            object value = field.GetValue(hook);
            return value != null ? value.ToString() : "Retail";
        }

        static Component FindOwnershipHook(Transform root)
        {
            Component[] components = root.GetComponentsInChildren<Component>(true);
            for (int i = 0; i < components.Length; i++)
            {
                Component component = components[i];
                if (component != null && component.GetType().Name == OwnershipHookTypeName)
                    return component;
            }

            Transform parent = root.parent;
            while (parent != null)
            {
                components = parent.GetComponents<Component>();
                for (int i = 0; i < components.Length; i++)
                {
                    Component component = components[i];
                    if (component != null && component.GetType().Name == OwnershipHookTypeName)
                        return component;
                }

                parent = parent.parent;
            }

            return null;
        }

        void CapRealtimeLights(int cap)
        {
            Light[] lights = GetComponentsInChildren<Light>(true);
            int realtimeKept = 0;
            for (int i = 0; i < lights.Length; i++)
            {
                Light light = lights[i];
                if (light == null)
                    continue;

                // Unity 6000.7 player builds expose bake state on bakingOutput.
                if (light.bakingOutput.isBaked &&
                    light.bakingOutput.lightmapBakeType == LightmapBakeType.Baked)
                    continue;
                if (light.name.IndexOf("Baked", System.StringComparison.OrdinalIgnoreCase) >= 0)
                    continue;

                if (realtimeKept < cap)
                {
                    realtimeKept++;
                    continue;
                }

                light.enabled = false;
            }
        }
    }
}
