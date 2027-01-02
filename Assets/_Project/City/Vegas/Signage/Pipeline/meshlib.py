#!/usr/bin/env python3
"""Procedural mesh kit for Vegas neon and signage. Meters, +Y up, +Z forward."""

from __future__ import annotations

import math
import struct
from pathlib import Path


class MeshBuf:
    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.faces: list[tuple[int, tuple[int, int, int]]] = []

    @property
    def tris(self) -> int:
        return len(self.faces)

    def add_tri(self, mat: int, a, b, c, uva=(0.0, 0.0), uvb=(1.0, 0.0), uvc=(1.0, 1.0)) -> None:
        i = len(self.verts)
        self.verts.extend((a, b, c))
        self.uvs.extend((uva, uvb, uvc))
        self.faces.append((mat, (i + 1, i + 2, i + 3)))

    def add_quad(self, mat: int, a, b, c, d, uv_scale: float = 1.0, unit_uv: bool = False, uv_rect=None) -> None:
        # Housing uses world-meter UVs. Face/LED/atlas panels use 0-1 UVs.
        if uv_rect is not None:
            u0, v0, u1, v1 = uv_rect
            self.add_tri(mat, a, b, c, (u0, v0), (u1, v0), (u1, v1))
            self.add_tri(mat, a, c, d, (u0, v0), (u1, v1), (u0, v1))
            return
        if unit_uv:
            self.add_tri(mat, a, b, c, (0.0, 0.0), (1.0, 0.0), (1.0, 1.0))
            self.add_tri(mat, a, c, d, (0.0, 0.0), (1.0, 1.0), (0.0, 1.0))
            return
        ux = math.dist(a, b) * uv_scale
        uy = math.dist(a, d) * uv_scale
        self.add_tri(mat, a, b, c, (0.0, 0.0), (ux, 0.0), (ux, uy))
        self.add_tri(mat, a, c, d, (0.0, 0.0), (ux, uy), (0.0, uy))

    def add_box(self, mat: int, cx, cy, cz, sx, sy, sz, uv_scale: float = 1.0, unit_uv: bool = False, uv_rect=None) -> None:
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        p000 = (cx - hx, cy - hy, cz - hz)
        p001 = (cx - hx, cy - hy, cz + hz)
        p010 = (cx - hx, cy + hy, cz - hz)
        p011 = (cx - hx, cy + hy, cz + hz)
        p100 = (cx + hx, cy - hy, cz - hz)
        p101 = (cx + hx, cy - hy, cz + hz)
        p110 = (cx + hx, cy + hy, cz - hz)
        p111 = (cx + hx, cy + hy, cz + hz)
        self.add_quad(mat, p001, p101, p111, p011, uv_scale, unit_uv, uv_rect)  # +Z
        self.add_quad(mat, p100, p000, p010, p110, uv_scale, unit_uv, uv_rect)  # -Z
        self.add_quad(mat, p101, p100, p110, p111, uv_scale, unit_uv, uv_rect)  # +X
        self.add_quad(mat, p000, p001, p011, p010, uv_scale, unit_uv, uv_rect)  # -X
        self.add_quad(mat, p010, p011, p111, p110, uv_scale, unit_uv, uv_rect)  # +Y
        self.add_quad(mat, p000, p100, p101, p001, uv_scale, unit_uv, uv_rect)  # -Y

    def add_cylinder(
        self,
        mat: int,
        cx,
        cy,
        cz,
        radius: float,
        height: float,
        segs: int,
        cap: bool = True,
        uv_scale: float = 1.0,
    ) -> None:
        segs = max(6, segs)
        y0, y1 = cy, cy + height
        ring0 = []
        ring1 = []
        for i in range(segs):
            a = (i / segs) * math.tau
            x = cx + math.cos(a) * radius
            z = cz + math.sin(a) * radius
            ring0.append((x, y0, z))
            ring1.append((x, y1, z))
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(mat, ring0[i], ring0[j], ring1[j], ring1[i], uv_scale)
        if cap:
            top = (cx, y1, cz)
            bot = (cx, y0, cz)
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(mat, top, ring1[i], ring1[j])
                self.add_tri(mat, bot, ring0[j], ring0[i])

    def add_tube_x(self, mat: int, x0, x1, y, z, radius: float, segs: int = 8) -> None:
        self._add_tube(mat, (x0, y, z), (x1, y, z), radius, segs)

    def add_tube_y(self, mat: int, x, y0, y1, z, radius: float, segs: int = 8) -> None:
        self._add_tube(mat, (x, y0, z), (x, y1, z), radius, segs)

    def add_tube_z(self, mat: int, x, y, z0, z1, radius: float, segs: int = 8) -> None:
        self._add_tube(mat, (x, y, z0), (x, y, z1), radius, segs)

    def _add_tube(self, mat: int, a, b, radius: float, segs: int) -> None:
        ax, ay, az = a
        bx, by, bz = b
        dx, dy, dz = bx - ax, by - ay, bz - az
        length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        dx, dy, dz = dx / length, dy / length, dz / length
        if abs(dy) < 0.9:
            px, py, pz = -dz, 0.0, dx
        else:
            px, py, pz = 1.0, 0.0, 0.0
        plen = math.sqrt(px * px + py * py + pz * pz) or 1.0
        px, py, pz = px / plen, py / plen, pz / plen
        qx = dy * pz - dz * py
        qy = dz * px - dx * pz
        qz = dx * py - dy * px
        ring_a = []
        ring_b = []
        for i in range(segs):
            ang = (i / segs) * math.tau
            ox = (px * math.cos(ang) + qx * math.sin(ang)) * radius
            oy = (py * math.cos(ang) + qy * math.sin(ang)) * radius
            oz = (pz * math.cos(ang) + qz * math.sin(ang)) * radius
            ring_a.append((ax + ox, ay + oy, az + oz))
            ring_b.append((bx + ox, by + oy, bz + oz))
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(mat, ring_a[i], ring_a[j], ring_b[j], ring_b[i])

    def add_neon_frame(self, mat: int, cx, cy, cz, sx, sy, radius: float = 0.035, segs: int = 8) -> None:
        hx, hy = sx * 0.5, sy * 0.5
        z = cz
        self.add_tube_x(mat, cx - hx, cx + hx, cy + hy, z, radius, segs)
        self.add_tube_x(mat, cx - hx, cx + hx, cy - hy, z, radius, segs)
        self.add_tube_y(mat, cx - hx, cy - hy, cy + hy, z, radius, segs)
        self.add_tube_y(mat, cx + hx, cy - hy, cy + hy, z, radius, segs)

    def add_impostor(self, mat: int, width: float, height: float, y0: float = 0.0) -> None:
        hw = width * 0.5
        self.add_quad(
            mat,
            (-hw, y0, 0.0),
            (hw, y0, 0.0),
            (hw, y0 + height, 0.0),
            (-hw, y0 + height, 0.0),
        )
        self.add_quad(
            mat,
            (hw, y0, 0.0),
            (-hw, y0, 0.0),
            (-hw, y0 + height, 0.0),
            (hw, y0 + height, 0.0),
        )

    def grouped_faces(self):
        return sorted(self.faces, key=lambda item: item[0])

    def used_materials(self) -> list[int]:
        used = []
        seen = set()
        for mat, _ in self.grouped_faces():
            if mat not in seen:
                used.append(mat)
                seen.add(mat)
        return used

    def write_obj(self, path: Path) -> None:
        lines = [f"# {path.name}", "o " + path.stem]
        for v in self.verts:
            lines.append(f"v {v[0]:.5f} {v[1]:.5f} {v[2]:.5f}")
        for uv in self.uvs:
            lines.append(f"vt {uv[0]:.5f} {uv[1]:.5f}")
        current = None
        for mat, (a, b, c) in self.faces:
            if mat != current:
                lines.append(f"usemtl mat_{mat}")
                current = mat
            lines.append(f"f {a}/{a} {b}/{b} {c}/{c}")
        path.write_text("\n".join(lines) + "\n")

    def write_asset(self, path: Path) -> None:
        faces = self.grouped_faces()
        positions = []
        normals = []
        uvs = []
        submeshes = []
        indices = []
        for mat in self.used_materials():
            start = len(indices)
            first_vertex = len(positions)
            for face_mat, (ia, ib, ic) in faces:
                if face_mat != mat:
                    continue
                tri = [self.verts[ia - 1], self.verts[ib - 1], self.verts[ic - 1]]
                uvtri = [self.uvs[ia - 1], self.uvs[ib - 1], self.uvs[ic - 1]]
                ax, ay, az = tri[0]
                bx, by, bz = tri[1]
                cx, cy, cz = tri[2]
                nx = (by - ay) * (cz - az) - (bz - az) * (cy - ay)
                ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az)
                nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                n = (nx / length, ny / length, nz / length)
                base = len(positions)
                for p, uv in zip(tri, uvtri):
                    positions.append(p)
                    normals.append(n)
                    uvs.append(uv)
                    indices.append(base)
                    base += 1
            count = len(indices) - start
            submeshes.append((start, count, first_vertex, len(positions) - first_vertex, mat))

        vertex_count = len(positions)
        index_format = 1 if vertex_count > 65000 else 0
        if index_format == 0:
            index_bytes = b"".join(struct.pack("<H", i) for i in indices)
        else:
            index_bytes = b"".join(struct.pack("<I", i) for i in indices)

        vertex_bytes = bytearray()
        for i in range(vertex_count):
            px, py, pz = positions[i]
            nx, ny, nz = normals[i]
            vertex_bytes += struct.pack(
                "<ffffffffffff", px, py, pz, nx, ny, nz, 1.0, 0.0, 0.0, 1.0, uvs[i][0], uvs[i][1]
            )

        xs = [p[0] for p in positions] or [0.0]
        ys = [p[1] for p in positions] or [0.0]
        zs = [p[2] for p in positions] or [0.0]
        cx, cy, cz = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5
        ex, ey, ez = (max(xs) - min(xs)) * 0.5, (max(ys) - min(ys)) * 0.5, (max(zs) - min(zs)) * 0.5

        sub_yaml = []
        for start, count, first_vertex, vcount, _mat in submeshes:
            sl = positions[first_vertex : first_vertex + vcount]
            sxs = [p[0] for p in sl]
            sys = [p[1] for p in sl]
            szs = [p[2] for p in sl]
            scx = (min(sxs) + max(sxs)) * 0.5
            scy = (min(sys) + max(sys)) * 0.5
            scz = (min(szs) + max(szs)) * 0.5
            sex = (max(sxs) - min(sxs)) * 0.5
            sey = (max(sys) - min(sys)) * 0.5
            sez = (max(szs) - min(szs)) * 0.5
            first_byte = start * (2 if index_format == 0 else 4)
            sub_yaml.append(
                "  - serializedVersion: 2\n"
                f"    firstByte: {first_byte}\n"
                f"    indexCount: {count}\n"
                "    topology: 0\n"
                "    baseVertex: 0\n"
                f"    firstVertex: {first_vertex}\n"
                f"    vertexCount: {vcount}\n"
                "    localAABB:\n"
                f"      m_Center: {{x: {scx:.5f}, y: {scy:.5f}, z: {scz:.5f}}}\n"
                f"      m_Extent: {{x: {sex:.5f}, y: {sey:.5f}, z: {sez:.5f}}}"
            )

        empty_channel = "    - stream: 0\n      offset: 0\n      format: 0\n      dimension: 0"
        channels = [
            "    - stream: 0\n      offset: 0\n      format: 0\n      dimension: 3",
            "    - stream: 0\n      offset: 12\n      format: 0\n      dimension: 3",
            empty_channel,
            "    - stream: 0\n      offset: 24\n      format: 0\n      dimension: 4",
            "    - stream: 0\n      offset: 40\n      format: 0\n      dimension: 2",
        ] + [empty_channel] * 9

        path.write_text(
            "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
            "--- !u!43 &4300000\n"
            "Mesh:\n"
            "  m_ObjectHideFlags: 0\n"
            "  m_CorrespondingSourceObject: {fileID: 0}\n"
            "  m_PrefabInstance: {fileID: 0}\n"
            "  m_PrefabAsset: {fileID: 0}\n"
            f"  m_Name: {path.stem}\n"
            "  serializedVersion: 11\n"
            "  m_SubMeshes:\n"
            + "\n".join(sub_yaml)
            + "\n"
            "  m_Shapes:\n"
            "    vertices: []\n"
            "    shapes: []\n"
            "    channels: []\n"
            "    fullWeights: []\n"
            "  m_BindPose: []\n"
            "  m_BoneNameHashes: \n"
            "  m_RootBoneNameHash: 0\n"
            "  m_BonesAABB: []\n"
            "  m_VariableBoneCountWeights:\n"
            "    m_Data: \n"
            "  m_MeshCompression: 0\n"
            "  m_IsReadable: 0\n"
            "  m_KeepVertices: 0\n"
            "  m_KeepIndices: 0\n"
            f"  m_IndexFormat: {index_format}\n"
            f"  m_IndexBuffer: {index_bytes.hex()}\n"
            "  m_VertexData:\n"
            "    serializedVersion: 3\n"
            f"    m_VertexCount: {vertex_count}\n"
            "    m_Channels:\n"
            + "\n".join(channels)
            + "\n"
            f"    m_DataSize: {len(vertex_bytes)}\n"
            f"    _typelessdata: {vertex_bytes.hex()}\n"
            "  m_CompressedMesh:\n"
            "    m_Vertices:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_UV:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Normals:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Tangents:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Weights:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_NormalSigns:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_TangentSigns:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_FloatColors:\n"
            "      m_NumItems: 0\n"
            "      m_Range: 0\n"
            "      m_Start: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_BoneIndices:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_Triangles:\n"
            "      m_NumItems: 0\n"
            "      m_Data: \n"
            "      m_BitSize: 0\n"
            "    m_UVInfo: 0\n"
            "  m_LocalAABB:\n"
            f"    m_Center: {{x: {cx:.5f}, y: {cy:.5f}, z: {cz:.5f}}}\n"
            f"    m_Extent: {{x: {ex:.5f}, y: {ey:.5f}, z: {ez:.5f}}}\n"
            "  m_MeshUsageFlags: 0\n"
            "  m_CookingOptions: 30\n"
            "  m_BakedConvexCollisionMesh: \n"
            "  m_BakedTriangleCollisionMesh: \n"
            "  m_MeshMetrics[0]: 1\n"
            "  m_MeshMetrics[1]: 1\n"
            "  m_MeshOptimizationFlags: 1\n"
            "  m_StreamData:\n"
            "    serializedVersion: 2\n"
            "    offset: 0\n"
            "    size: 0\n"
            "    path: \n"
        )
