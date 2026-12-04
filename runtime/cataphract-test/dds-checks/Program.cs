// Actual ArtBank/CatDdsBank and five qualified helper sources are compiled here.
// Full-bank fixtures replace only page file/Unity I/O; their 212 tiny header files
// are NOT real converted art. Small standalone DDS cases run the real byte reader,
// hash and uploader with the explicitly controlled Unity boundary.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using ByzantineCataphractTest;
using ByzantineTroopDds;
using UnityEngine;

internal static class Program
{
    private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
    private static int checks;
    private static readonly List<string> completed = new List<string>();
    private static string output;
    private static object trimEntry;
    private static object trimDemand;

    private static void Check(bool condition, string message)
    { checks++; if (!condition) throw new InvalidOperationException("CHECK FAILED: " + message); }
    private static Exception Error(Action action)
    { try { action(); } catch (Exception error) { return error; } throw new InvalidOperationException("Expected refusal was absent"); }
    private static string Hash(byte[] bytes)
    { using (var sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant(); }
    private static void Write(string path, string text) { File.WriteAllText(path, text, Utf8); }
    private static int Number(string value) { return int.Parse(value, CultureInfo.InvariantCulture); }
    private static void Put(byte[] bytes, int offset, uint value)
    { for (int i = 0; i < 4; i++) bytes[offset + i] = (byte)(value >> (i * 8)); }
    private static uint BigEndian(byte[] bytes, int offset)
    { return (uint)(bytes[offset] << 24 | bytes[offset + 1] << 16 | bytes[offset + 2] << 8 | bytes[offset + 3]); }

    private static byte[] Header(int width, int height)
    {
        var bytes = new byte[148];
        Put(bytes, 0, 0x20534444); Put(bytes, 4, 124); Put(bytes, 8, 0x81007);
        Put(bytes, 12, (uint)height); Put(bytes, 16, (uint)width); Put(bytes, 20, (uint)(width / 4 * (height / 4) * 16));
        Put(bytes, 24, 1); Put(bytes, 28, 1); Put(bytes, 76, 32); Put(bytes, 80, 4); Put(bytes, 84, 0x30315844);
        Put(bytes, 108, 0x1000); Put(bytes, 128, 98); Put(bytes, 132, 3); Put(bytes, 140, 1); Put(bytes, 144, 1);
        return bytes;
    }
    private static byte[] SmallDds(bool colour)
    {
        byte[] header = Header(4, 4); if (!colour) Put(header, 128, 77); var bytes = new byte[header.Length + 16];
        Array.Copy(header, bytes, header.Length);
        for (int i = header.Length; i < bytes.Length; i++) bytes[i] = (byte)(i * 17 + 3);
        return bytes;
    }

    private class PageIo : CatDdsBank.IPageIo
    {
        internal int Inspections, Loads;
        internal bool FailMask;
        internal readonly List<Texture2D> Created = new List<Texture2D>();
        public void Inspect(string path, int width, int height, bool colour)
        {
            Inspections++;
            byte[] prefix = File.ReadAllBytes(path); // Deliberately tiny test header, never real art.
            DdsInfo info = DdsHeader.Validate(prefix, 148L + width / 4 * (height / 4) * 16L, path);
            if (info.Width != width || info.Height != height || info.Format != TextureFormat.BC7)
                throw new InvalidDataException("Controlled header differs from declared page");
        }
        public Texture2D Load(string path, string wanted, int width, int height, string name)
        {
            Loads++;
            if (Hash(File.ReadAllBytes(path)) != wanted) throw new InvalidDataException("Controlled lazy payload hash mismatch");
            bool mask = name.EndsWith("_mask", StringComparison.Ordinal);
            if (mask && FailMask) throw new InvalidOperationException("Controlled mask load failure");
            var result = new Texture2D(width, height, TextureFormat.BC7, false)
            { name = name, isReadable = false };
            Created.Add(result); return result;
        }
    }

    private static void Seal(string root)
    {
        var paths = Directory.GetFiles(root, "*", SearchOption.AllDirectories)
            .Where(path => Path.GetFileName(path) != "sha256.tsv")
            .Select(path => new { Path = path, Relative = Path.GetRelativePath(root, path).Replace('\\', '/') })
            .OrderBy(row => row.Relative, StringComparer.Ordinal);
        Write(Path.Combine(root, "sha256.tsv"), string.Concat(paths.Select(row => Hash(File.ReadAllBytes(row.Path)) + "\t" + row.Relative + "\n")));
    }
    private static string Copy(string source, string name)
    {
        string root = Path.Combine(output, name); Directory.CreateDirectory(root);
        foreach (string original in Directory.GetFiles(source, "*", SearchOption.AllDirectories))
        {
            string destination = Path.Combine(root, Path.GetRelativePath(source, original));
            Directory.CreateDirectory(Path.GetDirectoryName(destination)); File.Copy(original, destination);
        }
        return root;
    }
    private static void ChangeMarker(string root, Func<List<string>, IEnumerable<string>> change)
    {
        string marker = Path.Combine(root, CatDdsBank.Marker);
        Write(marker, string.Join("\n", change(File.ReadAllLines(marker).ToList())) + "\n"); Seal(root);
    }
    private static string FirstPagePath(string root, bool mask = false)
    {
        string[] row = File.ReadAllLines(Path.Combine(root, CatDdsBank.Marker)).First(line => line.StartsWith("P\t", StringComparison.Ordinal)).Split('\t');
        return Path.Combine(root, row[1], row[mask ? 9 : 7]);
    }
    private static string BuildBoundFixture(string source)
    {
        byte[] sourceInventory = File.ReadAllBytes(Path.Combine(source, "sha256.tsv"));
        Check(Hash(sourceInventory) == CatDdsBank.SourceInventory, "fixture input is exact accepted source inventory");
        var sourceHashes = Utf8.GetString(sourceInventory).Split(new[] { "\r\n" }, StringSplitOptions.RemoveEmptyEntries)
            .Select(line => line.Split('\t')).ToDictionary(row => row[1], row => row[0], StringComparer.Ordinal);
        string root = Path.Combine(output, "bound-template"); Directory.CreateDirectory(root);
        File.Copy(Path.Combine(source, "catalog.tsv"), Path.Combine(root, "catalog.tsv"));
        File.Copy(Path.Combine(source, "units.sha256"), Path.Combine(root, "units.sha256"));
        var lines = new List<string> { "CATDDS1",
            string.Join("\t", "S", CatDdsBank.SourceInventory, CatDdsBank.SourceRelease, CatDdsBank.FrozenInputs, CatDdsBank.SourceCatalog),
            string.Join("\t", "Q", CatDdsBank.GateSettings, CatDdsBank.MaskPolicySource, CatDdsBank.ShaderProof, CatDdsBank.Program) };
        int pairs = 0;
        foreach (string catalog in File.ReadAllLines(Path.Combine(source, "catalog.tsv")))
        {
            string[] track = catalog.Split('\t'); string action = track[0]; int phases = Number(track[1]);
            string directory = Path.Combine(root, action); Directory.CreateDirectory(directory);
            File.Copy(Path.Combine(source, action, "frames.tsv"), Path.Combine(directory, "frames.tsv"));
            var names = sourceHashes.Keys.Where(key => key.StartsWith(action + "/page", StringComparison.Ordinal) && key.EndsWith(".png", StringComparison.Ordinal) && !key.EndsWith("_m.png", StringComparison.Ordinal))
                .OrderBy(key => Number(Path.GetFileNameWithoutExtension(key).Substring(4))).ToArray();
            lines.Add(string.Join("\t", "A", action, phases.ToString(CultureInfo.InvariantCulture), sourceHashes[action + "/frames.tsv"], names.Length.ToString(CultureInfo.InvariantCulture)));
            for (int page = 0; page < names.Length; page++)
            {
                string expected = action + "/page" + page + ".png";
                Check(names[page] == expected, "accepted source has continuous page numbering: " + action);
                var png = new byte[24];
                using (var stream = File.OpenRead(Path.Combine(source, names[page])))
                { int offset = 0; while (offset < png.Length) { int count = stream.Read(png, offset, png.Length - offset); if (count == 0) throw new EndOfStreamException(); offset += count; } }
                Check(png.Take(8).SequenceEqual(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 }) && Encoding.ASCII.GetString(png, 12, 4) == "IHDR", "source dimensions read from PNG header only");
                int width = checked((int)BigEndian(png, 16)), height = checked((int)BigEndian(png, 20));
                int physicalW = (width + 3) / 4 * 4, physicalH = (height + 3) / 4 * 4;
                string colour = "page" + page + ".dds", mask = "page" + page + "_m.dds";
                byte[] c = Header(physicalW, physicalH), m = Header(physicalW, physicalH);
                File.WriteAllBytes(Path.Combine(directory, colour), c); File.WriteAllBytes(Path.Combine(directory, mask), m);
                lines.Add(string.Join("\t", "P", action, page.ToString(CultureInfo.InvariantCulture), width.ToString(CultureInfo.InvariantCulture), height.ToString(CultureInfo.InvariantCulture),
                    physicalW.ToString(CultureInfo.InvariantCulture), physicalH.ToString(CultureInfo.InvariantCulture), colour, Hash(c), mask, Hash(m), sourceHashes[expected], sourceHashes[action + "/page" + page + "_m.png"]));
                pairs++;
            }
        }
        Check(pairs == 106, "fixture reproduces all106 accepted page associations");
        Write(Path.Combine(root, CatDdsBank.Marker), string.Join("\n", lines) + "\n"); Seal(root); return root;
    }

