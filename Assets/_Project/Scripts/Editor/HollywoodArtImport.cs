using UnityEditor;
using UnityEngine;

namespace Gabagool.Editor
{
    public class HollywoodArtImport : AssetPostprocessor
    {
        private void OnPreprocessTexture()
        {
            bool ui = assetPath.StartsWith("Assets/_Project/Art/UI/");
            bool sign = assetPath.StartsWith("Assets/_Project/Art/Signs/");
            if (!ui && !sign) return;

            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Default;
            importer.sRGBTexture = true;
            importer.alphaIsTransparency = true;
            importer.mipmapEnabled = sign;
            importer.streamingMipmaps = false;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.maxTextureSize = 2048;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.filterMode = FilterMode.Bilinear;
            importer.anisoLevel = sign ? 4 : 1;
        }
    }
}
