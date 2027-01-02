# Rival tycoon characters

Four AI rival tycoons live in the play world, buy unowned businesses, set asking prices, text offers through the phone when it is present, and trash-talk when a player walks past.

| Rival | Strategy |
| --- | --- |
| Duke "Cash Cannon" Harlan | Aggressive buyer |
| Marnie "Half-Off" Keene | Cheap discounter |
| Vito "Velvet Rope" Santoro | Flashy casino expander |
| Nix "Side Door" Calder | Shady operator |

These are original parody names, distinct from story-cast casino moguls and mob bosses.

## Runtime

`RivalBootstrap` self-installs. `Block01_Play.unity` is not edited.

- Host simulates a slow tick every 30 / 45 / 60 seconds (Hard / Normal / Easy).
- Rival company ids are `100-103`. Player companies stay `0-3`.
- Unowned shops are claimed by writing `BusinessProperty.OwnerCompanyId` on the server.
- Players can buy a rival shop with **F** at the posted asking price.
- Offers and challenges arrive on the phone Messages list when the phone is present. **Y** accepts, **N** declines.
- Toggle and difficulty live in main-menu Settings and on the in-play Rivals chip (host only).
- Host save blob: `rivals.tycoons`.

## Kota scripts

`Assets/_Project/Scripts/Core/GameConfig.cs` gained optional extra company name/color lookups so beacons, the phone business list, and purchase feedback show rival names.
