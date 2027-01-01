# Gabagool save/load framework

Host-only session persistence for the 4-player listen server. Save files are JSON under `Application.persistentDataPath/Saves`.

## Runtime controls (temporary)

- **F5** — host writes the `quicksave` slot
- **F9** — host loads the most recently written slot (starts a host session first if you are still in the lobby)
- Autosave writes the `autosave` slot every `N` minutes (`save_config.json`, default **5**)

Clients ignore F5/F9. Only the host reads and writes disk.

The save system boots itself with `RuntimeInitializeOnLoadMethod`; play scenes do not need a new GameObject.

## Slot file shape (format version 1)

Each slot is one JsonUtility document:

- `formatVersion`
- `metadata`: `slotId`, `displayName`, `savedAtUtc`, `playTimeSeconds`, `playerCompanyNames[]`, `sceneName`, `connectedPlayerCount`
- `blobs[]`: `{ key, json }` — one JSON object string per `ISaveable`
- `players[]`: company bindings (`companyId`, `companyName`, `steamId` as string, `joinOrder`, `slotIndex`, `clientId`)

`Dictionary<string,string>` is used in memory. It is converted to `blobs[]` because Unity `JsonUtility` cannot serialize dictionaries. Steam IDs are strings because `JsonUtility` is unreliable with `ulong`.

Unversioned files (`formatVersion` 0) run through `SaveMigratorV0ToV1`. Register additional `ISaveMigrator` steps with `SaveMigrationPipeline.Register` when the format version increases. Each migrator must advance exactly one version.

## Implementing `ISaveable`

Any host system can persist itself:

```csharp
using Gabagool.Save;
using UnityEngine;

public class ExampleSystem : MonoBehaviour, ISaveable
{
    public string SaveKey => "example.system";
    public int RestoreOrder => 0;

    public string CaptureJson()
    {
        var dto = new ExampleSaveDto { value = 3 };
        return JsonUtility.ToJson(dto);
    }

    public void RestoreJson(string json)
    {
        var dto = JsonUtility.FromJson<ExampleSaveDto>(json);
        // apply dto on the host, then let NetworkVariables replicate
    }
}

[System.Serializable]
public class ExampleSaveDto
{
    public int value;
}
```

Rules:

1. `SaveKey` must be unique and stable across versions.
2. DTOs must be `[Serializable]` classes with public fields. No `Dictionary`, no properties-only types, no NGO `NetworkVariable` fields.
3. Capture/restore run on the **host only**, after the listen server is up and the play scene is ready.
4. Restore authoritative state on the host; clients receive it through existing Netcode replication.
5. `SaveManager` discovers every scene `MonoBehaviour` that implements `ISaveable`. Systems created later can call `SaveManager.Instance.Register(this)` / `Unregister`.
6. Lower `RestoreOrder` restores first.

`DebugTestSaveable` (`debug.testSaveable`) is included to prove the pipeline. Its tick counter should survive F5 → F9.

## CompanyManager and Business (`feature/business-loop`)

Do **not** wait on this save branch to invent those classes. When they land, implement `ISaveable` as follows.

### CompanyManager

Use one saveable for the company table, restore **before** businesses.

- `SaveKey`: `"economy.companies"`
- `RestoreOrder`: `0`

Suggested DTO (adapt field names to the real class, keep them JsonUtility-friendly):

```csharp
[System.Serializable]
public class CompanyManagerSaveDto
{
    public CompanySaveDto[] companies;
}

[System.Serializable]
public class CompanySaveDto
{
    public int companyId;
    public string companyName;
    public int cash;
}
```

`CaptureJson`:

- Read each company's id, display name, and cash from host state.
- Return `JsonUtility.ToJson(dto)`.

`RestoreJson`:

- Parse the DTO.
- Write cash and names back onto the host `CompanyManager`.
- If cash/name live in `NetworkList` / `NetworkVariable`, set them on the server so clients sync.
- Do not spawn players here. Player → company assignment is owned by `PlayerCompanyMapper` using Steam ID, then join order.

If companies later store extra host-only fields (loans, rolling profit), add them to `CompanySaveDto` and bump nothing in the outer save format unless the blob envelope itself changes.

### Business

Prefer **one** world saveable over one `ISaveable` per building, unless a business is a long-lived scene object that already has a stable id.

- `SaveKey`: `"economy.businesses"`
- `RestoreOrder`: `10` (after companies)

```csharp
[System.Serializable]
public class BusinessWorldSaveDto
{
    public BusinessSaveDto[] businesses;
}

[System.Serializable]
public class BusinessSaveDto
{
    public string businessId;
    public int ownerCompanyId;
    public int price;
    public int income;
}
```

`CaptureJson`: snapshot every business's stable id, owning company, price, and income.

`RestoreJson`: find each business by `businessId` (scene name, spawn id, or authored id — not NGO `NetworkObjectId`, which changes every session) and write owner/price/income on the host.

If a business is also a `NetworkBehaviour`, restore on the server after it has spawned. If businesses spawn after load, either delay restore until they exist or have `Business` call `SaveManager.Instance.Register` in `OnNetworkSpawn` and re-apply the last blob.

Owner must be a **company id** (`0–3`), not a transient NGO client id. After load, `PlayerCompanyMapper` puts returning Steam users back on the same company so ownership still matches the right friend.

## Player remapping

On save, the host records each connected player's company, Steam ID (when Steam is initialized), and join order.

On load / late join:

1. If the joining player has a Steam ID that matches a saved binding, give them that company.
2. Otherwise assign by join order (host is join order 0).
3. Direct IP sessions have no Steam ID, so they always use join order.

## Config

Optional `Application.persistentDataPath/Saves/save_config.json`:

```json
{
  "autosaveEnabled": true,
  "autosaveIntervalMinutes": 5.0,
  "quicksaveSlotId": "quicksave",
  "autosaveSlotId": "autosave",
  "defaultDisplayName": "Gabagool Session"
}
```

## Tests

EditMode serialization tests live in `Assets/_Project/Tests/EditMode`. They cover DTO round-trip, blob maps, slot metadata, migration, and Steam ID / join-order company resolution. They do not boot Netcode or Steam.