    private static void MarkerInventoryPaths(string template)
    {
        string positive = Copy(template, "required-marker-positive"); var io = new PageIo();
        Check(File.ReadAllLines(Path.Combine(positive, "sha256.tsv")).Any(line => line.Split('\t')[1] == "dds-bank.tsv"),
            "the compulsory hyphenated marker is an actual inventory input");
        using (var bank = new ArtBank(positive, io))
        { Check(io.Inspections == 212 && io.Loads == 0, "exact marker permits full metadata/header validation without payload loading"); }
        int pngBefore = Texture2D.PngLoads;
        string[] invalid = { "../dds-bank.tsv", "/dds-bank.tsv", @"C:\dds-bank.tsv", @"mace_walk\page0.dds",
            "mace_walk/../page0.dds", "mace_walk//page0.dds", "mace_walk/page0.dds/", "dds-other.tsv", "mace_walk/page0-extra.dds" };
        for (int i = 0; i < invalid.Length; i++)
        {
            string root = Copy(template, "invalid-inventory-path-" + i); var rejected = new PageIo();
            File.AppendAllText(Path.Combine(root, "sha256.tsv"), new string('1', 64) + "\t" + invalid[i] + "\n", Utf8);
            Exception error = Error(() => new ArtBank(root, rejected));
            Check(error is InvalidDataException && error.Message == "Invalid Cataphract DDS inventory." && rejected.Inspections == 0 && rejected.Loads == 0,
                "unsafe or non-marker hyphen path is refused at inventory admission: " + invalid[i]);
        }
        string[] unknown = { "extra.tsv", "mace_walk/extra.dds" };
        for (int i = 0; i < unknown.Length; i++)
        {
            string root = Copy(template, "unknown-inventory-path-" + i); var rejected = new PageIo();
            File.AppendAllText(Path.Combine(root, "sha256.tsv"), new string('1', 64) + "\t" + unknown[i] + "\n", Utf8);
            Exception error = Error(() => new ArtBank(root, rejected));
            Check(error is InvalidDataException && error.Message == "Unexpected or missing DDS-bank inventory entry." && rejected.Inspections == 0 && rejected.Loads == 0,
                "otherwise safe unknown path reaches and fails the closed inventory check: " + unknown[i]);
        }
        Check(Texture2D.PngLoads == pngBefore, "invalid DDS inventory paths never invoke PNG fallback");
        completed.Add("required-marker-and-closed-inventory-paths");
    }

