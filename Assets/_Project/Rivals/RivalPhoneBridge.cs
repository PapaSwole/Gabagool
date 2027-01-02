using System;
using System.Reflection;
using UnityEngine;

namespace Gabagool.Rivals
{
    /// <summary>
    /// Optional phone Messages hook. Looks up Gabagool.Phone types at runtime so
    /// rivals still compile and run if the phone folder is absent.
    /// </summary>
    public static class RivalPhoneBridge
    {
        private static bool _resolved;
        private static Type _runtimeType;
        private static FieldInfo _feedField;
        private static MethodInfo _push;
        private static float _nextToast;

        public static bool TryPush(string title, string body)
        {
            Resolve();
            if (_runtimeType == null || _feedField == null || _push == null)
                return false;

            object runtime = FindRuntimeInstance();
            if (runtime == null)
                return false;

            object feed = _feedField.GetValue(runtime);
            if (feed == null)
                return false;

            try
            {
                _push.Invoke(feed, new object[] { title ?? string.Empty, body ?? string.Empty });
                return true;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[Gabagool][Rivals] Phone push failed: " + ex.Message);
                return false;
            }
        }

        public static void ToastLocal(string title, string body)
        {
            if (Time.unscaledTime < _nextToast)
                return;
            _nextToast = Time.unscaledTime + 0.4f;
            if (!TryPush(title, body))
                RivalHud.ShowBanner(title, body);
        }

        private static void Resolve()
        {
            if (_resolved)
                return;
            _resolved = true;

            _runtimeType = FindType("Gabagool.Phone.PhoneRuntime");
            Type feedType = FindType("Gabagool.Phone.PhoneFeed");
            if (_runtimeType == null || feedType == null)
                return;

            _feedField = _runtimeType.GetField("_feed", BindingFlags.Instance | BindingFlags.NonPublic);
            _push = feedType.GetMethod("Push", BindingFlags.Instance | BindingFlags.Public, null, new[] { typeof(string), typeof(string) }, null);
        }

        private static object FindRuntimeInstance()
        {
            MonoBehaviour[] behaviours = UnityEngine.Object.FindObjectsByType<MonoBehaviour>(
                FindObjectsInactive.Include,
                FindObjectsSortMode.None);
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] != null && behaviours[i].GetType() == _runtimeType)
                    return behaviours[i];
            }

            return null;
        }

        private static Type FindType(string fullName)
        {
            Type direct = Type.GetType(fullName);
            if (direct != null)
                return direct;

            Assembly[] assemblies = AppDomain.CurrentDomain.GetAssemblies();
            for (int i = 0; i < assemblies.Length; i++)
            {
                Type found = assemblies[i].GetType(fullName);
                if (found != null)
                    return found;
            }

            return null;
        }
    }
}
