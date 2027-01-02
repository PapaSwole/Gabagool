using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using Gabagool.Audio;
using Gabagool.NPC;
using Gabagool.NpcLife;
using Gabagool.Player;
using Gabagool.Story.Cast;

namespace Gabagool.Characters
{
    /// <summary>
    /// Attaches face animation to players and dressed NPCs without editing gameplay scenes.
    /// </summary>
    public class FaceRuntimeBootstrap : MonoBehaviour
    {
        public static Camera ViewCamera { get; private set; }
        public static Transform DialogueSpeaker { get; private set; }

        private static FaceRuntimeBootstrap _instance;
        private static readonly List<FaceAnimator> Faces = new List<FaceAnimator>(64);
        private static FaceAnimator _dialogueFace;
        private float _scanTimer;
        private float _speakerTimer;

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
            if (ShouldDeferForMenu())
                return;
            if (_instance != null)
                return;

            var go = new GameObject("GabagoolFaceSystems");
            Object.DontDestroyOnLoad(go);
            _instance = go.AddComponent<FaceRuntimeBootstrap>();
        }

        public static void Register(FaceAnimator face)
        {
            if (face != null && !Faces.Contains(face))
                Faces.Add(face);
        }

        public static void Unregister(FaceAnimator face)
        {
            Faces.Remove(face);
        }

        public static FaceAnimator FindNearbySpeaker(FaceAnimator self, float range)
        {
            if (self == null)
                return null;

            FaceAnimator best = null;
            float bestSq = range * range;
            Vector3 origin = self.transform.position;
            for (int i = 0; i < Faces.Count; i++)
            {
                FaceAnimator other = Faces[i];
                if (other == null || other == self || !other.IsSpeaking)
                    continue;
                float sq = (other.transform.position - origin).sqrMagnitude;
                if (sq < bestSq)
                {
                    bestSq = sq;
                    best = other;
                }
            }
            return best;
        }

        public static bool IsDialogueSpeaker(FaceAnimator face)
        {
            return face != null && DialogueSpeaker != null && face.transform == DialogueSpeaker;
        }

        private void Update()
        {
            ViewCamera = Camera.main;
            _speakerTimer -= Time.deltaTime;
            if (_speakerTimer <= 0f)
            {
                _speakerTimer = 0.1f;
                RefreshDialogueSpeaker();
            }

            _scanTimer -= Time.deltaTime;
            if (_scanTimer > 0f)
                return;
            _scanTimer = 0.25f;
            AttachAll();
        }

        private static void AttachAll()
        {
            var hosts = FindObjectsByType<CharacterVisualHost>(FindObjectsSortMode.None);
            for (int i = 0; i < hosts.Length; i++)
            {
                if (hosts[i] != null)
                    FaceAnimator.EnsureOn(hosts[i].gameObject);
            }

            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] != null)
                    FaceAnimator.EnsureOn(players[i].gameObject);
            }

            var walkers = FindObjectsByType<PedestrianWalker>(FindObjectsSortMode.None);
            for (int i = 0; i < walkers.Length; i++)
            {
                if (walkers[i] != null)
                    FaceAnimator.EnsureOn(walkers[i].gameObject);
            }

            var proxies = FindObjectsByType<PedestrianProxy>(FindObjectsSortMode.None);
            for (int i = 0; i < proxies.Length; i++)
            {
                if (proxies[i] != null)
                    FaceAnimator.EnsureOn(proxies[i].gameObject);
            }

            var cast = FindObjectsByType<StoryCastActor>(FindObjectsSortMode.None);
            for (int i = 0; i < cast.Length; i++)
            {
                if (cast[i] != null)
                    FaceAnimator.EnsureOn(cast[i].gameObject);
            }
        }

        private static void RefreshDialogueSpeaker()
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null || !runtime.DialogueOpen)
            {
                ClearDialogueSpeaker();
                return;
            }

            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return;

            Transform best = null;
            float bestSq = 6.5f * 6.5f;
            var tags = FindObjectsByType<NpcPersonaTag>(FindObjectsSortMode.None);
            for (int i = 0; i < tags.Length; i++)
            {
                if (tags[i] == null)
                    continue;
                float sq = (tags[i].transform.position - local.transform.position).sqrMagnitude;
                if (sq < bestSq)
                {
                    bestSq = sq;
                    best = tags[i].transform;
                }
            }

            if (best == null && CharacterVoice.ActiveSpeaker != null)
                best = CharacterVoice.ActiveSpeaker.transform;

            if (best == null)
            {
                var walkers = FindObjectsByType<PedestrianWalker>(FindObjectsSortMode.None);
                for (int i = 0; i < walkers.Length; i++)
                {
                    if (walkers[i] == null || !walkers[i].ConversationHold)
                        continue;
                    best = walkers[i].transform;
                    break;
                }
            }

            DialogueSpeaker = best;
            FaceAnimator face = best != null ? best.GetComponent<FaceAnimator>() : null;
            if (face != _dialogueFace)
            {
                if (_dialogueFace != null && _dialogueFace.Expression == FaceExpression.Happy)
                    _dialogueFace.SetExpression(FaceExpression.Neutral);
                _dialogueFace = face;
                if (_dialogueFace != null && _dialogueFace.Expression == FaceExpression.Neutral)
                    _dialogueFace.SetExpression(FaceExpression.Happy);
            }
        }

        private static void ClearDialogueSpeaker()
        {
            DialogueSpeaker = null;
            if (_dialogueFace != null && _dialogueFace.Expression == FaceExpression.Happy)
                _dialogueFace.SetExpression(FaceExpression.Neutral);
            _dialogueFace = null;
        }

        private static bool ShouldDeferForMenu()
        {
            Scene scene = SceneManager.GetActiveScene();
            if (!scene.IsValid() || scene.name != "MainMenu")
                return false;
            var network = Unity.Netcode.NetworkManager.Singleton;
            return network == null || !network.IsListening;
        }
    }
}