    private static void Happy(string template)
    {
        string root = Copy(template, "happy"); var io = new PageIo();
        int pngBefore = Texture2D.PngLoads;
        using (var bank = new ArtBank(root, io))
        {
            Check(io.Inspections == 212 && io.Loads == 0, "all DDS headers checked without payload loads at construction");
            Check(bank.DdsCounters().Contains("headerReads=212") && bank.DdsCounters().Contains("pagePairsLoaded=0"), "bounded metadata/header counters are available");
            var first = bank.Get("mace_walk", 0); var row = first.Rows[0]; var sprite = first.Sprites[0];
            Check(io.Loads == 2 && first.Colors[row.Page].format == TextureFormat.BC7, "one first-use colour/mask pair loaded");
            Check(first.Bytes == DdsTexture.PayloadBytes(first.Colors[row.Page]) + DdsTexture.PayloadBytes(first.Materials[row.Page][0].Textures["_TeamMask"]), "LRU counts actual compressed pair payload");
            Check(sprite.rectangle.x == row.X && sprite.rectangle.y == row.Y && sprite.rectangle.width == row.W && sprite.rectangle.height == row.H && sprite.pivot.x == row.PX && sprite.pivot.y == row.PY && sprite.pixelsPerUnit == 64, "sprite geometry/pivot/PPU remains original metadata");
            Check(first.Materials[row.Page].Length == 7 && first.Materials[row.Page][0].Floats["_SpriteCutoff"] == 0 && first.Materials[row.Page][6].Floats["_SpriteCutoff"] == .5f, "all seven established cutoff materials preserved");
            Check(ReferenceEquals(first.Sprites[0], bank.Get("mace_walk", 0).Sprites[0]) && io.Loads == 2, "repeat slot reuses pair and sprite");
            Exception thread = Task.Run(() => Error(() => bank.Get("mace_walk", 0))).GetAwaiter().GetResult();
            Check(thread is InvalidDataException && thread.Message.Contains("constructing thread"), "worker thread cannot upload or release owned Unity resources");
            int destroyed = UnityEngine.Object.DestroyedObjects.Count;
            Exception trimThread = Task.Run(() => Error(() => bank.Trim(new HashSet<string>()))).GetAwaiter().GetResult();
            Exception closeThread = Task.Run(() => Error(() => bank.Dispose())).GetAwaiter().GetResult();
            Check(trimThread is InvalidDataException && closeThread is InvalidDataException && destroyed == UnityEngine.Object.DestroyedObjects.Count,
                "wrong-thread Trim and Dispose refuse before any Unity destruction");
            Check(ReferenceEquals(sprite, bank.Get("mace_walk", 0).Sprites[0]), "wrong-thread refusal leaves owner usable");
            Check(Texture2D.PngLoads == pngBefore, "DDS mode never enters PNG load fallback");
        }
        Check(io.Created.All(texture => texture.Destroyed), "dispose destroys owned pair resources");
        completed.Add("full-parser-lazy-load-and-owner-lifecycle");
    }

    private static void PolicyRefusals(string template)
    {
        int pngBefore = Texture2D.PngLoads;
        Check(Error(() => new ArtBank(Copy(template, "shipping-rejects-placeholder-payloads"))) is InvalidDataException,
            "default production I/O rejects header-only placeholders instead of accepting the fixture boundary");
        string q = Copy(template, "bad-q"); ChangeMarker(q, rows => { rows[2] = rows[2].Replace(CatDdsBank.GateSettings, new string('1', 64)); return rows; });
        Check(Error(() => new ArtBank(q, new PageIo())) is InvalidDataException, "foreign Q proof rejected after inventory reseal");
        string original = Copy(template, "bad-original-page"); ChangeMarker(original, rows => { int at = rows.FindIndex(line => line.StartsWith("P\t", StringComparison.Ordinal)); var p = rows[at].Split('\t'); p[11] = new string('2', 64); rows[at] = string.Join("\t", p); return rows; });
        Check(Error(() => new ArtBank(original, new PageIo())) is InvalidDataException, "original PNG association remains bound to source inventory");
        string incomplete = Copy(template, "incomplete"); ChangeMarker(incomplete, rows => rows.Where(line => line != rows.Last(value => value.StartsWith("P\t", StringComparison.Ordinal))));
        Check(Error(() => new ArtBank(incomplete, new PageIo())) is InvalidDataException, "partial page catalog rejected");
        string layout = Copy(template, "wrong-logical-layout"); ChangeMarker(layout, rows => { int at = rows.FindIndex(line => line.StartsWith("P\t", StringComparison.Ordinal)); var p = rows[at].Split('\t'); p[3] = (Number(p[3]) - 1).ToString(CultureInfo.InvariantCulture); rows[at] = string.Join("\t", p); return rows; });
        Check(Error(() => new ArtBank(layout, new PageIo())) is InvalidDataException, "logical page dimensions cannot change even when block padding and frame bounds still fit");
        string metadata = Copy(template, "changed-metadata"); File.AppendAllText(Path.Combine(metadata, "mace_walk", "frames.tsv"), "\n");
        Check(Error(() => new ArtBank(metadata, new PageIo())) is InvalidDataException, "changed source frame table refused");
        string unlisted = Copy(template, "unlisted-png"); File.WriteAllBytes(Path.Combine(unlisted, "extra.png"), new byte[] { 1 });
        Check(Error(() => new ArtBank(unlisted, new PageIo())) is InvalidDataException, "marker bank rejects unlisted PNG artifacts");
        string missing = Copy(template, "missing-dds"); string m = FirstPagePath(missing, true); File.Delete(m); File.WriteAllBytes(Path.ChangeExtension(m, ".png"), new byte[] { 1 });
        Check(Error(() => new ArtBank(missing, new PageIo())) is InvalidDataException, "missing DDS cannot fall back to a PNG");
        string bc3 = Copy(template, "mask-outside-qualified-policy"); string maskPath = FirstPagePath(bc3, true); byte[] mask = File.ReadAllBytes(maskPath); Put(mask, 128, 77); File.WriteAllBytes(maskPath, mask);
        Check(Error(() => new ArtBank(bc3, new PageIo())) is InvalidDataException, "qualified CATDDS1 mask policy rejects BC3 although the shared uploader supports it");
        Check(Texture2D.PngLoads == pngBefore, "all marker-present refusal paths leave PNG fallback unused");
        completed.Add("proof-source-completeness-and-missing-page-refusals");
    }

    private static void LazyCorruptionAndFailure(string template)
    {
        string root = Copy(template, "lazy-corruption"); string file = FirstPagePath(root); byte[] header = File.ReadAllBytes(file); header[144] = 0; File.WriteAllBytes(file, header);
        var io = new PageIo();
        using (var bank = new ArtBank(root, io))
        { Check(io.Loads == 0, "allowed header mutation is not payload-hashed eagerly"); Check(Error(() => bank.Get("mace_walk", 0)) is InvalidDataException, "first use refuses changed DDS bytes"); }
        string failure = Copy(template, "mask-load-failure"); var bad = new PageIo { FailMask = true };
        using (var bank = new ArtBank(failure, bad))
        {
            int destroyed = UnityEngine.Object.DestroyedObjects.Count;
            Check(Error(() => bank.Get("mace_walk", 0)) is InvalidOperationException, "mask load failure propagates");
            Check(bad.Created.Count == 1 && bad.Created[0].Destroyed && UnityEngine.Object.DestroyedObjects.Count == destroyed + 1, "partially loaded colour destroyed once before ownership transfer");
            bad.FailMask = false; var retried = bank.Get("mace_walk", 0);
            Check(retried.Bytes > 0 && retried.Sprites[0] != null, "owner can retry after transactional pair failure");
        }
        string material = Copy(template, "material-setter-failure"); var materialIo = new PageIo();
        using (var bank = new ArtBank(material, materialIo))
        {
            int firstMaterial = Material.Created.Count;
            Material.FailSetAt = Material.SetCalls + 1;
            try { Check(Error(() => bank.Get("mace_walk", 0)) is InvalidOperationException, "material setter failure propagates"); }
            finally { Material.FailSetAt = 0; }
            Check(materialIo.Created.Count == 2 && materialIo.Created.All(texture => texture.Destroyed) &&
                Material.Created.Count == firstMaterial + 1 && Material.Created[firstMaterial].Destroyed,
                "material registered before first setter and both transferred textures are released on failure");
            Check(bank.Get("mace_walk", 0).Sprites[0] != null, "material failure leaves a clean track for retry");
        }
        completed.Add("lazy-corruption-and-transactional-retry");
    }

