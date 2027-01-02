using System.Collections.Generic;
using UnityEngine;

namespace Gabagool.PelicanMeals
{
    /// <summary>
    /// Builds the Pelican Meals exterior, rooftop pelican statue, and interior
    /// (fridge wall, kitchen warmers, ovens, packaging, counters) from primitives
    /// and the Pelican Meals brand textures in Resources/PelicanMeals.
    /// Local space: +X faces east toward South Main Street (front), +Z is north.
    /// </summary>
    public class PelicanMealsVisuals : MonoBehaviour
    {
        public const int MaxFridges = 18;
        public const int FridgeCapacity = 12;

        private readonly List<Renderer> _nightGlow = new List<Renderer>();
        private readonly List<Color> _nightGlowBase = new List<Color>();
        private readonly List<GameObject> _fridges = new List<GameObject>();
        private readonly List<List<GameObject>> _fridgeMeals = new List<List<GameObject>>();
        private readonly List<Light> _warmLights = new List<Light>();
        private readonly List<GameObject> _tierExtras = new List<GameObject>();
        private Material _statueOutline;
        private Material _statueWhite;
        private Material _marquee;
        private Light _statueLight;
        private Transform _statue;
        private float _glowPulse;
        private int _shownTier = -1;
        private int _shownStock = -1;

        public Transform DropOffMarker { get; private set; }

        public static PelicanMealsVisuals Build(Transform root)
        {
            var v = root.gameObject.AddComponent<PelicanMealsVisuals>();
            v.BuildAll();
            return v;
        }

        private void BuildAll()
        {
            BuildShell();
            BuildExteriorDetails();
            BuildStatue();
            BuildInterior();
        }

        // ---------------------------------------------------------------- shell
        private void BuildShell()
        {
            Transform t = transform;
            Material black = PelicanMealsLayout.Lit("PM_Black", PelicanMealsLayout.Black, 0.5f);
            Material orange = PelicanMealsLayout.Lit("PM_Orange", PelicanMealsLayout.Orange, 0.4f);
            Material pale = PelicanMealsLayout.Lit("PM_Pale", PelicanMealsLayout.Pale, 0.3f);
            Material white = PelicanMealsLayout.Lit("PM_White", PelicanMealsLayout.White, 0.3f);
            Material floor = PelicanMealsLayout.Lit("PM_Floor", new Color(0.86f, 0.84f, 0.8f), 0.6f);
            Material glass = PelicanMealsLayout.Transparent("PM_Glass", new Color(0.7f, 0.85f, 0.95f, 0.28f));

            const float hd = PelicanMealsLayout.HalfDepth;
            const float hw = PelicanMealsLayout.HalfWidth;
            const float h = PelicanMealsLayout.WallHeight;

            PelicanMealsLayout.Box(t, "Floor", new Vector3(0f, 0.05f, 0f), new Vector3(hd * 2f, 0.1f, hw * 2f), floor);
            PelicanMealsLayout.Box(t, "Sidewalk", new Vector3(hd + 3f, 0.03f, 0f), new Vector3(6f, 0.06f, hw * 2f + 6f), pale);
            PelicanMealsLayout.Box(t, "Roof", new Vector3(0f, h + 0.15f, 0f), new Vector3(hd * 2f + 0.6f, 0.3f, hw * 2f + 0.6f), black);

            // Back wall and side walls: black base with orange band and pale upper panels.
            PelicanMealsLayout.Box(t, "Wall_Back", new Vector3(-hd, h * 0.5f, 0f), new Vector3(0.3f, h, hw * 2f), black);
            PelicanMealsLayout.Box(t, "Wall_North", new Vector3(0f, h * 0.5f, hw), new Vector3(hd * 2f, h, 0.3f), black);
            PelicanMealsLayout.Box(t, "Wall_South", new Vector3(0f, h * 0.5f, -hw), new Vector3(hd * 2f, h, 0.3f), black);
            PelicanMealsLayout.Box(t, "Band_Back", new Vector3(-hd - 0.17f, 4.6f, 0f), new Vector3(0.06f, 0.9f, hw * 2f), orange, false);
            PelicanMealsLayout.Box(t, "Band_North", new Vector3(0f, 4.6f, hw + 0.17f), new Vector3(hd * 2f, 0.9f, 0.06f), orange, false);
            PelicanMealsLayout.Box(t, "Band_South", new Vector3(0f, 4.6f, -hw - 0.17f), new Vector3(hd * 2f, 0.9f, 0.06f), orange, false);
            PelicanMealsLayout.Box(t, "Pale_North", new Vector3(0f, 2.2f, hw + 0.17f), new Vector3(hd * 2f - 2f, 2.6f, 0.04f), pale, false);
            PelicanMealsLayout.Box(t, "Pale_South", new Vector3(0f, 2.2f, -hw - 0.17f), new Vector3(hd * 2f - 2f, 2.6f, 0.04f), pale, false);

            // Front wall: glass storefront with a 4 m door opening in the middle.
            const float doorHalf = 2f;
            float sideLen = hw - doorHalf;
            float sideCenter = doorHalf + sideLen * 0.5f;
            PelicanMealsLayout.Box(t, "Front_Glass_N", new Vector3(hd, 1.7f, sideCenter), new Vector3(0.12f, 3.4f, sideLen), glass);
            PelicanMealsLayout.Box(t, "Front_Glass_S", new Vector3(hd, 1.7f, -sideCenter), new Vector3(0.12f, 3.4f, sideLen), glass);
            PelicanMealsLayout.Box(t, "Front_Top", new Vector3(hd, 3.4f + (h - 3.4f) * 0.5f, 0f), new Vector3(0.3f, h - 3.4f, hw * 2f), black);
            PelicanMealsLayout.Box(t, "Front_DoorHeader", new Vector3(hd, 3.2f, 0f), new Vector3(0.3f, 0.4f, doorHalf * 2f), black);
            PelicanMealsLayout.Box(t, "Front_Corner_N", new Vector3(hd, h * 0.5f, hw - 0.4f), new Vector3(0.4f, h, 0.8f), orange);
            PelicanMealsLayout.Box(t, "Front_Corner_S", new Vector3(hd, h * 0.5f, -hw + 0.4f), new Vector3(0.4f, h, 0.8f), orange);
            PelicanMealsLayout.Box(t, "Front_Band", new Vector3(hd + 0.17f, 5.3f, 0f), new Vector3(0.06f, 0.5f, hw * 2f), orange, false);
            PelicanMealsLayout.Box(t, "Front_Base_N", new Vector3(hd + 0.05f, 0.2f, sideCenter), new Vector3(0.2f, 0.4f, sideLen), white, false);
            PelicanMealsLayout.Box(t, "Front_Base_S", new Vector3(hd + 0.05f, 0.2f, -sideCenter), new Vector3(0.2f, 0.4f, sideLen), white, false);

            // Ceiling so the interior reads as indoors.
            PelicanMealsLayout.Box(t, "Ceiling", new Vector3(0f, PelicanMealsLayout.CeilingHeight, 0f), new Vector3(hd * 2f - 0.3f, 0.1f, hw * 2f - 0.3f), white, false);

            // Interior wall finish (pale) just inside the black shell.
            PelicanMealsLayout.Box(t, "Inner_Back", new Vector3(-hd + 0.18f, 2f, 0f), new Vector3(0.04f, 4f, hw * 2f - 0.4f), pale, false);
            PelicanMealsLayout.Box(t, "Inner_North", new Vector3(0f, 2f, hw - 0.18f), new Vector3(hd * 2f - 0.4f, 4f, 0.04f), pale, false);
            PelicanMealsLayout.Box(t, "Inner_South", new Vector3(0f, 2f, -hw + 0.18f), new Vector3(hd * 2f - 0.4f, 4f, 0.04f), pale, false);
        }

