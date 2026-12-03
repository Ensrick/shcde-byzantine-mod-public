using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;

namespace StrongholdStaticPreview
{
    // Pure consumer state, not an engine monitor or native transaction. The sole
    // production caller supplies completed lifecycle/session evidence. Native
    // recruitment/Ruins mutation remains held; building-only admission uses its own exact lease.
    internal sealed class ProtectedIdentityState
    {
        private sealed class Staged
        {
            internal IdentityDecodedRecord Record;
            internal byte[] Canonical;
            internal object Store;
            internal bool Completed;
        }
        private sealed class Pair
        {
            internal long Session;
            internal GarrisonIdentityStore Garrison;
            internal RuinsIdentityStore Ruins;
            internal BuildingPlacementLease PendingBuilding;
        }
        private sealed class Freeze
        {
            internal Pair Pair;
            internal bool Save, Editor;
            internal string Path;
            internal IReadOnlyDictionary<string, byte[]> Garrison, Ruins;
            internal int Entered;
        }
        private sealed class Lease
        {
            internal ProtectedIdentityState Owner;
            internal Freeze Freeze;
            internal int Bit;
            internal bool Released;
        }
        private readonly object gate = new object();
        private readonly Staged[] staged = new Staged[2];
        private long pendingSession, newestSession;
        private string pendingPath;
        private bool failed;
        private Pair active;
        private Freeze frozen;

        internal bool HasActiveIdentityView { get { lock (gate) return active != null && !failed; } }
        internal bool MutationsEnabled => false;
        internal long ActiveSession { get { lock (gate) return active?.Session ?? 0; } }
        internal bool CanPlaceBuilding(long session)
        {
            lock (gate) return !failed && active != null && session > 0 && active.Session == session &&
                frozen == null && active.PendingBuilding == null && !active.Garrison.HasPendingBuildingAdmissions;
        }
        private static int Index(IdentityRecordKind kind)
        { if (kind == IdentityRecordKind.Garrison) return 0; if (kind == IdentityRecordKind.Ruins) return 1; throw new ArgumentOutOfRangeException(nameof(kind)); }

        internal static IdentityDecodedRecord Empty(IdentityRecordKind kind)
        {
            byte[] raw = kind == IdentityRecordKind.Garrison ? new GarrisonIdentityStore().Save() :
                kind == IdentityRecordKind.Ruins ? new RuinsIdentityStore().Save() : throw new ArgumentOutOfRangeException(nameof(kind));
            return new IdentityDecodedRecord(raw, new byte[32]);
        }

        internal void Stage(IdentityRecordKind kind, long session, string path, IdentityDecodedRecord record)
        {
            int index = Index(kind);
            if (session <= 0 || record == null || record.PairHash == null || record.PairHash.Length != 32)
                throw new InvalidDataException("An associated, readable identity candidate is required.");
            object store;
            if (kind == IdentityRecordKind.Garrison)
            { var value = new GarrisonIdentityStore(); value.Load(record.Raw); store = value; }
            else
            { var value = new RuinsIdentityStore(); value.Load(record.Raw); store = value; }
            // All allocation/decoding happens privately, before this attempt is published.
            var candidate = new Staged { Store = store, Canonical = (byte[])record.Raw.Clone(),
                Record = new IdentityDecodedRecord((byte[])record.Raw.Clone(), (byte[])record.PairHash.Clone()) };
            lock (gate)
            {
                if (session < newestSession) throw new InvalidDataException("A retired archive cannot replace newer identity staging.");
                if (frozen != null) throw new InvalidOperationException("An archive cannot replace frozen save identities.");
                if (session != pendingSession || !string.Equals(path, pendingPath, StringComparison.Ordinal) || staged[index] != null)
                {
                    staged[0] = staged[1] = null; pendingSession = session; pendingPath = path;
                    failed = false;
                }
                newestSession = session; active = null; staged[index] = candidate;
            }
        }

