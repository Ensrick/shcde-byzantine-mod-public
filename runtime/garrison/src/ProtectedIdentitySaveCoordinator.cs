using APIShared;
using APIShared.Savegames;
using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using ByzantineSdk;

namespace StrongholdStaticPreview
{
    // Process-lived registration owner. This replaces, rather than shadows, the
    // two direct SE registrations. A partial startup cannot unregister another
    // owner or fall back: its captured records keep refusing until restart.
    internal sealed class ProtectedIdentitySaveCoordinator
    {
        internal const string OwnerGuid = "StrongholdStaticPreview";
        internal const string GarrisonIdentifier = "StrongholdStaticPreview.Garrison";
        internal const string RuinsIdentifier = "StrongholdStaticPreview.ByzantineRuins";
        internal const string MutationHoldReason = "Paid placement, recruitment payment commit/abort and Ruins mutations remain held; editor building placement requires current public created-world confirmation.";
        private readonly ModApiClient client;
        private readonly IMissionLifecycleCapability lifecycle;
        private readonly Action<string> report;
        private readonly ProtectedIdentityState state = new ProtectedIdentityState();
        private readonly CriticalSaveParticipant[] participants = new CriticalSaveParticipant[2];
        private readonly Observation[] observations = new Observation[2];
        private bool startupComplete, permanentFailure;
        private sealed class Observation
        {
            internal long Session;
            internal string Path;
            internal VersionedSaveLoadStatus Status;
            internal VersionedSaveLoadSource Source;
            internal int Version, Reader;
            internal bool Protected;
        }
        private ProtectedIdentitySaveCoordinator(ModApiClient client, IMissionLifecycleCapability lifecycle, Action<string> report)
        { this.client = client; this.lifecycle = lifecycle; this.report = report; }

        internal static bool TryStart(ModApiClient client, Action<string> report,
            out ProtectedIdentitySaveCoordinator coordinator, out string reason)
        {
            coordinator = null;
            if (client == null || client.OwnerGuid != OwnerGuid || report == null)
            { reason = "The exact plugin owner and diagnostic sink are required."; return false; }
            if (!client.TryGetMissionLifecycle(out var lifecycle, out var diagnostic) || lifecycle.Current != null)
            { reason = "Register protected identity sources before the first ready mission: " + diagnostic; return false; }
            var candidate = new ProtectedIdentitySaveCoordinator(client, lifecycle, report);
            // Retain the owner on refusal too: any successful first registration
            // retains these callbacks and must never turn into an ordinary fallback.
            coordinator = candidate;
            try
            {
                candidate.Register(IdentityRecordKind.Garrison, GarrisonIdentifier);
                candidate.Register(IdentityRecordKind.Ruins, RuinsIdentifier);
                if (!lifecycle.TryRegisterObserver("protected-building-identities/v3", candidate.OnStart,
                    candidate.OnEnd, candidate.OnInitialization, out diagnostic))
                    throw new InvalidOperationException("Identity lifecycle registration failed: " + diagnostic);
                candidate.startupComplete = true;
                reason = string.Empty; return true;
            }
            catch (Exception error)
            {
                candidate.permanentFailure = true; candidate.state.Fail();
                reason = "Protected identity startup refused; restart is required. " + error.Message;
                report(reason); return false;
            }
        }

        private void Register(IdentityRecordKind kind, string identifier)
        {
            int index = (int)kind - 1;
            var registration = new VersionedSaveDataRegistration(OwnerGuid, identifier, 3, 3,
                new[] { "manifest", "chunks/", "critical-save" }, writer => Capture(kind, writer), load => Loaded(kind, load))
            {
                Scope = VersionedSaveScope.SaveGamesAndMaps,
                SimulationRelevant = true,
                RequireAtomicWrite = true,
                Prepared = load => Prepared(kind, load),
                LegacyReader = (byte[] bytes, VersionedSaveEntries entries, out int version) => Legacy(kind, bytes, entries, out version)
            };
            if (!VersionedSaveData.TryRegister(registration, out var handle, out string reason))
                throw new InvalidOperationException(identifier + ": " + reason);
            var options = new CriticalSaveOptions("critical-save", 3,
                (VersionedSaveContext context, ref object checkpoint) => Prepare(kind, context, ref checkpoint),
                (context, checkpoint) => state.Release(checkpoint))
            {
                RequiresNativeStorage = false,
                AggregateBudget = CriticalSaveAggregateBudget.Extended16MiB
            };
            if (!client.CriticalSaves.TryEnroll(handle, options, out participants[index], out reason))
                throw new InvalidOperationException(identifier + ": " + reason);
        }

