using UnityEditor;

namespace Gabagool.Interiors.LA.Editor
{
    /// <summary>
    /// Retail menu aliases so the Retail folder exposes the same LA Interiors build tools.
    /// </summary>
    public static class LARetailKitMenu
    {
        [MenuItem("Tools/Gabagool/LA Interiors/Build Retail Storefront Kits")]
        public static void BuildRetailStorefrontKits()
        {
            LARestaurantRetailKitBuilder.BuildRetailMenu();
        }
    }
}
