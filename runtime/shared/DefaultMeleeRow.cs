using System;

namespace ByzantineStats
{
    /// <summary>
    /// Chooses an exact unit's replacement for a native/default melee matrix hit.
    /// This pure selector never changes positive explicit damage, including damage
    /// another subscriber has already written into the Pre event.
    /// </summary>
    internal static class DefaultMeleeRow
    {
        internal static bool TrySelect(int preDamage, int nativeRow, int? sourceRow,
            int numerator, int denominator, out int selected)
        {
            selected = 0;
            if (preDamage != 0 || nativeRow <= 0) return false;

            int reference = sourceRow ?? nativeRow;
            // Zero would make the native game fall back to its carrier row.
            if (reference <= 0 || numerator <= 0 || denominator <= 0) return false;
            selected = (int)Math.Max(1, Math.Min(int.MaxValue,
                ((long)reference * numerator + denominator / 2) / denominator));

            return selected != nativeRow;
        }
    }
}
