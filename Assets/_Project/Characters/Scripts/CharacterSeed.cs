using UnityEngine;

namespace Gabagool.Characters
{
    /// <summary>
    /// Deterministic hash helpers. The same seed always produces the same character.
    /// </summary>
    public static class CharacterSeed
    {
        public static int Hash(int seed, int salt)
        {
            unchecked
            {
                uint x = (uint)seed;
                x ^= (uint)salt * 0x9E3779B9u;
                x ^= x >> 16;
                x *= 0x7FEB352Du;
                x ^= x >> 15;
                x *= 0x846CA68Bu;
                x ^= x >> 16;
                return (int)(x & 0x7FFFFFFF);
            }
        }

        public static int HashString(string value, int salt = 0)
        {
            unchecked
            {
                int hash = 23 + salt * 31;
                if (string.IsNullOrEmpty(value))
                    return Hash(hash, salt);
                for (int i = 0; i < value.Length; i++)
                    hash = hash * 31 + value[i];
                return Hash(hash, salt);
            }
        }

        public static int FromClientId(ulong clientId)
        {
            return Hash((int)(clientId & 0x7FFFFFFF), 0x51ED);
        }

        public static int FromWalker(byte walkerId, byte colorIndex)
        {
            return Hash(walkerId * 397 + colorIndex, 0xC0FFEE);
        }

        public static int PickIndex(int seed, int salt, int count)
        {
            if (count <= 0)
                return 0;
            return Hash(seed, salt) % count;
        }

        public static float Pick01(int seed, int salt)
        {
            return (Hash(seed, salt) % 10000) / 10000f;
        }

        public static Color ParseHex(string hex, Color fallback)
        {
            if (string.IsNullOrEmpty(hex))
                return fallback;
            if (hex[0] == '#')
                hex = hex.Substring(1);
            if (hex.Length < 6)
                return fallback;
            if (!ColorUtility.TryParseHtmlString("#" + hex.Substring(0, 6), out Color color))
                return fallback;
            color.a = 1f;
            return color;
        }
    }
}
