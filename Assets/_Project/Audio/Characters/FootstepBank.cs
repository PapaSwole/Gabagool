using System;
using UnityEngine;
using Gabagool.Characters;

namespace Gabagool.Audio
{
    public enum FootstepSurface
    {
        Pavement = 0,
        Carpet = 1,
        Tile = 2,
        Wood = 3
    }

    public enum ShoeType
    {
        Sneaker = 0,
        Oxford = 1,
        Heel = 2,
        Boot = 3,
        Sandal = 4,
        Loafer = 5
    }

    /// <summary>
    /// Surface + shoe footstep clips. Pavement prefers the existing Kenney
    /// concrete SFX when those Resources are present; other surfaces and shoe
    /// colors are synthesized so the set stays complete without extra downloads.
    /// </summary>
    public static class FootstepBank
    {
        public const int Variants = 4;

        private static AudioClip[,,] _clips;
        private static AudioClip[] _pavementLibrary;
        private static bool _ready;

        public static void EnsureReady()
        {
            if (_ready)
                return;

            _pavementLibrary = LoadExistingPavement();
            int surfaces = 4;
            int shoes = 6;
            _clips = new AudioClip[surfaces, shoes, Variants];
            for (int surface = 0; surface < surfaces; surface++)
            {
                for (int shoe = 0; shoe < shoes; shoe++)
                {
                    for (int variant = 0; variant < Variants; variant++)
                        _clips[surface, shoe, variant] = BuildClip((FootstepSurface)surface, (ShoeType)shoe, variant);
                }
            }

            _ready = true;
        }

        public static AudioClip Pick(FootstepSurface surface, ShoeType shoe, int salt)
        {
            EnsureReady();
            int variant = Mathf.Abs(salt) % Variants;
            if (surface == FootstepSurface.Pavement && _pavementLibrary != null && _pavementLibrary.Length > 0 &&
                shoe != ShoeType.Heel && shoe != ShoeType.Sandal)
            {
                AudioClip library = _pavementLibrary[Mathf.Abs(salt) % _pavementLibrary.Length];
                if (library != null)
                    return library;
            }

            return _clips[(int)surface, (int)shoe, variant];
        }

        public static float PitchFor(ShoeType shoe, int salt)
        {
            float pitch = 1f;
            switch (shoe)
            {
                case ShoeType.Heel: pitch = 1.12f; break;
                case ShoeType.Boot: pitch = 0.90f; break;
                case ShoeType.Sandal: pitch = 1.06f; break;
                case ShoeType.Oxford: pitch = 0.98f; break;
                case ShoeType.Loafer: pitch = 1.00f; break;
                default: pitch = 1.02f; break;
            }

            float jitter = ((Mathf.Abs(salt) % 1000) / 1000f) * 0.08f - 0.04f;
            return pitch + jitter;
        }

        public static float GainFor(FootstepSurface surface, ShoeType shoe)
        {
            float gain = 0.42f;
            switch (surface)
            {
                case FootstepSurface.Carpet: gain = 0.28f; break;
                case FootstepSurface.Tile: gain = 0.46f; break;
                case FootstepSurface.Wood: gain = 0.40f; break;
            }

            if (shoe == ShoeType.Boot) gain *= 1.12f;
            if (shoe == ShoeType.Sandal) gain *= 0.86f;
            if (shoe == ShoeType.Heel) gain *= 1.05f;
            return gain;
        }

        public static FootstepSurface DetectSurface(Transform walker, float probeDistance)
        {
            if (walker == null)
                return FootstepSurface.Pavement;

            Vector3 origin = walker.position + Vector3.up * 0.25f;
            if (!Physics.Raycast(origin, Vector3.down, out RaycastHit hit, probeDistance, ~0, QueryTriggerInteraction.Ignore))
                return FootstepSurface.Pavement;

            string blob = BuildHitBlob(hit);
            if (ContainsAny(blob, "carpet", "rug", "felt", "fabric", "runner"))
                return FootstepSurface.Carpet;
            if (ContainsAny(blob, "tile", "marble", "ceramic", "porcelain", "lino", "vinyl"))
                return FootstepSurface.Tile;
            if (ContainsAny(blob, "wood", "plank", "parquet", "hardwood", "timber", "deck"))
                return FootstepSurface.Wood;
            if (ContainsAny(blob, "pavement", "concrete", "sidewalk", "asphalt", "stone", "curb", "road", "street"))
                return FootstepSurface.Pavement;

            if (hit.collider != null)
            {
                string layer = LayerMask.LayerToName(hit.collider.gameObject.layer);
                if (!string.IsNullOrEmpty(layer) && layer.IndexOf("Street", StringComparison.OrdinalIgnoreCase) >= 0)
                    return FootstepSurface.Pavement;
            }

            return FootstepSurface.Pavement;
        }

