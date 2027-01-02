using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using Gabagool.Homes.Vegas.SetA;
using Gabagool.Interiors.LA;
using Gabagool.NpcLife;
using Gabagool.Player;
using Gabagool.Story.Cast;
using Gabagool.Story.Intro;

namespace Gabagool.Writing
{
    public sealed partial class TextIntegration
    {
        private sealed class Place
        {
            public Component component;
            public TextDB.Venue venue;
            public Bounds bounds;
            public bool hasBounds;
            public bool built;
        }

        private readonly List<Place> _places = new List<Place>();
        private readonly HashSet<LAInteriorOwnershipHook> _subscribed = new HashSet<LAInteriorOwnershipHook>();
        private NpcDialogueUi _dialogue;
        private Text _dialogueBody;
        private Text _dialogueMeta;
        private string _dialogueSeen;
        private bool _dialogueWasOpen;
        private string _dialogueChoice;
        private string _lastVenueBark;

        private static bool _catalogsApplied;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetCatalogs()
        {
            _catalogsApplied = false;
        }

        private static void ApplyCatalogs()
        {
            if (_catalogsApplied) return;
            _catalogsApplied = true;
            MergeNpcLines();
            MergeStory();

            IntroStepCopy[] steps = IntroTutorialSteps.Script;
            if (steps != null && steps.Length > 0 && steps[0] != null && steps[0].Id == IntroStepId.Greet)
                steps[0].Body = TextDB.Get("mentor_01", steps[0].Body);
            foreach (IntroStepCopy step in steps)
            {
                if (step == null) continue;
                string objective = null;
                switch (step.Id)
                {
                    case IntroStepId.MoveAndLook: objective = "obj_01"; break;
                    case IntroStepId.Camera: objective = "obj_04"; break;
                    case IntroStepId.Phone: objective = "obj_11"; break;
                    case IntroStepId.BuyBusiness: objective = "obj_06"; break;
                    case IntroStepId.Casino: objective = "obj_09"; break;
                    case IntroStepId.Save: objective = "obj_10"; break;
                }
                if (objective == null) continue;
                string title = TextDB.ObjectiveTitle(objective, "");
                if (!string.IsNullOrEmpty(title))
                    step.Body = TextDB.Append(title, step.Body);
            }
        }

        private static string[] NpcGroup(params string[] categories)
        {
            var result = new List<string>();
            foreach (TextDB.NpcLine line in TextDB.NpcLines)
            {
                if (line != null && !string.IsNullOrWhiteSpace(line.text) &&
                    Array.IndexOf(categories, line.category) >= 0 && !result.Contains(line.text))
                    result.Add(line.text);
            }
            return result.ToArray();
        }

        private static string[] Merge(string[] existing, string[] added, bool fallback = false)
        {
            if ((!fallback && (existing == null || existing.Length == 0)) || added.Length == 0)
                return existing;
            var result = new List<string>(existing ?? Array.Empty<string>());
            foreach (string line in added)
                if (!result.Contains(line)) result.Add(line);
            return result.ToArray();
        }

