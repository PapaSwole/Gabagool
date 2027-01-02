# Premium pause screen art (Fabio-bot-23)

Visual kit for the in-game Escape pause menu. Pause logic stays in `PauseMenuController`.

## What ships

- Velvet + leather card fills, art-deco gold/black 9-slice frame, dim vignette
- Button normal / hover / press / disabled / danger sprites
- Gold section icons: resume, settings, controls, save, load, quit, map, businesses, players, cash, net worth, objective, confirm, header (settings/map/businesses/players/cash/objective reuse the Hollywood UI icon pack)
- OFL fonts: Cinzel (display) and Source Sans 3 (UI)
- `PauseMenuTheme.uss` for UI Toolkit consumers
- Runtime skin: `PauseMenuSkinApplier` + `PauseMenuSkinButtonFx`

## How it hooks in

`PauseMenuSkinApplier` boots itself after scene load (`RuntimeInitializeOnLoadMethod`). It does nothing until a pause surface exists:

1. `PauseMenuController.Instance` is present, **or**
2. A canvas named `PauseMenuCanvas`, `PauseCanvas`, or `PauseMenu` is found.

It then binds **by GameObject name only**:

| Role | Names it looks for |
| --- | --- |
| Backdrop | `PauseBackdrop`, `Backdrop`, `Dimmer`, `PauseDimmer` |
| Main card | `PauseCard`, `MainCard`, `PausePanel`, `PauseRoot` |
| Quit confirm | `ConfirmLeaveCard`, `ConfirmCard`, `QuitConfirm`, `ConfirmQuit` |
| Settings | `SettingsPanel`, `PauseSettings` |
| Richer sections | `Header`, `Cash`, `NetWorth`, `Businesses`, `Objective`, `Map`, `MapPanel`, `BusinessList`, `Players`, `PlayerList`, `Controls`, `ControlsPanel`, `SaveLoad` |

Current `main` pause objects (`PauseMenuCanvas` / `PauseBackdrop` / `PauseCard` / `ConfirmLeaveCard` / buttons `Resume`, `Settings`, `QuickSave`, `QuickLoad`, `MainMenu`) match those names.

The applier:

- Loads sprites/fonts from `Resources/GabagoolPauseSkin/`
- Dims and blurs the game camera behind the menu
- Restyles cards, buttons, and text
- Adds hover/press sprite swaps
- Plays open/close and panel fades with unscaled time

It does **not** change button callbacks, save/load, quit confirmation, or multiplayer flow.

## Validate

```bash
python3 Tools/PauseSkin/validate_pause_skin.py
```

Regenerate textures (optional):

```bash
python3 Tools/PauseSkin/generate_pause_skin.py
```
