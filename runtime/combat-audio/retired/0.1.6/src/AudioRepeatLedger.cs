using System;
using System.Collections.Generic;

namespace ByzantineCombatAudio
{
    internal sealed class AudioRepeatLedger
    {
        private int previousClip, run;
        private bool any;
        private readonly Dictionary<int, double> last = new Dictionary<int, double>();
        private readonly List<(int Clip, double End)> active = new List<(int, double)>();
        internal (int Run, double? Gap, int Overlapping, int SameClipOverlapping) Observe(int clip, double ms, double durationMs)
        {
            run = any && previousClip == clip ? run + 1 : 1; previousClip = clip; any = true;
            double? gap = last.TryGetValue(clip, out double prior) ? ms - prior : (double?)null;
            last[clip] = ms;
            int same = 0;
            for (int i = active.Count - 1; i >= 0; i--)
                if (active[i].End <= ms) active.RemoveAt(i); else if (active[i].Clip == clip) same++;
            int overlap = active.Count;
            // Nominal temporal overlaps, not proof that a native channel remained playing.
            if (active.Count < 2048) active.Add((clip, ms + Math.Max(0, durationMs)));
            return (run, gap, overlap, same);
        }
    }
}
