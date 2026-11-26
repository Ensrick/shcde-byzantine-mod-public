using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using UnityEngine;

namespace HospitallerTest
{
    // How verified page files become textures; chosen once at startup by Atlas.SelfCheck on the live Unity.
    internal sealed class Upload
    {
        internal bool Managed;
        internal TextureFormat Format = TextureFormat.RGBA32;
        internal bool Argb;
        internal string Note;
        internal static Upload Native(string why) => new Upload { Managed = false, Note = "Unity LoadImage (" + why + ")" };
    }

    // 0.1.3.3 startup change. Before: the constructor read, SHA-256 checked and LoadImage-decoded all 44 page
    // files and created 7,760 sprites on the Unity thread inside the plugin's startup (3.2 s measured on
    // 2026-11-26). Now the constructor parses and validates only the manifest; Begin() starts one background
    // thread that reads each file once, compares its SHA-256 with the manifest and decodes it; Pump() uploads
    // one verified file per frame on the Unity thread; Draw() first completes anything still outstanding
    // (EnsureReady) so no Hospitaller is ever drawn from unverified or partial art. Sprites are created on first
    // use with the same arguments. Textures, materials, pivots, rectangles and the draw mapping are unchanged.
    internal sealed class Atlas
    {
        private const int MaxReady = 2; // decoded files waiting for the Unity thread (16 MiB each for 2048x2048)
        internal readonly Dictionary<string, Clip> Clips = new Dictionary<string, Clip>(StringComparer.Ordinal);
        private readonly Dictionary<string, Sprite[]> sprites = new Dictionary<string, Sprite[]>();
        private readonly Material[,] materials;
        private readonly List<UnityEngine.Object> roots = new List<UnityEngine.Object>();
        private readonly string directory;
        private readonly Page[] manifestPages;
        private readonly Texture2D[] pages, masks;
        private readonly Shader shader;
        private readonly Upload upload;
        private readonly Action<string> info;
        private readonly int cellCount;
        private readonly object gate = new object();
        private readonly Queue<Item> ready = new Queue<Item>();
        private readonly List<byte[]> pool = new List<byte[]>();
        private readonly Stopwatch since = new Stopwatch();
        private Thread worker;
        private bool workerDone, cancelled, complete;
        private Exception failure;
        private int realized, managedDecodes, nativeDecodes, frames, waits;
        private long verifiedBytes;
        private double workerMs, realizeMs, maxRealizeMs, waitMs;
        private string firstFallback;

        private sealed class Item
        {
            internal int Index, Width, Height;
            internal string Name, Fallback;
            internal byte[] Encoded, Pixels;
        }

