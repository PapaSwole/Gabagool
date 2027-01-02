using UnityEditor;

namespace Gabagool.Interiors.LA.Editor
{
    [InitializeOnLoad]
    internal static class LAInteriorRegistryEditorBind
    {
        static LAInteriorRegistryEditorBind()
        {
            EditorApplication.delayCall += Bind;
        }

        private static void Bind()
        {
            LAInteriorRegistry registry = AssetDatabase.LoadAssetAtPath<LAInteriorRegistry>(LAInteriorRegistry.AssetPath);
            if (registry != null)
                LAInteriorRegistry.Active = registry;
        }
    }
}