        private void BuildExteriorDetails()
        {
            Transform t = transform;
            const float hd = PelicanMealsLayout.HalfDepth;
            const float hw = PelicanMealsLayout.HalfWidth;
            Material black = PelicanMealsLayout.Lit("PM_Black", PelicanMealsLayout.Black, 0.5f);
            Material orange = PelicanMealsLayout.Lit("PM_Orange", PelicanMealsLayout.Orange, 0.4f);
            Material white = PelicanMealsLayout.Lit("PM_White", PelicanMealsLayout.White, 0.3f);

            // Marquee with the real logo above the entrance.
            PelicanMealsLayout.Box(t, "Marquee_Back", new Vector3(hd + 0.25f, 4.45f, 0f), new Vector3(0.2f, 1.5f, 12f), black, false);
            _marquee = PelicanMealsLayout.Emissive("PM_Marquee", PelicanMealsLayout.Orange, PelicanMealsLayout.Orange * 1.5f);
            PelicanMealsLayout.Box(t, "Marquee_TrimTop", new Vector3(hd + 0.36f, 5.22f, 0f), new Vector3(0.04f, 0.08f, 12f), _marquee, false);
            PelicanMealsLayout.Box(t, "Marquee_TrimBottom", new Vector3(hd + 0.36f, 3.68f, 0f), new Vector3(0.04f, 0.08f, 12f), _marquee, false);
            TrackGlow(_marquee, PelicanMealsLayout.Orange * 1.5f);

            Texture2D logo = PelicanMealsLayout.LoadTexture("pelican_logo");
            Material logoMat = PelicanMealsLayout.Textured("PM_Logo", logo, Color.white);
            if (logo != null)
            {
                logoMat = PelicanMealsLayout.Transparent("PM_Logo", Color.white);
                if (logoMat.HasProperty("_BaseMap")) logoMat.SetTexture("_BaseMap", logo);
                if (logoMat.HasProperty("_MainTex")) logoMat.SetTexture("_MainTex", logo);
                logoMat.EnableKeyword("_EMISSION");
                if (logoMat.HasProperty("_EmissionMap")) logoMat.SetTexture("_EmissionMap", logo);
                if (logoMat.HasProperty("_EmissionColor")) logoMat.SetColor("_EmissionColor", Color.white * 0.9f);
            }
            // Quad faces -Z by default? Unity quad front faces -Z; rotate so it faces +X.
            PelicanMealsLayout.Quad(t, "Logo_Front", new Vector3(hd + 0.38f, 4.45f, -4.6f), new Vector2(1.35f, 1.45f), logoMat, -90f);
            var marqueeText = PelicanMealsLayout.Text(t, "Marquee_Text", "PELICAN MEALS", new Vector3(hd + 0.4f, 4.62f, 1.3f), 90f, 0.32f, PelicanMealsLayout.White);
            marqueeText.color = Color.white;
            PelicanMealsLayout.Text(t, "Marquee_Tagline", "FLORIDA FRESH, VEGAS SHOWTIME", new Vector3(hd + 0.4f, 4.05f, 1.3f), 90f, 0.12f, PelicanMealsLayout.Amber);

            // Logo on the side walls too.
            PelicanMealsLayout.Quad(t, "Logo_North", new Vector3(-4f, 3.2f, hw + 0.22f), new Vector2(2.2f, 2.4f), logoMat, 0f);
            PelicanMealsLayout.Quad(t, "Logo_South", new Vector3(-4f, 3.2f, -hw - 0.22f), new Vector2(2.2f, 2.4f), logoMat, 180f);

            // Purchase podium outside the front door.
            PelicanMealsLayout.Box(t, "PurchasePodium", new Vector3(hd + 4f, 0.55f, 3.2f), new Vector3(0.8f, 1.1f, 0.8f), black);
            PelicanMealsLayout.Box(t, "PurchasePodium_Top", new Vector3(hd + 4f, 1.13f, 3.2f), new Vector3(0.9f, 0.06f, 0.9f), orange, false);
            PelicanMealsLayout.Text(t, "PurchasePodium_Text", "PELICAN MEALS\nFOR SALE", new Vector3(hd + 4.42f, 1.6f, 3.2f), 90f, 0.08f, PelicanMealsLayout.White);
            var beacon = PelicanMealsLayout.Prim(PrimitiveType.Sphere, t, "OwnerBeacon", new Vector3(hd + 4f, 2.3f, 3.2f), Vector3.one * 0.35f, white);
            beacon.transform.localPosition = new Vector3(hd + 4f, 2.3f, 3.2f);

            // Parapet trim.
            PelicanMealsLayout.Box(t, "Parapet_Front", new Vector3(hd + 0.2f, PelicanMealsLayout.WallHeight + 0.6f, 0f), new Vector3(0.2f, 0.6f, hw * 2f + 0.6f), orange, false);
        }

