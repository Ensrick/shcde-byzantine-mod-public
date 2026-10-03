using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Per-attacker cosmetic cadence: play the first contact, then skip/play alternately.</summary>
    internal sealed class SpearImpactCadence
    {
        private readonly HashSet<uint> skipNext = new HashSet<uint>();
        internal bool ShouldPlay(uint global)
        {
            if (skipNext.Remove(global)) return false;
            if (skipNext.Count >= 100000) skipNext.Clear();
            skipNext.Add(global);
            return true;
        }
        internal void Clear() => skipNext.Clear();
    }
}
