using System;

namespace ByzantineArmorerUI
{
    // Optional cross-plugin contract. All reads/debits use the same saved Armory
    // ledger as production and trading. No native resource ID aliases Medium.
    public static class MediumRecruitmentApi
    {
        private static Func<int, int> stock;
        private static Func<int, string, uint, bool> consume;
        public const int CapabilityVersion = 1;
        internal static void Bind(Func<int, int> available, Func<int, string, uint, bool> debit)
        { stock = available ?? throw new ArgumentNullException(nameof(available)); consume = debit ?? throw new ArgumentNullException(nameof(debit)); }
        internal static void Unbind() { stock = null; consume = null; }
        public static int Stock(int owner) => stock == null ? -1 : stock(owner);
        public static bool ConsumeReserved(int owner, string key, uint unitGlobalId) =>
            consume != null && consume(owner, key, unitGlobalId);
    }
}
