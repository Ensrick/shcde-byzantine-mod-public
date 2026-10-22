using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// Unity-thread-only first route observations. The 64th distinct key is accepted;
    /// later calls are silent for this process-lifetime state. Numeric key identity
    /// needs no formatted string on duplicate or capped observations.
    /// </summary>
    internal sealed class VanguardRouteLogBaseline
    {
        internal const int Limit = 64;
        private readonly HashSet<Key> observations = new HashSet<Key>();
        internal int Count => observations.Count;

        internal bool TryObserve(int nativeSlot, int artSlot, int owner,
            bool baseBankReuse, bool alternate, out string action, out string gait)
        {
            action = gait = null;
            if (observations.Count >= Limit) return false;
            ActionKind actionKind = ClassifyAction(nativeSlot);
            GaitKind gaitKind = ClassifyGait(artSlot);
            if (!observations.Add(new Key(actionKind, owner, gaitKind, baseBankReuse, alternate)))
                return false;
            action = ActionName(actionKind);
            gait = GaitName(gaitKind);
            return true;
        }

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
            private readonly int owner;
            private readonly GaitKind gait;
            private readonly bool baseBankReuse, alternate;

            internal Key(ActionKind action, int owner, GaitKind gait, bool baseBankReuse, bool alternate)
            {
                this.action = action; this.owner = owner; this.gait = gait;
                this.baseBankReuse = baseBankReuse; this.alternate = alternate;
            }

            public bool Equals(Key other) => action == other.action && owner == other.owner &&
                gait == other.gait && baseBankReuse == other.baseBankReuse && alternate == other.alternate;
            public override bool Equals(object obj) => obj is Key other && Equals(other);

            public override int GetHashCode()
            {
                unchecked
                {
                    int hash = ((int)action * 397) ^ owner;
                    hash = (hash * 397) ^ (int)gait;
                    hash = (hash * 397) ^ (baseBankReuse ? 1 : 0);
                    return (hash * 397) ^ (alternate ? 1 : 0);
                }
            }
        }
    }
}
