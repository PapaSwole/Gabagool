#if UNITY_EDITOR
using UnityEngine;

namespace Gabagool.Landmarks.LA.SetA.Editor
{
    public sealed class LaSetALodMeshes
    {
        public Mesh Lod0;
        public Mesh Lod1;
        public Mesh Lod2;
        public int Tris0;
        public int Tris1;
        public int Tris2;
    }

    /// <summary>
    /// Procedural hero silhouettes for LA landmarks set A. Local +Z is the
    /// primary facade unless noted. Pivot is ground center, Y up, 1 unit = 1 m.
    /// </summary>
    public static class LaSetALandmarkMeshes
    {
        public const int MatWhite = 0;
        public const int MatSteel = 1;
        public const int MatConcrete = 2;
        public const int MatCopper = 3;
        public const int MatGlass = 4;
        public const int MatSilver = 5;
        public const int MatLimestone = 6;
        public const int MatDark = 7;
        public const int MatAccent = 8;
        public const int MatCount = 9;

        public static LaSetALodMeshes Build(string id)
        {
            switch (id)
            {
                case "hollywood_sign": return HollywoodSign();
                case "griffith_observatory": return GriffithObservatory();
                case "capitol_records": return CapitolRecords();
                case "walt_disney_concert_hall": return DisneyConcertHall();
                case "us_bank_tower": return UsBankTower();
                case "crypto_com_arena": return CryptoArena();
                default: throw new System.ArgumentException("Unknown landmark id " + id);
            }
        }

        static LaSetALodMeshes Pack(LaSetAMeshBuf a, LaSetAMeshBuf b, LaSetAMeshBuf c, string id)
        {
            return new LaSetALodMeshes
            {
                Lod0 = a.ToMesh(id + "_LOD0"),
                Lod1 = b.ToMesh(id + "_LOD1"),
                Lod2 = c.ToMesh(id + "_LOD2"),
                Tris0 = a.TriCount,
                Tris1 = b.TriCount,
                Tris2 = c.TriCount
            };
        }

        // Letters face local +Z. After yaw 176.8 deg, +Z faces south and H sits west.
        static LaSetALodMeshes HollywoodSign()
        {
            const float letterH = 13.7f;
            const float depth = 1.15f;
            string word = "HOLLYWOOD";
            float[] widths = { 10.4f, 9.6f, 8.2f, 8.4f, 10.6f, 9.6f, 9.6f, 9.6f, 9.8f };
            float gap = 2.15f;
            float total = 0f;
            for (int i = 0; i < widths.Length; i++)
                total += widths[i] + (i > 0 ? gap : 0f);

            var lod0 = new LaSetAMeshBuf(MatCount);
            var lod1 = new LaSetAMeshBuf(MatCount);
            var lod2 = new LaSetAMeshBuf(MatCount);

            // H on local +X (west after yaw), D on local -X (east).
            float cursor = total * 0.5f;
            for (int i = 0; i < word.Length; i++)
            {
                float w = widths[i];
                float x = cursor - w;
                Vector3 origin = new Vector3(x, 0.35f, 0f);
                LaSetALetters.AddLetter(lod0, MatWhite, word[i], origin, w, letterH, depth);
                lod1.AddBox(MatWhite, new Vector3(x + w * 0.5f, 0.35f + letterH * 0.5f, 0f), new Vector3(w * 0.92f, letterH, depth));
                lod2.AddBox(MatWhite, new Vector3(x + w * 0.5f, 0.35f + letterH * 0.5f, 0f), new Vector3(w * 0.88f, letterH, 0.7f));

                // Rear steel posts and a catwalk, kept behind the letters (-Z).
                lod0.AddBox(MatSteel, new Vector3(x + w * 0.22f, letterH * 0.48f, -1.35f), new Vector3(0.28f, letterH * 0.96f, 0.28f));
                lod0.AddBox(MatSteel, new Vector3(x + w * 0.78f, letterH * 0.48f, -1.35f), new Vector3(0.28f, letterH * 0.96f, 0.28f));
                lod0.AddBox(MatSteel, new Vector3(x + w * 0.5f, 1.1f, -1.35f), new Vector3(w * 0.7f, 0.18f, 0.18f));
                lod0.AddBox(MatConcrete, new Vector3(x + w * 0.22f, 0.18f, -1.35f), new Vector3(0.9f, 0.36f, 0.9f));
                lod0.AddBox(MatConcrete, new Vector3(x + w * 0.78f, 0.18f, -1.35f), new Vector3(0.9f, 0.36f, 0.9f));
                cursor = x - gap;
            }

            lod1.AddBox(MatSteel, new Vector3(0f, 1.0f, -1.3f), new Vector3(total * 0.96f, 0.2f, 0.2f));
            return Pack(lod0, lod1, lod2, "hollywood_sign");
        }

