using System.Reflection;
using UnityEngine;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Optional lookup into character voice blips. Compiles if the audio PR
    /// has not landed; uses reflection so this folder stays independent.
    /// </summary>
    public static class StoryCastAudioBridge
    {
        public static void TrySpeak(GameObject speaker, string line)
        {
            if (speaker == null || string.IsNullOrEmpty(line))
                return;

            try
            {
                System.Type voice = FindType("Gabagool.Audio.CharacterVoice");
                if (voice == null)
                    return;

                MethodInfo speak = voice.GetMethod("Speak", new[] { typeof(GameObject), typeof(string) });
                speak?.Invoke(null, new object[] { speaker, line });
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool StoryCast] Voice lookup skipped: " + ex.Message);
            }
        }

        private static System.Type FindType(string fullName)
        {
            System.Reflection.Assembly[] assemblies = System.AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < assemblies.Length; i++)
            {
                System.Type type = assemblies[i].GetType(fullName);
                if (type != null)
                    return type;
            }

            return null;
        }
    }
}
