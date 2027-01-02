#!/usr/bin/env python3
"""Generate LA interior ambience YAML, configs, prefabs, and .meta GUIDs."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[6]
AMB = ROOT / "Assets/_Project/Interiors/LA/Ambience"

CUBE = 10202
CYLINDER = 10206
MAT = {
    "steel": "3d22717291cd4a04ba49910e9d95ae69",
    "chrome": "9560b870c32c975428781104bdcb62e9",
    "neon": "d93b3379345fdd54791b19eca03d4669",
    "gold": "f51040a47ca924f46b2637ced6c4f72e",
    "slot": "a1ae80b3c9570394194f3d673b42866d",
    "floor": "cd0d898d898c9e84bb57bc26f37ab012",
    "wall": "ea3d54ed9233a504484e1be8816d0b23",
}

ROLE = {
    "Teller": 0,
    "Bartender": 1,
    "DJ": 2,
    "Cook": 3,
    "Cashier": 4,
    "Clerk": 5,
    "Guard": 6,
    "Worker": 7,
    "Patron": 8,
    "Dealer": 9,
    "PitBoss": 10,
    "CageCashier": 11,
    "Showgirl": 12,
    "Performer": 13,
    "Officiant": 14,
    "PawnBroker": 15,
    "BuffetAttendant": 16,
}

CASINO_SHOTS = [
    "GabagoolVegasAudio/sfx/casino/slot_win_jingle",
    "GabagoolVegasAudio/sfx/casino/slot_win_jingle_02",
    "GabagoolVegasAudio/sfx/casino/casino_chips",
    "GabagoolVegasAudio/sfx/casino/slot_coin_payout",
    "GabagoolVegasAudio/sfx/casino/coins_drop",
    "GabagoolVegasAudio/sfx/casino/slot_spin",
]


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-la-int-7:{path}".encode()).hexdigest()


def write_meta(path: Path, kind: str) -> str:
    rel = path.relative_to(ROOT).as_posix()
    guid = guid_for(rel)
    meta = Path(str(path) + ".meta")
    if kind == "folder":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "folderAsset: yes\n"
            "DefaultImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "script":
        body = f"fileFormatVersion: 2\nguid: {guid}\n"
    elif kind == "prefab":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "PrefabImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    elif kind == "text":
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "TextScriptImporter:\n"
            "  externalObjects: {}\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    else:
        body = (
            "fileFormatVersion: 2\n"
            f"guid: {guid}\n"
            "NativeFormatImporter:\n"
            "  externalObjects: {}\n"
            "  mainObjectFileID: 11400000\n"
            "  userData: \n"
            "  assetBundleName: \n"
            "  assetBundleVariant: \n"
        )
    meta.write_text(body)
    return guid


def ensure_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    write_meta(path, "folder")


def script_guid(name: str) -> str:
    return guid_for(f"Assets/_Project/Interiors/LA/Ambience/{name}")


def slot(role: str, u: float, v: float) -> dict:
    return {"role": ROLE[role], "u": u, "v": v, "yaw": 0.0, "salt": ROLE[role] * 31 + int(u * 100)}


LAYOUTS = {
    "Bank": {
        "S": [slot("Teller", 0.32, 0.78), slot("Guard", 0.18, 0.38), slot("Clerk", 0.70, 0.74), slot("Patron", 0.28, 0.52), slot("Patron", 0.74, 0.50)],
        "M": [slot("Teller", 0.32, 0.78), slot("Guard", 0.18, 0.38), slot("Clerk", 0.70, 0.74), slot("Patron", 0.28, 0.52), slot("Patron", 0.74, 0.50), slot("Teller", 0.42, 0.80), slot("Teller", 0.58, 0.80), slot("Patron", 0.22, 0.58), slot("Patron", 0.78, 0.56)],
        "L": [slot("Teller", 0.32, 0.78), slot("Guard", 0.18, 0.38), slot("Clerk", 0.70, 0.74), slot("Patron", 0.28, 0.52), slot("Patron", 0.74, 0.50), slot("Teller", 0.42, 0.80), slot("Teller", 0.58, 0.80), slot("Patron", 0.22, 0.58), slot("Patron", 0.78, 0.56), slot("Clerk", 0.18, 0.70), slot("Guard", 0.82, 0.36), slot("Patron", 0.30, 0.44), slot("Patron", 0.70, 0.42), slot("Patron", 0.24, 0.64)],
        "bed": "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop",
        "accent": "",
        "shot": "GabagoolVegasAudio/sfx/casino/cash_register",
        "neon": (0.85, 0.75, 0.35),
        "fan": 1, "neonOn": 0, "reg": 1, "vol": 0.22,
    },
    "SyndicateBackroom": {
        "S": [slot("Guard", 0.20, 0.40), slot("Clerk", 0.70, 0.76), slot("Patron", 0.30, 0.58), slot("Patron", 0.72, 0.54)],
        "M": [slot("Guard", 0.20, 0.40), slot("Clerk", 0.70, 0.76), slot("Patron", 0.30, 0.58), slot("Patron", 0.72, 0.54), slot("Guard", 0.80, 0.38), slot("Patron", 0.26, 0.48)],
        "L": [slot("Guard", 0.20, 0.40), slot("Clerk", 0.70, 0.76), slot("Patron", 0.30, 0.58), slot("Patron", 0.72, 0.54), slot("Guard", 0.80, 0.38), slot("Patron", 0.26, 0.48), slot("Worker", 0.18, 0.72), slot("Patron", 0.76, 0.62), slot("Patron", 0.34, 0.66)],
        "bed": "GabagoolAudio/Music/jazz_lounge",
        "accent": "",
        "shot": "",
        "neon": (0.75, 0.12, 0.12),
        "fan": 1, "neonOn": 1, "reg": 0, "vol": 0.16,
    },
    "Nightclub": {
        "S": [slot("DJ", 0.50, 0.86), slot("Bartender", 0.22, 0.70), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.52), slot("Patron", 0.72, 0.50)],
        "M": [slot("DJ", 0.50, 0.86), slot("Bartender", 0.22, 0.70), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.52), slot("Patron", 0.72, 0.50), slot("Bartender", 0.78, 0.70), slot("Patron", 0.24, 0.60), slot("Patron", 0.76, 0.58), slot("Patron", 0.34, 0.44)],
        "L": [slot("DJ", 0.50, 0.86), slot("Bartender", 0.22, 0.70), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.52), slot("Patron", 0.72, 0.50), slot("Bartender", 0.78, 0.70), slot("Patron", 0.24, 0.60), slot("Patron", 0.76, 0.58), slot("Patron", 0.34, 0.44), slot("Guard", 0.82, 0.34), slot("Worker", 0.16, 0.74), slot("Patron", 0.68, 0.42), slot("Patron", 0.28, 0.68), slot("Patron", 0.74, 0.66), slot("Patron", 0.40, 0.56)],
        "bed": "GabagoolVegasAudio/pack2/casino_crowd_ambience_loop",
        "accent": "GabagoolAudio/Music/crowded_pub",
        "shot": "",
        "neon": (0.95, 0.15, 0.75),
        "fan": 1, "neonOn": 1, "reg": 0, "vol": 0.22,
    },
    "Bar": {
        "S": [slot("Bartender", 0.24, 0.74), slot("Guard", 0.18, 0.36), slot("Patron", 0.32, 0.52), slot("Patron", 0.70, 0.50)],
        "M": [slot("Bartender", 0.24, 0.74), slot("Guard", 0.18, 0.36), slot("Patron", 0.32, 0.52), slot("Patron", 0.70, 0.50), slot("Bartender", 0.76, 0.74), slot("Cashier", 0.62, 0.80), slot("Patron", 0.28, 0.60), slot("Patron", 0.74, 0.58)],
        "L": [slot("Bartender", 0.24, 0.74), slot("Guard", 0.18, 0.36), slot("Patron", 0.32, 0.52), slot("Patron", 0.70, 0.50), slot("Bartender", 0.76, 0.74), slot("Cashier", 0.62, 0.80), slot("Patron", 0.28, 0.60), slot("Patron", 0.74, 0.58), slot("Worker", 0.16, 0.70), slot("Patron", 0.36, 0.44), slot("Patron", 0.68, 0.42), slot("Patron", 0.22, 0.64), slot("Patron", 0.80, 0.62)],
        "bed": "GabagoolAudio/Music/crowded_pub",
        "accent": "GabagoolAudio/Music/jazz_lounge",
        "shot": "GabagoolVegasAudio/sfx/casino/cash_register",
        "neon": (1.0, 0.55, 0.15),
        "fan": 1, "neonOn": 1, "reg": 1, "vol": 0.22,
    },
    "Restaurant": {
        "S": [slot("Cook", 0.22, 0.82), slot("Cashier", 0.70, 0.76), slot("Patron", 0.30, 0.50), slot("Patron", 0.72, 0.48)],
        "M": [slot("Cook", 0.22, 0.82), slot("Cashier", 0.70, 0.76), slot("Patron", 0.30, 0.50), slot("Patron", 0.72, 0.48), slot("Cook", 0.34, 0.84), slot("Worker", 0.78, 0.70), slot("Patron", 0.26, 0.60), slot("Patron", 0.74, 0.58)],
        "L": [slot("Cook", 0.22, 0.82), slot("Cashier", 0.70, 0.76), slot("Patron", 0.30, 0.50), slot("Patron", 0.72, 0.48), slot("Cook", 0.34, 0.84), slot("Worker", 0.78, 0.70), slot("Patron", 0.26, 0.60), slot("Patron", 0.74, 0.58), slot("Clerk", 0.18, 0.68), slot("Patron", 0.32, 0.40), slot("Patron", 0.68, 0.38), slot("Patron", 0.24, 0.66), slot("Patron", 0.78, 0.64)],
        "bed": "GabagoolVegasAudio/pack2/grill_sizzle_loop",
        "accent": "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop",
        "shot": "GabagoolVegasAudio/sfx/casino/cash_register",
        "neon": (1.0, 0.35, 0.2),
        "fan": 1, "neonOn": 1, "reg": 1, "vol": 0.22,
    },
    "Retail": {
        "S": [slot("Cashier", 0.30, 0.78), slot("Clerk", 0.70, 0.74), slot("Patron", 0.28, 0.50), slot("Patron", 0.72, 0.48)],
        "M": [slot("Cashier", 0.30, 0.78), slot("Clerk", 0.70, 0.74), slot("Patron", 0.28, 0.50), slot("Patron", 0.72, 0.48), slot("Cashier", 0.42, 0.80), slot("Guard", 0.18, 0.36), slot("Patron", 0.24, 0.60), slot("Patron", 0.76, 0.58)],
        "L": [slot("Cashier", 0.30, 0.78), slot("Clerk", 0.70, 0.74), slot("Patron", 0.28, 0.50), slot("Patron", 0.72, 0.48), slot("Cashier", 0.42, 0.80), slot("Guard", 0.18, 0.36), slot("Patron", 0.24, 0.60), slot("Patron", 0.76, 0.58), slot("Worker", 0.18, 0.70), slot("Patron", 0.32, 0.42), slot("Patron", 0.68, 0.40), slot("Patron", 0.22, 0.64), slot("Patron", 0.78, 0.62)],
        "bed": "GabagoolVegasAudio/sfx/casino/casino_floor_ambience_loop",
        "accent": "",
        "shot": "GabagoolVegasAudio/sfx/casino/cash_register",
        "neon": (0.2, 0.85, 0.95),
        "fan": 1, "neonOn": 1, "reg": 1, "vol": 0.22,
    },
    "Office": {
        "S": [slot("Clerk", 0.28, 0.74), slot("Clerk", 0.72, 0.74), slot("Patron", 0.30, 0.50)],
        "M": [slot("Clerk", 0.28, 0.74), slot("Clerk", 0.72, 0.74), slot("Patron", 0.30, 0.50), slot("Clerk", 0.22, 0.60), slot("Clerk", 0.78, 0.60), slot("Patron", 0.70, 0.48)],
        "L": [slot("Clerk", 0.28, 0.74), slot("Clerk", 0.72, 0.74), slot("Patron", 0.30, 0.50), slot("Clerk", 0.22, 0.60), slot("Clerk", 0.78, 0.60), slot("Patron", 0.70, 0.48), slot("Guard", 0.18, 0.36), slot("Clerk", 0.30, 0.82), slot("Clerk", 0.70, 0.82), slot("Patron", 0.26, 0.44), slot("Patron", 0.74, 0.42)],
        "bed": "GabagoolVegasAudio/sfx/city/pedestrian_street_ambience_loop",
        "accent": "",
        "shot": "",
        "neon": (0.85, 0.75, 0.35),
        "fan": 1, "neonOn": 0, "reg": 0, "vol": 0.10,
    },
    "Warehouse": {
        "S": [slot("Worker", 0.24, 0.70), slot("Worker", 0.76, 0.68), slot("Guard", 0.18, 0.36)],
        "M": [slot("Worker", 0.24, 0.70), slot("Worker", 0.76, 0.68), slot("Guard", 0.18, 0.36), slot("Worker", 0.30, 0.82), slot("Clerk", 0.70, 0.78), slot("Patron", 0.74, 0.48)],
        "L": [slot("Worker", 0.24, 0.70), slot("Worker", 0.76, 0.68), slot("Guard", 0.18, 0.36), slot("Worker", 0.30, 0.82), slot("Clerk", 0.70, 0.78), slot("Patron", 0.74, 0.48), slot("Worker", 0.20, 0.56), slot("Worker", 0.80, 0.54), slot("Guard", 0.82, 0.34), slot("Patron", 0.28, 0.44)],
        "bed": "GabagoolVegasAudio/sfx/city/car_traffic_loop",
        "accent": "",
        "shot": "GabagoolVegasAudio/pack2/fridge_door_open",
        "neon": (0.9, 0.85, 0.4),
        "fan": 1, "neonOn": 0, "reg": 1, "vol": 0.08,
    },
    "SupplyHub": {
        "S": [slot("Clerk", 0.28, 0.76), slot("Worker", 0.74, 0.72), slot("Cashier", 0.62, 0.80), slot("Patron", 0.30, 0.50)],
        "M": [slot("Clerk", 0.28, 0.76), slot("Worker", 0.74, 0.72), slot("Cashier", 0.62, 0.80), slot("Patron", 0.30, 0.50), slot("Worker", 0.20, 0.62), slot("Patron", 0.72, 0.48), slot("Patron", 0.26, 0.58)],
        "L": [slot("Clerk", 0.28, 0.76), slot("Worker", 0.74, 0.72), slot("Cashier", 0.62, 0.80), slot("Patron", 0.30, 0.50), slot("Worker", 0.20, 0.62), slot("Patron", 0.72, 0.48), slot("Patron", 0.26, 0.58), slot("Guard", 0.18, 0.36), slot("Worker", 0.80, 0.60), slot("Patron", 0.34, 0.42), slot("Patron", 0.70, 0.40)],
        "bed": "GabagoolVegasAudio/sfx/casino/casino_floor_ambience_loop",
        "accent": "",
        "shot": "GabagoolVegasAudio/pack2/pack2_cash_register",
        "neon": (0.2, 0.85, 0.95),
        "fan": 1, "neonOn": 0, "reg": 1, "vol": 0.12,
    },
    "Casino": {
        "S": [slot("Dealer", 0.28, 0.72), slot("CageCashier", 0.72, 0.78), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.50), slot("Patron", 0.70, 0.48)],
        "M": [slot("Dealer", 0.28, 0.72), slot("CageCashier", 0.72, 0.78), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.50), slot("Patron", 0.70, 0.48), slot("Dealer", 0.42, 0.74), slot("PitBoss", 0.78, 0.62), slot("Showgirl", 0.22, 0.58), slot("Patron", 0.24, 0.44), slot("Patron", 0.76, 0.42)],
        "L": [slot("Dealer", 0.28, 0.72), slot("CageCashier", 0.72, 0.78), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.50), slot("Patron", 0.70, 0.48), slot("Dealer", 0.42, 0.74), slot("PitBoss", 0.78, 0.62), slot("Showgirl", 0.22, 0.58), slot("Patron", 0.24, 0.44), slot("Patron", 0.76, 0.42), slot("Dealer", 0.34, 0.82), slot("Dealer", 0.58, 0.82), slot("CageCashier", 0.82, 0.76), slot("Guard", 0.82, 0.34), slot("Performer", 0.18, 0.68), slot("Patron", 0.32, 0.38), slot("Patron", 0.68, 0.36), slot("Patron", 0.26, 0.60), slot("Patron", 0.74, 0.58)],
        "bed": "GabagoolVegasAudio/sfx/casino/casino_floor_ambience_loop",
        "accent": "GabagoolVegasAudio/sfx/casino/slot_reels_loop",
        "shot": "GabagoolVegasAudio/sfx/casino/casino_chips",
        "floor": CASINO_SHOTS,
        "casino": 1,
        "neon": (1.0, 0.82, 0.2),
        "fan": 1, "neonOn": 1, "reg": 1, "vol": 0.24,
    },
    "Showroom": {
        "S": [slot("Performer", 0.50, 0.84), slot("Showgirl", 0.28, 0.78), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.50), slot("Patron", 0.70, 0.48)],
        "M": [slot("Performer", 0.50, 0.84), slot("Showgirl", 0.28, 0.78), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.50), slot("Patron", 0.70, 0.48), slot("Showgirl", 0.72, 0.78), slot("DJ", 0.78, 0.70), slot("Patron", 0.24, 0.58), slot("Patron", 0.76, 0.56)],
        "L": [slot("Performer", 0.50, 0.84), slot("Showgirl", 0.28, 0.78), slot("Guard", 0.18, 0.36), slot("Patron", 0.30, 0.50), slot("Patron", 0.70, 0.48), slot("Showgirl", 0.72, 0.78), slot("DJ", 0.78, 0.70), slot("Patron", 0.24, 0.58), slot("Patron", 0.76, 0.56), slot("Performer", 0.42, 0.86), slot("Showgirl", 0.58, 0.86), slot("Guard", 0.82, 0.34), slot("Patron", 0.32, 0.40), slot("Patron", 0.68, 0.38), slot("Patron", 0.22, 0.64), slot("Patron", 0.78, 0.62)],
        "bed": "GabagoolVegasAudio/pack2/casino_crowd_ambience_loop",
        "accent": "GabagoolAudio/Music/jazz_lounge",
        "shot": "",
        "neon": (0.95, 0.2, 0.55),
        "fan": 1, "neonOn": 1, "reg": 0, "vol": 0.22,
    },
    "Buffet": {
        "S": [slot("BuffetAttendant", 0.26, 0.76), slot("Cook", 0.74, 0.82), slot("Cashier", 0.70, 0.70), slot("Patron", 0.30, 0.50), slot("Patron", 0.72, 0.48)],
        "M": [slot("BuffetAttendant", 0.26, 0.76), slot("Cook", 0.74, 0.82), slot("Cashier", 0.70, 0.70), slot("Patron", 0.30, 0.50), slot("Patron", 0.72, 0.48), slot("BuffetAttendant", 0.40, 0.78), slot("Worker", 0.20, 0.64), slot("Patron", 0.26, 0.58), slot("Patron", 0.74, 0.56)],
        "L": [slot("BuffetAttendant", 0.26, 0.76), slot("Cook", 0.74, 0.82), slot("Cashier", 0.70, 0.70), slot("Patron", 0.30, 0.50), slot("Patron", 0.72, 0.48), slot("BuffetAttendant", 0.40, 0.78), slot("Worker", 0.20, 0.64), slot("Patron", 0.26, 0.58), slot("Patron", 0.74, 0.56), slot("Cook", 0.34, 0.84), slot("BuffetAttendant", 0.60, 0.78), slot("Patron", 0.32, 0.40), slot("Patron", 0.68, 0.38), slot("Patron", 0.22, 0.64), slot("Patron", 0.78, 0.62)],
        "bed": "GabagoolVegasAudio/pack2/grill_sizzle_loop",
        "accent": "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop",
        "shot": "GabagoolVegasAudio/sfx/casino/cash_register",
        "neon": (1.0, 0.55, 0.18),
        "fan": 1, "neonOn": 1, "reg": 1, "vol": 0.22,
    },
    "WeddingChapel": {
        "S": [slot("Officiant", 0.50, 0.82), slot("Clerk", 0.72, 0.70), slot("Patron", 0.32, 0.52), slot("Patron", 0.68, 0.50)],
        "M": [slot("Officiant", 0.50, 0.82), slot("Clerk", 0.72, 0.70), slot("Patron", 0.32, 0.52), slot("Patron", 0.68, 0.50), slot("Performer", 0.24, 0.74), slot("Patron", 0.28, 0.42), slot("Patron", 0.72, 0.40)],
        "L": [slot("Officiant", 0.50, 0.82), slot("Clerk", 0.72, 0.70), slot("Patron", 0.32, 0.52), slot("Patron", 0.68, 0.50), slot("Performer", 0.24, 0.74), slot("Patron", 0.28, 0.42), slot("Patron", 0.72, 0.40), slot("Guard", 0.18, 0.36), slot("Clerk", 0.22, 0.68), slot("Patron", 0.36, 0.60), slot("Patron", 0.64, 0.58), slot("Patron", 0.30, 0.34), slot("Patron", 0.70, 0.32)],
        "bed": "GabagoolAudio/Music/jazz_lounge",
        "accent": "",
        "shot": "",
        "neon": (0.95, 0.85, 0.7),
        "fan": 1, "neonOn": 0, "reg": 0, "vol": 0.14,
    },
    "PawnShop": {
        "S": [slot("PawnBroker", 0.30, 0.78), slot("Cashier", 0.70, 0.76), slot("Guard", 0.18, 0.36), slot("Patron", 0.28, 0.50), slot("Patron", 0.72, 0.48)],
        "M": [slot("PawnBroker", 0.30, 0.78), slot("Cashier", 0.70, 0.76), slot("Guard", 0.18, 0.36), slot("Patron", 0.28, 0.50), slot("Patron", 0.72, 0.48), slot("PawnBroker", 0.42, 0.80), slot("Clerk", 0.78, 0.64), slot("Patron", 0.24, 0.58), slot("Patron", 0.76, 0.56)],
        "L": [slot("PawnBroker", 0.30, 0.78), slot("Cashier", 0.70, 0.76), slot("Guard", 0.18, 0.36), slot("Patron", 0.28, 0.50), slot("Patron", 0.72, 0.48), slot("PawnBroker", 0.42, 0.80), slot("Clerk", 0.78, 0.64), slot("Patron", 0.24, 0.58), slot("Patron", 0.76, 0.56), slot("Worker", 0.18, 0.70), slot("Guard", 0.82, 0.34), slot("Patron", 0.32, 0.40), slot("Patron", 0.68, 0.38), slot("Patron", 0.22, 0.64)],
        "bed": "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop",
        "accent": "",
        "shot": "GabagoolVegasAudio/sfx/casino/cash_register",
        "neon": (0.95, 0.75, 0.2),
        "fan": 1, "neonOn": 1, "reg": 1, "vol": 0.22,
    },
}


def floor_yaml(shots) -> str:
    if not shots:
        return "  floorOneShots: []"
    return "  floorOneShots:\n" + "\n".join(f"  - {s}" for s in shots)


def slots_yaml(slots: list[dict]) -> str:
    lines = []
    for s in slots:
        lines.append(f"  - role: {s['role']}")
        lines.append(f"    uv: {{x: {s['u']}, y: {s['v']}}}")
        lines.append(f"    yawOffset: {s['yaw']}")
        lines.append(f"    seedSalt: {s['salt']}")
    return "\n".join(lines)


def write_config(path: Path, category: str, guid_script: str) -> None:
    data = LAYOUTS[category]
    neon = data["neon"]
    body = f"""%YAML 1.1
