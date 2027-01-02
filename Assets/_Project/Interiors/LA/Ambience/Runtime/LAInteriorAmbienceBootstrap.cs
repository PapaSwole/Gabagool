using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Finds snapped LA interior kits after load and attaches a local director.
    /// Does not stream, does not spawn NetworkObjects, and does not edit kit prefabs.
    /// </summary>
    public class LAInteriorAmbienceBootstrap : MonoBehaviour
    {
        private static LAInteriorAmbienceBootstrap _instance;
        private float _scanTimer;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Init()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            Ensure();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            Ensure();
        }

        public static void Ensure()
        {
            if (_instance != null)
                return;
            var go = new GameObject("LAInteriorAmbienceBootstrap");
            DontDestroyOnLoad(go);
            _instance = go.AddComponent<LAInteriorAmbienceBootstrap>();
        }

        private void Update()
        {
            _scanTimer -= Time.deltaTime;
            if (_scanTimer > 0f)
                return;
            _scanTimer = 0.75f;
            AttachDirectors();
        }

        public static int AttachDirectors()
        {
            int attached = 0;
            attached += AttachHooks(FindObjectsByType<LAInteriorOwnershipHook>(FindObjectsInactive.Exclude, FindObjectsSortMode.None));
            attached += AttachSockets(FindObjectsByType<LAInteriorDoorSocket>(FindObjectsInactive.Exclude, FindObjectsSortMode.None));
            attached += AttachFromComponents(FindObjectsByType<LAInteriorAmbienceTag>(FindObjectsInactive.Exclude, FindObjectsSortMode.None));
            attached += AttachFromStaff(FindObjectsByType<LAInteriorStaffPoint>(FindObjectsInactive.Exclude, FindObjectsSortMode.None));
            return attached;
        }

        private static int AttachHooks(LAInteriorOwnershipHook[] hooks)
        {
            int attached = 0;
            if (hooks == null)
                return 0;
            for (int i = 0; i < hooks.Length; i++)
            {
                if (hooks[i] != null)
                    attached += AttachOn(hooks[i].gameObject);
            }
            return attached;
        }

        private static int AttachSockets(LAInteriorDoorSocket[] sockets)
        {
            int attached = 0;
            if (sockets == null)
                return 0;
            for (int i = 0; i < sockets.Length; i++)
            {
                if (sockets[i] != null)
                    attached += AttachOn(ResolveRoot(sockets[i].gameObject));
            }
            return attached;
        }

        private static int AttachFromComponents(LAInteriorAmbienceTag[] tags)
        {
            int attached = 0;
            if (tags == null)
                return 0;
            for (int i = 0; i < tags.Length; i++)
            {
                if (tags[i] != null)
                    attached += AttachOn(ResolveRoot(tags[i].gameObject));
            }
            return attached;
        }

        private static int AttachFromStaff(LAInteriorStaffPoint[] points)
        {
            int attached = 0;
            if (points == null)
                return 0;
            for (int i = 0; i < points.Length; i++)
            {
                if (points[i] != null)
                    attached += AttachOn(ResolveRoot(points[i].gameObject));
            }
            return attached;
        }

        private static int AttachOn(GameObject root)
        {
            if (root == null || root.GetComponent<LAInteriorAmbienceDirector>() != null)
                return 0;
            root.AddComponent<LAInteriorAmbienceDirector>();
            return 1;
        }

        private static GameObject ResolveRoot(GameObject go)
        {
            if (go == null)
                return null;

            Transform t = go.transform;
            Transform best = t;
            while (t != null)
            {
                if (t.GetComponent<LAInteriorAmbienceDirector>() != null ||
                    t.GetComponent<LAInteriorAmbienceTag>() != null ||
                    LAInteriorCoreBridge.LooksLikeInteriorRoot(t.gameObject))
                    best = t;
                t = t.parent;
            }

            return best.gameObject;
        }
    }
}
