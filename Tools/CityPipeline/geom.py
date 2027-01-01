#!/usr/bin/env python3
"""Procedural mesh helpers and Unity OBJ emission (1 unit = 1 meter)."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Submesh / material slots used by building LOD meshes.
MAT_WALL = "wall"
MAT_TRIM = "trim"
MAT_GLASS = "glass"
MAT_METAL = "metal"
MAT_ROOF = "roof"
MAT_NEON = "neon"
MAT_SIGN = "sign"
MAT_INTERIOR = "interior"

BUILDING_SLOTS = [MAT_WALL, MAT_TRIM, MAT_GLASS, MAT_METAL, MAT_ROOF, MAT_NEON, MAT_SIGN]


def guid_for(path: str) -> str:
    return hashlib.md5(f"gabagool-city:{path}".encode()).hexdigest()


def write_model_meta(rel: str) -> str:
    guid = guid_for(rel)
    (ROOT / (rel + ".meta")).write_text(
        f"""fileFormatVersion: 2
guid: {guid}
ModelImporter:
  serializedVersion: 22200
  internalIDToNameTable: []
  externalObjects: {{}}
  materials:
    materialImportMode: 0
    materialName: 0
    materialSearch: 1
    materialLocation: 1
  animations:
    legacyGenerateAnimations: 4
    bakeSimulation: 0
    resampleCurves: 1
    optimizeGameObjects: 0
    removeConstantScaleCurves: 0
    motionNodeName: 
    animationImportErrors: 
    animationImportWarnings: 
    animationRetargetingWarnings: 
    animationDoRetargetingWarnings: 0
    importAnimatedCustomProperties: 0
    importConstraints: 0
    animationCompression: 1
    animationRotationError: 0.5
    animationPositionError: 0.5
    animationScaleError: 0.5
    animationWrapMode: 0
    extraExposedTransformPaths: []
    extraUserProperties: []
    clipAnimations: []
    isReadable: 1
  meshes:
    lODScreenPercentages: []
    globalScale: 1
    meshCompression: 1
    addColliders: 0
    useSRGBMaterialColor: 1
    sortHierarchyByName: 1
    importPhysicalCameras: 1
    importVisibility: 1
    importBlendShapes: 0
    importCameras: 0
    importLights: 0
    nodeNameCollisionStrategy: 1
    fileIdsGeneration: 2
    swapUVChannels: 0
    generateSecondaryUV: 1
    useFileUnits: 1
    keepQuads: 0
    weldVertices: 1
    bakeAxisConversion: 0
    preserveHierarchy: 0
    skinWeightsMode: 0
    maxBonesPerVertex: 4
    minBoneWeight: 0.001
    optimizeBones: 1
    meshOptimizationFlags: -1
    indexFormat: 0
    secondaryUVAngleDistortion: 8
    secondaryUVAreaDistortion: 15.000001
    secondaryUVHardAngle: 88
    secondaryUVMarginMethod: 1
    secondaryUVMinLightmapResolution: 40
    secondaryUVMinObjectScale: 1
    secondaryUVPackMargin: 4
    useFileScale: 1
    strictVertexDataChecks: 0
  tangentSpace:
    normalSmoothAngle: 60
    normalImportMode: 0
    tangentImportMode: 3
    normalCalculationMode: 4
    legacyComputeAllNormalsFromSmoothingGroupsWhenMeshHasBlendShapes: 0
    blendShapeNormalImportMode: 1
    normalSmoothingSource: 0
  referencedClips: []
  importAnimation: 0
  humanDescription:
    serializedVersion: 3
    human: []
    skeleton: []
    armTwist: 0.5
    foreArmTwist: 0.5
    upperLegTwist: 0.5
    legTwist: 0.5
    armStretch: 0.05
    legStretch: 0.05
    feetSpacing: 0
    globalScale: 1
    rootMotionBoneName: 
    hasTranslationDoF: 0
    hasExtraRoot: 0
    skeletonHasParents: 1
  lastHumanDescriptionAvatarSource: {{instanceID: 0}}
  autoGenerateAvatarMappingIfUnspecified: 1
  animationType: 0
  humanoidOversampling: 1
  avatarSetup: 0
  addHumanoidExtraRootOnlyWhenUsingAvatar: 1
  importBlendShapeDeformPercent: 1
  remapMaterialsIfMaterialImportModeIsNone: 0
  additionalBone: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
    )
    return guid


