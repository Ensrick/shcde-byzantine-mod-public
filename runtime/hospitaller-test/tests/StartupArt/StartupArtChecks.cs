// Offline checks for Hospitaller 0.1.3.3 (deferred art). Usage:
//   StartupArtChecks.exe                                     synthetic and decoder checks only
//   StartupArtChecks.exe <installed art dir> <pillow.json>   plus the actual 44 page files against Pillow and
//                                                            against the historical 0.1.3 Atlas (baseline control)
//   ... <art dir> <pillow.json> --estimate                   plus offline timing estimates (CLR, not the game's Mono)
// What this proves: the production loader's verification, ordering, failure and Unity-call contract, and that its
// decoded bytes equal two independent decoders (Pillow, GDI+). It does not run Unity, the GPU or the game.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using HospitallerTest;
using UnityEngine;

internal static class Program
{
    private static int pass, fail;
    private static readonly List<string> log = new List<string>();

    private static void Check(bool ok, string what)
    {
        if (ok) pass++;
        else { fail++; Console.WriteLine("FAIL " + what); }
    }

    private static int Main(string[] args)
    {
        Texture2D.MainThread = Thread.CurrentThread.ManagedThreadId; // any Unity call from the worker throws
        Console.WriteLine("SHA256.Create() = " + SHA256.Create().GetType().FullName + ", runtime " + Environment.Version);
        DecoderChecks();
        SyntheticChecks();
        SelfCheckChecks();
        if (args.Length >= 2) RealArtChecks(args[0], args[1]);
        if (args.Length >= 3 && args[2] == "--estimate") Estimate(args[0]);
        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }

    // ---------- PNG writing for synthetic inputs ----------
    private static readonly uint[] CrcTable = Enumerable.Range(0, 256).Select(n =>
    { uint c = (uint)n; for (int k = 0; k < 8; k++) c = (c & 1) != 0 ? 0xEDB88320u ^ (c >> 1) : c >> 1; return c; }).ToArray();

    private static uint Crc(byte[] b, int o, int n)
    {
        uint c = 0xFFFFFFFFu;
        for (int i = o; i < o + n; i++) c = CrcTable[(c ^ b[i]) & 0xFF] ^ (c >> 8);
        return c ^ 0xFFFFFFFFu;
    }

    private static void Chunk(Stream s, string type, byte[] data)
    {
        var b = new byte[data.Length + 4];
        Encoding.ASCII.GetBytes(type, 0, 4, b, 0); Buffer.BlockCopy(data, 0, b, 4, data.Length);
        s.Write(BE((uint)data.Length), 0, 4); s.Write(b, 0, b.Length); s.Write(BE(Crc(b, 0, b.Length)), 0, 4);
    }

    private static byte[] BE(uint v) => new[] { (byte)(v >> 24), (byte)(v >> 16), (byte)(v >> 8), (byte)v };

    private static byte[] Zlib(byte[] raw)
    {
        uint a = 1, b = 0;
        foreach (byte x in raw) { a = (a + x) % 65521; b = (b + a) % 65521; }
        using (var ms = new MemoryStream())
        {
            ms.WriteByte(0x78); ms.WriteByte(0x9C);
            using (var d = new DeflateStream(ms, CompressionLevel.Optimal, true)) d.Write(raw, 0, raw.Length);
            ms.Write(BE((b << 16) | a), 0, 4);
            return ms.ToArray();
        }
    }

