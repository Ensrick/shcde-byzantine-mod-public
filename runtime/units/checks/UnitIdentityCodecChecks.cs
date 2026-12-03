using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using ByzantineUnits;

/// <summary>
/// Exercises the actual identity store and catalog through their public BCL-only surface. Wire
/// fixtures retain V1 ASCII fields; they do not model native unit capacity or save-archive commits.
/// </summary>
internal static class UnitIdentityCodecChecks
{
    private const int Magic = 0x4E555A42;
    private const int Budget = 8 * 1024 * 1024;

    internal sealed class Result
    {
        public int TotalCases;
        public readonly List<string> FailedNames = new List<string>();
    }

    internal static Result Check(Action<bool, string> report)
    {
        var result = new Result();
        Run(result, report, "UnitCodec.Historical100001RoundTrip", Historical100001RoundTrip);
        Run(result, report, "UnitCodec.OldReaderMaximumCatalogRowRoundTrip", OldReaderMaximumCatalogRowRoundTrip);
        Run(result, report, "UnitCodec.AllCatalogWireAndReferenceIdentity", AllCatalogWireAndReferenceIdentity);
        Run(result, report, "UnitCodec.MalformedLoadsPreserveStateAndAccounting", MalformedLoadsPreserveStateAndAccounting);
        Run(result, report, "UnitCodec.FullBudgetAccountingAndRefusal", FullBudgetAccountingAndRefusal);
        return result;
    }

    private static void Run(Result result, Action<bool, string> report, string name, Action check)
    {
        result.TotalCases++;
        try { check(); report(true, name); }
        catch (Exception ex)
        {
            result.FailedNames.Add(name);
            report(false, name + ": " + ex.GetType().Name + ": " + ex.Message);
        }
    }

    private static void Historical100001RoundTrip()
    {
        UnitVariant variant = Find("byzantine:vanguard");
        var source = new UnitIdentities();
        for (int global = 1; global <= 100001; global++)
            Require(source.Add(global, variant), "Actual Add refused a distinct historical ID.");
        byte[] saved = source.Save();
        var loaded = new UnitIdentities();
        loaded.Load(saved);
        Require(loaded.Count == 100001, "A valid history above the old count cap was lost.");
        for (int global = 1; global <= 100001; global++)
            Require(loaded.TryGet(global, out UnitVariant actual) && ReferenceEquals(actual, variant),
                "Historical identity or catalog reference changed.");
        Require(saved.SequenceEqual(loaded.Save()), "Historical round trip changed V1 bytes.");
    }

    private static void OldReaderMaximumCatalogRowRoundTrip()
    {
        // An old-readable record can have 100,000 rows. Its largest actual catalog row must still
        // fit the new byte budget; this uses real immutable catalog strings rather than 64+64 fakes.
        UnitVariant longest = UnitCatalog.Variants.OrderByDescending(WireLength).First();
        byte[] payload = RepeatedPayload(100000, longest);
        Require(payload.Length <= Budget, "The byte policy excludes old-readable catalog histories.");
        var loaded = new UnitIdentities();
        loaded.Load(payload);
        Require(loaded.Count == 100000 && payload.SequenceEqual(loaded.Save()),
            "The old count boundary no longer round trips exactly.");
        for (int global = 1; global <= 100000; global++)
            Require(loaded.TryGet(global, out UnitVariant actual) && ReferenceEquals(actual, longest),
                "An old-readable row no longer uses its exact catalog object.");
    }