        private static void MergeNpcLines()
        {
            NpcDialogueFile file = NpcDialogueCatalog.Dialogue;
            if (file == null) return;
            string[] greetings = NpcGroup("greeting", "compliment", "friendship");
            string[] gossip = NpcGroup("gabagool", "idle");
            string[] tips = NpcGroup("encouragement");
            string[] farewells = NpcGroup("farewell");
            string[] high = NpcGroup("compliment", "friendship");

            if (file.fallback == null) file.fallback = new NpcLineBank();
            NpcLineBank f = file.fallback;
            f.greetings = Merge(f.greetings, greetings, true);
            f.gossip = Merge(f.gossip, gossip, true);
            f.tips = Merge(f.tips, tips, true);
            f.farewells = Merge(f.farewells, farewells, true);
            f.highAffinity = Merge(f.highAffinity, high, true);

            // Extend only banks that are already used, preserving the existing fallback order.
            if (file.categories != null)
            {
                foreach (NpcCategoryDialogue c in file.categories)
                {
                    if (c == null) continue;
                    c.greetings = Merge(c.greetings, greetings);
                    c.gossip = Merge(c.gossip, gossip);
                    c.tips = Merge(c.tips, tips);
                    c.farewells = Merge(c.farewells, farewells);
                    c.highAffinity = Merge(c.highAffinity, high);
                }
            }
            if (file.archetypes != null)
            {
                foreach (NpcArchetypeDialogue a in file.archetypes)
                {
                    if (a == null) continue;
                    a.greetings = Merge(a.greetings, greetings);
                    a.gossip = Merge(a.gossip, gossip);
                    a.tips = Merge(a.tips, tips);
                    a.farewells = Merge(a.farewells, farewells);
                    a.highAffinity = Merge(a.highAffinity, high);
                }
            }

            if (file.quests != null)
            {
                foreach (NpcQuestDefinition q in file.quests)
                {
                    if (q == null) continue;
                    string description = TextDB.MissionDescription(q.id, q.title, null);
                    if (description != null)
                    {
                        q.body = description;
                        continue;
                    }
                    if (q.kind == "visit" && q.target != null && q.target.StartsWith("Building_", StringComparison.Ordinal) &&
                        int.TryParse(q.target.Substring(9), out int building) && building >= 1 && building <= 4)
                        q.body = TextDB.Append(q.body, TextDB.Get("business." + (building - 1) + ".description", ""));
                }
            }
        }

        private static void MergeStory()
        {
            StoryQuestlineFile quest = StoryCastCatalog.Questline;
            if (quest == null || quest.beats == null) return;
            foreach (StoryQuestBeat beat in quest.beats)
            {
                if (beat == null) continue;
                string mission = TextDB.MissionDescription(beat.id, beat.title, null);
                if (mission != null)
                {
                    beat.objective = mission;
                    continue;
                }

                // Fabio's main story has different objectives. Keep those instructions
                // and add the matching business description rather than replacing them.
                if (beat.requireBusinessIndex >= 0)
                {
                    string description = TextDB.Get("business." + beat.requireBusinessIndex + ".description", "");
                    if (!string.IsNullOrEmpty(beat.incompleteHint))
                        beat.incompleteHint = TextDB.Append(beat.incompleteHint, description);
                }
                else
                {
                    switch (beat.id)
                    {
                        case "beat_02_first_keys":
                            beat.incompleteHint = TextDB.Append(beat.incompleteHint, TextDB.Get("r1_business_descriptions_0_description", ""));
                            break;
                        case "beat_03_honest_books":
                            beat.incompleteHint = TextDB.Append(beat.incompleteHint, TextDB.Get("r1_business_descriptions_0_description", ""));
                            break;
                        case "beat_08_series_seed":
                            beat.messageBody = TextDB.Append(beat.messageBody, TextDB.Get("mentor_15", ""));
                            break;
                        case "beat_11_cannoli_accord":
                            beat.messageBody = TextDB.Append(beat.messageBody, TextDB.Get("r1_business_descriptions_3_description", ""));
                            break;
                    }
                }
            }

            // Add friendly conversation to the existing story cast while retaining signature lines.
            string[] friendly = NpcGroup("encouragement", "compliment", "idle");
            StoryCastCharacter[] characters = StoryCastCatalog.Characters;
            if (characters == null || friendly.Length == 0) return;
            for (int i = 0; i < characters.Length; i++)
            {
                StoryCastCharacter c = characters[i];
                if (c == null || c.signatureLines == null || c.signatureLines.Length == 0) continue;
                string line = friendly[(i * 3) % friendly.Length];
                c.signatureLines = Merge(c.signatureLines, new[] { line });
            }
        }