        public static ShoeType ResolveShoe(GameObject walker)
        {
            if (walker == null)
                return ShoeType.Sneaker;

            string hint = null;
            CharacterVisualHost host = walker.GetComponent<CharacterVisualHost>()
                ?? walker.GetComponentInParent<CharacterVisualHost>();
            if (host != null && host.Appearance != null)
            {
                CharacterAppearance look = host.Appearance;
                hint = FirstNonEmpty(look.FeetSourceId, look.CompleteSourceId, look.LegsSourceId, look.ArchetypeId);
                if (look.PlayerDetailed || look.ShoesIndex > 0)
                    hint = PlayerLookCatalog.NameOf(PlayerLookCatalog.Shoes, look.ShoesIndex);
                if (!string.IsNullOrEmpty(look.ArchetypeId) && NpcRoster.TryGet(look.ArchetypeId, out NpcArchetype archetype) &&
                    archetype != null && archetype.appearance != null && archetype.appearance.shoes != null &&
                    archetype.appearance.shoes.Length > 0)
                {
                    int seed = look.Seed != 0 ? look.Seed : walker.GetInstanceID();
                    hint = archetype.appearance.shoes[CharacterSeed.PickIndex(seed, 61, archetype.appearance.shoes.Length)];
                }
            }

            NpcIdentity identity = walker.GetComponent<NpcIdentity>();
            if (string.IsNullOrEmpty(hint) && identity != null)
                hint = identity.ArchetypeId;

            hint = FirstNonEmpty(hint, ReadOptionalShoe(walker), walker.name);
            return ClassifyShoe(hint);
        }

        public static ShoeType ClassifyShoe(string hint)
        {
            if (string.IsNullOrEmpty(hint))
                return ShoeType.Sneaker;

            string blob = hint.ToLowerInvariant();
            if (ContainsAny(blob, "heel", "stiletto", "pump", "wedge"))
                return ShoeType.Heel;
            if (ContainsAny(blob, "boot", "cowboy", "work boot"))
                return ShoeType.Boot;
            if (ContainsAny(blob, "sandal", "flip", "slide", "barefoot"))
                return ShoeType.Sandal;
            if (ContainsAny(blob, "oxford", "dress shoe", "brogue", "dress"))
                return ShoeType.Oxford;
            if (ContainsAny(blob, "loafer", "slip-on", "slip on", "mule"))
                return ShoeType.Loafer;
            if (ContainsAny(blob, "sneaker", "trainer", "athletic", "running", "canvas"))
                return ShoeType.Sneaker;
            if (ContainsAny(blob, "suit", "formal", "dealer", "banker"))
                return ShoeType.Oxford;
            return ShoeType.Sneaker;
        }

        private static AudioClip[] LoadExistingPavement()
        {
            var clips = new System.Collections.Generic.List<AudioClip>(5);
            for (int i = 0; i < 5; i++)
            {
                AudioClip clip = Resources.Load<AudioClip>("GabagoolAudio/SFX/footstep_concrete_00" + i);
                if (clip != null)
                    clips.Add(clip);
            }

            return clips.Count > 0 ? clips.ToArray() : null;
        }

