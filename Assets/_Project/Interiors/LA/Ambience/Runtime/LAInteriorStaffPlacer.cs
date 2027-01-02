using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Places staff and patron points from a category config, then nudges any
    /// candidate that lands in a door clear zone or 1.2 m walk path.
    /// </summary>
    public static class LAInteriorStaffPlacer
    {
        public const string RootName = "LAInteriorAmbience";

        public static Transform EnsureRoot(Transform kitRoot)
        {
            if (kitRoot == null)
                return null;
            Transform existing = kitRoot.Find(RootName);
            if (existing != null)
                return existing;
            var go = new GameObject(RootName);
            go.transform.SetParent(kitRoot, false);
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            return go.transform;
        }

        public static int PlaceOnKit(GameObject kitRoot, LAInteriorAmbienceConfig config, bool replaceExisting)
        {
            if (kitRoot == null)
                return 0;

            if (config == null)
                config = LAInteriorAmbienceConfig.Load(LAInteriorCoreBridge.ResolveCategoryName(kitRoot));
            if (config == null)
                config = LAInteriorAmbienceDefaults.CreateRuntime(LAInteriorCoreBridge.ResolveCategoryName(kitRoot));

            Transform ambience = EnsureRoot(kitRoot.transform);
            if (replaceExisting)
                ClearGenerated(ambience);

            LAInteriorStaffPoint[] existing = kitRoot.GetComponentsInChildren<LAInteriorStaffPoint>(true);
            if (!replaceExisting && existing != null && existing.Length > 0)
            {
                RelocateIllegalPoints(kitRoot.transform, existing);
                EnsureDressing(kitRoot, config, ambience);
                LAInteriorAmbienceLighting.Ensure(ambience, LAInteriorClearance.EstimateFloorBounds(kitRoot.transform), config.categoryName);
                return existing.Length;
            }

            string sizeName = LAInteriorCoreBridge.ResolveSizeName(kitRoot);
            LAInteriorStaffSlot[] slots = config.SlotsForSize(sizeName);
            Bounds floor = LAInteriorClearance.EstimateFloorBounds(kitRoot.transform);
            List<LAInteriorClearance.Volume> forbidden = LAInteriorClearance.BuildForbidden(kitRoot.transform, floor);
            List<LAInteriorClearance.DoorFrame> doors = LAInteriorClearance.CollectDoors(kitRoot.transform);
            LAInteriorClearance.DoorFrame main = doors.Count > 0 ? doors[0] : default;
            for (int i = 0; i < doors.Count; i++)
            {
                if (doors[i].isMain)
                {
                    main = doors[i];
                    break;
                }
            }

            int placed = 0;
            int cap = config.MaxBodies(sizeName);
            for (int i = 0; i < slots.Length && placed < cap; i++)
            {
                LAInteriorStaffSlot slot = slots[i];
                if (slot == null)
                    continue;

                Vector3 world = UvToWorld(slot.uv, main, floor, kitRoot.transform);
                Transform counter = LAInteriorCoreBridge.FindCounter(kitRoot.transform);
                if (counter != null && IsCounterRole(slot.role))
                {
                    Vector3 behind = counter.position + LAInteriorClearance.Flatten(counter.forward) * 0.85f;
                    behind += LAInteriorClearance.Flatten(counter.right) * ((slot.uv.x - 0.5f) * 1.6f);
                    behind.y = kitRoot.transform.position.y;
                    world = behind;
                }
                world = LAInteriorClearance.NudgeToClear(world, forbidden, floor, kitRoot.transform);
                if (LAInteriorClearance.IsForbidden(world, forbidden))
                    continue;

                var pointGo = new GameObject("Staff_" + slot.role + "_" + placed);
                pointGo.transform.SetParent(ambience, true);
                pointGo.transform.position = world;
                Vector3 look = main.position - world;
                look.y = 0f;
                if (slot.role != LAInteriorStaffRole.Patron && slot.role != LAInteriorStaffRole.Guard)
                    look = -look;
                if (look.sqrMagnitude < 0.001f)
                    look = main.inward;
                pointGo.transform.rotation = Quaternion.LookRotation(look.normalized, Vector3.up) *
                                             Quaternion.Euler(0f, slot.yawOffset, 0f);

                var point = pointGo.AddComponent<LAInteriorStaffPoint>();
                point.role = slot.role;
                point.seedSalt = slot.seedSalt != 0 ? slot.seedSalt : (i + 1) * 17;
                placed++;
            }

            EnsureDressing(kitRoot, config, ambience);
            Bounds litFloor = LAInteriorClearance.EstimateFloorBounds(kitRoot.transform);
            LAInteriorAmbienceLighting.Ensure(ambience, litFloor, config.categoryName);
            return placed;
        }

        public static void RelocateIllegalPoints(Transform kitRoot, LAInteriorStaffPoint[] points)
        {
            if (kitRoot == null || points == null)
                return;
            Bounds floor = LAInteriorClearance.EstimateFloorBounds(kitRoot);
            List<LAInteriorClearance.Volume> forbidden = LAInteriorClearance.BuildForbidden(kitRoot, floor);
            for (int i = 0; i < points.Length; i++)
            {
                LAInteriorStaffPoint point = points[i];
                if (point == null)
                    continue;
                Vector3 world = point.transform.position;
                if (!LAInteriorClearance.IsForbidden(world, forbidden) &&
                    LAInteriorClearance.InsideFloor(world, floor, 0.4f))
                    continue;
                point.transform.position = LAInteriorClearance.NudgeToClear(world, forbidden, floor, kitRoot);
            }
        }

        public static bool ValidatePoints(Transform kitRoot, out string error)
        {
            error = null;
            if (kitRoot == null)
            {
                error = "missing kit root";
                return false;
            }

            Bounds floor = LAInteriorClearance.EstimateFloorBounds(kitRoot);
            List<LAInteriorClearance.Volume> forbidden = LAInteriorClearance.BuildForbidden(kitRoot, floor);
            LAInteriorStaffPoint[] points = kitRoot.GetComponentsInChildren<LAInteriorStaffPoint>(true);
            for (int i = 0; i < points.Length; i++)
            {
                if (points[i] == null)
                    continue;
                if (LAInteriorClearance.IsForbidden(points[i].transform.position, forbidden))
                {
                    error = points[i].name + " sits in a door clear zone or walk path";
                    return false;
                }
            }

            return true;
        }

        private static bool IsCounterRole(LAInteriorStaffRole role)
        {
            switch (role)
            {
                case LAInteriorStaffRole.Teller:
                case LAInteriorStaffRole.Bartender:
                case LAInteriorStaffRole.Cashier:
                case LAInteriorStaffRole.Clerk:
                case LAInteriorStaffRole.Dealer:
                case LAInteriorStaffRole.PitBoss:
                case LAInteriorStaffRole.CageCashier:
                case LAInteriorStaffRole.PawnBroker:
                case LAInteriorStaffRole.BuffetAttendant:
                case LAInteriorStaffRole.Officiant:
                    return true;
                default:
                    return false;
            }
        }

        private static void EnsureDressing(GameObject kitRoot, LAInteriorAmbienceConfig config, Transform ambience)
        {
            if (ambience.GetComponentInChildren<LAInteriorAmbientEmitter>(true) == null)
            {
                var audioGo = new GameObject("AmbientEmitter");
                audioGo.transform.SetParent(ambience, false);
                audioGo.transform.localPosition = new Vector3(0f, 1.6f, LAInteriorCoreBridge.ResolveFootprint(kitRoot.transform).z * 0.45f);
                var emitter = audioGo.AddComponent<LAInteriorAmbientEmitter>();
                emitter.Configure(config);
            }

            Bounds floor = LAInteriorClearance.EstimateFloorBounds(kitRoot.transform);
            List<LAInteriorClearance.Volume> forbidden = LAInteriorClearance.BuildForbidden(kitRoot.transform, floor);

            if (config.spawnCeilingFan && ambience.Find("CeilingFan") == null)
            {
                GameObject fan = LAInteriorPropFactory.BuildCeilingFan(ambience);
                Vector3 pos = floor.center;
                pos.y = kitRoot.transform.position.y + LAInteriorClearance.CeilingHeight - 0.18f;
                fan.transform.position = pos;
            }

            if (config.spawnNeon && ambience.Find("NeonFlicker") == null)
            {
                GameObject neon = LAInteriorPropFactory.BuildNeon(ambience, config.neonColor);
                Vector3 pos = floor.center + LAInteriorClearance.Flatten(kitRoot.transform.right) * (floor.extents.x * 0.55f);
                pos.y = kitRoot.transform.position.y + 2.35f;
                neon.transform.position = pos;
                neon.transform.rotation = Quaternion.LookRotation(-LAInteriorClearance.Flatten(kitRoot.transform.right), Vector3.up);
            }

            if (config.spawnRegister && ambience.Find("Register") == null)
            {
                GameObject register = LAInteriorPropFactory.BuildRegister(ambience);
                Vector3 pos = UvToWorld(new Vector2(0.62f, 0.78f), FirstDoor(kitRoot.transform), floor, kitRoot.transform);
                pos = LAInteriorClearance.NudgeToClear(pos, forbidden, floor, kitRoot.transform);
                pos.y = kitRoot.transform.position.y + 0.95f;
                register.transform.position = pos;
            }
        }

        private static LAInteriorClearance.DoorFrame FirstDoor(Transform kitRoot)
        {
            List<LAInteriorClearance.DoorFrame> doors = LAInteriorClearance.CollectDoors(kitRoot);
            for (int i = 0; i < doors.Count; i++)
            {
                if (doors[i].isMain)
                    return doors[i];
            }
            return doors.Count > 0 ? doors[0] : new LAInteriorClearance.DoorFrame
            {
                position = kitRoot.position,
                inward = LAInteriorClearance.Flatten(kitRoot.forward),
                right = LAInteriorClearance.Flatten(kitRoot.right),
                isMain = true
            };
        }

        private static Vector3 UvToWorld(Vector2 uv, LAInteriorClearance.DoorFrame door, Bounds floor, Transform kitRoot)
        {
            Vector3 inward = door.inward.sqrMagnitude > 0.01f ? door.inward : LAInteriorClearance.Flatten(kitRoot.forward);
            Vector3 right = door.right.sqrMagnitude > 0.01f ? door.right : LAInteriorClearance.Flatten(kitRoot.right);
            float depth = Mathf.Max(4f, Vector3.Dot(floor.center - door.position, inward) + floor.extents.z);
            float width = Mathf.Max(4f, floor.size.x);
            Vector3 world = door.position + inward * (Mathf.Clamp01(uv.y) * depth) + right * ((uv.x - 0.5f) * width);
            world.y = kitRoot.position.y;
            return world;
        }

        private static void ClearGenerated(Transform ambience)
        {
            if (ambience == null)
                return;
            for (int i = ambience.childCount - 1; i >= 0; i--)
            {
                Transform child = ambience.GetChild(i);
                if (Application.isPlaying)
                    Object.Destroy(child.gameObject);
                else
                    Object.DestroyImmediate(child.gameObject);
            }
        }
    }
}
