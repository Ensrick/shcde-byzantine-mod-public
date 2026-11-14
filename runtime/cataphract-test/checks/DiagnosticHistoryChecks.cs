using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.Json;
using ByzantineCataphractTest;

// Only the old diagnostic admission expressions are duplicated here, as a
// test-only oracle. Candidate calls use the actual linked production helper.
// No renderer, frame-cache, native, hook or graphics behavior is simulated.
internal static class DiagnosticHistoryChecks
{
    private const int SightLine = 1, ActionLine = 2, FullLine = 4;
    private static readonly string[] Actions = {
        "mace_walk", "lance_walk", "mace_canter", "lance_canter",
        "mace_rest", "lance_rest", "mace_rare_rest", "lance_rare_rest",
        "medium_lance", "downward_lance", "mace_melee", "mace_cheer",
        "lance_cheer", "mace_death", "mace_arrow_death", "lance_death", "lance_arrow_death"
    };
    private readonly struct Sample
    {
        internal readonly bool Ghost;
        internal readonly int Global;
        internal readonly string Action, CacheKey;
        internal Sample(bool ghost, int global, string action, string cacheKey = null)
        { Ghost = ghost; Global = global; Action = action; CacheKey = cacheKey; }
    }

    private sealed class OriginalHistory
    {
        private readonly HashSet<string> messages = new HashSet<string>();
        internal int Count => messages.Count;
        internal bool Wait() => messages.Add("wait");
        internal bool Counters() => messages.Add("counters");
        internal int Paint(Sample sample, bool fullVariants)
        {
            bool ghost = sample.Ghost;
            int global = sample.Global;
            var draw = new Draw(sample.Action, 0, 0);
            string cacheKey = sample.CacheKey;
            int emitted = 0;
            // Exact original production predicates, with log emission represented
            // by bits. Full is absent from the Base production path.
            if(!ghost&&messages.Add("sight:"+global)&&messages.Count<128) emitted |= SightLine;
            if(messages.Add("action:"+draw.Action)) emitted |= ActionLine;
            if (fullVariants)
            {
                if(cacheKey!=null&&messages.Add("full:"+global)&&messages.Count<256) emitted |= FullLine;
            }
            return emitted;
        }
    }

    private static int CurrentPaint(DiagnosticHistory messages, Sample sample, bool fullVariants)
    {
        bool ghost = sample.Ghost;
        int global = sample.Global;
        var draw = new Draw(sample.Action, 0, 0);
        string cacheKey = sample.CacheKey;
        int emitted = 0;
        // Same caller gates and sight -> action -> full order as both Plugins.
        if(!ghost&&messages.Sight(global)&&messages.Count<128) emitted |= SightLine;
        if(messages.Action(draw.Action)) emitted |= ActionLine;
        if (fullVariants)
        {
            if(cacheKey!=null&&messages.Full(global)&&messages.Count<256) emitted |= FullLine;
        }
        return emitted;
    }

    private sealed class Pair
    {
        private readonly Action<bool, string> check;
        private readonly bool fullVariants;
        private readonly string name;
        internal readonly OriginalHistory Original = new OriginalHistory();
        internal readonly DiagnosticHistory Current;
        internal int Saturation => fullVariants ? 256 : 128;
        internal Pair(bool fullVariants, Action<bool, string> check, string name)
        {
            this.fullVariants = fullVariants; this.check = check; this.name = name;
            Current = new DiagnosticHistory(fullVariants);
        }
        private void CountBelowCap()
        {
            // Above saturation, bounded retention intentionally differs. Only
            // emitted decisions must stay exact there; Count is not public API.
            if (Original.Count < Saturation)
                check(Current.Count == Original.Count, "diagnostic count below cap: " + name);
        }
        internal int Paint(Sample sample)
        {
            int expected = Original.Paint(sample, fullVariants);
            int actual = CurrentPaint(Current, sample, fullVariants);
            check(actual == expected, "diagnostic emitted paint decisions: " + name);
            CountBelowCap();
            return actual;
        }
        internal void Wait()
        {
            bool expected = Original.Wait(), actual = Current.Wait();
            check(actual == expected, "diagnostic wait admission: " + name); CountBelowCap();
        }
        internal void Counters()
        {
            bool expected = Original.Counters(), actual = Current.Counters();
            check(actual == expected, "diagnostic counters admission: " + name); CountBelowCap();
        }
        internal void FillTo(int target)
        {
            Paint(new Sample(true, 0, "mace_rest"));
            for (int global = 1; Original.Count < target; global++)
                Paint(new Sample(false, global, "mace_rest"));
            check(Original.Count == target && Current.Count == target, "diagnostic exact boundary setup: " + name);
        }
    }

