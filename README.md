# Project Plan: Las Vegas 4-Player City-Scale Business Tycoon

Cloud agents and CI can run Unity **6000.7.1f1** headlessly. See [Docs/UNITY_HEADLESS.md](Docs/UNITY_HEADLESS.md) for install, batch commands, and the license secrets the owner must add.

## 1. High-Level Concept
A 3D downloadable PC/Steam multiplayer business tycoon set across the entire city of Las Vegas—plus purchasable Mojave Desert endgame plots outside city limits. Up to 4 players can team up or compete to build business empires in an endless, leaderboard-driven sandbox where **every building is an enterable, operable structure**.

- **Core Loop:** Lease or Buy Business → Work It Manually → Hire Employees → Automate Supply & Operations → Buy Building Deed (eliminate rent) → Expand across Las Vegas & the Desert.
- **No Hard "Win" Screen:** Endless progression ranked by a live **Leaderboard** (Net Worth, % of Vegas Owned, Daily Profit, and Co-op MVP stats).

---

## 2. Platform, Engine & 2-Person Team Setup
- **Target Platform:** Downloadable PC game distributed on **Steam**.
- **Multiplayer Architecture:** Player-hosted **Listen Server** + P2P Relay (**Steamworks** / Epic Online Services) for **$0/month** server costs. Works online and over LAN. (Test App ID `480` during pre-release; SteamPipe for builds after $100 Steam Direct fee).
- **Engine:** **Unity 6 LTS (3D URP)**
  - Core Packages: `Netcode for GameObjects`, `Multiplayer Play Mode` (for multi-window testing on 1 PC), `AI Navigation` (`NavMeshSurface` / `NavMeshAgent`), `TextMeshPro`, `Cinemachine`.
- **2-Developer Collaboration Workflow:**
  - Version Control: **Diversion** (or GitHub + Git LFS with Unity `.gitignore`).
  - Scene Conflict Prevention: Separate work via **Prefabs** and **Sub-Scenes** (Person A owns gameplay scripts, NPCs, networking; Person B owns street scenes, modular interior prefabs, UI).

---

## 3. Player Modes & Camera
- **Camera Perspective Selector (Local-Only):** Press `V` anytime to toggle between **First-Person** and **Over-the-Shoulder Third-Person** (no network sync required; each player chooses independently).
- **Dynamic Team / Competitive Mode (`CompanyId`):**
  - All cash, properties, staff, and loans belong to a `CompanyId` (`0–3`) rather than an individual player.
  - Supports **4-player Co-op** (everyone in `CompanyId 0`), **2v2 / 3v1**, or **4-way Free-for-All** using the exact same codebase.

---

## 4. Real Estate: Lease → Buy Building Deed
Every structure separates **Tenant** (`TenantCompanyId`) from **Landlord** (`LandlordCompanyId`):
1. **Vacant:** Can be **Leased** cheaply (small deposit + ongoing daily rent) so players can start working immediately, or **Bought Outright**.
2. **Leased:** Operator works/automates the business while paying daily rent (a natural early-game cash sink; Strip rent >> Fremont/suburban rent).
3. **Deed Purchased:** Operator buys the physical building deed, dropping **rent to $0** (leaving only minor taxes/utilities) and adding full property equity to **Leaderboard Net Worth**.
4. *Optional Competitive Lobby Toggle ("Hostile Real Estate"):* Rivals can buy deeds out from under renting tenants to collect their rent or force buyouts.

---

## 5. Two-Tier Lending System (Legit Banks vs. Mafia)
Both systems live inside physical, enterable Vegas buildings staffed by named NPCs (with an optional late-game mobile app for banking).

### A. Legit Bank Loans (`First Vegas Bank`)
- **Qualification:** Strict **income-based checks** using the Company's **3-day rolling average daily profit** + **50% of owned real estate deed value** as collateral.
- **Debt-to-Income (DTI) Cap:** Total daily loan payments cannot exceed **50% of average daily profit**.
- **Terms:** Low interest (**8%–15%**), long repayment (**7–14 in-game days**). Rejections show exact profit targets needed.

### B. Mafia "Hard Loans" (`Vegas Syndicate`)
- **Location:** Hidden inside thematic enterable backrooms (Italian bistro, Fremont pawn shop, casino VIP lounge).
- **Qualification:** **None** (available Day 1 even with $0 income; capped active loan count to prevent infinite cash exploits).
- **Terms:** Brutal interest (**35%–60% "vig"**), short repayment (**3–5 in-game days**).
- **Missed Payment Escalation (Physical NPC Consequences):**
  - *Strike 1:* +15% penalty vig + warning alert.
  - *Strike 2:* Named **Mafia Enforcer NPCs** spawn and physically stand outside/inside the Company's storefronts, scaring off walking customer NPCs (-60%+ foot traffic).
  - *Strike 3:* Register cash skimming (75% seized) / equipment sabotage.
  - *Strike 4:* Property/deed seizure.

---

## 6. Leaderboard Formula (Anti-Exploit)
- **Primary Metric — True Net Worth:**  
  `Net Worth = (Liquid Cash + Owned Building Deeds + Installed Equipment/Inventory) - (Total Bank Debt + Total Mafia Debt)`
  *(Prevents players from taking loans just to inflate Net Worth.)*
