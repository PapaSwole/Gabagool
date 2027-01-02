using UnityEngine;

namespace Gabagool.Landmarks.LA.SetB.Editor
{
    public static class LaSetBLandmarks
    {
        public static LaSetBMesh BuildPier(int lod)
        {
            var m = new LaSetBMesh();
            const float length = 500f;
            const float width = 42f;
            m.AddBox(LaSetBSlots.Wood, new Vector3(0f, 0.15f, 0f), new Vector3(width, 0.3f, length));
            m.AddBox(LaSetBSlots.Concrete, new Vector3(22f, 0.12f, -40f), new Vector3(48f, 0.24f, 220f));

            int piles = lod == 0 ? 28 : lod == 1 ? 14 : 6;
            for (int i = 0; i < piles; i++)
            {
                float z = -length * 0.5f + 8f + i * ((length - 16f) / Mathf.Max(1, piles - 1));
                m.AddCylinder(LaSetBSlots.Wood, new Vector3(-width * 0.45f, -8f, z), 0.35f, 8f, lod == 0 ? 6 : 4);
                m.AddCylinder(LaSetBSlots.Wood, new Vector3(width * 0.45f, -8f, z), 0.35f, 8f, lod == 0 ? 6 : 4);
            }

            if (lod < 2)
            {
                int rails = lod == 0 ? 40 : 16;
                for (int i = 0; i < rails; i++)
                {
                    float z = -length * 0.5f + i * (length / rails);
                    m.AddBox(LaSetBSlots.Metal, new Vector3(-width * 0.5f, 1.05f, z), new Vector3(0.08f, 1.1f, 0.08f));
                    m.AddBox(LaSetBSlots.Metal, new Vector3(width * 0.5f, 1.05f, z), new Vector3(0.08f, 1.1f, 0.08f));
                }

                m.AddBox(LaSetBSlots.Metal, new Vector3(-width * 0.5f, 1.55f, 0f), new Vector3(0.06f, 0.06f, length));
                m.AddBox(LaSetBSlots.Metal, new Vector3(width * 0.5f, 1.55f, 0f), new Vector3(0.06f, 0.06f, length));
            }

            // Entrance sign at the shore end (local -Z).
            m.AddBox(LaSetBSlots.White, new Vector3(0f, 8.5f, -length * 0.5f + 6f), new Vector3(28f, 3.2f, 1.2f));
            m.AddBox(LaSetBSlots.Neon, new Vector3(0f, 8.5f, -length * 0.5f + 5.3f), new Vector3(26f, 2.2f, 0.2f));
            m.AddBox(LaSetBSlots.Concrete, new Vector3(-12f, 4.2f, -length * 0.5f + 6f), new Vector3(1.4f, 8.4f, 1.4f));
            m.AddBox(LaSetBSlots.Concrete, new Vector3(12f, 4.2f, -length * 0.5f + 6f), new Vector3(1.4f, 8.4f, 1.4f));

            // Hippodrome / carousel house.
            m.AddBox(LaSetBSlots.White, new Vector3(-8f, 6f, -150f), new Vector3(28f, 12f, 36f));
            m.AddBox(LaSetBSlots.SeatRed, new Vector3(-8f, 12.4f, -150f), new Vector3(30f, 1.2f, 38f));
            if (lod == 0)
            {
                m.AddCylinder(LaSetBSlots.Gold, new Vector3(-8f, 4f, -150f), 8f, 6f, 12);
            }

            // Pacific Park deck buildings.
            m.AddBox(LaSetBSlots.White, new Vector3(10f, 3.5f, -40f), new Vector3(16f, 7f, 22f));
            m.AddBox(LaSetBSlots.Neon, new Vector3(10f, 6.2f, -28.8f), new Vector3(12f, 1.4f, 0.2f));
            m.AddBox(LaSetBSlots.White, new Vector3(-12f, 3.2f, -20f), new Vector3(14f, 6.4f, 18f));

            BuildFerrisWheel(m, new Vector3(8f, 0.3f, 10f), lod);

            if (lod == 0)
            {
                m.AddBox(LaSetBSlots.White, new Vector3(0f, 2.4f, 210f), new Vector3(18f, 4.8f, 16f));
                m.AddBox(LaSetBSlots.Metal, new Vector3(0f, 5.2f, 210f), new Vector3(8f, 1.2f, 8f));
            }

            return m;
        }

