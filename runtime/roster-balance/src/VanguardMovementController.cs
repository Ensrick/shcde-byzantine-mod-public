using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;

namespace ByzantineStats
{
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    internal delegate long VanguardNativeUpdate();

    // One explicit SDK boundary. Controlled checks use the real SDK record type;
    // they supply records and a continuation, not a replacement movement engine.
    internal abstract unsafe class VanguardMovementAccess
    {
        internal abstract int CurrentSlot();
        internal abstract bool Multiplayer();
        internal abstract int CrossbowmanDelay();
        internal abstract bool TryGetUnit(int slot, out GameUnit* unit);
    }

    internal sealed unsafe class VanguardMovementController : IDisposable
    {
        internal const int WalkOffset = 0x408;
        private const int MaxSampledUnits = 4, SamplesPerUnit = 30;
        private readonly object gate;
        private readonly VanguardMovementAccess access;
        private readonly Func<int, string> resolveExact;
        private readonly Func<bool> canMutate;
        private readonly Action<string> note;
        private readonly Dictionary<uint, int> samples = new Dictionary<uint, int>();
        private bool stopped, warned;
        private int activeUpdates;
        internal long WalkApplications { get; private set; }
        internal long RestorationSkips { get; private set; }

        internal VanguardMovementController(object gate, VanguardMovementAccess access,
            Func<int, string> resolveExact, Func<bool> canMutate, Action<string> note)
        {
            this.gate = gate ?? throw new ArgumentNullException(nameof(gate));
            this.access = access ?? throw new ArgumentNullException(nameof(access));
            this.resolveExact = resolveExact ?? throw new ArgumentNullException(nameof(resolveExact));
            this.canMutate = canMutate ?? throw new ArgumentNullException(nameof(canMutate));
            this.note = note ?? throw new ArgumentNullException(nameof(note));
        }

        // This is the production wrapper. Native installation supplies its typed
        // Original delegate; checks supply exactly one controlled continuation.
        internal long Update(VanguardNativeUpdate original)
        {
            if (original == null) throw new ArgumentNullException(nameof(original));
            Interlocked.Increment(ref activeUpdates);
            Frame frame = default;
            try
            {
                if (Monitor.IsEntered(gate))
                {
                    try { Prepare(ref frame); }
                    catch (Exception ex) { Warn("prepare", ex); }
                }
                try { return original(); }
                finally
                {
                    if (frame.Changed)
                    {
                        try { Restore(ref frame); }
                        catch (Exception ex) { RestorationSkips++; Warn("restore", ex); }
                    }
                }
            }
            finally { Interlocked.Decrement(ref activeUpdates); }
        }

        private void Prepare(ref Frame frame)
        {
            if (stopped || !canMutate() || access.Multiplayer()) return;
            int slot = access.CurrentSlot();
            if (slot <= 0 || !access.TryGetUnit(slot, out GameUnit* before) || !AliveVanguardCarrier(before)) return;
            uint global = before->r_GlobalId;
            ushort owner = before->r_ControllableForPlayerId;
            if (owner < 1 || owner > 8 || resolveExact(slot) != "byzantine:vanguard") return;
            int reference = access.CrossbowmanDelay();
            if (stopped || !canMutate() || access.Multiplayer() || reference < 0 || reference > 6 ||
                !access.TryGetUnit(slot, out GameUnit* unit) || unit != before ||
                !SameIdentity(unit, global, owner)) return;
            int state = unit->r_AIState;
            if ((state != 2 && state != 101 && state != 123) ||
                (unit->r_PathPlanStateBitFlags != 2 && unit->r_PathPlanStateBitFlags != 4) ||
                unit->r_CurrentPathPlanIndex >= unit->r_PathPlanLength ||
                unit->r_CurrentSpeed > 6 || unit->r_CurrentSpeed < reference || unit->r_SpeedBonus > 1) return;

            // Complete all fallible identity/default queries before the write.
            frame.Slot = slot; frame.Pointer = (IntPtr)unit; frame.Global = global; frame.Owner = owner;
            frame.OriginalWalk = *((byte*)unit + WalkOffset);
            frame.State = state; frame.Delay = unit->r_CurrentSpeed; frame.ActiveDelay = unit->r_CurrentSpeed2;
            frame.PathFlags = unit->r_PathPlanStateBitFlags;
            frame.BonusBefore = unit->r_SpeedBonus; frame.Reference = reference;
            *((byte*)unit + WalkOffset) = 1;
            frame.Changed = true;
            WalkApplications++;
        }

        private static bool AliveVanguardCarrier(GameUnit* unit) => unit != null &&
            unit->r_GlobalId != 0 && unit->r_AliveState == AliveState.IsAlive &&
            unit->r_UnitChimp == eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER;

