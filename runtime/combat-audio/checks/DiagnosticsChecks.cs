using ByzantineCombatAudio;
using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Text.Json;
using System.Threading.Tasks;

internal static class DiagnosticsChecks
{
    private static void Check(bool value, string message) { if (!value) throw new Exception(message); }
    internal static void Run()
    {
        var originalCulture = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("fr-FR");
            using var parsed = JsonDocument.Parse(CombatTraceSink.Json(1, 1.25, "quote\"line\n", "clip", "Greek Ελληνικά \\ tab\t", "volume", .38f, "nan", double.NaN, "bool", true));
            Check(parsed.RootElement.GetProperty("ms").GetDouble() == 1.25 && parsed.RootElement.GetProperty("nan").ValueKind == JsonValueKind.Null &&
                parsed.RootElement.GetProperty("clip").GetString() == "Greek Ελληνικά \\ tab\t", "invariant valid JSON and exact Unicode/escaping");
        }
        finally { CultureInfo.CurrentCulture = originalCulture; }
        string path = Path.Combine(Path.GetTempPath(), "combat-trace-check-" + Guid.NewGuid() + ".jsonl");
        try
        {
            using (var sink = new CombatTraceSink(path))
                Parallel.For(0, 8000, i => sink.Record("fixture", "value", i));
            var lines = File.ReadAllLines(path).Select(line => JsonDocument.Parse(line)).ToArray();
            try
            {
                var rows = lines.Where(d => d.RootElement.GetProperty("kind").GetString() == "fixture").ToArray();
                Check(rows.Length == 8000 && rows.Select(d => d.RootElement.GetProperty("seq").GetInt64()).Distinct().Count() == 8000 &&
                    rows.Select(d => d.RootElement.GetProperty("value").GetInt32()).Distinct().Count() == 8000, "parallel producer lossless write and unique sequence IDs");
                Check(lines.Last().RootElement.GetProperty("dropped").GetInt64() == 0, "shutdown flush and loss reporting");
            }
            finally { foreach (var line in lines) line.Dispose(); }
        }
        finally { File.Delete(path); }
        path = Path.Combine(Path.GetTempPath(), "combat-trace-limit-" + Guid.NewGuid() + ".jsonl");
        try
        {
            using (var sink = new CombatTraceSink(path, eventLimit: 3))
            { for (int i = 0; i < 10; i++) sink.Record("limit", "i", i); Check(sink.Dropped == 7, "explicit event-limit loss count"); }
            Check(File.ReadAllLines(path).Length == 4, "three accepted events plus terminal loss summary");
        }
        finally { File.Delete(path); }
        var ledger = new AudioRepeatLedger();
        Check(ledger.Observe(1, 0, 100).Run == 1, "first clip");
        var second = ledger.Observe(1, 20, 100);
        Check(second.Run == 2 && second.Gap == 20 && second.Overlapping == 1 && second.SameClipOverlapping == 1, "repeat and same-clip temporal overlap");
        var third = ledger.Observe(2, 50, 100);
        Check(third.Run == 1 && third.Gap == null && third.Overlapping == 2 && third.SameClipOverlapping == 0, "different clip resets run");
        var fourth = ledger.Observe(1, 160, 100);
        Check(fourth.Gap == 140 && fourth.Overlapping == 0, "expiration and nonadjacent clip gap");
        string game = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Steam", "steamapps", "common", "Stronghold Crusader Definitive Edition");
        using var stream = File.OpenRead(Path.Combine(game, "Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll"));
        using var pe = new PEReader(stream); var md = pe.GetMetadataReader();
        var type = md.TypeDefinitions.Select(md.GetTypeDefinition).Single(t => md.GetString(t.Name) == "SFXManager");
        foreach (var expected in new[] { ("playSound", new byte[] { 8, 12, 12, 2 }), ("playSoundVariant", new byte[] { 8, 8, 12, 12, 2 }) })
        {
            var method = type.GetMethods().Select(md.GetMethodDefinition).Single(m => md.GetString(m.Name) == expected.Item1);
            var sig = md.GetBlobReader(method.Signature);
            Check(sig.ReadSignatureHeader().IsInstance && sig.ReadCompressedInteger() == expected.Item2.Length && sig.ReadByte() == 1 &&
                sig.ReadBytes(sig.RemainingBytes).SequenceEqual(expected.Item2) && method.RelativeVirtualAddress != 0, "installed bank signature " + expected.Item1);
        }
        Console.WriteLine("PASS: invariant escaped JSON; 8000 concurrent trace events lossless with unique IDs and shutdown flush; explicit event-limit losses; repeat/overlap expiry; installed managed bank hook signatures.");
    }
}