    private static void AllCatalogWireAndReferenceIdentity()
    {
        var source = new UnitIdentities();
        var rows = new List<(int Global, string Key, string Loadout)>();
        for (int i = 0; i < UnitCatalog.Variants.Length; i++)
        {
            UnitVariant variant = UnitCatalog.Variants[i];
            int global = 1000 - i * 7;
            Require(source.Add(global, variant), "A catalog variant was refused.");
            rows.Add((global, variant.Key, variant.Loadout ?? ""));
        }
        byte[] expected = RowsPayload(rows.OrderBy(row => row.Global).ToArray());
        Require(source.Save().SequenceEqual(expected), "V1 ASCII fields or ascending global order changed.");
        var loaded = new UnitIdentities();
        loaded.Load(expected);
        for (int i = 0; i < UnitCatalog.Variants.Length; i++)
            Require(loaded.TryGet(1000 - i * 7, out UnitVariant actual) &&
                ReferenceEquals(actual, UnitCatalog.Variants[i]), "Load replaced the exact catalog reference.");
        Require(loaded.Count == UnitCatalog.Variants.Length, "Catalog rows were omitted.");
    }

    private static void MalformedLoadsPreserveStateAndAccounting()
    {
        UnitVariant variant = Find("byzantine:vanguard");
        var live = new UnitIdentities();
        live.Add(42, variant);
        byte[] before = live.Save();
        byte[] valid = RowsPayload((7, variant.Key, ""));
        var malformed = new List<byte[]>();
        for (int length = 0; length < valid.Length; length++)
            malformed.Add(valid.Take(length).ToArray());
        malformed.Add(valid.Concat(new byte[] { 0 }).ToArray());
        malformed.Add(Header(-1));
        malformed.Add(Header(100001)); // No rows: still infeasible, independent of the removed count cap.
        malformed.Add(Header(int.MaxValue));
        malformed.Add(RowsPayload((7, variant.Key, ""), (7, variant.Key, "")));
        malformed.Add(RowsPayload((0, variant.Key, "")));
        malformed.Add(RowsPayload((-7, variant.Key, "")));
        malformed.Add(RowsPayload((7, "byzantine:unknown", "")));
        malformed.Add(RowsPayload((7, "byzantine:varangian", "unknown")));
        malformed.Add(RowsPayload((7, variant.Key, "danish_axe")));
        byte[] wrongMagic = (byte[])valid.Clone(); wrongMagic[0] ^= 1; malformed.Add(wrongMagic);
        byte[] wrongVersion = (byte[])valid.Clone(); wrongVersion[4] = 2; malformed.Add(wrongVersion);
        byte[] highAscii = (byte[])valid.Clone(); highAscii[17] = 0x80; malformed.Add(highAscii);
        byte[] uppercase = (byte[])valid.Clone(); uppercase[17] = (byte)'B'; malformed.Add(uppercase);
        byte[] longText = (byte[])valid.Clone(); longText[16] = 65; malformed.Add(longText);
        byte[] emptyKey = (byte[])valid.Clone(); emptyKey[16] = 0; malformed.Add(emptyKey);
        malformed.Add(new byte[Budget + 1]);
        foreach (byte[] payload in malformed)
        {
            bool rejected = false;
            try { live.Load(payload); }
            catch (InvalidDataException) { rejected = true; }
            Require(rejected && live.Count == 1 && live.TryGet(42, out UnitVariant actual) &&
                ReferenceEquals(actual, variant) && before.SequenceEqual(live.Save()),
                "A malformed load changed live identities or their serialized accounting.");
        }
        Require(live.Add(43, variant), "Failed load changed subsequent Add admission.");
        Require(live.Save().Length == before.Length + WireLength(variant), "Failed load leaked byte charges.");
        Require(live.Remove(43) && before.SequenceEqual(live.Save()), "Failed load changed Remove accounting.");
    }

