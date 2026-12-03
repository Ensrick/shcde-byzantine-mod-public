using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using APIShared.Economy;
using APIShared.Goods;
using APIShared.Savegames;
using ByzantineArmorerUI;

// Stage B2b controller checks (SHARED_STORAGE_DUAL_PATH.md). The production MediumSharedStore, MediumState,
// MediumArchive and MediumOwnerPolicy sources run against APIShared develop d2c9e9f's real NativeStorageState,
// exchange and batch engines, loss reconciliation, import, VersionedSaveDataRegistry, critical participant,
// NativeStorage critical source and record codec. Doubled: native Armory probes, gold cells, the engine
// monitor object and the Script Extender transport (Boundary.cs, Records.cs). No game, hook or file in it.
namespace MediumControllerChecks
{
    internal static unsafe class Program
    {
        private static int checks;
        private static string activeCase = "startup";
        private static string exportRoot;
        private static void Check(bool value, string message) { if (!value) throw new InvalidOperationException(message); checks++; }

        private static int Main()
        {
            exportRoot = Path.Combine(Path.GetTempPath(), "medium-b2b-checks-" + Guid.NewGuid().ToString("N"));
            try
            {
                foreach (var (name, run) in new (string, Action)[] {
                    ("LegacySharedLegacyRoundTrip", LegacySharedLegacyRoundTrip), ("NewWorldDepositAndShadow", NewWorldDepositAndShadow),
                    ("StoreLossAndCapture", StoreLossAndCapture), ("FailedExportStaysPassive", FailedExportStaysPassive),
                    ("UnprotectedSharedRecordStaysPassive", UnprotectedSharedRecordStaysPassive), ("ExactRetryAndFreshSequences", ExactRetryAndFreshSequences),
                    ("CheckpointRefusals", CheckpointRefusals), ("EnvelopeReaderMatchesCodec", EnvelopeReaderMatchesCodec) })
                {
                    activeCase = name; run();
                    Console.WriteLine("CASE " + name + " passed");
                }
                Console.WriteLine("Medium shared-storage controller checks passed: " + checks + ". Production MediumSharedStore over APIShared's real " +
                    "NativeStorage state/exchange/batch/import/reconcile and real registry/critical/atomic save callbacks; native probes, gold cells and transport doubled.");
                return 0;
            }
            catch (Exception error) { Console.Error.WriteLine(error); Console.WriteLine("FAIL " + activeCase + ": " + error.Message); return 1; }
            finally { try { if (Directory.Exists(exportRoot)) Directory.Delete(exportRoot, true); } catch { } }
        }

        private sealed class Fixture : IDisposable
        {
            internal readonly Storage Storage = new Storage();
            internal readonly Host Host;
            internal readonly MediumSharedStore Store;
            internal readonly Records Records;
            internal Fixture()
            {
                Host = new Host(Storage, Path.Combine(exportRoot, Guid.NewGuid().ToString("N")));
                Store = new MediumSharedStore(Host); Store.Bind(Storage); Store.Enable();
                Host.State.UseStore(Store);
                Records = new Records(Store, Storage);
            }
            internal RackSpace Rack(int slot)
            {
                NativeStorageProbe p = Storage.Stores[slot];
                return new RackSpace(slot, new ArmorerIdentity(p.GlobalId, (byte)p.PlayerId), p.NativeUsed);
            }
            internal List<RackSpace> Racks(int player) => Storage.Stores.Values.Where(p => p.IsLive && p.PlayerId == player).OrderBy(p => p.Slot).Select(p => Rack(p.Slot)).ToList();
            internal bool Activate() { lock (Storage.Gate) return Store.TryActivate(); }
            public void Dispose() => Storage.Dispose();
        }

