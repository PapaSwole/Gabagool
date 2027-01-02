using UnityEngine;
using Gabagool.Player;

namespace Gabagool.Characters
{
    /// <summary>
    /// Players spawn after the scene loads, so keep attaching appearance components.
    /// </summary>
    public class PlayerCharacterBinder : MonoBehaviour
    {
        private float _timer;

        private void Update()
        {
            _timer -= Time.deltaTime;
            if (_timer > 0f)
                return;
            _timer = 0.25f;

            var players = FindObjectsByType<PlayerController>(FindObjectsSortMode.None);
            for (int i = 0; i < players.Length; i++)
            {
                if (players[i] == null)
                    continue;
                if (players[i].GetComponent<PlayerCharacterAppearance>() == null)
                    players[i].gameObject.AddComponent<PlayerCharacterAppearance>();
                if (players[i].GetComponent<PlayerPoseDriver>() == null)
                    players[i].gameObject.AddComponent<PlayerPoseDriver>();
                if (players[i].GetComponent<PlayerEmoteInput>() == null)
                    players[i].gameObject.AddComponent<PlayerEmoteInput>();
            }
        }
    }
}