        static void BuildFerrisWheel(LaSetBMesh m, Vector3 origin, int lod)
        {
            const float radius = 13f;
            const float hubY = 27f;
            Vector3 hub = origin + new Vector3(0f, hubY, 0f);
            m.AddBox(LaSetBSlots.Metal, origin + new Vector3(-4.5f, 12f, 0f), new Vector3(1.1f, 24f, 1.1f), Quaternion.Euler(0f, 0f, 12f));
            m.AddBox(LaSetBSlots.Metal, origin + new Vector3(4.5f, 12f, 0f), new Vector3(1.1f, 24f, 1.1f), Quaternion.Euler(0f, 0f, -12f));
            m.AddBox(LaSetBSlots.Metal, origin + new Vector3(0f, 1.2f, 0f), new Vector3(12f, 2.4f, 6f));

            int radial = lod == 0 ? 20 : lod == 1 ? 12 : 8;
            int tubular = lod == 0 ? 6 : 4;
            m.AddTorus(LaSetBSlots.White, hub, Vector3.forward, radius, lod == 2 ? 0.35f : 0.55f, radial, tubular);
            m.AddCylinder(LaSetBSlots.Metal, hub + Vector3.back * 1.2f, 1.1f, 2.4f, 8);

            int spokes = lod == 0 ? 20 : lod == 1 ? 10 : 6;
            for (int i = 0; i < spokes; i++)
            {
                float a = i / (float)spokes * Mathf.PI * 2f;
                Vector3 rim = hub + new Vector3(Mathf.Cos(a) * radius, Mathf.Sin(a) * radius, 0f);
                Vector3 mid = (hub + rim) * 0.5f;
                Vector3 delta = rim - hub;
                Quaternion rot = Quaternion.FromToRotation(Vector3.up, delta.normalized);
                m.AddBox(LaSetBSlots.Neon, mid, new Vector3(0.12f, delta.magnitude, 0.12f), rot);
                if (lod < 2)
                {
                    m.AddBox(LaSetBSlots.SeatBlue, rim + Vector3.down * 1.1f, new Vector3(1.6f, 1.8f, 1.4f));
                }
            }
        }

        public static LaSetBMesh BuildThemeBuilding(int lod)
        {
            var m = new LaSetBMesh();
            int sides = lod == 0 ? 24 : lod == 1 ? 14 : 8;
            m.AddCylinder(LaSetBSlots.White, new Vector3(0f, 0f, 0f), 28f, 6.5f, sides);
            m.AddCylinder(LaSetBSlots.Concrete, new Vector3(0f, 6.5f, 0f), 26f, 0.6f, sides);
            m.AddCylinder(LaSetBSlots.White, new Vector3(0f, 0f, 0f), 4.6f, 26f, lod == 0 ? 16 : 10);
            m.AddCylinder(LaSetBSlots.Glass, new Vector3(0f, 22.5f, 0f), 11.5f, 4.2f, sides);
            m.AddCylinder(LaSetBSlots.White, new Vector3(0f, 26.7f, 0f), 12.2f, 1.4f, sides);
            m.AddDisk(LaSetBSlots.White, new Vector3(0f, 28.1f, 0f), 12.2f, sides);
            m.AddSphere(LaSetBSlots.White, new Vector3(0f, 24.6f, 0f), 12.4f, sides, lod == 0 ? 10 : 6);

            float span = 51.8f;
            float apex = 41.15f;
            int segs = lod == 0 ? 18 : lod == 1 ? 10 : 6;
            float w = lod == 2 ? 2.4f : 3.2f;
            m.AddParabolaArch(LaSetBSlots.White, new Vector3(-span, 1.5f, 0f), new Vector3(span, 1.5f, 0f), apex, w, 1.6f, segs);
            m.AddParabolaArch(LaSetBSlots.White, new Vector3(0f, 1.5f, -span), new Vector3(0f, 1.5f, span), apex, w, 1.6f, segs);

            if (lod == 0)
            {
                m.AddBox(LaSetBSlots.Glass, new Vector3(18f, 2.2f, 0f), new Vector3(0.2f, 3.6f, 6f));
            }

            return m;
        }

