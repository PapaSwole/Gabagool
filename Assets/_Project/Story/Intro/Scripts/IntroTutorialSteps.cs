using UnityEngine;
using UnityEngine.InputSystem;
using Gabagool.Casino;
using Gabagool.Economy;
using Gabagool.NPC;
using Gabagool.Player;

namespace Gabagool.Story.Intro
{
    public sealed class IntroStepCopy
    {
        public IntroStepId Id;
        public string Body;
        public string Hint;
        public bool NeedsContinue;
    }

    /// <summary>
    /// Step copy and completion checks. Reads live game state; never writes it.
    /// </summary>
    public sealed class IntroTutorialSteps
    {
        public static readonly IntroStepCopy[] Script =
        {
            new IntroStepCopy
            {
                Id = IntroStepId.Greet,
                Body = "Heyyy! There he is! Welcome to Downtown Plaza, kid. Name's Uncle Sal Gabagool. Your auntie told me you were coming to Vegas to make something of yourself. Stick with me and I'll show you the ropes.",
                Hint = "Walk up to Uncle Sal and press E. F8 skips the tour.",
                NeedsContinue = true
            },
            new IntroStepCopy
            {
                Id = IntroStepId.MoveAndLook,
                Body = "First things first. WASD to walk, Shift to hustle, Space to hop. Hold right-click and look around. Come on, stretch those legs.",
                Hint = "Move a few steps and look around.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.Camera,
                Body = "Press V to flip the camera. First person, third person — whatever makes you feel like a boss. Give it a tap.",
                Hint = "Press V to toggle the camera.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.Phone,
                Body = "Every tycoon needs a phone. Tab or P, kid. Go on, open it.",
                Hint = "Press Tab or P.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.Wallet,
                Body = "See Wallet? That's your cash. Tap it. Ten grand looks like a lot until this town starts charging rent.",
                Hint = "Open the phone, then tap Wallet.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.BuyBusiness,
                Body = "Alright, time to own something. Follow the gold arrow to a register. Stand close and press E to buy. A little diner is a fine first plate.",
                Hint = "Walk to the marked register and press E.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.ServeCustomer,
                Body = "Customers pay the register. Head back to your shop and wait for a walk-in. When they step up, that's money in the till.",
                Hint = "Stand at your register until a customer visits. Press E near Uncle Sal if the sidewalk is quiet.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.Casino,
                Body = "Vegas without a casino is just a desert with traffic. Find a slot machine, press E, and give it a spin. Don't bet the deed.",
                Hint = "Follow the arrow to a slot and press E.",
                NeedsContinue = false
            },
            new IntroStepCopy
            {
                Id = IntroStepId.Save,
                Body = "Last thing. Hosts press F5 to save. If you're riding along, your host holds the save file. Don't let the night eat your progress.",
                Hint = "Host: press F5. Guest: press E near Uncle Sal once you've got it.",
                NeedsContinue = true
            }
        };

        private Vector3 _moveOrigin;
        private bool _moved;
        private bool _looked;
        private bool _cameraToggled;
        private int _spinSerialAtStart;
        private int _cashAtServeStart;
        private float _serveElapsed;
        private float _casinoElapsed;
        private bool _customerServed;
        private bool _subscribedVisit;
        private string _saveStatusAtStart = string.Empty;

        public bool CustomerServed => _customerServed;
        public float ServeElapsed => _serveElapsed;

        public void Begin(IntroStepId step, PlayerController player)
        {
            if (player != null)
                _moveOrigin = player.transform.position;

            if (step == IntroStepId.Casino)
            {
                _spinSerialAtStart = IntroWorldLookup.SlotSpinSerial();
                _casinoElapsed = 0f;
            }

            if (step == IntroStepId.ServeCustomer)
            {
                _cashAtServeStart = IntroWorldLookup.LocalCash();
                _serveElapsed = 0f;
                _customerServed = false;
                SubscribeVisit();
            }

            if (step == IntroStepId.Save)
                _saveStatusAtStart = IntroWorldLookup.SaveStatus();
        }

        public void End(IntroStepId step)
        {
            if (step == IntroStepId.ServeCustomer)
                UnsubscribeVisit();
        }

        public void Tick(IntroStepId step, PlayerController player, float dt)
        {
            if (player == null)
                return;

            if (step == IntroStepId.MoveAndLook)
            {
                Vector3 delta = player.transform.position - _moveOrigin;
                delta.y = 0f;
                if (delta.magnitude >= 3.2f)
                    _moved = true;

                var mouse = Mouse.current;
                if (mouse != null && mouse.delta.ReadValue().sqrMagnitude > 4f)
                    _looked = true;
                var pad = Gamepad.current;
                if (pad != null && pad.rightStick.ReadValue().sqrMagnitude > 0.08f)
                    _looked = true;
            }

            if (step == IntroStepId.Camera)
            {
                var kb = Keyboard.current;
                if (kb != null && kb.vKey.wasPressedThisFrame)
                    _cameraToggled = true;
                var pad = Gamepad.current;
                if (pad != null && pad.buttonNorth.wasPressedThisFrame)
                    _cameraToggled = true;
            }

            if (step == IntroStepId.ServeCustomer)
            {
                _serveElapsed += dt;
                int cash = IntroWorldLookup.LocalCash();
                if (cash == _cashAtServeStart + CompanyEconomyManager.CustomerVisitPayout)
                    _customerServed = true;
            }

            if (step == IntroStepId.Casino)
                _casinoElapsed += dt;
        }