        private static bool Legacy(IdentityRecordKind kind, byte[] bytes, VersionedSaveEntries entries, out int version)
        {
            version = 0;
            int expected = kind == IdentityRecordKind.Garrison ? 0x4752524E : 0x425A5253;
            if (bytes == null || bytes.Length < 4 || BitConverter.ToInt32(bytes, 0) != expected) return false;
            // Recognition does not excuse malformed legacy data. Throwing here
            // preserves its original bytes through APIShared's passive outcome.
            var converted = IdentityChunkCodec.Encode(kind, bytes);
            foreach (var entry in converted) entries.Set(entry.Key, entry.Value);
            version = 3; return true;
        }

        private IdentityDecodedRecord Decode(IdentityRecordKind kind, VersionedSaveLoad load)
        {
            if (load == null || load.MissionSessionId <= 0) throw new InvalidDataException("Identity load has no mission association.");
            if (load.Status == VersionedSaveLoadStatus.NoRecord) return ProtectedIdentityState.Empty(kind);
            if (load.Status != VersionedSaveLoadStatus.Restored) throw new InvalidDataException("Identity load refused: " + load.Status);
            return IdentityChunkCodec.Decode(kind, load.Entries);
        }
        private void Prepared(IdentityRecordKind kind, VersionedSaveLoad load)
        {
            try
            {
                int index = (int)kind - 1;
                if (!startupComplete || permanentFailure || participants[index] == null ||
                    !participants[index].TryReadPreparedProtection(load, out bool protection, out string reason))
                    throw new InvalidDataException("The original identity protection cannot be observed.");
                var record = Decode(kind, load);
                if (protection == IdentityChunkCodec.IsLegacyPairHash(record.PairHash))
                    throw new InvalidDataException("The original protection and paired identity format disagree.");
                state.Stage(kind, load.MissionSessionId, load.FilePath, record);
                observations[index] = new Observation { Session = load.MissionSessionId, Path = load.FilePath,
                    Status = load.Status, Source = load.Source, Version = load.RecordVersion,
                    Reader = load.MinimumReaderVersion, Protected = protection };
            }
            catch { state.Fail(); throw; }
        }
        private void Loaded(IdentityRecordKind kind, VersionedSaveLoad load)
        {
            try
            {
                Observation prepared = observations[(int)kind - 1];
                if (prepared == null || load == null || load.MissionSessionId != prepared.Session ||
                    !string.Equals(load.FilePath, prepared.Path, StringComparison.Ordinal) || load.Status != prepared.Status ||
                    load.Source != prepared.Source || load.RecordVersion != prepared.Version || load.MinimumReaderVersion != prepared.Reader)
                    throw new InvalidDataException("The completed identity load differs from its Prepared observation.");
                var record = Decode(kind, load);
                if (prepared.Protected == IdentityChunkCodec.IsLegacyPairHash(record.PairHash))
                    throw new InvalidDataException("Completed identity protection differs.");
                state.Complete(kind, load.MissionSessionId, load.FilePath, record);
            }
            catch { state.Fail(); throw; }
        }

