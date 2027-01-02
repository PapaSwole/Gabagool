using UnityEngine;

namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Built-in per-category layouts used when a Resources config asset is missing.
    /// UVs keep staff off the door-to-counter walk path (x near 0.5).
    /// </summary>
    public static class LAInteriorAmbienceDefaults
    {
        public static LAInteriorAmbienceConfig CreateRuntime(string categoryName)
        {
            var config = ScriptableObject.CreateInstance<LAInteriorAmbienceConfig>();
            config.hideFlags = HideFlags.HideAndDontSave;
            Apply(config, categoryName);
            return config;
        }

        public static void Apply(LAInteriorAmbienceConfig config, string categoryName)
        {
            if (config == null)
                return;
            if (string.IsNullOrEmpty(categoryName))
                categoryName = "Retail";
            config.categoryName = categoryName;
            config.name = categoryName;

            switch (categoryName)
            {
                case "Bank":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Teller, 0.32f, 0.78f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.38f),
                        Staff(LAInteriorStaffRole.Clerk, 0.70f, 0.74f),
                        Patron(0.28f, 0.52f),
                        Patron(0.74f, 0.50f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Teller, 0.42f, 0.80f),
                        Staff(LAInteriorStaffRole.Teller, 0.58f, 0.80f),
                        Patron(0.22f, 0.58f),
                        Patron(0.78f, 0.56f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Clerk, 0.18f, 0.70f),
                        Staff(LAInteriorStaffRole.Guard, 0.82f, 0.36f),
                        Patron(0.30f, 0.44f),
                        Patron(0.70f, 0.42f),
                        Patron(0.24f, 0.64f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/cash_register";
                    config.spawnNeon = false;
                    config.neonColor = new Color(0.85f, 0.75f, 0.35f);
                    break;

                case "SyndicateBackroom":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Guard, 0.20f, 0.40f),
                        Staff(LAInteriorStaffRole.Clerk, 0.70f, 0.76f),
                        Patron(0.30f, 0.58f),
                        Patron(0.72f, 0.54f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Guard, 0.80f, 0.38f),
                        Patron(0.26f, 0.48f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Worker, 0.18f, 0.72f),
                        Patron(0.76f, 0.62f),
                        Patron(0.34f, 0.66f));
                    config.ambienceResource = "GabagoolAudio/Music/jazz_lounge";
                    config.ambienceVolume = 0.16f;
                    config.spawnRegister = false;
                    config.neonColor = new Color(0.75f, 0.12f, 0.12f);
                    break;

                case "Nightclub":
                    Fill(config,
                        Staff(LAInteriorStaffRole.DJ, 0.50f, 0.86f),
                        Staff(LAInteriorStaffRole.Bartender, 0.22f, 0.70f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Patron(0.30f, 0.52f),
                        Patron(0.72f, 0.50f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Bartender, 0.78f, 0.70f),
                        Patron(0.24f, 0.60f),
                        Patron(0.76f, 0.58f),
                        Patron(0.34f, 0.44f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Guard, 0.82f, 0.34f),
                        Staff(LAInteriorStaffRole.Worker, 0.16f, 0.74f),
                        Patron(0.68f, 0.42f),
                        Patron(0.28f, 0.68f),
                        Patron(0.74f, 0.66f),
                        Patron(0.40f, 0.56f));
                    config.ambienceResource = "GabagoolVegasAudio/pack2/casino_crowd_ambience_loop";
                    config.accentResource = "GabagoolAudio/Music/crowded_pub";
                    config.neonColor = new Color(0.95f, 0.15f, 0.75f);
                    config.spawnRegister = false;
                    break;

                case "Bar":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Bartender, 0.24f, 0.74f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Patron(0.32f, 0.52f),
                        Patron(0.70f, 0.50f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Bartender, 0.76f, 0.74f),
                        Staff(LAInteriorStaffRole.Cashier, 0.62f, 0.80f),
                        Patron(0.28f, 0.60f),
                        Patron(0.74f, 0.58f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Worker, 0.16f, 0.70f),
                        Patron(0.36f, 0.44f),
                        Patron(0.68f, 0.42f),
                        Patron(0.22f, 0.64f),
                        Patron(0.80f, 0.62f));
                    config.ambienceResource = "GabagoolAudio/Music/crowded_pub";
                    config.accentResource = "GabagoolAudio/Music/jazz_lounge";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/cash_register";
                    config.neonColor = new Color(1f, 0.55f, 0.15f);
                    break;

                case "Restaurant":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Cook, 0.22f, 0.82f),
                        Staff(LAInteriorStaffRole.Cashier, 0.70f, 0.76f),
                        Patron(0.30f, 0.50f),
                        Patron(0.72f, 0.48f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Cook, 0.34f, 0.84f),
                        Staff(LAInteriorStaffRole.Worker, 0.78f, 0.70f),
                        Patron(0.26f, 0.60f),
                        Patron(0.74f, 0.58f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Clerk, 0.18f, 0.68f),
                        Patron(0.32f, 0.40f),
                        Patron(0.68f, 0.38f),
                        Patron(0.24f, 0.66f),
                        Patron(0.78f, 0.64f));
                    config.ambienceResource = "GabagoolVegasAudio/pack2/grill_sizzle_loop";
                    config.accentResource = "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/cash_register";
                    config.neonColor = new Color(1f, 0.35f, 0.2f);
                    break;

                case "Office":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Clerk, 0.28f, 0.74f),
                        Staff(LAInteriorStaffRole.Clerk, 0.72f, 0.74f),
                        Patron(0.30f, 0.50f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Clerk, 0.22f, 0.60f),
                        Staff(LAInteriorStaffRole.Clerk, 0.78f, 0.60f),
                        Patron(0.70f, 0.48f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Staff(LAInteriorStaffRole.Clerk, 0.30f, 0.82f),
                        Staff(LAInteriorStaffRole.Clerk, 0.70f, 0.82f),
                        Patron(0.26f, 0.44f),
                        Patron(0.74f, 0.42f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/city/pedestrian_street_ambience_loop";
                    config.ambienceVolume = 0.10f;
                    config.spawnNeon = false;
                    config.spawnRegister = false;
                    break;

                case "Warehouse":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Worker, 0.24f, 0.70f),
                        Staff(LAInteriorStaffRole.Worker, 0.76f, 0.68f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Worker, 0.30f, 0.82f),
                        Staff(LAInteriorStaffRole.Clerk, 0.70f, 0.78f),
                        Patron(0.74f, 0.48f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Worker, 0.20f, 0.56f),
                        Staff(LAInteriorStaffRole.Worker, 0.80f, 0.54f),
                        Staff(LAInteriorStaffRole.Guard, 0.82f, 0.34f),
                        Patron(0.28f, 0.44f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/city/car_traffic_loop";
                    config.ambienceVolume = 0.08f;
                    config.oneShotResource = "GabagoolVegasAudio/pack2/fridge_door_open";
                    config.spawnNeon = false;
                    config.neonColor = new Color(0.9f, 0.85f, 0.4f);
                    break;

                case "SupplyHub":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Clerk, 0.28f, 0.76f),
                        Staff(LAInteriorStaffRole.Worker, 0.74f, 0.72f),
                        Staff(LAInteriorStaffRole.Cashier, 0.62f, 0.80f),
                        Patron(0.30f, 0.50f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Worker, 0.20f, 0.62f),
                        Patron(0.72f, 0.48f),
                        Patron(0.26f, 0.58f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Staff(LAInteriorStaffRole.Worker, 0.80f, 0.60f),
                        Patron(0.34f, 0.42f),
                        Patron(0.70f, 0.40f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/casino/casino_floor_ambience_loop";
                    config.ambienceVolume = 0.12f;
                    config.oneShotResource = "GabagoolVegasAudio/pack2/pack2_cash_register";
                    config.spawnNeon = false;
                    break;

                case "Casino":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Dealer, 0.28f, 0.72f),
                        Staff(LAInteriorStaffRole.CageCashier, 0.72f, 0.78f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Patron(0.30f, 0.50f),
                        Patron(0.70f, 0.48f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Dealer, 0.42f, 0.74f),
                        Staff(LAInteriorStaffRole.PitBoss, 0.78f, 0.62f),
                        Staff(LAInteriorStaffRole.Showgirl, 0.22f, 0.58f),
                        Patron(0.24f, 0.44f),
                        Patron(0.76f, 0.42f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Dealer, 0.34f, 0.82f),
                        Staff(LAInteriorStaffRole.Dealer, 0.58f, 0.82f),
                        Staff(LAInteriorStaffRole.CageCashier, 0.82f, 0.76f),
                        Staff(LAInteriorStaffRole.Guard, 0.82f, 0.34f),
                        Staff(LAInteriorStaffRole.Performer, 0.18f, 0.68f),
                        Patron(0.32f, 0.38f),
                        Patron(0.68f, 0.36f),
                        Patron(0.26f, 0.60f),
                        Patron(0.74f, 0.58f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/casino/casino_floor_ambience_loop";
                    config.accentResource = "GabagoolVegasAudio/sfx/casino/slot_reels_loop";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/casino_chips";
                    config.floorOneShots = CasinoFloorShots();
                    config.casinoFloor = true;
                    config.ambienceVolume = 0.24f;
                    config.accentVolume = 0.10f;
                    config.neonColor = new Color(1f, 0.82f, 0.2f);
                    config.spawnRegister = true;
                    break;

                case "Showroom":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Performer, 0.50f, 0.84f),
                        Staff(LAInteriorStaffRole.Showgirl, 0.28f, 0.78f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Patron(0.30f, 0.50f),
                        Patron(0.70f, 0.48f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Showgirl, 0.72f, 0.78f),
                        Staff(LAInteriorStaffRole.DJ, 0.78f, 0.70f),
                        Patron(0.24f, 0.58f),
                        Patron(0.76f, 0.56f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Performer, 0.42f, 0.86f),
                        Staff(LAInteriorStaffRole.Showgirl, 0.58f, 0.86f),
                        Staff(LAInteriorStaffRole.Guard, 0.82f, 0.34f),
                        Patron(0.32f, 0.40f),
                        Patron(0.68f, 0.38f),
                        Patron(0.22f, 0.64f),
                        Patron(0.78f, 0.62f));
                    config.ambienceResource = "GabagoolVegasAudio/pack2/casino_crowd_ambience_loop";
                    config.accentResource = "GabagoolAudio/Music/jazz_lounge";
                    config.neonColor = new Color(0.95f, 0.2f, 0.55f);
                    config.spawnRegister = false;
                    break;

                case "Buffet":
                    Fill(config,
                        Staff(LAInteriorStaffRole.BuffetAttendant, 0.26f, 0.76f),
                        Staff(LAInteriorStaffRole.Cook, 0.74f, 0.82f),
                        Staff(LAInteriorStaffRole.Cashier, 0.70f, 0.70f),
                        Patron(0.30f, 0.50f),
                        Patron(0.72f, 0.48f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.BuffetAttendant, 0.40f, 0.78f),
                        Staff(LAInteriorStaffRole.Worker, 0.20f, 0.64f),
                        Patron(0.26f, 0.58f),
                        Patron(0.74f, 0.56f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Cook, 0.34f, 0.84f),
                        Staff(LAInteriorStaffRole.BuffetAttendant, 0.60f, 0.78f),
                        Patron(0.32f, 0.40f),
                        Patron(0.68f, 0.38f),
                        Patron(0.22f, 0.64f),
                        Patron(0.78f, 0.62f));
                    config.ambienceResource = "GabagoolVegasAudio/pack2/grill_sizzle_loop";
                    config.accentResource = "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/cash_register";
                    config.neonColor = new Color(1f, 0.55f, 0.18f);
                    break;

                case "WeddingChapel":
                    Fill(config,
                        Staff(LAInteriorStaffRole.Officiant, 0.50f, 0.82f),
                        Staff(LAInteriorStaffRole.Clerk, 0.72f, 0.70f),
                        Patron(0.32f, 0.52f),
                        Patron(0.68f, 0.50f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Performer, 0.24f, 0.74f),
                        Patron(0.28f, 0.42f),
                        Patron(0.72f, 0.40f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Staff(LAInteriorStaffRole.Clerk, 0.22f, 0.68f),
                        Patron(0.36f, 0.60f),
                        Patron(0.64f, 0.58f),
                        Patron(0.30f, 0.34f),
                        Patron(0.70f, 0.32f));
                    config.ambienceResource = "GabagoolAudio/Music/jazz_lounge";
                    config.ambienceVolume = 0.14f;
                    config.spawnNeon = false;
                    config.spawnRegister = false;
                    config.neonColor = new Color(0.95f, 0.85f, 0.7f);
                    break;

                case "PawnShop":
                    Fill(config,
                        Staff(LAInteriorStaffRole.PawnBroker, 0.30f, 0.78f),
                        Staff(LAInteriorStaffRole.Cashier, 0.70f, 0.76f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Patron(0.28f, 0.50f),
                        Patron(0.72f, 0.48f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.PawnBroker, 0.42f, 0.80f),
                        Staff(LAInteriorStaffRole.Clerk, 0.78f, 0.64f),
                        Patron(0.24f, 0.58f),
                        Patron(0.76f, 0.56f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Worker, 0.18f, 0.70f),
                        Staff(LAInteriorStaffRole.Guard, 0.82f, 0.34f),
                        Patron(0.32f, 0.40f),
                        Patron(0.68f, 0.38f),
                        Patron(0.22f, 0.64f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/casino/casino_table_ambience_loop";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/cash_register";
                    config.neonColor = new Color(0.95f, 0.75f, 0.2f);
                    break;

                default:
                    Fill(config,
                        Staff(LAInteriorStaffRole.Cashier, 0.30f, 0.78f),
                        Staff(LAInteriorStaffRole.Clerk, 0.70f, 0.74f),
                        Patron(0.28f, 0.50f),
                        Patron(0.72f, 0.48f));
                    config.slotsM = Concat(config.slotsS,
                        Staff(LAInteriorStaffRole.Cashier, 0.42f, 0.80f),
                        Staff(LAInteriorStaffRole.Guard, 0.18f, 0.36f),
                        Patron(0.24f, 0.60f),
                        Patron(0.76f, 0.58f));
                    config.slotsL = Concat(config.slotsM,
                        Staff(LAInteriorStaffRole.Worker, 0.18f, 0.70f),
                        Patron(0.32f, 0.42f),
                        Patron(0.68f, 0.40f),
                        Patron(0.22f, 0.64f),
                        Patron(0.78f, 0.62f));
                    config.ambienceResource = "GabagoolVegasAudio/sfx/casino/casino_floor_ambience_loop";
                    config.oneShotResource = "GabagoolVegasAudio/sfx/casino/cash_register";
                    config.neonColor = new Color(0.2f, 0.85f, 0.95f);
                    config.categoryName = "Retail";
                    break;
            }
        }

        private static void Fill(LAInteriorAmbienceConfig config, params LAInteriorStaffSlot[] slots)
        {
            config.slotsS = slots;
            config.slotsM = slots;
            config.slotsL = slots;
            config.spawnCeilingFan = true;
            config.spawnNeon = true;
            config.spawnRegister = true;
            config.casinoFloor = false;
            config.floorOneShots = null;
            config.maxBodiesS = 5;
            config.maxBodiesM = 9;
            config.maxBodiesL = 16;
        }

        public static string[] CasinoFloorShots()
        {
            return new[]
            {
                "GabagoolVegasAudio/sfx/casino/slot_win_jingle",
                "GabagoolVegasAudio/sfx/casino/slot_win_jingle_02",
                "GabagoolVegasAudio/sfx/casino/casino_chips",
                "GabagoolVegasAudio/sfx/casino/slot_coin_payout",
                "GabagoolVegasAudio/sfx/casino/coins_drop",
                "GabagoolVegasAudio/sfx/casino/slot_spin"
            };
        }

        private static LAInteriorStaffSlot Staff(LAInteriorStaffRole role, float u, float v)
        {
            return new LAInteriorStaffSlot { role = role, uv = new Vector2(u, v), seedSalt = (int)role * 31 + (int)(u * 100f) };
        }

        private static LAInteriorStaffSlot Patron(float u, float v)
        {
            return Staff(LAInteriorStaffRole.Patron, u, v);
        }

        private static LAInteriorStaffSlot[] Concat(LAInteriorStaffSlot[] a, params LAInteriorStaffSlot[] b)
        {
            int n = (a != null ? a.Length : 0) + (b != null ? b.Length : 0);
            var result = new LAInteriorStaffSlot[n];
            int w = 0;
            if (a != null)
            {
                for (int i = 0; i < a.Length; i++)
                    result[w++] = a[i];
            }
            if (b != null)
            {
                for (int i = 0; i < b.Length; i++)
                    result[w++] = b[i];
            }
            return result;
        }
    }
}