        // --------------------------------------------------------------- statue
        private void BuildStatue()
        {
            // Plain placeholder statue, about 14 m tall, for Joe's team to reskin.
            Transform t = transform;
            var s = new GameObject("PelicanStatuePlaceholder").transform;
            s.SetParent(t, false);
            s.localPosition = new Vector3(-6f, PelicanMealsLayout.WallHeight + 0.3f, 0f);
            _statue = s;

            _statueWhite = PelicanMealsLayout.Emissive("PM_StatuePlaceholder", new Color(0.92f, 0.92f, 0.9f), Color.white * 0.3f);
            _statueOutline = PelicanMealsLayout.Emissive("PM_StatueBase", PelicanMealsLayout.Orange, PelicanMealsLayout.Orange * 0.3f);
            Material beak = PelicanMealsLayout.Lit("PM_Beak", PelicanMealsLayout.Orange, 0.4f);

            PelicanMealsLayout.Box(s, "Pedestal", new Vector3(0f, 0.6f, 0f), new Vector3(4.5f, 1.2f, 4.5f), _statueOutline);
            PelicanMealsLayout.Prim(PrimitiveType.Capsule, s, "Body", new Vector3(0f, 6.2f, 0f), new Vector3(4.2f, 5.0f, 3.8f), _statueWhite);
            PelicanMealsLayout.Prim(PrimitiveType.Sphere, s, "Head", new Vector3(0.6f, 11.6f, 0f), new Vector3(2.4f, 2.2f, 2.2f), _statueWhite);
            PelicanMealsLayout.Box(s, "Beak", new Vector3(3.0f, 11.4f, 0f), new Vector3(3.0f, 0.5f, 0.9f), beak, false);
            PelicanMealsLayout.Box(s, "Wing_N", new Vector3(-0.3f, 6.6f, 2.6f), new Vector3(1.2f, 4.0f, 1.2f), _statueWhite, false);
            PelicanMealsLayout.Box(s, "Wing_S", new Vector3(-0.3f, 6.6f, -2.6f), new Vector3(1.2f, 4.0f, 1.2f), _statueWhite, false);

            var lightGo = new GameObject("Statue_Light");
            lightGo.transform.SetParent(s, false);
            lightGo.transform.localPosition = new Vector3(6f, 8f, 0f);
            _statueLight = lightGo.AddComponent<Light>();
            _statueLight.type = LightType.Point;
            _statueLight.color = Color.white;
            _statueLight.range = 40f;
            _statueLight.intensity = 0f;
        }

