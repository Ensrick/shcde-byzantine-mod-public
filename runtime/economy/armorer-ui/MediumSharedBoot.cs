using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using APIShared;
using APIShared.Economy;
using APIShared.Goods;
using APIShared.Savegames;
using APIShared.Simulation;

namespace ByzantineArmorerUI
{
    // Production entry points of the shared path, in the satellite ByzantineArmorerUI.SharedStorage.dll.
    // ByzantineArmorerUI.dll reaches them by reflection (SharedStorageAssembly) only in a shared process
    // ([SharedStorage] Enabled and SharedStorageProbe capable); their signatures name no APIShared type. Registration order follows APIShared develop d2c9e9f: the versioned record,
    // then critical enrollment with RequiresNativeStorage, then the first TryRegisterGood
    // (src/Savegames/CriticalSaveClient.cs:20-38, src/Economy/Storage/NativeStorageContracts.cs:106-113).
    internal static partial class MediumSharedBoot
    {
        internal const string GoodId = "medium-armor";

        // callback(client, publication Ready). Early calls arrive on APIShared's publisher thread.
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static void WhenReady(string owner, Action<object, bool> callback)
        {
            ModApiClient client = ApiShared.ForMod(owner);
            client.WhenReady(ready => callback(ready, ready.State == NativeApiState.Ready));
        }

        // Initialized Unity startup, before any world load. Throws on any refusal; what APIShared accepted
        // before the refusal is process-lived (the caller's startup rollback suspends the store).
        [MethodImpl(MethodImplOptions.NoInlining)]
        internal static ISharedMediumStore Start(object client, IMediumSharedHost host)
        {
            var api = (ModApiClient)client;
            var store = new MediumSharedStore(host);
            if (!api.TryGetMissionLifecycle(out IMissionLifecycleCapability missions, out NativeCapabilityDiagnostic diagnostic))
                throw new InvalidOperationException("Medium mission lifecycle unavailable: " + diagnostic);
            var registration = new VersionedSaveDataRegistration(MediumArchive.OwnerGuid, MediumArchive.RecordId, MediumArchive.RecordVersion,
                MediumArchive.RecordVersion, new[] { MediumArchive.SharedEntry, MediumArchive.LegacyEntry, MediumArchive.Marker },
                store.Capture, store.Loaded)
            {
                Prepared = store.Prepared, LegacyReader = MediumSharedStore.ReadLegacy,
                Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true
            };
            if (!VersionedSaveData.TryRegister(registration, out VersionedSaveDataHandle handle, out string reason))
                throw new InvalidOperationException("Medium versioned record refused: " + reason);
            var options = new CriticalSaveOptions(MediumArchive.Marker, MediumArchive.RecordVersion, store.PrepareSave, store.ReleaseSave)
            { RequiresNativeStorage = true };
            if (!api.CriticalSaves.TryEnroll(handle, options, out CriticalSaveParticipant participant, out reason))
                throw new InvalidOperationException("Medium critical save enrollment refused: " + reason);
            NativeStorageClient storage = api.NativeStorage;
            if (!storage.TryRegisterGood(GoodId, NativeStoragePool.Armory, out NativeStoredGood good, out reason))
                throw new InvalidOperationException("Medium NativeStorage registration refused: " + reason);
            store.Bind(new ApiSharedMediumStorage(api, storage, good, participant, handle, missions));
            if (!missions.TryRegisterObserver("medium-economy", notice => store.OnStart(),
                notice => store.OnEnd(notice.Context?.SessionId ?? 0),
                notice => { if (notice.IsBeforeInitialization) store.OnBeforeInitialization(notice.Context?.SessionId ?? 0); },
                out diagnostic))
                throw new InvalidOperationException("Medium lifecycle observer refused: " + diagnostic);
            if (!SimulationTickEvents.TryRegister(MediumArchive.OwnerGuid, "medium-economy", tick => store.Tick(), out reason))
                throw new InvalidOperationException("Medium simulation tick refused: " + reason);
            return store;
        }
    }

    internal sealed class ApiSharedMediumStorage : IMediumStorageApi
    {
        private readonly ModApiClient client;
        private readonly NativeStorageClient storage;
        private readonly CriticalSaveParticipant participant;
        private readonly VersionedSaveDataHandle handle;
        private readonly IMissionLifecycleCapability missions;
        internal ApiSharedMediumStorage(ModApiClient client, NativeStorageClient storage, NativeStoredGood good,
            CriticalSaveParticipant participant, VersionedSaveDataHandle handle, IMissionLifecycleCapability missions)
        {
            this.client = client; this.storage = storage; Good = good;
            this.participant = participant; this.handle = handle; this.missions = missions;
        }
        public NativeStoredGood Good { get; }
        public bool IsCurrentWorldReady => storage.IsCurrentWorldReady;
        public bool KeepsLoadedRecord => handle.KeepsLoadedRecord;
        public MissionContext CurrentMission => missions.Current;
        public bool TryObserve(int slot, out NativeStorageSnapshot snapshot, out string reason) => storage.TryObserve(slot, out snapshot, out reason);
        public bool TryGetQuantity(NativeStorageSnapshot snapshot, out int quantity, out string reason) => Good.TryGetQuantity(snapshot, out quantity, out reason);
        public bool TryGetStock(int player, out GoodsBalance balance, out string reason) => Good.TryGetStock(player, out balance, out reason);
        public bool TryGetLastSequence(out long sequence, out string reason) => Good.TryGetLastSequence(out sequence, out reason);
        public bool TryExchange(NativeStorageSnapshot snapshot, long sequence, int quantityDelta, int goldDelta,
            out GoodsTransactionStatus status, out string reason) =>
            Good.TryExchange(snapshot, sequence, quantityDelta, goldDelta, out status, out reason);
        public bool TryExchangeBatch(long sequence, IReadOnlyList<NativeStorageChange> changes, int goldDelta,
            out GoodsTransactionStatus status, out string reason) =>
            storage.TryExchangeBatch(sequence, changes, goldDelta, out status, out reason);
        public bool TryReadPreparedProtection(VersionedSaveLoad load, out bool protectedRecord, out string reason) =>
            participant.TryReadPreparedProtection(load, out protectedRecord, out reason);
        // Carried loads stay private batches, so the import carries racks only (empty cargo is valid:
        // NativeStorageImport.Contracts.cs:84-91).
        public bool TryPrepareImport(VersionedSaveLoad load, IReadOnlyList<NativeStorageImportAllocation> rows,
            out NativeStorageImportPlan plan, out string reason) =>
            storage.TryPrepareImport(participant, load, rows, Array.Empty<NativeStorageImportCargo>(), out plan, out reason);
        public bool TryCommitImport(NativeStorageImportPlan plan, out GoodsTransactionStatus status, out string reason) =>
            storage.TryCommitImport(plan, out status, out reason);
        public bool TryConfirmCreatedWorld(MissionContext world, out string reason) =>
            client.CriticalSaves.TryConfirmCreatedWorld(participant, world, out reason);
    }
}
