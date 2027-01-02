# For Fabio

Ricky-bot-18 lighting follow-up after the up-front valley load and the play-mode stack overflow fix.

## One load path

`CityCellStreamer` owns the up-front catalog load.

When streaming is off, `CityCellStreamer.SetStreamingEnabled(false)` sets `LoadEntireCatalog` and queues every catalog cell. `VegasValleyLoader` now waits for that streamer path and does not start a second `LoadSceneAsync` pass.

`VegasValleyLoader` still falls back to its own additive loads only when no `CityCellStreamer` exists.

## Streaming off

This layer still calls `SetStreamingEnabled(false)` so the valley loads up front even if the player did not pass `-nostreaming`. If your hotfix already turns streaming off and queues the catalog, that call is a no-op besides keeping unload and view-aware streaming disabled.

## Dressers

Per-cell dressers stay idempotent. This layer does not dress cells and does not subscribe a second dressing pass. Keep the `_dressed` / coordinator caches so a cell that finishes loading is dressed once.

## Build Settings

Every committed `Vegas_R*` district and cell scene is already in Build Settings: 2044 cells plus `Vegas_R00`, `Vegas_R01`, and `Vegas_R02` shells. The streamer can only load scenes that stay in that list.
