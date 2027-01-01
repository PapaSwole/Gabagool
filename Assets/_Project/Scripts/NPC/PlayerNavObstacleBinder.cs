using UnityEngine;
using UnityEngine.AI;
using Gabagool.Player;

namespace Gabagool.NPC
{
    /// <summary>
    /// Adds non-carving NavMeshObstacles to players so walkers steer around them
    /// without punching holes in doorways.
    /// </summary>
    public class PlayerNavObstacleBinder : MonoBehaviour
    {
        public float radius = 0.45f;
        public float height = 2.0f;

        private float _timer;

        private void Update()
        {
            _timer -= Time.deltaTime;
            if (_timer > 0f)
                return;
            _timer = 0.35f;

            var players = FindObjectsByType<PlayerController>();
            for (int i = 0; i < players.Length; i++)
                Bind(players[i]);
        }

        private void Bind(PlayerController player)
        {
            if (player == null)
                return;

            var obstacle = player.GetComponent<NavMeshObstacle>();
            if (obstacle == null)
                obstacle = player.gameObject.AddComponent<NavMeshObstacle>();

            obstacle.shape = NavMeshObstacleShape.Capsule;
            obstacle.radius = radius;
            obstacle.height = height;
            obstacle.center = new Vector3(0f, height * 0.5f, 0f);
            obstacle.carving = false;
            obstacle.carveOnlyStationary = false;
        }
    }
}
