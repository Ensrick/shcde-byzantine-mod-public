// Source-linked production codec checks. The payload builders specify retained
// V1/V2 bytes; they do not implement an alternative live identity store.
using StrongholdStaticPreview;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

internal static class GarrisonIdentityCodecChecks
{
    private const int Magic = 0x4752524E, Budget = 8 * 1024 * 1024;
    private const int V2HeaderBytes = 16, FullBuildingCount = (Budget - V2HeaderBytes) / 4;

    internal static IEnumerable<(string Name, Action Body)> Cases()
    {
        yield return ("Identity.EmptyRoundTrip", Empty);
        yield return ("Identity.Building4000RoundTrip", () => Buildings(4000));
        yield return ("Identity.Building4001RoundTrip", () => Buildings(4001));
        yield return ("Identity.BuildingDuplicateAt4000IsIdempotent", Duplicate);
        yield return ("Identity.Unit100000RoundTrip", () => Units(100000));
        yield return ("Identity.Unit100001RoundTrip", () => Units(100001));
        yield return ("Identity.LegacyV1Retained", Legacy);
        yield return ("Identity.InvalidAndConflictingAddIsAtomic", InvalidAdd);
        yield return ("Identity.DuplicateBuildingLoadIsAtomic", () => BadLoad(DuplicateBuildingPayload()));
        yield return ("Identity.DuplicateUnitLoadIsAtomic", () => BadLoad(DuplicateUnitPayload()));
        yield return ("Identity.TruncationsAreAtomic", Truncations);
        yield return ("Identity.MalformedKeyAndMissingOriginAreAtomic", MalformedRecords);
        yield return ("Identity.ClearRemovesOnlyOwnedState", Clear);
        yield return ("Identity.OldAcceptedV2MaximumAndPositiveIds", OldAcceptedV2MaximumAndPositiveIds);
        yield return ("Identity.SourceUtf8ReplacementBehaviorIsPreserved", SourceUtf8ReplacementBehaviorIsPreserved);
        yield return ("Identity.ExactV2ByteBudgetCountsBothRowKinds", ExactV2ByteBudgetCountsBothRowKinds);
        yield return ("Identity.LegacyV1PromotionRetainsHeaderDebt", LegacyV1PromotionRetainsHeaderDebt);
        yield return ("Identity.OversizedAndImpossibleCountsPreserveStore", OversizedAndImpossibleCountsPreserveStore);
    }

    private static void Check(bool result, string message)
    { if (!result) throw new InvalidOperationException(message); }

    private static GarrisonIdentityStore Seed()
    {
        var store = new GarrisonIdentityStore();
        store.AddBuilding(17);
        store.AddUnit(29, "byzantine:vanguard", 17);
        return store;
    }

    private static void Empty()
    {
        byte[] bytes = new GarrisonIdentityStore().Save();
        var loaded = new GarrisonIdentityStore(); loaded.Load(bytes);
        Check(loaded.Save().SequenceEqual(bytes), "The empty state must round-trip.");
    }

    private static void Buildings(int count)
    {
        var store = new GarrisonIdentityStore();
        for (int i = 1; i <= count; i++) store.AddBuilding(i);
        byte[] bytes = store.Save();
        var loaded = new GarrisonIdentityStore(); loaded.Load(bytes);
        Check(Enumerable.Range(1, count).All(loaded.IsBuilding), "Every saved identity must survive load.");
    }

    private static void Duplicate()
    {
        var store = new GarrisonIdentityStore();
        for (int i = 1; i <= 4000; i++) store.AddBuilding(i);
        byte[] before = store.Save(); store.AddBuilding(4000);
        Check(store.Save().SequenceEqual(before), "An existing ID must not spend another state slot.");
        var loaded = new GarrisonIdentityStore(); loaded.Load(store.Save());
    }

    private static void Units(int count)
    {
        var store = new GarrisonIdentityStore(); store.AddBuilding(17);
        for (int i = 1; i <= count; i++) store.AddUnit(1000000 + i, "byzantine:vanguard", 17);
        byte[] bytes = store.Save();
        var loaded = new GarrisonIdentityStore(); loaded.Load(bytes);
        for (int i = 1; i <= count; i++)
            Check(loaded.TryGetUnit(1000000 + i, out string key, out int origin) && key == "byzantine:vanguard" && origin == 17,
                "Every historical unit identity must retain its exact origin.");
    }