        private static AudioClip BuildClip(FootstepSurface surface, ShoeType shoe, int variant)
        {
            float duration = surface == FootstepSurface.Carpet ? 0.11f : 0.085f;
            if (shoe == ShoeType.Boot) duration += 0.02f;
            float[] samples = CharacterAudioSynth.AllocSeconds(duration);
            uint noise = (uint)(0xC0FFEE11u + (int)surface * 131 + (int)shoe * 17 + variant * 9);

            float thumpHz = 78f;
            float clickHz = 1400f;
            float lpCut = 1800f;
            switch (surface)
            {
                case FootstepSurface.Carpet:
                    thumpHz = 62f;
                    clickHz = 700f;
                    lpCut = 700f;
                    break;
                case FootstepSurface.Tile:
                    thumpHz = 96f;
                    clickHz = 2400f;
                    lpCut = 4200f;
                    break;
                case FootstepSurface.Wood:
                    thumpHz = 110f;
                    clickHz = 1600f;
                    lpCut = 2200f;
                    break;
            }

            if (shoe == ShoeType.Heel)
            {
                clickHz *= 1.35f;
                thumpHz *= 1.08f;
            }
            else if (shoe == ShoeType.Boot)
            {
                thumpHz *= 0.82f;
                lpCut *= 0.85f;
            }
            else if (shoe == ShoeType.Sandal)
            {
                clickHz *= 1.1f;
                thumpHz *= 1.15f;
            }
            else if (shoe == ShoeType.Sneaker)
            {
                lpCut *= 0.9f;
            }

            float lp = 0f;
            float body = 0f;
            for (int i = 0; i < samples.Length; i++)
            {
                float t = i / (float)CharacterAudioSynth.SampleRate;
                float n = CharacterAudioSynth.NextNoise(ref noise);
                n = CharacterAudioSynth.OnePoleLowpass(n, ref lp, lpCut);
                float impact = Mathf.Exp(-t * (surface == FootstepSurface.Carpet ? 28f : 48f));
                float thump = Mathf.Sin(2f * Mathf.PI * thumpHz * t) * Mathf.Exp(-t * 22f);
                float click = Mathf.Sin(2f * Mathf.PI * clickHz * t) * Mathf.Exp(-t * (shoe == ShoeType.Heel ? 70f : 90f));
                float wood = surface == FootstepSurface.Wood
                    ? Mathf.Sin(2f * Mathf.PI * 190f * t) * Mathf.Exp(-t * 16f) * 0.35f
                    : 0f;
                body = CharacterAudioSynth.OnePoleLowpass(thump + wood, ref body, 240f);
                float sample = n * impact * (surface == FootstepSurface.Tile ? 0.55f : 0.38f) + body * 0.7f + click * (surface == FootstepSurface.Carpet ? 0.08f : 0.22f);
                samples[i] = sample * CharacterAudioSynth.Envelope(i, samples.Length, 0.02f, 0.35f);
            }

            CharacterAudioSynth.Normalize(samples, surface == FootstepSurface.Carpet ? 0.45f : 0.62f);
            return CharacterAudioSynth.CreateClip("step_" + surface + "_" + shoe + "_" + variant, samples);
        }

        private static string BuildHitBlob(RaycastHit hit)
        {
            var builder = new System.Text.StringBuilder(128);
            if (hit.collider != null)
            {
                builder.Append(hit.collider.name).Append(' ');
                builder.Append(hit.collider.tag).Append(' ');
                if (hit.collider.sharedMaterial != null)
                    builder.Append(hit.collider.sharedMaterial.name).Append(' ');
                Transform t = hit.collider.transform;
                int depth = 0;
                while (t != null && depth < 4)
                {
                    builder.Append(t.name).Append(' ');
                    t = t.parent;
                    depth++;
                }
            }

            Renderer renderer = hit.collider != null ? hit.collider.GetComponent<Renderer>() : null;
            if (renderer != null && renderer.sharedMaterial != null)
                builder.Append(renderer.sharedMaterial.name);
            return builder.ToString().ToLowerInvariant();
        }

        private static string ReadOptionalShoe(GameObject walker)
        {
            MonoBehaviour[] behaviours = walker.GetComponents<MonoBehaviour>();
            for (int i = 0; i < behaviours.Length; i++)
            {
                if (behaviours[i] == null)
                    continue;
                object value = ReadMember(behaviours[i], "ShoeType", "shoeType", "Shoes", "shoes", "Footwear");
                if (value is string s && !string.IsNullOrEmpty(s))
                    return s;
            }

            return null;
        }

        private static object ReadMember(object target, params string[] names)
        {
            Type type = target.GetType();
            const System.Reflection.BindingFlags flags =
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
            for (int i = 0; i < names.Length; i++)
            {
                var field = type.GetField(names[i], flags);
                if (field != null)
                    return field.GetValue(target);
                var property = type.GetProperty(names[i], flags);
                if (property != null && property.GetIndexParameters().Length == 0)
                {
                    try { return property.GetValue(target, null); }
                    catch (Exception) { }
                }
            }

            return null;
        }

        private static string FirstNonEmpty(params string[] values)
        {
            if (values == null)
                return null;
            for (int i = 0; i < values.Length; i++)
            {
                if (!string.IsNullOrEmpty(values[i]))
                    return values[i];
            }

            return null;
        }

        private static bool ContainsAny(string blob, params string[] needles)
        {
            if (string.IsNullOrEmpty(blob))
                return false;
            for (int i = 0; i < needles.Length; i++)
            {
                if (blob.IndexOf(needles[i], StringComparison.Ordinal) >= 0)
                    return true;
            }

            return false;
        }
    }
}