        internal void Complete(IdentityRecordKind kind, long session, string path, IdentityDecodedRecord record)
        {
            int index = Index(kind);
            lock (gate)
            {
                Staged value = staged[index];
                if (failed || session != pendingSession || !string.Equals(path, pendingPath, StringComparison.Ordinal) ||
                    value == null || value.Completed || record == null ||
                    !IdentityChunkCodec.Same(value.Record.Raw, record.Raw) || !IdentityChunkCodec.Same(value.Record.PairHash, record.PairHash))
                    throw new InvalidDataException("The completed archive differs from its staged identity candidate.");
                value.Completed = true;
            }
        }

        // Called only for a successful matching MissionLifecycleKind.Start. A
        // positive archive session alone must never call this during Prepared.
        internal bool Activate(long completedSession)
        {
            lock (gate)
            {
                if (failed || completedSession <= 0 || completedSession != pendingSession ||
                    staged[0]?.Completed != true || staged[1]?.Completed != true) return false;
                byte[] first = staged[0].Record.PairHash, second = staged[1].Record.PairHash;
                bool legacy = IdentityChunkCodec.IsLegacyPairHash(first);
                if (!IdentityChunkCodec.Same(first, second) ||
                    (!legacy && !IdentityChunkCodec.Same(first, IdentityChunkCodec.ComputePairHash(staged[0].Canonical, staged[1].Canonical))))
                { failed = true; return false; }
                active = new Pair { Session = completedSession, Garrison = (GarrisonIdentityStore)staged[0].Store,
                    Ruins = (RuinsIdentityStore)staged[1].Store };
                staged[0] = staged[1] = null; return true;
            }
        }

        internal void Retire(long session)
        {
            lock (gate)
            {
                if (active?.Session == session) active = null;
                if (pendingSession == session) { staged[0] = staged[1] = null; pendingSession = 0; pendingPath = null; }
            }
        }
        internal void Fail()
        { lock (gate) { failed = true; active = null; staged[0] = staged[1] = null; } }
        // Mission IDs increase monotonically. A queued checkpoint may hide
        // its own or an older view, never one published for a replacement.
        internal void HideViewThroughSession(long session)
        { lock (gate) { if (active != null && active.Session <= session) active = null; } }
        internal bool IsBuilding(int id) { lock (gate) return !failed && active?.Garrison.IsBuilding(id) == true; }
        internal bool TryGetRuin(int id, out int variant)
        { lock (gate) { if (!failed && active != null) return active.Ruins.TryGet(id, out variant); variant = 0; return false; } }

        // Preparatory building-only lease. The coordinator supplies the concrete SDK
        // engine monitor and current ready session; a monitored arbitrary object is
        // not production authority. State tests supply an explicit managed boundary.
        // The building-only caller is explicit; broad MutationsEnabled remains false.
        internal sealed class BuildingPlacementLease
        {
            internal readonly ProtectedIdentityState Owner;
            internal readonly object PairIdentity, EngineGate, AttemptIdentity;
            internal readonly long Session;
            internal readonly Thread CallerThread;
            internal GarrisonIdentityStore.BuildingAdmission Capacity;
            internal bool Settled;
            internal BuildingPlacementLease(ProtectedIdentityState owner, object pair,
                object engineGate, long session, object attemptIdentity)
            {
                Owner = owner; PairIdentity = pair; EngineGate = engineGate;
                Session = session; AttemptIdentity = attemptIdentity; CallerThread = Thread.CurrentThread;
            }
        }

        internal bool TryCaptureBuildingPair(object engineGate, long session, out object pair)
        {
            pair = null;
            if (engineGate == null || !Monitor.IsEntered(engineGate)) return false;
            lock (gate)
            {
                if (!CanPlaceBuilding(session)) return false;
                pair = active; return true;
            }
        }

