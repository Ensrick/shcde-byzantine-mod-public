using System;

namespace ByzantineIconBearer
{
    // Game speed tiers run from fast (0) to slow (6). Shared type tables are never written.
    internal static class IconBearerRule
    {
        internal const int Carrier = 79, Gm = 209, NativeCarrierSpeed = 1;
        internal const int CutFrames = 64, ThrustFrames = 64;
        // R19 cut: complete 1.531250-second action at80% original speed.
        // Quantize to61 native40-Hz beats (1.525s); all64 bank phases are active.
        // Original thrust keeps its accepted1.35x clock and excludes only its cloth tail.
        // Cut has15 nonzero native sequence entries; thrust has14.
        internal const int CutPlaybackUpdates = 61, ThrustPlaybackUpdates = 73;
        internal const int CutPhases = 64, ThrustPhases = 56;
        internal const int CutUpdates = 61, ThrustUpdates = 64;
        internal static int DefaultSpeed(int liveCarrier, int liveCrossbow) =>
            Math.Max(0, Math.Min(6, liveCarrier + liveCrossbow - NativeCarrierSpeed));
        internal static bool Runs(int speed, int liveCrossbow) => speed < liveCrossbow;
        internal static bool Moves(int state) => state == 101 || state == 105 || state == 122 || state == 124 || state == 125;
        internal static bool Fighting(int state) => state == 106 || state == 107;
        internal static int Delay(int state, int variant, uint counter)
        {
            bool cut = state == 107 || variant == 0;
            int count = cut ? 15 : 14, updates = cut ? CutUpdates : ThrustUpdates;
            int phase = (int)Math.Min(counter, (uint)(count - 1));
            // Countdown zero also consumes a beat. Distribute fractional intervals
            // across the whole sequence instead of speeding each attack differently.
            return (phase + 1) * updates / count - phase * updates / count - 1;
        }
        internal static int CombatPhase(long elapsed, int state, int variant)
        {
            bool cut = state == 107 || variant == 0;
            // Include the final recovery sample on the last live beat, then the
            // native cycle immediately starts the next complete action at phase0.
            if (cut) return (int)Math.Min(CutPhases - 1,
                Math.Max(0, elapsed) * (CutPhases - 1) / (CutUpdates - 1));
            return (int)Math.Min(ThrustPhases - 1,
                Math.Max(0, elapsed) * 64 / ThrustPlaybackUpdates);
        }
        internal static int TravelSlot(int nativeSlot, int speed, int crossbow, int facing)
        {
            int phase = nativeSlot >= 1472 && nativeSlot <= 1599 ? (nativeSlot - 1472) / 8 :
                nativeSlot >= 0 && nativeSlot < 128 ? nativeSlot / 8 : -1;
            return phase < 0 ? -1 : (Runs(speed, crossbow) ? 1472 : 0) + phase * 8 + (facing & 7);
        }
        internal static bool Routes(bool ready, bool multiplayer, bool tagged, int liveGlobal,
            int taggedGlobal, int carrier, bool alive) => ready && !multiplayer && tagged && alive &&
            liveGlobal > 0 && liveGlobal == taggedGlobal && carrier == Carrier;
    }
}