        private void OnInitialization(MissionLifecycleNotification notice)
        {
            // Prepared can precede queued initialization publications. Hide the old
            // view without destroying the newly staged associated archive candidate.
            if (notice.IsBeforeInitialization) state.HideViewThroughSession(notice.Context.SessionId);
        }
        private void OnEnd(MissionLifecycleNotification notice)
        {
            state.Retire(notice.Context.SessionId);
            for (int i = 0; i < observations.Length; i++)
                if (observations[i]?.Session == notice.Context.SessionId) observations[i] = null;
        }
        private void OnStart(MissionLifecycleNotification notice)
        {
            // Another observer can synchronously complete a replacement while
            // this captured Start is still queued. Only its still-current
            // ready token may validate, confirm or fail consumer state.
            if (notice?.Context != null && lifecycle.Current?.SessionId != notice.Context.SessionId) return;
            try
            {
                var context = notice.Context;
                if (!startupComplete || permanentFailure || !notice.HasStarted || context == null || context.SessionId <= 0 ||
                    context.Mode.IsRealMultiplayer != false || lifecycle.Current?.SessionId != context.SessionId)
                    throw new InvalidOperationException("A completed current single-player/editor mission is required.");
                if (context.StartKind == MissionStartKind.EditorCreated)
                {
                    // Start notifications do not promise engine-monitor ownership. Acquire
                    // the SDK monitor explicitly; the PUBLIC API still checks that it
                    // is the actual framework engine gate and exact native world.
                    lock (GameSimulationAPI.SyncRoot)
                    {
                        if (lifecycle.Current?.SessionId != context.SessionId) return;
                        for (int i = 0; i < participants.Length; i++)
                            if (!client.CriticalSaves.TryConfirmCreatedWorld(participants[i], context, out string reason))
                                throw new InvalidOperationException("Empty editor identity association refused: " + reason);
                        foreach (IdentityRecordKind kind in new[] { IdentityRecordKind.Garrison, IdentityRecordKind.Ruins })
                        {
                            var empty = ProtectedIdentityState.Empty(kind);
                            state.Stage(kind, context.SessionId, context.FilePath, empty);
                            state.Complete(kind, context.SessionId, context.FilePath, empty);
                        }
                        if (!state.Activate(context.SessionId)) throw new InvalidDataException("The complete paired identity candidate is unavailable.");
                    }
                }
                else
                {
                    if (context.StartKind == MissionStartKind.NewGame &&
                        context.Mode.Kind == APIShared.GameModes.GameModeKind.CustomGame)
                    {
                        // Both source observations must belong to the actual map-to-play
                        // operation, not merely to each other. Ready alone cannot bless
                        // a paired archive delivered for another path or load source.
                        if (string.IsNullOrWhiteSpace(context.FilePath))
                            throw new InvalidDataException("The new skirmish has no current map-to-play path.");
                        foreach (var observed in observations)
                            if (observed == null || observed.Session != context.SessionId ||
                                observed.Source != VersionedSaveLoadSource.MapToPlay ||
                                !string.Equals(observed.Path, context.FilePath, StringComparison.Ordinal))
                                throw new InvalidDataException("The new-game identity pair is not associated with its current map-to-play archive.");
                    }
                    if (!state.Activate(context.SessionId)) throw new InvalidDataException("The complete paired identity candidate is unavailable.");
                }
                report("Paired identity view restored for session " + context.SessionId + "; paid placement, recruitment and Ruins mutations remain HELD. " + MutationHoldReason);
            }
            catch (Exception error) { state.Fail(); report("Identity activation refused: " + error.Message); }
        }

        private bool Prepare(IdentityRecordKind kind, VersionedSaveContext context, ref object checkpoint)
        {
            var current = lifecycle.Current;
            return startupComplete && !permanentFailure && current != null && current.Mode.IsRealMultiplayer == false &&
                state.Prepare(kind, current.SessionId, context.IsSaveFile, context.IsMapEditorSave, context.FilePath, ref checkpoint);
        }
        private bool Capture(IdentityRecordKind kind, VersionedSaveWriter writer) => startupComplete && !permanentFailure &&
            state.Capture(kind, writer.IsSaveFile, writer.IsMapEditorSave, writer.FilePath, writer.Write);
        // The broad mutation predicate remains false. Only the separate building-only
        // editor composition may select this lease; it never enables recruitment.
        // Called solely from the SDK pure admission callback, already under its
        // concrete engine lock. It never consults Director/GameState or native data.
        internal bool TryReserveBuildingPlacement(BarracksCreationAttempt attempt,
            out ProtectedIdentityState.BuildingPlacementLease lease, out string reason)
        {
            lease = null;
            if (attempt == null || attempt.IsComplete || !attempt.AdmissionRequested ||
                attempt.AdmissionAccepted || attempt.PrefabCallAttempted)
            { reason = "Reserve only during the exact SDK pre-call admission callback."; return false; }
            if (!TryGetBuildingPlacementContext(out object engineGate, out long session, out reason)) return false;
            return state.TryReserveBuildingPlacement(engineGate, session, attempt, out lease, out reason);
        }