        public static LaSetBMesh BuildDodgerStadium(int lod)
        {
            var m = new LaSetBMesh();
            m.AddBox(LaSetBSlots.Grass, new Vector3(0f, 0.05f, 18f), new Vector3(150f, 0.1f, 170f));
            m.AddBox(LaSetBSlots.Dirt, new Vector3(0f, 0.08f, -28f), new Vector3(42f, 0.08f, 42f), Quaternion.Euler(0f, 45f, 0f));
            m.AddBox(LaSetBSlots.Dirt, new Vector3(0f, 0.1f, -8f), new Vector3(6f, 0.12f, 6f));

            int decks = lod == 2 ? 2 : 3;
            for (int d = 0; d < decks; d++)
            {
                float inner = 48f + d * 16f;
                float outer = inner + 14f;
                float y = 2f + d * 10f;
                AddHorseshoe(m, inner, outer, y, 8f, lod == 0 ? 28 : lod == 1 ? 16 : 10, LaSetBSlots.Concrete);
                if (lod < 2)
                {
                    AddSeatRing(m, inner + 2f, outer - 2f, y + 0.4f, lod == 0 ? 36 : 16, d == 0 ? LaSetBSlots.SeatBlue : LaSetBSlots.SeatRed, lod);
                }
            }

            // Outfield pavilions and zigzag roofs.
            m.AddBox(LaSetBSlots.Concrete, new Vector3(-62f, 6f, 78f), new Vector3(36f, 12f, 28f));
            m.AddBox(LaSetBSlots.Concrete, new Vector3(62f, 6f, 78f), new Vector3(36f, 12f, 28f));
            AddZigzagRoof(m, new Vector3(-62f, 13.2f, 78f), 38f, 30f, lod);
            AddZigzagRoof(m, new Vector3(62f, 13.2f, 78f), 38f, 30f, lod);

            // Scoreboard / elevator tower behind home plate (local -Z).
            m.AddBox(LaSetBSlots.White, new Vector3(0f, 22f, -92f), new Vector3(18f, 28f, 8f));
            m.AddBox(LaSetBSlots.SeatBlue, new Vector3(0f, 30f, -87.8f), new Vector3(14f, 8f, 0.4f));

            if (lod == 0)
            {
                for (int i = 0; i < 6; i++)
                {
                    float a = -140f + i * 56f;
                    float rad = a * Mathf.Deg2Rad;
                    Vector3 p = new Vector3(Mathf.Sin(rad) * 118f, 0f, Mathf.Cos(rad) * 118f);
                    m.AddCylinder(LaSetBSlots.Metal, p, 0.6f, 42f, 6);
                    m.AddBox(LaSetBSlots.White, p + Vector3.up * 42f, new Vector3(6f, 1.2f, 2f));
                }
            }

            return m;
        }

