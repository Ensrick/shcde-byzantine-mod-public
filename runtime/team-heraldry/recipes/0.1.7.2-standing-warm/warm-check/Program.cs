// WarmCheck --heraldry <built ByzantineTeamHeraldry DLL> --game <game folder> [--files 60]
// Heraldry 0.1.7.2 (PERF-02c) offline check and estimate. Two fresh copy sets of real installed standing DDS files (never
// opened before in this form): set A is header-read cold, exactly as the Unity thread reads a DDS header (open, 148
// bytes); set B is first read by the real StandingPreview.Warm of the built DLL, then header-read the same way.
// Also checks that Warm reads every file fully, counts failures, and keeps nothing. Not a game or Mono measurement.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;

internal static class Program
{
    private static int pass, fail;
    private static void Check(bool ok, string what) { if (ok) pass++; else { fail++; Console.WriteLine("FAIL " + what); } }

    private static int Main(string[] args)
    {
        var a = new Dictionary<string, string>();
        for (int i = 0; i + 1 < args.Length; i += 2) a[args[i]] = args[i + 1];
        string game = a["--game"];
        int count = a.ContainsKey("--files") ? int.Parse(a["--files"]) : 60;
        string[] dirs = { Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed"), Path.Combine(game, "BepInEx", "core"),
            Path.Combine(game, "BepInEx", "plugins", "000shcdese") };
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
        {
            string name = new AssemblyName(e.Name).Name;
            foreach (string d in dirs) { string p = Path.Combine(d, name + ".dll"); if (File.Exists(p)) return Assembly.LoadFrom(p); }
            return null;
        };
        string source = Path.Combine(game, "BepInEx", "plugins", "ByzantineTeamHeraldry");
        string[] originals = Directory.GetFiles(source, "*.dds").OrderBy(f => f, StringComparer.OrdinalIgnoreCase).Take(count).ToArray();
        string work = Path.Combine(Path.GetTempPath(), "heraldry-warm-check-" + Process.GetCurrentProcess().Id);
        string setA = Path.Combine(work, "A"), setB = Path.Combine(work, "B");
        Directory.CreateDirectory(setA); Directory.CreateDirectory(setB);
        try
        {
            foreach (string f in originals) { File.Copy(f, Path.Combine(setA, Path.GetFileName(f))); File.Copy(f, Path.Combine(setB, Path.GetFileName(f))); }
            string[] a1 = originals.Select(f => Path.Combine(setA, Path.GetFileName(f))).ToArray();
            string[] b1 = originals.Select(f => Path.Combine(setB, Path.GetFileName(f))).ToArray();
            long total = originals.Sum(f => new FileInfo(f).Length);

            double[] cold = a1.Select(HeaderRead).ToArray();

            Type preview = Assembly.LoadFrom(a["--heraldry"]).GetType("ByzantineTeamHeraldry.StandingPreview", true);
            MethodInfo warm = preview.GetMethod("Warm", BindingFlags.NonPublic | BindingFlags.Static);
            FieldInfo files = preview.GetField("WarmedFiles", BindingFlags.NonPublic | BindingFlags.Static);
            FieldInfo bytes = preview.GetField("WarmedBytes", BindingFlags.NonPublic | BindingFlags.Static);
            FieldInfo failures = preview.GetField("WarmFailures", BindingFlags.NonPublic | BindingFlags.Static);
            var clock = Stopwatch.StartNew();
            warm.Invoke(null, new object[] { b1.Concat(new[] { Path.Combine(setB, "missing.dds") }).ToArray() });
            double warmMs = clock.Elapsed.TotalMilliseconds;
            Check((int)files.GetValue(null) == b1.Length, $"Warm read every file ({files.GetValue(null)} of {b1.Length})");
            Check((long)bytes.GetValue(null) == total, $"Warm read every byte ({bytes.GetValue(null)} of {total})");
            Check((int)failures.GetValue(null) == 1, "a missing file is counted as a failure, the rest continue");
            double[] warmed = b1.Select(HeaderRead).ToArray();

            Func<double[], string> stats = v => { var s = v.OrderBy(x => x).ToArray(); return $"median {s[s.Length / 2]:0.000} ms, p90 {s[(int)(s.Length * 0.9)]:0.000}, max {s[s.Length - 1]:0.000}, sum {v.Sum():0.0} ms"; };
            Console.WriteLine($"{originals.Length} standing files, {total / 1024} KiB");
            Console.WriteLine("header read, fresh copies never opened: " + stats(cold));
            Console.WriteLine($"background Warm of the same number of fresh copies: {warmMs:0.0} ms on its own thread");
            Console.WriteLine("header read after Warm:                 " + stats(warmed));
            Check(warmed.Sum() <= cold.Sum(), "header reads after Warm are not slower in total");
        }
        finally { try { Directory.Delete(work, true); } catch (Exception) { } }
        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }

    // The Unity thread's ArtScopeGuard.ReadPrefix -> DdsHeader.ReadPrefix: open the file and read its 148-byte header.
    private static double HeaderRead(string path)
    {
        var clock = Stopwatch.StartNew();
        using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 4096))
        {
            var buffer = new byte[148];
            int read = 0;
            while (read < buffer.Length) { int n = stream.Read(buffer, read, buffer.Length - read); if (n == 0) break; read += n; }
        }
        return clock.Elapsed.TotalMilliseconds;
    }
}
