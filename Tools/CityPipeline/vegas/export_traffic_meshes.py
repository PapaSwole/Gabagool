#!/usr/bin/env python3
"""Export Quaternius car and traffic FBX meshes for the Ring 1 static dresser.

Writes compact little-endian mesh blobs under
Assets/StreamingAssets/GabagoolCity/Traffic/. Requires Blender.
"""

from __future__ import annotations

import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Assets/StreamingAssets/GabagoolCity/Traffic"
BLENDER = os.environ.get("BLENDER", "blender")

EXPORTS = [
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_Cars/FBX/NormalCar1.fbx",
        "dst": "car_normal1.bytes",
        "scale": 1.0,
    },
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_Cars/FBX/NormalCar2.fbx",
        "dst": "car_normal2.bytes",
        "scale": 1.0,
    },
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_Cars/FBX/SUV.fbx",
        "dst": "car_suv.bytes",
        "scale": 1.0,
    },
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_Cars/FBX/Taxi.fbx",
        "dst": "car_taxi.bytes",
        "scale": 1.0,
    },
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_PublicTransport/FBX/TrafficCone.fbx",
        "dst": "traffic_cone.bytes",
        "scale": 0.58,
    },
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_ModularStreets/FBX/TrafficLight.fbx",
        "dst": "traffic_light.bytes",
        "scale": 4.0,
    },
    {
        "src": "Assets/_Project/Art/ThirdParty/Quaternius_ModularStreets/FBX/Sign_Stop.fbx",
        "dst": "stop_sign.bytes",
        "scale": 4.0,
    },
]

BLENDER_SCRIPT = r'''
import bpy
import json
import struct
import sys
from mathutils import Vector

src, dst, scale = sys.argv[sys.argv.index("--") + 1 :]
scale = float(scale)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)

# Join evaluated world-space meshes, convert Blender Z-up to Unity Y-up.
depsgraph = bpy.context.evaluated_depsgraph_get()
buckets = {}
min_y = 1e9
cx = cz = 0.0
count = 0

for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mesh.transform(obj.matrix_world)
    mesh.calc_loop_triangles()
    try:
        mesh.calc_normals_split()
    except Exception:
        pass
    uv_layer = mesh.uv_layers.active.data if mesh.uv_layers else None
    for tri in mesh.loop_triangles:
        mat_name = "Grey"
        if obj.material_slots and tri.material_index < len(obj.material_slots):
            mat = obj.material_slots[tri.material_index].material
            if mat:
                mat_name = mat.name
        bucket = buckets.setdefault(mat_name, {"v": [], "n": [], "i": [], "map": {}})
        tri_idx = []
        for loop_index in tri.loops:
            loop = mesh.loops[loop_index]
            vert = mesh.vertices[loop.vertex_index]
            # Blender (x, y, z) -> Unity (x, z, y); flip winding after the swap.
            px = vert.co.x * scale
            py = vert.co.z * scale
            pz = vert.co.y * scale
            n = loop.normal
            nx, ny, nz = n.x, n.z, n.y
            key = (round(px, 5), round(py, 5), round(pz, 5), round(nx, 4), round(ny, 4), round(nz, 4))
            idx = bucket["map"].get(key)
            if idx is None:
                idx = len(bucket["v"]) // 3
                bucket["map"][key] = idx
                bucket["v"].extend((px, py, pz))
                bucket["n"].extend((nx, ny, nz))
                min_y = min(min_y, py)
                cx += px
                cz += pz
                count += 1
            tri_idx.append(idx)
        bucket["i"].extend((tri_idx[0], tri_idx[2], tri_idx[1]))
    eval_obj.to_mesh_clear()

if count == 0:
    raise SystemExit("no mesh data in " + src)

cx /= count
cz /= count
# Recenter XZ and sit the mesh on Y=0.
for bucket in buckets.values():
    verts = bucket["v"]
    for i in range(0, len(verts), 3):
        verts[i] -= cx
        verts[i + 1] -= min_y
        verts[i + 2] -= cz

def write_str(fh, text):
    raw = text.encode("utf-8")
    fh.write(struct.pack("<H", len(raw)))
    fh.write(raw)

with open(dst, "wb") as fh:
    fh.write(b"GTRF")
    fh.write(struct.pack("<I", 1))
    names = sorted(buckets)
    fh.write(struct.pack("<I", len(names)))
    for name in names:
        bucket = buckets[name]
        write_str(fh, name)
        vcount = len(bucket["v"]) // 3
        icount = len(bucket["i"])
        fh.write(struct.pack("<II", vcount, icount))
        fh.write(struct.pack("<" + "f" * len(bucket["v"]), *bucket["v"]))
        fh.write(struct.pack("<" + "f" * len(bucket["n"]), *bucket["n"]))
        fh.write(struct.pack("<" + "I" * icount, *bucket["i"]))

print("wrote", dst, "submeshes", len(names), "verts", count)
'''


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    script_path = Path("/tmp/gabagool_export_traffic_mesh.py")
    script_path.write_text(BLENDER_SCRIPT)
    for item in EXPORTS:
        src = ROOT / item["src"]
        dst = OUT / item["dst"]
        if not src.exists() or src.stat().st_size < 200:
            raise SystemExit(f"missing FBX (git lfs pull?): {src}")
        cmd = [
            BLENDER,
            "--background",
            "--python",
            str(script_path),
            "--",
            str(src),
            str(dst),
            str(item["scale"]),
        ]
        print(" ".join(cmd))
        subprocess.check_call(cmd)
        print(f"  {dst.relative_to(ROOT)} {dst.stat().st_size} bytes")


if __name__ == "__main__":
    main()
