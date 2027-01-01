using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// If Ring 0 is loaded, move spawned players onto Downtown Plaza slots.
/// Networked Host/Join sessions leave plaza placement to GabagoolNetworkController.
/// </summary>
public class CitySpawnGuard : MonoBehaviour
{
    static bool _hooked;
    static CitySpawnGuard _instance;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Boot()
    {
        if (!_hooked)
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            _hooked = true;
        }

        Ensure();
    }

    static void OnSceneLoaded(Scene scene, LoadSceneMode mode)
    {
        Ensure();
        if (_instance != null)
        {
            _instance.StopAllCoroutines();
            _instance.StartCoroutine(_instance.PlaceWhenReady());
        }
    }

    static void Ensure()
    {
        if (_instance != null)
        {
            return;
        }

        var go = new GameObject("CitySpawnGuard");
        DontDestroyOnLoad(go);
        _instance = go.AddComponent<CitySpawnGuard>();
    }

    IEnumerator PlaceWhenReady()
    {
        var network = Unity.Netcode.NetworkManager.Singleton;
        if (network != null && network.IsListening)
        {
            yield break;
        }

        for (int i = 0; i < 120; i++)
        {
            List<Transform> slots = FindPlazaSlots();
            if (slots.Count > 0 && FindPlayers().Count > 0 && HasGround(slots[0].position))
            {
                PlacePlayers();
                yield break;
            }

            yield return null;
        }
    }

    static bool HasGround(Vector3 position)
    {
        return Physics.Raycast(position + Vector3.up * 1.5f, Vector3.down, 6f);
    }

    static void PlacePlayers()
    {
        List<Transform> slots = FindPlazaSlots();
        List<Transform> players = FindPlayers();
        if (slots.Count == 0 || players.Count == 0)
        {
            return;
        }

        players.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
        for (int i = 0; i < players.Count; i++)
        {
            Transform slot = slots[i % slots.Count];
            Transform player = players[i];
            CharacterController cc = player.GetComponent<CharacterController>();
            if (cc != null)
            {
                cc.enabled = false;
            }

            player.SetPositionAndRotation(slot.position, slot.rotation);
            if (cc != null)
            {
                cc.enabled = true;
            }

            Debug.Log("[CitySpawnGuard] Placed " + player.name + " at Downtown Plaza slot " + slot.name);
        }
    }

    static List<Transform> FindPlazaSlots()
    {
        var slots = new List<Transform>();
        foreach (Transform t in FindObjectsByType<Transform>(FindObjectsSortMode.None))
        {
            if (t.name.StartsWith("SpawnSlot_"))
            {
                slots.Add(t);
            }
        }

        slots.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
        return slots;
    }

    static List<Transform> FindPlayers()
    {
        var players = new List<Transform>();
        foreach (Gabagool.Player.PlayerController player in FindObjectsByType<Gabagool.Player.PlayerController>(FindObjectsSortMode.None))
        {
            players.Add(player.transform);
        }

        return players;
    }
}
