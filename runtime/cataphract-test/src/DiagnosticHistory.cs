using System;
using System.Collections.Generic;

namespace ByzantineCataphractTest
{
    // One history belongs to each Runtime for its process lifetime, on the same
    // Unity caller thread as the former messages set. It is not thread-safe and
    // is never cleared on map/load/failure. Keys own no game or renderer objects.
    // Action callers supply the existing finite seventeen-action catalog.
    internal sealed class DiagnosticHistory
    {
        private enum Kind : byte { Wait, Counters, Sight, Action, Full }
        private readonly struct Key : IEquatable<Key>
        {
            private readonly Kind kind;
            private readonly int global;
            private readonly string action;
            internal Key(Kind kind, int global = 0, string action = null)
            { this.kind = kind; this.global = global; this.action = action; }
            public bool Equals(Key other) => kind == other.kind && global == other.global &&
                string.Equals(action, other.action, StringComparison.Ordinal);
            public override bool Equals(object value) => value is Key other && Equals(other);
            public override int GetHashCode()
            {
                unchecked
                {
                    int hash = ((int)kind * 397) ^ global;
                    return action == null ? hash : (hash * 397) ^ StringComparer.Ordinal.GetHashCode(action);
                }
            }
        }

        private readonly HashSet<Key> keys = new HashSet<Key>();
        private readonly int saturation;
        internal DiagnosticHistory(bool fullVariants) { saturation = fullVariants ? 256 : 128; }
        internal int Count => keys.Count;
        internal bool Wait() => keys.Add(new Key(Kind.Wait));
        internal bool Counters() => keys.Add(new Key(Kind.Counters));
        internal bool Action(string action) => keys.Add(new Key(Kind.Action, action: action ?? string.Empty));

        // Preserve the caller's exclusive POST-add count check. In the full
        // variant, Sight must keep contributing until the combined 256 boundary:
        // stopping it at 128 would change later Full sample admission.
        // Beyond saturation both ID diagnostics are already silent. Declining
        // further IDs bounds storage without affecting wait/counters/actions.
        internal bool Sight(int global) => keys.Count < saturation && keys.Add(new Key(Kind.Sight, global));
        internal bool Full(int global) => keys.Count < saturation && keys.Add(new Key(Kind.Full, global));
    }
}