    private static void FullBudgetAccountingAndRefusal()
    {
        UnitVariant vanguard = Find("byzantine:vanguard");
        UnitVariant shield = Find("byzantine:varangian", UnitCatalog.SwordShield);
        UnitVariant fire = Find("byzantine:fire_siphoner");
        UnitVariant cataphract = Find("byzantine:cataphract");
        // Current real wire rows are 24, 37, 29 and 26 bytes. The first three substitutions
        // contribute 20 bytes above the Vanguard rows, filling the exact 8 MiB V1 record.
        const int count = 349524;
        byte[] payload = RepeatedPayload(count, vanguard, shield, fire, cataphract);
        Require(payload.Length == Budget, "The actual-catalog boundary fixture is not exactly 8 MiB.");
        var live = new UnitIdentities();
        live.Load(payload);
        Require(live.Count == count && payload.SequenceEqual(live.Save()), "The full-budget record did not round trip.");
        Require(!live.Add(4, vanguard) && payload.SequenceEqual(live.Save()),
            "Duplicate Add must remain idempotent even at the byte limit.");
        bool conflict = false;
        try { live.Add(4, cataphract); }
        catch (InvalidOperationException) { conflict = true; }
        Require(conflict && payload.SequenceEqual(live.Save()), "Conflicting Add changed a full record.");
        bool refused = false;
        try { live.Add(count + 1, vanguard); }
        catch (InvalidOperationException) { refused = true; }
        Require(refused && live.Count == count && !live.TryGet(count + 1, out _) &&
            payload.SequenceEqual(live.Save()), "Over-budget Add mutated the full record.");
        Require(live.Remove(4) && !live.Remove(4) && live.Count == count - 1 &&
            live.Save().Length == Budget - WireLength(vanguard), "Remove must release exactly one row charge.");
        Require(live.Add(4, vanguard) && payload.SequenceEqual(live.Save()),
            "Remove followed by re-add did not restore the exact original record.");
        live.Clear();
        Require(live.Count == 0 && Header(0).SequenceEqual(live.Save()), "Clear did not reset the header-only record.");
        Require(live.Add(1, shield) && live.Save().Length == 12 + WireLength(shield),
            "Clear left stale byte charges.");
    }

    private static UnitVariant Find(string key, string loadout = null)
    {
        Require(UnitCatalog.TryFind(key, loadout, out UnitVariant variant), "Required real catalog variant is absent.");
        return variant;
    }

    private static int WireLength(UnitVariant variant) => 6 + Encoding.ASCII.GetByteCount(variant.Key) +
        Encoding.ASCII.GetByteCount(variant.Loadout ?? "");

    private static byte[] RepeatedPayload(int count, UnitVariant repeated, params UnitVariant[] first)
    {
        int length = checked(12 + count * WireLength(repeated));
        foreach (UnitVariant variant in first) length = checked(length + WireLength(variant) - WireLength(repeated));
        byte[] payload = new byte[length];
        using (var stream = new MemoryStream(payload, true))
        using (var writer = new BinaryWriter(stream))
        {
            WriteHeader(writer, count);
            for (int i = 0; i < count; i++)
            {
                UnitVariant variant = i < first.Length ? first[i] : repeated;
                WriteRow(writer, i + 1, variant.Key, variant.Loadout ?? "");
            }
            writer.Flush();
            Require(stream.Position == payload.Length, "The wire fixture has incorrect framing.");
        }
        return payload;
    }

    private static byte[] RowsPayload(params (int Global, string Key, string Loadout)[] rows)
    {
        using (var stream = new MemoryStream())
        using (var writer = new BinaryWriter(stream))
        {
            WriteHeader(writer, rows.Length);
            foreach (var row in rows) WriteRow(writer, row.Global, row.Key, row.Loadout);
            writer.Flush();
            return stream.ToArray();
        }
    }

    private static byte[] Header(int count)
    {
        using (var stream = new MemoryStream())
        using (var writer = new BinaryWriter(stream))
        {
            WriteHeader(writer, count);
            writer.Flush();
            return stream.ToArray();
        }
    }

    private static void WriteHeader(BinaryWriter writer, int count)
    {
        writer.Write(Magic); writer.Write(1); writer.Write(count);
    }

    private static void WriteRow(BinaryWriter writer, int global, string key, string loadout)
    {
        byte[] keyBytes = Encoding.ASCII.GetBytes(key), loadoutBytes = Encoding.ASCII.GetBytes(loadout);
        writer.Write(global);
        writer.Write(checked((byte)keyBytes.Length)); writer.Write(keyBytes);
        writer.Write(checked((byte)loadoutBytes.Length)); writer.Write(loadoutBytes);
    }

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
}