        static LaSetALodMeshes GriffithObservatory()
        {
            // Width 72.0 m E-W, depth 53.6 m N-S. Front lawn faces local +Z (south at yaw 180).
            var lod0 = new LaSetAMeshBuf(MatCount);
            var lod1 = new LaSetAMeshBuf(MatCount);
            var lod2 = new LaSetAMeshBuf(MatCount);

            lod0.AddBox(MatConcrete, new Vector3(0f, 0.35f, 2f), new Vector3(78f, 0.7f, 62f));
            lod0.AddBox(MatWhite, new Vector3(0f, 6.4f, 0f), new Vector3(68f, 12.0f, 28f));
            lod0.AddBox(MatWhite, new Vector3(0f, 8.2f, 2.4f), new Vector3(22f, 15.6f, 24f));
            lod0.AddCylinder(MatWhite, new Vector3(-28.5f, 0.7f, 0f), 7.4f, 14.2f, 16);
            lod0.AddCylinder(MatWhite, new Vector3(28.5f, 0.7f, 0f), 7.4f, 14.2f, 16);
            lod0.AddDome(MatCopper, new Vector3(0f, 16.0f, 2.4f), 11.4f, 7.5f, 20, 6);
            lod0.AddDome(MatCopper, new Vector3(-28.5f, 14.9f, 0f), 7.5f, 4.6f, 14, 4);
            lod0.AddDome(MatCopper, new Vector3(28.5f, 14.9f, 0f), 7.5f, 4.6f, 14, 4);
            lod0.AddBox(MatDark, new Vector3(0f, 4.2f, 14.2f), new Vector3(8.5f, 6.4f, 0.4f));
            lod0.AddBox(MatAccent, new Vector3(0f, 12.6f, 0f), new Vector3(68.4f, 0.45f, 28.4f));
            for (int i = -4; i <= 4; i++)
            {
                if (i == 0) continue;
                lod0.AddBox(MatGlass, new Vector3(i * 6.4f, 6.6f, 14.15f), new Vector3(3.2f, 4.4f, 0.18f));
            }
            lod0.AddBox(MatConcrete, new Vector3(0f, 0.55f, 22f), new Vector3(36f, 1.1f, 16f));

            lod1.AddBox(MatWhite, new Vector3(0f, 6.2f, 0f), new Vector3(68f, 12.4f, 28f));
            lod1.AddCylinder(MatWhite, new Vector3(-28.5f, 0f, 0f), 7.4f, 14.2f, 10);
            lod1.AddCylinder(MatWhite, new Vector3(28.5f, 0f, 0f), 7.4f, 14.2f, 10);
            lod1.AddDome(MatCopper, new Vector3(0f, 15.6f, 2f), 11.4f, 7.6f, 12, 4);
            lod1.AddDome(MatCopper, new Vector3(-28.5f, 14.2f, 0f), 7.5f, 4.6f, 10, 3);
            lod1.AddDome(MatCopper, new Vector3(28.5f, 14.2f, 0f), 7.5f, 4.6f, 10, 3);

            lod2.AddBox(MatWhite, new Vector3(0f, 6f, 0f), new Vector3(70f, 12f, 30f));
            lod2.AddDome(MatCopper, new Vector3(0f, 12f, 1f), 12f, 11.5f, 8, 3);
            lod2.AddBox(MatWhite, new Vector3(-28.5f, 8f, 0f), new Vector3(12f, 16f, 12f));
            lod2.AddBox(MatWhite, new Vector3(28.5f, 8f, 0f), new Vector3(12f, 16f, 12f));
            return Pack(lod0, lod1, lod2, "griffith_observatory");
        }

