using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Reflection;
using System.Threading;
using BepInEx.Logging;
using ByzantineStartupArt;

// Offline checks for EngineRead / EngineReadCache / EngineScope / ConfigureReadDelay (Units 0.1.77.9, Preview 0.1.18.10).
internal static class Program
{
    private static int passed, failed;

    private static void Check(bool ok, string text)
    {
        if (ok) { passed++; Console.WriteLine("PASS " + text); }
        else { failed++; Console.WriteLine("FAIL " + text); }
    }

    private sealed class Capture : ILogListener
    {
        internal readonly List<string> Lines = new List<string>();
        public void LogEvent(object sender, LogEventArgs eventArgs) { lock (Lines) Lines.Add(eventArgs.Data?.ToString() ?? ""); }
        public void Dispose() { }
    }

    private static int frame = 1000;

    // Another thread holds the lock for holdMs (the engine mid-tick); returns once it holds it.
    private static Thread Hold(object gate, int holdMs)
    {
        var held = new ManualResetEventSlim();
        var t = new Thread(() => { lock (gate) { held.Set(); Thread.Sleep(holdMs); } }) { IsBackground = true };
        t.Start();
        held.Wait();
        return t;
    }

    private static void WaitInHelper(object gate) { using (EngineScope.Enter(gate)) { } }

    private static int Field(string name) =>
        (int)typeof(FramePhases).GetField(name, BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);

    private static int Main()
    {
        var capture = new Capture();
        BepInEx.Logging.Logger.Listeners.Add(capture);
        var log = BepInEx.Logging.Logger.CreateLogSource("EngineReadChecks");
        EngineRead.FrameSource = () => frame;
        FramePhases.Install(log, "EngineReadChecks", observeGc: false); // this thread is the "Unity thread"
        object gate = new object();
        var cache = new EngineReadCache<(bool Ok, int Value)>();
        long key = EngineRead.Key(7, 70);

        Console.WriteLine("== 1. uncontended: the lock is taken at once and the value stored");
        bool entered = EngineRead.Enter(gate, cache, key, out var cached, out long asked, out long got);
        Check(entered && Monitor.IsEntered(gate), "free lock: entered, caller holds it");
        cache.Put(key, (true, 41));
        EngineRead.Exit(gate, asked, got);
        Check(!Monitor.IsEntered(gate), "Exit releases it");

        Console.WriteLine("== 2. the engine holds the lock: a fresh value is used without waiting");
        Thread engine = Hold(gate, 300);
        var clock = Stopwatch.StartNew();
        entered = EngineRead.Enter(gate, cache, key, out cached, out asked, out got);
        double waited = clock.Elapsed.TotalMilliseconds;
        Check(!entered && cached.Ok && cached.Value == 41 && waited < 20, $"busy lock, value from this frame: cached 41 in {waited:0.0} ms, lock not taken");
        Check(Field("engineCached") == 1, "the cached read is counted (engine-cached row)");
        frame += EngineRead.MaxStaleFrames;
        clock.Restart();
        entered = EngineRead.Enter(gate, cache, key, out cached, out asked, out got);
        Check(!entered && cached.Value == 41 && clock.Elapsed.TotalMilliseconds < 20, $"value {EngineRead.MaxStaleFrames} frames old: still used");

        Console.WriteLine("== 3. too old or never read: one waiting read, as before");
        frame += 1;
        clock.Restart();
        entered = EngineRead.Enter(gate, cache, key, out cached, out asked, out got);
        waited = clock.Elapsed.TotalMilliseconds;
        Check(entered && Monitor.IsEntered(gate) && waited > 100, $"value {EngineRead.MaxStaleFrames + 1} frames old: waits for the lock ({waited:0} ms)");
        cache.Put(key, (true, 42));
        EngineRead.Exit(gate, asked, got);
        engine.Join();
        engine = Hold(gate, 200);
        clock.Restart();
        entered = EngineRead.Enter(gate, cache, EngineRead.Key(8, 80), out cached, out asked, out got);
        waited = clock.Elapsed.TotalMilliseconds;
        Check(entered && waited > 100, $"unit never read: waits for the lock ({waited:0} ms)");
        EngineRead.Exit(gate, asked, got);
        engine.Join();

        Console.WriteLine("== 4. other threads never use the cache");
        engine = Hold(gate, 200);
        bool otherEntered = false; double otherWait = 0; int otherValue = -1;
        var other = new Thread(() =>
        {
            var c = Stopwatch.StartNew();
            otherEntered = EngineRead.Enter(gate, cache, key, out var v, out long a, out long g);
            otherWait = c.Elapsed.TotalMilliseconds; otherValue = v.Value;
            if (otherEntered) EngineRead.Exit(gate, a, g);
        });
        other.Start(); other.Join(); engine.Join();
        Check(otherEntered && otherWait > 100, $"non-Unity thread with a fresh value: waits for the lock ({otherWait:0} ms)");
        int puts = 0;
        var putter = new Thread(() => { var c = new EngineReadCache<int>(); c.Put(1, 5); puts = c.TryGet(1, out int x) ? x : -1; });
        putter.Start(); putter.Join();
        Check(puts == -1, "non-Unity thread: Put stores nothing");

        Console.WriteLine("== 5. EngineScope inside a held lock is not counted twice; bounded cache");
        int enters0 = Field("engineEnters");
        lock (gate) { using (EngineScope.Enter(gate)) { } }
        Check(Field("engineEnters") == enters0, "nested EngineScope: no second engine-lock record");
        using (EngineScope.Enter(gate)) { }
        Check(Field("engineEnters") == enters0 + 1, "outer EngineScope: one record");
        var big = new EngineReadCache<int>();
        for (int i = 0; i < EngineRead.MaxEntries; i++) big.Put(i, i);
        big.Put(-1, 9);
        Check(big.TryGet(-1, out int last) && last == 9 && !big.TryGet(5, out _), $"cache bounded at {EngineRead.MaxEntries} entries (cleared, then refilled)");

        Console.WriteLine("== 5b. the longest single wait names its method (Preview 0.1.18.11)");
        {
            var siteField = typeof(FramePhases).GetField("engineWaitSite", BindingFlags.NonPublic | BindingFlags.Static);
            typeof(FramePhases).GetField("engineWaitMax", BindingFlags.NonPublic | BindingFlags.Static).SetValue(null, 0L);
            siteField.SetValue(null, null);
            Thread holder = Hold(gate, 120);
            WaitInHelper(gate);                            // waits about 120 ms inside WaitInHelper
            holder.Join();
            Check((string)siteField.GetValue(null) == "WaitInHelper", "engine-wait detail names the waiting method (" + siteField.GetValue(null) + ")");
        }

        Console.WriteLine("== 6. read-delay gate");
        Environment.SetEnvironmentVariable("BYZ_SELFTEST_READ_DELAY_MS", "250");
        Environment.SetEnvironmentVariable("BYZ_SELFTEST_RUN", "run-x");
        int delay = FramePhases.ConfigureReadDelay(log, "EngineReadChecks");
        string ack = capture.Lines.Find(l => l.Contains("event=read-delay"));
        Check(delay == 0 && ack != null && ack.Contains("plugin=EngineReadChecks") && ack.Contains("delay_ms=0") && ack.Contains("gate=off"),
            "outside a batch-mode self-test launch: no delay, one acknowledgement with gate=off (" + ack + ")");

        Console.WriteLine(failed == 0 ? $"PASS {passed} checks passed, 0 failed" : $"FAIL {passed} checks passed, {failed} failed");
        return failed == 0 ? 0 : 1;
    }
}