        internal bool TryReserveBuildingPlacement(object engineGate, long currentReadySession,
            object attemptIdentity, out BuildingPlacementLease lease, out string reason) =>
            TryReserveBuildingPlacementCore(engineGate, currentReadySession, attemptIdentity, null, out lease, out reason);

        internal bool TryReserveExpectedBuildingPlacement(object engineGate, long currentReadySession,
            object attemptIdentity, object expectedPair, out BuildingPlacementLease lease, out string reason)
        {
            if (expectedPair == null)
            { lease = null; reason = "A captured exact pair is required."; return false; }
            return TryReserveBuildingPlacementCore(engineGate, currentReadySession, attemptIdentity, expectedPair, out lease, out reason);
        }

        private bool TryReserveBuildingPlacementCore(object engineGate, long currentReadySession,
            object attemptIdentity, object expectedPair, out BuildingPlacementLease lease, out string reason)
        {
            lease = null;
            if (engineGate == null || !Monitor.IsEntered(engineGate))
            { reason = "Hold the concrete engine monitor before building admission."; return false; }
            lock (gate)
            {
                if (failed || active == null || currentReadySession <= 0 ||
                    currentReadySession != active.Session || frozen != null || attemptIdentity == null ||
                    expectedPair != null && !ReferenceEquals(expectedPair, active))
                { reason = "The exact active ready pair must be writable and unfrozen."; return false; }
                if (active.PendingBuilding != null || active.Garrison.HasPendingBuildingAdmissions)
                { reason = "A previous building placement is pending or unresolved."; return false; }
                // Allocate the wrapper before publishing the store reservation.
                var candidate = new BuildingPlacementLease(this, active, engineGate,
                    currentReadySession, attemptIdentity);
                if (!active.Garrison.TryReserveBuildingCapacity(out var capacity, out reason)) return false;
                candidate.Capacity = capacity;
                active.PendingBuilding = candidate; lease = candidate;
                reason = string.Empty; return true;
            }
        }

        private bool RequireBuildingPlacement(object engineGate, long currentReadySession,
            BuildingPlacementLease lease, out string reason)
        {
            // Called under state gate, always after the concrete engine monitor.
            if (engineGate == null || !Monitor.IsEntered(engineGate) || lease == null ||
                !ReferenceEquals(lease.Owner, this) || !ReferenceEquals(lease.EngineGate, engineGate) ||
                !ReferenceEquals(lease.CallerThread, Thread.CurrentThread) || lease.Capacity == null)
            { reason = "The building lease belongs to another owner, monitor or thread."; return false; }
            if (failed || active == null || frozen != null || currentReadySession <= 0 ||
                currentReadySession != lease.Session || active.Session != lease.Session ||
                !ReferenceEquals(active, lease.PairIdentity) ||
                (!lease.Settled && !ReferenceEquals(active.PendingBuilding, lease)))
            { reason = "The building lease no longer belongs to the exact writable ready pair."; return false; }
            reason = string.Empty; return true;
        }

        internal bool TryCommitBuildingPlacement(object engineGate, long currentReadySession,
            BuildingPlacementLease lease, int observedGlobalId, out string reason)
        {
            lock (gate)
            {
                if (!RequireBuildingPlacement(engineGate, currentReadySession, lease, out reason)) return false;
                if (!lease.Capacity.TryCommit(observedGlobalId, out reason)) return false;
                lease.Settled = true;
                if (ReferenceEquals(active.PendingBuilding, lease)) active.PendingBuilding = null;
                return true;
            }
        }

        internal bool CancelBuildingPlacementKnownNoEffect(object engineGate, long currentReadySession,
            BuildingPlacementLease lease, out string reason)
        {
            lock (gate)
            {
                if (!RequireBuildingPlacement(engineGate, currentReadySession, lease, out reason)) return false;
                if (!lease.Capacity.CancelKnownNoEffect())
                { reason = "The building reservation cannot accept a no-effect terminal."; return false; }
                lease.Settled = true;
                if (ReferenceEquals(active.PendingBuilding, lease)) active.PendingBuilding = null;
                reason = string.Empty; return true;
            }
        }

