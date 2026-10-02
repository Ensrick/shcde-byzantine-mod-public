using System;
using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Independent shuffled banks per exact attacker; every hit varies, every clip is visited.</summary>
    internal sealed class SpearHitShuffle
    {
        private readonly Random random;
        private readonly Dictionary<uint, Bank> banks = new Dictionary<uint, Bank>();
        internal SpearHitShuffle(int seed) { random = new Random(seed); }
        internal void Clear() => banks.Clear();
        internal int Next(uint global, int count)
        {
            if (count < 2 || count > 64) throw new ArgumentOutOfRangeException(nameof(count));
            if (!banks.TryGetValue(global, out Bank bank) || bank.Order.Length != count)
            {
                if (banks.Count >= 100000) banks.Clear();
                bank = new Bank(count); banks[global] = bank;
            }
            if (bank.Position == count)
            {
                for (int i = 0; i < count; i++) bank.Order[i] = i;
                for (int i = count - 1; i > 0; i--)
                { int j = random.Next(i + 1), tmp = bank.Order[i]; bank.Order[i] = bank.Order[j]; bank.Order[j] = tmp; }
                if (bank.Order[0] == bank.Last)
                { int j = 1 + random.Next(count - 1), tmp = bank.Order[0]; bank.Order[0] = bank.Order[j]; bank.Order[j] = tmp; }
                bank.Position = 0;
            }
            return bank.Last = bank.Order[bank.Position++];
        }
        private sealed class Bank
        {
            internal readonly int[] Order;
            internal int Position, Last = -1;
            internal Bank(int count) { Order = new int[count]; Position = count; }
        }
    }
}