    private static void Trim(string template)
    {
        var io = new PageIo(); var retained = new Dictionary<string, ArtBank.Track>(StringComparer.Ordinal);
        using (var bank = new ArtBank(Copy(template, "trim"), io))
        {
            foreach (string action in File.ReadAllLines(Path.Combine(template, "catalog.tsv")).Select(line => line.Split('\t')[0]))
            {
                Time.realtimeSinceStartup++;
                ArtBank.Track track = bank.Get(action, 0); retained.Add(action, track);
                foreach (int page in track.Rows.Select(row => row.Page).Distinct()) bank.Get(action, Array.FindIndex(track.Rows, row => row.Page == page));
            }
            long before = retained.Values.Sum(track => track.Bytes); long active = retained["mace_walk"].Bytes;
            Check(before > 384L * 1024 * 1024, "controlled complete payload accounting exceeds trim target without allocating texture pixels");
            long expectedBytes = before;
            var expectedEvictions = new List<ArtBank.Track>();
            foreach (var track in retained.Values.Where(track => track.Bytes > 0 && track.Name != "mace_walk").OrderBy(track => track.Used))
            {
                if (expectedBytes <= 384L * 1024 * 1024) break;
                expectedBytes -= track.Bytes; expectedEvictions.Add(track);
            }
            var expectedDestroyed = expectedEvictions.SelectMany(track => track.Objects).ToArray();
            int destroyed = UnityEngine.Object.DestroyedObjects.Count;
            int snapshots = 0;
            bank.TrimIfOverBudget(() => { snapshots++; return new HashSet<string> { "mace_walk" }; });
            Check(snapshots == 1, "over-budget trim reads the active actions once");
            Check(retained["mace_walk"].Bytes == active && active > 0, "active track remains resident");
            Check(retained.Values.Sum(track => track.Bytes) <= 384L * 1024 * 1024 && retained.Values.Any(track => track.Bytes == 0), "inactive whole tracks evicted to established target");
            Check(retained.Values.Sum(track => track.Bytes) == expectedBytes &&
                retained.Values.All(track => (track.Bytes == 0) == expectedEvictions.Contains(track)) &&
                UnityEngine.Object.DestroyedObjects.Skip(destroyed).SequenceEqual(expectedDestroyed),
                "cold trim retains the established LRU prefix and exact owned-resource destruction order");
            Check(bank.DdsCounters().Contains("trimmedTracks=") && !bank.DdsCounters().Contains("trimmedTracks=0 "), "evictions expose bounded compressed-byte counters");
            Check(bank.DdsCounters().Contains("trimmedTracks=" + expectedEvictions.Count + " ") &&
                bank.DdsCounters().Contains("trimmedPayloadBytes=" + (before - expectedBytes) + " "),
                "cold trim records each original compressed track size before dropping it");
            var evicted = retained.First(entry => entry.Value.Bytes == 0);
            int lastSlot = evicted.Value.Rows.Length - 1, loads = io.Loads;
            Check(Error(() => bank.Get(evicted.Key, -1)) is InvalidDataException &&
                Error(() => bank.Get(evicted.Key, lastSlot + 1)) is InvalidDataException && io.Loads == loads,
                "invalid slots on an evicted track refuse before reloading a page");
            var reloaded = bank.Get(evicted.Key, lastSlot); var row = reloaded.Rows[lastSlot]; var sprite = reloaded.Sprites[lastSlot];
            Check(io.Loads == loads + 2 && sprite.rectangle.x == row.X && sprite.rectangle.y == row.Y &&
                sprite.rectangle.width == row.W && sprite.rectangle.height == row.H &&
                sprite.pivot.x == row.PX && sprite.pivot.y == row.PY && sprite.pixelsPerUnit == 64,
                "trimmed track reloads its last valid slot with the original geometry");
            Check(ReferenceEquals(sprite, bank.Get(evicted.Key, lastSlot).Sprites[lastSlot]) && io.Loads == loads + 2,
                "reloaded track reuses its resident page and sprite on a warm last-slot hit");
            trimEntry = TrimEntry(bank, retained.Values.ToArray(), io);
        }
        completed.Add("actual-compressed-payload-whole-track-LRU");
    }

    private static void TrimCalls(ArtBank bank, HashSet<string> active, HashSet<string> inactive, int rounds)
    { for (int i = 0; i < rounds; i++) { bank.Trim(active); bank.Trim(inactive); } }

