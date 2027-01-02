# Story cast and main questline

Self-installing Vegas story cast for Gabagool. Nothing in this folder edits `Block01_Play` or Kota gameplay scripts.

## Cast

Ten named story characters live in `Resources/StoryCast/cast.json`. Each entry has a bespoke appearance built from the existing character library, a backstory, personality, signature lines, a home location, and a spawn anchor.

| Character | Role | Home |
| --- | --- | --- |
| Carmine "Cannoli" Gabbaglioni | Old-school mob boss | Golden Gabagool Club back booth |
| Rex Velvet | Flashy casino mogul | Golden Gabagool Club marquee |
| Councilman Brick Palamino | Crooked city councilman | Downtown campaign curb |
| Vinny Velvetone | Washed-up lounge singer | Neon Lounge doorway |
| Dotty "Shortcut" Cruz | Cab driver fixer | Player curb / cab stand |
| Brody Seedround | Tech-bro investor | Lucky 7 Diner patio |
| Lola Featherstone | Showgirl turned entrepreneur | Neon Lounge stage door |
| Goldie "Three Tags" Tresillo | Pawn shop legend | High Roller Pawn stoop |
| Percy Ledger | Nervous accountant | Lucky 7 Diner window |
| Sable Quinn | Mysterious high roller | Golden Gabagool Club rope line |

## Questline

`Resources/StoryCast/questline.json` is a 12-beat main story, **Four Roofs and a Handshake**. Beats unlock from conversations plus owning and growing businesses. Cash rewards credit the local company on the listen-server host.

Talk with **F** (gamepad Y). Ambient NPC talk stays on **E**. Beat progress is saved under `story.cast.questline` when the save system is present.

If the phone runtime is installed, completed beats also push into Messages through an optional reflection lookup. If the phone is missing, the quest still tracks locally.

## Validate

```bash
python3 Assets/_Project/Story/Cast/validate_cast.py
```
