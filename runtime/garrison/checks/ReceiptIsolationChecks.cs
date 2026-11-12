#nullable disable
// Extend the existing PitchContractChecks configuration, which compiles the
// actual GarrisonRecruitment.cs. Only its logging leaf is substituted below.
using SHCDESE.Interop;
using StrongholdStaticPreview;
using System;
using System.Collections.Generic;
using System.Linq;

internal static class ReceiptIsolationChecks
{
    internal static (string Name, Action Body)[] Cases() => new (string, Action)[] {
        ("Receipt.ValuesAndObserverOrderArePreserved", ValuesAndOrder),
        ("Receipt.MutationCannotChangeAnotherObserver", Mutation),
        ("Receipt.RetainedPayloadsAreIndependent", Retained),
        ("Receipt.ThrowingMutationCannotChangeAnotherObserver", ThrowingMutation)
    };

    private static void Check(bool value, string message)
    { if (!value) throw new InvalidOperationException(message); }

    private static GarrisonRecruitmentReceipt Create()
    {
        var receipt = new GarrisonRecruitmentReceipt {
            UnitKey = "byzantine:cataphract", NativeCarrier = eChimps.CHIMP_TYPE_KNIGHT,
            UnitId = 41, UnitGlobalId = 400001, OwnerPlayerId = 2,
            GarrisonId = 17, GarrisonGlobalId = 300001, GoldPaid = 45,
            MediumArmorPaid = 1, StableLinked = true
        };
        receipt.GoodsPaid.Add(eGoods.STORED_MACES, 1);
        return receipt;
    }

    private static bool Same(GarrisonRecruitmentReceipt expected, GarrisonRecruitmentReceipt actual) =>
        actual != null && expected.UnitKey == actual.UnitKey && expected.NativeCarrier == actual.NativeCarrier &&
        expected.UnitId == actual.UnitId && expected.UnitGlobalId == actual.UnitGlobalId &&
        expected.OwnerPlayerId == actual.OwnerPlayerId && expected.GarrisonId == actual.GarrisonId &&
        expected.GarrisonGlobalId == actual.GarrisonGlobalId && expected.GoldPaid == actual.GoldPaid &&
        expected.MediumArmorPaid == actual.MediumArmorPaid && expected.StableLinked == actual.StableLinked &&
        expected.GoodsPaid.Count == actual.GoodsPaid.Count && expected.GoodsPaid.All(pair =>
            actual.GoodsPaid.TryGetValue(pair.Key, out int amount) && amount == pair.Value);

    private static void ValuesAndOrder()
    {
        var source = Create(); var seen = new List<GarrisonRecruitmentReceipt>(); var order = new List<int>();
        Action<GarrisonRecruitmentReceipt> one = value => { order.Add(1); seen.Add(value); };
        Action<GarrisonRecruitmentReceipt> two = value => { order.Add(2); seen.Add(value); };
        GarrisonRecruitmentEvents.NativePurchaseReserved += one;
        GarrisonRecruitmentEvents.NativePurchaseReserved += two;
        try { GarrisonRecruitmentEvents.Publish(source); }
        finally { GarrisonRecruitmentEvents.NativePurchaseReserved -= two; GarrisonRecruitmentEvents.NativePurchaseReserved -= one; }
        Check(order.SequenceEqual(new[] { 1, 2 }) && seen.Count == 2 && seen.All(value => Same(source, value)),
            "Original registration order and every paid scalar/goods value must be preserved.");
    }

    private static void Mutation()
    {
        var source = Create(); var expected = Create(); GarrisonRecruitmentReceipt later = null;
        Action<GarrisonRecruitmentReceipt> one = value => value.GoodsPaid.Clear();
        Action<GarrisonRecruitmentReceipt> two = value => later = value;
        GarrisonRecruitmentEvents.NativePurchaseReserved += one;
        GarrisonRecruitmentEvents.NativePurchaseReserved += two;
        try { GarrisonRecruitmentEvents.Publish(source); }
        finally { GarrisonRecruitmentEvents.NativePurchaseReserved -= two; GarrisonRecruitmentEvents.NativePurchaseReserved -= one; }
        Check(Same(expected, source) && Same(expected, later), "A prior observer must not change the bill seen by the producer or another observer.");
    }

    private static void Retained()
    {
        var source = Create(); var expected = Create(); GarrisonRecruitmentReceipt first = null, second = null;
        Action<GarrisonRecruitmentReceipt> one = value => first = value;
        Action<GarrisonRecruitmentReceipt> two = value => second = value;
        GarrisonRecruitmentEvents.NativePurchaseReserved += one;
        GarrisonRecruitmentEvents.NativePurchaseReserved += two;
        try { GarrisonRecruitmentEvents.Publish(source); }
        finally { GarrisonRecruitmentEvents.NativePurchaseReserved -= two; GarrisonRecruitmentEvents.NativePurchaseReserved -= one; }
        Check(first != null && second != null, "Both observers must receive a receipt.");
        first.GoodsPaid[eGoods.STORED_MACES] = 99;
        Check(!ReferenceEquals(first, second) && !ReferenceEquals(first.GoodsPaid, second.GoodsPaid) &&
            Same(expected, source) && Same(expected, second), "A retained receipt must not alias another observer's mutable goods or the producer's source.");
    }

    private static void ThrowingMutation()
    {
        var source = Create(); var expected = Create(); GarrisonRecruitmentReceipt later = null;
        var marker = new ApplicationException("receipt-observer-marker"); var observedErrors = new List<Exception>();
        Action<GarrisonRecruitmentReceipt> one = value => { value.GoodsPaid.Clear(); throw marker; };
        Action<GarrisonRecruitmentReceipt> two = value => later = value;
        var oldSink = SHCDESE.Logging.LogHelper.FixtureErrorSink;
        SHCDESE.Logging.LogHelper.FixtureErrorSink = (error, message) => observedErrors.Add(error);
        GarrisonRecruitmentEvents.NativePurchaseReserved += one;
        GarrisonRecruitmentEvents.NativePurchaseReserved += two;
        try { GarrisonRecruitmentEvents.Publish(source); }
        finally
        {
            GarrisonRecruitmentEvents.NativePurchaseReserved -= two;
            GarrisonRecruitmentEvents.NativePurchaseReserved -= one;
            SHCDESE.Logging.LogHelper.FixtureErrorSink = oldSink;
        }
        Check(observedErrors.Count == 1 && ReferenceEquals(observedErrors[0], marker) &&
            Same(expected, source) && Same(expected, later), "The original exception must be logged once while later observers receive an intact independent bill.");
    }
}
