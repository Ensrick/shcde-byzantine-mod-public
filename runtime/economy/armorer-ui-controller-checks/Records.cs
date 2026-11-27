using System;
using System.Collections.Generic;
using APIShared.Economy;
using APIShared.Savegames;
using ByzantineArmorerUI;

namespace MediumControllerChecks
{
    // APIShared's real VersionedSaveDataRegistry with the production MediumSharedStore callbacks, the
    // critical participant enrolled with RequiresNativeStorage, the joined NativeStorage critical source
    // and an ordinary RequireAtomicWrite owner (APIShared issue #134 composition). The Script Extender
    // transport is a dictionary: Load delivers archive bytes, Save returns what the registry writes.
    internal sealed class Records
    {
        internal const string AtomicId = "Fixture.RequiredAtomic", StorageOwner = "fixture.storage-source";
        internal readonly VersionedSaveDataRegistry Registry;
        internal readonly Dictionary<string, Func<VersionedSaveContext, byte[]>> Save = new Dictionary<string, Func<VersionedSaveContext, byte[]>>(StringComparer.OrdinalIgnoreCase);
        internal readonly Dictionary<string, Action<byte[]>> Load = new Dictionary<string, Action<byte[]>>(StringComparer.OrdinalIgnoreCase);
        internal readonly List<string> Diagnostics = new List<string>();
        internal readonly VersionedSaveDataHandle Handle;
        internal readonly CriticalSaveParticipant Participant;
        private readonly VersionedSavePreparedSource storagePrepared;
        private readonly Storage storage;
        private NativeStorageProductionSave frozen;
        internal string LastRefusal;

        internal Records(MediumSharedStore store, Storage storage)
        {
            this.storage = storage;
            Registry = new VersionedSaveDataRegistry((id, save, load) =>
            {
                if (Save.ContainsKey(id)) return false;
                Save.Add(id, save); Load.Add(id, load); return true;
            }, Diagnostics.Add, Diagnostics.Add);
            // Exactly the registration MediumSharedBoot.Start makes (MediumSharedBoot.cs).
            var registration = new VersionedSaveDataRegistration(Storage.Owner, MediumArchive.RecordId, MediumArchive.RecordVersion,
                MediumArchive.RecordVersion, new[] { MediumArchive.SharedEntry, MediumArchive.LegacyEntry, MediumArchive.Marker },
                store.Capture, store.Loaded)
            {
                Prepared = store.Prepared, LegacyReader = MediumSharedStore.ReadLegacy,
                Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true
            };
            Need(Registry.TryRegister(registration, out Handle, out string reason), reason);
            var options = new CriticalSaveOptions(MediumArchive.Marker, MediumArchive.RecordVersion, store.PrepareSave, store.ReleaseSave)
            { RequiresNativeStorage = true };
            Need(Registry.TryEnrollCriticalParticipant(Storage.Owner, Handle, options, out Participant, out reason), reason);
            var storageRegistration = new VersionedSaveDataRegistration(StorageOwner, NativeStorageProductionSave.RecordIdentifier,
                3, 1, new[] { "ledger", "stores", NativeStorageProductionSave.CriticalMarkerEntry },
                writer => { frozen.Write(writer); return true; }, ignored => { })
            {
                Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true,
                Prepared = load => Need(storagePrepared.TryGetCurrent(load, out _, out string why), why)
            };
            Need(Registry.TryRegister(storageRegistration, out VersionedSaveDataHandle storageHandle, out reason), reason);
            Need(Registry.TryTrackPreparedSource(StorageOwner, storageHandle, out storagePrepared, out reason), reason);
            Need(Registry.TryEnrollCriticalSource(storagePrepared, NativeStorageProductionSave.CriticalMarkerEntry, 3,
                out VersionedSaveCriticalSource storageEnrollment, out reason), reason);
            Need(Registry.TryJoinNativeStorageCriticalSource(storageEnrollment, out reason), reason);
            var atomic = new VersionedSaveDataRegistration("fixture.atomic-owner", AtomicId, 1, 1, new[] { "value" },
                writer => { writer.Write("value", new byte[] { 23 }); return true; }, ignored => { })
            { Scope = VersionedSaveScope.SaveGamesAndMaps, SimulationRelevant = true, RequireAtomicWrite = true };
            Need(Registry.TryRegister(atomic, out _, out reason), reason);
            storage.Handle = Handle; storage.Participant = Participant;
        }

