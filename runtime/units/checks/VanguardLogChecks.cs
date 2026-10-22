using System;
using System.Collections.Generic;
using ByzantineUnits;

internal static class VanguardLogChecks
{
    internal sealed class Result
    {
        internal int TotalCases;
        internal readonly List<string> FailedNames = new List<string>();
        internal readonly Dictionary<string, object> Observations = new Dictionary<string, object>();
    }

    internal static Result Check(Action<bool, string> report)
    {
        var result = new Result();
        void Case(bool ok, string name)
        {
            result.TotalCases++;
            if (!ok) result.FailedNames.Add(name);
            report(ok, name);
        }
        Case(VanguardRouteLogState.Limit == 64 && new VanguardRouteLogState().Count == 0,
            "VanguardLog.FixedLimitAndEmptyState");
        int[] nativeSlots = { int.MinValue, -1, 511, 512, 767, 768, 887, 888, 983, 984, 1495, 1496, 1751, 1752, int.MaxValue };
        string[] expectedActions = { "movement", "movement", "movement", "melee", "melee", "dig", "dig", "climb", "climb", "idle", "idle", "throw", "throw", "death_or_other", "death_or_other" };
        bool boundary = true;
        for (int i = 0; i < nativeSlots.Length; i++)
        {
            var state = new VanguardRouteLogState();
            boundary &= state.TryObserve(28, nativeSlots[i], 0, 0, false, false, 2, 2, true, true, out string action, out string gait) &&
                action == expectedActions[i] && gait == "walk";
        }
        Case(boundary, "VanguardLog.NativeCategoryBoundaries");
        int[] artSlots = { int.MinValue, -1, 0, 255, 256, 511, 512, int.MaxValue };
        string[] expectedGaits = { "other", "other", "walk", "walk", "run", "run", "other", "other" };
        boundary = true;
        for (int i = 0; i < artSlots.Length; i++)
        {
            var state = new VanguardRouteLogState();
            boundary &= state.TryObserve(28, 0, artSlots[i], 0, false, false, 2, 2, true, true, out string action, out string gait) &&
                action == "movement" && gait == expectedGaits[i];
        }
        Case(boundary, "VanguardLog.GaitCategoryBoundaries");
        var coalesced = new VanguardRouteLogState();
        Case(Add(coalesced, 0, 0, 7, false, false) &&
            !Add(coalesced, 127, 127, 7, false, false) &&
            Add(coalesced, 0, int.MinValue, 7, false, false) &&
            !Add(coalesced, 127, int.MaxValue, 7, false, false) && coalesced.Count == 2,
            "VanguardLog.PhaseSlotsCoalesceWithinKit");
        var owners = new VanguardRouteLogState();
        int[] signedOwners = { int.MinValue, -1, 0, 1, int.MaxValue };
        bool distinct = true;
        foreach (int owner in signedOwners) distinct &= Add(owners, 0, 0, owner, false, false);
        foreach (int owner in signedOwners) distinct &= !Add(owners, 0, 0, owner, false, false);
        Case(distinct && owners.Count == signedOwners.Length, "VanguardLog.FullSignedOwnerDomain");
        var flags = new VanguardRouteLogState();
        distinct = true;
        for (int mask = 0; mask < 4; mask++)
            distinct &= Add(flags, 0, 0, -1, (mask & 1) != 0, (mask & 2) != 0);
        for (int mask = 0; mask < 4; mask++)
            distinct &= !Add(flags, 0, 0, -1, (mask & 1) != 0, (mask & 2) != 0);
        Case(distinct && flags.Count == 4, "VanguardLog.IndependentFlags");
        var categories = new VanguardRouteLogState();
        distinct = true;
        foreach (int native in new[] { 0, 512, 768, 888, 984, 1496, 1752 })
            foreach (int art in new[] { 0, 256, -1 }) distinct &= Add(categories, native, art, 0, false, false);
        Case(distinct && categories.Count == 21, "VanguardLog.ActionAndGaitIndependence");
        var collision = new VanguardRouteLogState();
        // These two different keys have equal explicit hashes: (0*397)^0^0 == (1*397)^(-398)^(-1).
        Case(Add(collision, 0, 0, 0, false, false) && Add(collision, 512, 0, -398, false, false) &&
            !Add(collision, 0, 0, 0, false, false) && !Add(collision, 512, 0, -398, false, false) && collision.Count == 2,
            "VanguardLog.EqualHashDistinctKeys");
        Case(Add(new VanguardRouteLogState(), 0, 0, 0, false, false) &&
            Add(new VanguardRouteLogState(), 0, 0, 0, false, false), "VanguardLog.StateInstanceIndependence");

        var capped = new VanguardRouteLogState();
        bool first63 = true;
        for (int owner = 0; owner < 63; owner++) first63 &= Add(capped, 0, 0, owner, false, false);
        Case(first63 && capped.Count == 63 && !Add(capped, 0, 0, 0, false, false) && capped.Count == 63,
            "VanguardLog.First63AndDuplicateKeepCap");
        Case(capped.TryObserve(28, 0, 0, 63, false, false, 2, 2, true, true, out string lastAction, out string lastGait) &&
            capped.Count == 64 && lastAction == "movement" && lastGait == "walk",
            "VanguardLog.SixtyFourthAcceptedWithLabels");
        bool afterCap = !capped.TryObserve(28, int.MaxValue, int.MaxValue, int.MaxValue, true, true, 2, 2, true, true, out string noAction, out string noGait) &&
            noAction == null && noGait == null;
        Case(afterCap && !Add(capped, 0, 0, 0, false, false) && capped.Count == 64,
            "VanguardLog.CappedDistinctAndDuplicateSilent");

        // Exact candidate category/kit spelling under a stable culture; the real typed state owns
        // acceptance/cap. This oracle does not instantiate VanguardGait or a fake logger.
        var actual = new VanguardRouteLogState();
        var legacy = new HashSet<string>(StringComparer.Ordinal);
        bool agrees = true;
        int expectedAccepted = 0;
        for (int i = 0; i < 200; i++)
        {
            int index = i < 20 ? 0 : i - 20;
            int native = nativeSlots[index % nativeSlots.Length];
            int art = artSlots[(index / nativeSlots.Length) % artSlots.Length];
            int owner = index % 2 == 0 ? int.MinValue + index : int.MaxValue - index;
            bool bank = (index & 1) != 0, alternate = (index & 2) != 0;
            string action = LegacyAction(native), gait = LegacyGait(art);
            bool expected = legacy.Count < 64 && legacy.Add(VanguardRouteLogState.NativeKit(native) + ":" + action + ":" + owner + ":" + gait + ":" + bank + ":" + alternate);
            bool observed = actual.TryObserve(28, native, art, owner, bank, alternate, 2, 2, true, true, out string actualAction, out string actualGait);
            agrees &= observed == expected && (observed ? actualAction == action && actualGait == gait : actualAction == null && actualGait == null);
            if (expected) expectedAccepted++;
        }
        Case(agrees && expectedAccepted == 64 && actual.Count == legacy.Count && actual.Count == 64,
            "VanguardLog.CategoryKitFirstObservationAndCapAgreement");

        long controlBefore = GC.GetAllocatedBytesForCurrentThread();
        byte[] control = new byte[32];
        long controlBytes = GC.GetAllocatedBytesForCurrentThread() - controlBefore;
        GC.KeepAlive(control);
        Case(controlBytes > 0, "VanguardLog.AllocationCounterPositiveControl");
        result.Observations["AllocationCounter.PositiveBytes"] = controlBytes;
        const int warmup = 10000, iterations = 100000;
        var duplicate = new VanguardRouteLogState();
        Add(duplicate, 0, 0, int.MinValue, true, false);
        for (int i = 0; i < warmup; i++) Add(duplicate, 127, 127, int.MinValue, true, false);
        long before = GC.GetAllocatedBytesForCurrentThread();
        int rejected = 0;
        for (int i = 0; i < iterations; i++)
            if (!Add(duplicate, 127, 127, int.MinValue, true, false)) rejected++;
        long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
        Case(rejected == iterations && duplicate.Count == 1, "VanguardLog.DuplicateLoopCount");
        Case(bytes == 0, "VanguardLog.DuplicateLoopAllocatesZero");
        result.Observations["Duplicate.Calls"] = iterations;
        result.Observations["Duplicate.Rejected"] = rejected;
        result.Observations["Duplicate.AllocatedBytes"] = bytes;
        for (int i = 0; i < warmup; i++) Add(capped, int.MaxValue, int.MaxValue, i, true, true);
        before = GC.GetAllocatedBytesForCurrentThread();
        rejected = 0;
        for (int i = 0; i < iterations; i++)
            if (!Add(capped, int.MaxValue, int.MaxValue, i, true, true)) rejected++;
        bytes = GC.GetAllocatedBytesForCurrentThread() - before;
        Case(rejected == iterations && capped.Count == 64, "VanguardLog.CappedLoopCount");
        Case(bytes == 0, "VanguardLog.CappedLoopAllocatesZero");
        result.Observations["Capped.Calls"] = iterations;
        result.Observations["Capped.Rejected"] = rejected;
        result.Observations["Capped.AllocatedBytes"] = bytes;
        return result;
    }

    private static bool Add(VanguardRouteLogState state, int native, int art, int owner, bool bank, bool alternate) =>
        state.TryObserve(28, native, art, owner, bank, alternate, 2, 2, true, true, out _, out _);
    private static string LegacyAction(int nativeSlot) => nativeSlot < 512 ? "movement" : nativeSlot < 768 ? "melee" :
        nativeSlot < 888 ? "dig" : nativeSlot < 984 ? "climb" : nativeSlot < 1496 ? "idle" : nativeSlot < 1752 ? "throw" : "death_or_other";
    private static string LegacyGait(int artSlot) => artSlot >= 0 && artSlot < 512 ? (artSlot < 256 ? "walk" : "run") : "other";
}