class MeshBuf:
    def __init__(self):
        self.groups: dict[str, dict] = {}

    def _g(self, mat: str) -> dict:
        if mat not in self.groups:
            self.groups[mat] = {"v": [], "n": [], "uv": [], "f": []}
        return self.groups[mat]

    def add_tri(self, mat, p0, p1, p2, n, uv0, uv1, uv2):
        g = self._g(mat)
        base = len(g["v"])
        g["v"].extend([p0, p1, p2])
        g["n"].extend([n, n, n])
        g["uv"].extend([uv0, uv1, uv2])
        g["f"].append((base, base + 1, base + 2))

    def add_quad(self, mat, p0, p1, p2, p3, n, uv_scale=1.0, uv_origin=(0.0, 0.0)):
        # UVs from world-scale edge lengths so 1 UV unit ~= uv_scale meters.
        def uv(p, origin_p, u_axis, v_axis):
            dx = (p[0] - origin_p[0], p[1] - origin_p[1], p[2] - origin_p[2])
            u = (dx[0] * u_axis[0] + dx[1] * u_axis[1] + dx[2] * u_axis[2]) / uv_scale
            v = (dx[0] * v_axis[0] + dx[1] * v_axis[1] + dx[2] * v_axis[2]) / uv_scale
            return (u + uv_origin[0], v + uv_origin[1])

        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2])
        l1 = math.sqrt(e1[0] ** 2 + e1[1] ** 2 + e1[2] ** 2) or 1.0
        l2 = math.sqrt(e2[0] ** 2 + e2[1] ** 2 + e2[2] ** 2) or 1.0
        u_axis = (e1[0] / l1, e1[1] / l1, e1[2] / l1)
        v_axis = (e2[0] / l2, e2[1] / l2, e2[2] / l2)
        uv0 = uv(p0, p0, u_axis, v_axis)
        uv1 = uv(p1, p0, u_axis, v_axis)
        uv2 = uv(p2, p0, u_axis, v_axis)
        uv3 = uv(p3, p0, u_axis, v_axis)
        self.add_tri(mat, p0, p1, p2, n, uv0, uv1, uv2)
        self.add_tri(mat, p0, p2, p3, n, uv0, uv2, uv3)

    def add_box(self, mat, cx, cy, cz, sx, sy, sz, uv_scale=2.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        y0, y1 = cy - hy, cy + hy
        z0, z1 = cz - hz, cz + hz
        # +Z
        self.add_quad(mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), uv_scale)
        # -Z
        self.add_quad(mat, (x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1), uv_scale)
        # +X
        self.add_quad(mat, (x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), uv_scale)
        # -X
        self.add_quad(mat, (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), uv_scale)
        # +Y
        self.add_quad(mat, (x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), uv_scale)
        # -Y
        self.add_quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), uv_scale)

    def add_cylinder(self, mat, cx, cy, cz, radius, height, segments=10, uv_scale=1.0):
        y0, y1 = cy, cy + height
        for i in range(segments):
            a0 = (i / segments) * math.tau
            a1 = ((i + 1) / segments) * math.tau
            x0, z0 = cx + math.cos(a0) * radius, cz + math.sin(a0) * radius
            x1, z1 = cx + math.cos(a1) * radius, cz + math.sin(a1) * radius
            nx = math.cos((a0 + a1) * 0.5)
            nz = math.sin((a0 + a1) * 0.5)
            self.add_quad(
                mat,
                (x0, y0, z0),
                (x1, y0, z1),
                (x1, y1, z1),
                (x0, y1, z0),
                (nx, 0, nz),
                uv_scale,
            )
        # caps
        for i in range(segments):
            a0 = (i / segments) * math.tau
            a1 = ((i + 1) / segments) * math.tau
            x0, z0 = cx + math.cos(a0) * radius, cz + math.sin(a0) * radius
            x1, z1 = cx + math.cos(a1) * radius, cz + math.sin(a1) * radius
            self.add_tri(mat, (cx, y1, cz), (x0, y1, z0), (x1, y1, z1), (0, 1, 0), (0.5, 0.5), (0, 0), (1, 0))
            self.add_tri(mat, (cx, y0, cz), (x1, y0, z1), (x0, y0, z0), (0, -1, 0), (0.5, 0.5), (1, 0), (0, 0))

    def tri_count(self) -> int:
        return sum(len(g["f"]) for g in self.groups.values())

    def write_obj(self, rel: str, slot_order: list[str] | None = None) -> str:
        return self.write_obj_compact(rel, slot_order)

    def write_obj_compact(self, rel: str, slot_order: list[str] | None = None) -> str:
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        order = slot_order or list(self.groups.keys())
        present = [s for s in order if s in self.groups and self.groups[s]["f"]]
        for extra in self.groups:
            if extra not in present and self.groups[extra]["f"]:
                present.append(extra)
        lines = ["# Gabagool city mesh, 1 unit = 1 meter, Y-up\n"]
        v_off = vt_off = vn_off = 1
        for mat in present:
            g = self.groups[mat]
            lines.append(f"g {mat}\n")
            lines.append(f"usemtl {mat}\n")
            vmap = {}
            nmap = {}
            uvmap = {}
            verts = []
            norms = []
            uvs = []
            faces = []
            for a, b, c in g["f"]:
                ids = []
                for idx in (a, b, c):
                    pk = (round(g["v"][idx][0], 4), round(g["v"][idx][1], 4), round(g["v"][idx][2], 4))
                    nk = (round(g["n"][idx][0], 4), round(g["n"][idx][1], 4), round(g["n"][idx][2], 4))
                    uk = (round(g["uv"][idx][0], 4), round(g["uv"][idx][1], 4))
                    if pk not in vmap:
                        vmap[pk] = len(verts)
                        verts.append(pk)
                    if nk not in nmap:
                        nmap[nk] = len(norms)
                        norms.append(nk)
                    if uk not in uvmap:
                        uvmap[uk] = len(uvs)
                        uvs.append(uk)
                    ids.append((vmap[pk] + v_off, uvmap[uk] + vt_off, nmap[nk] + vn_off))
                faces.append(ids)
            for p in verts:
                lines.append(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            for n in norms:
                lines.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
            for uv in uvs:
                lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}\n")
            for ids in faces:
                (a, b, c) = ids
                lines.append(f"f {a[0]}/{a[1]}/{a[2]} {b[0]}/{b[1]}/{b[2]} {c[0]}/{c[1]}/{c[2]}\n")
            v_off += len(verts)
            vt_off += len(uvs)
            vn_off += len(norms)
        path.write_text("".join(lines))
        return write_model_meta(rel)


def oriented_wall_quad(mesh: MeshBuf, mat, origin, u_axis, v_axis, u0, u1, v0, v1, normal, uv_scale=2.0, inset=0.0):
    ox, oy, oz = origin
    ux, uy, uz = u_axis
    vx, vy, vz = v_axis
    nx, ny, nz = normal
    ox += nx * inset
    oy += ny * inset
    oz += nz * inset

    def p(u, v):
        return (ox + ux * u + vx * v, oy + uy * u + vy * v, oz + uz * u + vz * v)

    # Outward winding: reverse so the lit face matches the supplied normal.
    mesh.add_quad(mat, p(u0, v0), p(u0, v1), p(u1, v1), p(u1, v0), normal, uv_scale)
