using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using ByzantinePerf02;

if (args.Length != 1 || !Directory.Exists(args[0]))
{
    Console.Error.WriteLine("Usage: PrefetchProbe <installed Vanguard/shields directory>");
    return 2;
}

string root = Path.GetFullPath(args[0]);
string manifestPath = Directory.EnumerateFiles(root, "manifest.json", SearchOption.AllDirectories)
    .OrderBy(x => x, StringComparer.Ordinal).First();
using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(manifestPath));
JsonElement page = manifest.RootElement.GetProperty("pages").EnumerateArray()
    .First(p => p.GetProperty("name").GetString() == "page0.png");
string directory = Path.GetDirectoryName(manifestPath)!;
string colourPath = Path.Combine(directory, page.GetProperty("name").GetString()!);
string colourHash = page.GetProperty("sha256").GetString()!;
string maskPath = Path.Combine(directory, page.GetProperty("mask").GetString()!);
string maskHash = page.GetProperty("maskSha256").GetString()!;
long total = new FileInfo(colourPath).Length + new FileInfo(maskPath).Length;
using var cache = new VerifiedPagePrefetch(Math.Max(128L * 1024 * 1024, total), 2);
var clock = Stopwatch.StartNew();
bool colourAccepted = cache.Request(colourPath, colourHash, 8, 12, (_, _, _) => { });
bool maskAccepted = cache.Request(maskPath, maskHash, 8, 12, (_, _, _) => { });
double requestMs = clock.Elapsed.TotalMilliseconds;
if (!colourAccepted || !maskAccepted) throw new InvalidOperationException("Fixture exceeds bounded prefetch capacity.");

long colourBytes = 0, maskBytes = 0;
double colourHandoffMs = 0, maskHandoffMs = 0;
while (colourBytes == 0 || maskBytes == 0)
{
    if (clock.Elapsed > TimeSpan.FromSeconds(20)) throw new TimeoutException("Offline prefetch timed out.");
    if (colourBytes == 0)
    {
        long start = Stopwatch.GetTimestamp();
        var state = cache.TryTake(colourPath, colourHash, 8, 12, out byte[] bytes, out Exception error);
        double callMs = (Stopwatch.GetTimestamp() - start) * 1000d / Stopwatch.Frequency;
        if (state == VerifiedPagePrefetch.TakeState.Failed) throw error;
        if (state == VerifiedPagePrefetch.TakeState.Ready)
        { colourBytes = bytes.LongLength; colourHandoffMs = callMs; }
    }
    if (maskBytes == 0)
    {
        long start = Stopwatch.GetTimestamp();
        var state = cache.TryTake(maskPath, maskHash, 8, 12, out byte[] bytes, out Exception error);
        double callMs = (Stopwatch.GetTimestamp() - start) * 1000d / Stopwatch.Frequency;
        if (state == VerifiedPagePrefetch.TakeState.Failed) throw error;
        if (state == VerifiedPagePrefetch.TakeState.Ready)
        { maskBytes = bytes.LongLength; maskHandoffMs = callMs; }
    }
    if (colourBytes == 0 || maskBytes == 0) Thread.Sleep(10);
}

Console.WriteLine(JsonSerializer.Serialize(new
{
    schema = "perf02-prefetch-probe/1",
    scope = "one exact installed Vanguard page0 PNG pair; managed I/O and SHA256 only; no Unity, decode, upload or game frame",
    runtime = System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,
    bank = Path.GetRelativePath(root, directory).Replace('\\', '/'),
    bytes = colourBytes + maskBytes,
    request_ms = requestMs,
    background_ready_ms = clock.Elapsed.TotalMilliseconds,
    colour_handoff_ms = colourHandoffMs,
    mask_handoff_ms = maskHandoffMs,
    reserved_bytes_after_handoff = cache.ReservedBytes
}, new JsonSerializerOptions { WriteIndented = true }));
return 0;
