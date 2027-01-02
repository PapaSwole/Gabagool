using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using Gabagool.NpcLife;
using Gabagool.Phone;
using Gabagool.Story.Cast;
using Gabagool.Story.Intro;
using Gabagool.UI;

namespace Gabagool.Writing
{
    public sealed partial class TextIntegration
    {
        private readonly Dictionary<Transform, Text> _languageSettings = new Dictionary<Transform, Text>();

        private static string LanguageSettingText()
        {
            return TextDB.Get("settings_text_language", "Language: Uncensored / Clean") +
                   "    [" + (TextDB.IsClean ? "Clean" : "Uncensored") + "]";
        }

        private void AddLanguageSetting(RectTransform root)
        {
            if (root == null) return;
            RectTransform card = root.Find("Card") as RectTransform;
            if (card == null) return;
            if (_languageSettings.TryGetValue(card, out Text existing) && existing != null) return;
            Transform previous = card.Find("TextLanguage");
            if (previous != null)
            {
                Text found = previous.GetComponentInChildren<Text>(true);
                if (found != null) _languageSettings[card] = found;
                return;
            }

            Button button = VegasUi.CreateButton(card, "TextLanguage", LanguageSettingText(),
                () => TextDB.SetClean(!TextDB.IsClean));
            VegasUi.SetHeight(button, 40f);
            Transform close = card.Find("Close");
            if (close != null) button.transform.SetSiblingIndex(close.GetSiblingIndex());
            Text label = button.GetComponentInChildren<Text>(true);
            if (label != null)
            {
                label.resizeTextForBestFit = true;
                label.resizeTextMinSize = 12;
                label.resizeTextMaxSize = 20;
                _languageSettings[card] = label;
            }
        }

        private void OnLanguageChanged()
        {
            Func<string, string> tr = TextDB.TranslateCurrent;
            _translatedArrays.Clear();

            NpcDialogueFile file = NpcDialogueCatalog.Dialogue;
            if (file != null)
            {
                if (file.fallback != null)
                {
                    NpcLineBank f = file.fallback;
                    TranslateLines(f.greetings);
                    TranslateLines(f.gossip);
                    TranslateLines(f.tips);
                    TranslateLines(f.farewells);
                    TranslateLines(f.highAffinity);
                }
                if (file.categories != null)
                    foreach (NpcCategoryDialogue c in file.categories)
                    {
                        if (c == null) continue;
                        TranslateLines(c.greetings);
                        TranslateLines(c.gossip);
                        TranslateLines(c.tips);
                        TranslateLines(c.farewells);
                        TranslateLines(c.highAffinity);
                    }
                if (file.archetypes != null)
                    foreach (NpcArchetypeDialogue a in file.archetypes)
                    {
                        if (a == null) continue;
                        TranslateLines(a.greetings);
                        TranslateLines(a.gossip);
                        TranslateLines(a.tips);
                        TranslateLines(a.farewells);
                        TranslateLines(a.highAffinity);
                    }
                if (file.quests != null)
                    foreach (NpcQuestDefinition q in file.quests)
                        if (q != null) q.body = tr(q.body);
            }

            StoryQuestlineFile quest = StoryCastCatalog.Questline;
            if (quest != null && quest.beats != null)
                foreach (StoryQuestBeat beat in quest.beats)
                {
                    if (beat == null) continue;
                    beat.title = tr(beat.title);
                    beat.objective = tr(beat.objective);
                    beat.incompleteHint = tr(beat.incompleteHint);
                    beat.messageBody = tr(beat.messageBody);
                }

            if (file != null && file.quests != null)
                foreach (NpcQuestDefinition q in file.quests)
                    if (q != null) q.title = tr(q.title);

            StoryCastCharacter[] characters = StoryCastCatalog.Characters;
            if (characters != null)
                foreach (StoryCastCharacter c in characters)
                    if (c != null) TranslateLines(c.signatureLines);

            IntroStepCopy[] steps = IntroTutorialSteps.Script;
            if (steps != null)
                foreach (IntroStepCopy step in steps)
                    if (step != null) step.Body = tr(step.Body);

            foreach (TextDB.Mentor m in _pending)
                if (m != null) m.text = tr(m.text);

            var scenes = new HashSet<TextDB.StoryScene>();
            foreach (TextDB.StoryScene scene in _sceneQueue) scenes.Add(scene);
            if (_activeScene != null) scenes.Add(_activeScene);
            foreach (TextDB.StoryScene old in scenes)
            {
                TextDB.StoryScene current = TextDB.FindScene(old.id);
                if (current == null || ReferenceEquals(old, current)) continue;
                old.title = current.title;
                old.skipPrompt = current.skipPrompt;
                if (old.lines != null && current.lines != null)
                    for (int i = 0; i < old.lines.Length && i < current.lines.Length; i++)
                        if (old.lines[i] != null && current.lines[i] != null)
                            old.lines[i].text = current.lines[i].text;
            }
            foreach (Place p in _places)
            {
                if (p == null || p.venue == null) continue;
                TextDB.Venue current = TextDB.FindVenue(p.venue.id);
                if (current != null) p.venue = current;
            }

            PhoneFeed feed = GetPhoneFeed();
            if (feed != null) feed.TranslateLanguage();
            PhoneFeed active = PhoneFeed.ActiveFeed;
            if (active != null && !ReferenceEquals(active, feed)) active.TranslateLanguage();

            int count = _welcomeQueue.Count;
            for (int i = 0; i < count; i++) _welcomeQueue.Enqueue(tr(_welcomeQueue.Dequeue()));
            _lastWelcome = tr(_lastWelcome);
            _lastVenueBark = tr(_lastVenueBark);

            foreach (Text label in FindObjectsByType<Text>(FindObjectsInactive.Include))
            {
                if (label == null || label.GetComponentInParent<InputField>(true) != null) continue;
                string translated = tr(label.text);
                if (translated != label.text) label.text = translated;
            }
            foreach (TextTooltip tip in FindObjectsByType<TextTooltip>(FindObjectsInactive.Include))
                if (tip != null) tip.Content = tr(tip.Content);

            if (_dialogueBody != null) _dialogueSeen = tr(_dialogueSeen);

            foreach (var pair in _languageSettings)
                if (pair.Value != null) pair.Value.text = LanguageSettingText();
            _translatedArrays.Clear();
            _nextMenuScan = 0f;
        }

        private readonly HashSet<string[]> _translatedArrays = new HashSet<string[]>();
        private void TranslateLines(string[] lines)
        {
            if (lines == null || !_translatedArrays.Add(lines)) return;
            for (int i = 0; i < lines.Length; i++)
                lines[i] = TextDB.TranslateCurrent(lines[i]);
        }
    }
}
