#nullable disable
using StrongholdStaticPreview;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

// These cases call the production store linked by the maintained Garrison project.
// The V1 header/row encoding and proposed 8 MiB record budget are the contracts
// under test; no dictionary fields, native building slots or native calls are used.
internal static class RuinsCodecChecks
{
    private const int Magic = 0x425A5253, Version = 1;
    private const int HeaderBytes = 12, RowBytes = 8, MaximumBytes = 8 * 1024 * 1024;
    private const int MaximumRows = (MaximumBytes - HeaderBytes) / RowBytes;

    internal static IEnumerable<(string Name, Action Body)> Cases()
    {
        yield return ("RuinsCodec.LegacyV1RecordsRoundTrip", LegacyV1RecordsRoundTrip);
        yield return ("RuinsCodec.HistoryBeyondLiveBuildingLimit", HistoryBeyondLiveBuildingLimit);
        yield return ("RuinsCodec.RejectedLoadPreservesStore", RejectedLoadPreservesStore);
        yield return ("RuinsCodec.RejectedAndIdempotentAdd", RejectedAndIdempotentAdd);
        yield return ("RuinsCodec.ByteBudgetBoundary", ByteBudgetBoundary);
    }

    private static void Check(bool condition, string message)
    { if (!condition) throw new InvalidOperationException(message); }

    private static void Throws<T>(Action action, string message) where T : Exception
    {
        try { action(); }
        catch (T) { return; }
        throw new InvalidOperationException(message);
    }

    private static byte[] Record(params (int GlobalId, int Variant)[] rows)
    {
        using var stream = new MemoryStream();
        using var writer = new BinaryWriter(stream);
        writer.Write(Magic); writer.Write(Version); writer.Write(rows.Length);
        foreach (var row in rows) { writer.Write(row.GlobalId); writer.Write(row.Variant); }
        return stream.ToArray();
    }

    private static byte[] HistoryRecord(int count)
    {
        // One bounded wire input, not a second store or a million tuple objects.
        byte[] data = new byte[checked(HeaderBytes + count * RowBytes)];
        using var stream = new MemoryStream(data, true);
        using var writer = new BinaryWriter(stream);
        writer.Write(Magic); writer.Write(Version); writer.Write(count);
        for (int id = 1; id <= count; id++) { writer.Write(id); writer.Write(0); }
        return data;
    }

    private static byte[] WithInt32(byte[] data, int offset, int value)
    {
        byte[] changed = (byte[])data.Clone();
        using var stream = new MemoryStream(changed, true);
        stream.Position = offset;
        using var writer = new BinaryWriter(stream);
        writer.Write(value);
        return changed;
    }

    private static int SavedCount(byte[] data)
    {
        using var stream = new MemoryStream(data, false);
        using var reader = new BinaryReader(stream);
        Check(reader.ReadInt32() == Magic && reader.ReadInt32() == Version, "Save must retain the legacy V1 header.");
        int count = reader.ReadInt32();
        Check(count >= 0 && data.Length == HeaderBytes + (long)count * RowBytes,
            "The serialized count must account for every complete row and no trailing bytes.");
        return count;
    }

    private static void SameSnapshot(byte[] before, RuinsIdentityStore store, string message)
    { Check(before.SequenceEqual(store.Save()), message); }

    private static void LegacyV1RecordsRoundTrip()
    {
        foreach (int count in new[] { 0, 1, 4000 })
        {
            var store = new RuinsIdentityStore();
            store.Add(int.MaxValue, 0);
            store.Load(HistoryRecord(count));
            Check(!store.TryGet(int.MaxValue, out _), "A successful legacy load must replace the previous store.");
            for (int id = 1; id <= count; id++)
                Check(store.TryGet(id, out int variant) && variant == 0, "A legacy identity or variant was lost.");
            byte[] saved = store.Save();
            Check(SavedCount(saved) == count, "Legacy row count changed on save.");
            var restored = new RuinsIdentityStore(); restored.Load(saved);
            Check(SavedCount(restored.Save()) == count, "A legacy resave must remain readable.");
            for (int id = 1; id <= count; id++)
                Check(restored.TryGet(id, out int variant) && variant == 0, "A legacy resave lost an identity.");
        }
    }

