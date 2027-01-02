using System.Reflection;
using UnityEngine;

namespace Gabagool.Story.Cast
{
    /// <summary>
    /// Optional lookup into the phone Messages feed. Compiles and runs even if
    /// the phone runtime is missing; uses reflection so this folder never takes
    /// a hard dependency on phone internals.
    /// </summary>
    public static class StoryCastPhoneBridge
    {
        private const string PhoneRuntimeTypeName = "Gabagool.Phone.PhoneRuntime";
        private const string PhoneHudGateTypeName = "Gabagool.Phone.PhoneHudGate";

        public static bool TryPush(string title, string body)
        {
            try
            {
                MonoBehaviour runtime = FindPhoneRuntime();
                if (runtime == null)
                    return false;

                FieldInfo feedField = runtime.GetType().GetField("_feed", BindingFlags.Instance | BindingFlags.NonPublic);
                if (feedField == null)
                    return false;

                object feed = feedField.GetValue(runtime);
                if (feed == null)
                    return false;

                MethodInfo push = feed.GetType().GetMethod("Push", new[] { typeof(string), typeof(string) });
                if (push == null)
                    return false;

                push.Invoke(feed, new object[] { title ?? string.Empty, body ?? string.Empty });
                return true;
            }
            catch (System.Exception ex)
            {
                Debug.LogWarning("[Gabagool StoryCast] Phone Messages lookup skipped: " + ex.Message);
                return false;
            }
        }

        public static bool IsPhoneOpen()
        {
            try
            {
                System.Type gate = FindType(PhoneHudGateTypeName);
                if (gate == null)
                    return false;

                PropertyInfo prop = gate.GetProperty("IsPhoneOpen", BindingFlags.Public | BindingFlags.Static);
                if (prop == null)
                    return false;

                object value = prop.GetValue(null, null);
                return value is bool open && open;
            }
            catch
            {
                return false;
            }
        }

        public static bool IsNpcDialogueOpen()
        {
            try
            {
                System.Type runtimeType = FindType("Gabagool.NpcLife.NpcLifeRuntime");
                if (runtimeType == null)
                    return false;

                PropertyInfo instanceProp = runtimeType.GetProperty("Instance", BindingFlags.Public | BindingFlags.Static);
                object instance = instanceProp != null ? instanceProp.GetValue(null, null) : null;
                if (instance == null)
                    return false;

                PropertyInfo openProp = runtimeType.GetProperty("DialogueOpen", BindingFlags.Public | BindingFlags.Instance);
                object value = openProp != null ? openProp.GetValue(instance, null) : null;
                return value is bool open && open;
            }
            catch
            {
                return false;
            }
        }

        private static MonoBehaviour FindPhoneRuntime()
        {
            MonoBehaviour[] behaviours = Object.FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Exclude, FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                MonoBehaviour behaviour = behaviours[i];
                if (behaviour == null)
                    continue;
                if (behaviour.GetType().FullName == PhoneRuntimeTypeName)
                    return behaviour;
            }

            return null;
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
