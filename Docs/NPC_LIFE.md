# NPC personalities, dialogue, routines, and relationships

Ambient pedestrians keep their cheap capsule simulation. This layer gives each spawned walker a roster identity, a daily routine, local dialogue, and per-player affinity.

New code lives in `Assets/_Project/NPC/`. The play scene is not edited. `NpcLifeBootstrap` installs `GabagoolNpcLife` at runtime.

## Identity

`NpcPersonaCatalog` assigns a named roster variant to each live `WalkerId`. Host and clients see the same walker ids through the existing crowd snapshot, so names match without a second identity channel.

Look at someone up close to see **name** and a short **job · district** tag.

## Dialogue

**E** or **Gamepad West** talks, using the same interact keys as businesses and slots. If a register or slot is already focused, that interaction wins.

The panel offers Chat, Gossip, Tip, Ask favor, and Goodbye. Lines come from `Assets/_Project/NPC/Resources/GabagoolNpc/npc_dialogue.json` (copy in `Data/` for writers). Each of the 100 roster archetypes has a starter set. Venue names are parody Block 01 businesses only.

Dialogue text is local. Talking still tells the server so affinity can rise.

## Routines

`NpcRoutineDirector` reads `TimeOfDayManager` about every 1.6 seconds and sends walkers to commute, work, eat at Lucky 7 Diner, shop, gamble, or head home. Only the host simulates movement. City cells that are not loaded or wanted are skipped.

## Relationships and favors

Affinity is stored per company and named NPC.

- Talk: +2
- Serve them at a business you own: +3, plus a small tip at high affinity
- Finish a favor: cash + affinity

40+ makes them a regular. 60+ adds tips. Progress saves in the host blob `npc.life`.

Favors (visit a business, a two-stop delivery, or win a slot spin) show up in the phone **Messages** app.

## Playtest

1. Open `Block01_Play` or start from the menu and Host.
2. Wait for sidewalk walkers. Look at one up close.
3. Press **E**, chat, then Ask favor.
4. Open the phone (**Tab** / **P**) → Messages and confirm the favor and contacts.
5. Host + second client: both should see the same names on the same walkers.
