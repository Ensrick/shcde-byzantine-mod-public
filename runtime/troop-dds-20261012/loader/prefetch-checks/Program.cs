// PrefetchChecks <game folder>
// Exercises the PERF-02 background verify store with real installed troop DDS pages (read-only; temporary copies
// for the mutation checks), then times the Unity-thread share of each S1 failure case with and without prefetch.
// Timings are this desktop CLR with a warm file cache: an estimate, not the game's Mono or a live frame.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using ByzantineTroopDds;

internal static class Program
{
    private static int pass, fail;
    private static void Check(bool ok, string what) { if (ok) pass++; else { fail++; Console.WriteLine("FAIL " + what); } }

    private sealed class Page { public string Path, Hash; public int W, H; public override string ToString() => System.IO.Path.GetFileName(System.IO.Path.GetDirectoryName(Path)) + "/" + System.IO.Path.GetFileName(Path); }

    private static Page Describe(string path)
    {
        var (w, h) = DdsHeader.Size(DdsHeader.ReadPrefix(path), Path.GetFileName(path));
        using (var sha = SHA256.Create())
            return new Page { Path = path, Hash = BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-", "").ToLowerInvariant(), W = w, H = h };
    }

    private static DdsPrefetch.Statistics Stats() => DdsTexture.GetPrefetchStatistics();

    // PERF-02e: a reused page buffer can be longer than its file; the file is [0, LogicalLength).
    private static byte[] Bytes(byte[] data) => data.Take(DdsBufferPool.LogicalLength(data)).ToArray();

    private static void WaitIdle(int expectCompleted)
    {
        var c = Stopwatch.StartNew();
        while (Stats().Completed < expectCompleted && c.ElapsedMilliseconds < 20000) Thread.Sleep(2);
    }

    private static int Main(string[] args)
    {
        string game = args.Length > 0 ? args[0] : @"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition";
        string units = Path.Combine(game, "BepInEx", "plugins", "ByzantineUnits", "units"), preview = Path.Combine(game, "BepInEx", "plugins", "ByzantinePreview", "units");
        Func<string, string, string, Page[]> pair = (root, folder, page) => new[] { Describe(Path.Combine(root, folder, page + ".dds")), Describe(Path.Combine(root, folder, page + "_m.dds")) };
        int main = Thread.CurrentThread.ManagedThreadId;

        // 1. Direct path unchanged.
        Page[] sentinel2 = pair(units, @"Sentinel\body_archer", "page2");
        byte[] direct = DdsTexture.ReadVerified(sentinel2[0].Path, sentinel2[0].Hash, sentinel2[0].W, sentinel2[0].H);
        Check(Bytes(direct).SequenceEqual(File.ReadAllBytes(sentinel2[0].Path)), "direct ReadVerified returns the file's bytes");
        Check(ArtEvidence.Rows.Count(r => r.Stage == "read") == 1 && ArtEvidence.Rows.Count(r => r.Stage == "hash") == 1, "direct path records read and hash as before");

        // 2. Prefetched bytes are identical and taken without a Unity-thread read or hash.
        ArtEvidence.Rows.Clear();
        long completed = Stats().Completed;
        DdsTexture.Prefetch(sentinel2[1].Path, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H);
        WaitIdle((int)completed + 1);
        Check(ArtEvidence.Rows.Count == 0, "background verification emits no evidence rows (and calls no Unity code)");
        byte[] taken = DdsTexture.ReadVerified(sentinel2[1].Path, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H);
        Check(Bytes(taken).SequenceEqual(File.ReadAllBytes(sentinel2[1].Path)), "prefetched bytes equal the file");
        Check(ArtEvidence.Rows.Count == 1 && ArtEvidence.Rows[0].Stage == "prefetch-take" && ArtEvidence.Rows[0].Thread == main,
            "a take records one prefetch-take row on the calling thread, no read or hash");
        Check(Stats().Hits >= 1, "hit counted");
        byte[] again = DdsTexture.ReadVerified(sentinel2[1].Path, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H);
        Check(Bytes(again).SequenceEqual(Bytes(taken)) && !ReferenceEquals(again, taken) && ArtEvidence.Rows.Count(r => r.Stage == "read") == 1,
            "a result is taken once; the next request reads fresh as before");

        // 3. A wrong manifest hash still refuses with the same message.
        string wrong = new string('0', 64);
        string directError = null, prefetchedError = null;
        try { DdsTexture.ReadVerified(sentinel2[0].Path, wrong, sentinel2[0].W, sentinel2[0].H); } catch (InvalidDataException ex) { directError = ex.Message; }
        completed = Stats().Completed;
        DdsTexture.Prefetch(sentinel2[0].Path, wrong, sentinel2[0].W, sentinel2[0].H);
        WaitIdle((int)completed + 1);
        Check(Stats().Errors >= 1, "background mismatch is recorded as an error");
        try { DdsTexture.ReadVerified(sentinel2[0].Path, wrong, sentinel2[0].W, sentinel2[0].H); } catch (InvalidDataException ex) { prefetchedError = ex.Message; }
        Check(directError != null && directError == prefetchedError && directError.Contains("does not match its manifest hash"),
            "after a failed prefetch the Unity-thread read throws the identical refusal: " + prefetchedError);
        bool sizeRefused = false;
        try { DdsTexture.Prefetch(sentinel2[0].Path, sentinel2[0].Hash, sentinel2[0].W * 2, sentinel2[0].H); DdsTexture.ReadVerified(sentinel2[0].Path, sentinel2[0].Hash, sentinel2[0].W * 2, sentinel2[0].H); }
        catch (InvalidDataException) { sizeRefused = true; }
        Check(sizeRefused, "a wrong page size still refuses");

        // 4. The bytes handed out are the bytes that were hashed, even if the file changes afterwards.
        string temp = Path.Combine(Path.GetTempPath(), "perf02-prefetch-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(temp);
        try
        {
            string copy = Path.Combine(temp, "page2_m.dds");
            File.Copy(sentinel2[1].Path, copy);
            completed = Stats().Completed;
            DdsTexture.Prefetch(copy, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H);
            WaitIdle((int)completed + 1);
            byte[] mutated = File.ReadAllBytes(copy); mutated[mutated.Length - 7] ^= 0x5A; File.WriteAllBytes(copy, mutated);
            byte[] verified = DdsTexture.ReadVerified(copy, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H);
            using (var sha = SHA256.Create())
                Check(BitConverter.ToString(sha.ComputeHash(verified)).Replace("-", "").ToLowerInvariant() == sentinel2[1].Hash,
                    "the taken bytes hash to the manifest even after the file changed on disk");
            bool refused = false;
            try { DdsTexture.ReadVerified(copy, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H); } catch (InvalidDataException) { refused = true; }
            Check(refused, "with nothing prefetched, the changed file is refused as before");
        }
        finally { Directory.Delete(temp, true); }

        // 5. In-flight take waits; unstarted take is withdrawn and read here; capacity and urgency.
        Page[] cata = pair(units, @"Cataphract\body_knight", "page0").Concat(pair(units, @"Cataphract\body_knight", "page1")).Concat(pair(units, @"Cataphract\body_knight", "page2")).ToArray();
        long unstartedBefore = Stats().Unstarted;
        foreach (Page p in cata) DdsTexture.Prefetch(p.Path, p.Hash, p.W, p.H);
        byte[] last = DdsTexture.ReadVerified(cata[5].Path, cata[5].Hash, cata[5].W, cata[5].H); // queued behind four others
        Check(Bytes(last).SequenceEqual(File.ReadAllBytes(cata[5].Path)) && Stats().Unstarted == unstartedBefore + 1,
            "an unstarted entry is withdrawn and read on the calling thread with identical bytes");
        byte[] first = DdsTexture.ReadVerified(cata[0].Path, cata[0].Hash, cata[0].W, cata[0].H);
        Check(Bytes(first).SequenceEqual(File.ReadAllBytes(cata[0].Path)), "a started or finished entry is taken with identical bytes");
        for (int i = 1; i < 5; i++) DdsTexture.ReadVerified(cata[i].Path, cata[i].Hash, cata[i].W, cata[i].H);
        Check(Stats().Resident == 0, "every taken entry leaves the store");

        // 5b. Units 0.1.77.8 / Preview 0.1.18.8: a take that waits for a read already under way writes a prefetch-wait row;
        // a take of a finished entry does not.
        {
            Page slow = pair(units, @"Sentinel\body_archer", "page20")[0];
            WaitIdle((int)Stats().Requested);
            int waitsBefore = ArtEvidence.Rows.Count(r => r.Stage == "prefetch-wait");
            DdsTexture.Prefetch(slow.Path, slow.Hash, slow.W, slow.H);
            var spin = Stopwatch.StartNew();
            while (!DdsPrefetch.InFlight(slow.Path, slow.Hash, slow.W, slow.H) && spin.ElapsedMilliseconds < 5000) Thread.SpinWait(20);
            bool sawInFlight = spin.ElapsedMilliseconds < 5000;
            byte[] waited = DdsTexture.ReadVerified(slow.Path, slow.Hash, slow.W, slow.H);
            Check(sawInFlight && ArtEvidence.Rows.Count(r => r.Stage == "prefetch-wait") == waitsBefore + 1 &&
                  Bytes(waited).SequenceEqual(File.ReadAllBytes(slow.Path)),
                "a take that waits for an in-flight background read writes one prefetch-wait row, with the file's bytes");
            DdsBufferPool.Return(waited);
            Page done = pair(units, @"Sentinel\body_archer", "page20")[1];
            long finishedBefore = Stats().Completed;
            DdsTexture.Prefetch(done.Path, done.Hash, done.W, done.H);
            WaitIdle((int)(finishedBefore + 1));
            DdsBufferPool.Return(DdsTexture.ReadVerified(done.Path, done.Hash, done.W, done.H));
            Check(ArtEvidence.Rows.Count(r => r.Stage == "prefetch-wait") == waitsBefore + 1, "a take of a finished entry writes no prefetch-wait row");
        }


        Page[] vanguard = Directory.GetDirectories(Path.Combine(units, "Vanguard", "shields"), "body_skirmisher", SearchOption.AllDirectories)
            .Select(d => Describe(Path.Combine(d, "page0.dds"))).Take(DdsPrefetch.MaxEntries + 3).ToArray();
        long dropped = Stats().Dropped;
        foreach (Page p in vanguard) DdsTexture.Prefetch(p.Path, p.Hash, p.W, p.H);
        Check(Stats().Dropped - dropped == vanguard.Length - DdsPrefetch.MaxEntries, $"the store holds at most {DdsPrefetch.MaxEntries} files; {Stats().Dropped - dropped} extra requests dropped");
        Page urgent = sentinel2[0];
        DdsTexture.Prefetch(urgent.Path, urgent.Hash, urgent.W, urgent.H, urgent: true);
        Check(Stats().Resident == DdsPrefetch.MaxEntries + 1, "an urgent mask may exceed the bound by the workers' share");
        byte[] urgentBytes = DdsTexture.ReadVerified(urgent.Path, urgent.Hash, urgent.W, urgent.H);
        Check(Bytes(urgentBytes).SequenceEqual(File.ReadAllBytes(urgent.Path)), "urgent entry taken with identical bytes");

        // 5c. Units 0.1.77.9 / Preview 0.1.18.10: the S1 read-delay hook sleeps before each page-file open, on any thread.
        {
            Page delayed = sentinel2[0];
            long before = DdsTexture.DelayedReads;
            DdsTexture.ReadDelayMs = 60;
            var timer = Stopwatch.StartNew();
            DdsBufferPool.Return(DdsTexture.ReadVerified(delayed.Path, delayed.Hash, delayed.W, delayed.H));
            double slow = timer.Elapsed.TotalMilliseconds;
            DdsTexture.ReadDelayMs = 0;
            timer.Restart();
            DdsBufferPool.Return(DdsTexture.ReadVerified(delayed.Path, delayed.Hash, delayed.W, delayed.H));
            double normal = timer.Elapsed.TotalMilliseconds;
            Check(slow >= 60 && DdsTexture.DelayedReads == before + 1 && normal < slow - 40,
                $"read delay 60 ms: the read took {slow:0} ms (then {normal:0} ms with the delay off), one delayed read counted");
        }

        // 6. Untaken results expire.
        WaitIdle((int)Stats().Requested);
        var entriesField = typeof(DdsPrefetch).GetField("entries", BindingFlags.NonPublic | BindingFlags.Static);
        var gate = typeof(DdsPrefetch).GetField("gate", BindingFlags.NonPublic | BindingFlags.Static).GetValue(null);
        Thread.Sleep(200);
        lock (gate)
            foreach (object entry in ((System.Collections.IDictionary)entriesField.GetValue(null)).Values)
            {
                var doneAt = entry.GetType().GetField("DoneAt", BindingFlags.NonPublic | BindingFlags.Instance);
                doneAt.SetValue(entry, (long)doneAt.GetValue(entry) - (long)(DdsPrefetch.ExpirySeconds * 2 * Stopwatch.Frequency));
            }
        long expired = Stats().Expired;
        DdsTexture.Prefetch(sentinel2[1].Path, sentinel2[1].Hash, sentinel2[1].W, sentinel2[1].H);
        Check(Stats().Expired - expired >= DdsPrefetch.MaxEntries - 1, $"old untaken results expire ({Stats().Expired - expired})");

        // 7. Timing of the Unity-thread share for each S1 failure case.
        Console.WriteLine("ESTIMATE (desktop CLR, warm file cache): Unity-thread read+hash per S1 case, today vs prefetched vs miss with the mask in parallel");
        var cases = new (string Name, Page[] Files)[]
        {
            ("#30 Vanguard (1 pair)", pair(units, @"Vanguard\body_skirmisher", "page0")),
            ("#42 Sentinel (pages 2+21)", sentinel2.Concat(pair(units, @"Sentinel\body_archer", "page21")).ToArray()),
            ("#49 Cataphract (pages 0+2)", pair(units, @"Cataphract\body_knight", "page0").Concat(pair(units, @"Cataphract\body_knight", "page2")).ToArray()),
            ("#63 Border Rider (coat+top)", pair(preview, @"BorderRider\body_horse_archer", "page0").Concat(pair(preview, @"BorderRider\body_horse_archer_top", "page0")).ToArray()),
            ("#68 Hoplite (body+alert+rest)", pair(preview, @"Hoplite\body_pikeman", "page0").Concat(pair(preview, @"Hoplite\body_pikeman_alert", "page0")).Concat(pair(preview, @"Hoplite\body_pikeman_rest", "page0")).ToArray()),
        };
        foreach (var c in cases)
        {
            foreach (Page p in c.Files) DdsTexture.ReadVerified(p.Path, p.Hash, p.W, p.H); // warm
            double today = Median(5, () => { foreach (Page p in c.Files) DdsTexture.ReadVerified(p.Path, p.Hash, p.W, p.H); });
            double hit = Median(5, () => { }, () =>
            {
                long done = Stats().Completed;
                foreach (Page p in c.Files) DdsTexture.Prefetch(p.Path, p.Hash, p.W, p.H);
                WaitIdle((int)(done + c.Files.Length));
            }, () => { foreach (Page p in c.Files) DdsTexture.ReadVerified(p.Path, p.Hash, p.W, p.H); });
            double parallel = Median(5, () =>
            {
                for (int i = 0; i < c.Files.Length; i += 2)
                {
                    Page colour = c.Files[i], mask = c.Files[i + 1];
                    DdsTexture.Prefetch(mask.Path, mask.Hash, mask.W, mask.H, urgent: true);
                    DdsTexture.ReadVerified(colour.Path, colour.Hash, colour.W, colour.H);
                    DdsTexture.ReadVerified(mask.Path, mask.Hash, mask.W, mask.H);
                }
            });
            long bytes = c.Files.Sum(p => new FileInfo(p.Path).Length);
            Console.WriteLine($"  {c.Name}: {c.Files.Length} files {bytes >> 20} MiB; today {today:F1} ms; prefetched take {hit:F2} ms; miss with parallel mask {parallel:F1} ms");
            Check(hit < today / 4, c.Name + ": a prefetched take removes most of the Unity-thread read and hash");
        }
        var s = Stats();
        Console.WriteLine($"store: requested {s.Requested}, completed {s.Completed}, hits {s.Hits} (waited {s.WaitedHits}, max {s.MaxWaitMs:F1} ms), misses {s.Misses}, unstarted {s.Unstarted}, dropped {s.Dropped}, expired {s.Expired}, errors {s.Errors}, worker {s.WorkMs:F0} ms");
        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }

    private static double Median(int runs, Action measured) => Median(runs, () => { }, () => { }, measured);
    private static double Median(int runs, Action ignored, Action setup, Action measured)
    {
        var times = new List<double>();
        for (int i = 0; i < runs; i++)
        {
            setup();
            var c = Stopwatch.StartNew(); measured(); times.Add(c.Elapsed.TotalMilliseconds);
        }
        times.Sort();
        return times[times.Count / 2];
    }
}
