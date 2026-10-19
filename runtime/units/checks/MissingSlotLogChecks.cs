using System;
using System.Collections.Generic;
using ByzantineUnits;

internal static class MissingSlotLogChecks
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
        Case(Reject(() => new MissingSlotLogBudget(0, 40)) &&
            Reject(() => new MissingSlotLogBudget(-1, 40)),
            "MissingSlotLog.RejectVariantDomain");
        Case(Reject(() => new MissingSlotLogBudget(2, 0)) &&
            Reject(() => new MissingSlotLogBudget(2, -1)),
            "MissingSlotLog.RejectDetailLimit");
        var budget = new MissingSlotLogBudget(2, 40);
        Case(Reject(() => budget.Observe(-1, 7)) && Reject(() => budget.Observe(2, 7)) &&
            Reject(() => budget.Observe(0, -1)),
            "MissingSlotLog.RejectInvalidObservation");
        MissingSlotLogResult first = budget.Observe(0, 7);
        Case(first.Decision == MissingSlotLogDecision.Detail && first.EmitDetail &&
            !first.EmitCap && first.DetailCount == 1 && first.ObservedCount == 1,
            "MissingSlotLog.FirstDetail");
        MissingSlotLogResult repeated = budget.Observe(0, 7);
        Case(repeated.Decision == MissingSlotLogDecision.Duplicate && !repeated.EmitDetail &&
            !repeated.EmitCap && repeated.DetailCount == 1 && repeated.ObservedCount == 2,
            "MissingSlotLog.DuplicateCountedWithoutDetail");
        MissingSlotLogResult second = budget.Observe(0, 8);
        Case(second.Decision == MissingSlotLogDecision.Detail && second.DetailCount == 2 &&
            second.ObservedCount == 3,
            "MissingSlotLog.DistinctRetainsDuplicateCount");
        MissingSlotLogResult other = budget.Observe(1, 7);
        Case(other.Decision == MissingSlotLogDecision.Detail && other.DetailCount == 1 &&
            other.ObservedCount == 1,
            "MissingSlotLog.VariantDedupIsolation");

        var full = new MissingSlotLogBudget(2, 40);
        int details = 0, capNotices = 0;
        bool early = true;
        MissingSlotLogResult final = default;
        for (int slot = 0; slot < 40; slot++)
        {
            final = full.Observe(0, slot);
            if (final.EmitDetail) details++;
            if (final.EmitCap) capNotices++;
            if (slot < 39) early &= !final.EmitCap && final.DetailCount == slot + 1;
        }
        Case(early && details == 40 && capNotices == 1 &&
            final.Decision == MissingSlotLogDecision.DetailAndCap &&
            final.DetailCount == 40 && final.ObservedCount == 40,
            "MissingSlotLog.ExactFortiethDetailAndSingleNotice");
        MissingSlotLogResult cappedNew = full.Observe(0, 40);
        MissingSlotLogResult cappedRepeat = full.Observe(0, 0);
        Case(cappedNew.Decision == MissingSlotLogDecision.Capped &&
            cappedRepeat.Decision == MissingSlotLogDecision.Capped &&
            !cappedNew.EmitDetail && !cappedNew.EmitCap &&
            !cappedRepeat.EmitDetail && !cappedRepeat.EmitCap &&
            cappedNew.DetailCount == 40 && cappedNew.ObservedCount == 40 &&
            cappedRepeat.DetailCount == 40 && cappedRepeat.ObservedCount == 40,
            "MissingSlotLog.PostCapFrozenAndSilent");
        MissingSlotLogResult laterVariant = full.Observe(1, 400);
        Case(laterVariant.Decision == MissingSlotLogDecision.Detail &&
            laterVariant.DetailCount == 1 && laterVariant.ObservedCount == 1,
            "MissingSlotLog.ExhaustedVariantCannotSilenceLaterVariant");

        var duplicates = new MissingSlotLogBudget(1, 2);
        duplicates.Observe(0, 10);
        for (int i = 0; i < 17; i++) duplicates.Observe(0, 10);
        MissingSlotLogResult countedCap = duplicates.Observe(0, 11);
        Case(countedCap.EmitDetail && countedCap.EmitCap && countedCap.DetailCount == 2 &&
            countedCap.ObservedCount == 19,
            "MissingSlotLog.ClosingCountIncludesDuplicates");
        var single = new MissingSlotLogBudget(2, 1);
        MissingSlotLogResult singleFirst = single.Observe(0, 0);
        MissingSlotLogResult singleOther = single.Observe(1, 0);
        Case(singleFirst.EmitDetail && singleFirst.EmitCap && singleOther.EmitDetail &&
            singleOther.EmitCap && singleFirst.DetailCount == 1 && singleOther.ObservedCount == 1,
            "MissingSlotLog.LimitOneIndependentClosingNotices");
        Case(single.Observe(0, int.MaxValue).Decision == MissingSlotLogDecision.Capped,
            "MissingSlotLog.CappedIgnoresAdditionalSlotKey");

        const int warmup = 10000, iterations = 100000;
        var hotDuplicate = new MissingSlotLogBudget(1, 40);
        hotDuplicate.Observe(0, 5);
        for (int i = 0; i < warmup; i++) hotDuplicate.Observe(0, 5);
        long before = GC.GetAllocatedBytesForCurrentThread();
        int duplicateCalls = 0;
        MissingSlotLogResult duplicateLast = default;
        for (int i = 0; i < iterations; i++)
        {
            duplicateLast = hotDuplicate.Observe(0, 5);
            if (duplicateLast.Decision == MissingSlotLogDecision.Duplicate) duplicateCalls++;
        }
        long duplicateBytes = GC.GetAllocatedBytesForCurrentThread() - before;
        Case(duplicateCalls == iterations && duplicateLast.DetailCount == 1 &&
            duplicateLast.ObservedCount == 1L + warmup + iterations,
            "MissingSlotLog.DuplicateLoopCounts");
        Case(duplicateBytes == 0, "MissingSlotLog.DuplicateLoopAllocatesZero");
        for (int i = 0; i < warmup; i++) full.Observe(0, 0);
        before = GC.GetAllocatedBytesForCurrentThread();
        int cappedCalls = 0;
        MissingSlotLogResult cappedLast = default;
        for (int i = 0; i < iterations; i++)
        {
            cappedLast = full.Observe(0, int.MaxValue);
            if (cappedLast.Decision == MissingSlotLogDecision.Capped) cappedCalls++;
        }
        long cappedBytes = GC.GetAllocatedBytesForCurrentThread() - before;
        Case(cappedCalls == iterations && cappedLast.DetailCount == 40 && cappedLast.ObservedCount == 40,
            "MissingSlotLog.CappedLoopCountersFrozen");
        Case(cappedBytes == 0, "MissingSlotLog.CappedLoopAllocatesZero");
        result.Observations["Duplicate.Calls"] = iterations;
        result.Observations["Duplicate.AllocatedBytes"] = duplicateBytes;
        result.Observations["Duplicate.ObservedCount"] = duplicateLast.ObservedCount;
        result.Observations["Capped.Calls"] = iterations;
        result.Observations["Capped.AllocatedBytes"] = cappedBytes;
        result.Observations["Capped.ObservedCount"] = cappedLast.ObservedCount;
        result.Observations["Capped.DetailCount"] = cappedLast.DetailCount;
        return result;
    }

    private static bool Reject(Action action)
    {
        try { action(); return false; }
        catch (ArgumentOutOfRangeException) { return true; }
    }
}