    // rgba is top-down RGBA8. filters: per-row PNG filter type (applied for real; 5 writes raw bytes as invalid).
    private static byte[] Png(int w, int h, byte[] rgba, int[] filters = null, bool extraRow = false,
        string extraChunk = null, byte depth = 8, byte colour = 6, byte interlace = 0)
    {
        int stride = w * 4;
        var raw = new MemoryStream();
        var prev = new byte[stride];
        for (int y = 0; y < h + (extraRow ? 1 : 0); y++)
        {
            int ft = filters == null ? 0 : filters[y % filters.Length];
            var row = new byte[stride];
            if (y < h) Buffer.BlockCopy(rgba, y * stride, row, 0, stride);
            raw.WriteByte((byte)ft);
            for (int i = 0; i < stride; i++)
            {
                int a = i >= 4 ? row[i - 4] : 0, b = prev[i], c = i >= 4 ? prev[i - 4] : 0, pred;
                switch (ft)
                {
                    case 1: pred = a; break;
                    case 2: pred = b; break;
                    case 3: pred = (a + b) >> 1; break;
                    case 4: { int p = a + b - c, pa = Math.Abs(p - a), pb = Math.Abs(p - b), pc = Math.Abs(p - c); pred = pa <= pb && pa <= pc ? a : pb <= pc ? b : c; break; }
                    default: pred = 0; break;
                }
                raw.WriteByte((byte)(row[i] - pred));
            }
            prev = row;
        }
        using (var s = new MemoryStream())
        {
            s.Write(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 }, 0, 8);
            var ihdr = new byte[13];
            Buffer.BlockCopy(BE((uint)w), 0, ihdr, 0, 4); Buffer.BlockCopy(BE((uint)h), 0, ihdr, 4, 4);
            ihdr[8] = depth; ihdr[9] = colour; ihdr[12] = interlace;
            Chunk(s, "IHDR", ihdr);
            if (extraChunk == "gAMA") Chunk(s, "gAMA", BE(45455));
            if (extraChunk == "tEXt") Chunk(s, "tEXt", Encoding.ASCII.GetBytes("Comment\0synthetic"));
            byte[] z = Zlib(raw.ToArray());
            int half = z.Length / 2; // two IDAT chunks, to exercise concatenation
            Chunk(s, "IDAT", z.Take(half).ToArray()); Chunk(s, "IDAT", z.Skip(half).ToArray());
            Chunk(s, "IEND", new byte[0]);
            return s.ToArray();
        }
    }

    private static byte[] Pattern(int w, int h, int seed)
    {
        var r = new Random(seed); var b = new byte[w * h * 4]; r.NextBytes(b);
        b[3] = 0; // a transparent pixel with colour
        return b;
    }

    private static byte[] Flip(byte[] topDown, int w, int h, bool argb = false)
    {
        int stride = w * 4; var o = new byte[topDown.Length];
        for (int y = 0; y < h; y++)
            for (int i = 0; i < stride; i += 4)
            {
                int s = y * stride + i, d = (h - 1 - y) * stride + i;
                if (!argb) { o[d] = topDown[s]; o[d + 1] = topDown[s + 1]; o[d + 2] = topDown[s + 2]; o[d + 3] = topDown[s + 3]; }
                else { o[d] = topDown[s + 3]; o[d + 1] = topDown[s]; o[d + 2] = topDown[s + 1]; o[d + 3] = topDown[s + 2]; }
            }
        return o;
    }

    private static string Sha(byte[] b) { using (var s = SHA256.Create()) return BitConverter.ToString(s.ComputeHash(b)).Replace("-", "").ToLowerInvariant(); }

    // ---------- decoder ----------
    // Pillow's decode of Atlas.Fixture in Unity row order (tests/StartupArt/make_fixture.py UNITY_ORDER_RGBA).
    private static readonly byte[] FixtureUnityRgba = {
        178, 192, 76, 41, 229, 240, 251, 6, 17, 28, 39, 50, 166, 4, 115, 113, 105, 116, 127, 138, 149, 160, 171, 182, 43, 224, 66, 28, 237, 248, 3, 14,
        143, 56, 142, 142, 192, 203, 214, 225, 236, 247, 2, 13, 5, 237, 209, 124, 68, 79, 90, 101, 112, 123, 134, 145, 53, 148, 242, 90, 200, 211, 222, 255,
        152, 91, 134, 161, 155, 166, 177, 188, 199, 210, 221, 232, 219, 76, 211, 17, 31, 42, 53, 64, 75, 86, 97, 108, 197, 253, 6, 221, 163, 174, 185, 196,
        64, 82, 72, 200, 118, 129, 140, 151, 162, 173, 184, 195, 185, 105, 93, 58, 250, 5, 16, 27, 38, 49, 60, 71, 239, 77, 7, 183, 126, 137, 148, 159,
        223, 174, 81, 176, 81, 92, 103, 114, 125, 136, 147, 158, 92, 200, 59, 139, 213, 224, 235, 246, 1, 12, 23, 34, 208, 16, 219, 212, 89, 100, 111, 122,
        200, 17, 99, 0, 44, 55, 66, 77, 88, 99, 110, 121, 248, 182, 216, 143, 176, 187, 198, 209, 220, 231, 242, 253, 37, 61, 110, 61, 52, 63, 74, 85 };

    private static bool Decode(byte[] png, bool argb, out byte[] px, out string why) =>
        PngDecoder.TryDecode(png, argb, n => new byte[n], out px, out _, out _, out why);

    private static void DecoderChecks()
    {
        Check(Decode(Atlas.Fixture, false, out byte[] f, out _) && f.SequenceEqual(FixtureUnityRgba), "fixture RGBA equals Pillow in Unity row order");
        var argb = new byte[FixtureUnityRgba.Length];
        for (int i = 0; i < argb.Length; i += 4) { argb[i] = FixtureUnityRgba[i + 3]; argb[i + 1] = FixtureUnityRgba[i]; argb[i + 2] = FixtureUnityRgba[i + 1]; argb[i + 3] = FixtureUnityRgba[i + 2]; }
        Check(Decode(Atlas.Fixture, true, out byte[] fa, out _) && fa.SequenceEqual(argb), "fixture ARGB32 channel order");
        Check(ImageConversion.GdiDecode(Atlas.Fixture, out _, out _).SequenceEqual(FixtureUnityRgba), "GDI+ double agrees with Pillow on the fixture");
        Check(((Atlas.Fixture[0x29 + 2] >> 1) & 3) == 1, "fixture deflate uses Huffman codes, not a stored block");
        Check(Enumerable.Range(0, 6).Select(y => (int)Inflate(Atlas.Fixture)[y * 33]).SequenceEqual(new[] { 0, 1, 2, 3, 4, 4 }), "fixture rows use filters 0,1,2,3,4,4");

        foreach (var (w, h, seed) in new[] { (1, 1, 1), (3, 7, 2), (17, 5, 3), (64, 9, 4) })
        {
            byte[] top = Pattern(w, h, seed);
            byte[] png = Png(w, h, top, new[] { 0, 1, 2, 3, 4 });
            Check(Decode(png, false, out byte[] px, out string why) && px.SequenceEqual(Flip(top, w, h)), $"all filters {w}x{h} ({why})");
            Check(Decode(png, true, out byte[] pa, out _) && pa.SequenceEqual(Flip(top, w, h, true)), $"all filters ARGB {w}x{h}");
            Check(ImageConversion.GdiDecode(png, out _, out _).SequenceEqual(Flip(top, w, h)), $"GDI+ agrees {w}x{h}");
        }
        byte[] t = Pattern(8, 8, 9);
        Check(Decode(Png(8, 8, t, extraChunk: "tEXt"), false, out byte[] tx, out _) && tx.SequenceEqual(Flip(t, 8, 8)), "text chunk ignored");
        Check(!Decode(Png(8, 8, t, extraChunk: "gAMA"), false, out _, out string g) && g == "chunk gAMA", "gAMA keeps Unity's decoder");
        Check(!Decode(Png(8, 8, t, interlace: 1), false, out _, out _), "interlaced keeps Unity's decoder");
        Check(!Decode(Png(8, 8, t, depth: 16), false, out _, out _), "16-bit keeps Unity's decoder");
        Check(!Decode(Png(8, 8, t, colour: 2), false, out _, out _), "RGB keeps Unity's decoder");
        Check(!Decode(Png(8, 8, t, new[] { 5 }), false, out _, out string bad) && bad == "filter 5", "unknown filter refused");
        Check(!Decode(Png(8, 8, t, extraRow: true), false, out _, out string extra) && extra == "extra image data", "extra image data refused");
        byte[] cut = Png(8, 8, t); Array.Resize(ref cut, cut.Length - 30);
        Check(!Decode(cut, false, out _, out _), "truncated file refused");
        Check(!Decode(new byte[60], false, out _, out _), "not a PNG");
    }

    private static byte[] Inflate(byte[] png)
    {
        int len = (png[0x21] << 24) | (png[0x22] << 16) | (png[0x23] << 8) | png[0x24];
        using (var d = new DeflateStream(new MemoryStream(png, 0x29 + 2, len - 2), CompressionMode.Decompress))
        using (var o = new MemoryStream()) { d.CopyTo(o); return o.ToArray(); }
    }

    // ---------- synthetic atlas ----------
    private const int Side = 16;

    private sealed class Synthetic
    {
        internal string Dir, Json;
        internal readonly Dictionary<string, byte[]> TopDown = new Dictionary<string, byte[]>();
        internal readonly Dictionary<string, byte[]> Files = new Dictionary<string, byte[]>();
    }

    private static Synthetic MakeAtlas(int pageCount = 2, Func<string, byte[], byte[]> fileOverride = null,
        Func<string, string, string> json = null, int cellX = 1)
    {
        var a = new Synthetic { Dir = Path.Combine(Path.GetTempPath(), "hosp0133-" + Guid.NewGuid().ToString("N")) };
        Directory.CreateDirectory(a.Dir);
        var pages = new List<string>();
        for (int p = 0; p < pageCount; p++)
        {
            string img = $"page_{p:00}.png", msk = $"page_{p:00}_m.png";
            foreach (string name in new[] { img, msk })
            {
                byte[] top = Pattern(Side, Side, name.GetHashCode());
                byte[] bytes = Png(Side, Side, top, new[] { 0, 1, 2, 3, 4 });
                if (fileOverride != null) bytes = fileOverride(name, bytes);
                a.TopDown[name] = top; a.Files[name] = bytes;
                File.WriteAllBytes(Path.Combine(a.Dir, name), bytes);
            }
            pages.Add($"{{\"image\":\"{img}\",\"mask\":\"{msk}\",\"imageSha\":\"{Sha(a.Files[img])}\",\"maskSha\":\"{Sha(a.Files[msk])}\"}}");
        }
        var clips = new List<string>();
        int n = 0;
        foreach (string key in Policy.Clips)
        {
            var cells = new List<string>();
            for (int i = 0; i < 16; i++, n++) // count 2, eight facings
                cells.Add($"{{\"page\":{n % pageCount},\"x\":{(n % 5) * cellX},\"y\":{n % 7},\"w\":{3 + n % 6},\"h\":{4 + n % 5},\"pivotX\":{1.5 + n % 3},\"pivotY\":{0.25 * (n % 4)}}}");
            clips.Add($"{{\"key\":\"{key}\",\"count\":2,\"seconds\":{0.5 + clips.Count},\"loop\":{(clips.Count % 2 == 0 ? "true" : "false")},\"cells\":[{string.Join(",", cells)}]}}");
        }
        string text = $"{{\"schema\":1,\"pages\":[{string.Join(",", pages)}],\"clips\":[{string.Join(",", clips)}]}}";
        if (json != null) text = json(text, a.Dir);
        a.Json = Path.Combine(a.Dir, "atlas.json");
        File.WriteAllText(a.Json, text);
        return a;
    }

    private static Upload ManagedRgba() => new Upload { Managed = true, Format = TextureFormat.RGBA32, Note = "test managed RGBA32" };

    private static bool PumpToEnd(Atlas atlas, int maxMs = 60000)
    {
        var clock = Stopwatch.StartNew();
        while (!atlas.Complete && atlas.Failure == null && clock.ElapsedMilliseconds < maxMs) { atlas.Pump(); Thread.Sleep(0); }
        return atlas.Complete;
    }

    private static T Field<T>(object o, string name) =>
        (T)o.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic).GetValue(o);

    private sealed class Drawn
    {
        internal string Cell; internal Sprite Sprite; internal Material Material;
    }

    // Draw every cell of every clip, with chop values that include both clamps.
    private static List<Drawn> DrawAll(Action<SpriteRenderer, string, int, int, int> draw, IEnumerable<Clip> clips)
    {
        var all = new List<Drawn>();
        foreach (Clip c in clips)
            for (int frame = -1; frame <= c.count; frame++)
                for (int facing = 0; facing < 9; facing++)
                {
                    var r = new SpriteRenderer();
                    draw(r, c.key, frame, facing, (frame * 8 + facing) % 9 - 1);
                    int index = Math.Max(0, Math.Min(c.count - 1, frame)) * 8 + (facing & 7);
                    all.Add(new Drawn { Cell = c.key + "#" + index, Sprite = r.sprite, Material = r.sharedMaterial });
                }
        return all;
    }

    private static string Describe(Drawn d)
    {
        Sprite s = d.Sprite; Material m = d.Material; Texture2D t = s.Texture, k = m.Textures["_TeamMask"];
        return string.Join("|", s.Rect.x, s.Rect.y, s.Rect.width, s.Rect.height, s.Pivot.x.ToString("R"), s.Pivot.y.ToString("R"),
            s.PixelsPerUnit, s.Extrude, s.MeshType, s.hideFlags,
            t.DataSha, t.width, t.height, t.format, t.graphicsFormat, t.mipmapCount, t.MipChain, t.filterMode, t.wrapMode, t.hideFlags, t.NonReadable, t.Applied,
            m.Shader.Name, m.Floats["_SpriteCutoff"].ToString("R"), m.hideFlags, k.DataSha, k.width, k.filterMode, k.wrapMode, k.hideFlags, k.NonReadable);
    }

    private static void Equivalent(List<Drawn> candidate, List<Drawn> baseline, string label)
    {
        bool same = candidate.Count == baseline.Count;
        int firstDiff = -1;
        for (int i = 0; same && i < candidate.Count; i++)
            if (Describe(candidate[i]) != Describe(baseline[i])) { same = false; firstDiff = i; }
        Check(same, $"{label}: {candidate.Count} draws identical to the 0.1.3 baseline" +
            (firstDiff >= 0 ? $" (first difference at {firstDiff}: {Describe(candidate[firstDiff])} vs {Describe(baseline[firstDiff])})" : ""));
        // Sprite reuse: the same cell returns the same Sprite object on repeat draws (as the eager bank did).
        var bySprite = candidate.GroupBy(d => d.Cell).All(g => g.Select(d => d.Sprite.Id).Distinct().Count() == 1);
        Check(bySprite, label + ": a cell's Sprite is created once and reused");
    }

    private static void SyntheticChecks()
    {
        // S1/S2: managed path against the historical eager Atlas on the same files.
        var a = MakeAtlas();
        var atlas = new Atlas(a.Json, ManagedRgba(), log.Add);
        Check(!Field<Texture2D[]>(atlas, "pages").Any(p => p != null), "no texture exists before Begin");
        atlas.Begin();
        Check(PumpToEnd(atlas), "managed atlas completes by pumping " + atlas.Failure);
        var pages = Field<Texture2D[]>(atlas, "pages"); var masks = Field<Texture2D[]>(atlas, "masks");
        foreach (var (tex, name) in pages.Select((t, i) => (t, $"page_{i:00}.png")).Concat(masks.Select((t, i) => (t, $"page_{i:00}_m.png"))))
            Check(tex.Route == "raw" && tex.Data.SequenceEqual(Flip(a.TopDown[name], Side, Side)) && tex.NonReadable && tex.Applied && !tex.MipChain &&
                tex.filterMode == FilterMode.Point && tex.wrapMode == TextureWrapMode.Clamp && tex.hideFlags == HideFlags.HideAndDontSave,
                "managed upload bytes and settings " + name);
        Check(log.Any(l => l.StartsWith("Hospitaller art deferred:")) && log.Any(l => l.StartsWith("Hospitaller art ready") && l.Contains("4 decoded off the Unity thread, 0 by Unity LoadImage")), "deferred and ready log lines");
        var baseline = new HospitallerBaseline.Atlas(a.Json);
        Equivalent(DrawAll(atlas.Draw, atlas.Clips.Values), DrawAll(baseline.Draw, baseline.Clips.Values), "synthetic managed");
        Check(atlas.Clips.Keys.SequenceEqual(baseline.Clips.Keys) &&
            atlas.Clips.All(kv => kv.Value.seconds == baseline.Clips[kv.Key].seconds && kv.Value.loop == baseline.Clips[kv.Key].loop && kv.Value.count == baseline.Clips[kv.Key].count),
            "clip timing, loop and count identical");

        // S3: a draw before any pump completes synchronously with the same result.
        var early = new Atlas(a.Json, ManagedRgba(), log.Add);
        early.Begin();
        Check(!early.Complete, "not complete straight after Begin");
        var earlyDraws = DrawAll(early.Draw, early.Clips.Values);
        Check(early.Complete, "first draw completed the atlas (first-use wait)");
        Equivalent(earlyDraws, DrawAll(baseline.Draw, baseline.Clips.Values), "synthetic draw-before-pump");
        early.Pump(); Check(early.Complete && early.Failure == null, "pump after completion is a no-op");

        // S5: Unity decoder mode (self-check failed): every file reaches LoadImage as its exact verified bytes.
        ImageConversion.Calls.Clear();
        var native = new Atlas(a.Json, Upload.Native("test"), log.Add); native.Begin();
        Check(PumpToEnd(native), "native-mode atlas completes");
        Check(ImageConversion.Calls.Count == 4 && ImageConversion.Calls.All(c => c.MarkNonReadable) &&
            ImageConversion.Calls.Select(c => Sha(c.Bytes)).SequenceEqual(new[] { "page_00.png", "page_00_m.png", "page_01.png", "page_01_m.png" }.Select(n => Sha(a.Files[n]))),
            "LoadImage receives each verified file once, in manifest order, markNonReadable");
        Equivalent(DrawAll(native.Draw, native.Clips.Values), DrawAll(baseline.Draw, baseline.Clips.Values), "synthetic native mode");

        // S6: one file outside the decoder's format falls back to LoadImage alone.
        var g = MakeAtlas(fileOverride: (name, bytes) => name == "page_01.png" ? Png(Side, Side, Pattern(Side, Side, name.GetHashCode()), extraChunk: "gAMA") : bytes);
        ImageConversion.Calls.Clear(); log.Clear();
        var mixed = new Atlas(g.Json, ManagedRgba(), log.Add); mixed.Begin();
        Check(PumpToEnd(mixed), "mixed atlas completes");
        Check(ImageConversion.Calls.Count == 1 && Sha(ImageConversion.Calls[0].Bytes) == Sha(g.Files["page_01.png"]), "only the gAMA file used LoadImage, with its verified bytes");
        Check(log.Any(l => l.Contains("3 decoded off the Unity thread, 1 by Unity LoadImage (first fallback: page_01.png: chunk gAMA)")), "fallback is logged with its reason");
        Equivalent(DrawAll(mixed.Draw, mixed.Clips.Values), DrawAll(new HospitallerBaseline.Atlas(g.Json).Draw, mixed.Clips.Values), "synthetic mixed");

        // S4: hash mismatch refuses, as before, with the same message.
        var h = MakeAtlas();
        byte[] tampered = (byte[])h.Files["page_01_m.png"].Clone(); tampered[tampered.Length - 20] ^= 1;
        File.WriteAllBytes(Path.Combine(h.Dir, "page_01_m.png"), tampered);
        var bad = new Atlas(h.Json, ManagedRgba(), log.Add); bad.Begin();
        Check(!PumpToEnd(bad) && bad.Failure is InvalidDataException && bad.Failure.Message == "Atlas hash mismatch: page_01_m.png", "hash mismatch fails with the 0.1.3 message: " + bad.Failure?.Message);
        Check(Field<Texture2D[]>(bad, "masks")[1] == null, "the mismatching file never became a texture");
        bool threw = false;
        try { bad.Draw(new SpriteRenderer(), "ready", 0, 0, 0); } catch (InvalidOperationException ex) { threw = ex.InnerException?.Message == "Atlas hash mismatch: page_01_m.png"; }
        Check(threw, "draw refuses after a hash mismatch");
        bool baselineThrew = false;
        try { new HospitallerBaseline.Atlas(h.Json); } catch (InvalidDataException ex) { baselineThrew = ex.Message == "Atlas hash mismatch: page_01_m.png"; }
        Check(baselineThrew, "baseline refuses the same file with the same message");
        var hashedEarly = new Atlas(h.Json, ManagedRgba(), log.Add); hashedEarly.Begin();
        threw = false;
        try { hashedEarly.EnsureReady(); } catch (InvalidOperationException ex) { threw = ex.InnerException is InvalidDataException; }
        Check(threw && !hashedEarly.Complete, "first-use wait also refuses a mismatch");

        // S7: Unity decode failure.
        ImageConversion.Fail = true;
        var failing = new Atlas(a.Json, Upload.Native("test"), log.Add); failing.Begin();
        Check(!PumpToEnd(failing) && failing.Failure is InvalidDataException && failing.Failure.Message == "page_00.png", "LoadImage failure names the file as before");
        ImageConversion.Fail = false;

        // S8: manifest problems still refuse at startup, before any file is read.
        void Refuses(string label, Func<string, string, string> edit, Type type, string message)
        {
            var m = MakeAtlas(json: edit); int before = UnityEngine.Object.Created.OfType<Texture2D>().Count();
            Exception caught = null;
            try { new Atlas(m.Json, ManagedRgba(), log.Add); } catch (Exception ex) { caught = ex; }
            Check(caught != null && caught.GetType() == type && caught.Message == message &&
                UnityEngine.Object.Created.OfType<Texture2D>().Count() == before, $"{label} refuses at startup ({caught?.GetType().Name}: {caught?.Message})");
        }
        Refuses("missing clip", (j, d) => j.Replace("\"key\":\"to_ready\"", "\"key\":\"other\""), typeof(InvalidDataException), "Missing to_ready");
        Refuses("incomplete clip", (j, d) => j.Replace("\"key\":\"rest\",\"count\":2", "\"key\":\"rest\",\"count\":3"), typeof(InvalidDataException), "Incomplete clip rest");
        Refuses("unsafe path", (j, d) => j.Replace("\"image\":\"page_01.png\"", "\"image\":\"../page_01.png\""), typeof(InvalidDataException), "Unsafe atlas path");
        Refuses("cell page", (j, d) => j.Replace("{\"page\":1,", "{\"page\":2,"), typeof(InvalidDataException), "Invalid atlas cell");
        Shader.Missing = true;
        Refuses("shader", null, typeof(InvalidOperationException), "Native unit shader missing");
        Shader.Missing = false;

        // S9: rectangle outside the decoded page, checked against the real texture size as before.
        var wide = MakeAtlas(cellX: 4);
        var outside = new Atlas(wide.Json, ManagedRgba(), log.Add); outside.Begin();
        Check(!PumpToEnd(outside) && outside.Failure?.Message == "Invalid atlas cell", "out-of-page rectangle refused after decode");
        bool wideBaseline = false;
        try { new HospitallerBaseline.Atlas(wide.Json); } catch (InvalidDataException ex) { wideBaseline = ex.Message == "Invalid atlas cell"; }
        Check(wideBaseline, "baseline refuses the same rectangle");

        // S10/S11: the worker waits for the Unity thread (two decoded files at most) and stops on Cancel.
        var big = MakeAtlas(pageCount: 6);
        var slow = new Atlas(big.Json, ManagedRgba(), log.Add); slow.Begin();
        Thread.Sleep(400);
        int bound = Field<int>(slow, "maxReady");
        Check(bound == Field<int>(slow, "workerCount") + 1 && Field<System.Collections.ICollection>(slow, "ready").Count <= bound,
            $"at most {bound} decoded files wait for the Unity thread");
        slow.Cancel();
        var stopClock = Stopwatch.StartNew();
        while (Field<int>(slow, "workersRunning") > 0 && stopClock.ElapsedMilliseconds < 5000) Thread.Sleep(5);
        Check(Field<int>(slow, "workersRunning") == 0, "every worker exits after Cancel");
        slow.Pump();
        Check(!slow.Complete && Field<Texture2D[]>(slow, "pages").All(p => p == null), "nothing is uploaded after Cancel");

        // 0.1.3.4: a first use realizes only its own page; the rest arrives in the background; all equal the baseline.
        var paged = MakeAtlas(pageCount: 6);
        var pagedBaseline = new HospitallerBaseline.Atlas(paged.Json);
        var first = new Atlas(paged.Json, ManagedRgba(), log.Add, workerThreads: 1);
        first.Begin();
        first.EnsurePage(4);
        var firstPages = Field<Texture2D[]>(first, "pages"); var firstMasks = Field<Texture2D[]>(first, "masks");
        Check(firstPages[4] != null && firstMasks[4] != null && Field<Material[,]>(first, "materials")[4, 6] != null,
            "EnsurePage(4) makes page 4 and its seven materials usable at once");
        Check(PumpToEnd(first), "the rest of the bank completes in the background after a first use");
        Equivalent(DrawAll(first.Draw, first.Clips.Values), DrawAll(pagedBaseline.Draw, pagedBaseline.Clips.Values), "synthetic first use, one thread");
        foreach (int threads in new[] { 2, 3 })
        {
            var many = new Atlas(paged.Json, ManagedRgba(), log.Add, workerThreads: threads);
            many.Begin();
            Check(PumpToEnd(many), $"{threads} background threads complete the bank");
            Equivalent(DrawAll(many.Draw, many.Clips.Values), DrawAll(pagedBaseline.Draw, pagedBaseline.Clips.Values), $"synthetic, {threads} threads");
        }
        var cold = new Atlas(paged.Json, ManagedRgba(), log.Add, workerThreads: 2);
        cold.Begin();
        var coldDraws = DrawAll(cold.Draw, cold.Clips.Values);
        Check(cold.Complete, "drawing every cell before any pump completes the bank through first uses");
        Equivalent(coldDraws, DrawAll(pagedBaseline.Draw, pagedBaseline.Clips.Values), "synthetic, every page by first use");

        // A later page that fails its hash still switches the whole atlas off after an earlier page was used.
        var late = MakeAtlas(pageCount: 6);
        byte[] lateBad = (byte[])late.Files["page_05_m.png"].Clone(); lateBad[lateBad.Length - 20] ^= 1;
        File.WriteAllBytes(Path.Combine(late.Dir, "page_05_m.png"), lateBad);
        var lateAtlas = new Atlas(late.Json, ManagedRgba(), log.Add, workerThreads: 1);
        lateAtlas.Begin();
        lateAtlas.EnsurePage(0);
        Check(!PumpToEnd(lateAtlas) && lateAtlas.Failure?.Message == "Atlas hash mismatch: page_05_m.png", "a later mismatch fails the atlas: " + lateAtlas.Failure?.Message);
        threw = false;
        try { lateAtlas.Draw(new SpriteRenderer(), "ready", 0, 0, 0); } catch (InvalidOperationException) { threw = true; }
        Check(threw, "after a later mismatch even an already usable page refuses to draw");

        foreach (string dir in Directory.GetDirectories(Path.GetTempPath(), "hosp0133-*")) Directory.Delete(dir, true);
    }

    private static void SelfCheckChecks()
    {
        int destroyed = UnityEngine.Object.DestroyedList.Count;
        Upload u = Atlas.SelfCheck();
        Check(u.Managed && u.Format == TextureFormat.RGBA32 && !u.Argb && u.Note.Contains("self-check PASS"), "self-check passes when LoadImage agrees: " + u.Note);
        Check(UnityEngine.Object.DestroyedList.Count == destroyed + 2, "self-check destroys its two probe textures");

        ImageConversion.ResultFormat = TextureFormat.ARGB32;
        Upload argb = Atlas.SelfCheck();
        Check(argb.Managed && argb.Argb && argb.Format == TextureFormat.ARGB32, "self-check adopts ARGB32 when LoadImage yields it");
        var a = MakeAtlas();
        var atlas = new Atlas(a.Json, argb, log.Add); atlas.Begin();
        Check(PumpToEnd(atlas), "ARGB32 atlas completes");
        Equivalent(DrawAll(atlas.Draw, atlas.Clips.Values), DrawAll(new HospitallerBaseline.Atlas(a.Json).Draw, atlas.Clips.Values), "synthetic ARGB32");
        ImageConversion.ResultFormat = TextureFormat.RGBA32;

        ImageConversion.Corrupt = raw => { var c = (byte[])raw.Clone(); c[17] ^= 1; return c; };
        Upload corrupt = Atlas.SelfCheck();
        Check(!corrupt.Managed && corrupt.Note.Contains("byte 17 differs"), "self-check falls back to LoadImage on any byte difference: " + corrupt.Note);
        ImageConversion.Corrupt = null;

        ImageConversion.Fail = true;
        Check(!Atlas.SelfCheck().Managed, "self-check falls back when LoadImage fails");
        ImageConversion.Fail = false;
        ImageConversion.ResultFormat = TextureFormat.RGB24;
        Check(!Atlas.SelfCheck().Managed, "self-check falls back on an unexpected format");
        ImageConversion.ResultFormat = TextureFormat.RGBA32;
        foreach (string dir in Directory.GetDirectories(Path.GetTempPath(), "hosp0133-*")) Directory.Delete(dir, true);
    }

    // ---------- the actual installed art ----------
    private static void RealArtChecks(string artDir, string pillowJson)
    {
        Texture2D.KeepData = false; // 44 x 16 MiB; keep SHA-256 only
        var reference = JsonDocument.Parse(File.ReadAllText(pillowJson)).RootElement;
        Console.WriteLine("Reference decoder: " + reference.GetProperty("decoder").GetString());
        var files = reference.GetProperty("files");
        int matched = 0, total = 0;
        var clock = Stopwatch.StartNew();
        foreach (JsonProperty f in files.EnumerateObject())
        {
            total++;
            byte[] png = File.ReadAllBytes(Path.Combine(artDir, f.Name));
            bool ok = Decode(png, false, out byte[] px, out string why) && Sha(px) == f.Value.GetProperty("rgba").GetString();
            bool okArgb = Decode(png, true, out byte[] pa, out _) && Sha(pa) == f.Value.GetProperty("argb").GetString();
            Check(ok && okArgb, $"{f.Name}: managed RGBA32 and ARGB32 bytes equal Pillow ({why})");
            if (ok && okArgb) matched++;
        }
        Console.WriteLine($"Decoder vs Pillow: {matched}/{total} page files byte-identical in both layouts ({clock.ElapsedMilliseconds} ms)");

        string json = Path.Combine(artDir, "atlas.json");
        log.Clear();
        clock.Restart();
        var atlas = new Atlas(json, ManagedRgba(), log.Add);
        double ctorMs = clock.Elapsed.TotalMilliseconds;
        atlas.Begin();
        clock.Restart();
        int pumps = 0;
        while (!atlas.Complete && atlas.Failure == null && clock.ElapsedMilliseconds < 300000) { atlas.Pump(); pumps++; Thread.Sleep(1); }
        Check(atlas.Complete, "actual atlas completes: " + atlas.Failure);
        Console.WriteLine($"Candidate: constructor {ctorMs:F1} ms; background completion {clock.ElapsedMilliseconds} ms over {pumps} pumps");
        foreach (string l in log) Console.WriteLine("  log: " + l);
        var pages = Field<Texture2D[]>(atlas, "pages"); var masks = Field<Texture2D[]>(atlas, "masks");
        var manifest = Manifest.Parse(File.ReadAllText(json));
        int texOk = 0;
        for (int p = 0; p < manifest.pages.Length; p++)
        {
            bool ok = pages[p].DataSha == files.GetProperty(manifest.pages[p].image).GetProperty("rgba").GetString() &&
                masks[p].DataSha == files.GetProperty(manifest.pages[p].mask).GetProperty("rgba").GetString();
            Check(ok, $"page {p}: uploaded textures equal Pillow");
            if (ok) texOk += 2;
        }
        Console.WriteLine($"Uploaded textures equal to Pillow: {texOk}/{manifest.pages.Length * 2}");
        Check(new[] { 11, 22, 33 }.All(n => log.Any(l => l.StartsWith($"Hospitaller art progress: {n}/44 files uploaded"))) &&
              log.Count(l => l.StartsWith("Hospitaller art ready") && l.Contains(": 44 page files;")) == 1,
            "progress lines at 11, 22 and 33 files and exactly one ready line");

        clock.Restart();
        var baseline = new HospitallerBaseline.Atlas(json);
        Console.WriteLine($"Baseline 0.1.3 Atlas (GDI+ standing in for LoadImage): constructor {clock.ElapsedMilliseconds} ms");
        var candidateDraws = DrawAll(atlas.Draw, atlas.Clips.Values);
        var baselineDraws = DrawAll(baseline.Draw, baseline.Clips.Values);
        Equivalent(candidateDraws, baselineDraws, "actual art");
        int cells = manifest.clips.Sum(c => c.cells.Length);
        Console.WriteLine($"Draw equivalence: {candidateDraws.Count} draws over {cells} cells, {manifest.clips.Length} clips, chop -1..7, frames -1..count");
        Texture2D.KeepData = true;
    }

    private static byte[] Idat(byte[] png)
    {
        var o = new MemoryStream();
        for (int pos = 8; pos + 12 <= png.Length;)
        {
            int len = (png[pos] << 24) | (png[pos + 1] << 16) | (png[pos + 2] << 8) | png[pos + 3];
            if (Encoding.ASCII.GetString(png, pos + 4, 4) == "IDAT") o.Write(png, pos + 8, len);
            pos += 12 + len;
        }
        return o.ToArray();
    }

    // ---------- offline estimate of the removed startup work ----------
    private static void Estimate(string artDir)
    {
        Texture2D.KeepData = false;
        string json = Path.Combine(artDir, "atlas.json");
        var manifest = Manifest.Parse(File.ReadAllText(json));
        var names = manifest.pages.SelectMany(p => new[] { (p.image, p.imageSha), (p.mask, p.maskSha) }).ToArray();
        long bytes = names.Sum(n => new FileInfo(Path.Combine(artDir, n.Item1)).Length);
        Console.WriteLine($"ESTIMATE (CLR {Environment.Version}, not the game's Mono; GDI+ stands in for Unity's LoadImage; GPU upload and Sprite.Create not measured)");
        Console.WriteLine($"  {names.Length} page files, {bytes} bytes");
        for (int round = 0; round < 2; round++) // round 0 warms the file cache and JIT; round 1 is reported
        {
            double oldHash = 0, oldRead = 0, oldDecode = 0, newRead = 0, newHash = 0, newDecode = 0, newCopy = 0, inflateOnly = 0;
            var inflateSink = new byte[1 << 16];
            var buffer = new byte[2048 * 2048 * 4];
            foreach (var (name, sha) in names)
            {
                string path = Path.Combine(artDir, name);
                var c = Stopwatch.StartNew();
                if (HospitallerBaseline.Atlas.Sha(path) != sha) throw new InvalidDataException(name);
                oldHash += c.Elapsed.TotalMilliseconds; c.Restart();
                byte[] again = File.ReadAllBytes(path);
                oldRead += c.Elapsed.TotalMilliseconds; c.Restart();
                ImageConversion.GdiDecode(again, out _, out _);
                oldDecode += c.Elapsed.TotalMilliseconds; c.Restart();
                byte[] once = File.ReadAllBytes(path);
                newRead += c.Elapsed.TotalMilliseconds; c.Restart();
                using (var s = SHA256.Create()) s.ComputeHash(once);
                newHash += c.Elapsed.TotalMilliseconds; c.Restart();
                PngDecoder.TryDecode(once, false, n => n == buffer.Length ? buffer : new byte[n], out byte[] px, out _, out _, out _);
                newDecode += c.Elapsed.TotalMilliseconds; c.Restart();
                using (var d = new DeflateStream(new MemoryStream(Idat(once), 2, Idat(once).Length - 2), CompressionMode.Decompress))
                    while (d.Read(inflateSink, 0, inflateSink.Length) > 0) { }
                inflateOnly += c.Elapsed.TotalMilliseconds; c.Restart();
                Buffer.BlockCopy(px, 0, new byte[px.Length], 0, px.Length);
                newCopy += c.Elapsed.TotalMilliseconds;
            }
            var ctor = Stopwatch.StartNew();
            new Atlas(json, ManagedRgba(), null);
            double ctorMs = ctor.Elapsed.TotalMilliseconds;
            if (round == 0) continue;
            Console.WriteLine($"  0.1.3 Unity-thread startup stand-in: stream SHA-256 {oldHash:F0} ms + second read {oldRead:F0} ms + decode {oldDecode:F0} ms = {oldHash + oldRead + oldDecode:F0} ms (+ manifest, 7,760 Sprite.Create and 44 uploads, not measured)");
            Console.WriteLine($"  0.1.3.3 Unity-thread startup: Atlas constructor (manifest parse + validation) {ctorMs:F0} ms");
            Console.WriteLine($"  0.1.3.3 background thread: read {newRead:F0} ms + SHA-256 {newHash:F0} ms + managed decode {newDecode:F0} ms = {newRead + newHash + newDecode:F0} ms (of which inflate alone about {inflateOnly:F0} ms)");
            Console.WriteLine($"  0.1.3.3 Unity thread after startup: raw copy stand-in {newCopy:F0} ms total, {newCopy / names.Length:F1} ms per file, one file per frame (GPU upload not measured)");
        }
        Texture2D.KeepData = true;
    }
}