    private static void SemanticCases(Action<bool, string> check)
    {
        foreach (bool full in new[] { false, true })
        {
            var mixed = new Pair(full, check, "mixed-" + full);
            mixed.Wait(); mixed.Wait(); mixed.Counters(); mixed.Counters();
            check(mixed.Paint(new Sample(true, 0, null)) == ActionLine, "null action first admission");
            check(mixed.Paint(new Sample(true, 0, string.Empty)) == 0, "null/empty action identity parity");
            foreach (int global in new[] { 0, -1, int.MinValue, int.MaxValue, 7, 7, 0 })
            {
                mixed.Paint(new Sample(false, global, "mace_rest", "frame"));
                mixed.Paint(new Sample(true, global, "mace_rest", "frame"));
                mixed.Paint(new Sample(false, global, "mace_walk"));
            }
            foreach (int boundary in full ? new[] { 126, 127, 128, 254, 255, 256 } : new[] { 126, 127, 128 })
            {
                var ordered = new Pair(full, check, "ordered-" + full + "-" + boundary);
                ordered.FillTo(boundary);
                ordered.Paint(new Sample(false, 10000, "mace_walk", "frame"));
                ordered.Paint(new Sample(false, 10000, "mace_walk", "frame"));
                ordered.Paint(new Sample(true, 0, "lance_walk", "frame"));
                ordered.Paint(new Sample(false, 10001, "lance_walk"));
                ordered.Wait(); ordered.Wait(); ordered.Counters(); ordered.Counters();
            }
            var saturated = new Pair(full, check, "saturated-" + full);
            saturated.FillTo(saturated.Saturation);
            for (int global = 10000; global < 11024; global++)
                saturated.Paint(new Sample(global % 3 == 0, global, "mace_rest", global % 2 == 0 ? "frame" : null));
            // Finite fixed-key additions are still admitted after ID saturation.
            saturated.Wait(); saturated.Wait(); saturated.Counters(); saturated.Counters();
            foreach (string action in Actions)
            {
                saturated.Paint(new Sample(true, 0, action));
                saturated.Paint(new Sample(true, 0, action));
            }
            check(saturated.Current.Count <= saturated.Saturation + Actions.Length + 2,
                "diagnostic retained history bounded by ID saturation plus finite fixed keys");
            check(saturated.Original.Count > saturated.Current.Count,
                "diagnostic oracle retains suppressed IDs but candidate declines them");
        }

        var base127 = new Pair(false, check, "exclusive-base127");
        base127.FillTo(127);
        check(base127.Paint(new Sample(false, 10000, "mace_rest")) == 0,
            "sight key bringing combined count to128 is not logged");
        var full127 = new Pair(true, check, "exclusive-full127");
        full127.FillTo(127);
        check(full127.Paint(new Sample(false, 10000, "mace_rest", "frame")) == FullLine,
            "full sight contributes at128 before full key is admitted at129");
        var full126 = new Pair(true, check, "ordered-full126");
        full126.FillTo(126);
        check(full126.Paint(new Sample(false, 10000, "mace_walk", "frame")) == (SightLine | ActionLine | FullLine),
            "sight check happens before new action and full additions");
        var full255 = new Pair(true, check, "exclusive-full255");
        full255.FillTo(255);
        check(full255.Paint(new Sample(true, 0, "mace_rest", "frame")) == 0,
            "full key bringing combined count to256 is not logged");
        var full254 = new Pair(true, check, "ordered-full254");
        full254.FillTo(254);
        check(full254.Paint(new Sample(false, 10000, "mace_walk", "frame")) == ActionLine,
            "new action at256 suppresses later full line after sight at255");
    }

