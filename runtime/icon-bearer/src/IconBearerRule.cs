using System;

namespace ByzantineIconBearer
{
    // Game speed tiers run from fast (0) to slow (6). Shared type tables are never written.
    internal static class IconBearerRule
    {
        internal const int Carrier = 79, Gm = 209, NativeCarrierSpeed = 1;
        internal const int CutFrames = 64, ThrustFrames = 64;
        // 1.35x playback, rounded to the native 40-Hz simulation clock.
        // Cut has 15 nonzero native sequence entries; thrust has 14.
        internal const int CutPlaybackUpdates = 144, ThrustPlaybackUpdates = 73;
        // Loaded banks include a settled-pose cloth tail. Continuous combat uses all
        // windup/contact/recovery phases, then chains immediately instead of waiting in that tail.
        internal const int CutPhases = 48, ThrustPhases = 56;
        internal const int CutUpdates = 108, ThrustUpdates = 64;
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
        internal static int CombatPhase(long elapsed, int state, int variant) =>
            (int)Math.Min(state == 107 || variant == 0 ? CutPhases - 1 : ThrustPhases - 1,
                Math.Max(0, elapsed) * 64 / (state == 107 || variant == 0 ? CutPlaybackUpdates : ThrustPlaybackUpdates));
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
