namespace ByzantineUnits
{
    internal static class VarangianAppearance
    {
        private static readonly string[] Patterns = { "petals", "chi_rho", "crescent", "four_discs", "diamond" };
        internal static int BankCount => Patterns.Length * 2;
        internal static string Pattern(int bank) => Patterns[bank % Patterns.Length];
        internal static string Finish(int bank) => bank < Patterns.Length ? "steel" : "gilded";

        // The exact global ID is already serialized with the loadout. Derive the
        // appearance from it so loading a save or repainting cannot deal it again.
        internal static int BankFor(int global)
        {
            if (global <= 0) return 0;
            unchecked
            {
                uint mixed = (uint)global + 0x9E3779B9u;
                mixed = (mixed ^ (mixed >> 16)) * 0x85EBCA6Bu;
                mixed = (mixed ^ (mixed >> 13)) * 0xC2B2AE35u;
                mixed ^= mixed >> 16;
                uint choice = mixed % (uint)(Patterns.Length * 7);
                int pattern = (int)(choice % (uint)Patterns.Length);
                return choice / (uint)Patterns.Length == 0 ? pattern + Patterns.Length : pattern;
            }
        }
    }
}
