using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Threading;
using ByzantinePerf02;

internal static class PrefetchChecks
{
    private static int checks;
    private static void Check(bool result, string label)
    {
        checks++;
        if (!result) throw new InvalidOperationException("FAILED: " + label);
    }
    private static string Hash(byte[] bytes)
    {
        using (SHA256 sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "");
    }
    private static VerifiedPagePrefetch.TakeState Take(VerifiedPagePrefetch cache,
        string path, string hash, out byte[] bytes, out Exception error)
    {
        return cache.TryTake(path, hash, 8, 12, out bytes, out error);
    }
    private static VerifiedPagePrefetch.TakeState Await(VerifiedPagePrefetch cache,
        string path, string hash, out byte[] bytes, out Exception error)
    {
        for (int i = 0; i < 500; i++)
        {
            var state = Take(cache, path, hash, out bytes, out error);
            if (state != VerifiedPagePrefetch.TakeState.Pending) return state;
            Thread.Sleep(10);
        }
        throw new TimeoutException("Background verification did not finish.");
    }
    private static string FileAt(string root, string name, byte[] bytes)
    {
        string path = Path.Combine(root, name);
        File.WriteAllBytes(path, bytes);
        return path;
    }
    private static void Main()
    {
        string root = Path.Combine(Path.GetTempPath(), "byz-perf02-prefetch-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try { Run(root); }
        finally { Directory.Delete(root, true); }
        Console.WriteLine("PASS " + checks + " prefetch assertions");
    }
    private static void Run(string root)
    {
        byte[] sample = Enumerable.Range(0, 4096).Select(i => (byte)(i * 73)).ToArray();
        string path = FileAt(root, "page.dds", sample), hash = Hash(sample);
        int validated = 0;
        Action<byte[], int, int> validate = (bytes, w, h) =>
        {
            Interlocked.Increment(ref validated);
            Check(w == 8 && h == 12 && bytes.SequenceEqual(sample), "validator sees exact bytes and dimensions");
        };
        using (var cache = new VerifiedPagePrefetch(8192, 2))
        {
            Check(cache.Request(path, hash, 8, 12, validate), "valid request accepted");
            Check(cache.Request(path, hash.ToLowerInvariant(), 8, 12, validate), "same request deduplicated");
            byte[] got; Exception error;
            Check(Await(cache, path, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Ready,
                "verified bytes become ready");
            Check(error == null && got.SequenceEqual(sample) && validated == 1, "one verified read and no failure");
            Check(cache.ReservedBytes == 0 && cache.EntryCount == 0, "take releases reservation");
            Check(Take(cache, path, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Missing,
                "one-time handoff");
        }
        using (var cache = new VerifiedPagePrefetch(8192, 2))
        {
            string wrong = Hash(new byte[] { 4, 5, 6 });
            Check(cache.Request(path, wrong, 8, 12, validate), "bad digest queued for validation");
            byte[] got; Exception error;
            Check(Await(cache, path, wrong, out got, out error) == VerifiedPagePrefetch.TakeState.Failed,
                "hash mismatch is a terminal failure");
            Check(got == null && error is InvalidDataException && validated == 1,
                "bad bytes never enter validator or ready cache");
        }
        using (var cache = new VerifiedPagePrefetch(8192, 2))
        using (var entered = new ManualResetEvent(false))
        using (var release = new ManualResetEvent(false))
        {
            Action<byte[], int, int> slow = (bytes, w, h) => { entered.Set(); release.WaitOne(); };
            Check(cache.Request(path, hash, 8, 12, slow), "bounded worker accepted first page");
            Check(entered.WaitOne(5000), "worker reached managed validation");
            string second = FileAt(root, "other.dds", sample);
            for (int i = 0; i < 1000; i++)
            {
                Check(cache.Request(second, hash, 8, 12, validate), "bounded queued request accepted");
                cache.Abandon(second, hash, 8, 12);
            }
            Check(cache.QueuedCount == 0 && cache.EntryCount == 1,
                "abandoned queued jobs cannot grow the queue");
            Check(cache.Request(second, hash, 8, 12, validate), "second reservation accepted");
            string third = FileAt(root, "third.dds", sample);
            Check(!cache.Request(third, hash, 8, 12, validate), "in-flight reservations block overflow");
            cache.Abandon(second, hash, 8, 12);
            byte[] got; Exception error;
            Check(Take(cache, path, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Pending,
                "consumer never blocks on pending worker");
            cache.Abandon(path, hash, 8, 12);
            Check(cache.ReservedBytes == sample.Length, "abandoned running read retains reservation");
            release.Set();
            for (int i = 0; i < 500 && cache.EntryCount != 0; i++) Thread.Sleep(10);
            Check(cache.EntryCount == 0 && cache.ReservedBytes == 0,
                "abandoned result is dropped after worker exits");
            Check(cache.Request(second, hash, 8, 12, validate), "capacity returns after abandonment");
            Check(Await(cache, second, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Ready,
                "next page verifies");
        }
        using (var cache = new VerifiedPagePrefetch(8192, 2))
        using (var entered = new ManualResetEvent(false))
        using (var release = new ManualResetEvent(false))
        {
            Action<byte[], int, int> slow = (bytes, w, h) => { entered.Set(); release.WaitOne(); };
            Check(cache.Request(path, hash, 8, 12, slow), "first page enters serialized worker");
            Check(entered.WaitOne(5000), "first page holds worker");
            string changed = FileAt(root, "changed.dds", sample);
            Check(cache.Request(changed, hash, 8, 12, validate), "second page queued");
            File.WriteAllBytes(changed, sample.Concat(new byte[] { 99 }).ToArray());
            release.Set();
            byte[] got; Exception error;
            Check(Await(cache, changed, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Failed,
                "file growth before queued read rejected");
            Check(error is InvalidDataException && got == null, "changed file never returned");
            Check(Await(cache, path, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Ready,
                "unchanged first page still succeeds");
        }
        using (var cache = new VerifiedPagePrefetch(8192, 2))
        {
            Check(cache.Request(path, hash, 8, 12, (b, w, h) =>
                { throw new InvalidDataException("bad header"); }), "header validation scheduled");
            byte[] got; Exception error;
            Check(Await(cache, path, hash, out got, out error) == VerifiedPagePrefetch.TakeState.Failed &&
                error is InvalidDataException && got == null, "header failure blocks handoff");
            Check(cache.Request(path, new string('A', 64), 8, 12, validate),
                "new digest remains a distinct request");
            Check(Await(cache, path, new string('A', 64), out got, out error) ==
                VerifiedPagePrefetch.TakeState.Failed, "second digest checked before cleanup");
        }
    }
}
