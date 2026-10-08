using System;

namespace ByzantineUnits
{
    /// <summary>
    /// Private art slots for exact-tagged Fire Siphoners, not new native GM entries.
    /// Mirrors unit_fire_siphoner_game.py. No flames, damage or AI state writes.
    /// </summary>
    public static class FireSiphonerAnimation
    {
        public const int Gm = 196, MaxSlot = 3367;
        public const int ReadyFirst = 1256, ReadyPhases = 32;
        public const int RestFirst = 1512, RestPhases = 40;
        public const int InspectionFirst = 1832, InspectionPhases = 48;
        public const int RunFirst = 2216, RunPhases = 16;
        public const int VerticalFirst = 2344, VerticalPhases = 32;
        public const int CheerFirst = 2600, CheerPhases = 32;
        public const int AimLowFirst = 2856, AimHighFirst = 3112;
        public const int AimPhases = 32, UpdatesPerSecond = 40;

        public struct State
        {
            internal int Global, Owner, LastCombatPhase, CombatCycle, LastNativeSlot, LastChosenSlot;
            internal long Started, LastTick;
            internal bool Initialized;
        }

        public static bool IsWalk(int state) => state == 2 || state == 101 || state == 123 ||
            state == 105 || state == 122;

        public static bool CanCheer(int nativeSlot, int state) =>
            nativeSlot >= 640 && nativeSlot <= 679 && (state == 8 || state == 11);

        /// <summary>
        /// tick counts completed simulation updates; repeated paints never step time.
        /// speed is the configured base speed, excluding the native evacuation bonus.
        /// aimBand is -1/0/+1, from a live target's height. Missing banks keep native art.
        /// </summary>
        public static int ArtSlot(ref State state, long tick, int global, int owner,
            int nativeSlot, int facing, int speed, int aimBand, int cheerUpdate, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (global <= 0 || facing < 0 || facing > 7 || nativeSlot < 0 || nativeSlot > 1255)
                return nativeSlot;
            if (!state.Initialized || state.Global != global || tick < state.LastTick)
                state = new State { Initialized = true, Global = global, Owner = owner,
                    Started = tick, LastCombatPhase = -1, LastNativeSlot = nativeSlot, LastChosenSlot = nativeSlot };
            if (state.Owner != owner)
            {
                // The throw carrier's 4 -> 5 -> 6 is one action. A move state may
                // change into another move state without restarting its run clock.
                if (!(IsWalk(state.Owner) && IsWalk(owner))) state.Started = tick;
                if (owner != 106 && owner != 107)
                { state.LastCombatPhase = -1; state.CombatCycle = 0; }
                state.Owner = owner;
            }
            state.LastTick = tick;
            int chosen = nativeSlot;
            long elapsed = Math.Max(0, tick - state.Started);
            if ((owner == 108 || owner == 109) && nativeSlot == state.LastNativeSlot)
                chosen = state.LastChosenSlot; // native freeze/fade does not request a new pose
            else if (cheerUpdate >= 0 && cheerUpdate < EditorCheerSequence.TotalUpdates && CanCheer(nativeSlot, owner))
                chosen = CheerFirst + 8 * GesturePhase(cheerUpdate, 112, CheerPhases) + facing;
            else if ((owner == 8 || owner == 11) && nativeSlot >= 640 && nativeSlot <= 679)
            {
                if (owner == 8)
                    chosen = ReadyFirst + 8 * LoopPhase(elapsed, 160, ReadyPhases) + facing;
                else
                {
                    // Three relaxed passes, then one full inspection, all at the
                    // approved duration. Stable global IDs stagger the quiet fidget.
                    long offset = ((long)global % 3) * 200;
                    long cycle = (elapsed + offset) % 840;
                    chosen = cycle < 600
                        ? RestFirst + 8 * LoopPhase(cycle, 200, RestPhases) + facing
                        : InspectionFirst + 8 * GesturePhase(cycle-600, 240, InspectionPhases) + facing;
                }
            }
            else if (IsWalk(owner) && nativeSlot <= 127 && speed > 2)
                chosen = RunFirst + 8 * LoopPhase(elapsed, 32, RunPhases) + facing;
            else if ((owner == 106 || owner == 107) && nativeSlot >= 128 && nativeSlot <= 383)
            {
                int phase = (nativeSlot - 128) / 8;
                if (state.LastCombatPhase >= 16 && phase < state.LastCombatPhase)
                    state.CombatCycle++;
                state.LastCombatPhase = phase;
                // The same native phase drives each whole action, never each paint.
                // This keeps cancel behavior native and gives both approved bashes.
                if ((state.CombatCycle & 1) != 0)
                    chosen = VerticalFirst + 8 * phase + facing;
            }
            else if ((owner == 4 || owner == 5 || owner == 6) && nativeSlot >= 384 && nativeSlot <= 639)
            {
                int phase = (nativeSlot - 384) / 8;
                if (aimBand < 0) chosen = AimLowFirst + 8 * phase + facing;
                if (aimBand > 0) chosen = AimHighFirst + 8 * phase + facing;
            }
            // Deaths and every unhandled state use the fully replaced native bank.
            state.LastNativeSlot = nativeSlot;
            state.LastChosenSlot = hasFrame(chosen) ? chosen : nativeSlot;
            return state.LastChosenSlot;
        }

        private static int LoopPhase(long elapsed, int duration, int count) =>
            (int)((elapsed % duration) * count / duration);
        private static int GesturePhase(long elapsed, int duration, int count) =>
            (int)Math.Min(count-1, Math.Max(0, elapsed) * (count-1) / Math.Max(1, duration-1));
    }
}
