using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Casino;
using Gabagool.Economy;
using Gabagool.Phone;
using Gabagool.Player;

namespace Gabagool.NpcLife
{
    /// <summary>
    /// E / gamepad West talks to the looked-at NPC unless a business or slot already owns the key.
    /// </summary>
    public sealed class NpcTalkInteractor : MonoBehaviour
    {
        private NpcPersonaTag _talking;
        private int _lineSalt;

        private void Update()
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null)
                return;

            if (runtime.DialogueOpen)
            {
                if (Keyboard.current != null && Keyboard.current.escapeKey.wasPressedThisFrame)
                    runtime.CloseDialogue();
                return;
            }

            if (PlayerController.LocalPlayer == null)
                return;
            if (PhoneHudGate.IsPhoneOpen)
                return;
            if (BusinessInteractor.LocalInstance != null && BusinessInteractor.LocalInstance.FocusedBusiness != null)
                return;
            if (SlotHasFocus())
                return;

            NpcNameplateHud hud = runtime.Nameplates;
            NpcPersonaTag target = hud != null ? hud.Focused : null;
            if (target == null)
                return;

            bool pressed = false;
            if (Keyboard.current != null && Keyboard.current.eKey.wasPressedThisFrame)
                pressed = true;
            if (Gamepad.current != null && Gamepad.current.buttonWest.wasPressedThisFrame)
                pressed = true;
            if (!pressed)
                return;

            BeginTalk(target);
        }

        public void HandleChoice(string choice)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            if (runtime == null || _talking == null || _talking.Persona == null)
                return;

            if (choice == "farewells")
            {
                string bye = NextLine(_talking.Persona, "farewells");
                runtime.Dialogue.SetLine(bye, CurrentAffinity(_talking.Persona));
                runtime.CloseDialogue();
                return;
            }

            if (choice == "requests")
            {
                HandleRequest(runtime);
                return;
            }

            string line = NextLine(_talking.Persona, choice);
            if (choice == "greetings")
                NpcLifeNet.SendTalk(_talking.WalkerId, _talking.Persona.NpcId);
            runtime.Dialogue.SetLine(line, CurrentAffinity(_talking.Persona));
        }

        public void EndTalk()
        {
            if (_talking != null)
                NpcLifeNet.SendHold(_talking.WalkerId, false);
            _talking = null;
        }

        private void BeginTalk(NpcPersonaTag target)
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            _talking = target;
            _lineSalt = target.Persona.Seed + Time.frameCount;
            NpcLifeNet.SendHold(target.WalkerId, true);
            NpcLifeNet.SendTalk(target.WalkerId, target.Persona.NpcId);

            int affinity = CurrentAffinity(target.Persona);
            string line = NextLine(target.Persona, "greetings");
            if (!string.IsNullOrEmpty(target.Persona.Tagline) && affinity < 20)
                line = target.Persona.Tagline + "  " + line;
            runtime.OpenDialogue(target.Persona, line, affinity);
        }

        private void HandleRequest(NpcLifeRuntime runtime)
        {
            PlayerController local = PlayerController.LocalPlayer;
            int companyId = local != null ? local.CompanyId.Value : 0;
            NpcQuestProgress quest = runtime.Quests.ActiveOrOffered(companyId);
            if (quest == null)
            {
                NpcLifeNet.SendOfferQuest(_talking.WalkerId, _talking.Persona.NpcId, _lineSalt);
                quest = runtime.Quests.ActiveOrOffered(companyId);
                if (quest != null)
                    runtime.PushPhone(quest.npcName, quest.body);
            }

            if (quest == null)
            {
                runtime.Dialogue.SetLine(NextLine(_talking.Persona, "requests") + " Check Messages on your phone.", CurrentAffinity(_talking.Persona));
                return;
            }

            if (quest.state == NpcQuestState.Offered)
            {
                NpcLifeNet.SendAcceptQuest(quest.questId);
                runtime.PushPhone("Favor accepted", quest.title + "  ·  " + quest.body);
                runtime.Dialogue.SetLine(quest.body + " Check Messages on your phone.", CurrentAffinity(_talking.Persona));
                return;
            }

            runtime.Dialogue.SetLine("You're already on it: " + quest.body, CurrentAffinity(_talking.Persona));
        }

        private string NextLine(NpcPersona persona, string kind)
        {
            _lineSalt++;
            PlayerController local = PlayerController.LocalPlayer;
            int companyId = local != null ? local.CompanyId.Value : 0;
            bool high = NpcLifeRuntime.Instance != null &&
                        NpcLifeRuntime.Instance.Relationships.IsRegular(companyId, persona.NpcId);
            string line = NpcDialogueCatalog.PickLine(persona, kind, _lineSalt, high);
            if (kind == "gossip")
                line = FlavorGossip(line);
            return line;
        }

        private static string FlavorGossip(string line)
        {
            var businesses = BusinessProperty.All;
            for (int i = 0; i < businesses.Count; i++)
            {
                BusinessProperty business = businesses[i];
                if (business == null || !business.IsOwned)
                    continue;
                string owner = Gabagool.Core.GameConfig.GetCompanyName(business.OwnerCompanyId.Value);
                return line + " Also, " + business.businessName + " is flying " + owner + "'s colors.";
            }
            return line;
        }

        private static int CurrentAffinity(NpcPersona persona)
        {
            PlayerController local = PlayerController.LocalPlayer;
            int companyId = local != null ? local.CompanyId.Value : 0;
            return NpcLifeRuntime.Instance != null
                ? NpcLifeRuntime.Instance.Relationships.Get(companyId, persona.NpcId)
                : 0;
        }

        private static bool SlotHasFocus()
        {
            PlayerController local = PlayerController.LocalPlayer;
            if (local == null)
                return false;
            var machines = Object.FindObjectsByType<SlotMachine>(FindObjectsSortMode.None);
            for (int i = 0; i < machines.Length; i++)
            {
                SlotMachine machine = machines[i];
                if (machine == null)
                    continue;
                Vector3 delta = machine.transform.position - local.transform.position;
                delta.y = 0f;
                if (delta.sqrMagnitude <= machine.InteractRange * machine.InteractRange)
                    return true;
            }
            return false;
        }
    }
}