        public static LaSetBMesh BuildColiseum(int lod)
        {
            var m = new LaSetBMesh();
            m.AddBox(LaSetBSlots.Grass, new Vector3(0f, -9.6f, 0f), new Vector3(110f, 0.2f, 55f));
            m.AddBox(LaSetBSlots.Dirt, new Vector3(0f, -9.5f, 0f), new Vector3(8f, 0.1f, 55f));

            int rings = lod == 2 ? 2 : 3;
            int sides = lod == 0 ? 36 : lod == 1 ? 20 : 12;
            for (int r = 0; r < rings; r++)
            {
                float rx = 78f + r * 18f;
                float rz = 52f + r * 14f;
                float y = -8f + r * 9f;
                AddEllipseRing(m, rx, rz, y, 8f, sides, LaSetBSlots.Concrete);
                if (lod < 2)
                {
                    AddEllipseSeats(m, rx - 4f, rz - 3f, y + 0.5f, lod == 0 ? 40 : 18, LaSetBSlots.SeatRed, lod);
                }
            }

            // Peristyle at local +X (east after heading).
            float px = 128f;
            m.AddBox(LaSetBSlots.Concrete, new Vector3(px, 8f, 0f), new Vector3(10f, 22f, 78f));
            int arches = lod == 0 ? 15 : lod == 1 ? 9 : 5;
            for (int i = 0; i < arches; i++)
            {
                float z = -32f + i * (64f / Mathf.Max(1, arches - 1));
                float h = i == arches / 2 ? 14f : 9f;
                m.AddBox(LaSetBSlots.Dark, new Vector3(px + 4.6f, h * 0.45f, z), new Vector3(1.2f, h, 3.2f));
            }

            m.AddCylinder(LaSetBSlots.Concrete, new Vector3(px, 18f, 0f), 2.2f, 16f, 8);
            m.AddCone(LaSetBSlots.Gold, new Vector3(px, 34f, 0f), 2.4f, 3.6f, 8);
            m.AddSphere(LaSetBSlots.Neon, new Vector3(px, 38.2f, 0f), 1.3f, 8, 6);

            if (lod == 0)
            {
                m.AddBox(LaSetBSlots.White, new Vector3(0f, 18f, -78f), new Vector3(48f, 10f, 8f));
            }

            return m;
        }

        public static LaSetBMesh BuildVenice(int lod)
        {
            var m = new LaSetBMesh();
            const float length = 960f;
            const float width = 15.2f;
            m.AddBox(LaSetBSlots.Concrete, new Vector3(0f, 0.08f, 0f), new Vector3(width, 0.16f, length));
            m.AddBox(LaSetBSlots.Sand, new Vector3(-18f, 0.02f, 0f), new Vector3(20f, 0.04f, length));

            int palms = lod == 0 ? 32 : lod == 1 ? 16 : 8;
            for (int i = 0; i < palms; i++)
            {
                float z = -length * 0.5f + 20f + i * ((length - 40f) / Mathf.Max(1, palms - 1));
                m.AddPalm(new Vector3(-10.5f, 0f, z), lod == 2 ? 10f : 14f, lod);
            }

            int stalls = lod == 2 ? 6 : 16;
            for (int i = 0; i < stalls; i++)
            {
                float z = -360f + i * 48f;
                float x = 9.4f;
                m.AddBox(LaSetBSlots.White, new Vector3(x, 1.8f, z), new Vector3(4.2f, 3.6f, 5.5f));
                m.AddBox(LaSetBSlots.Neon, new Vector3(x - 2.2f, 3.4f, z), new Vector3(0.15f, 0.8f, 4.6f));
                if (lod == 0)
                {
                    m.AddBox(LaSetBSlots.Wood, new Vector3(x - 2.4f, 1.1f, z), new Vector3(1.2f, 0.9f, 3.2f));
                }
            }

            // Muscle Beach pen.
            m.AddBox(LaSetBSlots.Sand, new Vector3(-12f, 0.05f, -40f), new Vector3(16f, 0.1f, 28f));
            if (lod < 2)
            {
                m.AddBox(LaSetBSlots.Metal, new Vector3(-12f, 1.2f, -26f), new Vector3(16f, 2.4f, 0.12f));
                m.AddBox(LaSetBSlots.Metal, new Vector3(-12f, 1.2f, -54f), new Vector3(16f, 2.4f, 0.12f));
                m.AddCylinder(LaSetBSlots.Metal, new Vector3(-14f, 0f, -40f), 0.08f, 2.6f, 6);
                m.AddCylinder(LaSetBSlots.Metal, new Vector3(-10f, 0f, -40f), 0.08f, 2.6f, 6);
                m.AddBox(LaSetBSlots.Metal, new Vector3(-12f, 2.5f, -40f), new Vector3(4.2f, 0.08f, 0.08f));
            }

            // Skate bowl hint and art wall.
            if (lod < 2)
            {
                m.AddCylinder(LaSetBSlots.Concrete, new Vector3(-14f, -0.6f, 80f), 8f, 0.8f, lod == 0 ? 16 : 10, false);
                m.AddBox(LaSetBSlots.White, new Vector3(12f, 2.2f, 140f), new Vector3(0.4f, 4.4f, 36f));
                m.AddBox(LaSetBSlots.Neon, new Vector3(11.7f, 2.2f, 140f), new Vector3(0.1f, 3.6f, 32f));
            }

            return m;
        }

