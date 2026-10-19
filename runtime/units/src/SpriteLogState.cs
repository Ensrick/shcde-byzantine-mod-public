using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// Unity-thread-only, process-lifetime first-observation keys for sprite diagnostics.
    /// These streams have no detail cap or reset. Messages and render decisions stay with
    /// the caller; repeated numeric keys do not need a formatted string.
    /// </summary>
    internal sealed class SpriteLogState
    {
        private readonly bool[,] applied;
        private readonly bool[] conflicts;
        private readonly HashSet<int>[] remaps, clips;

        internal SpriteLogState(int variantCount, int fileCount)
        {
            if (variantCount <= 0) throw new ArgumentOutOfRangeException(nameof(variantCount));
            if (fileCount <= 0) throw new ArgumentOutOfRangeException(nameof(fileCount));
            applied = new bool[variantCount, 2];
            conflicts = new bool[fileCount];
            remaps = new HashSet<int>[variantCount];
            clips = new HashSet<int>[variantCount];
        }

        internal bool FirstApplied(int variantIndex, bool ghost)
        {
            CheckVariant(variantIndex);
            int mode = ghost ? 1 : 0;
            if (applied[variantIndex, mode]) return false;
            applied[variantIndex, mode] = true;
            return true;
        }

        internal bool FirstConflict(int file)
        {
            if ((uint)file >= (uint)conflicts.Length)
                throw new ArgumentOutOfRangeException(nameof(file));
            if (conflicts[file]) return false;
            conflicts[file] = true;
            return true;
        }

        internal bool FirstRemap(int variantIndex, int difference) => First(remaps, variantIndex, difference);

        // Keep the full integer key domain: legacy deduplication accepted a key before
        // the caller's clip/message lookup. Do not add a new clipping or refusal policy.
        internal bool FirstClip(int variantIndex, int clipIndex) => First(clips, variantIndex, clipIndex);

        private bool First(HashSet<int>[] streams, int variantIndex, int value)
        {
            CheckVariant(variantIndex);
            HashSet<int> stream = streams[variantIndex];
            if (stream == null) streams[variantIndex] = stream = new HashSet<int>();
            return stream.Add(value);
        }

        private void CheckVariant(int variantIndex)
        {
            if ((uint)variantIndex >= (uint)remaps.Length)
                throw new ArgumentOutOfRangeException(nameof(variantIndex));
        }
    }
}
