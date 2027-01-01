# Gabagool — Playtest Guide (Core Prototype)

This guide explains how to open the project, playtest solo or with 2+ players on one PC, and use the controls.

## 1. Open the Project & Press Play
1. Open **Unity Hub** and open the project at `C:\Dev\Gabagool` (Unity **6000.7.1f1** / Unity 6.7).
2. In the **Project** window at the bottom, open:
   `Assets/_Project/Scenes/Sandbox_Core.unity`
   *(If you ever want to regenerate the scene or Player prefab, click the top menu **Gabagool > Build Core Sandbox Scene**.)*
3. Press the **Play** button at the top center of Unity.
4. Click **Host Game (Up to 4 Players)** in the top-left overlay. You will spawn on the sidewalk as **Company 0 (Gold)**.

## 2. Controls
- **W / A / S / D** (or Arrow Keys / Left Stick): Move
- **Hold Right-Click + Move Mouse** (or Right Stick): Look around (press **Esc** to unlock the cursor anytime)
- **Shift** (or Left Stick Press): Sprint
- **Space** (or Gamepad South / A): Jump
- **V** (or Gamepad North / Y): Toggle camera between **Third-Person** and **Top-Down** (only changes your own view)
- **Disconnect** button (top-left HUD): Leave the session

## 3. Test 2 Players on One PC (Multiplayer Play Mode)
1. In Unity's top menu, click **Window > Multiplayer > Multiplayer Play Mode**.
2. Check the box next to **Player 2** to spin up a second local game window.
3. Press **Play**.
4. In Window 1, click **Host Game (Up to 4 Players)**.
5. In Window 2, leave Host IP as `127.0.0.1` and click **Join Game**.
6. Both players appear on the street with different company colors (**Gold**, **Cyan**, **Crimson**, **Emerald**), can walk into all 4 hollow buildings through the open doorways, and can toggle `V` independently.

## 4. Command-Line Testing (Standalone Build)
A development build can be launched automatically with:
- Host: `Gabagool.exe -host -logFile host.log`
- Client: `Gabagool.exe -client 127.0.0.1 -logFile client.log`

## 5. Steamworks Note
Right now the core loop uses **Unity Transport (Direct IP / localhost)** so local testing works immediately without needing a Steam App ID. Steamworks integration (starting with Valve's free test App ID `480`, then swapping to your real Steam Direct App ID before release) is layered cleanly on top so direct IP fallback always stays available.