        private static MediumState LegacyWorld()
        {
            var legacy = new MediumState();
            legacy.Set(new RackSpace(11, new ArmorerIdentity(5011, 1), 0), 20);
            legacy.Set(new RackSpace(12, new ArmorerIdentity(5012, 1), 0), 5);
            legacy.Set(new RackSpace(13, new ArmorerIdentity(5013, 2), 0), 7);
            foreach (BatchPhase phase in new[] { BatchPhase.Forging, BatchPhase.Ready, BatchPhase.Carrying })
            {
                uint global = phase == BatchPhase.Forging ? 1200u : phase == BatchPhase.Ready ? 1201u : 1202u;
                legacy.Batches.Add(global, new MediumBatch { WorkerSlot = (int)global - 1000, WorkerGlobal = global, WorkshopSlot = 30,
                    Workshop = new ArmorerIdentity(7030, 1), Phase = phase, Yield = 2, Carried = phase == BatchPhase.Carrying ? 7 : 0 });
            }
            return legacy;
        }
        private static void Armories(Storage s) { s.AddArmory(11, 5011, 1, 10); s.AddArmory(12, 5012, 1, 45); s.AddArmory(13, 5013, 2, 0); s.AddArmory(14, 5014, 1, 0); }

        // Same state, same racks, same gold, byte-equal MED2 for the two owners.
        private static void Same(Fixture f, MediumState priv, int privateGold, string step)
        {
            lock (f.Storage.Gate)
            {
                foreach (int slot in f.Storage.Stores.Keys.OrderBy(s => s))
                {
                    RackSpace rack = f.Rack(slot);
                    Check(priv.Count(rack) == f.Host.State.Count(rack), step + ": rack " + slot + " private " + priv.Count(rack) + " shared " + f.Host.State.Count(rack));
                    Check(priv.Free(rack) == f.Host.State.Free(rack), step + ": free " + slot);
                }
                for (byte owner = 1; owner <= 2; owner++) Check(priv.Total(owner) == f.Host.State.Total(owner), step + ": total player " + owner);
                Check(f.Storage.Gold[1] == privateGold, step + ": gold private " + privateGold + " native " + f.Storage.Gold[1]);
            }
        }

        private static void LegacySharedLegacyRoundTrip()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            MediumState legacy = LegacyWorld();
            byte[] original = legacy.Save();
            f.Records.LoadArchive("Legacy World.sav", new Dictionary<string, byte[]> { [MediumArchive.RecordId] = original });
            Check(f.Store.PendingReason == "legacy-world-switch" && f.Storage.ImportPrepares == 1 && !f.Storage.WorldReady, "a legacy MED2 world prepares one import");
            Check(File.ReadAllBytes(f.Store.ExportPath).SequenceEqual(original) && Path.GetFileName(f.Store.ExportPath).StartsWith("Legacy_World-", StringComparison.Ordinal),
                "the exact legacy bytes are exported before the switch");
            Check(f.Host.Count("sha256=" + MediumArchive.Sha256(original) + " verified=true") == 1, "export path and SHA-256 are logged once");
            Check(f.Host.State.Batches.Count == 3 && f.Host.State.Racks.Count == 0, "batches stay private, racks leave the private store");
            Check(f.Host.Count("owner=shared reason=legacy-world-switch action=ExportThenImport") == 1, "one profile line names the owner and reason");
            Check(!f.Storage.State.HasRows && f.Storage.ImportCommits == 0, "no shared stock exists before activation");
            Check(f.Store.TryActivate() == false, "activation needs the engine lock");
            Check(f.Activate() && f.Storage.ImportCommits == 1 && f.Storage.WorldReady, "activation commits the import once");
            Check(f.Host.Count("shadow=match rows=3") == 1, "the legacy racks equal the shared store after import");
            var twin = new MediumState(); twin.Load(original);
            f.Storage.Gold[1] = 1000; int gold = 1000;
            Same(f, twin, gold, "after import");

            // Save at once: the record's shadow restores the original legacy bytes exactly.
            var first = f.Records.SaveArchive("Legacy World.sav");
            Check(first != null, "the protected save accepts the activated world");
            byte[] record = first[MediumArchive.RecordId];
            Check(MediumArchive.Peek(record) == MediumState.RecordKind.Shared, "the saved record is a shared envelope");
            Check(MediumState.LegacyFromShared(MediumArchive.SharedPayload(record)).SequenceEqual(original), "legacy -> shared -> legacy is byte-equal");
            var decoded = VersionedSaveRecordCodec.Decode(record, MediumArchive.RecordVersion);
            Check(decoded.Status == VersionedSaveRecordCodec.DecodeStatus.Valid && decoded.RecordVersion == 2 && decoded.MinimumReaderVersion == 2 &&
                decoded.Entries.TryGet(MediumArchive.SharedEntry, out byte[] payload) && payload.SequenceEqual(MediumArchive.SharedPayload(record)) &&
                decoded.Entries.Contains(MediumArchive.Marker) && !decoded.Entries.Contains(MediumArchive.LegacyEntry),
                "APIShared's codec reads the same med2 payload plus the framework's protection marker");