        static LaSetALodMeshes CapitolRecords()
        {
            // Base ~36 m E-W by 55 m N-S. Front faces local +Z; yaw 270 faces Vine (west).
            var lod0 = new LaSetAMeshBuf(MatCount);
            var lod1 = new LaSetAMeshBuf(MatCount);
            var lod2 = new LaSetAMeshBuf(MatCount);

            lod0.AddBox(MatLimestone, new Vector3(0f, 3.2f, 0f), new Vector3(34.5f, 6.4f, 52.5f));
            lod0.AddBox(MatDark, new Vector3(0f, 2.4f, 26.4f), new Vector3(10f, 4.2f, 0.5f));
            lod0.AddCylinder(MatConcrete, new Vector3(0f, 6.4f, 2.2f), 11.9f, 3.6f, 24); // 78 ft floating floor
            lod0.AddCylinder(MatWhite, new Vector3(0f, 10.0f, 2.2f), 14.0f, 36.0f, 28); // 92 ft tower
            for (int floor = 0; floor < 12; floor++)
            {
                float y = 11.2f + floor * 2.9f;
                lod0.AddTorusSlice(MatAccent, new Vector3(0f, 0f, 2.2f), 14.05f, 0.55f, 20, y, y + 0.28f);
                lod0.AddCylinder(MatGlass, new Vector3(0f, y + 0.35f, 2.2f), 13.85f, 1.7f, 20, false, false);
            }
            lod0.AddCylinder(MatWhite, new Vector3(0f, 46.0f, 2.2f), 14.2f, 1.4f, 24);
            lod0.AddTorusSlice(MatDark, new Vector3(0f, 0f, 2.2f), 12.4f, 0.7f, 20, 47.5f, 49.4f);
            lod0.AddCone(MatSteel, new Vector3(0f, 47.4f, 2.2f), 1.15f, 19.6f, 8);

            lod1.AddBox(MatLimestone, new Vector3(0f, 3.2f, 0f), new Vector3(34.5f, 6.4f, 52.5f));
            lod1.AddCylinder(MatConcrete, new Vector3(0f, 6.4f, 2.2f), 11.9f, 3.6f, 14);
            lod1.AddCylinder(MatWhite, new Vector3(0f, 10.0f, 2.2f), 14.0f, 37.4f, 16);
            lod1.AddCone(MatSteel, new Vector3(0f, 47.4f, 2.2f), 1.15f, 19.6f, 6);

            lod2.AddBox(MatLimestone, new Vector3(0f, 3.2f, 0f), new Vector3(34f, 6.4f, 52f));
            lod2.AddCylinder(MatWhite, new Vector3(0f, 6.4f, 2f), 14f, 41f, 10);
            lod2.AddCone(MatSteel, new Vector3(0f, 47.4f, 2f), 1.2f, 19.6f, 5);
            return Pack(lod0, lod1, lod2, "capitol_records");
        }

