using System;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Audio;

namespace Gabagool.Editor
{
    public static class GabagoolAudioMixerBuilder
    {
        private const string MixerPath = "Assets/_Project/Audio/Resources/GabagoolVegasMixer/GabagoolMixer.mixer";
        private const BindingFlags Flags = BindingFlags.Public | BindingFlags.NonPublic |
                                           BindingFlags.Instance | BindingFlags.Static;

        [MenuItem("Gabagool/Audio/Create Audio Mixer")]
        public static void EnsureMixer()
        {
            AudioMixer existing = AssetDatabase.LoadAssetAtPath<AudioMixer>(MixerPath);

            if (!AssetDatabase.IsValidFolder("Assets/_Project/Audio/Resources/GabagoolVegasMixer"))
                AssetDatabase.CreateFolder("Assets/_Project/Audio/Resources", "GabagoolVegasMixer");

            Assembly assembly = typeof(UnityEditor.Editor).Assembly;
            Type type = assembly.GetType("UnityEditor.Audio.AudioMixerController", true);
            object mixer = existing != null
                ? (object)existing
                : type.GetMethod("CreateMixerControllerAtPath", Flags).Invoke(null, new object[] { MixerPath });
            object master = type.GetProperty("masterGroup", Flags).GetValue(mixer, null);
            MethodInfo create = type.GetMethod("CreateNewGroup", Flags);
            MethodInfo add = type.GetMethod("AddChildToParent", Flags);
            bool changed = existing == null;
            foreach (string name in new[] { "Music", "Sfx", "Ambience", "Ui" })
            {
                bool found = false;
                if (existing != null)
                    foreach (AudioMixerGroup current in existing.FindMatchingGroups("Master/" + name))
                        if (current.name == name) found = true;
                if (found) continue;
                object group = create.Invoke(mixer, new object[] { name, false });
                add.Invoke(mixer, new[] { group, master });
                changed = true;
            }
            if (!changed) return;
            EditorUtility.SetDirty((UnityEngine.Object)mixer);
            AssetDatabase.SaveAssets();
            AssetDatabase.ImportAsset(MixerPath);
            Debug.Log("[GabagoolAudio] Created audio mixer " + MixerPath);
        }

        public static void CreateMixerAndBuild()
        {
            EnsureMixer();
            GabagoolSceneBuilder.BuildWindowsPlayerOnlyBatch();
        }
    }
}