            // The same production, recruitment and market sequence on both owners.
            MediumBatch privateCarrier = twin.Batches[1202], sharedCarrier = f.Host.State.Batches[1202];
            lock (f.Storage.Gate)
            {
                Check(twin.Deposit(privateCarrier, f.Rack(11)) && f.Host.State.Deposit(sharedCarrier, f.Rack(11)) &&
                    privateCarrier.Carried == 6 && sharedCarrier.Carried == 6, "a delivery deposits one suit on both paths");
                Check(twin.Consume(1, f.Racks(1)) && f.Host.State.Consume(1, f.Racks(1)), "recruitment debits one suit on both paths");
            }
            Same(f, twin, gold, "deposit and recruitment");
            void Trade(bool buy, int quantity, int price, bool expected)
            {
                lock (f.Storage.Gate)
                {
                    int sharedGold = f.Storage.Gold[1];
                    bool p = twin.Trade(1, buy, quantity, price, ref gold, f.Racks(1), out string pm);
                    bool s = f.Host.State.Trade(1, buy, quantity, price, ref sharedGold, f.Racks(1), out string sm);
                    Check(p == expected && s == expected && (!expected || sharedGold == f.Storage.Gold[1]) && pm == sm,
                        (buy ? "buy " : "sell ") + quantity + ": private " + p + " '" + pm + "' shared " + s + " '" + sm + "'");
                }
                Same(f, twin, gold, (buy ? "buy " : "sell ") + quantity);
            }
            Trade(true, 7, 30, true); Trade(false, 3, 15, true); Trade(true, 25, 30, true);   // spills into slot 14
            Trade(true, 100, 30, false); Trade(false, 100, 15, false);
            gold = 10; f.Storage.Gold[1] = 10; Trade(true, 1, 30, false);
            Check(f.Storage.Batches == 3, "each accepted trade is one NativeStorage batch with its gold delta");

            var second = f.Records.SaveArchive("Legacy World.sav");
            Check(second != null, "the second protected save is accepted");
            byte[] traded = second[MediumArchive.RecordId];
            Check(MediumState.LegacyFromShared(MediumArchive.SharedPayload(traded)).SequenceEqual(twin.Save()),
                "the shadow after trades equals the private economy's MED2 record byte for byte");

            // Downgrade: a private process without a capable APIShared restores the shadow losslessly.
            var down = new MediumState();
            var restored = MediumPrivateLoad.Load(down, traded, true, false, false);
            Check(restored.Decision.Action == MediumLoadAction.RestoreShadow && down.Save().SequenceEqual(twin.Save()) &&
                restored.Decision.Reason == "shared-world-apishared-incapable", "downgrade restores racks and batches exactly");
            // Flag off with a capable APIShared: passive, the record saved back unchanged.
            var off = new MediumState();
            var kept = MediumPrivateLoad.Load(off, traded, false, true, false);
            Check(kept.Decision.Owner == MediumStockOwner.Passive && kept.KeptRecord.SequenceEqual(traded) && off.Racks.Count == 0, "flag off keeps the shared world passive");

            // Reload in a shared process: protected record, stock from APIShared's own saved state, no re-import.
            f.Storage.NewWorld(Records.RestoreStorage(second[NativeStorageProductionSave.RecordIdentifier], f.Storage.State));
            f.Records.LoadArchive("Legacy World.sav", second);
            Check(f.Store.PendingReason == "shared-world" && f.Storage.ImportPrepares == 1, "a protected shared record never imports again");
            Check(f.Activate() && f.Host.Count("shadow=match") == 2, "the reloaded shadow matches the restored shared store");
            Same(f, twin, gold, "after shared reload");
            Check(f.Records.Diagnostics.Count == 0, "no registry diagnostics: " + string.Join(" | ", f.Records.Diagnostics));
        }

