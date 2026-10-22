using System;
using System.Collections.Generic;
using BepInEx.Logging;

namespace ByzantineUnits
{
    /// <summary>Presentation only: the active Roster configured movement intent is a delay;
    /// smaller values move faster. Never change speed, AI, ammo or stock art.</summary>
    public static class VanguardGait
    {
        public static bool IsMovement(int owner) => owner == 2 || owner == 101 ||
            owner == 105 || owner == 122 || owner == 123 || owner == 124 || owner == 125;

        public static int Select(int nativeSlot, int mappedSlot, int owner, int facing,
            int desiredDelay, int crossbowDelay, bool exactIntent, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (!exactIntent || !IsMovement(owner) || nativeSlot < 0 || nativeSlot > 511 ||
                facing < 0 || facing > 7 || desiredDelay < 0 || desiredDelay > 6 ||
                crossbowDelay < 0 || crossbowDelay > 6) return mappedSlot;
            int kit = (nativeSlot / 128) & 1;
            int phase = (nativeSlot % 128) / 8;
            bool fasterThanStandard = desiredDelay < crossbowDelay;
            int chosen = (fasterThanStandard ? 256 : 0) + kit * 128 + phase * 8 + facing;
            return hasFrame(chosen) ? chosen : mappedSlot;
        }

        private static readonly VanguardRouteLogState observations = new VanguardRouteLogState();
        private const int ObservationLimit = VanguardRouteLogState.Limit;
        /// <summary>At most64 first global/kit/action/intent/assignment observations per process.
        /// Phase and facing coalesce; after the shared cap, later contexts are silent.
        /// No disk writes, input or native mutation. This sees assignment at our
        /// hook, not the camera or a later competing hook.</summary>
        public static void Observe(ManualLogSource log, int global, int nativeSlot, int artSlot,
            int owner, int facing, bool alternate, int delay, int standardDelay,
            bool intentRead, bool baseBankReuse, bool assigned)
        {
            if (log == null || observations.Count >= ObservationLimit) return;
            if (!observations.TryObserve(global, nativeSlot, artSlot, owner, baseBankReuse, alternate,
                delay, standardDelay, intentRead, assigned, out string action, out string gait)) return;
            log.LogInfo("VANGUARD_ROUTE {\"global\":" + global +
                ",\"nativeKit\":" + VanguardRouteLogState.NativeKit(nativeSlot) + ",\"native\":" + nativeSlot +
                ",\"art\":" + artSlot + ",\"owner\":" + owner + ",\"facing\":" + facing +
                ",\"alternate\":" + alternate.ToString().ToLowerInvariant() +
                ",\"desiredDelay\":" + delay + ",\"crossbowDelay\":" + standardDelay +
                ",\"intentRead\":" + intentRead.ToString().ToLowerInvariant() +
                ",\"baseBankReuse\":" + baseBankReuse.ToString().ToLowerInvariant() +
                ",\"assignedAtHook\":" + assigned.ToString().ToLowerInvariant() +
                ",\"action\":\"" + action + "\",\"gait\":\"" + gait + "\"}");
        }
    }
}
