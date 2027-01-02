using System;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// One color-tintable material region on a wardrobe item. The dresser writes
    /// <c>_BaseColor</c> and <c>_Color</c> through a MaterialPropertyBlock so the
    /// shared URP Lit material stays instanced.
    /// </summary>
    [Serializable]
    public class WardrobeTintChannel
    {
        public string id = "Primary";
        public string materialName = "M_Wardrobe_Cloth";
        public string defaultHex = "#C8B89A";
        public int submesh;

        public Color DefaultColor
        {
            get { return WardrobeTint.ParseHex(defaultHex, new Color(0.78f, 0.72f, 0.60f)); }
        }
    }
}
