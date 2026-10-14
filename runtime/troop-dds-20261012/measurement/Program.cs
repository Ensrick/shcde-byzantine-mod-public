using System.Diagnostics;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using Pfim;
using Pfim.dds;

// Pure offline worker: never loads SHCDESE, Unity or a plugin/game entrypoint.
internal static class Program
{
    private const string ExpectedPfim = "5041386a568bd5729b416998fd7b6dffe4c01affbdd0e443ca5c80a975883499";
    private const string ExpectedHashHelper = "0897f53df06917d3163ec64bd7004efcae1ae8333f1c191d835917a5a83189f0";
    private const string ExpectedDrawing = "44331612f7bdb7f4efe6656f9ccae4e9fe5dceddbf3c36c63393aaa96acb11cb";
    private const string ExpectedGdiPlus = "a010137a9f89d49a484a0603f0e35a19195305002c857f313f857be662e1ab92";
    private static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower };
    private static int Main(string[] args)
    {
        try
        {
            if (args.Length != 3 || args[0] is not ("parse" or "parse-uncompressed" or "png" or "hash"))
                throw new ArgumentException("parse/parse-uncompressed <DDS> <SHA>; png <PNG> <SHA>; hash <job JSON> <helper DLL>");
            if(args[0] is "png" or "parse-uncompressed") RequireOrdinaryUncompressedNtfs(args[1]);
            object result = args[0] == "png" ? Png(args[1],args[2]) :
                args[0] is "parse" or "parse-uncompressed" ? Parse(args[1], args[2]) : Hash(args[1], args[2]);
            if(args[0] is "png" or "parse-uncompressed")
            {
                var record=JsonSerializer.SerializeToElement(result,Json).EnumerateObject()
                    .ToDictionary(p=>p.Name,p=>p.Value);
                record["worker_sha256"]=JsonSerializer.SerializeToElement(FileDigest(typeof(Program).Assembly.Location));
                record["runtime_host_sha256"]=JsonSerializer.SerializeToElement(FileDigest(Environment.ProcessPath!));
                record["corelib_sha256"]=JsonSerializer.SerializeToElement(FileDigest(typeof(object).Assembly.Location));
                record["process_architecture"]=JsonSerializer.SerializeToElement(RuntimeInformation.ProcessArchitecture.ToString());
                record["ordinary_uncompressed_ntfs_sample"]=JsonSerializer.SerializeToElement(true);
                record["memory_after_disposal_before_serialization"]=JsonSerializer.SerializeToElement(Memory(),Json);
                record["final_serialization_peak_observed"]=JsonSerializer.SerializeToElement(false);
                Console.WriteLine(JsonSerializer.Serialize(record,Json));
            }
            else Console.WriteLine(JsonSerializer.Serialize(result, Json));
            return 0;
        }
        catch (Exception error)
        {
            while (error is TargetInvocationException { InnerException: not null }) error = error.InnerException;
            Console.Error.WriteLine(error);
            return 1;
        }
    }

    private static object Png(string file,string expected)
    {
        string drawing=typeof(System.Drawing.Bitmap).Assembly.Location;
        string gdi=Path.Combine(Environment.SystemDirectory,"gdiplus.dll");
        if(Digest(File.ReadAllBytes(drawing))!=ExpectedDrawing || Digest(File.ReadAllBytes(gdi))!=ExpectedGdiPlus)
            throw new InvalidDataException("PNG decoder differs from the pinned installed WindowsDesktop/GDI+ stack.");
        if(new FileInfo(file).Length>128*1024*1024) throw new InvalidDataException("Worker file bound exceeded.");
        object before=Memory(); var watch=Stopwatch.StartNew();
        byte[] encoded=File.ReadAllBytes(file);
        double readMs=watch.Elapsed.TotalMilliseconds; watch.Restart();
        using PngPreparation png=PngPreparation.Open(encoded);
        double decodeMs=watch.Elapsed.TotalMilliseconds; watch.Restart();
        byte[] rgba=png.ExportRgba();
        GCHandle pin=GCHandle.Alloc(rgba,GCHandleType.Pinned);
        try { if(pin.AddrOfPinnedObject()==IntPtr.Zero) throw new InvalidDataException("Null RGBA pointer."); }
        finally { pin.Free(); }
        double prepMs=watch.Elapsed.TotalMilliseconds;
        object after=Memory(); string actual=Digest(encoded);
        if(!string.Equals(actual,expected,StringComparison.OrdinalIgnoreCase) || rgba.LongLength!=(long)png.Width*png.Height*4)
            throw new InvalidDataException("PNG identity or RGBA byte count differs.");
        using Process ownProcess=Process.GetCurrentProcess();
        string loadedGdi=ownProcess.Modules.Cast<ProcessModule>()
            .Single(m=>string.Equals(m.ModuleName,"gdiplus.dll",StringComparison.OrdinalIgnoreCase)).FileName;
        if(Digest(File.ReadAllBytes(loadedGdi))!=ExpectedGdiPlus)
            throw new InvalidDataException("Loaded PNG native decoder differs from the pinned binary.");
        return new {schema="troop_png_dotnet_worker/1",passed=true,
            runtime=RuntimeInformation.FrameworkDescription, workerSha256=Digest(File.ReadAllBytes(typeof(Program).Assembly.Location)),
            decoder="System.Drawing/GDI+; straight Format32bppArgb; ICM disabled",
            drawingSha256=ExpectedDrawing,gdiPlusSha256=ExpectedGdiPlus,
            fileSha256=actual,fileBytes=encoded.Length,width=png.Width,height=png.Height,
            rgbaBufferBytes=rgba.Length,rgbaSha256=Digest(rgba),signedDecoderStride=png.Stride,
            readMs,pngDecodeMs=decodeMs,uploadPreparationMs=prepMs,totalPreparationMs=readMs+decodeMs+prepMs,
            memoryBefore=before,memoryAfter=after,loadedAssemblies=PureAssemblies(),
            limits="Same .NET worker/runtime as pinned Pfim. Actual Windows PNG decode and straight RGBA row export; no Unity LoadImage, GPU upload, orientation conversion, shader, sprite or game. Decoder/runtime setup can be included in decode; peaks retain encoded bytes, native bitmap and RGBA buffer through observation; post-observation serialization/cleanup peaks are not measured."};
    }

    private static void RequireOrdinaryUncompressedNtfs(string file)
    {
        string path=Path.GetFullPath(file);
        for(string? part=path;part is not null;part=Path.GetDirectoryName(part))
            if((File.GetAttributes(part)&FileAttributes.ReparsePoint)!=0) throw new InvalidDataException("Sample has reparse ancestry.");
        FileAttributes attributes=File.GetAttributes(path);
        if((attributes&(FileAttributes.Directory|FileAttributes.Compressed|FileAttributes.ReparsePoint|FileAttributes.SparseFile))!=0 ||
            new DriveInfo(Path.GetPathRoot(path)!).DriveFormat!="NTFS")
            throw new InvalidDataException("Ordinary noncompressed, nonsparse NTFS sample required.");
    }

    private static object Parse(string file, string expected)
    {
        string pfimPath = typeof(Dds).Assembly.Location;
        if (Digest(File.ReadAllBytes(pfimPath)) != ExpectedPfim)
            throw new InvalidDataException("Parser differs from frozen installed Pfim.");
        var config = new PfimConfig(32768, TargetFormat.Native, decompress: false);
        if (new FileInfo(file).Length > 128 * 1024 * 1024) throw new InvalidDataException("Worker file bound exceeded.");
        object before = Memory();
        var watch = Stopwatch.StartNew();
        byte[] encoded = File.ReadAllBytes(file);
        double readMs = watch.Elapsed.TotalMilliseconds;
        if (encoded.Length < 128 || BitConverter.ToUInt32(encoded, 12) is 0 or > 4096 ||
            BitConverter.ToUInt32(encoded, 16) is 0 or > 4096)
            throw new InvalidDataException("Worker dimensions exceed actual deployed 4K bound.");
        watch.Restart();
        using Dds dds = Dds.Create(encoded, config);
        double parseMs = watch.Elapsed.TotalMilliseconds;
        watch.Restart();
        int block = dds switch { Dxt1Dds => 8, Dxt5Dds => 16, Bc7Dds => 16,
            _ => throw new InvalidDataException("SE does not upload this format.") };
        string format = dds switch { Dxt1Dds => "BC1_UNORM", Dxt5Dds => "BC3_UNORM", _ => "BC7_UNORM" };
        long payload = checked(((long)dds.Width + 3) / 4 * (((long)dds.Height + 3) / 4) * block);
        if (!dds.Compressed || dds.Header.MipMapCount > 1 || payload > int.MaxValue ||
            dds.Data is null || dds.DataLen != payload || dds.Data.Length < payload)
            throw new InvalidDataException("Expected exactly one compressed base level.");
        GCHandle pin = GCHandle.Alloc(dds.Data, GCHandleType.Pinned);
        try { if (pin.AddrOfPinnedObject() == IntPtr.Zero) throw new InvalidDataException("Null payload pointer."); }
        finally { pin.Free(); }
        double prepMs = watch.Elapsed.TotalMilliseconds;
        object after = Memory();
        string actual = Digest(encoded);
        if (!string.Equals(actual, expected, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("DDS identity differs from conversion mapping.");
        return new { schema = "troop_dds_parser_worker/1", passed = true,
            runtime = RuntimeInformation.FrameworkDescription, parser = typeof(Dds).Assembly.FullName,
            parserSha256 = ExpectedPfim, mode = "native-compressed-no-decompression", fileSha256 = actual,
            fileBytes = encoded.Length, width = dds.Width, height = dds.Height, format,
            payloadBytes = payload, parserDataLen = dds.DataLen, parserBufferBytes = dds.Data.Length,
            readMs, parseMs, uploadPreparationMs = prepMs, totalPreparationMs = readMs + parseMs + prepMs,
            memoryBefore = before, memoryAfter = after,
            loadedAssemblies = PureAssemblies(),
            limits = "Actual frozen Pfim parser and SE-compatible base-level length/pinning only. No Texture2D creation, GPU transfer, Apply, material/sprite work, driver or game entrypoint. .NET host, not Unity Mono. Worker peaks include host/JIT/parser allocations; bytes remain live through observation." };
    }

    private static object Hash(string job, string helper)
    {
        using JsonDocument document = JsonDocument.Parse(File.ReadAllText(job));
        if (Digest(File.ReadAllBytes(helper)) != ExpectedHashHelper)
            throw new InvalidDataException("Hash helper differs from independently reviewed shipping fixture.");
        Assembly assembly = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.GetFullPath(helper));
        Type factory = assembly.GetType("ByzantineStartupHash.FastHash", true)!;
        MethodInfo create = factory.GetMethod("Create", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static)!;
        SHA256 Make()
        {
            TextWriter original = Console.Out;
            try { Console.SetOut(Console.Error); return (SHA256)create.Invoke(null, null)!; }
            finally { Console.SetOut(original); }
        }
        // Provider self-test/setup is outside the timed audit; each file still owns a new provider.
        using (SHA256 initial = Make())
            if (initial.GetType().Name != "WindowsSha256") throw new InvalidDataException("Native provider inactive.");
        var rows = new List<object>(); long total = 0;
        object before = Memory(); var totalWatch = Stopwatch.StartNew();
        foreach (JsonElement row in document.RootElement.GetProperty("files").EnumerateArray())
        {
            string path = row.GetProperty("path").GetString()!, expected = row.GetProperty("sha256").GetString()!;
            var watch = Stopwatch.StartNew(); long read = 0; string digest;
            using (SHA256 hash = Make())
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                byte[] buffer = new byte[4096]; int count;
                while ((count = stream.Read(buffer, 0, buffer.Length)) != 0)
                { hash.TransformBlock(buffer, 0, count, buffer, 0); read += count; }
                hash.TransformFinalBlock(Array.Empty<byte>(), 0, 0);
                digest = Convert.ToHexString(hash.Hash!).ToLowerInvariant();
            }
            double elapsed = watch.Elapsed.TotalMilliseconds;
            if (!string.Equals(digest, expected, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Audit hash differs.");
            rows.Add(new { file = Path.GetFileName(path), bytes = read, sha256 = digest, elapsedMs = elapsed }); total += read;
        }
        double totalMs = totalWatch.Elapsed.TotalMilliseconds;
        return new { schema = "troop_dds_hash_worker/1", passed = true, runtime = RuntimeInformation.FrameworkDescription,
            provider = "WindowsSha256", streamChunkBytes = 4096, auditedBytes = total,
            totalMs, files = rows, memoryBefore = before, memoryAfter = Memory(),
            helperSha256 = Digest(File.ReadAllBytes(helper)),
            loadedAssemblies = PureAssemblies(),
            limits = "Full-content hashes using frozen shipping factory, explicit 4096-byte stream blocks and per-file providers. .NET host/platform facade/JIT, no game metadata path or Unity Mono. Disk cache and concurrent load affect results." };
    }

    private static string FileDigest(string path)
    { using var stream=File.OpenRead(path);return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant(); }
    private static string Digest(byte[] data) => Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant();
    private static string[] PureAssemblies()
    {
        string[] names = AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetName().Name!).OrderBy(n => n).ToArray();
        if (names.Any(n => n.StartsWith("UnityEngine", StringComparison.Ordinal) || n.StartsWith("SHCDESE", StringComparison.Ordinal) ||
            n.StartsWith("BepInEx", StringComparison.Ordinal) || n == "Assembly-CSharp"))
            throw new InvalidOperationException("Game/Unity assembly loaded into offline worker.");
        return names;
    }
    [StructLayout(LayoutKind.Sequential)]
    private struct Counters
    {
        internal uint Size, PageFaults;
        internal nuint PeakWorkingSet, WorkingSet, QuotaPeakPagedPool, QuotaPagedPool,
            QuotaPeakNonPagedPool, QuotaNonPagedPool, PagefileUsage, PeakPagefileUsage, PrivateUsage;
    }
    [DllImport("kernel32.dll")] private static extern IntPtr GetCurrentProcess();
    [DllImport("psapi.dll", SetLastError = true)]
    private static extern bool GetProcessMemoryInfo(IntPtr process, ref Counters counters, uint size);
    private static object Memory()
    {
        var c = new Counters { Size = (uint)Marshal.SizeOf<Counters>() };
        if (!GetProcessMemoryInfo(GetCurrentProcess(), ref c, c.Size)) throw new System.ComponentModel.Win32Exception();
        return new { workingSetBytes = (ulong)c.WorkingSet, peakWorkingSetBytes = (ulong)c.PeakWorkingSet,
            privateCommitBytes = (ulong)c.PrivateUsage, peakCommitBytes = (ulong)c.PeakPagefileUsage,
            managedLiveBytes = GC.GetTotalMemory(false) };
    }
}
