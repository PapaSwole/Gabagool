using System;
using UnityEngine;
using Gabagool.PelicanMeals;

namespace Gabagool.Writing
{
    public static class PelicanText
    {
        private const string Root = "r4_pelican.";

        public static string PromptExtra(PelicanMealsBusiness p, byte action)
        {
            if (p == null) return string.Empty;
            int tier = Mathf.Clamp(p.Tier.Value, 1, 5);
            switch (action)
            {
                case PelicanMealsBusiness.ActTakeOrder:
                    return TextDB.Get(Root + "order_texts.prep.accept_order", "");
                case PelicanMealsBusiness.ActWarm:
                    var player = Gabagool.Player.PlayerController.LocalPlayer;
                    if (player != null && p.GetCarry(player.OwnerClientId).Kind == 4)
                        return TextDB.Get(Root + "delivery_prompts.general.rewarm", "");
                    return p.WarmReady.Value > 0
                        ? TextDB.Get(Root + "order_texts.prep.ready_for_pickup", "")
                        : TextDB.Get(Root + "warmers.overview", "");
                case PelicanMealsBusiness.ActPickupWarm:
                    return TextDB.Get(Root + "order_texts.prep.ready_for_pickup", "");
                case PelicanMealsBusiness.ActDeliver:
                    return TextDB.Get(Root + "delivery_prompts.general.handoff", "");
                case PelicanMealsBusiness.ActBuyCold:
                    if (p.FridgeStock.Value <= 0) return TextDB.Get(Root + "fridges.states.empty", "");
                    if (p.FridgeStock.Value < Math.Max(1, p.FridgeCapacityTotal / 10))
                        return TextDB.Get(Root + "delivery_prompts.general.low_stock", "");
                    return TextDB.Get(Root + "fridges.overview", "");
                case PelicanMealsBusiness.ActTakeTray:
                case PelicanMealsBusiness.ActStockFridge:
                    if (p.FridgeStock.Value >= p.FridgeCapacityTotal)
                        return TextDB.Get(Root + "fridges.states.full", "");
                    if (p.FridgeStock.Value <= 0)
                        return TextDB.Get(Root + "fridges.states.empty", "");
                    return TextDB.Get(Root + "fridges.overview", "");
                case PelicanMealsBusiness.ActUpgrade:
                    return TextDB.Get(Root + "fridges.tiers." + tier, "");
                default:
                    return string.Empty;
            }
        }

        public static string Feedback(PelicanMealsBusiness p, string original)
        {
            if (string.IsNullOrEmpty(original)) return original;
            string extra = "";
            int tier = p != null ? Mathf.Clamp(p.Tier.Value, 1, 5) : 1;
            if (original == "Warming... pick it up at the display warmer.")
                extra = TextDB.Get(Root + "order_texts.prep.warming", "");
            else if (original == "Warm me first! This order wasn't warmed.")
                extra = TextDB.Get(Root + "order_texts.prep.needs_warming", "");
            else if (original == "Nothing warm yet. Warm an order first.")
                extra = TextDB.Get(Root + "order_texts.prep.needs_warming", "");
            else if (original.StartsWith("Not enough play money: the delivery costs", StringComparison.Ordinal))
                extra = TextDB.Get(Root + "delivery_prompts.general.not_enough_money", "");
            else if (original == "Hot order collected! Deliver it to the orange drop-off marker.")
                extra = TextDB.Get(Root + "delivery_prompts.general.handoff", "");
            else if (original.StartsWith("Bought fridge upgrade ", StringComparison.Ordinal))
                extra = TextDB.Get(Root + "fridges.tiers." + tier, "");
            else if (original.StartsWith("Bought warmer ", StringComparison.Ordinal))
                extra = TextDB.Get(Root + "warmers.tiers." + tier, "");
            else if (original.StartsWith("Upgraded to tier ", StringComparison.Ordinal))
                extra = TextDB.Get(Root + "fridges.overview", "");
            else if (original.StartsWith("Delivered! ", StringComparison.Ordinal))
            {
                int stars;
                if (original.StartsWith("Delivered! Hot & Steamy", StringComparison.Ordinal)) stars = 5;
                else if (original.StartsWith("Delivered! Warm", StringComparison.Ordinal)) stars = 4;
                else if (original.StartsWith("Delivered! Lukewarm", StringComparison.Ordinal)) stars = 3;
                else stars = 1;

                string completed = stars >= 4
                    ? TextDB.Get(Root + "delivery_prompts.general.completed_fresh", "Delivery complete.")
                    : TextDB.Get(Root + "delivery_prompts.general.completed_late", "Delivery complete.");
                string review = TextDB.RandomFrom(Root + "reviews." + stars, "");
                extra = string.IsNullOrEmpty(review) ? completed : stars + "/5: " + review;
                if (!string.IsNullOrEmpty(completed) && !string.IsNullOrEmpty(review) && stars < 4)
                    extra += "\n" + completed;
            }
            return string.IsNullOrEmpty(extra) ? original : original + "\n" + extra;
        }
    }
}
