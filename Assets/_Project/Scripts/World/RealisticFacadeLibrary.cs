using UnityEngine;

namespace Gabagool.Art
{
    /// <summary>
    /// Material sets for the realistic Vegas building facades.
    /// Built by Gabagool > Art > Build Realistic Facade Materials.
    /// Lives in a Resources folder so the runtime applier can load it.
    /// </summary>
    public class RealisticFacadeLibrary : ScriptableObject
    {
        [Tooltip("Glass curtain-wall towers (tall buildings).")]
        public Material[] glassTowers;
        [Tooltip("Mid and high rise window-grid facades.")]
        public Material[] windowGrid;
        [Tooltip("Brick downtown facades with windows.")]
        public Material[] brickDowntown;
        [Tooltip("Vegas stucco / plaster walls with procedural windows.")]
        public Material[] stuccoVegas;
        [Tooltip("Storefront versions used on the walls of enterable businesses.")]
        public Material[] storefronts;
        [Tooltip("Flat gravel roof for separate roof pieces.")]
        public Material roof;
        [Tooltip("Painted metal, for trim and props if needed later.")]
        public Material metal;
    }
}
