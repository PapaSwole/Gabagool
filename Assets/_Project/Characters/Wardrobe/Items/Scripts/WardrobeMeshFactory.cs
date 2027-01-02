using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.Characters.Wardrobe
{
    /// <summary>
    /// Builds every wardrobe meshId as a low-poly overlay sized to the Quaternius
    /// modular rig (head ~0.23 m wide, chest ~1.38 m, hips ~0.89–1.00 m, feet at y=0).
    /// Meshes are authored in bone-local Unity space: Y-up, +Z forward.
    /// </summary>
    public static class WardrobeMeshFactory
    {
        private static readonly Dictionary<string, Mesh> Cache = new Dictionary<string, Mesh>();

        public static Mesh GetOrBuild(string meshId)
        {
            if (string.IsNullOrEmpty(meshId))
                return null;

            Mesh cached;
            if (Cache.TryGetValue(meshId, out cached) && cached != null)
                return cached;

            Mesh built = Build(meshId);
            if (built != null)
                Cache[meshId] = built;
            return built;
        }

        public static bool HasMesh(string meshId)
        {
            return !string.IsNullOrEmpty(meshId) && Build(meshId) != null;
        }

        public static string[] AllMeshIds()
        {
            return new[]
            {
                "hair_buzz", "hair_fade", "hair_slick", "hair_pompadour", "hair_mullet",
                "hair_bob", "hair_bun", "hair_braid", "hair_locs", "hair_pixie",
                "hair_afro", "hair_sidepart", "hair_mohawk", "hair_updo", "hair_long",
                "top_hawaiian", "top_tracksuit", "top_suit", "top_tank", "top_vest",
                "top_showgirl", "top_polo", "top_tuxedo", "top_bowling", "top_jumpsuit",
                "bottom_trousers", "bottom_track", "bottom_jeans", "bottom_shorts",
                "bottom_skirt", "bottom_wide", "bottom_leather", "bottom_cargo",
                "shoe_oxford", "shoe_loafer", "shoe_sneaker", "shoe_boot_cowboy",
                "shoe_heel", "shoe_sandal", "shoe_boot_dress", "shoe_platform",
                "hat_fedora", "hat_cowboy", "hat_visor", "hat_bucket", "hat_headdress",
                "hat_cap", "hat_straw", "hat_tophat",
                "acc_chain_thick", "acc_chain_thin", "acc_aviators", "acc_cigar",
                "acc_ring", "acc_fanny", "acc_bowtie", "acc_necktie", "acc_watch", "acc_badge"
            };
        }

        public static Mesh Build(string meshId)
        {
            if (string.IsNullOrEmpty(meshId))
                return null;

            switch (meshId)
            {
                case "hair_buzz": return HairCap("hair_buzz", 0.118f, 0.10f, 0.02f);
                case "hair_fade": return HairFade();
                case "hair_slick": return HairSlick();
                case "hair_pompadour": return HairPompadour();
                case "hair_mullet": return HairMullet();
                case "hair_bob": return HairBob();
                case "hair_bun": return HairBun();
                case "hair_braid": return HairBraid();
                case "hair_locs": return HairLocs();
                case "hair_pixie": return HairCap("hair_pixie", 0.122f, 0.11f, 0.03f);
                case "hair_afro": return HairAfro();
                case "hair_sidepart": return HairSidePart();
                case "hair_mohawk": return HairMohawk();
                case "hair_updo": return HairUpdo();
                case "hair_long": return HairLong();
                case "top_hawaiian": return Shirt("top_hawaiian", 0.20f, 0.28f, 0.13f, true, false);
                case "top_tracksuit": return Jacket("top_tracksuit", 0.21f, 0.32f, 0.14f, true);
                case "top_suit": return Jacket("top_suit", 0.205f, 0.34f, 0.135f, false);
                case "top_tank": return Tank("top_tank");
                case "top_vest": return Vest("top_vest");
                case "top_showgirl": return ShowgirlBodice();
                case "top_polo": return Shirt("top_polo", 0.195f, 0.27f, 0.125f, false, true);
                case "top_tuxedo": return Jacket("top_tuxedo", 0.21f, 0.35f, 0.14f, false);
                case "top_bowling": return Shirt("top_bowling", 0.20f, 0.28f, 0.13f, true, false);
                case "top_jumpsuit": return Jumpsuit();
                case "bottom_trousers": return Pants("bottom_trousers", 0.92f, 0.09f, false);
                case "bottom_track": return Pants("bottom_track", 0.92f, 0.095f, true);
                case "bottom_jeans": return Pants("bottom_jeans", 0.90f, 0.088f, false);
                case "bottom_shorts": return Shorts("bottom_shorts", 0.28f);
                case "bottom_skirt": return Skirt();
                case "bottom_wide": return Pants("bottom_wide", 0.92f, 0.12f, false);
                case "bottom_leather": return Pants("bottom_leather", 0.90f, 0.085f, false);
                case "bottom_cargo": return Shorts("bottom_cargo", 0.32f);
                case "shoe_oxford": return Shoe("shoe_oxford", 0.055f, 0.07f, 0.16f, false);
                case "shoe_loafer": return Shoe("shoe_loafer", 0.05f, 0.065f, 0.155f, false);
                case "shoe_sneaker": return Shoe("shoe_sneaker", 0.06f, 0.075f, 0.165f, false);
                case "shoe_boot_cowboy": return Boot("shoe_boot_cowboy", 0.22f, true);
                case "shoe_heel": return Heel();
                case "shoe_sandal": return Sandal();
                case "shoe_boot_dress": return Boot("shoe_boot_dress", 0.16f, false);
                case "shoe_platform": return Shoe("shoe_platform", 0.09f, 0.08f, 0.16f, true);
                case "hat_fedora": return Fedora("hat_fedora", 0.16f, 0.09f);
                case "hat_cowboy": return CowboyHat();
                case "hat_visor": return Visor();
                case "hat_bucket": return BucketHat();
                case "hat_headdress": return Headdress();
                case "hat_cap": return Cap();
                case "hat_straw": return Fedora("hat_straw", 0.18f, 0.08f);
                case "hat_tophat": return TopHat();
                case "acc_chain_thick": return Chain("acc_chain_thick", 0.018f, 0.11f);
                case "acc_chain_thin": return Chain("acc_chain_thin", 0.010f, 0.10f);
                case "acc_aviators": return Aviators();
                case "acc_cigar": return Cigar();
                case "acc_ring": return Ring();
                case "acc_fanny": return FannyPack();
                case "acc_bowtie": return BowTie();
                case "acc_necktie": return Necktie();
                case "acc_watch": return Watch();
                case "acc_badge": return Badge();
                default: return null;
            }
        }

        private static Mesh HairCap(string name, float radius, float height, float y)
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, y + height * 0.35f, -0.01f), radius, 10, 5, true);
            b.AddCylinder(new Vector3(0f, y, -0.01f), radius * 0.98f, height * 0.35f, 10, false, false);
            return Finish(b, name);
        }

        private static Mesh HairFade()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.16f, -0.01f), 0.112f, 10, 4, true);
            b.AddCylinder(new Vector3(0f, 0.10f, -0.01f), 0.108f, 0.112f, 0.08f, 10, false, false);
            return Finish(b, "hair_fade");
        }

        private static Mesh HairSlick()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.02f), 0.116f, 10, 5, true);
            b.AddBox(new Vector3(0f, 0.20f, -0.04f), new Vector3(0.16f, 0.05f, 0.14f));
            return Finish(b, "hair_slick");
        }

        private static Mesh HairPompadour()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.015f), 0.114f, 10, 5, true);
            b.AddSphere(new Vector3(0f, 0.24f, 0.05f), 0.07f, 8, 5);
            b.AddBox(new Vector3(0f, 0.20f, -0.06f), new Vector3(0.14f, 0.06f, 0.10f));
            return Finish(b, "hair_pompadour");
        }

        private static Mesh HairMullet()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.01f), 0.114f, 10, 4, true);
            b.AddBox(new Vector3(0f, 0.06f, -0.10f), new Vector3(0.14f, 0.16f, 0.06f));
            return Finish(b, "hair_mullet");
        }

        private static Mesh HairBob()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.01f), 0.125f, 10, 5, true);
            b.AddCylinder(new Vector3(0f, 0.08f, -0.01f), 0.128f, 0.12f, 10, false, false);
            return Finish(b, "hair_bob");
        }

        private static Mesh HairBun()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.01f), 0.114f, 10, 4, true);
            b.AddSphere(new Vector3(0f, 0.22f, -0.08f), 0.055f, 8, 5);
            return Finish(b, "hair_bun");
        }

        private static Mesh HairBraid()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.01f), 0.114f, 10, 4, true);
            b.AddCylinder(new Vector3(0f, 0.02f, -0.11f), 0.028f, 0.22f, 6, true, true);
            return Finish(b, "hair_braid");
        }

        private static Mesh HairLocs()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.16f, -0.01f), 0.12f, 10, 4, true);
            for (int i = 0; i < 7; i++)
            {
                float a = (i / 7f) * Mathf.PI - Mathf.PI * 0.5f;
                float x = Mathf.Sin(a) * 0.09f;
                float z = -0.04f - Mathf.Cos(a) * 0.04f;
                b.AddCylinder(new Vector3(x, 0.02f, z), 0.016f, 0.20f, 5, true, true);
            }
            return Finish(b, "hair_locs");
        }

        private static Mesh HairAfro()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddSphere(new Vector3(0f, 0.18f, -0.01f), 0.15f, 10, 7);
            return Finish(b, "hair_afro");
        }

        private static Mesh HairSidePart()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0.01f, 0.155f, -0.01f), 0.116f, 10, 5, true);
            b.AddBox(new Vector3(-0.04f, 0.20f, 0.01f), new Vector3(0.10f, 0.04f, 0.12f));
            return Finish(b, "hair_sidepart");
        }

        private static Mesh HairMohawk()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddBox(new Vector3(0f, 0.22f, -0.01f), new Vector3(0.035f, 0.12f, 0.20f));
            b.AddHemisphere(new Vector3(0f, 0.14f, -0.01f), 0.10f, 8, 3, true);
            return Finish(b, "hair_mohawk");
        }

        private static Mesh HairLong()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.01f), 0.118f, 10, 5, true);
            b.AddBox(new Vector3(0f, 0.02f, -0.09f), new Vector3(0.16f, 0.22f, 0.07f));
            return Finish(b, "hair_long");
        }

        private static Mesh HairUpdo()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddHemisphere(new Vector3(0f, 0.15f, -0.01f), 0.112f, 10, 4, true);
            b.AddSphere(new Vector3(0f, 0.26f, -0.02f), 0.06f, 8, 5);
            b.AddCylinder(new Vector3(0.05f, 0.24f, 0.02f), 0.012f, 0.10f, 5, true, true);
            b.AddCylinder(new Vector3(-0.05f, 0.24f, 0.02f), 0.012f, 0.10f, 5, true, true);
            return Finish(b, "hair_updo");
        }

        private static Mesh Shirt(string name, float width, float height, float depth, bool shortSleeve, bool collar)
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, -0.02f, 0.01f), new Vector3(width, height, depth));
            float sleeveLen = shortSleeve ? 0.10f : 0.22f;
            b.AddBox(new Vector3(width * 0.5f + sleeveLen * 0.45f, 0.08f, 0.01f), new Vector3(sleeveLen, 0.09f, 0.09f));
            b.AddBox(new Vector3(-(width * 0.5f + sleeveLen * 0.45f), 0.08f, 0.01f), new Vector3(sleeveLen, 0.09f, 0.09f));
            b.SetSubmesh(1);
            if (collar)
            {
                b.AddBox(new Vector3(0.04f, height * 0.42f, 0.05f), new Vector3(0.07f, 0.04f, 0.05f));
                b.AddBox(new Vector3(-0.04f, height * 0.42f, 0.05f), new Vector3(0.07f, 0.04f, 0.05f));
            }
            else
            {
                b.AddBox(new Vector3(0f, 0.02f, depth * 0.52f), new Vector3(0.03f, height * 0.7f, 0.01f));
            }
            return Finish(b, name);
        }

        private static Mesh Jacket(string name, float width, float height, float depth, bool stripe)
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, -0.04f, 0.01f), new Vector3(width, height, depth));
            b.AddBox(new Vector3(width * 0.5f + 0.10f, 0.06f, 0.01f), new Vector3(0.22f, 0.10f, 0.10f));
            b.AddBox(new Vector3(-(width * 0.5f + 0.10f), 0.06f, 0.01f), new Vector3(0.22f, 0.10f, 0.10f));
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0.05f, height * 0.38f, 0.05f), new Vector3(0.08f, 0.05f, 0.06f));
            b.AddBox(new Vector3(-0.05f, height * 0.38f, 0.05f), new Vector3(0.08f, 0.05f, 0.06f));
            if (stripe)
            {
                b.AddBox(new Vector3(width * 0.52f, -0.02f, 0.01f), new Vector3(0.02f, height * 0.9f, depth * 0.4f));
                b.AddBox(new Vector3(-width * 0.52f, -0.02f, 0.01f), new Vector3(0.02f, height * 0.9f, depth * 0.4f));
            }
            return Finish(b, name);
        }

        private static Mesh Tank(string name)
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddBox(new Vector3(0f, -0.02f, 0.01f), new Vector3(0.18f, 0.26f, 0.12f));
            b.AddBox(new Vector3(0.07f, 0.12f, 0.01f), new Vector3(0.04f, 0.08f, 0.04f));
            b.AddBox(new Vector3(-0.07f, 0.12f, 0.01f), new Vector3(0.04f, 0.08f, 0.04f));
            return Finish(b, name);
        }

        private static Mesh Vest(string name)
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, -0.02f, 0.015f), new Vector3(0.19f, 0.28f, 0.125f));
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.00f, 0.08f), new Vector3(0.04f, 0.22f, 0.015f));
            b.AddCylinder(new Vector3(0f, 0.06f, 0.09f), 0.012f, 0.01f, 6, true, true);
            b.AddCylinder(new Vector3(0f, -0.02f, 0.09f), 0.012f, 0.01f, 6, true, true);
            return Finish(b, name);
        }

        private static Mesh ShowgirlBodice()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, -0.02f, 0.01f), 0.11f, 0.10f, 0.24f, 8, false, false);
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.10f, 0.02f), new Vector3(0.16f, 0.03f, 0.08f));
            b.AddSphere(new Vector3(0.05f, 0.12f, 0.04f), 0.02f, 6, 4);
            b.AddSphere(new Vector3(-0.05f, 0.12f, 0.04f), 0.02f, 6, 4);
            return Finish(b, "top_showgirl");
        }

        private static Mesh Jumpsuit()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, 0.28f, 0.01f), new Vector3(0.22f, 0.36f, 0.14f));
            b.AddBox(new Vector3(0.20f, 0.36f, 0.01f), new Vector3(0.20f, 0.10f, 0.10f));
            b.AddBox(new Vector3(-0.20f, 0.36f, 0.01f), new Vector3(0.20f, 0.10f, 0.10f));
            b.AddBox(new Vector3(0.07f, -0.18f, 0.01f), new Vector3(0.10f, 0.55f, 0.11f));
            b.AddBox(new Vector3(-0.07f, -0.18f, 0.01f), new Vector3(0.10f, 0.55f, 0.11f));
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.42f, 0.06f), new Vector3(0.16f, 0.06f, 0.08f));
            b.AddBox(new Vector3(0f, 0.10f, 0.08f), new Vector3(0.18f, 0.03f, 0.02f));
            return Finish(b, "top_jumpsuit");
        }

        private static Mesh Pants(string name, float length, float legW, bool stripe)
        {
            var b = new WardrobeMeshBuilder(stripe ? 2 : 1);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, -0.04f, 0f), new Vector3(0.22f, 0.12f, 0.14f));
            b.AddBox(new Vector3(0.07f, -length * 0.5f, 0f), new Vector3(legW, length, 0.11f));
            b.AddBox(new Vector3(-0.07f, -length * 0.5f, 0f), new Vector3(legW, length, 0.11f));
            if (stripe)
            {
                b.SetSubmesh(1);
                b.AddBox(new Vector3(0.12f, -length * 0.5f, 0f), new Vector3(0.015f, length * 0.95f, 0.04f));
                b.AddBox(new Vector3(-0.12f, -length * 0.5f, 0f), new Vector3(0.015f, length * 0.95f, 0.04f));
            }
            return Finish(b, name);
        }

        private static Mesh Shorts(string name, float length)
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddBox(new Vector3(0f, -0.03f, 0f), new Vector3(0.22f, 0.10f, 0.14f));
            b.AddBox(new Vector3(0.07f, -length * 0.45f, 0f), new Vector3(0.10f, length, 0.12f));
            b.AddBox(new Vector3(-0.07f, -length * 0.45f, 0f), new Vector3(0.10f, length, 0.12f));
            return Finish(b, name);
        }

        private static Mesh Skirt()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddCylinder(new Vector3(0f, -0.16f, 0f), 0.14f, 0.11f, 0.32f, 8, false, false);
            return Finish(b, "bottom_skirt");
        }

        private static Mesh Shoe(string name, float height, float width, float length, bool platform)
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, height * 0.45f, length * 0.28f), new Vector3(width, height, length));
            b.SetSubmesh(1);
            float sole = platform ? 0.035f : 0.015f;
            b.AddBox(new Vector3(0f, sole * 0.5f, length * 0.28f), new Vector3(width * 1.05f, sole, length * 1.05f));
            return Finish(b, name);
        }

        private static Mesh Boot(string name, float shaft, bool pointed)
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, 0.04f, 0.05f), new Vector3(0.08f, 0.07f, pointed ? 0.20f : 0.16f));
            b.AddCylinder(new Vector3(0f, shaft * 0.5f, 0.0f), 0.05f, shaft, 8, true, false);
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.012f, 0.05f), new Vector3(0.085f, 0.02f, pointed ? 0.21f : 0.17f));
            return Finish(b, name);
        }

        private static Mesh Heel()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, 0.05f, 0.04f), new Vector3(0.06f, 0.04f, 0.14f));
            b.SetSubmesh(1);
            b.AddCylinder(new Vector3(0f, 0.03f, -0.02f), 0.012f, 0.06f, 6, true, true);
            return Finish(b, "shoe_heel");
        }

        private static Mesh Sandal()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.01f, 0.04f), new Vector3(0.07f, 0.015f, 0.16f));
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, 0.03f, 0.06f), new Vector3(0.065f, 0.015f, 0.03f));
            b.AddBox(new Vector3(0f, 0.035f, 0.00f), new Vector3(0.065f, 0.015f, 0.025f));
            return Finish(b, "shoe_sandal");
        }

        private static Mesh Fedora(string name, float brim, float crownH)
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, 0.18f + crownH * 0.5f, -0.01f), 0.10f, crownH, 10, true, false);
            b.SetSubmesh(1);
            b.AddCylinder(new Vector3(0f, 0.175f, -0.01f), brim, 0.015f, 12, true, true);
            b.AddCylinder(new Vector3(0f, 0.20f, -0.01f), 0.105f, 0.02f, 10, false, false);
            return Finish(b, name);
        }

        private static Mesh CowboyHat()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, 0.24f, -0.01f), 0.095f, 0.10f, 10, true, false);
            b.AddBox(new Vector3(0f, 0.29f, -0.01f), new Vector3(0.04f, 0.03f, 0.16f));
            b.SetSubmesh(1);
            b.AddCylinder(new Vector3(0f, 0.185f, -0.01f), 0.19f, 0.16f, 0.018f, 12, true, true);
            return Finish(b, "hat_cowboy");
        }

        private static Mesh Visor()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, 0.16f, -0.01f), 0.115f, 0.04f, 10, false, false);
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.15f, 0.10f), new Vector3(0.20f, 0.012f, 0.10f));
            return Finish(b, "hat_visor");
        }

        private static Mesh BucketHat()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddCylinder(new Vector3(0f, 0.20f, -0.01f), 0.12f, 0.10f, 0.10f, 10, true, false);
            b.AddCylinder(new Vector3(0f, 0.15f, -0.01f), 0.16f, 0.13f, 0.03f, 10, true, true);
            return Finish(b, "hat_bucket");
        }

        private static Mesh Headdress()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, 0.18f, -0.01f), 0.11f, 0.04f, 10, true, false);
            b.SetSubmesh(1);
            for (int i = 0; i < 7; i++)
            {
                float x = (i - 3) * 0.03f;
                b.AddCone(new Vector3(x, 0.20f, -0.02f), 0.018f, 0.16f + (i % 2) * 0.04f, 5);
            }
            return Finish(b, "hat_headdress");
        }

        private static Mesh Cap()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddHemisphere(new Vector3(0f, 0.16f, -0.01f), 0.115f, 10, 4, true);
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.155f, 0.10f), new Vector3(0.16f, 0.012f, 0.09f));
            return Finish(b, "hat_cap");
        }

        private static Mesh TopHat()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, 0.28f, -0.01f), 0.09f, 0.18f, 10, true, false);
            b.SetSubmesh(1);
            b.AddCylinder(new Vector3(0f, 0.185f, -0.01f), 0.15f, 0.016f, 12, true, true);
            return Finish(b, "hat_tophat");
        }

        private static Mesh Chain(string name, float tube, float radius)
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddTorus(new Vector3(0f, -0.04f, 0.02f), radius, tube, 12, 6, Vector3.up);
            return Finish(b, name);
        }

        private static Mesh Aviators()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0.045f, 0.07f, 0.11f), new Vector3(0.07f, 0.04f, 0.02f));
            b.AddBox(new Vector3(-0.045f, 0.07f, 0.11f), new Vector3(0.07f, 0.04f, 0.02f));
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0f, 0.075f, 0.11f), new Vector3(0.03f, 0.01f, 0.015f));
            b.AddBox(new Vector3(0.09f, 0.075f, 0.04f), new Vector3(0.015f, 0.01f, 0.12f));
            b.AddBox(new Vector3(-0.09f, 0.075f, 0.04f), new Vector3(0.015f, 0.01f, 0.12f));
            return Finish(b, "acc_aviators");
        }

        private static Mesh Cigar()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0.03f, 0.02f, 0.14f), new Vector3(0.022f, 0.022f, 0.10f));
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0.03f, 0.02f, 0.195f), new Vector3(0.024f, 0.024f, 0.016f));
            return Finish(b, "acc_cigar");
        }

        private static Mesh Ring()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddTorus(Vector3.zero, 0.014f, 0.004f, 8, 5, Vector3.right);
            b.AddSphere(new Vector3(0f, 0.016f, 0f), 0.008f, 6, 4);
            return Finish(b, "acc_ring");
        }

        private static Mesh FannyPack()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0f, 0.02f, 0.10f), new Vector3(0.16f, 0.10f, 0.06f));
            b.SetSubmesh(1);
            b.AddTorus(new Vector3(0f, 0.02f, 0.02f), 0.13f, 0.012f, 10, 5, Vector3.up);
            return Finish(b, "acc_fanny");
        }

        private static Mesh BowTie()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddBox(new Vector3(0.035f, 0.08f, 0.08f), new Vector3(0.05f, 0.03f, 0.02f));
            b.AddBox(new Vector3(-0.035f, 0.08f, 0.08f), new Vector3(0.05f, 0.03f, 0.02f));
            b.AddBox(new Vector3(0f, 0.08f, 0.085f), new Vector3(0.02f, 0.025f, 0.02f));
            return Finish(b, "acc_bowtie");
        }

        private static Mesh Necktie()
        {
            var b = new WardrobeMeshBuilder(1);
            b.AddBox(new Vector3(0f, 0.06f, 0.08f), new Vector3(0.03f, 0.04f, 0.02f));
            b.AddBox(new Vector3(0f, -0.04f, 0.085f), new Vector3(0.04f, 0.16f, 0.015f));
            return Finish(b, "acc_necktie");
        }

        private static Mesh Watch()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(1);
            b.AddTorus(Vector3.zero, 0.028f, 0.006f, 8, 5, Vector3.right);
            b.SetSubmesh(0);
            b.AddCylinder(new Vector3(0f, 0.02f, 0f), 0.016f, 0.01f, 8, true, true);
            return Finish(b, "acc_watch");
        }

        private static Mesh Badge()
        {
            var b = new WardrobeMeshBuilder(2);
            b.SetSubmesh(0);
            b.AddBox(new Vector3(0.07f, 0.04f, 0.08f), new Vector3(0.06f, 0.04f, 0.008f));
            b.SetSubmesh(1);
            b.AddBox(new Vector3(0.07f, 0.04f, 0.085f), new Vector3(0.05f, 0.012f, 0.004f));
            return Finish(b, "acc_badge");
        }

        private static Mesh Finish(WardrobeMeshBuilder builder, string name)
        {
            Mesh mesh = builder.ToMesh(name);
            mesh.hideFlags = HideFlags.DontSave;
            return mesh;
        }
    }
}
