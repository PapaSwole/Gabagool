#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;

namespace Gabagool.UI.Icons.Editor
{
    /// <summary>
    /// Forces UI sprite import settings for icons in this folder.
    /// No mipmaps, alpha transparency, high-quality compression.
    /// </summary>
    public sealed class UiIconImportPostprocessor : AssetPostprocessor
    {
        const string Root = "Assets/_Project/UI/Icons/";

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Root) || !assetPath.EndsWith(".png"))
                return;

            var importer = (TextureImporter)assetImporter;
            importer.textureType = TextureImporterType.Sprite;
            importer.spriteImportMode = SpriteImportMode.Single;
            importer.mipmapEnabled = false;
            importer.streamingMipmaps = false;
            importer.alphaIsTransparency = true;
            importer.npotScale = TextureImporterNPOTScale.None;
            importer.wrapMode = TextureWrapMode.Clamp;
            importer.filterMode = FilterMode.Bilinear;
            importer.textureCompression = TextureImporterCompression.CompressedHQ;
            importer.compressionQuality = 100;
            importer.maxTextureSize = assetPath.Contains("_64") ? 64
                : assetPath.Contains("_128") ? 128
                : assetPath.Contains("_256") ? 256
                : 1024;

            var standalone = importer.GetPlatformTextureSettings("Standalone");
            standalone.overridden = true;
            standalone.maxTextureSize = importer.maxTextureSize;
            standalone.format = TextureImporterFormat.BC7;
            standalone.compressionQuality = 100;
            importer.SetPlatformTextureSettings(standalone);
        }
    }
}

#endif
