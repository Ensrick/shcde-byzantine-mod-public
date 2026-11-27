// MonoBench <art dir> <pillow.json>: per-file read / SHA-256 / ARGB32 decode timings and 1/2/3-thread wall times for
// the 44 installed Hospitaller pages, with every decoded page compared to Pillow. Run inside the game's embedded Mono
// with run_game_mono_bench.py (the in-game self-check picked ARGB32). Timings only; nothing is uploaded or drawn.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Threading;
using HospitallerTest;

internal static class Program
{
    private static int Main(string[] args)
    {
        string art = args[0];
        var expected = new Dictionary<string, string>();
        foreach (Match m in Regex.Matches(File.ReadAllText(args[1]), "\"(page_[0-9]+(?:_m)?\\.png)\": \\{[^}]*?\"argb\": \"([0-9a-f]{64})\""))
            expected[m.Groups[1].Value] = m.Groups[2].Value;
        string[] files = expected.Keys.OrderBy(k => k, StringComparer.Ordinal).ToArray();
        Console.WriteLine($"runtime {Type.GetType("Mono.Runtime")?.GetMethod("GetDisplayName", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static)?.Invoke(null, null) ?? Environment.Version.ToString()}; SHA256.Create() = {SHA256.Create().GetType().FullName}; {files.Length} files; {Environment.ProcessorCount} logical CPUs");
        // Warm the JIT and the file cache once.
        Run(files.Take(2).ToArray(), art, expected, 1, true, out _, out _);
        Run(files, art, expected, 1, true, out _, out int ok); // correctness pass: every decoded page against Pillow
        double wall1 = Run(files, art, expected, 1, false, out var rows, out _);
        double read = rows.Sum(r => r.Item2), sha = rows.Sum(r => r.Item3), decode = rows.Sum(r => r.Item4);
        Console.WriteLine($"{ok}/{files.Length} decoded pages equal Pillow ARGB32 (correctness pass)");
        Console.WriteLine($"1 thread: wall {wall1:F0} ms; read {read:F0} ms, SHA-256 {sha:F0} ms, decode {decode:F0} ms; per file mean {(read + sha + decode) / files.Length:F0} ms, slowest {rows.Max(r => r.Item2 + r.Item3 + r.Item4):F0} ms");
        foreach (var r in rows.OrderByDescending(r => r.Item2 + r.Item3 + r.Item4).Take(3))
            Console.WriteLine($"  slow: {r.Item1} read {r.Item2:F1} sha {r.Item3:F1} decode {r.Item4:F1} ms");
        foreach (int threads in new[] { 2, 3 })
        {
            double wall = Run(files, art, expected, threads, false, out _, out _);
            Console.WriteLine($"{threads} threads (BelowNormal): wall {wall:F0} ms");
        }
        return ok == files.Length ? 0 : 1;
    }

    private static double Run(string[] files, string art, Dictionary<string, string> expected, int threads, bool verify,
        out List<Tuple<string, double, double, double>> rows, out int ok)
    {
        var results = new List<Tuple<string, double, double, double>>();
        int next = -1, good = 0, failures = 0;
        var clock = Stopwatch.StartNew();
        var workers = Enumerable.Range(0, threads).Select(index => new Thread(() =>
        {
            byte[] buffer = null;
            for (int i; (i = Interlocked.Increment(ref next)) < files.Length;)
            {
                var c = Stopwatch.StartNew();
                byte[] encoded = File.ReadAllBytes(Path.Combine(art, files[i]));
                double r = c.Elapsed.TotalMilliseconds; c.Restart();
                using (var s = SHA256.Create()) s.ComputeHash(encoded);
                double h = c.Elapsed.TotalMilliseconds; c.Restart();
                bool decoded = PngDecoder.TryDecode(encoded, true, n => buffer != null && buffer.Length == n ? buffer : (buffer = new byte[n]), out byte[] px, out _, out _, out string why);
                double d = c.Elapsed.TotalMilliseconds;
                string digest;
                if (!verify) digest = expected[files[i]];
                else using (var s = SHA256.Create()) digest = decoded ? BitConverter.ToString(s.ComputeHash(px)).Replace("-", "").ToLowerInvariant() : "";
                lock (results) { results.Add(Tuple.Create(files[i], r, h, d)); if (digest == expected[files[i]]) good++; else if (failures++ < 3) Console.WriteLine($"  {files[i]}: decoded={decoded} reason={why}"); }
            }
        }) { IsBackground = true, Priority = ThreadPriority.BelowNormal }).ToList();
        workers.ForEach(t => t.Start());
        workers.ForEach(t => t.Join());
        rows = results; ok = good;
        return clock.Elapsed.TotalMilliseconds;
    }
}
