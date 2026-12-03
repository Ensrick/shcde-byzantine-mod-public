// FirstUseChecks --game <game folder> --units <built ByzantineUnits DLL> --preview <built ByzantinePreview DLL>
// PERF-02b offline checks (Units 0.1.77.3, Preview 0.1.18.4), no Unity call, no game write:
//   1. FirstUseBudget.Decide for every state combination the pump and the draw path can meet;
//   2. the per-frame upload slot, inside one assembly and across the two real built plugin DLLs (each compiles its own copy);
//   3. DdsTexture.PrefetchState on the real loader with real installed DDS pages: absent, pending, ready, taken, failed;
//   4. a replay of one frame sequence through Decide + the slot: never more than one first-use upload per frame.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using ByzantineStartupArt;
using ByzantineTroopDds;

internal static class Program
{
    private static int pass, fail;
    private static void Check(bool ok, string what) { if (ok) pass++; else { fail++; Console.WriteLine("FAIL " + what); } }
    private const int A = FirstUseBudget.Absent, P = FirstUseBudget.Pending, R = FirstUseBudget.Ready, F = FirstUseBudget.Failed;

    private static int Main(string[] args)
    {
        var a = new Dictionary<string, string>();
        for (int i = 0; i + 1 < args.Length; i += 2) a[args[i]] = args[i + 1];
        string game = a["--game"];

        Console.WriteLine("== 1. decisions");
        Check(FirstUseBudget.Decide(true, false, A, A, false, 0) == FirstUseBudget.Step.Done, "realized page: done");
        Check(FirstUseBudget.Decide(false, false, P, P, true, 0) == FirstUseBudget.Step.Wait, "colour still reading: wait (no Unity-thread read)");
        Check(FirstUseBudget.Decide(false, false, A, R, true, 0) == FirstUseBudget.Step.Wait, "colour not in the store yet: wait");
        Check(FirstUseBudget.Decide(false, false, R, P, true, 0) == FirstUseBudget.Step.UploadColour, "colour verified: upload colour while the mask reads");
        Check(FirstUseBudget.Decide(false, false, R, R, false, 0) == FirstUseBudget.Step.Wait, "frame's upload already used: wait");
        Check(FirstUseBudget.Decide(false, true, R, P, true, 0) == FirstUseBudget.Step.Wait, "colour up, mask reading: wait");
        Check(FirstUseBudget.Decide(false, true, R, R, true, 0) == FirstUseBudget.Step.UploadMask, "colour up, mask verified: upload mask and publish");
        Check(FirstUseBudget.Decide(false, false, F, R, true, 0) == FirstUseBudget.Step.UploadColour, "failed background read: the upload's own verified read reports it");
        // Units 0.1.77.8 / Preview 0.1.18.8: no Unity-thread read while the files are queued or being read.
        Check(FirstUseBudget.Decide(false, false, P, P, false, FirstUseBudget.MaxWaitFrames + 1) == FirstUseBudget.Step.Wait,
            "still reading past 45 frames: waits (no Unity-thread read)");
        Check(FirstUseBudget.Decide(false, false, A, A, true, FirstUseBudget.MaxWaitFrames + 50) == FirstUseBudget.Step.Wait,
            "not in the store past 45 frames: re-requested by the caller, waits");
        Check(FirstUseBudget.Decide(false, false, R, P, false, FirstUseBudget.MaxWaitFrames) == FirstUseBudget.Step.Wait,
            "colour read, frame's upload used, at 45 frames: still waits for the shared upload");
        Check(FirstUseBudget.Decide(false, false, R, P, false, FirstUseBudget.MaxWaitFrames + 1) == FirstUseBudget.Step.UploadColour,
            "colour read, past 45 frames: uploads although the frame's shared upload is used");
        Check(FirstUseBudget.Decide(false, true, R, R, false, FirstUseBudget.MaxWaitFrames + 1) == FirstUseBudget.Step.UploadMask,
            "mask read, past 45 frames: uploads and publishes");
        Check(FirstUseBudget.Decide(false, false, P, P, false, FirstUseBudget.MaxStallFrames) == FirstUseBudget.Step.Wait,
            "at the stall bound: still waits");
        Check(FirstUseBudget.Decide(false, false, P, P, false, FirstUseBudget.MaxStallFrames + 1) == FirstUseBudget.Step.Synchronous,
            "past 600 frames (stalled disk): synchronous, as before");

        Console.WriteLine("== 2. per-frame upload slot");
        AppDomain.CurrentDomain.SetData(FirstUseBudget.Slot, null);
        Check(FirstUseBudget.IsAvailable(100) && FirstUseBudget.TryConsume(100), "first first-use upload of frame 100");
        Check(!FirstUseBudget.IsAvailable(100) && !FirstUseBudget.TryConsume(100), "second one in frame 100 waits");
        Check(FirstUseBudget.TryConsume(101), "next frame has a new slot");
        FirstUseBudget.Consume(102);
        Check(!FirstUseBudget.TryConsume(102), "a synchronous realization in frame 102 uses the frame's slot");
        AppDomain.CurrentDomain.SetData(FirstUseBudget.Slot, null);
        try
        {
            string[] dirs = { Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), Path.Combine(game, "BepInEx", "core"),
                Path.Combine(game, "BepInEx", "plugins", "000shcdese") };
            AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
            {
                string name = new AssemblyName(e.Name).Name;
                foreach (string d in dirs) { string p = Path.Combine(d, name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); }
                return null;
            };
            Func<string, MethodInfo> consume = dll => Assembly.LoadFrom(dll).GetType("ByzantineStartupArt.FirstUseBudget", true)
                .GetMethod("TryConsume", BindingFlags.NonPublic | BindingFlags.Static);
            MethodInfo units = consume(a["--units"]), preview = consume(a["--preview"]);
            Check(units.DeclaringType.Assembly != preview.DeclaringType.Assembly && units.DeclaringType.Assembly != typeof(FirstUseBudget).Assembly,
                "three separate compiled copies (built Units, built Preview, this check)");
            bool u1 = (bool)units.Invoke(null, new object[] { 500 }), p1 = (bool)preview.Invoke(null, new object[] { 500 });
            bool p2 = (bool)preview.Invoke(null, new object[] { 501 }), u2 = (bool)units.Invoke(null, new object[] { 501 });
            Check(u1 && !p1, "built Units takes frame 500's upload; built Preview then waits");
            Check(p2 && !u2, "built Preview takes frame 501's upload; built Units then waits");
            Check(!FirstUseBudget.TryConsume(501), "the slot is one per process, not per assembly");
        }
        catch (Exception ex) { Check(false, "built DLL slot check: " + (ex.InnerException ?? ex).Message); }

