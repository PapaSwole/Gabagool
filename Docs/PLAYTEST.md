# Gabagool Ã¢â‚¬â€ Playtest Guide (Core Prototype + Steamworks)

This guide explains how to open the project, playtest locally on one PC or over Steam with friends, and use the controls.

## 1. Open the Project & Press Play
1. Open **Unity Hub** and open the project at `C:\Dev\Gabagool` (Unity **6000.7.1f1** / Unity 6.7).
2. Build the product menu once with **Gabagool > Build Main Menu Scene**, then open `Assets/_Project/Scenes/MainMenu.unity`. See section 6. Direct Play of `Assets/_Project/Scenes/Block01_Play.unity` still works for the city block. The earlier test street is still available at `Assets/_Project/Scenes/Sandbox_Core.unity`. If the partner changes `Block01_Environment.unity`, click **Gabagool > Build Block01 Play Scene** to refresh the playable copy.
3. Press **Play**.
4. On the main menu, choose **Host** then **Host Steam Lobby** or **Host Direct IP**. You will spawn on the sidewalk as **Company 0 (Gold)**. If you opened `Block01_Play` directly, press **F1** and use the debug overlay instead.

## 2. Controls
- **W / A / S / D** (or Arrow Keys / Left Stick): Move
- **Hold Right-Click + Move Mouse** (or Right Stick): Look around (press **Esc** to unlock the cursor anytime)
- **Shift** (or Left Stick Press): Sprint
- **Space** (or Gamepad South / A): Jump
- **V** (or Gamepad North / Y): Toggle camera between **First-Person** and **Third-Person (Over-the-Shoulder)** (only changes your own view)
- **F9**: Reopen the character creator
- **1 / 2 / 3 / 4** (or D-pad): Wave, cheer, dance, thumbs up
- **Hold Q**: Emote radial
- **C** (or left shoulder): Sit or stand
- **Tab / P**: Phone. Outfit shop appears while the phone is open
- **F1**: Show or hide the debug lobby HUD
- **Disconnect** button (top-left HUD): Leave the session

## 3. Testing Over Steam (Friends-Only Lobby, App ID 480)
- **Prerequisites:** Both players must have the **Steam desktop client running** and be **logged into two different Steam accounts** who are Steam Friends.
- **Spacewar Notice:** During pre-release testing we use Valve's free test App ID **`480`** (configured in `steam_appid.txt` and `GameConfig.SteamAppId`). In Steam, the game will appear as **"Spacewar"** Ã¢â‚¬â€ this is completely normal for Steamworks testing.
- **How to Host & Join over Steam:**
  1. Launch the game (or press Play in Unity) with Steam running. The top-left panel will show **`Steam: Steam Ready (<YourName>, AppID 480)`** and **Use Steam** checked.
  2. Host clicks **Host Steam Lobby (Friends-Only, Max 4)**.
  3. Host clicks **Invite Friends (Steam Overlay)** on the HUD to send a Steam invite Ã¢â‚¬â€ OR shares the **Steam Lobby ID** shown on the HUD.
  4. Friend accepts the Steam Overlay invite (or pastes the Lobby ID and clicks **Join Steam Lobby by ID**). Traffic routes over Valve's Steam Datagram Relay (no port forwarding required).
- **Swapping to the Real App ID Later:** Update `GameConfig.SteamAppId` in `Assets/_Project/Scripts/Core/GameConfig.cs` and `steam_appid.txt` at the project root. Builds automatically copy `steam_appid.txt` next to `Gabagool.exe`.

## 4. Testing Locally Without Steam (Direct IP / Multiplayer Play Mode)
Steam is optional for local testing. If Steam is not running Ã¢â‚¬â€ or if you uncheck **Use Steam** (or pass `-direct` on the command line) Ã¢â‚¬â€ the game automatically uses **Unity Transport (Direct IP)**.
1. In Unity, open **Window > Multiplayer > Multiplayer Play Mode** and check **Player 2**.
2. Press **Play**.
3. Window 1: uncheck **Use Steam** (if Steam is running) and click **Host Game Ã¢â‚¬â€ Direct IP**.
4. Window 2: uncheck **Use Steam**, leave Host IP as `127.0.0.1`, and click **Join Game Ã¢â‚¬â€ Direct IP**.

