#nullable disable
// Pitch mode retains the four direct publisher cases. Receipt mode additionally
// links the actual consumer and identity store for inbound reservation checks.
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
        ("Receipt.ThrowingMutationCannotChangeAnotherObserver", ThrowingMutation),
#if GARRISON_RECEIPT_OBSERVER_CHECKS
        ("Receipt.DiagnosticFailureCannotBreakCommittedPublication", DiagnosticFailureCannotBreakCommittedPublication),
        ("Receipt.RefusedMediumNeverReachesPublication", RefusedMediumNeverReachesPublication)
#endif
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

#if GARRISON_RECEIPT_OBSERVER_CHECKS
    // These are inbound receipt-processing checks, not payment, native-buyer or
    // candidate-identity qualifications. The actual SDK receipt and consumer
    // OnReserved path run with a real projected identity store.
    private static Action<ByzantineSdk.RecruitmentReservation> BindOnReserved(GarrisonRecruitment owner)
    {
        var method = typeof(GarrisonRecruitment).GetMethod("OnReserved",
            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic);
        Check(method != null, "The actual Garrison reservation callback is unavailable.");
        return (Action<ByzantineSdk.RecruitmentReservation>)Delegate.CreateDelegate(
            typeof(Action<ByzantineSdk.RecruitmentReservation>), owner, method);
    }

    private static void DiagnosticFailureCannotBreakCommittedPublication()
    {
        var entry = GarrisonRecruitment.Find("byzantine:fire_siphoner");
        Check(entry != null && !entry.UsesMedium, "The real Fire offer must not require Medium consumption.");
        var identities = new GarrisonIdentityStore();
        identities.AddBuilding(101);
        // Slot/global values are fixture data, not proof of a native reservation.
        var inbound = new ByzantineSdk.RecruitmentReservation(entry.Offer, 1, 501, 1, 101, 1,
            entry.Gold, new Dictionary<eGoods, int> { { eGoods.STORED_PITCH_RAW, 1 } }, false);
        var expected = new GarrisonRecruitmentReceipt {
            UnitKey = entry.Key, NativeCarrier = entry.Carrier, UnitId = 1, UnitGlobalId = 501,
            OwnerPlayerId = 1, GarrisonId = 1, GarrisonGlobalId = 101, GoldPaid = entry.Gold,
            MediumArmorPaid = 0, StableLinked = false
        };
        expected.GoodsPaid.Add(eGoods.STORED_PITCH_RAW, 1);
        var observerFailure = new ApplicationException("committed-observer-marker");
        var diagnosticFailure = new ApplicationException("diagnostic-sink-marker");
        var logged = new List<Exception>();
        int firstCalls = 0, laterCalls = 0;
        bool storeAlreadyCommitted = false;
        GarrisonRecruitmentReceipt later = null;
        Exception escaped = null;
        Action<GarrisonRecruitmentReceipt> one = value => {
            firstCalls++;
            value.UnitKey = "observer-owned-mutation";
            value.GoldPaid = -1;
            value.GoodsPaid.Clear();
            throw observerFailure;
        };
        Action<GarrisonRecruitmentReceipt> two = value => {
            laterCalls++;
            storeAlreadyCommitted = identities.TryGetUnit(501, out string key, out int building) &&
                key == entry.Key && building == 101;
            later = value;
        };
        var oldSink = SHCDESE.Logging.LogHelper.FixtureErrorSink;
        using (var recruitment = new GarrisonRecruitment(new BepInEx.Logging.ManualLogSource(),
            identities, _ => false, () => false))
        {
            var onReserved = BindOnReserved(recruitment);
            try
            {
                SHCDESE.Logging.LogHelper.FixtureErrorSink = (error, message) => {
                    logged.Add(error);
                    throw diagnosticFailure;
                };
                GarrisonRecruitmentEvents.NativePurchaseReserved += one;
                GarrisonRecruitmentEvents.NativePurchaseReserved += two;
                try
                {
                    lock (ByzantineSdk.GameSimulationAPI.SyncRoot) onReserved(inbound);
                }
                catch (Exception error) { escaped = error; }
            }
            finally
            {
                GarrisonRecruitmentEvents.NativePurchaseReserved -= two;
                GarrisonRecruitmentEvents.NativePurchaseReserved -= one;
                SHCDESE.Logging.LogHelper.FixtureErrorSink = oldSink;
            }
        }
        // Assertions stay outside every observer and diagnostic callback: publisher
        // isolation must not turn a failed assertion into an apparently passing check.
        Check(escaped == null, "A diagnostic sink failure must not escape committed receipt publication.");
        Check(identities.TryGetUnit(501, out string committedKey, out int committedBuilding) &&
            committedKey == entry.Key && committedBuilding == 101,
            "Actual OnReserved must retain the identity committed before notification.");
        Check(firstCalls == 1 && laterCalls == 1 && storeAlreadyCommitted && Same(expected, later),
            "The later observer must run once after identity commit and receive the intact independent receipt.");
        Check(logged.Count == 1 && ReferenceEquals(logged[0], observerFailure),
            "The diagnostic leaf must receive the original observer failure exactly once.");
        Check(inbound.GoodsPaid.Count == 1 &&
            inbound.GoodsPaid.TryGetValue(eGoods.STORED_PITCH_RAW, out int rawPaid) && rawPaid == 1 &&
            ReferenceEquals(inbound.Offer, entry.Offer) && inbound.GoldPaid == entry.Gold,
            "Observer mutation must not alter the inbound SDK receipt.");
    }

    private static void RefusedMediumNeverReachesPublication()
    {
        var entry = GarrisonRecruitment.Find("byzantine:cataphract");
        Check(entry != null && entry.UsesMedium, "The real Cataphract offer must require Medium consumption.");
        var identities = new GarrisonIdentityStore();
        identities.AddBuilding(101);
        var inbound = new ByzantineSdk.RecruitmentReservation(entry.Offer, 1, 501, 1, 101, 1,
            entry.Gold, new Dictionary<eGoods, int> { { eGoods.STORED_MACES, 1 } }, true);
        bool oldRefusal = MediumArmorBridge.RefuseConsume;
        int oldConsumeCalls = MediumArmorBridge.ConsumeCalls;
        var oldSink = SHCDESE.Logging.LogHelper.FixtureErrorSink;
        int events = 0, diagnostics = 0, consumeCalls = 0;
        Exception escaped = null;
        Action<GarrisonRecruitmentReceipt> observer = _ => events++;
        using (var recruitment = new GarrisonRecruitment(new BepInEx.Logging.ManualLogSource(),
            identities, _ => false, () => false))
        {
            var onReserved = BindOnReserved(recruitment);
            try
            {
                MediumArmorBridge.RefuseConsume = true;
                MediumArmorBridge.ConsumeCalls = 0;
                SHCDESE.Logging.LogHelper.FixtureErrorSink = (error, message) => diagnostics++;
                GarrisonRecruitmentEvents.NativePurchaseReserved += observer;
                try
                {
                    lock (ByzantineSdk.GameSimulationAPI.SyncRoot) onReserved(inbound);
                }
                catch (Exception error) { escaped = error; }
                consumeCalls = MediumArmorBridge.ConsumeCalls;
            }
            finally
            {
                GarrisonRecruitmentEvents.NativePurchaseReserved -= observer;
                SHCDESE.Logging.LogHelper.FixtureErrorSink = oldSink;
                MediumArmorBridge.RefuseConsume = oldRefusal;
                MediumArmorBridge.ConsumeCalls = oldConsumeCalls;
            }
        }
        Check(escaped is InvalidOperationException && consumeCalls == 1,
            "The actual Medium refusal must propagate after exactly one controlled consumption attempt.");
        Check(!identities.TryGetUnit(501, out _, out _) && identities.IsBuilding(101),
            "A refused Medium receipt must not publish a unit identity or remove its origin.");
        Check(events == 0 && diagnostics == 0,
            "Refused Medium consumption must reach neither reservation observers nor their diagnostic leaf.");
    }

#endif
}