        Console.WriteLine("== 3. PrefetchState on the real loader");
        string root = Path.Combine(game, "BepInEx", "plugins", "ByzantineUnits", "units", "Cataphract", "body_knight");
        Func<string, (string Path, string Hash, int W, int H)> describe = path =>
        {
            var (w, h) = DdsHeader.Size(DdsHeader.ReadPrefix(path), Path.GetFileName(path));
            using (var sha = SHA256.Create())
                return (path, BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-", "").ToLowerInvariant(), w, h);
        };
        var colour = describe(Path.Combine(root, "page1.dds"));
        Check(DdsTexture.PrefetchState(colour.Path, colour.Hash, colour.W, colour.H) == A, "absent before any request");
        DdsTexture.Prefetch(colour.Path, colour.Hash, colour.W, colour.H);
        int early = DdsTexture.PrefetchState(colour.Path, colour.Hash, colour.W, colour.H);
        Check(early == P || early == R, "pending (or already verified) right after the request");
        var clock = Stopwatch.StartNew();
        while (DdsTexture.PrefetchState(colour.Path, colour.Hash, colour.W, colour.H) == P && clock.ElapsedMilliseconds < 20000) Thread.Sleep(1);
        double readyMs = clock.Elapsed.TotalMilliseconds;
        Check(DdsTexture.PrefetchState(colour.Path, colour.Hash, colour.W, colour.H) == R, $"ready after the background read and hash ({readyMs:0.0} ms here)");
        Check(DdsTexture.PrefetchState(colour.Path, colour.Hash, colour.W, colour.H) == R, "querying does not take it");
        ArtEvidence.Rows.Clear();
        byte[] taken = DdsTexture.ReadVerified(colour.Path, colour.Hash, colour.W, colour.H);
        Check(taken.Length == new FileInfo(colour.Path).Length && ArtEvidence.Rows.Count == 1 && ArtEvidence.Rows[0].Stage == "prefetch-take",
            "a ready entry is taken by ReadVerified without a read or hash row");
        Check(DdsTexture.PrefetchState(colour.Path, colour.Hash, colour.W, colour.H) == A, "absent again after the take");
        string wrong = new string('0', 64);
        DdsTexture.Prefetch(colour.Path, wrong, colour.W, colour.H);
        clock.Restart();
        while (DdsTexture.PrefetchState(colour.Path, wrong, colour.W, colour.H) == P && clock.ElapsedMilliseconds < 20000) Thread.Sleep(1);
        Check(DdsTexture.PrefetchState(colour.Path, wrong, colour.W, colour.H) == F, "a refused background read reports failed (the taker re-reads and reports it)");

        Console.WriteLine("== 4. frame replay through Decide and the slot");
        // Three first-use pages wanted in the same frame (the S1 #42 shape: two Sentinel pages; plus a Preview page), bytes
        // verified after 1 frame; at most one upload per frame across all of them; each page needs exactly two uploads.
        AppDomain.CurrentDomain.SetData(FirstUseBudget.Slot, null);
        var pages = new[] { new SimPage("units page2", 1), new SimPage("units page21", 1), new SimPage("preview page0", 2) };
        int frame = 1000, maxUploadsInFrame = 0, frames = 0;
        while (pages.Any(p => !p.Realized) && frames < 20)
        {
            int uploads = 0;
            foreach (SimPage page in pages)
            {
                int colourState = frames >= page.BytesAfter ? R : P;
                FirstUseBudget.Step step = FirstUseBudget.Decide(page.Realized, page.ColourUp, colourState, colourState,
                    FirstUseBudget.IsAvailable(frame), frames);
                if (step == FirstUseBudget.Step.UploadColour && FirstUseBudget.TryConsume(frame)) { page.ColourUp = true; uploads++; }
                else if (step == FirstUseBudget.Step.UploadMask && FirstUseBudget.TryConsume(frame)) { page.Realized = true; page.ReadyFrame = frames; uploads++; }
            }
            maxUploadsInFrame = Math.Max(maxUploadsInFrame, uploads);
            frame++; frames++;
        }
        Check(maxUploadsInFrame == 1, "never more than one first-use upload per frame");
        Check(pages.All(p => p.Realized) && frames == 7, $"three pages realized after {frames} frames (bytes after 1-2 frames, then 2 uploads each)");
        Console.WriteLine("  ready after frames: " + string.Join(", ", pages.Select(p => p.Name + " " + p.ReadyFrame)));

        Console.WriteLine("== 5. page buffer pool (PERF-02d)");
        {
            int big = DdsBufferPool.MinimumBytes * 2;
            byte[] first = DdsBufferPool.Rent(big);
            DdsBufferPool.Return(first);
            Check(ReferenceEquals(DdsBufferPool.Rent(big), first), "a returned page buffer is reused for the same length");
            DdsBufferPool.Return(first); DdsBufferPool.Return(first);
            byte[] again = DdsBufferPool.Rent(big), other = DdsBufferPool.Rent(big);
            Check(ReferenceEquals(again, first) && !ReferenceEquals(other, first), "a double return hands the buffer out once");
            DdsBufferPool.Return(again); DdsBufferPool.Return(other);
            byte[] foreign = new byte[big];
            long returnedBefore = DdsBufferPool.Returned;
            DdsBufferPool.Return(foreign);
            Check(DdsBufferPool.Returned == returnedBefore, "a buffer the pool did not issue is ignored");
            byte[] small = DdsBufferPool.Rent(1024);
            DdsBufferPool.Return(small);
            Check(!ReferenceEquals(DdsBufferPool.Rent(1024), small), "buffers under 1 MiB are not pooled");
            var many = Enumerable.Range(0, 6).Select(_ => DdsBufferPool.Rent(big + 16)).ToArray();
            foreach (byte[] b in many) DdsBufferPool.Return(b);
            Check(DdsBufferPool.Free <= DdsBufferPool.MaxPooled, $"at most {DdsBufferPool.MaxPooled} buffers kept ({DdsBufferPool.Free}), the largest");
            // A real page read through the loader: a refused hash returns its buffer, and the next read reuses it.
            long reusedBefore = DdsBufferPool.Reused;
            try { DdsTexture.ReadVerified(colour.Path, new string('0', 64), colour.W, colour.H); } catch (InvalidDataException) { }
            byte[] read = DdsTexture.ReadVerified(colour.Path, colour.Hash, colour.W, colour.H);
            Check(DdsBufferPool.Reused > reusedBefore && DdsBufferPool.LogicalLength(read) == new FileInfo(colour.Path).Length &&
                  read.Take(DdsBufferPool.LogicalLength(read)).SequenceEqual(File.ReadAllBytes(colour.Path)), "a refused read returns its buffer; the next verified read reuses it with the file's exact bytes");
            for (int i = 0; i < read.Length; i++) read[i] = 0xFF;          // stale bytes of "an earlier page"
            DdsBufferPool.Return(read);
            // PERF-02e: a smaller page file takes a larger free buffer; only its own length is hashed, checked and handed on.
            string unitsRoot = Path.Combine(game, "BepInEx", "plugins", "ByzantineUnits", "units");
            var pageFiles = Directory.GetFiles(unitsRoot, "page*.dds", SearchOption.AllDirectories)
                .Select(f => new FileInfo(f)).Where(f => f.Length >= DdsBufferPool.MinimumBytes).GroupBy(f => f.Length)
                .Select(g => g.First()).OrderByDescending(f => f.Length).ToList();
            var large = describe(pageFiles.First().FullName); var smaller = describe(pageFiles.First(f => f.Length < pageFiles.First().Length).FullName);
            byte[] big2 = DdsTexture.ReadVerified(large.Path, large.Hash, large.W, large.H);
            for (int i = 0; i < big2.Length; i++) big2[i] = 0xFF;          // stale bytes of "an earlier page"
            DdsBufferPool.Return(big2);
            byte[] reusedBigger = DdsTexture.ReadVerified(smaller.Path, smaller.Hash, smaller.W, smaller.H);
            int logical = DdsBufferPool.LogicalLength(reusedBigger);
            byte[] file = File.ReadAllBytes(smaller.Path);
            Check((ReferenceEquals(reusedBigger, big2) || ReferenceEquals(reusedBigger, read)) && reusedBigger.Length > file.Length && logical == file.Length,
                $"a {file.Length}-byte page reuses the free {big2.Length}-byte buffer and reports its own length");
            Check(reusedBigger.Take(logical).SequenceEqual(file), "the file's bytes fill [0, length); its hash passed over exactly that range");
            Check(reusedBigger.Skip(logical).All(b => b == 0xFF), "the trailing bytes are left untouched (never part of this file)");
            DdsBufferPool.Return(reusedBigger);
            Check(DdsBufferPool.LogicalLength(new byte[DdsBufferPool.MinimumBytes * 2]) == DdsBufferPool.MinimumBytes * 2, "a foreign array reports its own length");
            try { DdsTexture.ReadVerified(smaller.Path, new string('1', 64), smaller.W, smaller.H); Check(false, "wrong hash refused"); }
            catch (InvalidDataException) { Check(true, "a wrong hash is still refused when the buffer is reused"); }
            Console.WriteLine($"  pool: rented {DdsBufferPool.Rented}, reused {DdsBufferPool.Reused}, returned {DdsBufferPool.Returned}, dropped {DdsBufferPool.Dropped}, free {DdsBufferPool.Free}");
        }

        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }

    private sealed class SimPage
    {
        internal readonly string Name; internal readonly int BytesAfter;
        internal bool ColourUp, Realized; internal int ReadyFrame = -1;
        internal SimPage(string name, int bytesAfter) { Name = name; BytesAfter = bytesAfter; }
    }
}
