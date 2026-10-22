using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// Unity-thread-only first route observations. The 64th distinct key is accepted;
    /// later calls are silent for this process-lifetime state. Numeric key identity
    /// needs no formatted string on duplicate or capped observations.
    /// </summary>
    internal sealed class VanguardRouteLogState
    {
        internal const int Limit = 64;
        private readonly HashSet<Key> observations = new HashSet<Key>();
        internal int Count => observations.Count;

        internal bool TryObserve(int global, int nativeSlot, int artSlot, int owner,
            bool baseBankReuse, bool alternate, int desiredDelay, int crossbowDelay,
            bool intentRead, bool assigned, out string action, out string gait)
        {
            action = gait = null;
            if (observations.Count >= Limit) return false;
            ActionKind actionKind = ClassifyAction(nativeSlot);
            GaitKind gaitKind = ClassifyGait(artSlot);
            if (!observations.Add(new Key(global, NativeKit(nativeSlot), actionKind, owner, gaitKind,
                baseBankReuse, alternate, desiredDelay, crossbowDelay, intentRead, assigned)))
                return false;
            action = ActionName(actionKind);
            gait = GaitName(gaitKind);
            return true;
        }

        // Native bank coordinate only, not shield shape or an acceptance claim.
        internal static int NativeKit(int nativeSlot) =>
            nativeSlot >= 0 && nativeSlot <= 511 ? (nativeSlot / 128) & 1 : -1;

        private enum ActionKind { Movement, Melee, Dig, Climb, Idle, Throw, DeathOrOther }
        private enum GaitKind { Walk, Run, Other }

        // Negative native slots intentionally retain the legacy '< 512' category.
        private static ActionKind ClassifyAction(int nativeSlot) =>
            nativeSlot < 512 ? ActionKind.Movement : nativeSlot < 768 ? ActionKind.Melee :
            nativeSlot < 888 ? ActionKind.Dig : nativeSlot < 984 ? ActionKind.Climb :
            nativeSlot < 1496 ? ActionKind.Idle : nativeSlot < 1752 ? ActionKind.Throw : ActionKind.DeathOrOther;

        private static GaitKind ClassifyGait(int artSlot) =>
            artSlot >= 0 && artSlot < 512 ? (artSlot < 256 ? GaitKind.Walk : GaitKind.Run) : GaitKind.Other;

        private static string ActionName(ActionKind value)
        {
            switch (value)
            {
                case ActionKind.Movement: return "movement";
                case ActionKind.Melee: return "melee";
                case ActionKind.Dig: return "dig";
                case ActionKind.Climb: return "climb";
                case ActionKind.Idle: return "idle";
                case ActionKind.Throw: return "throw";
                default: return "death_or_other";
            }
        }

        private static string GaitName(GaitKind value) =>
            value == GaitKind.Walk ? "walk" : value == GaitKind.Run ? "run" : "other";

        private readonly struct Key : IEquatable<Key>
        {
            private readonly ActionKind action;
            private readonly int global, nativeKit, owner, desiredDelay, crossbowDelay;
            private readonly GaitKind gait;
            private readonly bool baseBankReuse, alternate, intentRead, assigned;

            internal Key(int global, int nativeKit, ActionKind action, int owner, GaitKind gait,
                bool baseBankReuse, bool alternate, int desiredDelay, int crossbowDelay, bool intentRead, bool assigned)
            {
                this.global = global; this.nativeKit = nativeKit;
                this.action = action; this.owner = owner; this.gait = gait;
                this.baseBankReuse = baseBankReuse; this.alternate = alternate;
                this.desiredDelay = desiredDelay; this.crossbowDelay = crossbowDelay;
                this.intentRead = intentRead; this.assigned = assigned;
            }

            public bool Equals(Key other) => global == other.global && nativeKit == other.nativeKit &&
                action == other.action && owner == other.owner && gait == other.gait &&
                baseBankReuse == other.baseBankReuse && alternate == other.alternate &&
                desiredDelay == other.desiredDelay && crossbowDelay == other.crossbowDelay &&
                intentRead == other.intentRead && assigned == other.assigned;
            public override bool Equals(object obj) => obj is Key other && Equals(other);

            public override int GetHashCode()
            {
                unchecked
                {
                    int hash = (((int)action * 397) ^ owner) ^ nativeKit;
                    hash = (hash * 397) ^ global;
                    hash = (hash * 397) ^ desiredDelay;
                    hash = (hash * 397) ^ crossbowDelay;
                    hash = (hash * 397) ^ (intentRead ? 1 : 0);
                    hash = (hash * 397) ^ (assigned ? 1 : 0);
                    hash = (hash * 397) ^ (int)gait;
                    hash = (hash * 397) ^ (baseBankReuse ? 1 : 0);
                    return (hash * 397) ^ (alternate ? 1 : 0);
                }
            }
        }
    }
}