    private static void Legacy()
    {
        using var stream = new MemoryStream(); using var writer = new BinaryWriter(stream);
        writer.Write(Magic); writer.Write(1); writer.Write(2); writer.Write(3); writer.Write(17);
        writer.Flush(); var store = new GarrisonIdentityStore(); store.Load(stream.ToArray());
        Check(store.IsBuilding(3) && store.IsBuilding(17) && !store.IsBuilding(4), "V1 building IDs remain readable.");
    }

    private static void InvalidAdd()
    {
        var store = Seed(); byte[] before = store.Save();
        foreach (Action action in new Action[] { () => store.AddBuilding(0), () => store.AddBuilding(-1),
            () => store.AddUnit(0, "byzantine:vanguard", 17), () => store.AddUnit(31, "", 17),
            () => store.AddUnit(31, new string('a', 65), 17), () => store.AddUnit(31, "byzantine:vanguard", 18),
            () => store.AddUnit(29, "byzantine:sentinel", 17) })
        {
            bool rejected = false; try { action(); } catch (ArgumentException) { rejected = true; }
            catch (InvalidOperationException) { rejected = true; }
            Check(rejected && store.Save().SequenceEqual(before), "Invalid addition must leave the current state unchanged.");
        }
    }

    private static byte[] Build(Action<BinaryWriter> write)
    {
        using var stream = new MemoryStream(); using var writer = new BinaryWriter(stream);
        write(writer); writer.Flush(); return stream.ToArray();
    }

    private static byte[] DuplicateBuildingPayload() => Build(w =>
    { Header(w, 2, 2); w.Write(17); w.Write(17); w.Write(0); });

    private static void Header(BinaryWriter writer, int version, int buildings)
    { writer.Write(Magic); writer.Write(version); writer.Write(buildings); }

    private static void Unit(BinaryWriter writer, int id, int origin, byte[] key)
    { writer.Write(id); writer.Write(origin); writer.Write(key.Length); writer.Write(key); }

    private static byte[] DuplicateUnitPayload() => Build(w =>
    {
        Header(w, 2, 1); w.Write(17); w.Write(2);
        Unit(w, 29, 17, Encoding.UTF8.GetBytes("byzantine:vanguard"));
        Unit(w, 29, 17, Encoding.UTF8.GetBytes("byzantine:vanguard"));
    });

    private static void BadLoad(byte[] payload) => RejectLoadAtomic(Seed(), payload);

    private static void RejectLoadAtomic(GarrisonIdentityStore store, byte[] payload)
    {
        byte[] before = store.Save(); bool rejected = false;
        try { store.Load(payload); } catch (InvalidDataException) { rejected = true; }
        catch (IOException) { rejected = true; }
        catch (DecoderFallbackException) { rejected = true; }
        Check(rejected, "A malformed or unsavable payload must be rejected.");
        Check(store.Save().SequenceEqual(before), "A rejected payload must preserve existing identities.");
    }

    private static void Truncations()
    {
        byte[] bytes = Seed().Save();
        for (int length = 0; length < bytes.Length; length++) BadLoad(bytes.Take(length).ToArray());
        BadLoad(bytes.Concat(new byte[] { 0 }).ToArray());
    }

    private static void MalformedRecords()
    {
        foreach (byte[] key in new[] { Array.Empty<byte>(), new byte[] { 0xFF }, new byte[] { 32 }, new byte[65] })
            BadLoad(Build(w => { Header(w, 2, 1); w.Write(17); w.Write(1); Unit(w, 29, 17, key); }));
        BadLoad(Build(w => { Header(w, 2, 1); w.Write(17); w.Write(1);
            Unit(w, 29, 18, Encoding.UTF8.GetBytes("byzantine:vanguard")); }));
    }

    private static void Clear()
    {
        var store = Seed(); store.Clear();
        Check(!store.IsBuilding(17) && !store.TryGetUnit(29, out _, out _), "Map reset must remove both owned collections.");
        // Non-Byzantine engine data is intentionally absent from this actual pure class.
        // Its caller, not this serializer, must prove carrier/global identity before Add.
    }