        // Unlike a normal read-only world view, an exposed unit reservation
        // must not disappear when Stage, Retire, Fail or HideView replaces the pair.
        // At most one unresolved unit operation is allowed for this owner.
        private UnitRecruitmentLease pendingRecruitment;

        internal sealed class UnitRecruitmentLease
        {
            internal readonly ProtectedIdentityState Owner;
            internal readonly object PairIdentity, EngineGate;
            internal readonly long Session;
            internal readonly Thread CallerThread;
            internal GarrisonIdentityStore.UnitAdmission Capacity;
            internal bool Settled;

            internal UnitRecruitmentLease(ProtectedIdentityState owner, object pairIdentity, object engineGate, long session)
            {
                Owner = owner;
                PairIdentity = pairIdentity;
                EngineGate = engineGate;
                Session = session;
                CallerThread = Thread.CurrentThread;
            }
        }

        internal bool TryCaptureUnitRecruitmentPair(object engineGate, long session, out object pair)
        {
            pair = null;
            if (engineGate == null || !Monitor.IsEntered(engineGate)) return false;
            lock (gate)
            {
                if (!CanReserveUnitRecruitment(session)) return false;
                pair = active;
                return true;
            }
        }

        // Acquires the actual identity capacity before the native owner may
        // enter the purchase. This does not select or authorize a native candidate.
        internal bool TryReserveExpectedUnitRecruitment(object engineGate, long session, object expectedPair,
            int expectedGlobalId, string key, int garrisonGlobalId, out UnitRecruitmentLease lease, out string reason)
        {
            lease = null;
            if (engineGate == null || !Monitor.IsEntered(engineGate))
            { reason = "Hold the concrete engine monitor before unit admission."; return false; }
            lock (gate)
            {
                if (!CanReserveUnitRecruitment(session) || !ReferenceEquals(active, expectedPair))
                { reason = "The captured ready identity pair must be writable, unfrozen and clear of unresolved recruitment."; return false; }
                var candidate = new UnitRecruitmentLease(this, active, engineGate, session);
                if (!active.Garrison.TryReserveUnit(expectedGlobalId, key, garrisonGlobalId, out var capacity, out reason))
                    return false;
                candidate.Capacity = capacity;
                pendingRecruitment = candidate;
                lease = candidate;
                reason = string.Empty;
                return true;
            }
        }

        private bool CanReserveUnitRecruitment(long session) =>
            !failed && active != null && session > 0 && active.Session == session && frozen == null && pendingRecruitment == null;

        private bool RequireUnitTerminalOwner(object engineGate, UnitRecruitmentLease lease, out string reason)
        {
            if (engineGate == null || !Monitor.IsEntered(engineGate) || lease == null ||
                !ReferenceEquals(lease.Owner, this) || !ReferenceEquals(lease.EngineGate, engineGate) ||
                !ReferenceEquals(lease.CallerThread, Thread.CurrentThread) || lease.Capacity == null ||
                (!lease.Settled && !ReferenceEquals(pendingRecruitment, lease)))
            { reason = "The unit lease belongs to another owner, monitor or thread."; return false; }
            reason = string.Empty;
            return true;
        }

        private bool RequireUnitRecruitment(object engineGate, long session, UnitRecruitmentLease lease, out string reason)
        {
            if (!RequireUnitTerminalOwner(engineGate, lease, out reason)) return false;
            if (failed || active == null || frozen != null || session <= 0 || session != lease.Session ||
                session != active.Session || !ReferenceEquals(active, lease.PairIdentity))
            { reason = "The unit lease does not own the exact writable ready pair."; return false; }
            return true;
        }

