using System;
using System.Collections.Generic;
using ByzantineUnits;

internal static class SpriteLogChecks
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

        Case(Reject(() => new SpriteLogState(0, 4)) && Reject(() => new SpriteLogState(-1, 4)),
            "SpriteLog.RejectVariantCount");
        Case(Reject(() => new SpriteLogState(2, 0)) && Reject(() => new SpriteLogState(2, -1)),
            "SpriteLog.RejectFileCount");
        var state = new SpriteLogState(2, 4);
        Case(Reject(() => state.FirstApplied(-1, false)) && Reject(() => state.FirstApplied(2, true)) &&
            Reject(() => state.FirstRemap(-1, 0)) && Reject(() => state.FirstRemap(2, 0)) &&
            Reject(() => state.FirstClip(-1, 0)) && Reject(() => state.FirstClip(2, 0)),
            "SpriteLog.RejectVariantIndex");
        Case(Reject(() => state.FirstConflict(-1)) && Reject(() => state.FirstConflict(4)),
            "SpriteLog.RejectFileIndex");
        Case(state.FirstApplied(0, false) && !state.FirstApplied(0, false) &&
            state.FirstApplied(0, true) && !state.FirstApplied(0, true) &&
            state.FirstApplied(1, false) && state.FirstApplied(1, true),
            "SpriteLog.AppliedVariantAndModeIndependence");

        int[] differences = { int.MinValue, -128, -1, 0, 1, 128, int.MaxValue };
        bool distinct = true, duplicate = true;
        foreach (int value in differences) distinct &= state.FirstRemap(0, value);
        foreach (int value in differences) duplicate &= !state.FirstRemap(0, value);
        Case(distinct && duplicate, "SpriteLog.SignedRemapDomain");
        distinct = duplicate = true;
        foreach (int value in differences) distinct &= state.FirstClip(0, value);
        foreach (int value in differences) duplicate &= !state.FirstClip(0, value);
        Case(distinct && duplicate, "SpriteLog.SignedClipKeyDomain");
        Case(state.FirstRemap(1, -128) && state.FirstClip(1, -128) &&
            !state.FirstRemap(1, -128) && !state.FirstClip(1, -128),
            "SpriteLog.CategoryAndVariantIndependence");
        Case(state.FirstConflict(0) && !state.FirstConflict(0) && state.FirstConflict(3) &&
            !state.FirstConflict(3), "SpriteLog.ConflictFileIndependence");
        var many = new SpriteLogState(2, 4);
        bool noCap = true;
        for (int value = 0; value < 128; value++)
            noCap &= many.FirstRemap(0, value) && many.FirstClip(0, value);
        Case(noCap && many.FirstRemap(1, 0) && many.FirstClip(1, 0) &&
            !many.FirstRemap(0, 127) && !many.FirstClip(0, 127),
            "SpriteLog.NoMissingSlotCapOrCrossVariantBudget");
        var separate = new SpriteLogState(2, 4);
        Case(separate.FirstApplied(0, false) && separate.FirstRemap(0, -128) &&
            separate.FirstClip(0, -128) && separate.FirstConflict(0),
            "SpriteLog.StateInstanceIndependence");

        // Bounded legacy call-site key oracle: identity/first-observation agreement,
        // not a second production implementation or a gameplay/render simulation.
        var actual = new SpriteLogState(2, 4);
        var legacy = new HashSet<string>(StringComparer.Ordinal);
        bool agrees = true;
        for (int repeat = 0; repeat < 2; repeat++)
            for (int variant = 0; variant < 2; variant++)
            {
                agrees &= actual.FirstApplied(variant, false) == legacy.Add($"applied:{variant}");
                agrees &= actual.FirstApplied(variant, true) == legacy.Add($"applied:{variant}:ghost");
                foreach (int value in differences)
                {
                    agrees &= actual.FirstRemap(variant, value) == legacy.Add($"remap:{variant}:{value}");
                    agrees &= actual.FirstClip(variant, value) == legacy.Add($"clip:{variant}:{value}");
                }
                for (int file = 0; file < 4; file++)
                    agrees &= actual.FirstConflict(file) == legacy.Add($"conflict:{file}");
            }
        Case(agrees, "SpriteLog.LegacyKeyFirstObservationAgreement");

        long controlBefore = GC.GetAllocatedBytesForCurrentThread();
        byte[] control = new byte[32];
        long controlBytes = GC.GetAllocatedBytesForCurrentThread() - controlBefore;
        GC.KeepAlive(control);
        Case(controlBytes > 0, "SpriteLog.AllocationCounterPositiveControl");
        result.Observations["AllocationCounter.PositiveBytes"] = controlBytes;

        const int warmup = 10000, iterations = 100000;
        string[] names = { "Applied", "Remap", "Clip", "Conflict" };
        for (int kind = 0; kind < names.Length; kind++)
        {
            var hot = new SpriteLogState(2, 4);
            ObserveDuplicate(hot, kind);
            for (int i = 0; i < warmup; i++) ObserveDuplicate(hot, kind);
            long before = GC.GetAllocatedBytesForCurrentThread();
            int rejected = 0;
            for (int i = 0; i < iterations; i++)
                if (!ObserveDuplicate(hot, kind)) rejected++;
            long bytes = GC.GetAllocatedBytesForCurrentThread() - before;
            Case(rejected == iterations, "SpriteLog." + names[kind] + "DuplicateLoopCount");
            Case(bytes == 0, "SpriteLog." + names[kind] + "DuplicateLoopAllocatesZero");
            result.Observations[names[kind] + ".Calls"] = iterations;
            result.Observations[names[kind] + ".Rejected"] = rejected;
            result.Observations[names[kind] + ".AllocatedBytes"] = bytes;
        }
        return result;
    }

    private static bool ObserveDuplicate(SpriteLogState state, int kind)
    {
        switch (kind)
        {
            case 0: return state.FirstApplied(1, true);
            case 1: return state.FirstRemap(1, -128);
            case 2: return state.FirstClip(1, 3);
            case 3: return state.FirstConflict(3);
            default: throw new ArgumentOutOfRangeException(nameof(kind));
        }
    }

    private static bool Reject(Action action)
    {
        try { action(); return false; }
        catch (ArgumentOutOfRangeException) { return true; }
    }
}