        internal static string Sha(string path)
        {
            using (var sha = SHA256.Create()) using (var stream = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
        }

        internal Atlas(string path, Upload upload, Action<string> info)
        {
            this.upload = upload ?? Upload.Native("no self-check");
            this.info = info;
            directory = Path.GetDirectoryName(path);
            Manifest manifest = Manifest.Parse(File.ReadAllText(path));
            shader = Shader.Find("Unlit/TeamColour") ?? throw new InvalidOperationException("Native unit shader missing");
            manifestPages = manifest.pages;
            materials = new Material[manifestPages.Length, 7];
            pages = new Texture2D[manifestPages.Length];
            masks = new Texture2D[manifestPages.Length];
            foreach (Page page in manifestPages)
                if (Path.GetFileName(page.image) != page.image || Path.GetFileName(page.mask) != page.mask)
                    throw new InvalidDataException("Unsafe atlas path");
            foreach (Clip clip in manifest.clips)
            {
                if (clip.count <= 0 || clip.cells.Length != clip.count * 8 || clip.seconds <= 0 || Clips.ContainsKey(clip.key))
                    throw new InvalidDataException("Incomplete clip " + clip.key);
                foreach (Cell c in clip.cells)
                    if (c.page < 0 || c.page >= pages.Length || c.w <= 0 || c.h <= 0 || c.x < 0 || c.y < 0)
                        throw new InvalidDataException("Invalid atlas cell");
                Clips.Add(clip.key, clip);
                sprites.Add(clip.key, new Sprite[clip.cells.Length]);
                cellCount += clip.cells.Length;
            }
            foreach (string key in Policy.Clips) if (!Clips.ContainsKey(key)) throw new InvalidDataException("Missing " + key);
        }

        internal bool Complete => complete;
        internal Exception Failure { get { lock (gate) return failure; } }

        // Starts the background verification and decoding. Unity thread, once, after the runtime is installed.
        internal void Begin()
        {
            if (worker != null) return;
            since.Start();
            worker = new Thread(Work) { IsBackground = true, Name = "Hospitaller art verify and decode" };
            try { worker.Priority = System.Threading.ThreadPriority.BelowNormal; } catch (Exception) { }
            worker.Start();
            info?.Invoke($"Hospitaller art deferred: {manifestPages.Length} pages, {Clips.Count} clips and {cellCount} cells validated at startup; " +
                $"{manifestPages.Length * 2} page files are SHA-256 verified and decoded on a background thread, then uploaded one per frame. Decoder: {upload.Note}.");
        }

        internal void Cancel()
        {
            lock (gate) { cancelled = true; ready.Clear(); Monitor.PulseAll(gate); }
        }

        private void Work()
        {
            var clock = Stopwatch.StartNew();
            long bytes = 0;
            try
            {
                for (int i = 0; i < manifestPages.Length * 2; i++)
                {
                    lock (gate) if (cancelled) return;
                    Page page = manifestPages[i / 2];
                    string name = (i & 1) == 0 ? page.image : page.mask;
                    string expected = (i & 1) == 0 ? page.imageSha : page.maskSha;
                    byte[] encoded = File.ReadAllBytes(Path.Combine(directory, name));
                    string actual;
                    using (var digest = SHA256.Create())
                        actual = BitConverter.ToString(digest.ComputeHash(encoded)).Replace("-", "").ToLowerInvariant();
                    if (actual != expected) throw new InvalidDataException("Atlas hash mismatch: " + name);
                    bytes += encoded.Length;
                    var item = new Item { Index = i, Name = name, Encoded = encoded };
                    if (upload.Managed)
                    {
                        if (PngDecoder.TryDecode(encoded, upload.Argb, Rent, out byte[] pixels, out int w, out int h, out string why))
                        { item.Pixels = pixels; item.Width = w; item.Height = h; item.Encoded = null; }
                        else item.Fallback = why;
                    }
                    lock (gate)
                    {
                        while (ready.Count >= MaxReady && !cancelled) Monitor.Wait(gate);
                        if (cancelled) return;
                        ready.Enqueue(item);
                        Monitor.PulseAll(gate);
                    }
                }
            }
            catch (Exception ex) { lock (gate) failure = failure ?? ex; }
            finally
            {
                lock (gate) { workerDone = true; workerMs = clock.Elapsed.TotalMilliseconds; verifiedBytes = bytes; Monitor.PulseAll(gate); }
            }
        }

        private byte[] Rent(int length)
        {
            lock (gate)
                for (int i = 0; i < pool.Count; i++)
                    if (pool[i].Length == length) { byte[] hit = pool[i]; pool.RemoveAt(i); return hit; }
            return new byte[length];
        }

        private void Return(byte[] buffer) { lock (gate) if (!complete && pool.Count < MaxReady + 1) pool.Add(buffer); }

        // Unity thread, once per frame: upload at most one verified page file.
        internal void Pump()
        {
            if (complete || worker == null) return;
            Item item;
            lock (gate)
            {
                if (failure != null || cancelled) return;
                if (ready.Count == 0)
                {
                    if (workerDone) failure = new InvalidDataException("Hospitaller art worker stopped before every page file");
                    return;
                }
                item = ready.Dequeue();
                Monitor.PulseAll(gate);
            }
            frames++;
            try { Realize(item); }
            catch (Exception ex) { Fail(ex); }
        }

        // Unity thread: finish everything still outstanding now. Throws when the art failed verification or decoding.
        internal void EnsureReady()
        {
            if (complete) return;
            if (worker == null) Begin();
            var clock = Stopwatch.StartNew();
            waits++;
            while (!complete)
            {
                Item item;
                lock (gate)
                {
                    while (ready.Count == 0 && !workerDone && failure == null && !cancelled) Monitor.Wait(gate);
                    if (failure == null && ready.Count == 0)
                        failure = new InvalidDataException("Hospitaller art worker stopped before every page file");
                    if (failure != null) throw new InvalidOperationException("Hospitaller art unavailable", failure);
                    item = ready.Dequeue();
                    Monitor.PulseAll(gate);
                }
                try { Realize(item); }
                catch (Exception ex) { Fail(ex); throw new InvalidOperationException("Hospitaller art unavailable", ex); }
            }
            waitMs += clock.Elapsed.TotalMilliseconds;
        }

        private void Fail(Exception ex)
        {
            lock (gate) { failure = failure ?? ex; cancelled = true; ready.Clear(); Monitor.PulseAll(gate); }
        }

        private void Realize(Item item)
        {
            var clock = Stopwatch.StartNew();
            Texture2D tex;
            if (item.Pixels != null)
            {
                tex = new Texture2D(item.Width, item.Height, upload.Format, false);
                tex.LoadRawTextureData(item.Pixels);
                tex.Apply(false, true); // same as LoadImage(..., markNonReadable: true): no mipmaps, no CPU copy kept
                Return(item.Pixels);
                item.Pixels = null;
                managedDecodes++;
            }
            else
            {
                tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                if (!ImageConversion.LoadImage(tex, item.Encoded, true)) throw new InvalidDataException(item.Name);
                item.Encoded = null;
                nativeDecodes++;
                if (firstFallback == null && item.Fallback != null) firstFallback = item.Name + ": " + item.Fallback;
            }
            tex.filterMode = FilterMode.Point; tex.wrapMode = TextureWrapMode.Clamp;
            Keep(tex);
            int p = item.Index / 2;
            if ((item.Index & 1) == 0) pages[p] = tex; else masks[p] = tex;
            if (!ReferenceEquals(pages[p], null) && !ReferenceEquals(masks[p], null))
                for (int cut = 0; cut < 7; cut++)
                {
                    var mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
                    mat.SetTexture("_TeamMask", masks[p]);
                    mat.SetFloat("_SpriteCutoff", cut == 0 ? 0 : (cut + 4) / 20f);
                    materials[p, cut] = mat; Keep(mat);
                }
            realized++;
            double ms = clock.Elapsed.TotalMilliseconds;
            realizeMs += ms; maxRealizeMs = Math.Max(maxRealizeMs, ms);
            if (realized == manifestPages.Length * 2) Finish();
        }

        private void Finish()
        {
            foreach (Clip clip in Clips.Values)
                foreach (Cell c in clip.cells)
                    if (c.x + c.w > pages[c.page].width || c.y + c.h > pages[c.page].height)
                        throw new InvalidDataException("Invalid atlas cell");
            complete = true;
            double worked; long bytes;
            lock (gate) { pool.Clear(); worked = workerMs; bytes = verifiedBytes; }
            info?.Invoke($"Hospitaller art ready {since.Elapsed.TotalMilliseconds:F0} ms after startup: {realized} page files ({bytes} bytes) " +
                $"SHA-256 verified on the background thread in {worked:F0} ms; {managedDecodes} decoded off the Unity thread, {nativeDecodes} by Unity LoadImage" +
                (firstFallback != null ? " (first: " + firstFallback + ")" : "") +
                $"; Unity-thread uploads {realizeMs:F0} ms over {frames} frames (max {maxRealizeMs:F1} ms); first-use waits {waits} ({waitMs:F0} ms).");
        }

        private void Keep(UnityEngine.Object asset)
        {
            asset.hideFlags = HideFlags.HideAndDontSave;
            roots.Add(asset);
        }

        internal void Draw(SpriteRenderer renderer, string key, int frame, int facing, int chop)
        {
            EnsureReady();
            Clip clip = Clips[key]; frame = Math.Max(0, Math.Min(clip.count - 1, frame));
            int index = frame * 8 + (facing & 7);
            Sprite[] bank = sprites[key];
            Sprite sprite = bank[index];
            if (ReferenceEquals(sprite, null))
            {
                Cell c = clip.cells[index];
                sprite = bank[index] = Sprite.Create(pages[c.page], new Rect(c.x, c.y, c.w, c.h),
                    new Vector2(c.pivotX / c.w, c.pivotY / c.h), 64, 0, SpriteMeshType.FullRect);
                Keep(sprite);
            }
            renderer.sprite = sprite;
            renderer.sharedMaterial = materials[clip.cells[index].page, Math.Max(0, Math.Min(6, chop))];
        }

        // 8x6 RGBA8 PNG, one scanline per filter type 0-4 (plus a second Paeth row), fixed-Huffman deflate,
        // a transparent pixel that keeps its colour. Built and PIL-verified by tests/StartupArt/make_fixture.py.
        internal static readonly byte[] Fixture = {
            137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 8, 0, 0, 0, 6, 8, 6, 0, 0, 0, 254, 5, 223,
            251, 0, 0, 0, 182, 73, 68, 65, 84, 120, 218, 99, 56, 33, 152, 204, 160, 99, 238, 228, 27, 145, 156, 87, 249, 99, 219, 141,
            254, 13, 187, 143, 93, 188, 243, 252, 211, 95, 85, 219, 60, 91, 19, 123, 175, 80, 198, 251, 235, 2, 55, 20, 173, 19, 59, 164,
            3, 4, 247, 29, 86, 188, 173, 148, 216, 144, 13, 98, 159, 103, 57, 178, 169, 51, 100, 202, 50, 166, 196, 37, 223, 37, 84, 161,
            32, 118, 161, 210, 122, 24, 91, 222, 86, 231, 49, 136, 102, 174, 48, 74, 178, 21, 177, 208, 80, 208, 4, 2, 233, 245, 102, 13,
            166, 76, 71, 180, 64, 108, 141, 53, 151, 124, 152, 94, 231, 176, 177, 124, 191, 203, 241, 214, 80, 85, 213, 1, 164, 90, 114, 225,
            249, 124, 251, 36, 213, 151, 32, 118, 193, 244, 55, 181, 147, 237, 223, 44, 101, 81, 238, 216, 55, 91, 85, 53, 183, 2, 40, 166,
            179, 240, 197, 162, 175, 135, 11, 32, 86, 236, 118, 8, 232, 86, 149, 56, 200, 15, 0, 146, 13, 72, 194, 37, 98, 223, 1, 0,
            0, 0, 0, 73, 69, 78, 68, 174, 66, 96, 130 };

        // Unity thread, at startup: decode the fixture with Unity's LoadImage and with PngDecoder and use the
        // managed path only when the raw texture bytes, format, graphics format and mip count all agree.
        internal static Upload SelfCheck()
        {
            Texture2D native = null, probe = null;
            try
            {
                native = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                if (!ImageConversion.LoadImage(native, Fixture, false)) return Upload.Native("fixture LoadImage failed");
                TextureFormat format = native.format;
                bool argb = format == TextureFormat.ARGB32;
                if (format != TextureFormat.RGBA32 && !argb) return Upload.Native("LoadImage format " + format);
                if (!PngDecoder.TryDecode(Fixture, argb, n => new byte[n], out byte[] mine, out int w, out int h, out string why))
                    return Upload.Native("fixture " + why);
                if (w != native.width || h != native.height) return Upload.Native("fixture size");
                byte[] theirs = native.GetRawTextureData();
                if (theirs == null || theirs.Length != mine.Length) return Upload.Native("fixture raw length");
                for (int i = 0; i < mine.Length; i++)
                    if (theirs[i] != mine[i]) return Upload.Native("fixture byte " + i + " differs");
                probe = new Texture2D(w, h, format, false);
                if (probe.graphicsFormat != native.graphicsFormat || probe.mipmapCount != native.mipmapCount)
                    return Upload.Native("texture layout " + probe.graphicsFormat + "/" + native.graphicsFormat);
                return new Upload { Managed = true, Format = format, Argb = argb,
                    Note = $"off-thread PNG decode, self-check PASS ({w}x{h}, {mine.Length} bytes equal Unity LoadImage, {format}, {native.graphicsFormat}, mips {native.mipmapCount})" };
            }
            catch (Exception ex) { return Upload.Native("self-check " + ex.GetType().Name + ": " + ex.Message); }
            finally
            {
                if (!ReferenceEquals(native, null)) UnityEngine.Object.Destroy(native);
                if (!ReferenceEquals(probe, null)) UnityEngine.Object.Destroy(probe);
            }
        }
    }
}