    private static byte[] DensePayload(int version, int buildings, int units, byte[] key)
    {
        int length = checked((version == 1 ? 12 : V2HeaderBytes) + checked(buildings * 4) + checked(units * (12 + key.Length)));
        byte[] bytes = new byte[length];
        using var stream = new MemoryStream(bytes, true); using var writer = new BinaryWriter(stream);
        Header(writer, version, buildings);
        for (int id = 1; id <= buildings; id++) writer.Write(id);
        if (version == 2)
        {
            writer.Write(units);
            for (int id = 1; id <= units; id++) Unit(writer, 1000000 + id, 1, key);
        }
        writer.Flush();
        Check(stream.Position == bytes.Length, "The bounded wire fixture must fill its declared length.");
        return bytes;
    }

    private static void OldAcceptedV2MaximumAndPositiveIds()
    {
        string key = new string('\u00E9', 32);
        byte[] keyBytes = Encoding.UTF8.GetBytes(key);
        Check(keyBytes.Length == 64, "This compatibility input must use 64 UTF-8 bytes, not 64 characters.");
        byte[] payload = DensePayload(2, 4000, 100000, keyBytes);
        Check(payload.Length == 7616016 && payload.Length < Budget, "Every previously readable bounded V2 state must fit the new aggregate cap.");
        var store = new GarrisonIdentityStore(); store.Load(payload);
        for (int id = 1; id <= 4000; id++) Check(store.IsBuilding(id), "An old maximum building identity was lost.");
        for (int id = 1; id <= 100000; id++)
            Check(store.TryGetUnit(1000000 + id, out string actual, out int origin) && actual == key && origin == 1,
                "An old maximum unit key or recruitment origin was lost.");
        byte[] saved = store.Save(); Check(saved.Length == payload.Length, "Old readable V2 state changed its serialized size.");
        var restored = new GarrisonIdentityStore(); restored.Load(saved);
        Check(restored.TryGetUnit(1100000, out string lastKey, out int lastOrigin) && lastKey == key && lastOrigin == 1,
            "The old maximum's final unit must survive current save/load.");
        // Building and unit IDs occupy separate sets; the same positive Int32 is legal in both.
        store.Clear(); store.AddBuilding(int.MaxValue); store.AddUnit(int.MaxValue, key, int.MaxValue);
        restored.Load(store.Save());
        Check(restored.IsBuilding(int.MaxValue) && restored.TryGetUnit(int.MaxValue, out string sharedKey, out int sharedOrigin) &&
            sharedKey == key && sharedOrigin == int.MaxValue, "Positive Int32 identities and exact origin must retain their meanings.");
    }

    private static void SourceUtf8ReplacementBehaviorIsPreserved()
    {
        var store = new GarrisonIdentityStore(); store.AddBuilding(17);
        string source = "pre\uD800post";
        string decoded = Encoding.UTF8.GetString(Encoding.UTF8.GetBytes(source));
        Check(decoded != source, "This input must exercise the existing encoder's replacement behavior.");
        store.AddUnit(29, source, 17);
        Check(store.TryGetUnit(29, out string retained, out int origin) && retained == source && origin == 17,
            "Add must retain the caller's original key in memory rather than normalize it early.");
        byte[] before = store.Save(); store.AddUnit(29, source, 17);
        Check(store.Save().SequenceEqual(before), "An identical original-key retry must have no wire effect.");
        RejectAddAtomic(store, () => store.AddUnit(29, decoded, 17));
        var restored = new GarrisonIdentityStore(); restored.Load(before);
        Check(restored.TryGetUnit(29, out string actual, out int restoredOrigin) && actual == decoded && restoredOrigin == 17,
            "Save/load must preserve the old replacement-encoded key and its origin.");
        restored.AddUnit(29, decoded, 17);
        RejectAddAtomic(restored, () => restored.AddUnit(29, source, 17));
        string fits = new string('\uD800', 21), tooLong = new string('\uD800', 22);
        Check(Encoding.UTF8.GetByteCount(fits) <= 64 && Encoding.UTF8.GetByteCount(tooLong) > 64,
            "The boundary must follow replacement-encoded byte counts.");
        store.AddUnit(30, fits, 17);
        Check(store.TryGetUnit(30, out retained, out origin) && retained == fits && origin == 17,
            "A malformed UTF-16 source key accepted by the old encoder must remain accepted.");
        RejectAddAtomic(store, () => store.AddUnit(31, tooLong, 17));
    }

