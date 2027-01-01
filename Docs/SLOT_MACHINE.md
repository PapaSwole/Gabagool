# Networked Slot Machine

First casino mechanic for Gabagool: a 3-reel slot cabinet that any of the 4 players can walk up to and spin. Outcomes are decided on the listen server and replicated so every client lands on the same symbols.

## Play

1. Open the project in Unity **6000.7.1f1**.
2. Run **Gabagool > Create Slot Machine Prefab** once (also creates `Assets/_Project/Casino/SlotPaytable_Default.asset` and registers the prefab in `Assets/DefaultNetworkPrefabs.asset`).
3. Open `Assets/_Project/Scenes/Sandbox_Core.unity`.
4. If the scene does not already contain machines, run **Gabagool > Place Slot Machines in Sandbox_Core**, or **Gabagool > Build Core Sandbox Scene** (the sandbox builder now drops 3 cabinets). Neither command edits `Assets/_Project/Environment/`.
5. Host a session, walk into **Building_01_NorthWest**, and stand within ~1.5 m of a cabinet. The prompt reads `Press E to spin ($10 bet)`.

If Sandbox_Core is played before the scene is saved with machines, the server still spawns 3 cabinets at runtime once the prefab is registered.

Each company starts with **$500** on a temporary in-memory wallet. Cash is per `CompanyId` (0–3), matching the rest of the tycoon.

## Networking

- Spin request: `[Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]`. Netcode for GameObjects **3.3.1** treats legacy `ServerRpc` ownership flags as compile errors; this is the 3.3 server RPC.
- The server checks distance, busy state, and `ICasinoWallet.TryDebit`.
- Reels are rolled on the server with `System.Random` seeded from `RandomNumberGenerator`.
- Landed symbols, payout, spin sequence, and house profit replicate through `NetworkVariable`s. A `PlaySpinRpc` tells every peer to animate and stop on those symbols.

## Paytable and RTP

Default strip weights (total **21**) on each independent reel:

| Symbol | Weight | Probability |
| --- | ---: | ---: |
| Cherry | 7 | 7/21 |
| Bar | 5 | 5/21 |
| Dice | 4 | 4/21 |
| Chip | 3 | 3/21 |
| Seven | 2 | 2/21 |

Payouts are **gross multipliers of the bet** (the stake is already taken; a 2× result credits 2 × bet back):

| Result | Multiplier |
| --- | ---: |
| 3 Cherry | 6× |
| 3 Bar | 10× |
| 3 Dice | 8× |
| 3 Chip | 10× |
| 3 Seven | 40× |
| Exactly 2 Cherry | 2× |
| Anything else | 0 |

Three of a kind is evaluated before cherry consolations, so 3 cherries pay 6× rather than the 2-cherry prize.

Because the reels are independent, RTP is the expected multiplier over all 125 lines:

```
RTP = Σ P(a) P(b) P(c) × multiplier(a,b,c)
```

Default contributions:

| Line | Probability | Multiplier | RTP share |
| --- | ---: | ---: | ---: |
| Exactly 2 Cherry | 2/9 | 2 | 4/9 |
| 3 Cherry | 1/27 | 6 | 2/9 |
| 3 Bar | 125/9261 | 10 | 1250/9261 |
| 3 Dice | 64/9261 | 8 | 512/9261 |
| 3 Chip | 1/343 | 10 | 10/343 |
| 3 Seven | 8/9261 | 40 | 320/9261 |
| Loss | 316/441 | 0 | 0 |

Summing those shares gives **RTP = 58/63 ≈ 92.0635%**. House edge is **5/63 ≈ 7.94%**. Hit frequency is **125/441 ≈ 28.34%**.

Change weights or multipliers on the `SlotPaytable` asset. The Inspector does not auto-retune RTP; recompute with the EditMode tests or the formula above. Target for this first machine is ~92%.

## Wallet hook (CompanyManager later)

Casino code talks only to `ICasinoWallet`:

- `GetBalance(companyId)`
- `TryDebit(companyId, amount)`
- `Credit(companyId, amount)`

Until the economy branch lands, `CasinoWallet` binds `InMemoryCasinoWallet`. After `CompanyManager` exists on `feature/business-loop`:

1. Make `CompanyManager` implement `ICasinoWallet` against per-company cash.
2. On server spawn, call `CasinoWallet.Bind(companyManager)`.
3. Keep house profit on each `SlotMachine.HouseProfit`. A company that later owns the casino (`ownerCompanyId`) can collect that balance; this slice only tracks it.

Do not implement CompanyManager in the casino scripts.

## House profit

Each paid spin does `HouseProfit += bet - payout`. A winning 3-seven on a $10 bet pays $400, so that machine's house profit drops by $390. The value is server-authored and visible to every client.

## Editor menus

- **Gabagool > Create Slot Machine Prefab** — writes `Assets/_Project/Prefabs/SlotMachine.prefab`, the default paytable, placeholder materials, and registers the network prefab the same way the player prefab is registered.
- **Gabagool > Place Slot Machines in Sandbox_Core** — opens only `Sandbox_Core` and instances 3 prefabs inside Building_01. Does not open or save the Environment scene.
- **Gabagool > Build Core Sandbox Scene** — existing builder, now also places the 3 machines.

## Tests

EditMode tests live in `Assets/_Project/Scripts/Casino/Tests` and cover validation, payout rules, exact RTP 58/63, hit frequency, and a seeded Monte Carlo check.

This slice was authored without a Unity Editor in the agent VM, so Play Mode, NGO replication, and the Test Runner were not executed here.