        private static bool SameIdentity(GameUnit* unit, uint global, ushort owner) =>
            AliveVanguardCarrier(unit) && unit->r_GlobalId == global &&
            unit->r_ControllableForPlayerId == owner;

        private void Restore(ref Frame frame)
        {
            bool same = access.TryGetUnit(frame.Slot, out GameUnit* unit) &&
                (IntPtr)unit == frame.Pointer && SameIdentity(unit, frame.Global, frame.Owner);
            int bonusAfter = same ? unit->r_SpeedBonus : -1;
            bool restored = same && *((byte*)unit + WalkOffset) == 1;
            if (restored) *((byte*)unit + WalkOffset) = frame.OriginalWalk;
            else RestorationSkips++;
            int walkAfter = same ? *((byte*)unit + WalkOffset) : -1;
            // A dead/replaced record, changed owner, or independently changed
            // byte is deliberately not written. Never redirect via current context.
            if (WantSample(frame.Global))
                SafeNote("kind=readback writer=VanguardMovementRuntime phase=after-native" +
                    " key=byzantine:vanguard slot=" + frame.Slot + " global=" + frame.Global +
                    " owner=" + frame.Owner + " state=" + frame.State + " path_flags=" + frame.PathFlags + " d348=" + frame.Delay +
                    " d346=" + frame.ActiveDelay + " reference=" + frame.Reference +
                    " bonus_before=" + frame.BonusBefore + " bonus_after=" + bonusAfter +
                    " walk_before=" + frame.OriginalWalk + " walk_during=1 walk_after=" + walkAfter +
                    " expected_after=" + frame.OriginalWalk + " restored=" + (restored ? 1 : 0) +
                    " identity_same=" + (same ? 1 : 0) + " applications=" + WalkApplications +
                    " restore_skips=" + RestorationSkips);
        }

        private bool WantSample(uint global)
        {
            if (!samples.TryGetValue(global, out int count))
            {
                if (samples.Count >= MaxSampledUnits) return false;
                count = 0;
            }
            if (count >= SamplesPerUnit) return false;
            samples[global] = count + 1;
            return true;
        }

        private void SafeNote(string message) { try { note(message); } catch { } }
        private void Warn(string phase, Exception error)
        {
            try
            {
                if (warned) return;
                warned = true;
                SafeNote("kind=fault writer=VanguardMovementRuntime phase=" + phase +
                    " native_forwarding=1 error=" + error.GetType().Name);
            }
            catch { } // Includes diagnostic construction; never unwind through native.
        }

        // Called under the same L before native owner teardown. Check before
        // changing readiness, so a same-thread callback cannot detach itself.
        public void Dispose()
        {
            if (!Monitor.IsEntered(gate)) throw new InvalidOperationException("Vanguard movement disposal requires engine lock.");
            if (Volatile.Read(ref activeUpdates) != 0)
                throw new InvalidOperationException("Vanguard movement update is in flight; disposal refused.");
            stopped = true;
        }

        internal static void RequireLayout()
        {
            if (sizeof(GameUnit) != 0x490 ||
                !Field(nameof(GameUnit.r_GlobalId), 0x94, typeof(uint)) ||
                !Field(nameof(GameUnit.r_AliveState), 0x88, typeof(AliveState)) ||
                !Field(nameof(GameUnit.r_UnitChimp), 0x8A, typeof(eChimps)) ||
                !Field(nameof(GameUnit.r_ControllableForPlayerId), 0x92, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_CurrentSpeed2), 0x346, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_CurrentSpeed), 0x348, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_SpeedBonus), 0x2BA, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_AIState), 0x2BC, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_PathPlanStateBitFlags), 0xF2, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_CurrentPathPlanIndex), 0xF6, typeof(ushort)) ||
                !Field(nameof(GameUnit.r_PathPlanLength), 0xF8, typeof(ushort)) ||
                !Field(nameof(GameUnit.N000000D4), WalkOffset, typeof(uint)))
                throw new InvalidOperationException("Vanguard movement native unit layout changed.");
        }

        private static bool Field(string name, int offset, Type type) =>
            typeof(GameUnit).GetField(name)?.FieldType == type &&
            Marshal.OffsetOf(typeof(GameUnit), name).ToInt32() == offset;

        private struct Frame
        {
            internal bool Changed;
            internal int Slot, State, PathFlags, Delay, ActiveDelay, BonusBefore, Reference;
            internal IntPtr Pointer;
            internal uint Global;
            internal ushort Owner;
            internal byte OriginalWalk;
        }
    }
}
