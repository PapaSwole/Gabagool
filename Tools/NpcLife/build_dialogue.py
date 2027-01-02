#!/usr/bin/env python3
"""Build data-driven NPC dialogue and routine JSON from the design roster.

Writers can edit the generated files by hand. Re-running this script overwrites
them from the roster plus the category banks below.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROSTER = ROOT / "Assets/_Project/Characters/Data/npc_roster.json"
OUT_DIALOGUE = ROOT / "Assets/_Project/NPC/Resources/GabagoolNpc/npc_dialogue.json"
OUT_DIALOGUE_DATA = ROOT / "Assets/_Project/NPC/Data/npc_dialogue.json"
OUT_ROUTINES = ROOT / "Assets/_Project/NPC/Resources/GabagoolNpc/npc_routines.json"
OUT_ROUTINES_DATA = ROOT / "Assets/_Project/NPC/Data/npc_routines.json"

# Parody venue names only. No real casino, restaurant, or brand trademarks.
DINER = "Lucky 7 Diner"
LOUNGE = "Neon Lounge"
PAWN = "High Roller Pawn"
CLUB = "Golden Gabagool Club"

CATEGORY_TRAITS = {
    "casino-staff": ["dry", "professional", "observant"],
    "tourists": ["curious", "loud", "hopeful"],
    "performers": ["theatrical", "vain", "generous"],
    "syndicate": ["guarded", "smooth", "transactional"],
    "security": ["watchful", "blunt", "tired"],
    "fremont-locals": ["loyal", "skeptical", "funny"],
    "hospitality": ["warm", "hurried", "practical"],
    "high-rollers": ["entitled", "bored", "flashy"],
    "workers": ["direct", "hungry", "punctual"],
    "nightlife": ["restless", "flirty", "nocturnal"],
}

CATEGORY_JOB = {
    "casino-staff": "casino floor",
    "tourists": "vacation",
    "performers": "the show",
    "syndicate": "unlisted business",
    "security": "keeping order",
    "fremont-locals": "downtown hustle",
    "hospitality": "guest service",
    "high-rollers": "spending money",
    "workers": "the shift",
    "nightlife": "after dark",
}

BANKS = {
    "casino-staff": {
        "greetings": [
            "Hey. If you're counting cards, at least buy a coffee first.",
            "Welcome in. The carpet is loud so the losses stay quiet.",
            "You look like someone who still believes in beginner luck.",
            "Shift's long. Smile's rented. What do you need?",
        ],
        "gossip": [
            f"Somebody at {CLUB} keeps hitting the same machine like it owes them rent.",
            f"{DINER} ran out of pie again. That's how you know the night shift is winning.",
            "A rival crew bought a pawn counter and immediately started arguing with the neon.",
            "If a player starts naming their businesses after pasta, hide the good chips.",
        ],
        "tips": [
            f"Eat at {DINER} before you gamble. Empty stomachs make loud decisions.",
            "Tip the staff. We remember faces longer than cameras do.",
            f"{PAWN} will buy almost anything except a story about almost winning.",
            "Night is when the floor gets honest. Morning is when it gets sticky.",
        ],
        "requests": [
            f"Do me a favor and swing through {DINER}. Tell them the pit still wants pie.",
            f"Walk into {CLUB} and make sure the slots still light up. I can't leave the felt.",
            "Win one spin for me. If you lose, lie. I need the morale.",
            f"Stop by {LOUNGE}. The singer says the ice machine is haunted again.",
        ],
        "farewells": [
            "Don't spend the grocery money. That's tomorrow-you's problem.",
            "Come back when you have a story or a tip. Preferably both.",
        ],
        "highAffinity": [
            "You're becoming a regular. That's either sweet or a diagnosis.",
            "I saved you the stool that doesn't wobble. Don't tell the tourists.",
        ],
    },
    "tourists": {
        "greetings": [
            "Hi! Is this the famous part, or is the famous part still two blocks over?",
            "We followed a guy in a sequin jacket and now we live here, I guess.",
            "Do you work here? Everyone looks like they work here or just lost a bus.",
            "Quick question: is the heat a special effect?",
        ],
        "gossip": [
            f"A lady at {DINER} said the pancakes come with a side of local scandal.",
            f"Somebody told us {CLUB} pays out if you compliment the carpet.",
            "Our tour guide vanished after promising a chapel, a buffet, and a miracle.",
            "There's a pawn shop that appraises wedding rings with a sigh. We checked.",
        ],
        "tips": [
            "Drink water. The desert does not care about your itinerary.",
            f"If you get lost, follow the smell of fries to {DINER}.",
            "Take a photo of the street sign. Future-you will not remember this block.",
            "Never trust a 2-for-1 buffet that starts after midnight.",
        ],
        "requests": [
            f"Can you check if {DINER} still has booths? Grandma refuses to sit at a bar.",
            f"We want a photo at {LOUNGE}. If you see us later, pretend we look glamorous.",
            "Win something on a slot so we can tell people Vegas loves us.",
            f"Is {PAWN} a real store or a dare? Could you peek inside?",
        ],
        "farewells": [
            "If you see our bus, tell it we meant to be on it.",
            "Thanks! We're going to make several confident wrong turns now.",
        ],
        "highAffinity": [
            "You're our Vegas friend now. That's legally binding in at least one pamphlet.",
            "We saved you a souvenir coupon. It expires when the sun comes up.",
        ],
    },
    "performers": {
        "greetings": [
            "Darling, if you're going to stare, at least clap on the two.",
            "I'm between sets, between rents, and between better decisions.",
            "You caught me stretching. The sequins do not stretch. I do.",
            "Welcome to the sidewalk stage. Cover is whatever you feel guilty about.",
        ],
        "gossip": [
            f"The singer at {LOUNGE} says the mic smells like victory and onion rings.",
            f"{CLUB} booked a magician who keeps losing the same dove.",
            "A critic from out of town called our finale 'aggressively sincere.' I'll take it.",
            "Somebody's new neon sign is brighter than my last three costumes combined.",
        ],
        "tips": [
            "Stand where the light hits your good side. In Vegas that's usually a parking lot.",
            f"Catch a late plate at {DINER}. Performers eat like raccoons with standards.",
            "If a heckler pays cash, that's not heckling. That's patronage.",
            "Never encore for free. Encore for dessert.",
        ],
        "requests": [
            f"Pop into {LOUNGE} and tell them the sidewalk act is running five minutes late forever.",
            f"Win a spin at {CLUB}. I need a sign that luck still clocks in.",
            f"Check {DINER} for my missing boa. Or a similar boa. I'm not proud.",
            f"Ask {PAWN} if they still have the trumpet with the dent of destiny.",
        ],
        "farewells": [
            "Stay sparkly. Or at least stay interesting.",
            "If you hear applause later, assume it was for me.",
        ],
        "highAffinity": [
            "You've seen the act enough times to count as crew. Crew eats free. Eventually.",
            "I wrote you into the bit. Don't worry, you survive.",
        ],
    },
    "syndicate": {
        "greetings": [
            "Easy. We're just two people enjoying a completely normal sidewalk.",
            "You didn't see me. I also didn't see you. Beautiful arrangement.",
            "If you're selling something, start with why I shouldn't walk away.",
            "Nice weather for plausible deniability.",
        ],
        "gossip": [
            f"{PAWN} moved a watch that used to belong to a man who moved towns.",
            f"Somebody at {CLUB} is winning too politely. That makes people nervous.",
            "A new owner painted a diner and thinks that makes them a neighborhood.",
            "The night crew says the desert keeps receipts. I prefer cash.",
        ],
        "tips": [
            "Pay people on time. Late money grows teeth.",
            f"If you need something quiet, {PAWN} hears everything and repeats half.",
            "Don't put your real name on a tab you can't finish.",
            "Friends are cheaper than lawyers. Barely.",
        ],
        "requests": [
            f"Walk through {PAWN} and see who's hanging around the counter. Just looking.",
            f"Take a spin at {CLUB}. If the machine pays, the night is friendly.",
            f"Stop at {DINER}. If the cook asks who sent you, say a hungry cousin.",
            f"Check {LOUNGE}. A package of ice should have arrived. Ice. Definitely ice.",
        ],
        "farewells": [
            "Forget the details. Remember the courtesy.",
            "Walk slow. Fast people look guilty even when they're late.",
        ],
        "highAffinity": [
            "You're useful. In this town that's a love language.",
            "I put your name on the short list. Don't make me shorten it.",
        ],
    },
    "security": {
        "greetings": [
            "Evening. Keep your hands where the cameras can write a boring report.",
            "If you're lost, say so. If you're scheming, also say so. Saves paperwork.",
            "I've been on my feet since the neon came on. Make this easy.",
            "You look like a customer. That's the nicest thing I'll say for free.",
        ],
        "gossip": [
            f"{LOUNGE} had a karaoke incident. The mic survived. The dignity did not.",
            f"Somebody tried to pawn a slot token at {PAWN} like it was a family heirloom.",
            f"{DINER} called about a dine-and-dash. The suspect was a very confident pigeon.",
            "A player bought a business and immediately asked where the pause button is.",
        ],
        "tips": [
            "Stay on the lit side of the street. Romance is optional. Ankles are not.",
            "If a deal needs a whisper, it can wait until daylight.",
            f"Lost items go to {PAWN} after midnight. Don't ask why. Ask whose.",
            "Water, shade, and a charged phone. That's the whole safety seminar.",
        ],
        "requests": [
            f"Walk through {CLUB} and tell me if the floor still feels calm.",
            f"Check {DINER}. If anyone is arguing with a milkshake, I want a heads up.",
            f"Peek in {PAWN}. Loud haggling is legal. Loud threats are my cardio.",
            "Win a clean spin. I like nights that end with math instead of drama.",
        ],
        "farewells": [
            "Stay boring out there. Boring is a compliment.",
            "If trouble finds you, walk toward the lights and the people with badges.",
        ],
        "highAffinity": [
            "You're on the friendly list. Don't make me laminate a new one.",
            "I nod at regulars. You just got a nod. Don't spend it all at once.",
        ],
    },
    "fremont-locals": {
        "greetings": [
            "You new, or just dressed like the Strip wandered downtown?",
            "Sit if you want. Standing around is how tourists get sunburned opinions.",
            "If you're here to 'discover' us, we were already open.",
            "Hey neighbor. Or customer. Downtown uses both words carefully.",
        ],
        "gossip": [
            f"{DINER} still makes coffee that could wake a slot machine.",
            f"{PAWN} took in a wedding chapel sign. Business is poetry.",
            "Somebody from the Strip asked if Fremont has a dress code. We laughed politely. Then not.",
            "A mural went up overnight. The artist wants coffee, not a brand deal.",
        ],
        "tips": [
            "Downtown rewards people who come back. One visit is tourism. Three is a tab.",
            f"If you own a shop, keep the lights honest. {PAWN} notices fake sparkle.",
            "Ask locals before you 'improve' a corner. We already improved it.",
            f"Late pie at {DINER} solves more arguments than speeches.",
        ],
        "requests": [
            f"Stop by {PAWN} and tell them the downtown regulars still exist.",
            f"Eat at {DINER} so the cook knows the block is alive.",
            f"Check {LOUNGE}. If the jukebox is stuck on one song, kick it gently. Gently.",
            "Win a little. Spend a little downtown. That's the whole civic plan.",
        ],
        "farewells": [
            "Don't be a stranger. Strangers get the tourist prices.",
            "See you on the next loop around the block.",
        ],
        "highAffinity": [
            "You're neighborhood now. That means we will absolutely ask you for favors.",
            "I saved you the gossip that isn't on the phone yet.",
        ],
    },
    "hospitality": {
        "greetings": [
            "Hi, welcome, sit anywhere that isn't a fire lane.",
            "If you need a table, a towel, or a miracle, start with the table.",
            "We're slammed in a charming way. Please be a charming guest.",
            "Coffee's hot, ice is cold, gossip is complimentary.",
        ],
        "gossip": [
            f"{DINER} ran a lunch rush that looked like a parade with forks.",
            f"A guest at {LOUNGE} asked for a mocktail named after their feelings.",
            f"{CLUB} sent over a high roller who tips in compliments. We cannot eat compliments.",
            "Somebody's new business has a line. That's either success or a broken door.",
        ],
        "tips": [
            "Say please to the people holding the coffee. Civilization depends on it.",
            f"If the Strip is loud, {DINER} still has a booth with your name on a napkin.",
            "Housekeeping sees everything. Be the guest they don't have to describe.",
            "A good tip is a thank-you. A great tip is a thank-you with rent money.",
        ],
        "requests": [
            f"Can you run by {DINER}? Tell them table six still wants extra napkins.",
            f"Check {LOUNGE} for clean glasses. The last tray came back philosophical.",
            f"If you're at {CLUB}, win once so the guests believe in hospitality magic.",
            f"Drop into {PAWN}. A guest lost a cufflink and a sense of proportion.",
        ],
        "farewells": [
            "Come back hungry. That's the nicest review we get.",
            "Watch the step. The step has ended more vacations than the slots.",
        ],
        "highAffinity": [
            "Regulars get the good mug. You look like a good-mug person now.",
            "I put extra pie aside. Don't make me explain that to the manager.",
        ],
    },
    "high-rollers": {
        "greetings": [
            "If this is about money, I have some. If it's about time, invoice me.",
            "You're standing in my light. Make it worth the eclipse.",
            "I only do conversations that come with a view or a deal.",
            "Charm me quickly. I get bored in expensive increments.",
        ],
        "gossip": [
            f"{CLUB} still thinks velvet is a personality. Adorable.",
            "A rival owner bought a diner and now talks about 'the brand.' The brand is eggs.",
            f"{PAWN} offered me a watch. I offered them a lesson in zeros.",
            "Someone on this block is becoming interesting. I hate competition and I love it.",
        ],
        "tips": [
            "Never chase a loss with a speech. Chase it with a better business.",
            f"If you want my crowd, keep {LOUNGE} loud and the glasses colder than my ex.",
            "Own the room before you own the building.",
            "Cash is quiet. Neon is not. Use both on purpose.",
        ],
        "requests": [
            f"Win at {CLUB} and make it look easy. I collect easy.",
            f"Inspect {LOUNGE}. If the ice is late, I become a weather event.",
            f"See if {DINER} can plate something that isn't beige. Surprise me.",
            f"Ask {PAWN} for anything with a story. I already have things with prices.",
        ],
        "farewells": [
            "Don't call it a meeting. Call it a sighting.",
            "If you get richer, try not to get dull.",
        ],
        "highAffinity": [
            "You've graduated from background to contact. Don't waste the upgrade.",
            "I might send friends your way. They spend like weather.",
        ],
    },
    "workers": {
        "greetings": [
            "Make it quick. The clock is real even when the city pretends it isn't.",
            "If you're not holding coffee or a paycheck, keep walking with me.",
            "Hey. I'm on a break that management calls a 'micro-shift.'",
            "You need a ride, a repair, or just a witness? I can do one of those.",
        ],
        "gossip": [
            f"{DINER} is the only place that still feeds people who smell like work.",
            "A new neon tech wired a sign backwards. Now it says OPEN when it's tired.",
            f"{PAWN} bought a toolbox and tried to sell it back to the same crew.",
            "Traffic downtown is a group project nobody signed up for.",
        ],
        "tips": [
            "Eat before the rush. Hungry workers invent shortcuts.",
            "If a machine sounds wrong, it is wrong. Fancy lights don't fix bearings.",
            f"Keep {DINER} in business. Night crews run on pie and spite.",
            "Pay the people who keep the lights on. The lights remember.",
        ],
        "requests": [
            f"Grab a look at {DINER}. If the lunch line is out the door, warn the next crew.",
            f"Check {PAWN} for a missing socket set. Tell them it's the one with the paint scars.",
            f"If you're at {CLUB}, see whether the service elevator is still sulking.",
            "Win a spin. Call it a bonus. We don't get those.",
        ],
        "farewells": [
            "Back to it. The city doesn't sweep itself. I checked.",
            "Stay out of the work zone unless you're bringing snacks.",
        ],
        "highAffinity": [
            "You're alright. That's the union rate for a compliment.",
            "I'll point work your way. Show up on time and we're family.",
        ],
    },
    "nightlife": {
        "greetings": [
            "You're early or I'm late. Either way, the night already started.",
            "If you're looking for quiet, you took a wrong, beautiful turn.",
            "Hey hey. Tell me you're not here to 'just watch.'",
            "The sidewalk is the pregame. Try to keep up.",
        ],
        "gossip": [
            f"{LOUNGE} has a DJ who thinks volume is a personality. Correct.",
            f"{CLUB} after midnight is a group chat with better shoes.",
            f"{DINER} at 2 a.m. is where every party tells the truth.",
            "A promoter promised a secret door. The door was a freezer. Still iconic.",
        ],
        "tips": [
            "Pace yourself. Vegas sells mornings as a consequence.",
            f"If the club line is fake, {DINER} is real and the fries are undefeated.",
            "Charge your phone. Dead batteries make tragic poets.",
            "Dance like the rent is paid. Then go pay the rent.",
        ],
        "requests": [
            f"Slide through {LOUNGE} and tell me if the floor is actually moving.",
            f"Win a spin at {CLUB}. Losers buy the next round. Winners also buy the next round.",
            f"Check {DINER}. If the night-shift cook is smiling, the city is safe.",
            f"Peek at {PAWN}. Somebody always tries to sell last night's jacket.",
        ],
        "farewells": [
            "Find me after the next song. Or the next three.",
            "Don't text your ex. Text a friend. Or a diner.",
        ],
        "highAffinity": [
            "You're on the list. The list is a napkin, but it's our napkin.",
            "I saved you a spot by the speaker that still works.",
        ],
    },
}

FALLBACK = {
    "greetings": [
        "Hey. Vegas is loud. I'm louder if you buy me a minute.",
        "You looking at me, or at the neon behind me? Both is fine.",
    ],
    "gossip": [
        f"{DINER}, {LOUNGE}, {PAWN}, and {CLUB} all pretend they don't share a street. They do.",
        "Somebody's business just changed owners. The sidewalk noticed before the sign did.",
    ],
    "tips": [
        "Eat, drink water, then gamble. In that order. Write it on your hand.",
        "Talk to people twice. The second conversation is the real one.",
    ],
    "requests": [
        f"Swing by {DINER} for me. I want to know if the pie survived lunch.",
        f"Win one spin at {CLUB}. Call it research.",
    ],
    "farewells": [
        "Go make a little trouble. The legal kind. Mostly.",
        "Catch you under a better sign.",
    ],
    "highAffinity": [
        "You're becoming part of the block. That's rare and slightly dangerous.",
    ],
}

QUESTS = [
    {
        "id": "visit_diner",
        "kind": "visit",
        "target": "Building_01",
        "title": "Booth check",
        "body": f"Stop by {DINER} and stand at the counter.",
        "cash": 40,
        "affinity": 8,
    },
    {
        "id": "visit_lounge",
        "kind": "visit",
        "target": "Building_02",
        "title": "Lounge look",
        "body": f"Walk into {LOUNGE} and check the floor.",
        "cash": 45,
        "affinity": 8,
    },
    {
        "id": "visit_pawn",
        "kind": "visit",
        "target": "Building_03",
        "title": "Pawn peek",
        "body": f"Step inside {PAWN} and look around.",
        "cash": 50,
        "affinity": 8,
    },
    {
        "id": "visit_club",
        "kind": "visit",
        "target": "Building_04",
        "title": "Club floor",
        "body": f"Visit {CLUB} and see the machines.",
        "cash": 55,
        "affinity": 8,
    },
    {
        "id": "deliver_diner_lounge",
        "kind": "deliver",
        "target": "Building_01",
        "targetB": "Building_02",
        "title": "Pie run",
        "body": f"Stop at {DINER}, then carry the news to {LOUNGE}.",
        "cash": 80,
        "affinity": 12,
    },
    {
        "id": "win_slots",
        "kind": "slots",
        "target": "slots",
        "title": "One honest win",
        "body": "Win any payout on a slot machine.",
        "cash": 70,
        "affinity": 10,
    },
]


def pick(lines, seed, count):
    if not lines:
        return []
    out = []
    i = seed % len(lines)
    while len(out) < count:
        line = lines[i % len(lines)]
        if line not in out:
            out.append(line)
        i += 1
        if i > seed + len(lines) * 3:
            break
    return out


def archetype_lines(arch, index):
    cat = arch.get("category") or "tourists"
    bank = BANKS.get(cat, BANKS["tourists"])
    name = arch.get("name") or "Local"
    barks = list(arch.get("barks") or [])
    greetings = []
    if barks:
        greetings.append(barks[0])
        if len(barks) > 1:
            greetings.append(barks[1])
    greetings.extend(pick(bank["greetings"], index, 2))
    greetings.append(f"{name} here. You buying, selling, or just collecting stories?")
    gossip = pick(bank["gossip"], index + 3, 2)
    if len(barks) > 2:
        gossip.append(barks[2])
    tips = pick(bank["tips"], index + 5, 2)
    requests = pick(bank["requests"], index + 7, 2)
    farewells = pick(bank["farewells"], index + 9, 2)
    high = pick(bank["highAffinity"], index + 11, 2)
    if len(barks) > 3:
        high.append(barks[3])
    return {
        "id": arch["id"],
        "greetings": greetings[:4],
        "gossip": gossip[:3],
        "tips": tips[:3],
        "requests": requests[:3],
        "farewells": farewells[:2],
        "highAffinity": high[:3],
    }


def routines():
    def slots_for(category):
        # Cheap day plan. Hours wrap; director picks the slot covering the clock.
        if category in ("nightlife", "performers"):
            return [
                {"startHour": 6, "endHour": 12, "activity": "home", "buildingHint": ""},
                {"startHour": 12, "endHour": 17, "activity": "eat", "buildingHint": "diner"},
                {"startHour": 17, "endHour": 21, "activity": "work", "buildingHint": "lounge"},
                {"startHour": 21, "endHour": 6, "activity": "gamble", "buildingHint": "club"},
            ]
        if category in ("casino-staff", "high-rollers"):
            return [
                {"startHour": 6, "endHour": 11, "activity": "commute", "buildingHint": ""},
                {"startHour": 11, "endHour": 16, "activity": "eat", "buildingHint": "diner"},
                {"startHour": 16, "endHour": 21, "activity": "work", "buildingHint": "club"},
                {"startHour": 21, "endHour": 6, "activity": "gamble", "buildingHint": "club"},
            ]
        if category == "hospitality":
            return [
                {"startHour": 6, "endHour": 11, "activity": "work", "buildingHint": "diner"},
                {"startHour": 11, "endHour": 15, "activity": "eat", "buildingHint": "diner"},
                {"startHour": 15, "endHour": 21, "activity": "work", "buildingHint": "lounge"},
                {"startHour": 21, "endHour": 6, "activity": "home", "buildingHint": ""},
            ]
        if category == "workers":
            return [
                {"startHour": 6, "endHour": 12, "activity": "work", "buildingHint": "pawn"},
                {"startHour": 12, "endHour": 14, "activity": "eat", "buildingHint": "diner"},
                {"startHour": 14, "endHour": 18, "activity": "work", "buildingHint": "pawn"},
                {"startHour": 18, "endHour": 22, "activity": "eat", "buildingHint": "lounge"},
                {"startHour": 22, "endHour": 6, "activity": "home", "buildingHint": ""},
            ]
        if category == "syndicate":
            return [
                {"startHour": 6, "endHour": 12, "activity": "home", "buildingHint": ""},
                {"startHour": 12, "endHour": 17, "activity": "work", "buildingHint": "pawn"},
                {"startHour": 17, "endHour": 22, "activity": "gamble", "buildingHint": "club"},
                {"startHour": 22, "endHour": 6, "activity": "work", "buildingHint": "lounge"},
            ]
        if category == "security":
            return [
                {"startHour": 6, "endHour": 14, "activity": "work", "buildingHint": "pawn"},
                {"startHour": 14, "endHour": 18, "activity": "eat", "buildingHint": "diner"},
                {"startHour": 18, "endHour": 6, "activity": "work", "buildingHint": "club"},
            ]
        if category == "fremont-locals":
            return [
                {"startHour": 6, "endHour": 11, "activity": "commute", "buildingHint": ""},
                {"startHour": 11, "endHour": 15, "activity": "eat", "buildingHint": "diner"},
                {"startHour": 15, "endHour": 19, "activity": "work", "buildingHint": "pawn"},
                {"startHour": 19, "endHour": 23, "activity": "gamble", "buildingHint": "lounge"},
                {"startHour": 23, "endHour": 6, "activity": "home", "buildingHint": ""},
            ]
        # tourists default
        return [
            {"startHour": 6, "endHour": 11, "activity": "commute", "buildingHint": ""},
            {"startHour": 11, "endHour": 15, "activity": "eat", "buildingHint": "diner"},
            {"startHour": 15, "endHour": 19, "activity": "shop", "buildingHint": "pawn"},
            {"startHour": 19, "endHour": 23, "activity": "gamble", "buildingHint": "club"},
            {"startHour": 23, "endHour": 6, "activity": "home", "buildingHint": ""},
        ]

    categories = []
    for cat in BANKS:
        categories.append({"id": cat, "slots": slots_for(cat)})
    return {
        "tickSeconds": 1.6,
        "categories": categories,
        "buildingHints": [
            {"hint": "diner", "buildingId": "Building_01", "nameContains": "Diner"},
            {"hint": "lounge", "buildingId": "Building_02", "nameContains": "Lounge"},
            {"hint": "pawn", "buildingId": "Building_03", "nameContains": "Pawn"},
            {"hint": "club", "buildingId": "Building_04", "nameContains": "Club"},
        ],
    }


def main():
    roster = json.loads(ROSTER.read_text())
    categories = []
    for cat, bank in BANKS.items():
        categories.append(
            {
                "id": cat,
                "traits": CATEGORY_TRAITS[cat],
                "job": CATEGORY_JOB[cat],
                "greetings": bank["greetings"],
                "gossip": bank["gossip"],
                "tips": bank["tips"],
                "requests": bank["requests"],
                "farewells": bank["farewells"],
                "highAffinity": bank["highAffinity"],
            }
        )

    archetypes = [archetype_lines(arch, i) for i, arch in enumerate(roster)]
    dialogue = {
        "fallback": FALLBACK,
        "categories": categories,
        "archetypes": archetypes,
        "quests": QUESTS,
    }
    routine_file = routines()

    for path in (OUT_DIALOGUE, OUT_DIALOGUE_DATA):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dialogue, indent=2) + "\n")
    for path in (OUT_ROUTINES, OUT_ROUTINES_DATA):
        path.write_text(json.dumps(routine_file, indent=2) + "\n")

    print(f"wrote {len(archetypes)} archetype dialogue sets, {len(QUESTS)} quests")


if __name__ == "__main__":
    main()