- **Secondary Stats:** `% of Las Vegas Owned`, District Control Badges (Fremont, The Strip, Arts District, etc.), `Daily Profit`, and a Co-op `"Employee of the Month"` individual contribution tab.
- **Sync Strategy:** Host recalculates Company stats every 3 seconds and replicates a compact `NetworkList<CompanyLeaderboardEntry>`.

---

## 7. City-Scale World & Named Walking NPCs
- **Geospatial Data:** Combine **OpenStreetMap (Overpass)** with **City of Las Vegas GeoCommons** building footprints + ML footprint layers to cover both municipal Las Vegas and unincorporated Strip corridors (Paradise/Winchester), using floating-point origin shifting to prevent jitter.
- **Procedural Enterable Interiors:**
  - Rule-based `1.8m x 1.8m` grid or treemap floorplans tied to **functional commercial archetypes** (retail floor, counter/register, storage/back-of-house, casino pit) so no building is an empty box.
  - **Persistence:** Deterministic coordinate-seed regeneration + lightweight **Delta Overrides** (saving only ownership IDs, placed furniture, renovations, and staff rosters).
  - **Split-Party Streaming:** When 4 players spread across the city, interiors with no nearby players unload 3D meshes while keeping lightweight business revenue and NPC schedules running on the host.
- **Named Walking Customers:**
  - Every pedestrian has a synced full name (`FirstName + LastName`), walks sidewalks via `NavMesh`, chooses open businesses (avoiding Mafia-blocked shops), browses, pays at counters/automated stations, and leaves.
  - **Scaling Path:** Start with `NavMeshAgent` + `NetworkObject` for the 1-block slice; scale to **Unity DOTS / Netcode for Entities** with **Ghost Relevancy**, quantized movement segments, and a **hybrid promotion model** (lightweight ECS crowd agents outside → promoted to full interactive characters inside active businesses).

---

## 8. Endgame: Purchasable Mojave Desert Land
A ring of large, flat purchasable land plots outside the Las Vegas highway perimeter for custom blank-canvas construction (using the same `BusinessProperty` ownership system + modular enterable prefabs):
1. **Hydroponic Farms & Desert Ranches:** Produce food/agave/produce manually or via automated farmhands + delivery trucks to slash wholesale costs for city diners/bars (or sell to rivals).
2. **Solar Power Farms & Mega-Batteries:** Offset heavy Strip neon/AC utility bills and sell surplus power to the grid or rival Companies.
3. **I-15 Mega-Distribution & Trucking Hubs:** Bulk wholesale purchasing and automated restocking fleets for 30+ city stores.
4. **Construction & Neon Sign Factory:** Supply materials for upgrading 1-star city dive bars into 5-star Strip mega-venues.
5. **Destination Mega-Attractions:** Private Airfield / VIP Helipad (flies in high-roller named VIPs), Desert Speedway / Festival Grounds, and "Area 51" Roadside Tourist Trap.

---

## 9. Phased Production Roadmap
- **Phase 1 — 1-Block Greybox Vertical Slice (Current Stage):**
  - 4-player Unity 6 listen server (`Multiplayer Play Mode`).
  - 4 hollow buildings with NavMesh flowing through open doorways.
  - Lease vs. Buy Deed, manual register serving, named walking customer NPCs, `V` camera toggle.
- **Phase 2 — Core Tycoon Loop & Lending:**
  - Hire NPC employees (cashiers, stockers), inventory boxes/restocking, daily economy tick, Bank & Mafia backroom teller UIs, Mafia Enforcer spawning, `Tab` Leaderboard UI.
- **Phase 3 — Real Las Vegas District & Procedural Interiors:**
  - Import Fremont Street / Downtown GIS/OSM footprints, implement grid-based procedural interior generator + delta save/load system + split-party interior unloading.
  - First district graybox and pipeline: `Assets/_Project/City/README.md`.
- **Phase 4 — Full City Scaling, Desert Endgame & Steam Release:**
  - Crowd optimization (DOTS/Ghost Relevancy/relevancy culling), Mojave Desert plots + modular prefabs, Steamworks integration (App ID `480` → Steam Direct + SteamPipe closed playtest).

---

## 10. Initial Unity C# Script Architecture (Already Prototyped)
- `PlayerCameraController.cs` — Local 1st/3rd person `V`-key toggle.
- `PlayerInteractor.cs` — Raycast interaction (`E` to lease/interact, `B` to buy building deed).
- `BusinessProperty.cs` — Synced `TenantCompanyId`, `LandlordCompanyId`, `registerPoint`, `isBlockedByMafiaEnforcers`, daily rent collection.
- `EconomyManager.cs` — Company accounts (`NetworkList<CompanyAccount>`), day timer, 3-day rolling profit tracking, property equity lookup.
- `LendingManager.cs` — Income/DTI-qualified `FirstVegasBank` loans + no-check `VegasSyndicate` hard loans + missed payment escalation.
- `LeaderboardManager.cs` — Server-computed Company Net Worth & stats synced via `NetworkList<CompanyLeaderboardEntry>`.
- `CustomerNPC.cs` — Synced `First+Last` names, NavMesh sidewalk wandering, entering open shops (avoiding Mafia-blocked shops), spending cash.