        // ------------------------------------------------------------- interior
        private void BuildInterior()
        {
            Transform t = transform;
            Material black = PelicanMealsLayout.Lit("PM_Black", PelicanMealsLayout.Black, 0.5f);
            Material orange = PelicanMealsLayout.Lit("PM_Orange", PelicanMealsLayout.Orange, 0.4f);
            Material steel = PelicanMealsLayout.Lit("PM_Steel", new Color(0.75f, 0.76f, 0.78f), 0.8f);
            Material white = PelicanMealsLayout.Lit("PM_White", PelicanMealsLayout.White, 0.3f);

            BuildFridgeWall();

            // Header sign above the fridge row.
            PelicanMealsLayout.Box(t, "GrabGo_SignBack", new Vector3(9.0f, 3.75f, 0f), new Vector3(0.1f, 0.7f, 13f), black, false);
            PelicanMealsLayout.Text(t, "GrabGo_Sign", "GRAB & GO - FRESH MEALS", new Vector3(9.07f, 3.75f, 0f), 90f, 0.16f, PelicanMealsLayout.Orange);

            // Storefront counters (checkout / hot pickup) north side, meal-plan desk south side.
            PelicanMealsLayout.Box(t, "HotPickupCounter", new Vector3(3.5f, 0.55f, 10.5f), new Vector3(1.2f, 1.1f, 6f), black);
            PelicanMealsLayout.Box(t, "HotPickupCounter_Top", new Vector3(3.5f, 1.13f, 10.5f), new Vector3(1.3f, 0.06f, 6.1f), orange, false);
            PelicanMealsLayout.Text(t, "HotPickup_Sign", "HOT PICKUP", new Vector3(4.12f, 1.45f, 10.5f), 90f, 0.1f, PelicanMealsLayout.White);
            PelicanMealsLayout.Box(t, "MealPlanDesk", new Vector3(3.5f, 0.55f, -10.5f), new Vector3(1.2f, 1.1f, 5f), black);
            PelicanMealsLayout.Box(t, "MealPlanDesk_Top", new Vector3(3.5f, 1.13f, -10.5f), new Vector3(1.3f, 0.06f, 5.1f), white, false);
            PelicanMealsLayout.Text(t, "MealPlan_Sign", "MEAL PLANS", new Vector3(4.12f, 1.45f, -10.5f), 90f, 0.1f, PelicanMealsLayout.Orange);
            PelicanMealsLayout.Text(t, "Rule_Sign", "Cold meals: grab & go.  Hot meals: warm at pickup.", new Vector3(14.8f, 3.0f, 0f), -90f, 0.1f, PelicanMealsLayout.Black);

            // Display warmer beside hot pickup.
            BuildDisplayWarmer(new Vector3(3.5f, 0f, 5.8f));

            // Heat lamps over hot pickup counter.
            Material lampGlow = PelicanMealsLayout.Emissive("PM_HeatLamp", PelicanMealsLayout.Amber, PelicanMealsLayout.Amber * 3f);
            for (int i = 0; i < 3; i++)
            {
                float z = 8.5f + i * 2f;
                PelicanMealsLayout.Prim(PrimitiveType.Cylinder, t, "HeatLamp_Rod", new Vector3(3.5f, 3.6f, z), new Vector3(0.05f, 0.5f, 0.05f), black);
                var dome = PelicanMealsLayout.Prim(PrimitiveType.Sphere, t, "HeatLamp", new Vector3(3.5f, 3.0f, z), new Vector3(0.7f, 0.45f, 0.7f), lampGlow);
                AddWarmLight(new Vector3(3.5f, 2.7f, z), 5f, 2.2f);
            }

            BuildKitchen();
            BuildPackaging();
            BuildPrepLine();

            // Interior ceiling lights.
            Material tube = PelicanMealsLayout.Emissive("PM_Tube", Color.white, Color.white * 1.2f);
            for (int i = 0; i < 4; i++)
            {
                float x = -10f + i * 6f;
                PelicanMealsLayout.Box(t, "CeilingLight", new Vector3(x, PelicanMealsLayout.CeilingHeight - 0.1f, 0f), new Vector3(0.3f, 0.06f, 20f), tube, false);
            }
            var interiorLight = new GameObject("Interior_Fill");
            interiorLight.transform.SetParent(t, false);
            interiorLight.transform.localPosition = new Vector3(0f, 3.6f, 0f);
            var il = interiorLight.AddComponent<Light>();
            il.type = LightType.Point;
            il.range = 30f;
            il.intensity = 2.2f;
            il.color = new Color(1f, 0.97f, 0.92f);
            var interiorLight2 = new GameObject("Interior_Fill_Front");
            interiorLight2.transform.SetParent(t, false);
            interiorLight2.transform.localPosition = new Vector3(11f, 3.6f, 0f);
            var il2 = interiorLight2.AddComponent<Light>();
            il2.type = LightType.Point;
            il2.range = 18f;
            il2.intensity = 1.8f;
            il2.color = new Color(0.9f, 0.95f, 1f);
        }

