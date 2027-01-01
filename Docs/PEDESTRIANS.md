# Ambient Pedestrians (Block 01)

Block 01 gets a cheap ambient crowd so the sidewalk feels occupied. Walkers still simulate as capsules, and `PedestrianCharacterDresser` replaces the capsule mesh with a roster-driven person. They wander sidewalks, sometimes enter a shop, pause at the counter, and leave. See `Docs/CHARACTERS.md`.

Partner environment files are not edited. `PedestrianBootstrap` creates `PedestrianSystems` at runtime when a scene has `Sidewalk_North` / `Sidewalk_South` and at least one `RegisterPoint`. **Gabagool > Build Block01 Play Scene** and **Gabagool > Setup Block01 Pedestrians** also add that object to `Block01_Play`.

## NavMesh

`Block01NavMeshBaker` adds a `NavMeshSurface` and bakes at runtime from physics colliders:

- Walkable: objects marked **Navigation Static** in the Editor (Street, sidewalks, building Floors). Player builds cannot read `StaticEditorFlags`, so those same names are treated as walkable.
- Not walkable: walls, counters, roofs, and other solids, which carve the mesh and leave the 2.4 x 2.8 m doorways open.
- Ignored: `Ground`, players, and other dynamic bodies.

Humanoid bake settings stay at the project defaults (radius 0.5 m, height 2.0 m), which fit the doorways. Walkers use a slightly smaller agent radius (0.38 m) so two capsules can pass in a door.

## Population

`PedestrianSpawner.targetCount` defaults to **20** and is clamped by `maxCount` (48). Walkers spawn and despawn near players, preferring points outside every player's view cone. Destinations are sidewalk samples; doorway volumes are avoided as idle spots.

Players receive a non-carving `NavMeshObstacle` so agents steer around them without cutting holes in doorways.

## Networking

Crowds are **server-simulated**. The listen-server / host runs `NavMeshAgent`s. Clients do not pathfind. The host sends one unreliable snapshot of the whole population at 8 Hz (`PedestrianCrowdSync`), plus a reliable visit message. Late joiners get a reliable full snapshot.

This was chosen over:

- **Per-walker `NetworkTransform`**: Netcode for GameObjects 3.3 has no per-object send-rate; moving transforms go out on the 30 Hz tick. Twenty agents would cost more spawn and bandwidth than one batched snapshot.
- **Deterministic client-side crowds**: `NavMeshAgent` avoidance is not deterministic across four machines, and `OnCustomerVisit` would fire independently on each peer.

Host and clients therefore see the same walker ids, colors, and paths, with interpolation on proxies. Bandwidth stays on the order of a few KB/s for the default 20 walkers.

Until a session starts, the local player simulates the crowd so the street is alive in the Editor. After a client connects, that client switches to snapshots.

## Economy hook: `OnCustomerVisit`

```csharp
using Gabagool.NPC;

CustomerVisitEvents.OnCustomerVisit += buildingId =>
{
    // buildingId is the building root name, e.g. "Building_01"
};
```

- Raised when a walker reaches the customer side of a `RegisterPoint` and begins the pause.
- `buildingId` is the building GameObject name (`Building_01` .. `Building_04` on this block).
- **Authoritative on the host / listen-server.** Economy, till, and stock code should subscribe there.
- Remote clients also raise the event from the visit message so local UI can react. Do not grant cash on a client-only listener.
- The walker then leaves toward a sidewalk. Paying, queueing, mafia scare-off, and named customers are future work.

## Playtest notes

1. Open `Assets/_Project/Scenes/Block01_Play.unity` and press Play, or rebuild with **Gabagool > Build Block01 Play Scene**.
2. Confirm capsules appear on sidewalks, enter shops, pause at counters, and leave.
3. Host + second client: both should see the same crowd; Console should log `[Gabagool] OnCustomerVisit buildingId=Building_0X` on the host.
4. Walk into a doorway: walkers should path around the player and still be able to enter.

Unity was not available in the authoring VM, so Play Mode, NavMesh bake results, and 4-player sync are untested here.
