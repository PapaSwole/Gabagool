using UnityEngine;
using UnityEngine.SceneManagement;

namespace Gabagool.Characters
{
    /// <summary>
    /// Self-installs the character creator, outfit shop, and player pose components.
    /// Does not edit Block01_Play or Kota's menu scripts.
    /// </summary>
    public static class CharacterCreatorBootstrap
    {
        private static bool _hooked;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Init()
        {
            if (!_hooked)
            {
                SceneManager.sceneLoaded += OnSceneLoaded;
                _hooked = true;
            }

            Ensure();
        }

        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            Ensure();
        }

        public static void Ensure()
        {
            CharacterCreatorScreen.Ensure();
            PlayerOutfitShop.Ensure();
            CharacterRuntimeBootstrap.AttachPlayers();
        }
    }
}