        private void BuildFridgeWall()
        {
            Transform t = transform;
            Material frame = PelicanMealsLayout.Lit("PM_FridgeFrame", new Color(0.05f, 0.05f, 0.06f), 0.6f);
            Material glass = PelicanMealsLayout.Transparent("PM_FridgeGlass", new Color(0.75f, 0.9f, 1f, 0.18f));
            Material led = PelicanMealsLayout.Emissive("PM_FridgeLed", PelicanMealsLayout.Orange, PelicanMealsLayout.Orange * 2.2f);
            Material shelf = PelicanMealsLayout.Lit("PM_Shelf", new Color(0.8f, 0.82f, 0.85f), 0.7f);
            Material tray = PelicanMealsLayout.Lit("PM_Tray", new Color(0.04f, 0.04f, 0.04f), 0.4f);
            Material inside = PelicanMealsLayout.Emissive("PM_FridgeInside", new Color(0.9f, 0.95f, 1f), new Color(0.55f, 0.62f, 0.7f));

            const float fridgeW = 1.2f;
            const float fridgeH = 4.0f;
            const float fridgeD = 0.9f;
            const float rowX = 8.0f; // just inside the entrance, facing the door (+X)

            for (int i = 0; i < MaxFridges; i++)
            {
                // First 10 centered; extras extend outward alternating sides.
                float z;
                if (i < 10) z = (i - 4.5f) * fridgeW;
                else
                {
                    int extra = i - 10;
                    int slot = 5 + extra / 2;
                    z = (extra % 2 == 0 ? 1f : -1f) * (slot + 0.5f) * fridgeW;
                }

                var fridge = new GameObject("Fridge_" + (i + 1).ToString("00"));
                fridge.transform.SetParent(t, false);
                fridge.transform.localPosition = new Vector3(rowX, 0f, z);
                Transform f = fridge.transform;

                PelicanMealsLayout.Box(f, "Back", new Vector3(-fridgeD * 0.5f, fridgeH * 0.5f, 0f), new Vector3(0.06f, fridgeH, fridgeW), inside);
                PelicanMealsLayout.Box(f, "Side_N", new Vector3(0f, fridgeH * 0.5f, fridgeW * 0.5f), new Vector3(fridgeD, fridgeH, 0.06f), frame);
                PelicanMealsLayout.Box(f, "Side_S", new Vector3(0f, fridgeH * 0.5f, -fridgeW * 0.5f), new Vector3(fridgeD, fridgeH, 0.06f), frame);
                PelicanMealsLayout.Box(f, "Top", new Vector3(0f, fridgeH, 0f), new Vector3(fridgeD, 0.1f, fridgeW), frame);
                PelicanMealsLayout.Box(f, "Bottom", new Vector3(0f, 0.1f, 0f), new Vector3(fridgeD, 0.2f, fridgeW), frame);
                PelicanMealsLayout.Box(f, "GlassDoor", new Vector3(fridgeD * 0.5f, fridgeH * 0.5f, 0f), new Vector3(0.03f, fridgeH - 0.2f, fridgeW - 0.08f), glass, false);
                PelicanMealsLayout.Box(f, "DoorFrame_Top", new Vector3(fridgeD * 0.5f, fridgeH - 0.08f, 0f), new Vector3(0.06f, 0.12f, fridgeW), frame, false);
                PelicanMealsLayout.Box(f, "DoorFrame_Bottom", new Vector3(fridgeD * 0.5f, 0.22f, 0f), new Vector3(0.06f, 0.12f, fridgeW), frame, false);
                PelicanMealsLayout.Box(f, "Handle", new Vector3(fridgeD * 0.5f + 0.06f, fridgeH * 0.5f, fridgeW * 0.5f - 0.12f), new Vector3(0.05f, 1.2f, 0.05f), shelf, false);
                PelicanMealsLayout.Box(f, "LedStrip", new Vector3(fridgeD * 0.5f + 0.01f, fridgeH + 0.02f, 0f), new Vector3(0.05f, 0.06f, fridgeW), led, false);
                // Collider for the whole fridge.
                var col = fridge.AddComponent<BoxCollider>();
                col.center = new Vector3(0f, fridgeH * 0.5f, 0f);
                col.size = new Vector3(fridgeD, fridgeH, fridgeW);

                var meals = new List<GameObject>();
                // 4 shelves x 3 meals, plus a decorative back row.
                for (int s = 0; s < 4; s++)
                {
                    float y = 0.35f + s * 0.92f;
                    PelicanMealsLayout.Box(f, "Shelf_" + s, new Vector3(0f, y, 0f), new Vector3(fridgeD - 0.1f, 0.04f, fridgeW - 0.1f), shelf, false);
                    for (int m = 0; m < 3; m++)
                    {
                        float mz = (m - 1) * 0.36f;
                        var meal = PelicanMealsLayout.Box(f, "Meal", new Vector3(0.12f, y + 0.09f, mz), new Vector3(0.42f, 0.14f, 0.32f), tray, false);
                        meals.Add(meal);
                        // back row decoration
                        var back = PelicanMealsLayout.Box(f, "MealBack", new Vector3(-0.25f, y + 0.09f, mz), new Vector3(0.3f, 0.14f, 0.32f), tray, false);
                        meals.Add(back);
                    }
                }
                _fridges.Add(fridge);
                _fridgeMeals.Add(meals);
                fridge.SetActive(i < 10);
            }
        }