    private static void RejectAddAtomic(GarrisonIdentityStore store, Action add)
    {
        byte[] before = store.Save(); bool rejected = false;
        try { add(); } catch (ArgumentException) { rejected = true; }
        catch (InvalidOperationException) { rejected = true; }
        Check(rejected && store.Save().SequenceEqual(before), "A refused addition must not change committed identities or byte charges.");
    }

    private static void ExactV2ByteBudgetCountsBothRowKinds()
    {
        // Remove four building rows to admit one 12+4-byte unit row exactly.
        // This constructs an 8 MiB input; it does not make two million Add calls.
        int buildings = FullBuildingCount - 4;
        byte[] payload = DensePayload(2, buildings, 1, Encoding.UTF8.GetBytes("abcd"));
        Check(payload.Length == Budget, "The mixed-row V2 payload must fill the cap exactly.");
        var store = new GarrisonIdentityStore(); store.Load(payload);
        Check(store.IsBuilding(1) && store.IsBuilding(buildings) &&
            store.TryGetUnit(1000001, out string key, out int origin) && key == "abcd" && origin == 1,
            "Exact-budget load must preserve both row kinds and origin membership.");
        byte[] before = store.Save(); Check(before.Length == Budget, "Accepted exact-budget state must remain savable.");
        store.AddBuilding(1); store.AddUnit(1000001, "abcd", 1);
        Check(store.Save().SequenceEqual(before), "Zero-charge duplicate rows must remain legal at capacity.");
        RejectAddAtomic(store, () => store.AddBuilding(FullBuildingCount + 1));
        RejectAddAtomic(store, () => store.AddUnit(int.MaxValue, "a", 1));
        Check(!store.IsBuilding(FullBuildingCount + 1) && !store.TryGetUnit(int.MaxValue, out _, out _),
            "Over-budget additions must not publish partial rows.");
    }

    private static void LegacyV1PromotionRetainsHeaderDebt()
    {
        byte[] legacy = DensePayload(1, FullBuildingCount, 0, Array.Empty<byte>());
        Check(legacy.Length == Budget - 4, "The accepted V1 input must reserve its future four-byte unit-count field.");
        var store = new GarrisonIdentityStore(); store.Load(legacy);
        byte[] saved = store.Save();
        using (var stream = new MemoryStream(saved, false))
        using (var reader = new BinaryReader(stream))
        {
            Check(saved.Length == Budget && reader.ReadInt32() == Magic && reader.ReadInt32() == 2 &&
                reader.ReadInt32() == FullBuildingCount, "V1 promotion must produce a complete exact-budget V2 record.");
            stream.Position = saved.Length - 4;
            Check(reader.ReadInt32() == 0, "A building-only V1 input must not acquire unit identities during promotion.");
        }
        Check(store.IsBuilding(1) && store.IsBuilding(FullBuildingCount), "V1 promotion lost an endpoint identity.");
        RejectAddAtomic(store, () => store.AddBuilding(FullBuildingCount + 1));
        byte[] unsavable = DensePayload(1, FullBuildingCount + 1, 0, Array.Empty<byte>());
        Check(unsavable.Length == Budget, "The refused V1 input fits raw bytes but needs four more bytes when saved as V2.");
        RejectLoadAtomic(store, unsavable);
    }

    private static void OversizedAndImpossibleCountsPreserveStore()
    {
        var store = Seed();
        foreach (byte[] input in new[] {
            Build(w => Header(w, 1, int.MaxValue)), Build(w => Header(w, 2, int.MaxValue)),
            Build(w => Header(w, 1, -1)), Build(w => { Header(w, 2, 0); w.Write(int.MaxValue); }),
            Build(w => { Header(w, 2, 0); w.Write(-1); }) }) RejectLoadAtomic(store, input);
        byte[] oversized = DensePayload(2, FullBuildingCount - 4, 1, Encoding.UTF8.GetBytes("abcde"));
        Check(oversized.Length == Budget + 1, "This structurally complete V2 record must exceed the cap by one byte.");
        RejectLoadAtomic(store, oversized);
    }
}