        // Inspect the caller-owned record only after the SDK finally published it.
        // Its primitive witness is not authority for another active pair or world.
        // False retains the original quota; no exception/timeout/zero implies abort.
        internal bool TrySettleBuildingPlacement(ProtectedIdentityState.BuildingPlacementLease lease,
            BarracksCreationAttempt attempt, out string reason)
        {
            if (lease == null || attempt == null || !ReferenceEquals(lease.AttemptIdentity, attempt) ||
                !attempt.IsComplete || !attempt.AdmissionRequested)
            { reason = "The exact completed SDK attempt is required; quota remains pending."; return false; }
            if (!TryGetBuildingPlacementContext(out object engineGate, out long session, out reason)) return false;
            if (attempt.Outcome == BarracksCreationOutcome.RefusedBeforeCall && !attempt.PrefabCallAttempted)
                return state.CancelBuildingPlacementKnownNoEffect(engineGate, session, lease, out reason);
            if (attempt.Outcome == BarracksCreationOutcome.ConfirmedVariant && attempt.AdmissionAccepted &&
                attempt.PrefabCallAttempted && attempt.PrefabReturnedNormally && attempt.HasOriginalWitness &&
                !attempt.HasAmbiguousWitness && !attempt.ContextInvalidated && attempt.ObservedBuildingId > 0 &&
                attempt.ObservedGlobalId > 0 && attempt.ObservedGlobalId <= int.MaxValue)
                return state.TryCommitBuildingPlacement(engineGate, session, lease, (int)attempt.ObservedGlobalId, out reason);
            reason = "The SDK outcome is unknown or unrepresentable; quota remains pending."; return false;
        }

        // A read-only expectation for THIS consumer editor operation, not a new
        // native capability. It neither reserves quota nor grants creation.
        internal sealed class EditorBuildingExpectation
        {
            internal readonly ProtectedIdentitySaveCoordinator Owner;
            internal readonly MissionContext Context;
            internal readonly object Pair;
            internal readonly Thread CallerThread;
            internal EditorBuildingExpectation(ProtectedIdentitySaveCoordinator owner, MissionContext context, object pair)
            { Owner = owner; Context = context; Pair = pair; CallerThread = Thread.CurrentThread; }
        }

        internal bool TryCaptureCreatedEditorBuilding(out EditorBuildingExpectation expected, out string reason)
        {
            expected = null;
            if (!TryGetBuildingPlacementContext(out object engineGate, out long session, out reason)) return false;
            var current = lifecycle.Current;
            if (!HasRegisteredParticipants || current == null || current.SessionId != session ||
                current.StartKind != MissionStartKind.EditorCreated ||
                !state.TryCaptureBuildingPair(engineGate, session, out object pair))
            { reason = "The current confirmed writable created-editor pair is required."; return false; }
            expected = new EditorBuildingExpectation(this, current, pair);
            reason = string.Empty; return true;
        }

        internal bool TryReserveCreatedEditorBuilding(EditorBuildingExpectation expected, BarracksCreationAttempt attempt,
            out ProtectedIdentityState.BuildingPlacementLease lease, out string reason)
        {
            lease = null;
            if (expected == null || expected.Context == null || !ReferenceEquals(expected.Owner, this) ||
                !ReferenceEquals(expected.CallerThread, Thread.CurrentThread) || !HasRegisteredParticipants ||
                !ReferenceEquals(lifecycle.Current, expected.Context) ||
                expected.Context.StartKind != MissionStartKind.EditorCreated)
            { reason = "The same created-editor context and caller must reach admission."; return false; }
            if (attempt == null || attempt.IsComplete || !attempt.AdmissionRequested ||
                attempt.AdmissionAccepted || attempt.PrefabCallAttempted)
            { reason = "Reserve only during the exact SDK pre-call admission callback."; return false; }
            if (!TryGetBuildingPlacementContext(out object engineGate, out long session, out reason)) return false;
            if (session != expected.Context.SessionId || !ReferenceEquals(lifecycle.Current, expected.Context))
            { reason = "The captured editor session was replaced before admission."; return false; }
            return state.TryReserveExpectedBuildingPlacement(engineGate, session, attempt, expected.Pair, out lease, out reason);
        }

        // A queued paid command belongs to the pair accepted when it was queued.
        // It intentionally carries no caller-thread permission: UI -> tick may
        // hand off threads. The existing lease binds admission/settlement thread.
        internal sealed class PaidBuildingExpectation
        {
            internal readonly ProtectedIdentitySaveCoordinator Owner;
            internal readonly MissionContext Context;
            internal readonly object Pair;
            internal PaidBuildingExpectation(ProtectedIdentitySaveCoordinator owner, MissionContext context, object pair)
            { Owner = owner; Context = context; Pair = pair; }
        }