        private static void NewWorldDepositAndShadow()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            f.Records.LoadArchive("new.sav", null);
            Check(f.Store.PendingReason == "new-world" && f.Host.Count("owner=shared reason=new-world") == 1, "a world without a record is a new shared world");
            Check(f.Activate() && f.Storage.ImportPrepares == 0, "a new world activates without import");
            var twin = new MediumState();
            var batch = new MediumBatch { WorkerSlot = 300, WorkerGlobal = 9300, WorkshopSlot = 30, Workshop = new ArmorerIdentity(7030, 1), Phase = BatchPhase.Carrying, Yield = 2, Carried = 3 };
            f.Host.State.Batches.Add(batch.WorkerGlobal, batch);
            var privateBatch = new MediumBatch { WorkerSlot = 300, WorkerGlobal = 9300, WorkshopSlot = 30, Workshop = new ArmorerIdentity(7030, 1), Phase = BatchPhase.Carrying, Yield = 2, Carried = 3 };
            twin.Batches.Add(privateBatch.WorkerGlobal, privateBatch);
            lock (f.Storage.Gate)
                for (int i = 0; i < 3; i++) Check(f.Host.State.Deposit(batch, f.Rack(14)) && twin.Deposit(privateBatch, f.Rack(14)), "deposit " + i);
            Same(f, twin, 0, "new world deposits");
            var saved = f.Records.SaveArchive("new.sav");
            Check(saved != null && MediumState.LegacyFromShared(MediumArchive.SharedPayload(saved[MediumArchive.RecordId])).SequenceEqual(twin.Save()),
                "a new shared world's shadow equals the private record");
            // Rack 12 is 45 native + 5 virtual: full for natives and Medium alike.
            f.Storage.AddArmory(15, 5015, 1, 50);
            lock (f.Storage.Gate) Check(f.Host.State.Free(f.Rack(15)) == 0 && !f.Host.State.Store.TryChange(f.Rack(15), 1), "a full Armory refuses a deposit");
        }

        private static void StoreLossAndCapture()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            f.Records.LoadArchive("loss.sav", new Dictionary<string, byte[]> { [MediumArchive.RecordId] = LegacyWorld().Save() });
            Check(f.Activate(), "activation");
            f.Storage.Stores.Remove(12);           // Armory 12 destroyed: its 5 suits are lost (native rule)
            f.Storage.Capture(13, 1);             // Armory 13 captured by player 1: player 2's 7 suits are lost
            lock (f.Storage.Gate)
            {
                Check(f.Host.State.Store.TryChange(f.Rack(11), 1), "a later exchange runs APIShared's loss reconciliation first");
                Check(f.Host.State.Total(1) == 21 && f.Host.State.Total(2) == 0 && f.Host.State.Count(f.Rack(13)) == 0, "lost and captured stock leaves the ledger");
            }
            var saved = f.Records.SaveArchive("loss.sav");
            var shadow = new MediumState(); shadow.Load(MediumState.LegacyFromShared(MediumArchive.SharedPayload(saved[MediumArchive.RecordId])));
            Check(shadow.Racks.Count == 1 && shadow.Racks[11].Count == 21, "the shadow holds only surviving racks");
        }

        private static void FailedExportStaysPassive()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            Directory.CreateDirectory(Path.GetDirectoryName(f.Host.ExportDirectory));
            File.WriteAllBytes(f.Host.ExportDirectory, new byte[] { 1 }); // the export folder cannot be created
            byte[] original = LegacyWorld().Save();
            f.Records.LoadArchive("blocked.sav", new Dictionary<string, byte[]> { [MediumArchive.RecordId] = original });
            Check(f.Store.Passive && f.Storage.ImportPrepares == 0 && f.Records.Handle.KeepsLoadedRecord, "a failed export prepares no import and keeps the record");
            Check(f.Host.Count("owner=passive") == 1 && f.Host.Count("not taken") == 1, "one passive profile line and one warning");
            Check(!f.Activate(), "a passive world never activates");
            lock (f.Storage.Gate) Check(f.Host.State.Total(1) == 0 && !f.Host.State.Store.TryChange(f.Rack(11), 1), "the economy is off for this world");
            var saved = f.Records.SaveArchive("blocked.sav");
            Check(saved == null || saved[MediumArchive.RecordId].SequenceEqual(original), "a save never replaces the kept legacy record");
            Console.WriteLine("  kept-record save: " + (saved == null ? "refused by APIShared's critical writer: " + f.Records.LastRefusal : "written back unchanged"));
        }

        private static void UnprotectedSharedRecordStaysPassive()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            var world = LegacyWorld();
            var entries = new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { [MediumArchive.SharedEntry] = world.SaveShared(world.Racks.Values) };
            byte[] forged = VersionedSaveRecordCodec.Encode(2, 2, entries);
            f.Records.LoadArchive("forged.sav", new Dictionary<string, byte[]> { [MediumArchive.RecordId] = forged });
            Check(f.Store.Passive && f.Records.Handle.KeepsLoadedRecord && f.Storage.ImportPrepares == 0 && !f.Activate(),
                "a shared record without the framework's marker is neither imported nor trusted");
        }

        private static void ExactRetryAndFreshSequences()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            f.Records.LoadArchive("retry.sav", null);
            Check(f.Activate(), "activation");
            lock (f.Storage.Gate)
            {
                bool observed = f.Storage.TryObserve(14, out NativeStorageSnapshot snapshot, out _);
                bool sequenced = f.Storage.TryGetLastSequence(out long last, out _);
                Check(observed && sequenced, "observe");
                Check(f.Storage.TryExchange(snapshot, last + 1, 2, 0, out var first, out _) && first == GoodsTransactionStatus.Applied, "first exchange");
                Check(f.Storage.TryExchange(snapshot, last + 1, 2, 0, out var again, out _) && again == GoodsTransactionStatus.AlreadyApplied &&
                    f.Host.State.Count(f.Rack(14)) == 2, "an exact retry of a single-store exchange returns AlreadyApplied and moves nothing");
                Check(f.Host.State.Store.TryChange(f.Rack(14), 1) && f.Host.State.Store.TryChange(f.Rack(14), 1) && f.Host.State.Count(f.Rack(14)) == 4,
                    "two store changes");
                bool read = f.Storage.TryGetLastSequence(out long now, out _);
                Check(read && now == last + 3, "the store allocates a fresh sequence per change");
            }
        }

        private static void CheckpointRefusals()
        {
            using var f = new Fixture();
            Armories(f.Storage);
            f.Records.LoadArchive("refuse.sav", null);
            Check(f.Records.SaveArchive("refuse.sav") != null, "the activated new world saves (activation inside preparation)");
            f.Host.InWorkerFrame = true;
            Check(f.Records.SaveArchive("refuse.sav") == null, "a save inside a native worker frame is refused");
            f.Host.InWorkerFrame = false;
            f.Store.Dispose();
            Check(f.Records.SaveArchive("refuse.sav") == null && f.Host.Count("suspended") == 1, "a suspended store refuses protected saves");
        }

        private static void PrivateEnvelopeReaderFloor()
        {
            var state = LegacyWorld();
            byte[] legacy = state.Save();
            byte[] shadow = state.SaveShared(state.Racks.Values);
            var shadowEntries = new SortedDictionary<string, byte[]>(StringComparer.Ordinal)
            {
                [MediumArchive.SharedEntry] = shadow,
                ["future-opaque"] = new byte[] { 7, 9, 11 }
            };
            var retired = new byte[32 + legacy.Length];
            retired[0] = 42;
            Buffer.BlockCopy(legacy, 0, retired, 32, legacy.Length);
            var retiredEntries = new SortedDictionary<string, byte[]>(StringComparer.Ordinal)
            {
                [MediumArchive.Marker] = new byte[32],
                ["retired-private-med2"] = retired
            };

            foreach (var entries in new[] { shadowEntries, retiredEntries })
            {
                byte[] encoded = VersionedSaveRecordCodec.Encode(3, 3, entries);
                Check(VersionedSaveRecordCodec.Decode(encoded, MediumArchive.RecordVersion).Status ==
                    VersionedSaveRecordCodec.DecodeStatus.TooNew, "The real codec refuses the higher reader floor.");
                foreach (bool flag in new[] { false, true })
                foreach (bool capable in new[] { false, true })
                {
                    state.LoadReplacingWorld(legacy);
                    var record = (byte[])encoded.Clone();
                    var result = MediumPrivateLoad.Load(state, record, flag, capable, false);
                    Check(result.RequiredReader == 3 && result.Decision.Owner == MediumStockOwner.Passive &&
                        result.Decision.Action == MediumLoadAction.None, "A newer envelope must stay passive regardless of capability.");
                    Check(state.Racks.Count == 0 && state.Batches.Count == 0,
                        "Neither a newer shadow nor the preceding world may contribute private stock or actors.");
                    Check(result.KeptRecord != null && !ReferenceEquals(record, result.KeptRecord) &&
                        result.KeptRecord.SequenceEqual(encoded) && record.SequenceEqual(encoded),
                        "Retained bytes must be an exact owned copy of the complete newer envelope.");
                }
                Check(!MediumArchive.TryReadEntries(encoded, out _, out _), "A newer record does not expose decoded entries.");
            }

            byte[] corrupt = VersionedSaveRecordCodec.Encode(3, 3, shadowEntries);
            corrupt[corrupt.Length - 1] ^= 1;
            state.LoadReplacingWorld(legacy);
            bool rejected = false;
            try { MediumPrivateLoad.Load(state, corrupt, false, false, false); }
            catch (InvalidDataException) { rejected = true; }
            Check(rejected && state.Racks.Count == 0 && state.Batches.Count == 0,
                "A corrupted envelope still follows the existing invalid-load behavior.");

            foreach (byte[] readable in new[] { legacy, shadow, VersionedSaveRecordCodec.Encode(2, 2, shadowEntries),
                VersionedSaveRecordCodec.Encode(4, 2, shadowEntries) })
            {
                var result = MediumPrivateLoad.Load(state, readable, false, false, false);
                Check(result.RequiredReader == 0 && result.KeptRecord == null && state.Save().SequenceEqual(legacy),
                    "Raw and readable envelope records retain their existing private stock and actor behavior.");
            }
        }

        private static void EnvelopeReaderMatchesCodec()
        {
            PrivateEnvelopeReaderFloor();
            var random = new Random(134);
            for (int i = 0; i < 200; i++)
            {
                var entries = new SortedDictionary<string, byte[]>(StringComparer.Ordinal);
                int n = random.Next(0, 6);
                for (int e = 0; e < n; e++)
                {
                    var value = new byte[random.Next(0, 300)]; random.NextBytes(value);
                    entries["entry-" + random.Next(0, 1000) + (e % 2 == 0 ? "-é" : "")] = value;
                }
                int version = random.Next(1, 5);
                byte[] record = VersionedSaveRecordCodec.Encode(version, random.Next(1, version + 1), entries);
                bool readable = VersionedSaveRecordCodec.Decode(record, MediumArchive.RecordVersion).Status ==
                    VersionedSaveRecordCodec.DecodeStatus.Valid;
                bool parsed = MediumArchive.TryReadEntries(record, out var read, out string detail);
                Check(parsed == readable, "Our private reader uses the same supported reader floor as the codec: " + detail);
                if (readable)
                    Check(read.Count == entries.Count && entries.All(e => read.TryGetValue(e.Key, out byte[] v) && v.SequenceEqual(e.Value)),
                        "Readable entry values equal the versioned codec.");
                var damaged = (byte[])record.Clone(); damaged[random.Next(0, damaged.Length)] ^= (byte)(1 << random.Next(0, 8));
                bool ours = MediumArchive.TryReadEntries(damaged, out _, out _);
                bool theirs = VersionedSaveRecordCodec.Decode(damaged, MediumArchive.RecordVersion).Status == VersionedSaveRecordCodec.DecodeStatus.Valid;
                Check(ours == theirs || !ours, "a damaged envelope APIShared rejects is never accepted by our reader");
            }
        }
    }
}