        public static LaSetBMesh BuildRodeoStrip(int lod)
        {
            var m = new LaSetBMesh();
            const float length = 465f;
            m.AddBox(LaSetBSlots.Asphalt, new Vector3(0f, 0.04f, 0f), new Vector3(12.2f, 0.08f, length));
            m.AddBox(LaSetBSlots.Grass, new Vector3(0f, 0.12f, 0f), new Vector3(2.4f, 0.16f, length - 20f));
            m.AddBox(LaSetBSlots.Concrete, new Vector3(-9.0f, 0.1f, 0f), new Vector3(5.6f, 0.12f, length));
            m.AddBox(LaSetBSlots.Concrete, new Vector3(9.0f, 0.1f, 0f), new Vector3(5.6f, 0.12f, length));

            int shops = 12;
            for (int i = 0; i < shops; i++)
            {
                float z = -length * 0.5f + 28f + i * 36f;
                AddLuxuryFacade(m, new Vector3(-16.4f, 0f, z), 1f, lod, i);
                AddLuxuryFacade(m, new Vector3(16.4f, 0f, z), -1f, lod, i + 3);
            }

            int palms = lod == 0 ? 20 : lod == 1 ? 10 : 6;
            for (int i = 0; i < palms; i++)
            {
                float z = -length * 0.5f + 16f + i * ((length - 32f) / Mathf.Max(1, palms - 1));
                m.AddPalm(new Vector3(-7.4f, 0f, z), 12f, lod);
                m.AddPalm(new Vector3(7.4f, 0f, z), 12f, lod);
                if (lod < 2)
                {
                    m.AddPalm(new Vector3(0f, 0.2f, z), 9f, lod);
                }
            }

            if (lod < 2)
            {
                int furniture = lod == 0 ? 14 : 7;
                for (int i = 0; i < furniture; i++)
                {
                    float z = -200f + i * 30f;
                    m.AddBox(LaSetBSlots.Wood, new Vector3(-8.6f, 0.45f, z), new Vector3(1.6f, 0.45f, 0.55f));
                    m.AddBox(LaSetBSlots.Concrete, new Vector3(8.6f, 0.4f, z + 8f), new Vector3(1.4f, 0.8f, 1.4f));
                    m.AddCylinder(LaSetBSlots.Metal, new Vector3(-6.6f, 0f, z + 12f), 0.08f, 4.6f, 6);
                    m.AddSphere(LaSetBSlots.White, new Vector3(-6.6f, 4.7f, z + 12f), 0.28f, 6, 4);
                }
            }

            return m;
        }

        public static LaSetBMesh BuildStorefront(int variant, int lod)
        {
            var m = new LaSetBMesh();
            AddLuxuryFacade(m, Vector3.zero, 1f, lod, variant);
            return m;
        }

        public static LaSetBMesh BuildPalm(int lod)
        {
            var m = new LaSetBMesh();
            m.AddPalm(Vector3.zero, 12f, lod);
            return m;
        }

