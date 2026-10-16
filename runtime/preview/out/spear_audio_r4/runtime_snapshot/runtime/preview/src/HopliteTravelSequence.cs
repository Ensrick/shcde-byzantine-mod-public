using System;

namespace ByzantinePreview
{
    internal readonly struct HopliteTravelSample
    {
        internal readonly uint Clock;
        internal readonly int X, Y, Facing;
        internal HopliteTravelSample(uint clock, int x, int y, int facing)
        { Clock = clock; X = x; Y = y; Facing = facing; }
    }

    /// <summary>Read-only gait: one pose phase per native world substep, never per wall-clock interval.</summary>
    internal sealed class HopliteTravelSequence
    {
        private bool started, running, wantRun;
        private HopliteTravelSample previous;
        private int phase, windowSteps;
        private uint windowTicks;
        internal void Reset() { started = running = wantRun = false; windowSteps = 0; windowTicks = 0; }

        internal bool TrySlot(int nativeSlot, bool eligible, HopliteTravelSample sample, out int slot, out bool run)
        {
            slot = -1; run = false;
            if (!eligible || nativeSlot < 0 || nativeSlot > 127 || sample.Facing < 0 || sample.Facing > 7)
            { Reset(); return false; }
            if (!started)
            {
                started = true; previous = sample; phase = nativeSlot / 8;
            }
            uint elapsed = unchecked(sample.Clock - previous.Clock);
            if (elapsed > 0)
            {
                int steps = Math.Max(Math.Abs(sample.X - previous.X), Math.Abs(sample.Y - previous.Y));
                // Map load, teleport, or long off-screen absence: rebase, never animate a jump.
                if (elapsed > 64 || steps > 2 * elapsed)
                { Reset(); return TrySlot(nativeSlot, true, sample, out slot, out run); }
                windowTicks += elapsed; windowSteps += steps;
                if (windowTicks >= 24)
                {
                    double pace = (double)windowSteps / windowTicks;
                    wantRun = running ? pace > 0.31 : pace >= 0.32;
                    windowTicks = 0; windowSteps = 0;
                }
                // Gait changes occur at a footfall, with no global-ID random phase jump.
                for (int i = 0; i < steps; i++)
                {
                    phase = (phase + 1) & 15;
                    if ((phase & 7) == 0) running = wantRun;
                }
                previous = sample;
            }
            slot = phase * 8 + sample.Facing; run = running;
            return true;
        }
    }
}
