using System;

namespace ByzantineIconBearer
{
    // Read the owner's existing developer audition clock; never write its state
    // or any native AI/victory/healing field. Our complete cloth recovery extends
    // beyond the stock 3.5-second audition, at the exact approved 30-fps speed.
    internal sealed class VictorySequence
    {
        internal const int Frames = 136, Fps = 30;
        internal const float OwnerDuration = 3.5f;
        private float started = float.NaN;
        private bool playing;
        internal bool Update(bool sourceActive, float sourceStarted, float now)
        {
            if (float.IsNaN(now) || float.IsInfinity(now) || float.IsNaN(sourceStarted) ||
                float.IsInfinity(sourceStarted) || sourceStarted > now)
            { playing = false; return false; }
            if (sourceActive && sourceStarted != started)
            { started = sourceStarted; playing = true; }
            float elapsed = now - started;
            // Explicit Stop while the native audition is still running cancels
            // ours too. Its normal timeout does not truncate approved cloth settle.
            if (!sourceActive && elapsed < OwnerDuration - 0.0001f) playing = false;
            if (elapsed < 0 || elapsed >= Frames / (float)Fps) playing = false;
            return playing;
        }
        internal bool TrySlot(int state, int facing, float now, out int slot)
        {
            slot = -1;
            if (!playing || facing < 0 || facing > 7 ||
                !(state == 0 || state == 1 || state == 2 || state == 3)) return false;
            int phase = (int)Math.Floor((now - started) * Fps + 0.00001f);
            if (phase < 0 || phase >= Frames) return false;
            slot = phase * 8 + facing; return true;
        }
    }
}