        public static LaSetBMesh BuildPlanter(int lod)
        {
            var m = new LaSetBMesh();
            m.AddBox(LaSetBSlots.Concrete, new Vector3(0f, 0.4f, 0f), new Vector3(1.6f, 0.8f, 1.6f));
            m.AddPalm(new Vector3(0f, 0.8f, 0f), lod == 2 ? 3f : 4.5f, lod);
            return m;
        }

        public static LaSetBMesh BuildBench()
        {
            var m = new LaSetBMesh();
            m.AddBox(LaSetBSlots.Wood, new Vector3(0f, 0.42f, 0f), new Vector3(1.8f, 0.08f, 0.5f));
            m.AddBox(LaSetBSlots.Wood, new Vector3(0f, 0.7f, -0.22f), new Vector3(1.8f, 0.5f, 0.08f));
            m.AddBox(LaSetBSlots.Metal, new Vector3(-0.75f, 0.2f, 0f), new Vector3(0.08f, 0.4f, 0.45f));
            m.AddBox(LaSetBSlots.Metal, new Vector3(0.75f, 0.2f, 0f), new Vector3(0.08f, 0.4f, 0.45f));
            return m;
        }

        public static LaSetBMesh BuildLamp()
        {
            var m = new LaSetBMesh();
            m.AddCylinder(LaSetBSlots.Metal, Vector3.zero, 0.08f, 4.8f, 6);
            m.AddSphere(LaSetBSlots.White, new Vector3(0f, 4.95f, 0f), 0.28f, 8, 6);
            return m;
        }

        static void AddLuxuryFacade(LaSetBMesh m, Vector3 origin, float facing, int lod, int variant)
        {
            float w = 14f;
            float d = 12f;
            float h = 11f + (variant % 3);
            Vector3 c = origin + new Vector3(facing * d * 0.5f, h * 0.5f, 0f);
            int wall = variant % 2 == 0 ? LaSetBSlots.White : LaSetBSlots.Concrete;
            m.AddBox(wall, c, new Vector3(d, h, w));
            m.AddBox(LaSetBSlots.Dark, origin + new Vector3(facing * 0.2f, 2.2f, 0f), new Vector3(0.3f, 4.4f, 3.2f));
            if (lod < 2)
            {
                m.AddBox(LaSetBSlots.Glass, origin + new Vector3(facing * 0.15f, 2.4f, -3.6f), new Vector3(0.12f, 3.2f, 3.4f));
                m.AddBox(LaSetBSlots.Glass, origin + new Vector3(facing * 0.15f, 2.4f, 3.6f), new Vector3(0.12f, 3.2f, 3.4f));
                m.AddBox(LaSetBSlots.Gold, origin + new Vector3(facing * 0.4f, 5.4f, 0f), new Vector3(0.8f, 0.25f, 8f));
            }

            if (lod == 0)
            {
                m.AddBox(LaSetBSlots.Glass, origin + new Vector3(facing * 0.15f, 7.6f, 0f), new Vector3(0.12f, 2.2f, 10f));
            }
        }

        static void AddHorseshoe(LaSetBMesh m, float inner, float outer, float y, float h, int segs, int slot)
        {
            for (int i = 0; i < segs; i++)
            {
                float a0 = Mathf.Lerp(-150f, 150f, i / (float)segs) * Mathf.Deg2Rad;
                float a1 = Mathf.Lerp(-150f, 150f, (i + 1) / (float)segs) * Mathf.Deg2Rad;
                Vector3 i0 = new Vector3(Mathf.Sin(a0) * inner, y, Mathf.Cos(a0) * inner - 20f);
                Vector3 i1 = new Vector3(Mathf.Sin(a1) * inner, y, Mathf.Cos(a1) * inner - 20f);
                Vector3 o0 = new Vector3(Mathf.Sin(a0) * outer, y, Mathf.Cos(a0) * outer - 20f);
                Vector3 o1 = new Vector3(Mathf.Sin(a1) * outer, y, Mathf.Cos(a1) * outer - 20f);
                m.AddQuad(slot, i0, i1, i1 + Vector3.up * h, i0 + Vector3.up * h);
                m.AddQuad(slot, o0 + Vector3.up * h, o1 + Vector3.up * h, o1, o0);
                m.AddQuad(slot, i0 + Vector3.up * h, i1 + Vector3.up * h, o1 + Vector3.up * h, o0 + Vector3.up * h);
            }
        }

