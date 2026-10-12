using System.Collections;
using System.Diagnostics;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.ExceptionServices;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;

// NONDEPLOYABLE CLR fixture. File APIs below delegate to real File/Stream reads.
// The input Preflight, HeaderOnly, Size, table/coverage and hash bodies execute.
// Only bounded read call operands are instrumented; no Unity methods are called.
internal static class FixtureHost
{
    private const BindingFlags Members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    private const string TableHeader = "slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n";

    internal static int Run(string inputModule, string outputDirectory, string dependencyRoot)
    {
        string input = Path.GetFullPath(inputModule), output = Path.TrimEndingDirectorySeparator(Path.GetFullPath(outputDirectory));
        string dependencies = Path.TrimEndingDirectorySeparator(Path.GetFullPath(dependencyRoot));
        if (string.Equals(Path.GetDirectoryName(input), output, StringComparison.OrdinalIgnoreCase) ||
            string.Equals(output, dependencies, StringComparison.OrdinalIgnoreCase) ||
            output.StartsWith(dependencies + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Fixture output must be isolated from the input module and preserved dependency root.");
        Directory.CreateDirectory(output);
        string fixturePath = Path.Combine(output, "NONDEPLOYABLE-" + Path.GetFileName(input));
        var checks = new List<object>();
        var measurements = new Dictionary<string, object>();
        string provider, failure = null;
        bool candidate, headerOnly = false;
        var instrumentation = new List<string>();
        using (var module = ModuleDefinition.ReadModule(input, new ReaderParameters { InMemory = true }))
        {
            provider = module.Assembly.Name.Name;
            if (provider != "ByzantineUnits" && provider != "ByzantinePreview") throw new ArgumentException("Unsupported provider.");
            candidate = module.Types.Any(t => t.FullName == "ByzantineStartupHash.FastHash");
            if (provider == "ByzantinePreview")
            {
                MethodDefinition preflight = Method(module, "ByzantinePreview.HopliteAppearanceArt", "Preflight");
                foreach (Instruction instruction in preflight.Body.Instructions)
                {
                    if (instruction.Operand is not MethodReference target) continue;
                    if (target.DeclaringType.FullName == "System.IO.File" && target.Name == "ReadAllBytes")
                    {
                        instruction.Operand = module.ImportReference(typeof(FixtureIo).GetMethod(nameof(FixtureIo.ReadAllBytes)));
                        instrumentation.Add("Preflight/File.ReadAllBytes");
                    }
                    else if (target.DeclaringType.FullName == "ByzantineStartupHash.HeaderOnly" && target.Name == "Read")
                    {
                        instruction.Operand = module.ImportReference(typeof(FixtureIo).GetMethod(nameof(FixtureIo.ReadHeader)));
                        instrumentation.Add("Preflight/HeaderOnly.Read proxy to actual input helper");
                    }
                }
                if (instrumentation.Count != 2) throw new InvalidDataException("Preflight must have exactly two bounded PNG read operands.");
                TypeDefinition header = module.Types.SingleOrDefault(t => t.FullName == "ByzantineStartupHash.HeaderOnly");
                if (header != null)
                {
                    MethodDefinition reader = header.Methods.Single(m => m.Name == "Read");
                    int changes = 0;
                    foreach (Instruction instruction in reader.Body.Instructions)
                        if (instruction.Operand is MethodReference target && target.Name == "Read" &&
                            target.DeclaringType.FullName is "System.IO.Stream" or "System.IO.FileStream" && target.Parameters.Count == 3)
                        {
                            instruction.OpCode = OpCodes.Call;
                            instruction.Operand = module.ImportReference(typeof(FixtureIo).GetMethod(nameof(FixtureIo.ReadStream)));
                            changes++;
                        }
                    if (changes != 1) throw new InvalidDataException("HeaderOnly must have exactly one stream Read call in its existing loop.");
                    instrumentation.Add("HeaderOnly/Stream.Read delegates to original real stream");
                }
            }
            module.Write(fixturePath);
        }

        var context = new FixtureContext(dependencies);
        try
        {
            Assembly assembly = context.LoadFromAssemblyPath(fixturePath);
            if (provider == "ByzantinePreview") Preview(assembly);
            else Units(assembly);
            context.VerifyHostPlatformBoundary();
        }
        catch (Exception error) { failure = Unwrap(error).ToString(); Console.Error.WriteLine("FAIL " + failure); }
        finally { FixtureIo.HeaderMethod = null; context.Unload(); }
        bool passed = failure == null && (provider != "ByzantinePreview" || headerOnly);
        File.WriteAllText(Path.Combine(output, "report.json"), JsonSerializer.Serialize(new
        {
            schema = "startup_hash_installed_clr_fixture/1", provider, candidate, passed, behaviorPassed = failure == null,
            headerOnly = provider == "ByzantinePreview" ? (bool?)headerOnly : null, failure, inputSha256 = Hash(input),
            fixtureSha256 = Hash(fixturePath), instrumentation, measurements, checks,
            fixtureHostPlatform = new
            {
                policy = "Legacy framework references resolve only to the current .NET host runtime platform inventory; captured Mono framework assemblies are never loaded by this fixture.",
                hostCoreLibrary = typeof(object).Assembly.FullName, hostCoreLibraryLocation = typeof(object).Assembly.Location,
                allowedPlatformAssemblyNames = context.PlatformAssemblyNames,
                substitutions = context.PlatformSubstitutions,
                capturedMonoFrameworkAssembliesLoaded = context.CapturedPlatformAssembliesLoaded
            },
            preflightBodyReplacedByFixture = false, headerOnlyBodyReplacedByFixture = false, sizeBodyReplacedByFixture = false,
            tableBodyReplacedByFixture = false, coverageBodyReplacedByFixture = false, hashFactoryStubbed = false,
            limits = "Nondeployable .NET CLR fixture using real synthetic disk files and declared host-platform substitution for legacy framework references; the captured Mono core library/BCL are preserved and pinned but are not executed in this .NET host. Two Preflight read calls and one candidate HeaderOnly stream-read call are instrumented by delegating to their real input helper/API. Logical read bytes and returned buffer lengths are measured; current-thread managed allocation includes reflection/parsing/instrumentation. Hash verification uses actual input SHA256.Create or merged FastHash.Create with its real native/fallback selection, never a digest stub. Units executes AtlasManifest.Sha256 and public ReadVerified, not current DemandLoader.ReadPage or DeferredArt.LoadTexture. The separate pinned Mono crypto test establishes that runtime boundary. This does not establish Mono performance, OS physical disk I/O, live startup/memory improvements, Unity rendering, actual installed asset correctness, or in-game acceptance."
        }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        return passed ? 0 : 1;

        void Record(string name, bool value) { checks.Add(new { name, passed = value }); Console.WriteLine((value ? "PASS " : "RED ") + name); }
        void Check(string name, bool value) { Record(name, value); if (!value) throw new InvalidOperationException(name); }
        void Reject(string name, Action action, Type error, string message = null)
        {
            Exception observed = null;
            try { action(); } catch (Exception value) { observed = Unwrap(value); }
            Check(name, observed != null && error.IsAssignableFrom(observed.GetType()) && (message == null || observed.Message.Contains(message, StringComparison.Ordinal)));
        }

        void Preview(Assembly assembly)
        {
            Type owner = assembly.GetType("ByzantinePreview.HopliteAppearanceArt", true);
            MethodInfo preflight = owner.GetMethod("Preflight", Members), verify = owner.GetMethod("VerifyHashes", Members);
            MethodInfo size = owner.GetMethod("Size", Members);
            Type carrier = assembly.GetType("ByzantinePreview.CarrierFile", true);
            FixtureIo.HeaderMethod = assembly.GetType("ByzantineStartupHash.HeaderOnly")?.GetMethod("Read", Members);
            string atlas = Path.Combine(output, "preflight"); Directory.CreateDirectory(atlas);
            byte[] page = PaddedPng(16, 16, 1024 * 1024);
            byte[] mask = PaddedPng(16, 16, 1024 * 1024 + 31);
            WritePages(atlas, page, mask);
            WriteTrack(atlas, Enumerable.Range(0, 128).Select(slot => (slot, false)));
            object runFile = Activator.CreateInstance(carrier, new object[] { "body_pikeman_run", "GM_FIXTURE", 1, 127 });
            FixtureIo.Reset();
            long allocatedStart = GC.GetAllocatedBytesForCurrentThread(); var watch = Stopwatch.StartNew();
            preflight.Invoke(null, new[] { (object)atlas, runFile });
            watch.Stop();
            ReadSnapshot reads = FixtureIo.Snapshot();
            measurements.Add("validRun", new { reads, currentThreadAllocatedBytes = GC.GetAllocatedBytesForCurrentThread() - allocatedStart, elapsedMilliseconds = watch.ElapsedMilliseconds,
                colourFileBytes = page.Length, maskFileBytes = mask.Length });
            headerOnly = reads.ReturnedBufferBytes == 48 && reads.LogicalReadBytes == 48 && reads.LargestBuffer == 24 && reads.WholeFileCalls == 0 && reads.HeaderCalls == 2;
            Record("preflight/returned_PNG_buffers_and_logical_reads_are_two_24_byte_headers", headerOnly);
            if (candidate) Check("preflight/candidate_executes_actual_header_reader", headerOnly);
            else Check("preflight/installed_baseline_RED_returns_and_reads_entire_PNG_payloads", reads.WholeFileCalls == 2 && reads.HeaderCalls == 0 &&
                reads.ReturnedBufferBytes == page.Length + mask.Length && reads.LogicalReadBytes == page.Length + mask.Length);

            string multi = Path.Combine(output, "preflight-multipage"); Directory.CreateDirectory(multi);
            WritePages(multi, page, mask);
            File.WriteAllBytes(Path.Combine(multi, "page1.png"), PaddedPng(16, 16, 100));
            File.WriteAllBytes(Path.Combine(multi, "page1_m.png"), PaddedPng(16, 16, 131));
            File.WriteAllText(Path.Combine(multi, "frames.tsv"), TableHeader + string.Concat(Enumerable.Range(0, 128).Select(slot => Row(slot, false, slot == 127 ? 1 : 0))));
            FixtureIo.Reset(); preflight.Invoke(null, new[] { (object)multi, runFile });
            ReadSnapshot multiReads = FixtureIo.Snapshot(); measurements.Add("validMultiplePages", multiReads);
            Check("preflight/production_loop_parses_frame_rectangles_on_later_pages", true);
            Check("preflight/read_policy_applies_to_each_colour_and_mask_page", candidate ?
                multiReads.LogicalReadBytes == 96 && multiReads.ReturnedBufferBytes == 96 && multiReads.HeaderCalls == 4 && multiReads.LargestBuffer == 24 :
                multiReads.WholeFileCalls == 4 && multiReads.ReturnedBufferBytes > reads.ReturnedBufferBytes);

            var tracks = new[] { "Alert", "Rest", "Dig", "Run", "Attack", "Combat", "Ladder" };
            foreach (string track in tracks)
            {
                // Some installed animation grafts changed the method's required
                // count without updating stale public const metadata. Exercise
                // the actual pinned production validator rather than that field.
                int slots = RequiredSlotCount(fixturePath, "ByzantinePreview.Hoplite" + track + "Sequence");
                object file = Activator.CreateInstance(carrier, new object[] { "body_pikeman_" + track.ToLowerInvariant(), "GM_FIXTURE", 1, slots - 1 });
                WriteTrack(atlas, Enumerable.Range(0, slots).Select(slot => (slot, false)));
                preflight.Invoke(null, new[] { (object)atlas, file });
                Check("coverage/production_" + track + "_accepts_all_" + slots + "_normal_slots", true);
                WriteTrack(atlas, Enumerable.Range(0, slots - 1).Select(slot => (slot, false)));
                Reject("coverage/production_" + track + "_rejects_incomplete_track", () => preflight.Invoke(null, new[] { (object)atlas, file }), typeof(InvalidDataException), "Incomplete appearance track");
            }
            var main = Enumerable.Range(0, 254).Concat(Enumerable.Range(290, 888)).Select(slot => (slot, false)).Concat(Enumerable.Range(0, 128).Select(slot => (slot, true))).ToArray();
            object mainFile = Activator.CreateInstance(carrier, new object[] { "body_pikeman", "GM_FIXTURE", 1, 1177 });
            WriteTrack(atlas, main); preflight.Invoke(null, new[] { (object)atlas, mainFile });
            Check("coverage/production_main_accepts_1142_normal_and_128_alternate_sparse_slots", true);
            WriteTrack(atlas, main.Skip(1));
            Reject("coverage/production_main_rejects_missing_required_slot", () => preflight.Invoke(null, new[] { (object)atlas, mainFile }), typeof(InvalidDataException), "Incomplete appearance track");
            WriteTrack(atlas, main.Select(row => row.Item1 == 1177 && !row.Item2 ? (254, false) : row));
            Reject("coverage/production_main_rejects_forbidden_gap_slot_with_same_frame_count", () => preflight.Invoke(null, new[] { (object)atlas, mainFile }), typeof(InvalidDataException), "Incomplete appearance track");

            WriteTrack(atlas, Enumerable.Range(0, 128).Select(slot => (slot, false)));
            var invoke = new Action(() => preflight.Invoke(null, new[] { (object)atlas, runFile }));
            WritePages(atlas, page, PaddedPng(17, 16, 100));
            Reject("dimensions/production_preflight_rejects_colour_mask_mismatch", invoke, typeof(InvalidDataException), "dimensions differ");
            WritePages(atlas, PaddedPng(4097, 16, 100), PaddedPng(4097, 16, 100));
            Reject("dimensions/production_Size_rejects_width_above_4096", invoke, typeof(InvalidDataException), "page dimensions");
            WritePages(atlas, PaddedPng(0, 16, 100), PaddedPng(0, 16, 100));
            Reject("dimensions/production_Size_rejects_zero_dimension", invoke, typeof(InvalidDataException), "page dimensions");
            WritePages(atlas, page.Take(23).ToArray(), mask);
            Reject("headers/production_Size_rejects_short_header", invoke, typeof(InvalidDataException), "PNG header");
            byte[] invalid = (byte[])page.Clone(); invalid[0] = 0;
            WritePages(atlas, invalid, mask);
            Reject("headers/production_Size_rejects_invalid_signature", invoke, typeof(InvalidDataException), "PNG header");
            Check("headers/production_Size_accepts_existing_4096_boundary", ((ValueTuple<int, int>)size.Invoke(null, new object[] { PaddedPng(4096, 4096, 100) })) == (4096, 4096));
            WritePages(atlas, page, mask);
            File.Move(Path.Combine(atlas, "page0_m.png"), Path.Combine(atlas, "missing-mask.png"), true);
            Reject("files/production_preflight_rejects_missing_mask", invoke, typeof(FileNotFoundException));
            File.Move(Path.Combine(atlas, "missing-mask.png"), Path.Combine(atlas, "page0_m.png"), true);
            File.Move(Path.Combine(atlas, "page0.png"), Path.Combine(atlas, "missing-colour.png"), true);
            Reject("files/production_preflight_rejects_no_pages", invoke, typeof(InvalidDataException), "no pages");
            File.Move(Path.Combine(atlas, "missing-colour.png"), Path.Combine(atlas, "page0.png"), true);
            File.WriteAllText(Path.Combine(atlas, "frames.tsv"), "bad header\n");
            Reject("table/production_parser_rejects_malformed_table", invoke, typeof(FormatException));
            WriteTrack(atlas, Enumerable.Range(0, 128).Select(slot => (slot, false)));
            File.AppendAllText(Path.Combine(atlas, "frames.tsv"), Row(0, false));
            Reject("table/production_parser_rejects_duplicate_slot", invoke, typeof(FormatException));
            WriteTrack(atlas, Enumerable.Range(0, 128).Select(slot => (slot, false)));
            File.AppendAllText(Path.Combine(atlas, "frames.tsv"), "128\t0\t0\t0\t0\t1\t1\t0.5\t0.5\t24\n");
            Reject("table/production_parser_rejects_carrier_bounds", invoke, typeof(FormatException));

            string inventory = Path.Combine(output, "hash-inventory"), variants = Path.Combine(inventory, "variants", "fixture");
            Directory.CreateDirectory(variants);
            byte[][] vectors = Vectors();
            string[] lines = vectors.Select((bytes, i) => { string path = Path.Combine(variants, "vector" + i + ".bin"); File.WriteAllBytes(path, bytes);
                return Convert.ToHexString(SHA256.HashData(bytes)) + "\t" + Path.GetRelativePath(inventory, path); }).ToArray();
            string inventoryFile = Path.Combine(inventory, "assets.sha256"); File.WriteAllLines(inventoryFile, lines);
            verify.Invoke(null, new object[] { inventory });
            Check("hash/production_VerifyHashes_matches_empty_boundary_and_large_SHA256_vectors", true);
            File.AppendAllText(Path.Combine(variants, "vector1.bin"), "changed");
            Reject("hash/production_VerifyHashes_rejects_changed_content", () => verify.Invoke(null, new object[] { inventory }), typeof(InvalidDataException), "hash mismatch");
            File.WriteAllBytes(Path.Combine(variants, "vector1.bin"), vectors[1]);
            File.WriteAllLines(inventoryFile, lines.Concat(new[] { lines[0] }));
            Reject("hash/production_VerifyHashes_rejects_duplicate_inventory_entry", () => verify.Invoke(null, new object[] { inventory }), typeof(InvalidDataException), "hash inventory");
            File.WriteAllLines(inventoryFile, lines);
            File.WriteAllText(Path.Combine(variants, "unrecorded.txt"), "unrecorded");
            Reject("hash/production_VerifyHashes_rejects_unrecorded_variant_file", () => verify.Invoke(null, new object[] { inventory }), typeof(InvalidDataException), "Unrecorded appearance asset");
            File.Move(Path.Combine(variants, "unrecorded.txt"), Path.Combine(inventory, "unrecorded.bak"), true);
            File.WriteAllLines(inventoryFile, lines.Concat(new[] { new string('0', 64) + "\t../escape.bin" }));
            Reject("hash/production_VerifyHashes_rejects_path_escape_before_reading", () => verify.Invoke(null, new object[] { inventory }), typeof(InvalidDataException), "path escapes");
            File.WriteAllLines(inventoryFile, lines);
            File.Move(Path.Combine(variants, "vector0.bin"), Path.Combine(inventory, "missing-vector.bak"), true);
            Reject("hash/production_VerifyHashes_rejects_missing_recorded_file", () => verify.Invoke(null, new object[] { inventory }), typeof(FileNotFoundException));
            File.Move(Path.Combine(inventory, "missing-vector.bak"), Path.Combine(variants, "vector0.bin"), true);
            verify.Invoke(null, new object[] { inventory });
            Check("hash/production_VerifyHashes_recovers_for_restored_valid_inputs", true);
        }

        void Units(Assembly assembly)
        {
            Type manifest = assembly.GetType("ByzantineUnits.AtlasManifest", true);
            MethodInfo digest = manifest.GetMethod("Sha256", Members);
            byte[][] vectors = Vectors();
            for (int i = 0; i < vectors.Length; i++)
            {
                byte[] bytes = vectors[i];
                string actual = (string)digest.Invoke(null, new object[] { bytes });
                Check("hash/production_AtlasManifest_Sha256_matches_vector_" + i + "_length_" + bytes.Length, actual == Convert.ToHexString(SHA256.HashData(bytes)));
            }
            string atlas = Path.Combine(output, "verified-atlas"); Directory.CreateDirectory(atlas);
            byte[] page = PaddedPng(16, 16, 100), mask = PaddedPng(16, 16, 131); WritePages(atlas, page, mask);
            WriteTrack(atlas, new[] { (0, false), (2, false), (0, true) }); WriteUnitManifest(atlas);
            Type carrier = assembly.GetType("ByzantineUnits.CarrierFile", true), blocks = assembly.GetType("ByzantineUnits.SlotBlock", true);
            object file = Activator.CreateInstance(carrier, new object[] { "body_fixture", "GM_FIXTURE", 1, 4, Array.CreateInstance(blocks, 0) });
            Type variant = assembly.GetType("ByzantineUnits.UnitVariant", true);
            object instance = variant.GetConstructors(Members).Single().Invoke(new object[]
                { 0, "fixture", null, "Fixture", "Fixture", "Fixture", "Fixture", "Fixture", 1, "MAPPER_FIXTURE", 1, file, "fixture", null });
            MethodInfo verified = manifest.GetMethod("ReadVerified", Members);
            Action read = () => verified.Invoke(null, new[] { (object)atlas, instance });
            read(); Check("hash/production_ReadVerified_accepts_valid_page_mask_and_table_hashes", true);
            File.AppendAllText(Path.Combine(atlas, "page0.png"), "changed");
            Reject("hash/production_ReadVerified_rejects_changed_colour_content", read, typeof(InvalidDataException), "manifest hash");
            WritePages(atlas, page, mask);
            File.AppendAllText(Path.Combine(atlas, "page0_m.png"), "changed");
            Reject("hash/production_ReadVerified_rejects_changed_mask_content", read, typeof(InvalidDataException), "manifest hash");
            WritePages(atlas, page, mask);
            File.AppendAllText(Path.Combine(atlas, "frames.tsv"), "changed");
            Reject("hash/production_ReadVerified_rejects_changed_table_content", read, typeof(InvalidDataException), "manifest hash");
            WriteTrack(atlas, new[] { (0, false), (2, false), (0, true) });
            File.Move(Path.Combine(atlas, "page0_m.png"), Path.Combine(atlas, "missing-mask.bak"), true);
            Reject("files/production_ReadVerified_rejects_missing_mask", read, typeof(FileNotFoundException));
            File.Move(Path.Combine(atlas, "missing-mask.bak"), Path.Combine(atlas, "page0_m.png"), true);
            read(); Check("hash/production_ReadVerified_recovers_for_restored_valid_inputs", true);
        }
    }

    private static IEnumerable<TypeDefinition> Types(IEnumerable<TypeDefinition> types) => types.SelectMany(t => new[] { t }.Concat(Types(t.NestedTypes)));
    private static MethodDefinition Method(ModuleDefinition module, string type, string name) => Types(module.Types).Single(t => t.FullName == type).Methods.Single(m => m.Name == name);
    private static int RequiredSlotCount(string path, string type)
    {
        using var module = ModuleDefinition.ReadModule(path);
        var code = Method(module, type, "IsCompleteAtlas").Body.Instructions;
        int count = Enumerable.Range(0, code.Count).First(i => code[i].Operand is MethodReference target && target.Name == "get_Count");
        Instruction value = code[count + 1];
        return value.OpCode.Code switch
        {
            Code.Ldc_I4 => (int)value.Operand,
            Code.Ldc_I4_S => (sbyte)value.Operand,
            _ => throw new InvalidDataException("Unrecognized pinned coverage count literal: " + type)
        };
    }
    private static Exception Unwrap(Exception error) { while (error is TargetInvocationException && error.InnerException != null) error = error.InnerException; return error; }
    private static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
    private static byte[][] Vectors() => new[] { Array.Empty<byte>(), Encoding.ASCII.GetBytes("abc") }.Concat(new[] { 55, 56, 63, 64, 65, 65536, 1024 * 1024 + 7 }
        .Select(length => Enumerable.Range(0, length).Select(i => (byte)(i * 31 + 7)).ToArray())).ToArray();
    private static string Row(int slot, bool alternate, int page = 0) => slot + "\t" + (alternate ? "1" : "0") + "\t" + page + "\t0\t0\t1\t1\t0.5\t0.5\t24\n";
    private static void WriteTrack(string directory, IEnumerable<(int Slot, bool Alternate)> frames) => File.WriteAllText(Path.Combine(directory, "frames.tsv"), TableHeader + string.Concat(frames.Select(f => Row(f.Slot, f.Alternate))), new UTF8Encoding(false));
    private static void WritePages(string directory, byte[] colour, byte[] mask)
    { File.WriteAllBytes(Path.Combine(directory, "page0.png"), colour); File.WriteAllBytes(Path.Combine(directory, "page0_m.png"), mask); }
    private static void WriteUnitManifest(string directory) => File.WriteAllText(Path.Combine(directory, "manifest.json"), JsonSerializer.Serialize(new
    {
        schema = "byzantine_preview_assets/1", unit = "Fixture", file = "body_fixture", normal = 2, alternate = 1,
        framesSha256 = Hash(Path.Combine(directory, "frames.tsv")), teamColour = "fixture",
        pages = new[] { new { name = "page0.png", mask = "page0_m.png", width = 16, height = 16,
            sha256 = Hash(Path.Combine(directory, "page0.png")), maskSha256 = Hash(Path.Combine(directory, "page0_m.png")) } }
    }));

    // A genuine PNG envelope with a large private ancillary chunk. Preflight
    // checks only its header; the controlled payload exposes whole-file buffers.
    private static byte[] PaddedPng(int width, int height, int padding)
    {
        using var png = new MemoryStream(); png.Write(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 });
        byte[] header = new byte[13]; Network(header, 0, (uint)width); Network(header, 4, (uint)height); header[8] = 8; header[9] = 6; Chunk("IHDR", header);
        Chunk("npAD", Enumerable.Range(0, padding).Select(i => (byte)(i * 17 + 3)).ToArray());
        using var pixels = new MemoryStream();
        using (var zlib = new ZLibStream(pixels, CompressionLevel.Fastest, true))
        {
            byte[] row = new byte[Math.Max(0, width) * 4 + 1];
            for (int x = 0; x < width; x++) row[x * 4 + 4] = 255;
            for (int y = 0; y < height; y++) zlib.Write(row);
        }
        Chunk("IDAT", pixels.ToArray()); Chunk("IEND", Array.Empty<byte>()); return png.ToArray();
        void Chunk(string name, byte[] bytes)
        {
            byte[] size = new byte[4]; Network(size, 0, (uint)bytes.Length); png.Write(size);
            byte[] payload = Encoding.ASCII.GetBytes(name).Concat(bytes).ToArray(); png.Write(payload);
            uint crc = 0xffffffff;
            foreach (byte b in payload) { crc ^= b; for (int n = 0; n < 8; n++) crc = (crc >> 1) ^ ((crc & 1) != 0 ? 0xedb88320u : 0u); }
            Network(size, 0, crc ^ 0xffffffff); png.Write(size);
        }
    }
    private static void Network(byte[] bytes, int offset, uint value) { for (int i = 0; i < 4; i++) bytes[offset + i] = (byte)(value >> (24 - 8 * i)); }

    private sealed class FixtureContext : AssemblyLoadContext
    {
        private readonly Dictionary<string, string> paths;
        private readonly Dictionary<string, string> platformPaths;
        private readonly SortedDictionary<string, object> substitutions = new(StringComparer.Ordinal);
        internal string[] PlatformAssemblyNames => platformPaths.Keys.OrderBy(n => n, StringComparer.Ordinal).ToArray();
        internal object[] PlatformSubstitutions => substitutions.Values.ToArray();
        internal bool CapturedPlatformAssembliesLoaded => Assemblies.Any(a => platformPaths.ContainsKey(a.GetName().Name));
        internal FixtureContext(string root) : base(isCollectible: true)
        {
            paths = Directory.EnumerateFiles(root, "*.dll", SearchOption.AllDirectories)
                .GroupBy(p => Path.GetFileNameWithoutExtension(p), StringComparer.OrdinalIgnoreCase).ToDictionary(g => g.Key, g => g.First(), StringComparer.OrdinalIgnoreCase);
            // The .NET runtime's platform inventory includes the legacy mscorlib
            // facade. Do not load a captured Mono corelib into this .NET host.
            string runtimeDirectory = Path.GetDirectoryName(typeof(object).Assembly.Location);
            string trusted = (string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES") ?? throw new InvalidOperationException("Host platform inventory is unavailable.");
            platformPaths = trusted.Split(Path.PathSeparator).Where(p => string.Equals(Path.GetDirectoryName(p), runtimeDirectory, StringComparison.OrdinalIgnoreCase))
                .Select(Path.GetFullPath).Distinct(StringComparer.OrdinalIgnoreCase)
                .ToDictionary(p => Path.GetFileNameWithoutExtension(p), p => p, StringComparer.OrdinalIgnoreCase);
            foreach (string required in new[] { "mscorlib", "System", "System.Core", "System.Security", "netstandard", "System.Private.CoreLib" })
                if (!platformPaths.ContainsKey(required)) throw new InvalidOperationException("Host platform inventory lacks " + required + ".");
        }
        internal void VerifyHostPlatformBoundary()
        {
            if (CapturedPlatformAssembliesLoaded)
                throw new InvalidOperationException("A framework assembly was loaded inside the fixture context instead of the declared host platform.");
        }
        protected override Assembly Load(AssemblyName name)
        {
            if (name.Name == typeof(FixtureHost).Assembly.GetName().Name) return typeof(FixtureHost).Assembly;
            if (platformPaths.TryGetValue(name.Name, out string platformPath))
            {
                Assembly host = Default.LoadFromAssemblyName(new AssemblyName(name.Name));
                if (!string.Equals(Path.GetFullPath(host.Location), platformPath, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidOperationException("Framework resolution escaped the declared host runtime inventory: " + name.FullName);
                substitutions[name.FullName] = new { requestedAssembly = name.FullName, selectedAssembly = host.FullName, selectedLocation = host.Location, capturedAssemblyBypassed = paths.ContainsKey(name.Name) };
                return host;
            }
            if (paths.TryGetValue(name.Name, out string path)) return LoadFromAssemblyPath(Path.GetFullPath(path));
            return null;
        }
    }
}

public static class FixtureIo
{
    internal static MethodInfo HeaderMethod;
    private static long logicalReadBytes, returnedBufferBytes;
    private static int wholeFileCalls, headerCalls, streamReadCalls, largestBuffer;
    public static byte[] ReadAllBytes(string path)
    {
        byte[] bytes = File.ReadAllBytes(path); wholeFileCalls++; logicalReadBytes += bytes.Length;
        Returned(bytes); return bytes;
    }
    public static byte[] ReadHeader(string path)
    {
        byte[] bytes;
        try { bytes = (byte[])HeaderMethod.Invoke(null, new object[] { path }); }
        catch (TargetInvocationException error) when (error.InnerException != null) { ExceptionDispatchInfo.Capture(error.InnerException).Throw(); throw; }
        headerCalls++; Returned(bytes); return bytes;
    }
    public static int ReadStream(Stream stream, byte[] bytes, int offset, int count)
    {
        int read = stream.Read(bytes, offset, count); streamReadCalls++; logicalReadBytes += read;
        largestBuffer = Math.Max(largestBuffer, bytes.Length); return read;
    }
    private static void Returned(byte[] bytes) { returnedBufferBytes += bytes.Length; largestBuffer = Math.Max(largestBuffer, bytes.Length); }
    internal static void Reset() { logicalReadBytes = 0; returnedBufferBytes = 0; wholeFileCalls = 0; headerCalls = 0; streamReadCalls = 0; largestBuffer = 0; }
    internal static ReadSnapshot Snapshot() => new(logicalReadBytes, returnedBufferBytes, wholeFileCalls, headerCalls, streamReadCalls, largestBuffer);
}

internal sealed record ReadSnapshot(long LogicalReadBytes, long ReturnedBufferBytes, int WholeFileCalls, int HeaderCalls, int StreamReadCalls, int LargestBuffer);