        internal bool TryCapturePaidBuilding(out PaidBuildingExpectation expected, out string reason)
        {
            expected = null;
            if (!TryGetBuildingPlacementContext(out object engineGate, out long session, out reason)) return false;
            var current = lifecycle.Current;
            if (!HasRegisteredParticipants || current == null || current.SessionId != session || current.IsEditor ||
                !state.TryCaptureBuildingPair(engineGate, session, out object pair))
            { reason = "The current writable gameplay identity pair is required before queueing."; return false; }
            expected = new PaidBuildingExpectation(this, current, pair);
            reason = string.Empty; return true;
        }

        internal bool TryReservePaidBuilding(PaidBuildingExpectation expected, BarracksCreationAttempt attempt,
            out ProtectedIdentityState.BuildingPlacementLease lease, out string reason)
        {
            lease = null;
            if (expected == null || expected.Context == null || !ReferenceEquals(expected.Owner, this) ||
                !HasRegisteredParticipants || !ReferenceEquals(lifecycle.Current, expected.Context) || expected.Context.IsEditor)
            { reason = "The queued command's exact gameplay context must reach admission."; return false; }
            if (attempt == null || attempt.IsComplete || !attempt.AdmissionRequested ||
                attempt.AdmissionAccepted || attempt.PrefabCallAttempted)
            { reason = "Reserve only during the exact SDK pre-call admission callback."; return false; }
            if (!TryGetBuildingPlacementContext(out object engineGate, out long session, out reason)) return false;
            if (session != expected.Context.SessionId || !ReferenceEquals(lifecycle.Current, expected.Context))
            { reason = "The queued gameplay session was replaced before admission."; return false; }
            return state.TryReserveExpectedBuildingPlacement(engineGate, session, attempt, expected.Pair, out lease, out reason);
        }

        // Conditional composition endpoint only. The existing SDK owner must
        // hand the queued expectation back with its independently qualified
        // candidate; the official 2.14.6/2.15 releases cannot do that today.
        internal sealed class PaidRecruitmentExpectation
        {
            internal readonly ProtectedIdentitySaveCoordinator Owner;
            internal readonly MissionContext Context;
            internal readonly object Pair;
            internal PaidRecruitmentExpectation(ProtectedIdentitySaveCoordinator owner, MissionContext context, object pair)
            { Owner = owner; Context = context; Pair = pair; }
        }

        internal bool TryCapturePaidRecruitment(out PaidRecruitmentExpectation expected, out string reason)
        {
            expected = null;
            if (!TryGetBuildingPlacementContext(out var engineGate, out long session, out reason)) return false;
            var current = lifecycle.Current;
            if (!HasRegisteredParticipants || current == null || current.SessionId != session || current.IsEditor ||
                !state.TryCaptureUnitRecruitmentPair(engineGate, session, out object pair))
            { reason = "The current writable gameplay identity pair is required before queueing recruitment."; return false; }
            expected = new PaidRecruitmentExpectation(this, current, pair);
            return true;
        }

        internal bool TryReservePaidRecruitment(PaidRecruitmentExpectation expected, RecruitmentAdmissionContext context,
            uint qualifiedCandidateGlobalId, out IRecruitmentAdmission admission, out string reason)
        {
            admission = null;
            if (!TryGetBuildingPlacementContext(out var engineGate, out long session, out reason)) return false;
            if (expected == null || !ReferenceEquals(expected.Owner, this) || !HasRegisteredParticipants ||
                !ReferenceEquals(expected.Context, lifecycle.Current) || expected.Context.IsEditor ||
                expected.Context.SessionId != session)
            { reason = "The queued unit's exact gameplay identity pair and context must reach admission."; return false; }
            if (context == null || context.Offer == null || context.BuildingId <= 0 ||
                context.PlayerId <= 0 || context.BuildingGlobalId == 0 || context.BuildingGlobalId > int.MaxValue ||
                qualifiedCandidateGlobalId == 0 || qualifiedCandidateGlobalId > int.MaxValue)
            { reason = "The qualified origin, payer and candidate must be representable."; return false; }
            var entry = GarrisonRecruitment.Find(context.Offer.Key);
            if (entry == null || !ReferenceEquals(entry.Offer, context.Offer) || entry.UsesMedium)
            { reason = "This admission requires an exact native-only offer. Medium armor needs a physical prepayment owner."; return false; }

            var candidate = new ProtectedRecruitmentAdmission(this, expected, context, qualifiedCandidateGlobalId);
            if (!state.TryReserveExpectedUnitRecruitment(engineGate, session, expected.Pair, (int)qualifiedCandidateGlobalId,
                context.Offer.Key, (int)context.BuildingGlobalId, out candidate.Lease, out reason))
                return false;
            admission = candidate;
            return true;
        }

