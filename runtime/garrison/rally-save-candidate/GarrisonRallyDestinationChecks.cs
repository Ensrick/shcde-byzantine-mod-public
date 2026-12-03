#nullable disable
using System;
using System.Buffers.Binary;
using System.IO;
using System.Linq;
using StrongholdStaticPreview;

internal static class GarrisonRallyDestinationChecks
{
    private const string Hoplite = "byzantine:hoplite";
    private const string Sentinel = "byzantine:sentinel";
    private static readonly string[] Offers = {
        Hoplite, Sentinel, "byzantine:vanguard", "byzantine:border_rider", "byzantine:cataphract",
        "byzantine:varangian", "byzantine:icon_bearer", "byzantine:fire_siphoner"
    };

    private static int Main()
    {
        try
        {
            Run("stable-offer-and-origin-after-reload", StableIdentityAfterReload);
            Run("live-owner-origin-and-map-revalidation", ExactRevalidation);
            Run("malformed-save-retains-active-state", RejectsMalformedSave);
            Run("save-budget-matches-write-budget", SameReadWriteBudget);
            return 0;
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(error);
            return 1;
        }
    }

    private static void Run(string name, Action test)
    {
        test();
        Console.WriteLine("PASS " + name);
    }

    private static GarrisonIdentityStore CreateIdentities()
    {
        var identities = new GarrisonIdentityStore();
        identities.AddBuilding(101);
        identities.AddBuilding(205);
        identities.AddUnit(501, Hoplite, 101);
        identities.AddUnit(502, Sentinel, 101);
        identities.AddUnit(503, Hoplite, 205);
        return identities;
    }

    private static void StableIdentityAfterReload()
    {
        var identities = CreateIdentities();
        var first = new GarrisonRallyDestinations(identities, Offers);
        Require(first.TryStoreAdmitted(1, 205, Hoplite, 8, 2, InMap), "Second origin failed to store.");
        Require(first.TryStoreAdmitted(1, 101, Sentinel, 4, 0, InMap), "Different offer at first origin failed to store.");
        Require(first.TryStoreAdmitted(1, 101, Hoplite, 3, 5, InMap), "First origin failed to store.");
        byte[] firstSave = first.Save();

        var reversed = new GarrisonRallyDestinations(identities, Offers.Reverse());
        Require(reversed.TryStoreAdmitted(1, 101, Hoplite, 3, 5, InMap) &&
            reversed.TryStoreAdmitted(1, 101, Sentinel, 4, 0, InMap) &&
            reversed.TryStoreAdmitted(1, 205, Hoplite, 8, 2, InMap), "Alternate write order failed.");
        Require(firstSave.SequenceEqual(reversed.Save()), "Insertion or offer order changed serialized bytes.");

        var restoredIdentities = new GarrisonIdentityStore();
        var restored = new GarrisonRallyDestinations(restoredIdentities, Offers.Reverse());
        restored.Load(firstSave);
        Require(!restored.TryGetForUnit(1, 501, 1, 101, InMap, out _), "Destination resolved before identities loaded.");
        restoredIdentities.Load(identities.Save());
        ExpectTarget(restored, 501, 101, (3, 5));
        ExpectTarget(restored, 502, 101, (4, 0));
        ExpectTarget(restored, 503, 205, (8, 2));
        Require(restored.Remove(1, 101, Hoplite), "Explicitly clearing a destination failed.");
        Require(!restored.TryGetForUnit(1, 501, 1, 101, InMap, out _), "Cleared destination still resolved.");
        ExpectTarget(restored, 502, 101, (4, 0));
    }

    private static void ExactRevalidation()
    {
        var identities = CreateIdentities();
        var store = new GarrisonRallyDestinations(identities, Offers);
        Require(store.TryStoreAdmitted(1, 101, Hoplite, 8, 2, InMap), "Valid destination rejected.");
        Require(!store.TryStoreAdmitted(1, 101, Hoplite, 0, 2, InMap) &&
            !store.TryStoreAdmitted(1, 101, Hoplite, 12, 2, InMap) &&
            !store.TryStoreAdmitted(1, 101, "fixture:unregistered", 8, 2, InMap) &&
            !store.TryStoreAdmitted(1, 999, Hoplite, 8, 2, InMap), "Invalid assignment was accepted.");
        ExpectTarget(store, 501, 101, (8, 2));
        Require(!store.TryGetForUnit(2, 501, 1, 101, InMap, out _) &&
            !store.TryGetForUnit(2, 501, 2, 101, InMap, out _) &&
            !store.TryGetForUnit(1, 503, 1, 101, InMap, out _) &&
            !store.TryGetForUnit(1, 504, 1, 101, InMap, out _) &&
            !store.TryGetForUnit(1, 501, 1, 101, (x, y) => x < 8 && InMap(x, y), out _),
            "Changed ownership, wrong origin, recycled identity or changed map was accepted.");
        store.Clear();
        Require(!store.TryGetForUnit(1, 501, 1, 101, InMap, out _), "Clearing the world retained its destination.");
    }

    private static void RejectsMalformedSave()
    {
        var store = new GarrisonRallyDestinations(CreateIdentities(), Offers);
        Require(store.TryStoreAdmitted(1, 101, Hoplite, 8, 2, InMap), "Cannot set the control destination.");
        byte[] valid = store.Save();
        byte[] invalidCoordinate = (byte[])valid.Clone();
        BinaryPrimitives.WriteUInt16LittleEndian(invalidCoordinate.AsSpan(valid.Length - 4), 800);
        byte[] invalidKey = (byte[])valid.Clone();
        invalidKey[21] = 0xff;
        byte[] duplicate = valid.Concat(valid.Skip(12)).ToArray();
        BinaryPrimitives.WriteInt32LittleEndian(duplicate.AsSpan(8), 2);
        var malformed = new[] { valid.Take(valid.Length - 1).ToArray(), valid.Append((byte)0).ToArray(),
            invalidCoordinate, invalidKey, duplicate };
        foreach (byte[] data in malformed)
        {
            try
            {
                store.Load(data);
                throw new InvalidOperationException("Malformed save data was accepted.");
            }
            catch (InvalidDataException) { }
            Require(store.Save().SequenceEqual(valid), "A rejected save changed active destinations.");
        }
    }

    private static void SameReadWriteBudget()
    {
        var identities = new GarrisonIdentityStore();
        var store = new GarrisonRallyDestinations(identities, Offers);
        for (int origin = 1; origin <= 4000; origin++)
        {
            identities.AddBuilding(origin);
            foreach (string offer in Offers)
                Require(store.TryStoreAdmitted(1, origin, offer, 1, 0, InMap), "A row within budget was rejected.");
        }
        identities.AddBuilding(4001);
        Require(!store.TryStoreAdmitted(1, 4001, Hoplite, 1, 0, InMap), "Writes exceeded the permitted load budget.");
        Require(store.TryStoreAdmitted(1, 4000, Hoplite, 2, 0, InMap), "Replace within budget failed.");
        byte[] valid = store.Save();
        var restored = new GarrisonRallyDestinations(identities, Offers);
        restored.Load(valid);
        Require(valid.SequenceEqual(restored.Save()), "A full accepted store did not round-trip.");
    }

    private static void ExpectTarget(GarrisonRallyDestinations store, uint unit, uint origin, (int X, int Y) expected) =>
        Require(store.TryGetForUnit(1, unit, 1, origin, InMap, out var point) && point == expected,
            "Resolved destination differs for unit " + unit + ".");

    private static bool InMap(int x, int y) => x >= 0 && y >= 0 && x < 10 && y < 10;

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
}
