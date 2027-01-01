using System;
using System.Security.Cryptography;

namespace Gabagool.Casino
{
    /// <summary>
    /// Server-only RNG. Each spin gets a fresh <see cref="Random"/> whose seed comes from
    /// a cryptographic generator, matching the requested "System.Random seeded securely" rule.
    /// </summary>
    public static class SlotMachineSecureRng
    {
        public static Random Create()
        {
            byte[] seedBytes = new byte[4];
            using (RandomNumberGenerator generator = RandomNumberGenerator.Create())
                generator.GetBytes(seedBytes);

            int seed = BitConverter.ToInt32(seedBytes, 0);
            return new Random(seed);
        }
    }
}