        static LaSetALodMeshes DisneyConcertHall()
        {
            // Hall mass kept inside the block. +Z faces Grand Avenue after yaw 128.
            var lod0 = new LaSetAMeshBuf(MatCount);
            var lod1 = new LaSetAMeshBuf(MatCount);
            var lod2 = new LaSetAMeshBuf(MatCount);

            lod0.AddBox(MatLimestone, new Vector3(-8f, 8f, -18f), new Vector3(52f, 16f, 38f));
            lod0.AddBox(MatGlass, new Vector3(10f, 7f, 16f), new Vector3(28f, 14f, 18f));
            lod0.AddSail(MatSilver, new Vector3(-28f, 4f, 8f), new Vector3(26f, 0f, 4f), new Vector3(0f, 28f, 0f), new Vector3(-8f, 4f, 14f), 6, 5);
            lod0.AddSail(MatSilver, new Vector3(4f, 5f, 10f), new Vector3(24f, 0f, -6f), new Vector3(0f, 30f, 0f), new Vector3(10f, 6f, 12f), 6, 5);
            lod0.AddSail(MatSilver, new Vector3(-18f, 6f, -8f), new Vector3(22f, 0f, 10f), new Vector3(0f, 26f, 0f), new Vector3(-6f, 8f, -12f), 5, 4);
            lod0.AddSail(MatSilver, new Vector3(8f, 4f, -16f), new Vector3(20f, 0f, 8f), new Vector3(0f, 24f, 0f), new Vector3(12f, 5f, -8f), 5, 4);
            lod0.AddSail(MatSilver, new Vector3(-6f, 10f, 2f), new Vector3(18f, 0f, 6f), new Vector3(2f, 22f, 0f), new Vector3(0f, 8f, 10f), 5, 4);
            lod0.AddBox(MatConcrete, new Vector3(0f, 0.4f, 0f), new Vector3(96f, 0.8f, 78f));
            lod0.AddBox(MatAccent, new Vector3(18f, 1.2f, 28f), new Vector3(22f, 2.4f, 10f));

            lod1.AddBox(MatLimestone, new Vector3(-8f, 8f, -16f), new Vector3(52f, 16f, 38f));
            lod1.AddSail(MatSilver, new Vector3(-26f, 4f, 6f), new Vector3(28f, 0f, 6f), new Vector3(0f, 28f, 0f), new Vector3(-8f, 4f, 12f), 3, 3);
            lod1.AddSail(MatSilver, new Vector3(2f, 5f, 8f), new Vector3(24f, 0f, -4f), new Vector3(0f, 30f, 0f), new Vector3(10f, 5f, 10f), 3, 3);
            lod1.AddSail(MatSilver, new Vector3(-10f, 6f, -10f), new Vector3(24f, 0f, 8f), new Vector3(0f, 24f, 0f), new Vector3(0f, 6f, -10f), 3, 3);

            lod2.AddBox(MatLimestone, new Vector3(-6f, 8f, -12f), new Vector3(54f, 16f, 40f));
            lod2.AddBox(MatSilver, new Vector3(8f, 16f, 8f), new Vector3(36f, 22f, 28f));
            lod2.AddBox(MatSilver, new Vector3(-16f, 14f, 4f), new Vector3(28f, 20f, 24f));
            return Pack(lod0, lod1, lod2, "walt_disney_concert_hall");
        }

        static LaSetALodMeshes UsBankTower()
        {
            // ~58 m footprint, 310.3 m to the crown. +Z faces 5th Street after yaw 218.
            var lod0 = new LaSetAMeshBuf(MatCount);
            var lod1 = new LaSetAMeshBuf(MatCount);
            var lod2 = new LaSetAMeshBuf(MatCount);

            lod0.AddCylinder(MatConcrete, new Vector3(0f, 0f, 0f), 28.6f, 18f, 24);
            lod0.AddCylinder(MatGlass, new Vector3(0f, 18f, 0f), 26.4f, 210f, 24, false, false);
            lod0.AddCylinder(MatGlass, new Vector3(0f, 228f, 0f), 22.2f, 52f, 20, false, false);
            lod0.AddCylinder(MatConcrete, new Vector3(0f, 280f, 0f), 16.4f, 18f, 16);
            lod0.AddCylinder(MatSteel, new Vector3(0f, 298f, 0f), 8.5f, 8f, 12);
            lod0.AddCone(MatSteel, new Vector3(0f, 306f, 0f), 3.2f, 4.3f, 8);
            // Cruciform fins that read as the Library Tower silhouette.
            lod0.AddBox(MatAccent, new Vector3(0f, 150f, 0f), new Vector3(4.2f, 260f, 54f));
            lod0.AddBox(MatAccent, new Vector3(0f, 150f, 0f), new Vector3(54f, 260f, 4.2f));
            for (int i = 0; i < 18; i++)
            {
                float y = 24f + i * 14.5f;
                lod0.AddCylinder(MatDark, new Vector3(0f, y, 0f), 26.7f, 0.45f, 16, false, false);
            }

            lod1.AddCylinder(MatConcrete, new Vector3(0f, 0f, 0f), 28.6f, 18f, 14);
            lod1.AddCylinder(MatGlass, new Vector3(0f, 18f, 0f), 26.2f, 262f, 14, false, false);
            lod1.AddCylinder(MatConcrete, new Vector3(0f, 280f, 0f), 16f, 22f, 10);
            lod1.AddCone(MatSteel, new Vector3(0f, 302f, 0f), 4f, 8.3f, 6);

            lod2.AddCylinder(MatGlass, new Vector3(0f, 0f, 0f), 27f, 298f, 8, false, false);
            lod2.AddCone(MatSteel, new Vector3(0f, 298f, 0f), 6f, 12.3f, 5);
            return Pack(lod0, lod1, lod2, "us_bank_tower");
        }