        internal bool TryCommitUnitRecruitment(object engineGate, long session, UnitRecruitmentLease lease,
            int observedGlobalId, out string reason)
        {
            lock (gate)
            {
                if (!RequireUnitRecruitment(engineGate, session, lease, out reason) ||
                    !lease.Capacity.TryCommit(observedGlobalId, out reason)) return false;
                CompleteUnitRecruitment(lease);
                return true;
            }
        }

        internal bool CancelUnitRecruitmentKnownNoEffect(object engineGate, UnitRecruitmentLease lease, out string reason)
        {
            lock (gate)
            {
                // A certified no-entry terminal only releases the acquiring store's
                // private quota. It remains safe after a managed pair change.
                if (!RequireUnitTerminalOwner(engineGate, lease, out reason)) return false;
                if (!lease.Capacity.CancelKnownNoEffect())
                { reason = "The unit reservation cannot accept a no-effect terminal."; return false; }
                CompleteUnitRecruitment(lease);
                return true;
            }
        }

        private void CompleteUnitRecruitment(UnitRecruitmentLease lease)
        {
            lease.Settled = true;
            if (ReferenceEquals(pendingRecruitment, lease)) pendingRecruitment = null;
        }

        internal bool Prepare(IdentityRecordKind kind, long currentReadySession, bool save, bool editor, string path, ref object state)
        {
            int bit = 1 << Index(kind);
            lock (gate)
            {
                if (failed || active == null || currentReadySession != active.Session || currentReadySession <= 0 ||
                    pendingRecruitment != null) return false;
                if (frozen == null)
                {
                    byte[] garrison = active.Garrison.Save(), ruins = active.Ruins.Save();
                    byte[] pairHash = IdentityChunkCodec.ComputePairHash(garrison, ruins);
                    var next = new Freeze { Pair = active, Save = save, Editor = editor, Path = path,
                        Garrison = IdentityChunkCodec.Encode(IdentityRecordKind.Garrison, garrison, pairHash),
                        Ruins = IdentityChunkCodec.Encode(IdentityRecordKind.Ruins, ruins, pairHash) };
                    frozen = next;
                }
                if (!ReferenceEquals(frozen.Pair, active) || frozen.Save != save || frozen.Editor != editor ||
                    !string.Equals(frozen.Path, path, StringComparison.Ordinal) || (frozen.Entered & bit) != 0)
                    throw new InvalidOperationException("Nested or mismatched identity preparation.");
                var lease = new Lease { Owner = this, Freeze = frozen, Bit = bit };
                frozen.Entered |= bit; state = lease; return true;
            }
        }

        internal bool Capture(IdentityRecordKind kind, bool save, bool editor, string path, Action<string, byte[]> write)
        {
            if (write == null) throw new ArgumentNullException(nameof(write));
            lock (gate)
            {
                if (failed || frozen == null || frozen.Entered != 3 || !ReferenceEquals(active, frozen.Pair) ||
                    frozen.Save != save || frozen.Editor != editor || !string.Equals(frozen.Path, path, StringComparison.Ordinal)) return false;
                var entries = kind == IdentityRecordKind.Garrison ? frozen.Garrison :
                    kind == IdentityRecordKind.Ruins ? frozen.Ruins : throw new ArgumentOutOfRangeException(nameof(kind));
                foreach (var entry in entries) write(entry.Key, entry.Value);
                return true;
            }
        }

        internal void Release(object state)
        {
            if (state == null) return; // A false/throwing prepare may not have acquired a lease.
            lock (gate)
            {
                var lease = state as Lease;
                if (lease == null || !ReferenceEquals(lease.Owner, this) || lease.Released || !ReferenceEquals(lease.Freeze, frozen))
                    throw new InvalidOperationException("The identity preparation lease is stale or already released.");
                lease.Released = true; frozen.Entered &= ~lease.Bit;
                if (frozen.Entered == 0) frozen = null;
            }
        }
    }
}