        // One archive load: BeginLoad, the Extender's per-identifier deliveries, PrepareLoad, EndLoad.
        internal void LoadArchive(string file, IDictionary<string, byte[]> archive)
        {
            Registry.BeginLoad(VersionedSaveLoadSource.SaveGame, file, storage.Missions.Current.SessionId);
            if (archive != null) foreach (var record in archive) if (record.Value != null) Load[record.Key](record.Value);
            Registry.PrepareLoad();
            Registry.EndLoad();
        }

        // One protected save through the real critical writer frame (participant preparation, owned
        // pre-capture, atomic snapshot and the factory capture). Returns null when preparation refuses.
        internal Dictionary<string, byte[]> SaveArchive(string file)
        {
            var context = new VersionedSaveContext(true, false, file);
            lock (storage.Gate)
            {
                frozen = new NativeStorageProductionSave(storage.State, storage.NativeWorld, true);
                LastRefusal = null;
                // The real writer refuses the whole protected save here when a joined source cannot be certified.
                try { Registry.RequireCriticalWriterReady(); }
                catch (InvalidOperationException refused) { LastRefusal = refused.Message; return null; }
                var preparation = Registry.BeginParticipantPreparation(context);
                Need(preparation != null, "participant preparation was not published");
                try
                {
                    if (!preparation.Prepare()) { LastRefusal = "participant preparation refused"; return null; }
                    preparation.RequireCurrent();
                    using (var frame = Registry.BeginCriticalWriterFrame(context))
                    {
                        frame.CompleteOwnedPreparation();
                        frame.PrepareOwnedCapture(context);
                        var atomic = Registry.BeginAtomicSave(context);
                        try
                        {
                            frame.Capture(context);
                            var archive = new Dictionary<string, byte[]>(StringComparer.OrdinalIgnoreCase)
                            {
                                [MediumArchive.RecordId] = Save[MediumArchive.RecordId](context),
                                [NativeStorageProductionSave.RecordIdentifier] = Save[NativeStorageProductionSave.RecordIdentifier](context),
                                [AtomicId] = Save[AtomicId](context),
                            };
                            VersionedSaveDataRegistry.RequireAtomicDelivered(atomic);
                            Need(frame.TryGetWrittenCapture(out _, out string reason), reason);
                            Need(VersionedSaveFactoryFrame.Current != null, "the critical frame is open during capture");
                            return archive;
                        }
                        finally { Registry.EndAtomicSave(atomic); }
                    }
                }
                finally { preparation.Dispose(); }
            }
        }

        // The storage record restored as APIShared restores it (NativeStorageState.TryRestore).
        internal static NativeStorageState RestoreStorage(byte[] record, NativeStorageState registrationsFrom)
        {
            var decoded = VersionedSaveRecordCodec.Decode(record, 3);
            Need(decoded.Status == VersionedSaveRecordCodec.DecodeStatus.Valid, "storage record decodes");
            byte[] ledger = null, stores = null;
            Need(decoded.Entries.TryGet("ledger", out ledger) && decoded.Entries.TryGet("stores", out stores), "storage record entries");
            Need(NativeStorageState.TryRestore(registrationsFrom.GetRegistrations(), ledger, stores, out NativeStorageState state, out string reason), reason);
            return state;
        }

        private static void Need(bool value, string message) { if (!value) throw new InvalidOperationException(message); }
    }
}