    private static readonly Sample[] Repeated = {
        new Sample(false, 10000, "mace_rest", "frame"),
        new Sample(false, 10000, "mace_rest", "frame"),
        new Sample(true, 0, "mace_rest", "frame"),
        new Sample(false, 10001, "mace_walk"),
        new Sample(false, 0, "mace_walk", "frame"),
        new Sample(false, -7, "lance_rest", "frame"),
        new Sample(true, 10002, "lance_rest"),
        new Sample(false, 10002, "mace_rest", "frame")
    };
    private static void Prime(OriginalHistory history, bool full, bool saturated)
    {
        history.Paint(new Sample(true, 0, "mace_rest"), full);
        if (saturated)
            for (int global = 1; history.Count < (full ? 256 : 128); global++)
                history.Paint(new Sample(false, global, "mace_rest"), full);
        history.Wait(); history.Counters();
    }
    private static void Prime(DiagnosticHistory history, bool full, bool saturated)
    {
        CurrentPaint(history, new Sample(true, 0, "mace_rest"), full);
        if (saturated)
            for (int global = 1; history.Count < (full ? 256 : 128); global++)
                CurrentPaint(history, new Sample(false, global, "mace_rest"), full);
        history.Wait(); history.Counters();
    }
    private static int OriginalWork(OriginalHistory history, bool full, int rounds)
    {
        int checksum = 0;
        for (int round = 0; round < rounds; round++)
        {
            checksum = unchecked(checksum * 31 + (history.Wait() ? 1 : 0) + (history.Counters() ? 2 : 0));
            for (int i = 0; i < Repeated.Length; i++)
                checksum = unchecked(checksum * 31 + history.Paint(Repeated[i], full) + Repeated[i].Global);
        }
        return checksum;
    }
    private static int CurrentWork(DiagnosticHistory history, bool full, int rounds)
    {
        int checksum = 0;
        for (int round = 0; round < rounds; round++)
        {
            checksum = unchecked(checksum * 31 + (history.Wait() ? 1 : 0) + (history.Counters() ? 2 : 0));
            for (int i = 0; i < Repeated.Length; i++)
                checksum = unchecked(checksum * 31 + CurrentPaint(history, Repeated[i], full) + Repeated[i].Global);
        }
        return checksum;
    }
    private static void Measure(bool full, bool saturated, Action<bool, string> check)
    {
        const int warmupRounds = 256, measuredRounds = 4096;
        var oldAllocation = new OriginalHistory(); var newAllocation = new DiagnosticHistory(full);
        var oldTiming = new OriginalHistory(); var newTiming = new DiagnosticHistory(full);
        Prime(oldAllocation, full, saturated); Prime(newAllocation, full, saturated);
        Prime(oldTiming, full, saturated); Prime(newTiming, full, saturated);
        OriginalWork(oldAllocation, full, warmupRounds); CurrentWork(newAllocation, full, warmupRounds);
        OriginalWork(oldTiming, full, warmupRounds); CurrentWork(newTiming, full, warmupRounds);
        GC.GetAllocatedBytesForCurrentThread();
        long before = GC.GetAllocatedBytesForCurrentThread();
        int oldAllocationChecksum = OriginalWork(oldAllocation, full, measuredRounds);
        long baselineBytes = GC.GetAllocatedBytesForCurrentThread() - before;
        before = GC.GetAllocatedBytesForCurrentThread();
        int newAllocationChecksum = CurrentWork(newAllocation, full, measuredRounds);
        long candidateBytes = GC.GetAllocatedBytesForCurrentThread() - before;
        // A distinct repetition measures time without allocation observations,
        // reporting or fixture construction inside either measured interval.
        long started = Stopwatch.GetTimestamp();
        int oldTimingChecksum = OriginalWork(oldTiming, full, measuredRounds);
        long baselineTicks = Stopwatch.GetTimestamp() - started;
        started = Stopwatch.GetTimestamp();
        int newTimingChecksum = CurrentWork(newTiming, full, measuredRounds);
        long candidateTicks = Stopwatch.GetTimestamp() - started;
        Console.WriteLine("DIAGNOSTIC_HISTORY " + JsonSerializer.Serialize(new {
            schema = "cat-diagnostic-history-allocation/1", fullVariants = full, saturated,
            runtimeVersion = Environment.Version.ToString(), linkedHelperAssembly = typeof(DiagnosticHistory).Assembly.Location,
            warmupRounds, measuredRounds, paintCallsPerInterval = measuredRounds * Repeated.Length,
            baselineAllocatedBytes = baselineBytes, candidateAllocatedBytes = candidateBytes,
            oldAllocationChecksum, newAllocationChecksum, oldTimingChecksum, newTimingChecksum,
            baselineTimingTicks = baselineTicks, candidateTimingTicks = candidateTicks,
            timingFrequency = Stopwatch.Frequency, intervalsAreSeparate = true, currentThreadAllocationsOnly = true,
            scope = "Exact former diagnostic predicates versus actual linked helper with caller-shaped ghost/cache gates; warmed recurring keys only. No Unity/paint/native/cache execution or FPS claim."
        }));
        check(oldAllocationChecksum == newAllocationChecksum && oldTimingChecksum == newTimingChecksum &&
            oldAllocationChecksum == oldTimingChecksum, "diagnostic measured admission checksums agree");
        check(baselineBytes > 0, "original recurring diagnostic key allocation is observable");
        check(candidateBytes == 0, "linked diagnostic helper recurring calls allocate zero after warm-up");
    }

    internal static void Run(Action<bool, string> check)
    {
        SemanticCases(check);
        Measure(false, false, check); Measure(false, true, check);
        Measure(true, false, check); Measure(true, true, check);
    }
}
