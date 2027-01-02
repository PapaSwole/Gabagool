using System;
using System.Reflection;
using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Audio
{
    /// <summary>
    /// Builds a stable <see cref="VoiceProfile"/> from whatever identity a speaker
    /// currently exposes. Missing fields (age, personality, wardrobe) are optional
    /// so this compiles before later character PRs land.
    /// </summary>
    public static class VoiceProfileResolver
    {
        public static VoiceProfile FromSpeaker(GameObject speaker)
        {
            if (speaker == null)
                return VoiceProfile.Default();

            int seed = speaker.GetInstanceID();
            VoiceGender gender = VoiceGender.Neutral;
            VoiceAge age = VoiceAge.Adult;
            string archetypeId = null;
            string personality = null;
            string displayName = speaker.name;
            float height = 1f;
            string bodyType = null;

            CharacterVisualHost host = speaker.GetComponent<CharacterVisualHost>()
                ?? speaker.GetComponentInParent<CharacterVisualHost>()
                ?? speaker.GetComponentInChildren<CharacterVisualHost>();
            if (host != null && host.Appearance != null)
            {
                CharacterAppearance look = host.Appearance;
                seed = look.Seed != 0 ? look.Seed : seed;
                gender = look.Gender == CharacterGender.Female ? VoiceGender.Female : VoiceGender.Male;
                archetypeId = look.ArchetypeId;
                displayName = string.IsNullOrEmpty(look.DisplayName) ? displayName : look.DisplayName;
                height = look.HeightScale > 0.1f ? look.HeightScale : 1f;
                bodyType = look.BodyType;
                TryReadOptionalLookFields(look, ref age, ref personality);
            }

            NpcIdentity identity = speaker.GetComponent<NpcIdentity>()
                ?? speaker.GetComponentInParent<NpcIdentity>();
            if (identity != null)
            {
                if (!string.IsNullOrEmpty(identity.ArchetypeId))
                    archetypeId = identity.ArchetypeId;
                if (!string.IsNullOrEmpty(identity.DisplayName))
                    displayName = identity.DisplayName;
                if (identity.Traits != null && identity.Traits.Length > 0)
                    personality = string.Join(" ", identity.Traits);
                else if (string.IsNullOrEmpty(personality) && !string.IsNullOrEmpty(identity.Tagline))
                    personality = identity.Tagline;
            }

            Gabagool.NpcLife.NpcPersonaTag tag = speaker.GetComponent<Gabagool.NpcLife.NpcPersonaTag>()
                ?? speaker.GetComponentInParent<Gabagool.NpcLife.NpcPersonaTag>();
            if (tag != null && tag.Persona != null)
            {
                Gabagool.NpcLife.NpcPersona persona = tag.Persona;
                if (persona.Seed != 0)
                    seed = persona.Seed;
                if (!string.IsNullOrEmpty(persona.ArchetypeId))
                    archetypeId = persona.ArchetypeId;
                if (!string.IsNullOrEmpty(persona.DisplayName))
                    displayName = persona.DisplayName;
                if (persona.Traits != null && persona.Traits.Length > 0)
                    personality = string.Join(" ", persona.Traits);
            }

            TryReadSpeakerReflection(speaker, ref seed, ref gender, ref age, ref archetypeId, ref personality, ref displayName);

            if (!string.IsNullOrEmpty(archetypeId) && NpcRoster.TryGet(archetypeId, out NpcArchetype archetype) && archetype != null)
            {
                if (age == VoiceAge.Adult)
                    age = AgeFromRange(archetype.appearance != null ? archetype.appearance.age_range : null, seed);
                if (string.IsNullOrEmpty(personality))
                    personality = PersonalityFromArchetype(archetype);
            }

            if (seed == speaker.GetInstanceID() && !string.IsNullOrEmpty(displayName))
                seed = CharacterSeed.HashString(displayName, 0x51A7);

            return FromTraits(seed, gender, age, archetypeId, personality, height, bodyType);
        }

        public static VoiceProfile FromTraits(
            int seed,
            VoiceGender gender,
            VoiceAge age,
            string archetypeId,
            string personality,
            float heightScale = 1f,
            string bodyType = null)
        {
            var profile = new VoiceProfile
            {
                Seed = seed,
                Gender = gender,
                Age = age,
                ArchetypeId = archetypeId,
                Personality = personality
            };

            float genderPitch = 1f;
            switch (gender)
            {
                case VoiceGender.Male: genderPitch = 0.86f; break;
                case VoiceGender.Female: genderPitch = 1.18f; break;
                default: genderPitch = 1.02f; break;
            }

            float agePitch = 1f;
            switch (age)
            {
                case VoiceAge.Young: agePitch = 1.12f; break;
                case VoiceAge.Senior: agePitch = 0.90f; break;
            }

            float heightPitch = Mathf.Clamp(1.08f - (heightScale - 1f) * 0.8f, 0.88f, 1.14f);
            float bodyPitch = 1f;
            if (!string.IsNullOrEmpty(bodyType))
            {
                string body = bodyType.ToLowerInvariant();
                if (body.Contains("heavy") || body.Contains("muscular"))
                    bodyPitch = 0.94f;
                else if (body.Contains("slim") || body.Contains("short"))
                    bodyPitch = 1.05f;
                else if (body.Contains("tall"))
                    bodyPitch = 0.96f;
            }

            float seedPitch = 0.94f + CharacterSeed.Pick01(seed, 41) * 0.12f;
            profile.Pitch = Mathf.Clamp(genderPitch * agePitch * heightPitch * bodyPitch * seedPitch, 0.68f, 1.62f);
            profile.PitchVariance = 0.04f + CharacterSeed.Pick01(seed, 42) * 0.05f;
            profile.Timbre = CharacterSeed.Pick01(seed, 43);
            profile.Nasal = 0.08f + CharacterSeed.Pick01(seed, 44) * 0.45f;
            profile.Speed = 0.88f + CharacterSeed.Pick01(seed, 45) * 0.28f;
            profile.Volume = 0.48f + CharacterSeed.Pick01(seed, 46) * 0.16f;
            profile.SyllablesPerBlip = CharacterSeed.Pick01(seed, 47) < 0.35f ? 1 : 2;

            ApplyPersonality(profile, personality, archetypeId);
            ApplyArchetype(profile, archetypeId);
            return profile;
        }

        private static void ApplyPersonality(VoiceProfile profile, string personality, string archetypeId)
        {
            string blob = ((personality ?? "") + " " + (archetypeId ?? "")).ToLowerInvariant();
            if (blob.Length == 0)
                return;

            if (ContainsAny(blob, "shy", "quiet", "soft", "timid", "gentle"))
            {
                profile.Volume *= 0.78f;
                profile.Speed *= 0.90f;
                profile.Pitch *= 0.98f;
            }
            else if (ContainsAny(blob, "loud", "boister", "rowdy", "hype", "party"))
            {
                profile.Volume *= 1.18f;
                profile.Speed *= 1.12f;
                profile.PitchVariance += 0.03f;
            }
            else if (ContainsAny(blob, "nervous", "anxious", "jitter"))
            {
                profile.Speed *= 1.18f;
                profile.PitchVariance += 0.04f;
            }
            else if (ContainsAny(blob, "calm", "smooth", "cool", "laid"))
            {
                profile.Speed *= 0.92f;
                profile.PitchVariance *= 0.7f;
            }
            else if (ContainsAny(blob, "gruff", "tough", "stern", "serious"))
            {
                profile.Pitch *= 0.92f;
                profile.Nasal *= 0.7f;
                profile.Timbre *= 0.8f;
            }
            else if (ContainsAny(blob, "cheerful", "bubbly", "bright", "chipper", "enthusias"))
            {
                profile.Pitch *= 1.06f;
                profile.Speed *= 1.08f;
                profile.Timbre = Mathf.Min(1f, profile.Timbre + 0.15f);
            }

            profile.Pitch = Mathf.Clamp(profile.Pitch, 0.68f, 1.62f);
            profile.Volume = Mathf.Clamp(profile.Volume, 0.25f, 0.85f);
            profile.Speed = Mathf.Clamp(profile.Speed, 0.7f, 1.45f);
        }

        private static void ApplyArchetype(VoiceProfile profile, string archetypeId)
        {
            if (string.IsNullOrEmpty(archetypeId))
                return;

            string id = archetypeId.ToLowerInvariant();
            if (ContainsAny(id, "dealer", "banker", "lawyer", "suit", "vip", "high_roller"))
            {
                profile.Speed *= 0.96f;
                profile.Nasal *= 0.85f;
            }
            else if (ContainsAny(id, "tourist", "party", "bachelor", "nightlife"))
            {
                profile.Speed *= 1.08f;
                profile.PitchVariance += 0.02f;
            }
            else if (ContainsAny(id, "retire", "senior", "old"))
            {
                profile.Age = VoiceAge.Senior;
                profile.Pitch *= 0.93f;
                profile.Speed *= 0.88f;
            }
            else if (ContainsAny(id, "kid", "teen", "student"))
            {
                profile.Age = VoiceAge.Young;
                profile.Pitch *= 1.08f;
            }
            else if (ContainsAny(id, "security", "bouncer", "guard", "police"))
            {
                profile.Pitch *= 0.90f;
                profile.Volume *= 1.05f;
            }

            profile.Pitch = Mathf.Clamp(profile.Pitch, 0.68f, 1.62f);
        }

        private static VoiceAge AgeFromRange(int[] ageRange, int seed)
        {
            if (ageRange == null || ageRange.Length == 0)
                return VoiceAge.Adult;

            int min = ageRange[0];
            int max = ageRange.Length > 1 ? ageRange[1] : ageRange[0];
            if (max < min)
            {
                int tmp = min;
                min = max;
                max = tmp;
            }

            int age = min + CharacterSeed.Hash(seed, 51) % Mathf.Max(1, max - min + 1);
            if (age < 25) return VoiceAge.Young;
            if (age >= 60) return VoiceAge.Senior;
            return VoiceAge.Adult;
        }

        private static string PersonalityFromArchetype(NpcArchetype archetype)
        {
            if (archetype == null)
                return null;
            if (!string.IsNullOrEmpty(archetype.category) && !string.IsNullOrEmpty(archetype.role))
                return archetype.category + " " + archetype.role;
            return archetype.category ?? archetype.role ?? archetype.description;
        }

        private static void TryReadOptionalLookFields(CharacterAppearance look, ref VoiceAge age, ref string personality)
        {
            object boxed = look;
            TryReadAge(boxed, ref age);
            TryReadString(boxed, ref personality, "Personality", "personality", "Mood", "mood");
        }

        private static void TryReadSpeakerReflection(
            GameObject speaker,
            ref int seed,
            ref VoiceGender gender,
            ref VoiceAge age,
            ref string archetypeId,
            ref string personality,
            ref string displayName)
        {
            MonoBehaviour[] behaviours = speaker.GetComponents<MonoBehaviour>();
            for (int i = 0; i < behaviours.Length; i++)
            {
                MonoBehaviour behaviour = behaviours[i];
                if (behaviour == null)
                    continue;

                Type type = behaviour.GetType();
                string typeName = type.Name;
                if (typeName.IndexOf("Identity", StringComparison.OrdinalIgnoreCase) < 0 &&
                    typeName.IndexOf("Personality", StringComparison.OrdinalIgnoreCase) < 0 &&
                    typeName.IndexOf("Profile", StringComparison.OrdinalIgnoreCase) < 0 &&
                    typeName.IndexOf("Cast", StringComparison.OrdinalIgnoreCase) < 0 &&
                    typeName.IndexOf("Dialogue", StringComparison.OrdinalIgnoreCase) < 0)
                    continue;

                TryReadInt(behaviour, ref seed, "Seed", "seed", "VoiceSeed");
                TryReadGender(behaviour, ref gender);
                TryReadAge(behaviour, ref age);
                TryReadString(behaviour, ref archetypeId, "ArchetypeId", "archetypeId", "Archetype");
                TryReadString(behaviour, ref personality, "Personality", "personality", "Trait", "Mood");
                TryReadString(behaviour, ref displayName, "DisplayName", "displayName", "CharacterName");
            }
        }

        private static void TryReadGender(object target, ref VoiceGender gender)
        {
            object value = ReadMember(target, "Gender", "gender", "VoiceGender");
            if (value == null)
                return;

            string text = value.ToString();
            if (text.IndexOf("Female", StringComparison.OrdinalIgnoreCase) >= 0 ||
                text.IndexOf("Woman", StringComparison.OrdinalIgnoreCase) >= 0)
                gender = VoiceGender.Female;
            else if (text.IndexOf("Male", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     text.IndexOf("Man", StringComparison.OrdinalIgnoreCase) >= 0)
                gender = VoiceGender.Male;
        }

        private static void TryReadAge(object target, ref VoiceAge age)
        {
            object value = ReadMember(target, "Age", "age", "AgeYears", "Years");
            if (value == null)
                return;

            if (value is int years)
            {
                if (years > 0 && years < 25) age = VoiceAge.Young;
                else if (years >= 60) age = VoiceAge.Senior;
                else if (years >= 25) age = VoiceAge.Adult;
                return;
            }

            string text = value.ToString();
            if (int.TryParse(text, out int parsed))
            {
                if (parsed > 0 && parsed < 25) age = VoiceAge.Young;
                else if (parsed >= 60) age = VoiceAge.Senior;
                else if (parsed >= 25) age = VoiceAge.Adult;
                return;
            }

            if (text.IndexOf("Young", StringComparison.OrdinalIgnoreCase) >= 0 ||
                text.IndexOf("Teen", StringComparison.OrdinalIgnoreCase) >= 0)
                age = VoiceAge.Young;
            else if (text.IndexOf("Senior", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     text.IndexOf("Old", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     text.IndexOf("Elder", StringComparison.OrdinalIgnoreCase) >= 0)
                age = VoiceAge.Senior;
        }

        private static void TryReadInt(object target, ref int current, params string[] names)
        {
            object value = ReadMember(target, names);
            if (value is int i && i != 0)
                current = i;
        }

        private static void TryReadString(object target, ref string current, params string[] names)
        {
            object value = ReadMember(target, names);
            if (value is string s && !string.IsNullOrEmpty(s))
                current = s;
        }

        private static object ReadMember(object target, params string[] names)
        {
            if (target == null || names == null)
                return null;

            Type type = target.GetType();
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            for (int i = 0; i < names.Length; i++)
            {
                FieldInfo field = type.GetField(names[i], flags);
                if (field != null)
                    return field.GetValue(target);
                PropertyInfo property = type.GetProperty(names[i], flags);
                if (property != null && property.GetIndexParameters().Length == 0)
                {
                    try { return property.GetValue(target, null); }
                    catch (Exception) { }
                }
            }

            return null;
        }

        private static bool ContainsAny(string blob, params string[] needles)
        {
            for (int i = 0; i < needles.Length; i++)
            {
                if (blob.IndexOf(needles[i], StringComparison.Ordinal) >= 0)
                    return true;
            }
            return false;
        }
    }
}