        private void BuildDisplayWarmer(Vector3 pos)
        {
            Transform t = transform;
            Material black = PelicanMealsLayout.Lit("PM_Black", PelicanMealsLayout.Black, 0.5f);
            Material glass = PelicanMealsLayout.Transparent("PM_WarmGlass", new Color(1f, 0.85f, 0.6f, 0.22f));
            Material orange = PelicanMealsLayout.Lit("PM_Orange", PelicanMealsLayout.Orange, 0.4f);
            Material tray = PelicanMealsLayout.Lit("PM_Tray", new Color(0.04f, 0.04f, 0.04f), 0.4f);
            Material warm = PelicanMealsLayout.Emissive("PM_WarmGlow", PelicanMealsLayout.Amber, PelicanMealsLayout.Amber * 2.5f);
            var w = new GameObject("DisplayWarmer").transform;
            w.SetParent(t, false);
            w.localPosition = pos;
            PelicanMealsLayout.Box(w, "Base", new Vector3(0f, 0.5f, 0f), new Vector3(1.2f, 1.0f, 2.4f), black);
            PelicanMealsLayout.Box(w, "Trim", new Vector3(0.61f, 0.95f, 0f), new Vector3(0.02f, 0.08f, 2.4f), orange, false);
            for (int s = 0; s < 2; s++)
            {
                float y = 1.05f + s * 0.45f;
                PelicanMealsLayout.Box(w, "WarmShelf", new Vector3(0f, y, 0f), new Vector3(1.1f, 0.03f, 2.3f), warm, false);
                for (int m = 0; m < 3; m++)
                    PelicanMealsLayout.Box(w, "WarmMeal", new Vector3(0f, y + 0.08f, (m - 1) * 0.7f), new Vector3(0.6f, 0.12f, 0.55f), tray, false);
            }
            PelicanMealsLayout.Box(w, "Glass", new Vector3(0f, 1.5f, 0f), new Vector3(1.2f, 1.0f, 2.4f), glass, false);
            PelicanMealsLayout.Box(w, "Top", new Vector3(0f, 2.02f, 0f), new Vector3(1.25f, 0.06f, 2.45f), black, false);
            AddWarmLight(pos + new Vector3(0f, 1.6f, 0f), 4f, 2f);
            AddSteam(pos + new Vector3(0f, 1.6f, 0f), 6f);
            PelicanMealsLayout.Text(w, "Warmer_Sign", "DISPLAY WARMER", new Vector3(0.64f, 2.2f, 0f), 90f, 0.07f, PelicanMealsLayout.Amber);
        }

        private void BuildKitchen()
        {
            Transform t = transform;
            Material steel = PelicanMealsLayout.Lit("PM_Steel", new Color(0.75f, 0.76f, 0.78f), 0.8f);
            Material black = PelicanMealsLayout.Lit("PM_Black", PelicanMealsLayout.Black, 0.5f);
            Material glow = PelicanMealsLayout.Emissive("PM_OvenGlow", new Color(1f, 0.55f, 0.15f), new Color(1f, 0.45f, 0.1f) * 3f);
            Material glass = PelicanMealsLayout.Transparent("PM_OvenGlass", new Color(1f, 0.7f, 0.4f, 0.35f));
            Material orange = PelicanMealsLayout.Lit("PM_Orange", PelicanMealsLayout.Orange, 0.4f);

            // Oven bank on the back wall, north half.
            for (int i = 0; i < 3; i++)
            {
                float z = 5f + i * 3.2f;
                var oven = new GameObject("Oven_" + (i + 1)).transform;
                oven.SetParent(t, false);
                oven.localPosition = new Vector3(-13.6f, 0f, z);
                PelicanMealsLayout.Box(oven, "Body", new Vector3(0f, 1.0f, 0f), new Vector3(1.6f, 2.0f, 2.8f), steel);
                PelicanMealsLayout.Box(oven, "Glow", new Vector3(0.81f, 1.1f, 0f), new Vector3(0.02f, 1.0f, 2.0f), glow, false);
                PelicanMealsLayout.Box(oven, "Door", new Vector3(0.84f, 1.1f, 0f), new Vector3(0.02f, 1.1f, 2.1f), glass, false);
                PelicanMealsLayout.Box(oven, "Handle", new Vector3(0.9f, 1.75f, 0f), new Vector3(0.08f, 0.08f, 2.2f), black, false);
                PelicanMealsLayout.Box(oven, "Trim", new Vector3(0.82f, 0.35f, 0f), new Vector3(0.03f, 0.1f, 2.6f), orange, false);
                AddWarmLight(new Vector3(-12.4f, 1.3f, z), 5f, 2.5f);
                AddSteam(new Vector3(-12.7f, 2.1f, z), 5f);
            }
            PelicanMealsLayout.Text(t, "Oven_Sign", "OVENS", new Vector3(-14.75f, 3.2f, 8f), 90f, 0.14f, PelicanMealsLayout.Orange);

            // Warming station: counter with heat lamps and warmers, middle-back.
            var station = new GameObject("WarmingStation").transform;
            station.SetParent(t, false);
            station.localPosition = new Vector3(-8.5f, 0f, 6f);
            PelicanMealsLayout.Box(station, "Counter", new Vector3(0f, 0.5f, 0f), new Vector3(2.0f, 1.0f, 6f), steel);
            PelicanMealsLayout.Box(station, "Counter_Trim", new Vector3(1.01f, 0.9f, 0f), new Vector3(0.02f, 0.1f, 6f), orange, false);
            Material lampGlow = PelicanMealsLayout.Emissive("PM_HeatLamp", PelicanMealsLayout.Amber, PelicanMealsLayout.Amber * 3f);
            Material tray = PelicanMealsLayout.Lit("PM_Tray", new Color(0.04f, 0.04f, 0.04f), 0.4f);
            for (int i = 0; i < 4; i++)
            {
                float z = -2.25f + i * 1.5f;
                PelicanMealsLayout.Prim(PrimitiveType.Cylinder, station, "HeatLamp_Rod", new Vector3(0f, 3.3f, z), new Vector3(0.05f, 0.9f, 0.05f), black);
                PelicanMealsLayout.Prim(PrimitiveType.Sphere, station, "HeatLamp", new Vector3(0f, 2.35f, z), new Vector3(0.75f, 0.45f, 0.75f), lampGlow);
                PelicanMealsLayout.Box(station, "HotMeal", new Vector3(0f, 1.06f, z), new Vector3(0.7f, 0.12f, 0.9f), tray, false);
            }
            AddWarmLight(new Vector3(-8.5f, 2.0f, 6f), 7f, 3f);
            AddSteam(new Vector3(-8.5f, 1.2f, 6f), 10f);
            PelicanMealsLayout.Text(station, "Warming_Sign", "WARMING STATION", new Vector3(0f, 3.9f, 0f), 90f, 0.12f, PelicanMealsLayout.Amber);

            // Second display warmer in the kitchen.
            BuildDisplayWarmer(new Vector3(-8.5f, 0f, 11.5f));
        }