        private sealed class ProtectedRecruitmentAdmission : IRecruitmentAdmission
        {
            private readonly ProtectedIdentitySaveCoordinator owner;
            private readonly PaidRecruitmentExpectation expected;
            private readonly RecruitmentAdmissionContext context;
            internal ProtectedIdentityState.UnitRecruitmentLease Lease;
            public uint ExpectedUnitGlobalId { get; }

            internal ProtectedRecruitmentAdmission(ProtectedIdentitySaveCoordinator owner, PaidRecruitmentExpectation expected,
                RecruitmentAdmissionContext context, uint expectedUnitGlobalId)
            {
                this.owner = owner;
                this.expected = expected;
                this.context = context;
                ExpectedUnitGlobalId = expectedUnitGlobalId;
            }

            public bool TryCommit(RecruitmentReservation reservation)
            {
                if (reservation == null || !ReferenceEquals(reservation.Offer, context.Offer) ||
                    reservation.UnitId <= 0 || reservation.UnitGlobalId != ExpectedUnitGlobalId ||
                    reservation.BuildingId != context.BuildingId || reservation.BuildingGlobalId != context.BuildingGlobalId ||
                    reservation.PlayerId != context.PlayerId || !ReferenceEquals(owner.lifecycle.Current, expected.Context) ||
                    !owner.TryGetBuildingPlacementContext(out var engineGate, out long session, out _))
                    return false;
                return owner.state.TryCommitUnitRecruitment(engineGate, session, Lease, (int)reservation.UnitGlobalId, out _);
            }

            // Called only by the opt-in SDK's before-entry finally. There is
            // no implicit cancellation on Dispose, rejection after entry or reset.
            public bool CancelKnownNoEffect() =>
                owner.state.CancelUnitRecruitmentKnownNoEffect(GameSimulationAPI.SyncRoot, Lease, out _);
        }

        private bool TryGetBuildingPlacementContext(out object engineGate, out long session, out string reason)
        {
            engineGate = GameSimulationAPI.SyncRoot; session = 0;
            if (!Monitor.IsEntered(engineGate))
            { reason = "Hold the SDK engine monitor for reservation and settlement."; return false; }
            var current = lifecycle.Current;
            if (!startupComplete || permanentFailure || current == null || current.SessionId <= 0 ||
                current.Mode.IsRealMultiplayer != false)
            { reason = "A current explicit single-player/editor ready session is required."; return false; }
            session = current.SessionId; reason = string.Empty; return true;
        }

        // Both process-retained enrollments must have completed normally. A
        // retained partial-startup owner is never a placement fallback.
        internal bool HasRegisteredParticipants => startupComplete && !permanentFailure &&
            participants[0] != null && participants[1] != null;

        // Availability is deliberately narrower than the existing loaded-save
        // view. It does not grant a lease; admission rechecks the same pair under
        // the SDK engine lock immediately before the prefab call.
        internal bool CanPlaceCreatedEditorBuilding
        {
            get
            {
                var current = lifecycle.Current;
                return HasRegisteredParticipants && current != null &&
                    current.StartKind == MissionStartKind.EditorCreated && current.Mode.IsRealMultiplayer == false &&
                    state.CanPlaceBuilding(current.SessionId);
            }
        }

        internal bool HasCurrentView => startupComplete && !permanentFailure && lifecycle.Current?.SessionId == state.ActiveSession && state.HasActiveIdentityView;
        internal bool MutationsEnabled => false;
        internal bool IsBuilding(int globalId) => HasCurrentView && state.IsBuilding(globalId);
        internal bool TryGetRuin(int globalId, out int variant)
        { if (HasCurrentView) return state.TryGetRuin(globalId, out variant); variant = 0; return false; }
    }
}