        static LaSetALodMeshes CryptoArena()
        {
            // Arena bowl ~116 m across; overall mass stays inside the OSM footprint.
            // +Z faces Figueroa after yaw 127.
            var lod0 = new LaSetAMeshBuf(MatCount);
            var lod1 = new LaSetAMeshBuf(MatCount);
            var lod2 = new LaSetAMeshBuf(MatCount);

            lod0.AddCylinder(MatConcrete, new Vector3(0f, 0f, -6f), 58f, 28f, 28);
            lod0.AddCylinder(MatGlass, new Vector3(0f, 8f, 18f), 46f, 22f, 24, false, false);
            lod0.AddDome(MatDark, new Vector3(0f, 28f, -6f), 60f, 17.7f, 24, 5);
            lod0.AddBox(MatConcrete, new Vector3(-62f, 10f, -8f), new Vector3(28f, 20f, 36f));
            lod0.AddBox(MatConcrete, new Vector3(58f, 10f, -10f), new Vector3(26f, 20f, 34f));
            lod0.AddBox(MatGlass, new Vector3(8f, 12f, 52f), new Vector3(54f, 18f, 16f));
            lod0.AddBox(MatAccent, new Vector3(8f, 22.5f, 58f), new Vector3(36f, 3.2f, 1.2f));
            lod0.AddBox(MatConcrete, new Vector3(0f, 0.4f, 0f), new Vector3(168f, 0.8f, 128f));
            for (int i = -3; i <= 3; i++)
                lod0.AddBox(MatSteel, new Vector3(i * 8f, 30.5f, -6f), new Vector3(1.1f, 1.1f, 96f));

            lod1.AddCylinder(MatConcrete, new Vector3(0f, 0f, -6f), 58f, 28f, 16);
            lod1.AddDome(MatDark, new Vector3(0f, 28f, -6f), 60f, 17.7f, 14, 3);
            lod1.AddBox(MatGlass, new Vector3(8f, 12f, 50f), new Vector3(54f, 18f, 16f));
            lod1.AddBox(MatConcrete, new Vector3(-60f, 10f, -8f), new Vector3(26f, 20f, 34f));
            lod1.AddBox(MatConcrete, new Vector3(56f, 10f, -10f), new Vector3(24f, 20f, 32f));

            lod2.AddCylinder(MatConcrete, new Vector3(0f, 0f, -4f), 60f, 30f, 10);
            lod2.AddDome(MatDark, new Vector3(0f, 30f, -4f), 60f, 15.7f, 10, 2);
            lod2.AddBox(MatGlass, new Vector3(6f, 12f, 48f), new Vector3(50f, 16f, 14f));
            return Pack(lod0, lod1, lod2, "crypto_com_arena");
        }
    }
}
#endif