    private static object TrimEntry(ArtBank bank, ArtBank.Track[] tracks, PageIo io)
    {
        const long target = 384L * 1024 * 1024;
        const int warmupRounds = 512, measuredRounds = 4096;
        var original = tracks.Select(track => track.Bytes).ToArray();
        var active = new HashSet<string> { tracks[0].Name }; var inactive = new HashSet<string>();
        int destroyed = UnityEngine.Object.DestroyedObjects.Count, loads = io.Loads;
        try
        {
            // Only accounting is controlled here. Real fixture-owned resources,
            // owner-thread validation and the actual compiled trim stay in use.
            foreach (var track in tracks) track.Bytes = 0;
            bank.Trim(null);
            Check(UnityEngine.Object.DestroyedObjects.Count == destroyed, "null active set with no resident bytes keeps the original no-op");
            tracks[0].Bytes = target;
            Check(Error(() => bank.Trim(null)) is NullReferenceException,
                "null active set still reaches the resident-track predicate at the exact budget");
            bank.Trim(inactive);
            Check(tracks[0].Bytes == target && UnityEngine.Object.DestroyedObjects.Count == destroyed,
                "exact-budget inactive residency is retained without a drop");
            tracks[0].Bytes = target + 1; bank.Trim(active);
            Check(tracks[0].Bytes == target + 1 && UnityEngine.Object.DestroyedObjects.Count == destroyed,
                "an over-budget active track remains resident");
            long resident = target - 1; tracks[0].Bytes = resident;
            TrimCalls(bank, active, inactive, warmupRounds);
            GC.GetAllocatedBytesForCurrentThread();
            long allocationStart = GC.GetAllocatedBytesForCurrentThread();
            TrimCalls(bank, active, inactive, measuredRounds);
            long allocated = GC.GetAllocatedBytesForCurrentThread() - allocationStart;
            // Timing is a separate equal workload; no assertion, counter string,
            // clock object, or fixture construction occurs inside either interval.
            long timingStart = System.Diagnostics.Stopwatch.GetTimestamp();
            TrimCalls(bank, active, inactive, measuredRounds);
            long elapsedTicks = System.Diagnostics.Stopwatch.GetTimestamp() - timingStart;
            Check(tracks[0].Bytes == resident && UnityEngine.Object.DestroyedObjects.Count == destroyed && io.Loads == loads,
                "warm trim intervals do not load or destroy owned resources");
            tracks[0].Bytes = long.MaxValue; tracks[1].Bytes = 1;
            Check(Error(() => bank.Trim(null)) is OverflowException && UnityEngine.Object.DestroyedObjects.Count == destroyed,
                "checked resident total overflows before null filtering or destruction, as Sum did");
            var evidence = new { warmupRounds, measuredRounds, invocationsPerInterval = measuredRounds * 2,
                trackCount = tracks.Length, residentBytes = resident, allocatedBytes = allocated,
                allocationPassed = allocated == 0, timingElapsedTicks = elapsedTicks,
                timingFrequency = System.Diagnostics.Stopwatch.Frequency, intervalsAreSeparate = true,
                currentThreadAllocationsOnly = true,
                scope = "Actual compiled ArtBank.Trim with precreated active/inactive sets below the budget; controlled byte accounting and existing tiny-header/Unity boundary. No game, GPU, or FPS claim." };
            trimEntry = evidence;
            Check(allocated == 0, "ArtBank.Trim allocates no managed memory on warm valid budget returns");
            completed.Add("trim-entry-budget-null-overflow-and-warm-allocation");
            return evidence;
        }
        finally { for (int i = 0; i < tracks.Length; i++) tracks[i].Bytes = original[i]; }
    }

