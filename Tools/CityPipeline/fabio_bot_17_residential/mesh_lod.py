#!/usr/bin/env python3
"""Low-poly residential LOD triangle budgets used by the slice validator."""

from __future__ import annotations


def _box_tris() -> int:
    return 12


def spanish_tris(width: float, depth: float, height: float, lod: int) -> int:
    stories = 1 if height < 5.4 else 2
    cols = 2 if lod == 2 else (3 if lod == 1 else max(2, min(4, int(width / 3.2))))
    tris = _box_tris()  # stucco body
    tris += 8  # hip roof
    if lod <= 1:
        tris += _box_tris()  # ridge
        tris += _box_tris()  # base grime
    if lod == 0:
        tris += 4 * _box_tris()  # courtyard walls
        tris += _box_tris()  # courtyard pad
        tris += 5 * _box_tris()  # arch voussoirs
        tris += 2 * _box_tris()  # porch columns
        tris += _box_tris()  # door
        tris += _box_tris()  # eave grime
    faces = 4
    windows = faces * cols * stories
    if lod == 2:
        windows = faces * 2
        tris += windows * 2  # glass quads
    elif lod == 1:
        tris += windows * 2
        tris += windows * _box_tris()  # sills
    else:
        tris += windows * 2
        tris += windows * 4 * 2  # frames
        tris += windows * _box_tris()  # sills
        tris += windows * 2  # sill grime
    return tris


def midcentury_tris(width: float, depth: float, height: float, lod: int) -> int:
    stories = 1 if height < 5.2 else 2
    cols = 2 if lod == 2 else (3 if lod == 1 else max(2, min(5, int(width / 2.8))))
    tris = _box_tris()  # lower volume
    tris += _box_tris()  # cantilevered upper / roof slab
    tris += _box_tris()  # eave slab
    if lod <= 1:
        tris += _box_tris()  # base grime
        tris += _box_tris()  # carport slab
    if lod == 0:
        tris += 2 * _box_tris()  # carport posts
        tris += _box_tris()  # door
        tris += _box_tris()  # roof-line grime
    windows = 2 * cols * stories
    if lod == 2:
        tris += 4 * 2
    elif lod == 1:
        tris += windows * 2
        tris += windows * _box_tris()
    else:
        tris += windows * 2
        tris += windows * 3 * _box_tris()  # aluminum mullions
        tris += windows * 2
    return tris


def lod_tris(style: str, width: float, depth: float, height: float) -> list[int]:
    fn = midcentury_tris if style == "midcentury" else spanish_tris
    return [fn(width, depth, height, lod) for lod in (0, 1, 2)]
