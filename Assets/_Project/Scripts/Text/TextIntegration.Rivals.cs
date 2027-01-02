using UnityEngine;
using Gabagool.Economy;
using Gabagool.Phone;
using Gabagool.Player;
using Gabagool.Rivals;

namespace Gabagool.Writing
{
    public sealed partial class TextIntegration
    {
        private float _nextRivalTaunt;

        private void TrackRivalChange(BusinessProperty business, PlayerController player, int previous, int owner, int company)
        {
            if (player == null || business == null) return;
            PhoneFeed feed = GetPhoneFeed();
            if (feed == null) return;

            string situation = null;
            string rivalName = null;
            if (RivalIds.IsRivalCompany(owner) && previous == BusinessProperty.UnownedCompanyId)
            {
                bool near = (business.transform.position - player.transform.position).sqrMagnitude <= 60f * 60f;
                if (!near)
                {
                    foreach (BusinessProperty owned in BusinessProperty.All)
                    {
                        if (owned == null || owned == business || !owned.IsSpawned || owned.OwnerCompanyId.Value != company)
                            continue;
                        if ((owned.transform.position - business.transform.position).sqrMagnitude <= 60f * 60f)
                        {
                            near = true;
                            break;
                        }
                    }
                }
                if (!near || Time.unscaledTime < _nextRivalTaunt) return;
                situation = "rival_buys_near_player";
                rivalName = RivalCatalog.NameForCompany(owner);
            }
            else if (owner == company && RivalIds.IsRivalCompany(previous))
            {
                situation = "player_buys_from_rival";
                rivalName = RivalCatalog.NameForCompany(previous);
            }
            if (situation == null) return;

            string rival = TextDB.RivalTauntText(situation, "rival", "");
            string reply = TextDB.RivalTauntText(situation, "player", "");
            if (string.IsNullOrEmpty(rival) && string.IsNullOrEmpty(reply)) return;
            if (!string.IsNullOrEmpty(rival))
                feed.Push(string.IsNullOrEmpty(rivalName) ? "Rival" : rivalName, rival);
            // Player replies exist for some situations; only show the authored occasional reply.
            if (!string.IsNullOrEmpty(reply) && Time.frameCount % 3 == 0)
                feed.Push("You", reply);
            _nextRivalTaunt = Time.unscaledTime + 5f;
        }

        /// <summary>Shows a region's unlock announcement and Uncle Sal message in the existing phone.</summary>
        public static void NotifyRegionUnlocked(string regionId)
        {
            if (!string.IsNullOrEmpty(regionId))
            {
                Notify("region_unlocked:" + regionId);
                if (_instance != null) _instance.QueueRegionStoryScene(regionId);
            }
        }
    }
}
