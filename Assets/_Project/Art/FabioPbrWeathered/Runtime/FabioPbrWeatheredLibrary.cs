using UnityEngine;

namespace Gabagool.Art.FabioPbrWeathered
{
    /// <summary>
    /// Shared weathered PBR materials for Vegas buildings and roads.
    /// Built by Tools/CityPipeline/fabio_pbr_weathered/generate_library.py.
    /// </summary>
    public class FabioPbrWeatheredLibrary : ScriptableObject
    {
        public Material[] stuccoTints;
        public Material boardConcrete;
        public Material brushedAluminum;
        public Material agedAsphalt;
        public Material terracotta;
        public Material curtainGlass;
        public Material barrelTile;
        public Material weatheredRoof;
        public Material sidewalkConcrete;
        public Material brick;
    }
}
