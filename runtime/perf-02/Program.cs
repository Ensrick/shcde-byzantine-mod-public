// Offline PERF-02 probe. Replays only the installed loader's File.ReadAllBytes +
// SHA256.ComputeHash/BitConverter verification on real Vanguard shield page 0
// pairs. It deliberately has no Unity/game dependency and never writes the art.
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 1 || !Directory.Exists(args[0]))
{
    Console.Error.WriteLine("Usage: ReadHashProbe <installed Vanguard/shields directory>");
    return 2;
}

var root = Path.GetFullPath(args[0]);
var files = Directory.EnumerateFiles(root, "manifest.json", SearchOption.AllDirectories)
    .Select(path => (Path: path, Manifest: JsonDocument.Parse(File.ReadAllText(path))))
    .Select(entry =>
    {
        var page = entry.Manifest.RootElement.GetProperty("pages").EnumerateArray()
            .FirstOrDefault(p => p.GetProperty("name").GetString() == "page0.png");
        if (page.ValueKind == JsonValueKind.Undefined)
            throw new InvalidDataException("Missing page0 in " + entry.Path);
        return new Pair(
            Path.GetRelativePath(root, Path.GetDirectoryName(entry.Path)!).Replace('\\', '/'),
            Path.Combine(Path.GetDirectoryName(entry.Path)!, page.GetProperty("name").GetString()!),
            page.GetProperty("sha256").GetString()!,
            Path.Combine(Path.GetDirectoryName(entry.Path)!, page.GetProperty("mask").GetString()!),
            page.GetProperty("maskSha256").GetString()!);
    })
    .OrderBy(p => p.Bank, StringComparer.Ordinal)
    .ToArray();

if (files.Length == 0)
    throw new InvalidDataException("No Vanguard shield page0 pairs found under " + root);

var rows = new List<Sample>();
for (var pass = 0; pass < 3; pass++)
{
    foreach (var pair in files)
    {
        var colour = Verify(pair.ColourPath, pair.ColourHash);
        var mask = Verify(pair.MaskPath, pair.MaskHash);
        rows.Add(new Sample(pass, pair.Bank, colour.Bytes + mask.Bytes,
            colour.ReadMs + mask.ReadMs, colour.HashMs + mask.HashMs));
    }
}

var measured = rows.Where(r => r.Pass > 0).ToArray();
static double Median(IEnumerable<double> values)
{
    var a = values.OrderBy(v => v).ToArray();
    return a.Length % 2 == 1 ? a[a.Length / 2] : (a[a.Length / 2 - 1] + a[a.Length / 2]) / 2;
}

Console.WriteLine(JsonSerializer.Serialize(new
{
    schema = "perf02-read-hash-probe/1",
    probe = "File.ReadAllBytes plus installed-style SHA256 on actual Vanguard shield page0 colour/mask pairs; no Unity decode, material, sprite, GPU upload or game frame",
    runtime = System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,
    banks = files.Length,
    warmup_passes = 1,
    measured_passes = 2,
    median_read_ms = Median(measured.Select(r => r.ReadMs)),
    median_hash_ms = Median(measured.Select(r => r.HashMs)),
    median_total_ms = Median(measured.Select(r => r.ReadMs + r.HashMs)),
    max_total_ms = measured.Max(r => r.ReadMs + r.HashMs),
    samples = rows.Select(r => new { pass = r.Pass, bank = r.Bank, bytes = r.Bytes,
        read_ms = r.ReadMs, hash_ms = r.HashMs, total_ms = r.ReadMs + r.HashMs })
}, new JsonSerializerOptions { WriteIndented = true }));
return 0;

static (long Bytes, double ReadMs, double HashMs) Verify(string path, string expected)
{
    var readStart = Stopwatch.GetTimestamp();
    var bytes = File.ReadAllBytes(path);
    var hashStart = Stopwatch.GetTimestamp();
    using var sha = SHA256.Create();
    var actual = BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "");
    var hashEnd = Stopwatch.GetTimestamp();
    if (!string.Equals(actual, expected, StringComparison.OrdinalIgnoreCase))
        throw new InvalidDataException("Manifest hash mismatch for " + path);
    return (bytes.LongLength,
        (hashStart - readStart) * 1000.0 / Stopwatch.Frequency,
        (hashEnd - hashStart) * 1000.0 / Stopwatch.Frequency);
}

internal sealed record Pair(string Bank, string ColourPath, string ColourHash, string MaskPath, string MaskHash);
internal sealed record Sample(int Pass, string Bank, long Bytes, double ReadMs, double HashMs);