%TAG !u! tag:unity3d.com,2011:
--- !u!114 &11400000
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: 0}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {guid_script}, type: 3}}
  m_Name: {path.stem}
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.LAInteriorAmbienceConfig
  categoryName: {category}
  slotsS:
{slots_yaml(data['S'])}
  slotsM:
{slots_yaml(data['M'])}
  slotsL:
{slots_yaml(data['L'])}
  ambienceResource: {data['bed']}
  accentResource: {data['accent']}
  oneShotResource: {data['shot']}
{floor_yaml(data.get('floor'))}
  ambienceVolume: {data['vol']}
  accentVolume: 0.12
  casinoFloor: {data.get('casino', 0)}
  spawnCeilingFan: {data['fan']}
  spawnNeon: {data['neonOn']}
  spawnRegister: {data['reg']}
  neonColor: {{r: {neon[0]}, g: {neon[1]}, b: {neon[2]}, a: 1}}
  maxBodiesS: 5
  maxBodiesM: 9
  maxBodiesL: 16
"""
    path.write_text(body)
    write_meta(path, "asset")


class Prefab:
    def __init__(self, name: str):
        self.name = name
        self.next_id = 200001
        self.chunks: list[str] = []
        self.root_tr = None
        self.root_go = None

    def _id(self) -> int:
        value = self.next_id
        self.next_id += 1
        return value

    def add_go(self, name: str, comps: list[int], static: int = 0) -> int:
        go = self._id()
        comp_lines = "\n".join(f"  - component: {{fileID: {c}}}" for c in comps)
        self.chunks.append(
            f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
{comp_lines}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: {static}
  m_IsActive: 1
"""
        )
        return go

    def add_tr(self, go: int, parent_tr: int | None, children: list[int], pos, rot=(0, 0, 0, 1), scale=(1, 1, 1)) -> int:
        tr = self._id()
        child_lines = "\n".join(f"  - {{fileID: {c}}}" for c in children) if children else ""
        children_block = f"  m_Children:\n{child_lines}" if children else "  m_Children: []"
        father = parent_tr if parent_tr is not None else 0
        self.chunks.append(
            f"""--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: {rot[0]}, y: {rot[1]}, z: {rot[2]}, w: {rot[3]}}}
  m_LocalPosition: {{x: {pos[0]}, y: {pos[1]}, z: {pos[2]}}}
  m_LocalScale: {{x: {scale[0]}, y: {scale[1]}, z: {scale[2]}}}
  m_ConstrainProportionsScale: 0
{children_block}
  m_Father: {{fileID: {father}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
        )
        return tr

    def add_mesh(self, go: int, mesh: int, mat: str) -> tuple[int, int]:
        mf = self._id()
        mr = self._id()
        self.chunks.append(
            f"""--- !u!33 &{mf}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Mesh: {{fileID: {mesh}, guid: 0000000000000000e000000000000000, type: 0}}
"""
        )
        self.chunks.append(
            f"""--- !u!23 &{mr}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_CastShadows: 0
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_RayTraceProcedural: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
  - {{fileID: 2100000, guid: {mat}, type: 2}}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 1
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
"""
        )
        return mf, mr

    def add_mb(self, go: int, script_guid: str, class_id: str, fields: str) -> int:
        mb = self._id()
        self.chunks.append(
            f"""--- !u!114 &{mb}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {script_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.{class_id}
{fields}
"""
        )
        return mb

    def dump(self) -> str:
        return "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n" + "".join(self.chunks)


def write_staff_prefab(path: Path, staff_guid: str) -> None:
    p = Prefab("LAInterior_StaffPoint")
    go = p._id()
    tr = p._id()
    mb = p._id()
    p.chunks.append(
        f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mb}}}
  m_Layer: 0
  m_Name: LAInterior_StaffPoint
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
"""
    )
    p.chunks.append(
        f"""--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
    )
    p.chunks.append(
        f"""--- !u!114 &{mb}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {staff_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.LAInteriorStaffPoint
  role: 5
  seedSalt: 0
  spawnBody: 1
  faceIntoRoom: 1
  lookTarget: {{fileID: 0}}
"""
    )
    path.write_text(p.dump())
    write_meta(path, "prefab")


def prim_node(p: Prefab, name: str, mesh: int, mat: str, pos, scale, static: int = 127):
    go = p._id()
    tr = p._id()
    mf = p._id()
    mr = p._id()
    return {"name": name, "go": go, "tr": tr, "mf": mf, "mr": mr, "mesh": mesh, "mat": mat, "pos": pos, "scale": scale, "static": static}


def emit_prim(p: Prefab, node, parent_tr: int):
    p.chunks.append(
        f"""--- !u!1 &{node['go']}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {node['tr']}}}
  - component: {{fileID: {node['mf']}}}
  - component: {{fileID: {node['mr']}}}
  m_Layer: 0
  m_Name: {node['name']}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: {node['static']}
  m_IsActive: 1
"""
    )
    p.chunks.append(
        f"""--- !u!4 &{node['tr']}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {node['go']}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {node['pos'][0]}, y: {node['pos'][1]}, z: {node['pos'][2]}}}
  m_LocalScale: {{x: {node['scale'][0]}, y: {node['scale'][1]}, z: {node['scale'][2]}}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {parent_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
    )
    p.chunks.append(
        f"""--- !u!33 &{node['mf']}
MeshFilter:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {node['go']}}}
  m_Mesh: {{fileID: {node['mesh']}, guid: 0000000000000000e000000000000000, type: 0}}
"""
    )
    p.chunks.append(
        f"""--- !u!23 &{node['mr']}
MeshRenderer:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {node['go']}}}
  m_Enabled: 1
  m_CastShadows: 0
  m_ReceiveShadows: 1
  m_DynamicOccludee: 1
  m_StaticShadowCaster: 0
  m_MotionVectors: 1
  m_LightProbeUsage: 1
  m_ReflectionProbeUsage: 1
  m_RayTracingMode: 2
  m_RayTraceProcedural: 0
  m_RenderingLayerMask: 1
  m_RendererPriority: 0
  m_Materials:
  - {{fileID: 2100000, guid: {node['mat']}, type: 2}}
  m_StaticBatchInfo:
    firstSubMesh: 0
    subMeshCount: 0
  m_StaticBatchRoot: {{fileID: 0}}
  m_ProbeAnchor: {{fileID: 0}}
  m_LightProbeVolumeOverride: {{fileID: 0}}
  m_ScaleInLightmap: 1
  m_ReceiveGI: 1
  m_PreserveUVs: 1
  m_IgnoreNormalsForChartDetection: 0
  m_ImportantGI: 0
  m_StitchLightmapSeams: 1
  m_SelectedEditorRenderState: 3
  m_MinimumChartSize: 4
  m_AutoUVMaxDistance: 0.5
  m_AutoUVMaxAngle: 89
  m_LightmapParameters: {{fileID: 0}}
  m_SortingLayerID: 0
  m_SortingLayer: 0
  m_SortingOrder: 0
  m_AdditionalVertexStreams: {{fileID: 0}}
"""
    )


def write_simple_prop(path: Path, name: str, kind: int, anim_guid: str, parts: list[dict], extra_fields: str) -> None:
    p = Prefab(name)
    root_go = p._id()
    root_tr = p._id()
    anim = p._id()
    child_trs = []
    built = []
    for part in parts:
        node = prim_node(p, part["name"], part["mesh"], part["mat"], part["pos"], part["scale"], part.get("static", 0))
        built.append(node)
        child_trs.append(node["tr"])

    child_lines = "\n".join(f"  - {{fileID: {c}}}" for c in child_trs)
    p.chunks.append(
        f"""--- !u!1 &{root_go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {root_tr}}}
  - component: {{fileID: {anim}}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
"""
    )
    p.chunks.append(
        f"""--- !u!4 &{root_tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
{child_lines}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
    )
    for node in built:
        emit_prim(p, node, root_tr)

    spin = built[0]["tr"] if built else 0
    neon = built[0]["mr"] if built else 0
    drawer = built[-1]["tr"] if built else 0
    fields = f"""  kind: {kind}
  spinTarget: {{fileID: {spin if kind == 0 else 0}}}
  neonTargets:
  - {{fileID: {neon if kind == 1 else 0}}}
  drawer: {{fileID: {drawer if kind == 2 else 0}}}
  fanRpm: 78
  neonColor: {{r: 1, g: 0.22, b: 0.55, a: 1}}
  neonIntensity: 4.8
  registerInterval: 8.5
{extra_fields}"""
    p.chunks.append(
        f"""--- !u!114 &{anim}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {anim_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.LAInteriorPropAnimator
{fields}
"""
    )
    path.write_text(p.dump())
    write_meta(path, "prefab")


def write_fixture(path: Path, tag_guid: str, staff_guid: str) -> None:
    # Door at origin, +Z into 10x14 room. Staff sit off the center walk path.
    points = [
        ("Staff_Bartender_0", 1, -2.6, 10.3),
        ("Staff_Guard_1", 6, -3.2, 5.3),
        ("Staff_Patron_2", 8, -1.8, 7.3),
        ("Staff_Patron_3", 8, 2.0, 7.0),
        ("Staff_Bartender_4", 1, 2.6, 10.3),
        ("Staff_Cashier_5", 4, 1.2, 11.2),
        ("Staff_Patron_6", 8, -2.2, 8.4),
        ("Staff_Patron_7", 8, 2.4, 8.1),
    ]
    p = Prefab("LAInterior_AmbienceFixture_M")
    root_go = p._id()
    root_tr = p._id()
    tag = p._id()
    socket_go = p._id()
    socket_tr = p._id()
    floor = prim_node(p, "Floor", CUBE, MAT["floor"], (0, -0.05, 7), (10, 0.1, 14), 127)
    ceil = prim_node(p, "Ceiling", CUBE, MAT["wall"], (0, 3.6, 7), (10, 0.08, 14), 127)
    wall_l = prim_node(p, "WallL", CUBE, MAT["wall"], (-5, 1.8, 7), (0.12, 3.6, 14), 127)
    wall_r = prim_node(p, "WallR", CUBE, MAT["wall"], (5, 1.8, 7), (0.12, 3.6, 14), 127)
    wall_b = prim_node(p, "WallBack", CUBE, MAT["wall"], (0, 1.8, 14), (10, 3.6, 0.12), 127)
    staff_nodes = []
    for name, role, x, z in points:
        go = p._id()
        tr = p._id()
        mb = p._id()
        staff_nodes.append((name, role, x, z, go, tr, mb))

    children = [socket_tr, floor["tr"], ceil["tr"], wall_l["tr"], wall_r["tr"], wall_b["tr"]] + [n[5] for n in staff_nodes]
    child_lines = "\n".join(f"  - {{fileID: {c}}}" for c in children)
    p.chunks.append(
        f"""--- !u!1 &{root_go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {root_tr}}}
  - component: {{fileID: {tag}}}
  m_Layer: 0
  m_Name: LAInterior_AmbienceFixture_M
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
"""
    )
    p.chunks.append(
        f"""--- !u!4 &{root_tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children:
{child_lines}
  m_Father: {{fileID: 0}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
    )
    p.chunks.append(
        f"""--- !u!114 &{tag}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {root_go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {tag_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.LAInteriorAmbienceTag
  categoryName: Bar
  sizeName: M
  footprint: {{x: 10, y: 3.6, z: 14}}
  seed: 17
"""
    )
    p.chunks.append(
        f"""--- !u!1 &{socket_go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {socket_tr}}}
  m_Layer: 0
  m_Name: DoorSocket
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
"""
    )
    p.chunks.append(
        f"""--- !u!4 &{socket_tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {socket_go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: 0, y: 0, z: 0}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {root_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
    )
    for node in (floor, ceil, wall_l, wall_r, wall_b):
        emit_prim(p, node, root_tr)
    for name, role, x, z, go, tr, mb in staff_nodes:
        p.chunks.append(
            f"""--- !u!1 &{go}
GameObject:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  serializedVersion: 6
  m_Component:
  - component: {{fileID: {tr}}}
  - component: {{fileID: {mb}}}
  m_Layer: 0
  m_Name: {name}
  m_TagString: Untagged
  m_Icon: {{fileID: 0}}
  m_NavMeshLayer: 0
  m_StaticEditorFlags: 0
  m_IsActive: 1
"""
        )
        p.chunks.append(
            f"""--- !u!4 &{tr}
Transform:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  serializedVersion: 2
  m_LocalRotation: {{x: 0, y: 0, z: 0, w: 1}}
  m_LocalPosition: {{x: {x}, y: 0, z: {z}}}
  m_LocalScale: {{x: 1, y: 1, z: 1}}
  m_ConstrainProportionsScale: 0
  m_Children: []
  m_Father: {{fileID: {root_tr}}}
  m_LocalEulerAnglesHint: {{x: 0, y: 0, z: 0}}
"""
        )
        p.chunks.append(
            f"""--- !u!114 &{mb}
MonoBehaviour:
  m_ObjectHideFlags: 0
  m_CorrespondingSourceObject: {{fileID: 0}}
  m_PrefabInstance: {{fileID: 0}}
  m_PrefabAsset: {{fileID: 0}}
  m_GameObject: {{fileID: {go}}}
  m_Enabled: 1
  m_EditorHideFlags: 0
  m_Script: {{fileID: 11500000, guid: {staff_guid}, type: 3}}
  m_Name: 
  m_EditorClassIdentifier: Assembly-CSharp::Gabagool.Interiors.LA.LAInteriorStaffPoint
  role: {role}
  seedSalt: {role * 17}
  spawnBody: 1
  faceIntoRoom: 1
  lookTarget: {{fileID: 0}}
"""
        )
    path.write_text(p.dump())
    write_meta(path, "prefab")


def main() -> None:
    folders = [
        AMB,
        AMB / "Runtime",
        AMB / "Editor",
        AMB / "Configs",
        AMB / "Prefabs",
        AMB / "Fixtures",
        AMB / "Resources",
        AMB / "Resources" / "LAInteriorAmbience",
        AMB / "Docs",
        AMB / "Tools",
        AMB / "Materials",
    ]
    for folder in folders:
        ensure_folder(folder)

    for cs in list((AMB / "Runtime").glob("*.cs")) + list((AMB / "Editor").glob("*.cs")):
        write_meta(cs, "script")

    config_guid = script_guid("Runtime/LAInteriorAmbienceConfig.cs")
    staff_guid = script_guid("Runtime/LAInteriorStaffPoint.cs")
    anim_guid = script_guid("Runtime/LAInteriorPropAnimator.cs")
    tag_guid = script_guid("Runtime/LAInteriorAmbienceTag.cs")

    for category in LAYOUTS:
        write_config(AMB / "Configs" / f"LAInteriorAmbience_{category}.asset", category, config_guid)
        write_config(AMB / "Resources" / "LAInteriorAmbience" / f"{category}.asset", category, config_guid)

    write_staff_prefab(AMB / "Prefabs" / "LAInterior_StaffPoint.prefab", staff_guid)
    write_simple_prop(
        AMB / "Prefabs" / "LAInterior_CeilingFan.prefab",
        "LAInterior_CeilingFan",
        0,
        anim_guid,
        [
            {"name": "Hub", "mesh": CYLINDER, "mat": MAT["chrome"], "pos": (0, 0, 0), "scale": (0.16, 0.04, 0.16), "static": 127},
            {"name": "Blade0", "mesh": CUBE, "mat": MAT["steel"], "pos": (0.42, 0, 0), "scale": (0.72, 0.02, 0.12), "static": 0},
            {"name": "Blade1", "mesh": CUBE, "mat": MAT["steel"], "pos": (-0.42, 0, 0), "scale": (0.72, 0.02, 0.12), "static": 0},
            {"name": "Blade2", "mesh": CUBE, "mat": MAT["steel"], "pos": (0, 0, 0.42), "scale": (0.12, 0.02, 0.72), "static": 0},
            {"name": "Blade3", "mesh": CUBE, "mat": MAT["steel"], "pos": (0, 0, -0.42), "scale": (0.12, 0.02, 0.72), "static": 0},
        ],
        "",
    )
    write_simple_prop(
        AMB / "Prefabs" / "LAInterior_NeonFlicker.prefab",
        "LAInterior_NeonFlicker",
        1,
        anim_guid,
        [
            {"name": "Tube", "mesh": CUBE, "mat": MAT["neon"], "pos": (0, 0, 0), "scale": (1.6, 0.08, 0.08), "static": 0},
            {"name": "Housing", "mesh": CUBE, "mat": MAT["steel"], "pos": (0, 0, 0.04), "scale": (1.7, 0.14, 0.04), "static": 127},
        ],
        "",
    )
    write_simple_prop(
        AMB / "Prefabs" / "LAInterior_Register.prefab",
        "LAInterior_Register",
        2,
        anim_guid,
        [
            {"name": "Body", "mesh": CUBE, "mat": MAT["slot"], "pos": (0, 0, 0), "scale": (0.42, 0.22, 0.34), "static": 127},
            {"name": "Keys", "mesh": CUBE, "mat": MAT["gold"], "pos": (0, 0.12, -0.04), "scale": (0.34, 0.04, 0.18), "static": 127},
            {"name": "Drawer", "mesh": CUBE, "mat": MAT["chrome"], "pos": (0, -0.08, -0.16), "scale": (0.38, 0.08, 0.18), "static": 0},
        ],
        "",
    )
    write_fixture(AMB / "Fixtures" / "LAInterior_AmbienceFixture_M.prefab", tag_guid, staff_guid)

    for extra in [
        AMB / "Docs" / "AMBIENCE.md",
        AMB / "Docs" / "CREDITS.md",
        AMB / "Docs" / "KOTA_DIFFS.md",
        AMB / "Tools" / "generate_ambience.py",
        AMB / "Tools" / "validate_ambience.py",
    ]:
        if extra.exists():
            write_meta(extra, "text")

    print("Generated LA interior ambience assets under", AMB)


if __name__ == "__main__":
    main()
