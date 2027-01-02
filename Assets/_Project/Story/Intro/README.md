# Intro tutorial — Uncle Sal Gabagool

First-time onboarding for Gabagool. After the local player finishes the character creator and first stands at Downtown Plaza (or the Block01 sidewalk if city mode is off), **Uncle Sal Gabagool** greets them and walks through the core loop. The tutorial stays hidden while the creator or graphics picker is open.

This folder self-installs at runtime. It does not edit `Block01_Play.unity` or Kota's gameplay scripts.

## What the player sees

1. Walk up to Uncle Sal and press `E` to talk, same as ambient NPC dialogue.
2. Move and look (`WASD`, mouse / right-click).
3. Toggle the camera (`V`).
4. Open the phone (`Tab` / `P`).
5. Check **Wallet**.
6. Buy a first business (`E` at a register).
7. Serve a customer (stand the owned register until a walk-in pays).
8. Spin a casino slot (`E`).
9. Save (`F5` on the host).

World markers and a screen-edge arrow point at the current target. The tutorial is skippable (`F8` or the Skip button). Each local player runs their own copy. UI and Uncle Sal are local-only, so multiplayer sessions do not desync.

## Persistence

Completion is stored per player:

- In the host save blob `story.intro` (`ISaveable`).
- In local PlayerPrefs, so a joining client still skips after they finish.

A fresh session (starting cash, no owned businesses, save not loaded) shows the tutorial again.

## Playtest

1. Open `MainMenu` or `Block01_Play` and Host.
2. Finish the character creator, then the graphics picker if it appears.
3. Wait for Downtown Plaza spawn. Uncle Sal should appear only after those overlays close.
4. Walk up to Sal and press `E` to talk, or press `F8` to skip.
5. Save with `F5`, reload, and confirm the tutorial stays gone for that save.
6. Host plus a second client: each player gets their own Sal and HUD.
