#!/usr/bin/env python3
"""Generate Fabio-bot-18 street-level PBR textures, materials, and metas."""

from __future__ import annotations

from materials import build_assets, write_script_meta, write_text_meta

SCRIPTS = {
    "Assets/_Project/City/Runtime/FabioBot18/FabioBot18MeshBuild.cs": 0,
    "Assets/_Project/City/Runtime/FabioBot18/FabioBot18Place.cs": 0,
    "Assets/_Project/City/Runtime/FabioBot18/FabioBot18StreetLevelDresser.cs": -90,
}


def main() -> None:
    build_assets()
    for rel, order in SCRIPTS.items():
        write_script_meta(rel, order)
    write_text_meta("Assets/_Project/City/FabioBot18/README.md")
    print("Fabio-bot-18 street-level assets written")


if __name__ == "__main__":
    main()