        private void BuildPackaging()
        {
            Transform t = transform;
            Material steel = PelicanMealsLayout.Lit("PM_Steel", new Color(0.75f, 0.76f, 0.78f), 0.8f);
            Material orange = PelicanMealsLayout.Lit("PM_Orange", PelicanMealsLayout.Orange, 0.4f);
            Material white = PelicanMealsLayout.Lit("PM_White", PelicanMealsLayout.White, 0.3f);
            Material black = PelicanMealsLayout.Lit("PM_Black", PelicanMealsLayout.Black, 0.5f);
            var p = new GameObject("PackagingArea").transform;
            p.SetParent(t, false);
            p.localPosition = new Vector3(-6f, 0f, -8f);
            // Packing belt.
            PelicanMealsLayout.Box(p, "Belt", new Vector3(0f, 0.9f, 0f), new Vector3(2.0f, 0.12f, 9f), black);
            PelicanMealsLayout.Box(p, "Belt_Base", new Vector3(0f, 0.42f, 0f), new Vector3(1.8f, 0.84f, 8.8f), steel);
            for (int i = 0; i < 6; i++)
            {
                float z = -3.75f + i * 1.5f;
                PelicanMealsLayout.Box(p, "PackedMeal", new Vector3(0f, 1.03f, z), new Vector3(0.8f, 0.14f, 0.9f), black, false);
            }
            // Bag stacks and lid stacks.
            for (int i = 0; i < 3; i++)
            {
                PelicanMealsLayout.Box(p, "BagStack", new Vector3(2.2f, 0.3f + i * 0.02f, -3f + i * 0.1f), new Vector3(0.6f, 0.5f, 0.5f), orange, false);
                PelicanMealsLayout.Box(p, "LidStack", new Vector3(2.2f, 0.1f + i * 0.05f, 3f), new Vector3(0.8f, 0.04f, 0.9f), white, false);
            }
            PelicanMealsLayout.Text(p, "Packaging_Sign", "PACKAGING", new Vector3(0f, 3.2f, 0f), 90f, 0.12f, PelicanMealsLayout.Orange);

            // Cold staging counter for fridge restock trays.
            var staging = new GameObject("StagingCounter").transform;
            staging.SetParent(t, false);
            staging.localPosition = new Vector3(-12.5f, 0f, -8f);
            PelicanMealsLayout.Box(staging, "Counter", new Vector3(0f, 0.5f, 0f), new Vector3(1.6f, 1.0f, 5f), steel);
            for (int i = 0; i < 4; i++)
                PelicanMealsLayout.Box(staging, "RestockTray", new Vector3(0f, 1.08f, -1.8f + i * 1.2f), new Vector3(1.0f, 0.16f, 1.0f), black, false);
            PelicanMealsLayout.Text(staging, "Staging_Sign", "FRIDGE RESTOCK TRAYS", new Vector3(0.85f, 2.0f, 0f), 90f, 0.09f, PelicanMealsLayout.White);
        }

        private void BuildPrepLine()
        {
            Transform t = transform;
            Material steel = PelicanMealsLayout.Lit("PM_Steel", new Color(0.75f, 0.76f, 0.78f), 0.8f);
            Color[] colors = { PelicanMealsLayout.Orange, PelicanMealsLayout.Amber, new Color(0.3f, 0.7f, 0.35f), new Color(0.85f, 0.25f, 0.25f) };
            for (int i = 0; i < 4; i++)
            {
                float z = -15f + i * 3.2f + 4.5f;
                var st = new GameObject("PrepStation_" + (i + 1)).transform;
                st.SetParent(t, false);
                st.localPosition = new Vector3(-11.5f, 0f, z - 4f);
                PelicanMealsLayout.Box(st, "Table", new Vector3(0f, 0.48f, 0f), new Vector3(2.2f, 0.96f, 2.8f), steel);
                PelicanMealsLayout.Box(st, "Table_Color", new Vector3(1.11f, 0.8f, 0f), new Vector3(0.02f, 0.2f, 2.8f), PelicanMealsLayout.Lit("PM_Prep" + i, colors[i]), false);
            }
            PelicanMealsLayout.Text(t, "Prep_Sign", "PREP LINE", new Vector3(-14.75f, 3.6f, -8f), 90f, 0.14f, PelicanMealsLayout.Orange);
        }

