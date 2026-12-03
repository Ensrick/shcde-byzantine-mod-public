using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using ByzantineArmorerUI;

// Stage B2b: the record a private process reads (raw MED2 or the APIShared envelope around MED2 schema 2)
// and its load decisions. The envelope bytes are built here to the documented layout; the controller
// checks additionally feed records written by APIShared's real codec and registry through the same reader.
internal static class ArchiveChecks
{
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }

    internal static void Run()
    {
        var random = new Random(20261127);
        for (int round = 0; round < 200; round++)
        {
            var state = RandomState(random);
            byte[] legacy = state.Save();
            byte[] payload = state.SaveShared(state.Racks.Values);
            byte[] envelope = Envelope(2, 2, new SortedDictionary<string, byte[]>(StringComparer.Ordinal)
                { { "med2", payload }, { "shared-storage-v2", new byte[] { 1, 2, 3 } } });
            Check(MediumArchive.Peek(legacy) == MediumState.RecordKind.Legacy, "raw MED2 schema 1 is legacy");
            Check(MediumArchive.Peek(envelope) == MediumState.RecordKind.Shared, "envelope with a schema 2 med2 entry is shared");
            Check(MediumArchive.SharedPayload(envelope).SequenceEqual(payload), "payload extracted exactly");
            Check(MediumState.LegacyFromShared(MediumArchive.SharedPayload(envelope)).SequenceEqual(legacy), "shadow restores the legacy bytes");

            // Private process, incapable APIShared: the shadow becomes private stock, byte-equal.
            var restored = new MediumState();
            var r = MediumPrivateLoad.Load(restored, envelope, round % 2 == 0, false, false);
            Check(r.Decision.Owner == MediumStockOwner.Private && r.Decision.Action == MediumLoadAction.RestoreShadow && r.KeptRecord == null,
                "incapable private process restores the shadow");
            Check(restored.Save().SequenceEqual(legacy) && r.Source == MediumArchive.Sha256(payload), "restored private record equals the legacy bytes");
            // Private process, capable APIShared (flag off or not ready): passive, record kept unchanged.
            foreach (bool flag in new[] { false, true })
            {
                var passive = new MediumState(); passive.Load(legacy);
                var p = MediumPrivateLoad.Load(passive, envelope, flag, true, false);
                Check(p.Decision.Owner == MediumStockOwner.Passive && p.Decision.Warn && p.KeptRecord.SequenceEqual(envelope) &&
                    passive.Racks.Count == 0 && passive.Batches.Count == 0, "capable private process keeps a shared world passive");
                Check(p.Decision.Reason == (flag ? "shared-world-apishared-not-ready" : "shared-world-flag-off"), "passive reason " + p.Decision.Reason);
            }
            // Legacy and empty records are loaded exactly as 0.2.5 loads them.
            var plain = new MediumState(); plain.Load(new MediumState().Save());
            var l = MediumPrivateLoad.Load(plain, legacy, false, true, false);
            Check(l.Decision.Owner == MediumStockOwner.Private && l.KeptRecord == null && plain.Save().SequenceEqual(legacy), "legacy loads unchanged");
            var n = MediumPrivateLoad.Load(plain, null, false, true, false);
            Check(n.Record == MediumState.RecordKind.None && plain.Racks.Count == 0 && plain.Batches.Count == 0, "no record clears the world");
        }
        // Malformed envelopes: never shared, and a private load keeps the 0.2.5 failure (throws, world cleared).
        var seed = RandomState(new Random(7));
        byte[] good = Envelope(2, 2, new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { { "med2", seed.SaveShared(seed.Racks.Values) } });
        var bad = new List<byte[]>
        {
            Flip(good, 40), Flip(good, 28), Flip(good, 6), good.Take(good.Length - 1).ToArray(), good.Concat(new byte[] { 0 }).ToArray(),
            Envelope(2, 2, new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { { "other", new byte[] { 1 } } }),
            Envelope(2, 2, new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { { "med2", seed.Save() } }),
        };
        foreach (byte[] data in bad)
        {
            Check(MediumArchive.Peek(data) == MediumState.RecordKind.Unknown, "malformed envelope is unknown");
            var target = new MediumState(); target.Load(seed.Save());
            bool threw = false;
            try { MediumPrivateLoad.Load(target, data, false, false, false); } catch (InvalidDataException) { threw = true; }
            Check(threw && target.Racks.Count == 0 && target.Batches.Count == 0, "unknown record keeps the 0.2.5 parse failure");
        }
        // 0.2.7: a well-formed envelope whose minimum reader is newer than ours (3 > 2) is kept, never
        // overwritten or decoded, whatever its entries hold; the world stays passive (Codex ba79cb77).
        foreach (byte[] future in new[] {
            Envelope(3, 3, new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { { "med2", new byte[] { 1, 2, 3, 4, 5, 6, 7, 8, 9 } } }),
            Envelope(5, 3, new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { { "med2", seed.SaveShared(seed.Racks.Values) } }) })
        foreach (bool flag in new[] { false, true }) foreach (bool capable in new[] { false, true })
        {
            Check(MediumArchive.Peek(future, out int reader) == MediumState.RecordKind.Unknown && reader == 3, "a too-new envelope names its reader");
            var target = new MediumState(); target.Load(seed.Save());
            var kept = MediumPrivateLoad.Load(target, future, flag, capable, false);
            Check(kept.Decision.Owner == MediumStockOwner.Passive && kept.Decision.Reason == "medium-record-reader-3-required" &&
                kept.KeptRecord.SequenceEqual(future) && !ReferenceEquals(kept.KeptRecord, future) &&
                target.Racks.Count == 0 && target.Batches.Count == 0, "a too-new record stays passive with its exact bytes kept");
        }
        // A newer writer that still allows reader 2 stays readable.
        byte[] newerWriter = Envelope(4, 2, new SortedDictionary<string, byte[]>(StringComparer.Ordinal) { { "med2", seed.SaveShared(seed.Racks.Values) } });
        Check(MediumArchive.Peek(newerWriter, out int floor) == MediumState.RecordKind.Shared && floor == 0, "a newer writer at reader 2 is shared");
        // Private-process decisions per reason (B2a policy plus the not-ready case).
        Check(MediumPrivateLoad.Decide(true, true, false, MediumState.RecordKind.Legacy).Reason == "apishared-not-ready", "not ready reason");
        Check(MediumPrivateLoad.Decide(true, false, false, MediumState.RecordKind.Legacy).Reason == "apishared-incapable", "incapable reason");
        Check(MediumPrivateLoad.Decide(false, true, false, MediumState.RecordKind.None).Reason == "flag-off", "flag-off reason");
        Check(MediumPrivateLoad.Decide(true, true, true, MediumState.RecordKind.Legacy).Action == MediumLoadAction.ExportThenImport, "shared process switch");
        Console.WriteLine($"Medium archive and private-load checks passed: {checks}. Envelope layout of APIShared VersionedSaveRecordCodec v1.");
    }

    private static MediumState RandomState(Random random)
    {
        var state = new MediumState();
        int racks = random.Next(0, 40);
        for (int i = 0; i < racks; i++)
            state.Set(new RackSpace(random.Next(1, 3999), new ArmorerIdentity((uint)random.Next(1, int.MaxValue), (byte)random.Next(1, 9)), 0), random.Next(1, 51));
        int batches = random.Next(0, 12);
        for (int i = 0; i < batches; i++)
        {
            var phase = (BatchPhase)random.Next(1, 4);
            uint global = (uint)random.Next(1, int.MaxValue);
            if (state.Batches.ContainsKey(global)) continue;
            state.Batches.Add(global, new MediumBatch { WorkerSlot = random.Next(1, 9999), WorkerGlobal = global, WorkshopSlot = random.Next(1, 3999),
                Workshop = new ArmorerIdentity((uint)random.Next(1, int.MaxValue), (byte)random.Next(1, 9)), Phase = phase, Yield = random.Next(1, 11),
                Carried = phase == BatchPhase.Carrying ? random.Next(0, 101) : 0 });
        }
        return state;
    }

    // APIShared d2c9e9f src/Savegames/VersionedSaveRecordCodec.cs:7-21, written independently of the reader.
    internal static byte[] Envelope(int version, int minimum, SortedDictionary<string, byte[]> entries)
    {
        using (var body = new MemoryStream()) using (var w = new BinaryWriter(body))
        {
            foreach (var e in entries) { byte[] name = Encoding.UTF8.GetBytes(e.Key); w.Write((ushort)name.Length); w.Write(name); w.Write(e.Value.Length); w.Write(e.Value); }
            byte[] payload = body.ToArray();
            var data = new byte[32 + payload.Length];
            data[0] = (byte)'A'; data[1] = (byte)'P'; data[2] = (byte)'S'; data[3] = (byte)'V';
            BitConverter.GetBytes((ushort)1).CopyTo(data, 4); BitConverter.GetBytes((ushort)1).CopyTo(data, 6); BitConverter.GetBytes((ushort)32).CopyTo(data, 8);
            BitConverter.GetBytes(version).CopyTo(data, 12); BitConverter.GetBytes(minimum).CopyTo(data, 16);
            BitConverter.GetBytes(entries.Count).CopyTo(data, 20); BitConverter.GetBytes(payload.Length).CopyTo(data, 24);
            payload.CopyTo(data, 32);
            BitConverter.GetBytes(Crc(data)).CopyTo(data, 28);
            return data;
        }
    }
    private static uint Crc(byte[] data)
    {
        uint crc = 0xFFFFFFFFu;
        for (int i = 0; i < data.Length; i++)
        {
            if (i >= 28 && i < 32) continue;
            crc ^= data[i];
            for (int bit = 0; bit < 8; bit++) crc = (crc & 1) != 0 ? 0xEDB88320u ^ (crc >> 1) : crc >> 1;
        }
        return ~crc;
    }
    private static byte[] Flip(byte[] data, int offset) { var copy = (byte[])data.Clone(); copy[offset] ^= 0x40; return copy; }
}