        public bool IsComplete(IntroStepId step, PlayerController player, IntroMentorActor mentor, bool continuePressed)
        {
            switch (step)
            {
                case IntroStepId.Greet:
                    return continuePressed;

                case IntroStepId.MoveAndLook:
                    return _moved && _looked;

                case IntroStepId.Camera:
                    return _cameraToggled;

                case IntroStepId.Phone:
                    return IntroWorldLookup.PhoneOpen();

                case IntroStepId.Wallet:
                    return IntroWorldLookup.WalletAppOpen();

                case IntroStepId.BuyBusiness:
                    return IntroWorldLookup.LocalOwnedCount() > 0 || IntroWorldLookup.FindBuyTarget() == null;

                case IntroStepId.ServeCustomer:
                    return _customerServed || (continuePressed && _serveElapsed >= 20f);

                case IntroStepId.Casino:
                    if (player != null && IntroWorldLookup.FindNearestSlot(player.transform.position) == null)
                        return continuePressed && _casinoElapsed >= 12f;
                    if (IntroWorldLookup.SlotSpinSerial() > _spinSerialAtStart &&
                        player != null &&
                        IntroWorldLookup.LocalPlayerNearSlot(player.transform.position))
                        return true;
                    return false;

                case IntroStepId.Save:
                    if (IntroWorldLookup.SaveJustWrote() && IntroWorldLookup.SaveStatus() != _saveStatusAtStart)
                        return true;
                    if (!IntroWorldLookup.IsHost() && continuePressed)
                        return true;
                    return false;

                default:
                    return true;
            }
        }

        public bool ShowContinue(IntroStepId step)
        {
            if (step == IntroStepId.Greet)
                return true;
            if (step == IntroStepId.Save)
                return !IntroWorldLookup.IsHost() || IntroWorldLookup.SaveJustWrote();
            if (step == IntroStepId.ServeCustomer && _serveElapsed >= 20f)
                return true;
            if (step == IntroStepId.Casino && _casinoElapsed >= 12f)
            {
                PlayerController player = IntroWorldLookup.LocalPlayer();
                if (player == null || IntroWorldLookup.FindNearestSlot(player.transform.position) == null)
                    return true;
            }
            return false;
        }

        public Vector3 MarkerFor(IntroStepId step, PlayerController player, IntroMentorActor mentor)
        {
            switch (step)
            {
                case IntroStepId.Greet:
                    return mentor != null ? mentor.transform.position : IntroWorldLookup.PlazaAnchor();
                case IntroStepId.BuyBusiness:
                    BusinessProperty buy = IntroWorldLookup.FindBuyTarget();
                    return buy != null ? buy.transform.position : IntroWorldLookup.PlazaAnchor();
                case IntroStepId.ServeCustomer:
                    BusinessProperty owned = IntroWorldLookup.FindOwnedBusiness();
                    return owned != null ? owned.transform.position : IntroWorldLookup.PlazaAnchor();
                case IntroStepId.Casino:
                    Vector3 from = player != null ? player.transform.position : IntroWorldLookup.PlazaAnchor();
                    SlotMachine slot = IntroWorldLookup.FindNearestSlot(from);
                    return slot != null ? slot.transform.position : from;
                default:
                    return mentor != null ? mentor.transform.position : IntroWorldLookup.PlazaAnchor();
            }
        }

        public string MarkerLabel(IntroStepId step)
        {
            switch (step)
            {
                case IntroStepId.Greet: return "Uncle Sal";
                case IntroStepId.BuyBusiness: return "Buy shop";
                case IntroStepId.ServeCustomer: return "Your register";
                case IntroStepId.Casino: return "Slots";
                default: return string.Empty;
            }
        }

        public bool UsesWorldMarker(IntroStepId step)
        {
            return step == IntroStepId.Greet ||
                   step == IntroStepId.BuyBusiness ||
                   step == IntroStepId.ServeCustomer ||
                   step == IntroStepId.Casino;
        }

        public void Dispose()
        {
            UnsubscribeVisit();
        }

        private void SubscribeVisit()
        {
            if (_subscribedVisit)
                return;
            CustomerVisitEvents.OnCustomerVisit += HandleVisit;
            _subscribedVisit = true;
        }

        private void UnsubscribeVisit()
        {
            if (!_subscribedVisit)
                return;
            CustomerVisitEvents.OnCustomerVisit -= HandleVisit;
            _subscribedVisit = false;
        }

        private void HandleVisit(string buildingId)
        {
            if (IntroWorldLookup.OwnsBuilding(buildingId))
                _customerServed = true;
        }
    }
}