        static void AddSeatRing(LaSetBMesh m, float inner, float outer, float y, int segs, int slot, int lod)
        {
            int rows = lod == 0 ? 4 : 2;
            for (int r = 0; r < rows; r++)
            {
                float rad = Mathf.Lerp(inner, outer, (r + 0.5f) / rows);
                for (int i = 0; i < segs; i++)
                {
                    float a = Mathf.Lerp(-145f, 145f, (i + 0.5f) / segs) * Mathf.Deg2Rad;
                    Vector3 p = new Vector3(Mathf.Sin(a) * rad, y + r * 0.55f, Mathf.Cos(a) * rad - 20f);
                    Quaternion rot = Quaternion.LookRotation(new Vector3(-Mathf.Sin(a), 0f, -Mathf.Cos(a)));
                    if (lod == 0)
                    {
                        m.AddSeat(p, rot, slot);
                    }
                    else
                    {
                        m.AddBox(slot, p + Vector3.up * 0.25f, new Vector3(2.4f, 0.4f, 0.7f), rot);
                    }
                }
            }
        }

        static void AddZigzagRoof(LaSetBMesh m, Vector3 center, float w, float d, int lod)
        {
            int folds = lod == 0 ? 6 : 3;
            for (int i = 0; i < folds; i++)
            {
                float x = center.x - w * 0.5f + (i + 0.5f) * (w / folds);
                float y = center.y + ((i % 2 == 0) ? 1.4f : 0f);
                m.AddBox(LaSetBSlots.Metal, new Vector3(x, y, center.z), new Vector3(w / folds + 0.2f, 0.35f, d));
            }
        }

        static void AddEllipseRing(LaSetBMesh m, float rx, float rz, float y, float h, int sides, int slot)
        {
            for (int i = 0; i < sides; i++)
            {
                float a0 = i / (float)sides * Mathf.PI * 2f;
                float a1 = (i + 1) / (float)sides * Mathf.PI * 2f;
                Vector3 p0 = new Vector3(Mathf.Cos(a0) * rx, y, Mathf.Sin(a0) * rz);
                Vector3 p1 = new Vector3(Mathf.Cos(a1) * rx, y, Mathf.Sin(a1) * rz);
                Vector3 q0 = new Vector3(Mathf.Cos(a0) * (rx - 8f), y, Mathf.Sin(a0) * (rz - 6f));
                Vector3 q1 = new Vector3(Mathf.Cos(a1) * (rx - 8f), y, Mathf.Sin(a1) * (rz - 6f));
                m.AddQuad(slot, p0, p1, p1 + Vector3.up * h, p0 + Vector3.up * h);
                m.AddQuad(slot, q0 + Vector3.up * h, q1 + Vector3.up * h, q1, q0);
                m.AddQuad(slot, p0 + Vector3.up * h, p1 + Vector3.up * h, q1 + Vector3.up * h, q0 + Vector3.up * h);
            }
        }

        static void AddEllipseSeats(LaSetBMesh m, float rx, float rz, float y, int count, int slot, int lod)
        {
            for (int i = 0; i < count; i++)
            {
                float a = i / (float)count * Mathf.PI * 2f;
                Vector3 p = new Vector3(Mathf.Cos(a) * rx, y, Mathf.Sin(a) * rz);
                Quaternion rot = Quaternion.LookRotation(new Vector3(-Mathf.Cos(a), 0f, -Mathf.Sin(a)));
                if (lod == 0)
                {
                    m.AddSeat(p, rot, slot);
                }
                else
                {
                    m.AddBox(slot, p + Vector3.up * 0.2f, new Vector3(2.2f, 0.35f, 0.6f), rot);
                }
            }
        }
    }
}