## 5. Command-Line Testing (Standalone Build)
- Host (Direct IP): `Gabagool.exe -direct -host -logFile host.log`
- Client (Direct IP): `Gabagool.exe -direct -client 127.0.0.1 -logFile client.log`
- Omit `-direct` when Steam is running to test Steam initialization and Steam hosting.

## 6. Business Ownership & Economy Loop (Block01_Play)
- **Starting Cash:** Each company (Company 0â€“3) starts with **$10,000** (server-authoritative, synced via `CompanyEconomyManager`).
- **Block 01 Businesses:**
  1. **Lucky 7 Diner** (`Building_01`) â€” **$2,500**, pays **+$250 / 5s**
  2. **Neon Lounge** (`Building_02`) â€” **$4,000**, pays **+$450 / 5s**
  3. **High Roller Pawn** (`Building_03`) â€” **$6,000**, pays **+$700 / 5s**
  4. **Golden Gabagool Club** (`Building_04`) â€” **$8,000**, pays **+$1,000 / 5s**
- **Buying a Business:** Walk inside any building to within **~2 m** of its counter register. A bottom HUD prompt appears (`Press E to buy <name> for $X`). Press **E** (or Gamepad X/West) to send a server-validated purchase request.
- **Income Ticks & Ownership Visuals:**
  - Every **5 seconds**, the server pays each company the combined income of all businesses it owns.
  - The top-left HUD shows your company cash, business count, and income per 5s tick.
  - The top-right panel lists all Block 01 businesses with owner color swatches, and each register has a floating **OwnerBeacon** cube that switches from gray to the owner's company color.
- **Regenerating the Scene:** Run **Gabagool > Build Block01 Play Scene** in Unity; it automatically places `CompanyEconomyManager` and `Business_01..04` at each building's `RegisterPoint` without modifying `Assets/_Project/Environment/`.
- **Dev CLI Testing (`-autobuy`):**
  - Pass `-autobuy` (or `-autobuy <0..3>`) alongside `-host` or `-client` to automatically walk the local player to a business register, execute the server-authoritative purchase RPC, and log cash before/after purchase plus synced 5s income ticks.
  - Example:
    - Host: `Gabagool.exe -direct -host -autobuy 0 -logFile host.log`
    - Client: `Gabagool.exe -direct -client 127.0.0.1 -autobuy 1 -logFile client.log`
## 6. Main Menu & Settings
Unity is required to generate the menu scene. This branch does not include a hand-authored `MainMenu.unity`.

1. Open the project in Unity **6000.7.1f1**.
2. Run **Gabagool > Build Block01 Play Scene** if `Block01_Play` is missing or stale.
3. Run **Gabagool > Build Main Menu Scene**. This writes `Assets/_Project/Scenes/MainMenu.unity` and puts it first in Build Settings.
4. Open `MainMenu` and press **Play**. The dark Vegas menu should show **Host**, **Join**, **Settings**, and **Quit**.
5. **Host > Host Steam Lobby** or **Host Direct IP** starts the existing network session, then loads `Block01_Play`.
6. **Join** accepts a Steam Lobby ID or a Direct IP (`127.0.0.1` for local tests).
7. **Settings** stores resolution, fullscreen mode, master/music/SFX volume, mouse sensitivity, invert Y, and display name in PlayerPrefs. Display names replicate to other players and appear in the top-right player list.
8. Press **F1** to open the old IMGUI lobby/debug HUD. Direct Play of `Block01_Play` still shows that HUD without the menu.

Volumes are also available as `GameSettings.MasterVolume`, `GameSettings.MusicVolume`, and `GameSettings.SfxVolume` for a later audio system.