        // ------------------------------------------------------------- helpers
        private void AddWarmLight(Vector3 localPos, float range, float intensity)
        {
            var go = new GameObject("WarmLight");
            go.transform.SetParent(transform, false);
            go.transform.localPosition = localPos;
            var l = go.AddComponent<Light>();
            l.type = LightType.Point;
            l.color = PelicanMealsLayout.Amber;
            l.range = range;
            l.intensity = intensity;
            _warmLights.Add(l);
        }

        private void AddSteam(Vector3 localPos, float rate)
        {
            var go = new GameObject("Steam");
            go.transform.SetParent(transform, false);
            go.transform.localPosition = localPos;
            var ps = go.AddComponent<ParticleSystem>();
            var main = ps.main;
            main.startLifetime = 2.6f;
            main.startSpeed = 0.35f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.25f, 0.55f);
            main.startColor = new Color(1f, 1f, 1f, 0.28f);
            main.maxParticles = 60;
            main.simulationSpace = ParticleSystemSimulationSpace.Local;
            main.gravityModifier = -0.02f;
            var emission = ps.emission;
            emission.rateOverTime = rate;
            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(0.8f, 0.05f, 1.6f);
            var col = ps.colorOverLifetime;
            col.enabled = true;
            var grad = new Gradient();
            grad.SetKeys(
                new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.25f), new GradientAlphaKey(0f, 1f) });
            col.color = grad;
            var sol = ps.sizeOverLifetime;
            sol.enabled = true;
            sol.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0.6f, 1f, 1.6f));
            var r = go.GetComponent<ParticleSystemRenderer>();
            Shader sh = Shader.Find("Universal Render Pipeline/Particles/Unlit");
            if (sh == null) sh = Shader.Find("Particles/Standard Unlit");
            if (sh == null) sh = Shader.Find("Sprites/Default");
            if (sh != null && r != null)
            {
                var m = new Material(sh);
                if (m.HasProperty("_Surface")) m.SetFloat("_Surface", 1f);
                if (m.HasProperty("_SrcBlend")) m.SetFloat("_SrcBlend", (float)UnityEngine.Rendering.BlendMode.SrcAlpha);
                if (m.HasProperty("_DstBlend")) m.SetFloat("_DstBlend", (float)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                if (m.HasProperty("_ZWrite")) m.SetFloat("_ZWrite", 0f);
                m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
                m.renderQueue = 3000;
                r.sharedMaterial = m;
            }
            ps.Play();
        }

        private void TrackGlow(Material m, Color baseEmission)
        {
            _nightGlow.Add(null);
            _nightGlowBase.Add(baseEmission);
            _glowMats.Add(m);
        }
        private readonly List<Material> _glowMats = new List<Material>();

        /// <summary>Updates statue and sign lighting from the time of day.</summary>
        public void ApplyNight(float nightFactor, float time)
        {
            float pulse = 0.85f + 0.15f * Mathf.Sin(time * Mathf.PI * 2f / 8f);
            float level = Mathf.Lerp(0.15f, 1f, nightFactor) * Mathf.Lerp(1f, pulse, nightFactor);
            if (_statueOutline != null) PelicanSetEmission(_statueOutline, PelicanMealsLayout.Orange * (0.2f + 3.5f * level));
            if (_statueWhite != null) PelicanSetEmission(_statueWhite, Color.white * (0.1f + 2.5f * level));
            for (int i = 0; i < _glowMats.Count; i++)
                PelicanSetEmission(_glowMats[i], _nightGlowBase[i] * (0.25f + 0.75f * Mathf.Lerp(0.3f, 1f, nightFactor)));
            if (_statueLight != null)
                _statueLight.intensity = 6f * nightFactor;
        }

        private static void PelicanSetEmission(Material m, Color c)
        {
            Gabagool.World.UrpEmissionUtil.ApplyEmission(m, c);
        }

        public void ApplyTier(int tier)
        {
            if (tier == _shownTier) return;
            _shownTier = tier;
            int count = tier <= 1 ? 10 : Mathf.Min(MaxFridges, 10 + (tier - 1) * 2);
            for (int i = 0; i < _fridges.Count; i++)
                _fridges[i].SetActive(i < count);
            _shownStock = -1;
        }

        /// <summary>Shows meal boxes proportional to stock.</summary>
        public void ApplyStock(int stock, int tier)
        {
            int key = stock * 10 + tier;
            if (key == _shownStock) return;
            _shownStock = key;
            int count = tier <= 1 ? 10 : Mathf.Min(MaxFridges, 10 + (tier - 1) * 2);
            int remaining = stock;
            for (int i = 0; i < _fridges.Count; i++)
            {
                if (i >= count) break;
                int inThis = Mathf.Clamp(remaining, 0, FridgeCapacity);
                remaining -= inThis;
                var meals = _fridgeMeals[i];
                int visible = Mathf.CeilToInt(meals.Count * (inThis / (float)FridgeCapacity));
                for (int m = 0; m < meals.Count; m++)
                    meals[m].SetActive(m < visible);
            }
        }
    }
}