    private static void HistoryBeyondLiveBuildingLimit()
    {
        var store = new RuinsIdentityStore();
        for (int id = 1; id <= 4001; id++) store.Add(id, (id - 1) % BuildingPreviewCatalog.Entries.Length);
        byte[] saved = store.Save();
        Check(SavedCount(saved) == 4001, "Historical identities must not be silently pruned to live building capacity.");
        var restored = new RuinsIdentityStore(); restored.Load(saved);
        for (int id = 1; id <= 4001; id++)
            Check(restored.TryGet(id, out int variant) && variant == (id - 1) % BuildingPreviewCatalog.Entries.Length,
                "A store must reload the historical identities it accepted and saved.");
        Check(SavedCount(restored.Save()) == 4001, "Reload/resave changed historical identity count.");
    }

    private static void RejectedLoadPreservesStore()
    {
        var store = new RuinsIdentityStore(); store.Add(9001, 0); store.Add(int.MaxValue, 1);
        byte[] before = store.Save();
        byte[] valid = Record((11, 0));
        Throws<ArgumentNullException>(() => store.Load(null), "Null input must reject.");
        SameSnapshot(before, store, "Null load changed the prior store.");
        foreach (int length in new[] { 0, 4, 8, 11 })
        {
            Throws<EndOfStreamException>(() => store.Load(valid.Take(length).ToArray()), "A truncated header must reject.");
            SameSnapshot(before, store, "Truncated-header load changed the prior store.");
        }
        var invalid = new[] {
            WithInt32(valid, 0, 0), WithInt32(valid, 4, 2), WithInt32(valid, 8, -1),
            WithInt32(valid, 8, int.MaxValue), WithInt32(valid, 8, 2),
            valid.Concat(new byte[] { 0 }).ToArray(), valid.Take(valid.Length - 1).ToArray(),
            Record((0, 0)), Record((-1, 0)), Record((11, -1)),
            Record((11, BuildingPreviewCatalog.Entries.Length)), Record((11, 0), (11, 0))
        };
        foreach (byte[] data in invalid)
        {
            Throws<InvalidDataException>(() => store.Load(data), "Invalid V1 identities, framing or duplicate rows must reject.");
            SameSnapshot(before, store, "Rejected record changed the prior store.");
        }
        // This is a structurally complete V1 record one row beyond the byte budget.
        // Its roughly 8 MiB input is temporary; the live seed stays only two rows.
        Throws<InvalidDataException>(() => store.Load(HistoryRecord(MaximumRows + 1)), "An over-budget record must reject.");
        SameSnapshot(before, store, "Over-budget load changed the prior store.");
    }

    private static void RejectedAndIdempotentAdd()
    {
        var store = new RuinsIdentityStore(); store.Add(41, 0);
        byte[] before = store.Save();
        foreach (int id in new[] { 0, -1 })
            Throws<ArgumentOutOfRangeException>(() => store.Add(id, 0), "A nonpositive identity must reject.");
        foreach (int variant in new[] { -1, BuildingPreviewCatalog.Entries.Length })
            Throws<ArgumentOutOfRangeException>(() => store.Add(42, variant), "An invalid variant must reject.");
        Throws<InvalidOperationException>(() => store.Add(41, 1), "A conflicting identity must reject.");
        store.Add(41, 0); store.Add(41, 0);
        SameSnapshot(before, store, "Rejected additions or same-ID retries changed the serialized store.");
        Check(!store.TryGet(42, out _) && SavedCount(store.Save()) == 1, "A rejected or repeated Add must not create another row.");
    }

    private static void ByteBudgetBoundary()
    {
        byte[] input = HistoryRecord(MaximumRows);
        Check(input.Length <= MaximumBytes && input.Length + RowBytes > MaximumBytes,
            "The fixture must select the last complete V1 row that fits the declared byte budget.");
        var store = new RuinsIdentityStore(); store.Load(input);
        byte[] before = store.Save();
        Check(before.Length == input.Length && SavedCount(before) == MaximumRows,
            "The maximum admitted history must save within its exact byte budget.");
        Check(store.TryGet(1, out int first) && first == 0 && store.TryGet(MaximumRows, out int last) && last == 0,
            "Boundary input endpoints must remain readable.");
        store.Add(1, 0); // An existing identical row requires no additional bytes.
        Throws<InvalidOperationException>(() => store.Add(MaximumRows + 1, 0), "Add beyond the byte budget must reject.");
        Check(!store.TryGet(MaximumRows + 1, out _), "Over-budget Add published a row.");
        SameSnapshot(before, store, "Over-budget Add or an idempotent boundary retry changed the store.");
    }

}
