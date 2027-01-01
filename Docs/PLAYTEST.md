# Gabagool â€” Playtest Guide (Core Prototype + Steamworks)

This guide explains how to open the project, playtest locally on one PC or over Steam with friends, and use the controls.

## 1. Open the Project & Press Play
1. Open **Unity Hub** and open the project at `C:\Dev\Gabagool` (Unity **6000.7.1f1** / Unity 6.7).
2. In the **Project** window at the bottom, open:
   `Assets/_Project/Scenes/Block01_Play.unity`
   This is the main city block, and it is the first scene in the built game. The earlier test street is still available at `Assets/_Project/Scenes/Sandbox_Core.unity`. If the partner changes `Block01_Environment.unity`, click **Gabagool > Build Block01 Play Scene** to refresh the playable copy.
3. Press **Play**.
4. In the top-left overlay, choose **Host** (either **Host Steam Lobby** if Steam is running, or uncheck **Use Steam** and click **Host Game â€” Direct IP**). You will spawn on the sidewalk as **Company 0 (Gold)**.

## 2. Controls
- **W / A / S / D** (or Arrow Keys / Left Stick): Move
- **Hold Right-Click + Move Mouse** (or Right Stick): Look around (press **Esc** to unlock the cursor anytime)
- **Shift** (or Left Stick Press): Sprint
- **Space** (or Gamepad South / A): Jump
- **V** (or Gamepad North / Y): Toggle camera between **First-Person** and **Third-Person (Over-the-Shoulder)** (only changes your own view)
- **Disconnect** button (top-left HUD): Leave the session

## 3. Testing Over Steam (Friends-Only Lobby, App ID 480)
- **Prerequisites:** Both players must have the **Steam desktop client running** and be **logged into two different Steam accounts** who are Steam Friends.
- **Spacewar Notice:** During pre-release testing we use Valve's free test App ID **`480`** (configured in `steam_appid.txt` and `GameConfig.SteamAppId`). In Steam, the game will appear as **"Spacewar"** â€” this is completely normal for Steamworks testing.
- **How to Host & Join over Steam:**
  1. Launch the game (or press Play in Unity) with Steam running. The top-left panel will show **`Steam: Steam Ready (<YourName>, AppID 480)`** and **Use Steam** checked.
  2. Host clicks **Host Steam Lobby (Friends-Only, Max 4)**.
  3. Host clicks **Invite Friends (Steam Overlay)** on the HUD to send a Steam invite â€” OR shares the **Steam Lobby ID** shown on the HUD.
  4. Friend accepts the Steam Overlay invite (or pastes the Lobby ID and clicks **Join Steam Lobby by ID**). Traffic routes over Valve's Steam Datagram Relay (no port forwarding required).
- **Swapping to the Real App ID Later:** Update `GameConfig.SteamAppId` in `Assets/_Project/Scripts/Core/GameConfig.cs` and `steam_appid.txt` at the project root. Builds automatically copy `steam_appid.txt` next to `Gabagool.exe`.

## 4. Testing Locally Without Steam (Direct IP / Multiplayer Play Mode)
Steam is optional for local testing. If Steam is not running â€” or if you uncheck **Use Steam** (or pass `-direct` on the command line) â€” the game automatically uses **Unity Transport (Direct IP)**.
1. In Unity, open **Window > Multiplayer > Multiplayer Play Mode** and check **Player 2**.
2. Press **Play**.
3. Window 1: uncheck **Use Steam** (if Steam is running) and click **Host Game â€” Direct IP**.
4. Window 2: uncheck **Use Steam**, leave Host IP as `127.0.0.1`, and click **Join Game â€” Direct IP**.

## 5. Command-Line Testing (Standalone Build)
- Host (Direct IP): `Gabagool.exe -direct -host -logFile host.log`
- Client (Direct IP): `Gabagool.exe -direct -client 127.0.0.1 -logFile client.log`
- Omit `-direct` when Steam is running to test Steam initialization and Steam hosting.