    private static object WarmTrimDemand(string template)
    {
        using (var bank = new ArtBank(template, new PageIo()))
        {
            const int count = 8192;
            long budget = 384L * 1024 * 1024;
            ArtBank.Track track = bank.Get("mace_walk", 0);
            Check(track.Bytes > 0 && track.Bytes < budget, "fixture has a resident sub-budget DDS track");
            var bindings = new Dictionary<int, ArtBank.Track> { { 1, track }, { 2, track }, { 3, track } };
            int builds = 0;
            Func<HashSet<string>> snapshot = () =>
            {
                builds++;
                return new HashSet<string>(bindings.Values.Select(binding => binding.Name));
            };
            for (int i = 0; i < 512; i++)
            {
                bank.Trim(snapshot());
                bank.TrimIfOverBudget(snapshot);
            }
            int before = builds;
            long start = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < count; i++) bank.Trim(snapshot());
            long eagerAllocated = GC.GetAllocatedBytesForCurrentThread() - start;
            start = GC.GetAllocatedBytesForCurrentThread();
            for (int i = 0; i < count; i++) bank.TrimIfOverBudget(snapshot);
            long demandAllocated = GC.GetAllocatedBytesForCurrentThread() - start;
            Check(builds == before + count && eagerAllocated > 0 && demandAllocated == 0,
                "warm trim allocates nothing without active-action demand");
            before = builds;
            Check(Task.Run(() => Error(() => bank.TrimIfOverBudget(snapshot))).GetAwaiter().GetResult()
                is InvalidDataException && builds == before, "wrong-thread refusal precedes the active snapshot");
            long resident = track.Bytes;
            track.Bytes = budget;
            try
            {
                bank.TrimIfOverBudget(snapshot);
                Check(builds == before && track.Bytes == budget, "exact-budget trim preserves residency without an active snapshot");
            }
            finally { track.Bytes = resident; }
            completed.Add("warm-trim-snapshot-demand");
            return new { count, eagerAllocated, demandAllocated };
        }
    }

    private static void LegacyPng()
    {
        string root = Path.Combine(output, "legacy-png"); Directory.CreateDirectory(root);
        string[] actions = { "mace_walk", "lance_walk", "mace_canter", "lance_canter", "mace_rest", "lance_rest", "mace_rare_rest", "lance_rare_rest", "medium_lance", "downward_lance", "mace_melee", "mace_cheer", "lance_cheer", "mace_death", "mace_arrow_death", "lance_death", "lance_arrow_death" };
        var catalog = new List<string>();
        foreach (string action in actions)
        {
            int phases = action.Contains("walk") || action.Contains("canter") ? 128 : action.Contains("rest") ? 72 : action.Contains("death") ? 97 : action.Contains("cheer") ? 90 : action == "mace_melee" ? 36 : 50;
            double seconds = (action.Contains("death") ? phases - 1 : phases) / (action.Contains("walk") || action.Contains("canter") ? 40.0 : 20.0);
            catalog.Add(action + "\t" + phases + "\t" + seconds.ToString(CultureInfo.InvariantCulture));
            string folder = Path.Combine(root, action); Directory.CreateDirectory(folder);
            File.WriteAllBytes(Path.Combine(folder, "page0.png"), new byte[] { 1 }); File.WriteAllBytes(Path.Combine(folder, "page0_m.png"), new byte[] { 1 });
            Write(Path.Combine(folder, "frames.tsv"), "slot\talt\tpage\tx\ty\tw\th\tpx\tpy\tppu\n" + string.Concat(Enumerable.Range(0, phases * 8).Select(slot => slot + "\t0\t0\t0\t0\t1\t1\t0\t0\t64\n")));
        }
        Write(Path.Combine(root, "catalog.tsv"), string.Join("\n", catalog) + "\n"); Seal(root);
        int before = Texture2D.PngLoads; var io = new PageIo();
        using (var bank = new ArtBank(root, io))
        {
            var track = bank.Get("mace_walk", 0); var first = track.Sprites[0];
            Check(first != null && Texture2D.PngLoads == before + 2 && io.Loads == 0 && io.Inspections == 0 && bank.DdsCounters() == "format=PNG", "marker-absent shipping build preserves PNG path");
            int lastSlot = track.Rows.Length - 1; var last = bank.Get("mace_walk", lastSlot).Sprites[lastSlot];
            Check(last != null && ReferenceEquals(first, bank.Get("mace_walk", 0).Sprites[0]) &&
                ReferenceEquals(last, bank.Get("mace_walk", lastSlot).Sprites[lastSlot]) && Texture2D.PngLoads == before + 2,
                "PNG warm first and last slots reuse the resident pair and sprites");
            Check(Error(() => bank.Get("mace_walk", -1)) is InvalidDataException &&
                Error(() => bank.Get("mace_walk", lastSlot + 1)) is InvalidDataException &&
                Texture2D.PngLoads == before + 2 && io.Loads == 0 && io.Inspections == 0,
                "PNG out-of-range refusal preserves format selection without page I/O");
        }
        PngFailureCleanup(root);
        completed.Add("CAT_DDS-shipping-build-marker-absent-PNG");
    }

    private static void PngFailureCleanup(string source)
    {
        // Mutate files only after the actual ArtBank inventory check. Payload acquisition,
        // refusal and retry use production code; Unity decoding/destruction are controlled.
        foreach (string fault in new[] { "colour-read", "mask-read", "colour-empty", "mask-empty", "colour-throw", "mask-throw", "mask-throw-destroy" })
        {
            string root = Copy(source, "png-failure-" + fault); var io = new PageIo();
            using (var bank = new ArtBank(root, io))
            {
                bool mask = fault.StartsWith("mask-", StringComparison.Ordinal), throwing = fault.Contains("throw");
                string page = Path.Combine(root, "mace_walk", mask ? "page0_m.png" : "page0.png");
                if (fault.EndsWith("read", StringComparison.Ordinal)) File.Delete(page);
                else if (fault.EndsWith("empty", StringComparison.Ordinal)) File.WriteAllBytes(page, Array.Empty<byte>());
                int made = Texture2D.Created.Count, destroyed = UnityEngine.Object.DestroyedObjects.Count;
                var decodeError = new InvalidOperationException("Controlled PNG decoder failure");
                var cleanupError = new InvalidOperationException("Controlled PNG cleanup failure");
                Texture2D.ThrowPngAt = throwing ? Texture2D.PngLoads + (mask ? 2 : 1) : 0;
                Texture2D.PngFailure = decodeError;
                UnityEngine.Object.FailDestroyAt = fault.EndsWith("destroy", StringComparison.Ordinal) ? destroyed + 1 : 0;
                UnityEngine.Object.DestroyFailure = cleanupError;
                Exception observed;
                try { observed = Error(() => bank.Get("mace_walk", 0)); }
                finally
                {
                    Texture2D.ThrowPngAt = 0; Texture2D.PngFailure = null;
                    UnityEngine.Object.FailDestroyAt = 0; UnityEngine.Object.DestroyFailure = null;
                }
                Check(throwing ? ReferenceEquals(observed, decodeError) :
                    fault.EndsWith("read", StringComparison.Ordinal) ? observed is FileNotFoundException :
                    observed is InvalidDataException && observed.Message == page,
                    "PNG acquisition retains its original read/decode refusal: " + fault);
                var allocated = Texture2D.Created.Skip(made).ToArray();
                Check(allocated.Length == (mask ? 2 : 1) &&
                    allocated.All(texture => texture.Destroyed && UnityEngine.Object.DestroyedObjects.Count(value => ReferenceEquals(value, texture)) == 1) &&
                    UnityEngine.Object.DestroyedObjects.Count == destroyed + allocated.Length,
                    "every locally acquired PNG texture is released exactly once: " + fault);
                File.WriteAllBytes(page, new byte[] { 1 });
                int pngBeforeRetry = Texture2D.PngLoads; var retried = bank.Get("mace_walk", 0);
                Check(retried.Sprites[0] != null && Texture2D.PngLoads == pngBeforeRetry + 2 &&
                    io.Inspections == 0 && io.Loads == 0 && bank.DdsCounters() == "format=PNG",
                    "PNG refusal leaves a clean owner retry without DDS fallback: " + fault);
            }
        }
        completed.Add("PNG-read-decode-cleanup-and-owner-retry");
    }

    private static void QualifiedSmallReader()
    {
        string root = Path.Combine(output, "qualified-small"); Directory.CreateDirectory(root);
        byte[] bytes = SmallDds(true); string path = Path.Combine(root, "page0.dds"); File.WriteAllBytes(path, bytes);
        DdsStatistics before = DdsTexture.GetStatistics(); Texture2D texture = DdsTexture.Load(path, Hash(bytes), 4, 4, "small-qualified");
        DdsStatistics after = DdsTexture.GetStatistics();
        Check(after.FileReads == before.FileReads + 1 && after.HashAttempts == before.HashAttempts + 1 && after.UploadAttempts == before.UploadAttempts + 1, "real qualified read/hash/upload functions execute on small DDS bytes");
        Check(texture.Uploaded.SequenceEqual(bytes.Skip(148)) && texture.format == TextureFormat.BC7 && !texture.isReadable && DdsTexture.PayloadBytes(texture) == 16, "qualified uploader sends exact compressed payload to controlled Unity boundary");
        UnityEngine.Object.Destroy(texture); bytes[bytes.Length - 1] ^= 1; File.WriteAllBytes(path, bytes);
        int uploads = Texture2D.RawUploads;
        Check(Error(() => DdsTexture.Load(path, Hash(SmallDds(true)), 4, 4, "corrupt")) is InvalidDataException && uploads == Texture2D.RawUploads, "actual changed payload hash refuses before upload");
        byte[] mask = SmallDds(false); File.WriteAllBytes(path, mask); Texture2D.FailApplyAt = Texture2D.RawUploads + 1;
        try { Check(Error(() => DdsTexture.Load(path, Hash(mask), 4, 4, "apply-fault")) is InvalidOperationException, "actual qualified upload failure propagates"); }
        finally { Texture2D.FailApplyAt = 0; }
        completed.Add("actual-qualified-small-DDS-reader-and-upload-boundary");
    }

    private static void RootSelection(string template)
    {
        string legacy = Path.Combine(output, "legacy-png");
        string noStaging = Path.Combine(output, "root-no-staging");
        Copy(legacy, "root-no-staging/art");
        ArtBank.RootSelection png = ArtBank.ResolveRoot(noStaging);
        Check(!png.IsDds && png.Root == Path.GetFullPath(Path.Combine(noStaging, "art")), "absent staging selects the accepted art root");
        using (var bank = new ArtBank(png.Root, new PageIo(), png.IsDds))
            Check(bank.Get("mace_walk", 0).Sprites[0] != null && !bank.IsDds, "typed PNG root opens the same accepted bank");

        string partial = Path.Combine(output, "root-partial");
        Copy(legacy, "root-partial/art"); Directory.CreateDirectory(Path.Combine(partial, "art_dds"));
        File.WriteAllBytes(Path.Combine(partial, "art_dds", "page0.dds"), new byte[] { 1 });
        ArtBank.RootSelection staged = ArtBank.ResolveRoot(partial); var partialIo = new PageIo();
        using (var bank = new ArtBank(staged.Root, partialIo, staged.IsDds))
            Check(!staged.IsDds && bank.Get("mace_walk", 0).Sprites[0] != null && partialIo.Inspections == 0 && partialIo.Loads == 0,
                "partial art_dds without a marker cannot switch the legacy bank");

        string dds = Path.Combine(output, "root-dds");
        Copy(legacy, "root-dds/art"); Copy(template, "root-dds/art_dds");
        ArtBank.RootSelection selected = ArtBank.ResolveRoot(dds); var io = new PageIo();
        Check(selected.IsDds && selected.Root == Path.GetFullPath(Path.Combine(dds, "art_dds")), "complete marked staging selects DDS once");
        using (var bank = new ArtBank(selected.Root, io, selected.IsDds))
            Check(bank.IsDds && bank.Get("mace_walk", 0).Sprites[0] != null && io.Loads == 2,
                "the typed selected DDS root reaches the real ArtBank loading branch");

        string corrupt = Path.Combine(output, "root-corrupt-marker");
        Copy(legacy, "root-corrupt-marker/art"); Copy(template, "root-corrupt-marker/art_dds");
        Write(Path.Combine(corrupt, "art_dds", CatDdsBank.Marker), "CORRUPT\n");
        ArtBank.RootSelection corruptChoice = ArtBank.ResolveRoot(corrupt); int pngBefore = Texture2D.PngLoads;
        Check(corruptChoice.IsDds && Error(() => new ArtBank(corruptChoice.Root, new PageIo(), corruptChoice.IsDds)) is InvalidDataException
            && Texture2D.PngLoads == pngBefore, "present corrupt DDS marker fails closed instead of selecting a valid legacy fallback");

        string removed = Path.Combine(output, "root-marker-removed");
        Copy(template, "root-marker-removed/art_dds"); ArtBank.RootSelection beforeRemoval = ArtBank.ResolveRoot(removed);
        File.Delete(Path.Combine(beforeRemoval.Root, CatDdsBank.Marker));
        File.WriteAllBytes(Path.Combine(beforeRemoval.Root, "page0.png"), new byte[] { 1 });
        Exception removal = Error(() => new ArtBank(beforeRemoval.Root, new PageIo(), beforeRemoval.IsDds));
        Check(beforeRemoval.IsDds && removal is InvalidDataException && removal.Message == "Selected Cataphract art bank format changed before opening.",
            "removing the selected DDS marker refuses before opening either format");

        string added = Path.Combine(output, "root-marker-added");
        Copy(legacy, "root-marker-added/art"); ArtBank.RootSelection beforeAddition = ArtBank.ResolveRoot(added);
        Write(Path.Combine(beforeAddition.Root, CatDdsBank.Marker), "CATDDS1\n");
        Exception addition = Error(() => new ArtBank(beforeAddition.Root, new PageIo(), beforeAddition.IsDds));
        Check(!beforeAddition.IsDds && addition is InvalidDataException && addition.Message == "Selected Cataphract art bank format changed before opening.",
            "adding a marker to the already selected legacy root refuses a format switch");
        Check(Texture2D.PngLoads == pngBefore, "corrupt selected DDS and selected-format races cannot enter PNG fallback");

        string lateStaging = Path.Combine(output, "root-late-staging");
        Copy(legacy, "root-late-staging/art"); ArtBank.RootSelection frozen = ArtBank.ResolveRoot(lateStaging);
        Copy(template, "root-late-staging/art_dds");
        using (var bank = new ArtBank(frozen.Root, new PageIo(), frozen.IsDds))
            Check(!frozen.IsDds && !bank.IsDds && bank.Get("mace_walk", 0).Sprites[0] != null,
                "new staging outside the chosen root cannot replace the immutable earlier selection");
        Check(Texture2D.PngLoads == pngBefore + 2, "only the explicitly selected late-staging legacy bank loads PNG pages");
        completed.Add("typed-single-root-selection-and-format-change-refusals");
    }

    private sealed class AsyncPageIo : PageIo, CatDdsBank.IPrefetchPageIo
    {
        internal int CurrentState = 1, Requests, StateCalls;
        public void Prefetch(string path, string hash, int width, int height) { Requests++; }
        public int State(string path, string hash, int width, int height) { StateCalls++; return CurrentState; }
        public bool TryLoad(string path, string hash, int width, int height, string name, out Texture2D texture)
        { texture = null; if(CurrentState != 2) return false; texture = Load(path, hash, width, height, name); return true; }
    }
    private static void FirstUseBudgetedPair(string template)
    {
        string root = Copy(template, "async-first-use"); var io = new AsyncPageIo();
        AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot, null);
        using (var bank = new ArtBank(root, io))
        {
            Time.frameCount = 400;
            Exception wrongThread = Task.Run(() => Error(() => bank.TryGet("mace_walk",0,out _))).GetAwaiter().GetResult();
            Check(wrongThread is InvalidDataException && io.Loads == 0 && io.Requests == 0, "wrong-thread deferred draw refuses before prefetch or Unity work");
            Check(!bank.TryGet("mace_walk", 0, out _) && io.Loads == 0 && io.Requests == 2, "pending background verification never reads or uploads on owner thread");
            for(int repeat=0;repeat<1000;repeat++) Check(!bank.TryGet("mace_walk",0,out _),"same-frame pending renderer cannot publish");
            Check(io.Requests == 2 && io.StateCalls == 1,"1000 pending renderers share one request/poll per page/frame");
            io.CurrentState = 2;
            AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot, Time.frameCount);
            Check(!bank.TryGet("mace_walk", 0, out _) && io.Loads == 0, "another plugin's upload holds Cataphract frame");
            Time.frameCount++;
            Check(!bank.TryGet("mace_walk", 0, out _) && io.Loads == 1, "first free frame uploads colour only and exposes no partial pair");
            int requestsAfterUpload=io.Requests, pollsAfterUpload=io.StateCalls;
            for(int repeat=0;repeat<1000;repeat++) Check(!bank.TryGet("mace_walk",0,out _),"same-frame uploaded renderer cannot publish mask");
            Check(io.Loads == 1 && io.Requests == requestsAfterUpload && io.StateCalls == pollsAfterUpload, "1000 camera/driver repeats do no new prefetch or polling after upload");
            Time.frameCount++;
            Check(bank.TryGet("mace_walk", 0, out var track) && io.Loads == 2 && track.Sprites[0] != null, "later frame commits mask and complete original sprite/material pair");
            Check(bank.TryGet("mace_walk", 0, out _) && io.Loads == 2, "warm art consumes no additional upload budget");
        }
        var starving = new AsyncPageIo { CurrentState = 2 }; Time.frameCount = 1000;
        using(var delayed = new ArtBank(Copy(template, "async-starvation"), starving))
        {
            AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot, Time.frameCount);
            Check(!delayed.TryGet("mace_walk",0,out _) && starving.Loads == 0, "foreign budget begins bounded deferral");
            Time.frameCount += 45; AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot, Time.frameCount);
            Check(!delayed.TryGet("mace_walk",0,out _) && starving.Loads == 0, "foreign budget retained through frame45");
            Time.frameCount++; AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot, Time.frameCount);
            Check(!delayed.TryGet("mace_walk",0,out _) && starving.Loads == 1, "after45frames ready colour makes one bounded upload");
            Check(!delayed.TryGet("mace_walk",0,out _) && starving.Loads == 1, "starvation escape still prevents second Cat upload in one frame");
            Time.frameCount++;
            Check(delayed.TryGet("mace_walk",0,out _) && starving.Loads == 2, "bounded colour deferral finishes pair on later frame");
        }
        var half = new AsyncPageIo { CurrentState = 2 }; Time.frameCount++;
        var pending = new ArtBank(Copy(template, "async-dispose"), half);
        Check(!pending.TryGet("mace_walk", 0, out _) && half.Loads == 1, "fixture leaves exactly one unpublished colour texture");
        pending.Dispose(); Check(half.Created[0].Destroyed, "disposing a pending half pair releases its Unity texture");
        var bad = new AsyncPageIo { CurrentState = 2, FailMask = true }; Time.frameCount++;
        using (var failure = new ArtBank(Copy(template, "async-mask-failure"), bad))
        {
            Check(!failure.TryGet("mace_walk", 0, out _), "failure fixture begins with unpublished colour"); Time.frameCount++;
            Check(Error(() => failure.TryGet("mace_walk", 0, out _)) is InvalidOperationException && bad.Created[0].Destroyed, "mask failure destroys held colour and cannot expose partial art");
        }
        AppDomain.CurrentDomain.SetData(ByzantineStartupArt.FirstUseBudget.Slot, null);
        completed.Add("shared-budget-background-pending-partial-pair-and-cleanup");
    }

    private static void PoolAndReadyHandoff()
    {
        string path = Path.Combine(output, "pool-large.dds"), smaller = Path.Combine(output, "pool-small.dds");
        var header = Header(2048, 1024); var large = new byte[148 + 2048 * 1024]; Array.Copy(header, large, 148); File.WriteAllBytes(path, large);
        byte[] first = DdsTexture.ReadCore(path, Hash(large), 2048, 1024, false);
        Check(first.Length == large.Length, "real reader rents exact initial large extent"); DdsBufferPool.Return(first);
        header = Header(1024, 1024); var small = new byte[148 + 1024 * 1024]; Array.Copy(header, small, 148); File.WriteAllBytes(smaller, small);
        byte[] again = DdsTexture.ReadCore(smaller, Hash(small), 1024, 1024, false);
        Check(ReferenceEquals(first, again) && DdsBufferPool.LogicalLength(again) == small.Length && again.Length > small.Length, "same pool reuses larger buffer while hashing only smaller logical file");
        var uploaded = DdsTexture.Upload(again,1024,1024,"pooled-smaller");
        Check(uploaded.width == 1024 && DdsBufferPool.Returned >= 2, "logical extent validates and upload returns issued buffer"); UnityEngine.Object.Destroy(uploaded);
        Check(!DdsTexture.TryTakePrefetched(smaller,Hash(small),1024,1024,out _), "unrequested nonblocking take does not read synchronously");
        DdsTexture.Prefetch(smaller, Hash(small), 1024, 1024, true);
        var timer=System.Diagnostics.Stopwatch.StartNew();byte[] prepared=null;
        while(timer.Elapsed.TotalSeconds<3 && !DdsTexture.TryTakePrefetched(smaller,Hash(small),1024,1024,out prepared)) System.Threading.Thread.Sleep(1);
        Check(prepared != null && DdsBufferPool.LogicalLength(prepared) == small.Length, "actual background reader hands off exact verified pooled bytes"); DdsBufferPool.Return(prepared);
        completed.Add("pooled-logical-extent-and-nonblocking-verified-handoff");
    }

    public static int Main(string[] args)
    {
        if (args.Length != 2) throw new ArgumentException("Expected accepted source-art directory and fresh owned output directory");
        string source = Path.GetFullPath(args[0]); output = Path.GetFullPath(args[1]);
        if (Directory.Exists(output)) throw new InvalidDataException("Preserve earlier fixture evidence; output must be fresh");
        Directory.CreateDirectory(output);
        bool complete = false; string failure = null;
        try
        {
            string template = BuildBoundFixture(source);
            MarkerInventoryPaths(template); Happy(template); PolicyRefusals(template); LazyCorruptionAndFailure(template); Trim(template); trimDemand = WarmTrimDemand(template); LegacyPng(); RootSelection(template); QualifiedSmallReader(); FirstUseBudgetedPair(template); PoolAndReadyHandoff();
            complete = true; return 0;
        }
        catch (Exception error) { failure = error.ToString(); Console.Error.WriteLine(error); return 1; }
        finally
        {
            File.WriteAllText(Path.Combine(output, "RESULT.json"), JsonSerializer.Serialize(new {
                schema = "cat-dds-managed-boundary-checks/1", complete, checks, cases = completed,
                assemblySha256 = Hash(File.ReadAllBytes(typeof(Program).Assembly.Location)), runtimeVersion = Environment.Version.ToString(), trimDemand,
                actual_game_or_Unity_executed = false, converted_art_pixels_verified = false,
                complete_bank_page_Io = "controlled tiny headers; not real DDS payload qualification",
                qualified_helpers = "actual byte reader/hash/upload and pool; additive ready-only handoff; controlled Unity boundary",
                trimEntry,
                bytes_written = Directory.GetFiles(output, "*", SearchOption.AllDirectories).Sum(path => new FileInfo(path).Length), failure
            }, new JsonSerializerOptions { WriteIndented = true }) + "\n", Utf8);
        }
    }
}
