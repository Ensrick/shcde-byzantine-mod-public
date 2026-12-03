using APIShared;
using System;

namespace ByzantineUnits
{
    [Flags]
    internal enum SelectionHudArchiveStore
    {
        None = 0, Identities = 1, Cataphract = 2, VanguardShields = 4, VanguardShapes = 8, All = 15
    }

    internal readonly struct SelectionHudArchiveSerials
    {
        internal SelectionHudArchiveSerials(long identities, long cataphract, long vanguardShields, long vanguardShapes)
        { Identities = identities; Cataphract = cataphract; VanguardShields = vanguardShields; VanguardShapes = vanguardShapes; }
        internal long Identities { get; }
        internal long Cataphract { get; }
        internal long VanguardShields { get; }
        internal long VanguardShapes { get; }
        internal bool IsValid => Identities >= 0 && Cataphract >= 0 && VanguardShields >= 0 && VanguardShapes >= 0;
        internal bool Contains(SelectionHudArchiveSerials before) => IsValid && before.IsValid &&
            Identities >= before.Identities && Cataphract >= before.Cataphract &&
            VanguardShields >= before.VanguardShields && VanguardShapes >= before.VanguardShapes;
        internal SelectionHudArchiveStore MissingSince(SelectionHudArchiveSerials before) =>
            (Identities == before.Identities ? SelectionHudArchiveStore.Identities : 0) |
            (Cataphract == before.Cataphract ? SelectionHudArchiveStore.Cataphract : 0) |
            (VanguardShields == before.VanguardShields ? SelectionHudArchiveStore.VanguardShields : 0) |
            (VanguardShapes == before.VanguardShapes ? SelectionHudArchiveStore.VanguardShapes : 0);
    }

    // These boundaries adapt the existing placement owner and protected world reader.
    // They grant no native mutation authority and install no interception site.
    internal interface ISelectionHudArchiveState
    {
        object SyncRoot { get; }
        SelectionHudArchiveSerials ReadArchiveSerials();
        void ClearMissingArchives(SelectionHudArchiveStore stores);
    }
    internal interface ISelectionHudArchiveWorld
    {
        object SyncRoot { get; }
        bool TryReadReady(long expectedSession, out long worldId, out string reason);
    }

    /// <summary>
    /// Clears absent legacy records only after a complete successful mission start.
    /// BeforeLoad snapshots delivery serials before synchronous archive callbacks;
    /// it does not clear data. NativeLoaded is deliberately insufficient: a nested
    /// native wrapper may succeed before its enclosing managed operation fails.
    /// Registered callbacks remain process-lived; Dispose makes them inert.
    /// </summary>
    internal sealed class SelectionHudArchiveObserver : IDisposable
    {
        private readonly IMissionLifecycleCapability missions;
        private readonly ISelectionHudArchiveState state;
        private readonly ISelectionHudArchiveWorld world;
        private readonly Action<string> report;
        private long pending, latestAttempt, lastWorld;
        private SelectionHudArchiveSerials before;
        private bool installed, disposed;

        internal SelectionHudArchiveObserver(IMissionLifecycleCapability missions,
            ISelectionHudArchiveState state, ISelectionHudArchiveWorld world, Action<string> report = null)
        {
            this.missions = missions ?? throw new ArgumentNullException(nameof(missions));
            this.state = state ?? throw new ArgumentNullException(nameof(state));
            this.world = world ?? throw new ArgumentNullException(nameof(world));
            this.report = report;
            if (state.SyncRoot == null || !ReferenceEquals(state.SyncRoot, world.SyncRoot))
                throw new InvalidOperationException("Archive cleanup requires the same protected engine monitor.");
        }

        // Unity thread only, matching the public lifecycle registration contract.
        internal bool TryInstall(out NativeCapabilityDiagnostic diagnostic)
        {
            lock (state.SyncRoot)
            {
                if (disposed || installed) throw new InvalidOperationException("Archive cleanup is already registered or retired.");
                installed = true;
            }
            try
            {
                if (missions.TryRegisterObserver("unit-archives/no-data-ready", Started, Ended, Initializing, out diagnostic)) return true;
            }
            catch { Dispose(); throw; }
            Dispose();
            return false;
        }

        private void Initializing(MissionLifecycleNotification note)
        {
            if (note == null || note.IsReplay || note.Kind != MissionLifecycleKind.Initialization ||
                note.Phase != MissionInitializationPhase.BeforeLoad || note.Context == null) return;
            Run(() =>
            {
                long session = note.Context.SessionId;
                if (session <= latestAttempt) return; // duplicate must not move the pre-archive baseline
                latestAttempt = session;
                pending = 0;
                var serials = state.ReadArchiveSerials();
                if (session <= 0 || !serials.IsValid)
                    throw new InvalidOperationException("Archive delivery serials are invalid; no missing-record cleanup is authorized.");
                before = serials;
                pending = session;
            });
        }

        private void Started(MissionLifecycleNotification note)
        {
            if (note == null || note.IsReplay || note.Kind != MissionLifecycleKind.Start ||
                !note.HasStarted || note.Phase != MissionInitializationPhase.ManagedReady || note.Context == null) return;
            Run(() =>
            {
                long session = note.Context.SessionId;
                if (pending == 0 || pending != session) return;
                pending = 0; // one decision per attempt, including an explicit refusal
                if (missions.Current?.SessionId != session)
                    throw new InvalidOperationException("Ready mission changed before archive cleanup.");
                if (!world.TryReadReady(session, out long currentWorld, out string reason) || currentWorld <= 0 || currentWorld == lastWorld)
                    throw new InvalidOperationException("A fresh matching ready native world is required: " + reason);
                var after = state.ReadArchiveSerials();
                if (!after.Contains(before))
                    throw new InvalidOperationException("Archive delivery serials moved backward; no data was cleared.");
                SelectionHudArchiveStore missing = after.MissingSince(before);
                // Same monitor covers serial capture, current-world read and the
                // consumer-owned clears. Every delivered record remains untouched.
                if (missing != SelectionHudArchiveStore.None) state.ClearMissingArchives(missing);
                lastWorld = currentWorld;
                Report("Unit archive ready session=" + session + " world=" + currentWorld + " missing=" + missing + "; runtime acceptance pending.");
            });
        }

        private void Ended(MissionLifecycleNotification note)
        {
            if (note == null || note.IsReplay || note.Kind != MissionLifecycleKind.End || note.Context == null) return;
            Run(() => { if (pending == note.Context.SessionId) pending = 0; });
            // Replaced/Unloaded are logical/pre-native retirements; they can be
            // followed by failure or cancellation while the old live world survives.
            // Never clear live records or infer physical disposal from these signals.
        }

        private void Run(Action action)
        {
            try
            {
                lock (state.SyncRoot)
                {
                    if (disposed) return;
                    action();
                }
            }
            catch (Exception error)
            {
                lock (state.SyncRoot) pending = 0;
                Report("Unit archive cleanup not credited; no further cleanup attempted: " + error.Message);
            }
        }
        private void Report(string message) { try { report?.Invoke(message); } catch { } }
        public void Dispose() { lock (state.SyncRoot) { disposed = true; pending = 0; } }
    }
}
