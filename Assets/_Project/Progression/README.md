# Player skills, XP, and perks

Self-contained character progression for Gabagool. Runtime bootstrap installs everything; `Block01_Play` is not edited.

## Skills

| Skill | Effect (`ProgressionQuery`) |
| --- | --- |
| Charisma | Better buy prices, faster NPC affinity gain |
| Business Savvy | Higher income, cheaper upgrades |
| Luck | Casino odds nudge, capped at 3% |
| Hustle | Faster movement (applied locally) and serving |
| Street Smarts | Cheaper deals, rival resistance |

Hustle is the only effect applied automatically (public `PlayerController` walk/sprint speeds). Other systems should multiply through `Gabagool.Progression.ProgressionQuery`.

## XP sources

Server polls existing public state:

- Buying a business (`BusinessProperty.OwnerCompanyId`)
- Income tick rising (`incomePerTick` increase)
- Company income ticks (`CompanyEconomyManager` owned count + tick interval)
- Slot wins (`SlotMachine.SpinSequence` / `LastPayout`)
- Customer visits (`CustomerVisitEvents.OnCustomerVisit`)

## UI

The phone has no app registry. When the phone is open, a **Skills** tile appears on the handset. Level-ups show a toast.

## Networking and saves

`ProgressionNetworkHub` is server-authoritative and synced per player. Host saves write `progression.players` through `ISaveable`. Restore matches Steam ID, then company, then join order.