        private static bool Contains(string value, string part)
        {
            return !string.IsNullOrEmpty(value) && value.IndexOf(part, StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private static TextDB.Venue VenueFor(Component component, string category, string detail)
        {
            string identity = (detail ?? "") + " " + (component != null ? component.name : "");
            if (component != null && component.transform.parent != null)
                identity += " " + component.transform.parent.name;

            foreach (TextDB.Venue v in TextDB.Venues)
            {
                if (v == null || string.IsNullOrEmpty(v.category) ||
                    !string.Equals(v.category, category, StringComparison.OrdinalIgnoreCase)) continue;

                if (v.id == "resort_lobby")
                {
                    if (Contains(identity, "resort_lobby") || Contains(identity, "resort") || Contains(identity, "hotel_lobby"))
                        return v;
                    continue;
                }
                if (v.category == "Bar")
                {
                    if (v.id == "fremont_bar" && Contains(identity, "fremont")) return v;
                    if (v.variants != null)
                        foreach (string variant in v.variants)
                            if (Contains(identity, variant)) return v;
                    continue;
                }
                return v;
            }
            if (string.Equals(category, "Bar", StringComparison.OrdinalIgnoreCase))
                return TextDB.FindVenue("fremont_bar");
            return null;
        }

        private static Place CreatePlace(Component c, TextDB.Venue venue)
        {
            return new Place { component = c, venue = venue };
        }

        private static void BuildPlace(Place p)
        {
            Component c = p.component;
            p.built = true;
            if (c is LAStorefrontInteriorSlot slot)
            {
                GameObject spawned = slot.SpawnedInterior;
                if (spawned != null)
                    SetBounds(p, spawned);
                if (!p.hasBounds)
                    p.bounds = new Bounds(c.transform.TransformPoint(new Vector3(0f, 1f, slot.availableFootprint.z * 0.5f)),
                        new Vector3(Mathf.Max(2f, slot.availableFootprint.x), 6f, Mathf.Max(2f, slot.availableFootprint.z)));
                p.hasBounds = true;
            }
            else if (c is VegasHomeInstance home)
            {
                if (home.lot != null)
                {
                    float width = Mathf.Max(2f, home.lot.widthMeters * 0.65f);
                    float depth = Mathf.Max(2f, home.lot.depthMeters * 0.65f);
                    p.bounds = new Bounds(home.transform.position + Vector3.up * 2f,
                        new Vector3(Mathf.Max(width, depth), 10f, Mathf.Max(width, depth)));
                    p.hasBounds = true;
                }
                else SetBounds(p, home.gameObject);
            }
            else
            {
                SetBounds(p, c.gameObject);
            }
            return;
        }

        private static void SetBounds(Place p, GameObject go)
        {
            Renderer[] renderers = go.GetComponentsInChildren<Renderer>(true);
            bool first = true;
            Bounds bounds = default;
            foreach (Renderer r in renderers)
            {
                if (r == null || !r.enabled && r.GetType() == typeof(ParticleSystemRenderer)) continue;
                Bounds b = r.bounds;
                // Ignore unusually large decorative or distant renderers.
                if (b.size.x > 150f || b.size.z > 150f) continue;
                if (first) { bounds = b; first = false; }
                else bounds.Encapsulate(b);
            }
            p.bounds = bounds;
            p.hasBounds = !first;
        }

        private void DiscoverVenues()
        {
            _nextDiscovery = Time.unscaledTime + 30f;
            var known = new Dictionary<Component, Place>();
            foreach (Place p in _places)
                if (p.component != null) known[p.component] = p;
            _places.Clear();

            foreach (LAInteriorOwnershipHook h in FindObjectsByType<LAInteriorOwnershipHook>(FindObjectsInactive.Include))
            {
                if (h == null) continue;
                if (_subscribed.Add(h))
                {
                    h.OnPurchased += OnInteriorPurchased;
                    if (_started && h.IsPurchased && h.TenantCompanyId == _company)
                    {
                        string existing = InteriorPurchaseTrigger(h);
                        if (existing != null) QueueTrigger(existing, true);
                    }
                }
                if (!h.gameObject.activeInHierarchy) continue;
                if (known.TryGetValue(h, out Place old)) { _places.Add(old); continue; }
                TextDB.Venue v = VenueFor(h, h.category.ToString(), h.businessId);
                if (v != null) _places.Add(CreatePlace(h, v));
            }

            foreach (LAStorefrontInteriorSlot s in FindObjectsByType<LAStorefrontInteriorSlot>())
            {
                if (s == null || s.SpawnedInterior == null) continue;
                if (s.SpawnedInterior.GetComponentInChildren<LAInteriorOwnershipHook>(true) != null) continue;
                if (known.TryGetValue(s, out Place old)) { _places.Add(old); continue; }
                string detail = s.PickedKit != null ? s.PickedKit.variantId : "";
                TextDB.Venue v = VenueFor(s, s.category.ToString(), detail);
                if (v != null) _places.Add(CreatePlace(s, v));
            }

            foreach (VegasHomeInstance h in FindObjectsByType<VegasHomeInstance>())
            {
                if (h == null) continue;
                if (known.TryGetValue(h, out Place old)) { _places.Add(old); continue; }
                string style = h.style.ToString();
                foreach (TextDB.Venue v in TextDB.Venues)
                {
                    if (v != null && !string.IsNullOrEmpty(v.homeStyle) && v.homeStyle == style)
                    {
                        _places.Add(CreatePlace(h, v));
                        break;
                    }
                }
            }
            _subscribed.RemoveWhere(h => h == null);
        }

        private static string InteriorPurchaseTrigger(LAInteriorOwnershipHook h)
        {
            if (h == null) return null;
            if (h.category == LAInteriorCategory.WeddingChapel) return "first_chapel_bought";
            if (h.category == LAInteriorCategory.Casino) return "first_casino_shop_bought";
            if (h.category == LAInteriorCategory.Retail)
            {
                if (Contains(h.businessId, "casino")) return "first_casino_shop_bought";
                foreach (LAInteriorOwnershipHook parent in h.GetComponentsInParent<LAInteriorOwnershipHook>(true))
                    if (parent != h && parent.category == LAInteriorCategory.Casino) return "first_casino_shop_bought";
            }
            return null;
        }

        private void OnInteriorPurchased(LAInteriorOwnershipHook h)
        {
            PlayerController p = PlayerController.LocalPlayer;
            if (p == null || h == null || h.TenantCompanyId != p.CompanyId.Value) return;
            string trigger = InteriorPurchaseTrigger(h);
            if (trigger != null) QueueTrigger(trigger, false);
        }

        private TextDB.Venue CurrentVenue(Vector3 position)
        {
            TextDB.Venue best = null;
            float bestSize = float.MaxValue;
            foreach (Place p in _places)
            {
                if (p.component == null || !p.component.gameObject.activeInHierarchy) continue;

                // Skip distant venues before calculating bounds on first use.
                Vector3 anchor = p.component.transform.position;
                float dx = anchor.x - position.x;
                float dz = anchor.z - position.z;
                if (dx * dx + dz * dz > 160f * 160f) continue;
                if (!p.built) BuildPlace(p);

                if (p.component is LAStorefrontInteriorSlot slot)
                {
                    Vector3 local = slot.transform.InverseTransformPoint(position);
                    if (local.z < -0.25f || local.z > slot.availableFootprint.z + 0.5f ||
                        Mathf.Abs(local.x) > slot.availableFootprint.x * 0.5f + 0.5f || local.y < -1f || local.y > 6f)
                        continue;
                }
                else if (p.component is VegasHomeInstance home && home.lot != null)
                {
                    Vector3 local = home.lot.transform.InverseTransformPoint(position);
                    if (Mathf.Abs(local.x) > home.lot.widthMeters * 0.35f ||
                        Mathf.Abs(local.z) > home.lot.depthMeters * 0.35f || local.y < -1f || local.y > 8f)
                        continue;
                }
                else
                {
                    if (!p.hasBounds)
                    {
                        if ((p.component.transform.position - position).sqrMagnitude > 9f) continue;
                    }
                    else
                    {
                        Bounds b = p.bounds;
                        b.Expand(new Vector3(0f, 1f, 0f));
                        if (!b.Contains(position)) continue;
                    }
                }

                float size = Mathf.Max(1f, p.bounds.size.x * p.bounds.size.z);
                if (size < bestSize)
                {
                    bestSize = size;
                    best = p.venue;
                }
            }
            return best;
        }

        private void ClearVenues()
        {
            foreach (LAInteriorOwnershipHook h in _subscribed)
                if (h != null) h.OnPurchased -= OnInteriorPurchased;
            _subscribed.Clear();
            _places.Clear();
        }

        private void LateUpdate()
        {
            BindDialogue();
            BindMenus();
            LateRoundFive();
            LateStoryScenes();
        }

        private void BeforeCanvasRender()
        {
            ApplyDialogue();
        }

        private void BindDialogue()
        {
            NpcLifeRuntime runtime = NpcLifeRuntime.Instance;
            NpcDialogueUi ui = runtime != null ? runtime.Dialogue : null;
            if (ui == _dialogue)
            {
                ApplyDialogue();
                return;
            }
            _dialogue = ui;
            _dialogueBody = null;
            _dialogueMeta = null;
            _dialogueSeen = null;
            _dialogueWasOpen = false;
            if (ui == null) return;

            Canvas canvas = ui.GetComponentInChildren<Canvas>(true);
            // The dialogue canvas is created at the scene root, so locate its root through the UI field.
            var rootField = typeof(NpcDialogueUi).GetField("_root", Private);
            RectTransform root = rootField != null ? rootField.GetValue(ui) as RectTransform : null;
            Transform search = root != null ? root : canvas != null ? canvas.transform : null;
            if (search != null)
            {
                foreach (Text t in search.GetComponentsInChildren<Text>(true))
                {
                    if (t.name == "Body") _dialogueBody = t;
                    else if (t.name == "Meta") _dialogueMeta = t;
                }
            }
            Action<string> previous = ui.OnChoice;
            ui.OnChoice = choice =>
            {
                _dialogueChoice = choice;
                try
                {
                    previous?.Invoke(choice);
                    ApplyDialogue(true);
                }
                finally
                {
                    _dialogueChoice = null;
                }
            };
            ApplyDialogue();
        }

        private void ApplyDialogue()
        {
            ApplyDialogue(false);
        }

        private void ApplyDialogue(bool choiceMade)
        {
            if (_dialogue == null || _dialogueBody == null) return;
            if (!_dialogue.IsOpen)
            {
                _dialogueWasOpen = false;
                _dialogueSeen = null;
                return;
            }
            string current = _dialogueBody.text ?? "";
            bool opened = !_dialogueWasOpen;
            _dialogueWasOpen = true;

            PlayerController player = PlayerController.LocalPlayer;
            TextDB.Venue venue = null;
            if (opened || choiceMade || current != _dialogueSeen)
            {
                if (player != null) venue = CurrentVenue(player.transform.position);
                bool conversational = opened || _dialogueChoice == "greetings" ||
                                      _dialogueChoice == "gossip" || _dialogueChoice == "tips";
                string regional = "";
                if (conversational && player != null && (venue == null || _useRegionBark))
                {
                    regional = RegionBark(player.transform.position);
                    _useRegionBark = false;
                }
                else if (conversational && venue != null)
                    _useRegionBark = true;

                if (!string.IsNullOrEmpty(regional))
                {
                    string region = CurrentRegion(player.transform.position);
                    current = regional;
                    _dialogueBody.text = current;
                    if (_dialogueMeta != null && region != null)
                        _dialogueMeta.text = TextDB.Get("r5_regions." + region + ".name", _dialogueMeta.text);
                }
                else if (venue != null && conversational)
                {
                    string bark = TextDB.Pick(venue.barks, "");
                    if (venue.barks != null && venue.barks.Length > 1 && bark == _lastVenueBark)
                    {
                        int index = Array.IndexOf(venue.barks, bark);
                        bark = venue.barks[(index + 1) % venue.barks.Length];
                    }
                    if (!string.IsNullOrEmpty(bark))
                    {
                        _lastVenueBark = bark;
                        string description = opened ? TextDB.Get("venue." + venue.id + ".description", "") : "";
                        current = string.IsNullOrEmpty(description) ? bark : description + " " + bark;
                        _dialogueBody.text = current;
                    }
                    if (_dialogueMeta != null)
                        _dialogueMeta.text = TextDB.Get("venue." + venue.id + ".name", _dialogueMeta.text);
                }
                _dialogueSeen = current;
            }
        }
    }
}
