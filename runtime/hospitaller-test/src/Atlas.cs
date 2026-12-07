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

    // Startup change (0.1.3.3, throughput and first use 0.1.3.4). Before: the constructor read, SHA-256 checked and
    // LoadImage-decoded all 44 page files and created 7,760 sprites on the Unity thread inside the plugin's startup
    // (3.2 s measured on 2026-11-26). Now the constructor parses and validates only the manifest; Begin() starts
    // background threads that each claim a page file, read it once, compare its SHA-256 with the manifest and decode
    // it; Pump() uploads every decoded file that is waiting, within a small per-frame budget (0.1.3.3 uploaded one per
    // frame, which tied the whole bank to the frame rate: no ready line within 23 s of a 4 fps silent G0). Draw()
    // first makes sure the page it needs exists (EnsurePage), realizing that page's two files on the Unity thread
    // when no thread has them yet, so a first use waits for one page, not for the bank. No file is drawn before its
    // own SHA-256 matched, and any mismatch still switches the whole test off. Sprites are created on first use with
    // the same arguments. Textures, materials, pivots, rectangles and the draw mapping are unchanged.
    // 0.1.4.1 carries this loader into the 0.1.4 appearance line: the original bank and each outfit bank are one Atlas
    // each (label names the log lines), and Dispose cancels the threads and destroys every object the bank created.
    internal sealed class Atlas : IDisposable
    {
        private const int Pending = 0, WorkerClaimed = 1, UnityClaimed = 2, Realized = 3;
        private const int MaxUploadsPerFrame = 6;
        private const double FrameBudgetMs = 12;
        private const int ProgressEvery = 11;
        internal readonly Dictionary<string, Clip> Clips = new Dictionary<string, Clip>(StringComparer.Ordinal);
        private readonly Dictionary<string, Sprite[]> sprites = new Dictionary<string, Sprite[]>();
        private readonly Material[,] materials;
        private readonly List<UnityEngine.Object> roots = new List<UnityEngine.Object>();
        private readonly List<Cell>[] cellsByPage;
        private readonly string directory;
        private readonly Page[] manifestPages;
        private readonly Texture2D[] pages, masks;
        private readonly int[] state;
        private readonly Shader shader;
        private readonly Upload upload;
        private readonly Action<string> info;
        private readonly string label;
        private readonly int cellCount, fileCount, workerCount, maxReady;
        private readonly object gate = new object();
        private readonly Queue<Item> ready = new Queue<Item>();
        private readonly List<byte[]> pool = new List<byte[]>();
        private readonly Stopwatch since = new Stopwatch();
        private Thread[] workers;
        private int workersRunning;
        private bool cancelled, complete, finishLogged, disposed;
        private Exception failure;
        // Unity-thread statistics
        private int realized, managedDecodes, nativeDecodes, frames, pageWaits, unityRealized;
        private double realizeMs, maxRealizeMs, waitMs, maxWaitMs;
        private string firstFallback;
        // Worker statistics (under gate)
        private int decoded;
        private long verifiedBytes;
        private double readMs, shaMs, decodeMs, maxFileMs, workersWallMs;

        private sealed class Item
        {
            internal int Index, Width, Height;
            internal int EncodedLength;
            internal string Name, Fallback;
            internal byte[] Encoded, Pixels;
        }

        internal static string Sha(string path)
        {
            using (var sha = SHA256.Create()) using (var stream = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
        }

        private static string Hex(byte[] hash) => BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();

        internal Atlas(string path, Upload upload, Action<string> info, int workerThreads = 0, string label = null)
        {
            this.upload = upload ?? Upload.Native("no self-check");
            this.info = info;
            this.label = label ?? "Hospitaller art";
            directory = Path.GetDirectoryName(path);
            Manifest manifest = Manifest.Parse(File.ReadAllText(path));
            shader = Shader.Find("Unlit/TeamColour") ?? throw new InvalidOperationException("Native unit shader missing");
            manifestPages = manifest.pages;
            fileCount = manifestPages.Length * 2;
            materials = new Material[manifestPages.Length, 7];
            pages = new Texture2D[manifestPages.Length];
            masks = new Texture2D[manifestPages.Length];
            state = new int[fileCount];
            cellsByPage = new List<Cell>[manifestPages.Length];
            for (int p = 0; p < cellsByPage.Length; p++) cellsByPage[p] = new List<Cell>();
            foreach (Page page in manifestPages)
                if (Path.GetFileName(page.image) != page.image || Path.GetFileName(page.mask) != page.mask)
                    throw new InvalidDataException("Unsafe atlas path");
            foreach (Clip clip in manifest.clips)
            {
                if (clip.count <= 0 || clip.cells.Length != clip.count * 8 || clip.seconds <= 0 || Clips.ContainsKey(clip.key))
                    throw new InvalidDataException("Incomplete clip " + clip.key);
                foreach (Cell c in clip.cells)
                {
                    if (c.page < 0 || c.page >= pages.Length || c.w <= 0 || c.h <= 0 || c.x < 0 || c.y < 0)
                        throw new InvalidDataException("Invalid atlas cell");
                    cellsByPage[c.page].Add(c);
                }
                Clips.Add(clip.key, clip);
                sprites.Add(clip.key, new Sprite[clip.cells.Length]);
                cellCount += clip.cells.Length;
            }
            foreach (string key in Policy.Clips) if (!Clips.ContainsKey(key)) throw new InvalidDataException("Missing " + key);
            workerCount = workerThreads > 0 ? workerThreads : Math.Max(1, Math.Min(2, Environment.ProcessorCount - 1));
            maxReady = workerCount + 1;
        }

        internal bool Complete => complete;
        internal bool Started => workers != null;
        internal Upload Upload => upload;
        internal string Label => label;
        internal Exception Failure { get { lock (gate) return failure; } }

        // Starts the background verification and decoding. Unity thread, once, after the runtime is installed.
        internal void Begin()
        {
            if (workers != null || disposed) return;
            since.Start();
            workers = new Thread[workerCount];
            workersRunning = workerCount;
            for (int i = 0; i < workers.Length; i++)
            {
                workers[i] = new Thread(Work) { IsBackground = true, Name = label + " " + (i + 1) };
                try { workers[i].Priority = System.Threading.ThreadPriority.BelowNormal; } catch (Exception) { }
            }
            foreach (Thread thread in workers) thread.Start();
            info?.Invoke($"{label} deferred: {manifestPages.Length} pages, {Clips.Count} clips and {cellCount} cells validated at startup; " +
                $"{fileCount} page files are SHA-256 verified and decoded on {workerCount} background thread(s) and uploaded as they finish " +
                $"(at most {MaxUploadsPerFrame} per frame); a first use realizes only its own page. Decoder: {upload.Note}.");
        }

        internal void Cancel()
        {
            lock (gate) { cancelled = true; ready.Clear(); Monitor.PulseAll(gate); }
        }

        private int Claim()
        {
            for (int i = 0; i < fileCount; i++)
                if (Interlocked.CompareExchange(ref state[i], WorkerClaimed, Pending) == Pending) return i;
            return -1;
        }

        private void Work()
        {
            try
            {
                for (;;)
                {
                    lock (gate) if (cancelled || failure != null) return;
                    int i = Claim();
                    if (i < 0) return;
                    Item item = Load(i, upload.Managed, out double read, out double hash, out double decode);
                    lock (gate)
                    {
                        decoded++; verifiedBytes += item.EncodedLength;
                        readMs += read; shaMs += hash; decodeMs += decode;
                        maxFileMs = Math.Max(maxFileMs, read + hash + decode);
                        while (ready.Count >= maxReady && !cancelled && failure == null) Monitor.Wait(gate);
                        if (cancelled || failure != null) return;
                        ready.Enqueue(item);
                        Monitor.PulseAll(gate);
                    }
                }
            }
            catch (Exception ex) { lock (gate) { failure = failure ?? ex; Monitor.PulseAll(gate); } }
            finally
            {
                lock (gate)
                {
                    if (--workersRunning == 0) workersWallMs = since.Elapsed.TotalMilliseconds;
                    Monitor.PulseAll(gate);
                }
            }
        }

        // Read once, verify, and (managed route) decode. Any thread; no Unity call. Throws on a hash mismatch.
        private Item Load(int index, bool decodeManaged, out double read, out double hash, out double decode)
        {
            var clock = Stopwatch.StartNew();
            Page page = manifestPages[index / 2];
            string name = (index & 1) == 0 ? page.image : page.mask;
            string expected = (index & 1) == 0 ? page.imageSha : page.maskSha;
            byte[] encoded = File.ReadAllBytes(Path.Combine(directory, name));
            read = clock.Elapsed.TotalMilliseconds; clock.Restart();
            string actual;
            using (var digest = SHA256.Create()) actual = Hex(digest.ComputeHash(encoded));
            hash = clock.Elapsed.TotalMilliseconds; clock.Restart();
            if (actual != expected) throw new InvalidDataException("Atlas hash mismatch: " + name);
            var item = new Item { Index = index, Name = name, Encoded = encoded, EncodedLength = encoded.Length };
            if (decodeManaged)
            {
                if (PngDecoder.TryDecode(encoded, upload.Argb, Rent, out byte[] pixels, out int w, out int h, out string why))
                { item.Pixels = pixels; item.Width = w; item.Height = h; item.Encoded = null; }
                else item.Fallback = why;
            }
            decode = clock.Elapsed.TotalMilliseconds;
            return item;
        }

        private byte[] Rent(int length)
        {
            lock (gate)
                for (int i = 0; i < pool.Count; i++)
                    if (pool[i].Length == length) { byte[] hit = pool[i]; pool.RemoveAt(i); return hit; }
            return new byte[length];
        }

        private void Return(byte[] buffer) { lock (gate) if (!complete && pool.Count < maxReady + workerCount) pool.Add(buffer); }

        // Unity thread, once per frame: upload what is waiting, at least one file, within a small budget.
        internal void Pump()
        {
            if (complete || workers == null) return;
            var clock = Stopwatch.StartNew();
            bool counted = false;
            for (int n = 0; n < MaxUploadsPerFrame && clock.Elapsed.TotalMilliseconds < FrameBudgetMs; n++)
            {
                Item item;
                lock (gate)
                {
                    if (failure != null || cancelled) return;
                    if (ready.Count == 0)
                    {
                        if (workersRunning == 0 && realized < fileCount && Unclaimed() < 0 && !UnityPending())
                            failure = new InvalidDataException("Hospitaller art workers stopped before every page file");
                        return;
                    }
                    item = ready.Dequeue();
                    Monitor.PulseAll(gate);
                }
                if (!counted) { frames++; counted = true; }
                try { Realize(item); }
                catch (Exception ex) { Fail(ex); return; }
                if (complete) return;
            }
        }

        private int Unclaimed()
        {
            for (int i = 0; i < fileCount; i++) if (Volatile.Read(ref state[i]) == Pending) return i;
            return -1;
        }

        private bool UnityPending()
        {
            for (int i = 0; i < fileCount; i++) if (Volatile.Read(ref state[i]) == UnityClaimed) return true;
            return false;
        }

        // Unity thread: make one page (its image and mask) usable now. Throws when the art failed.
        internal void EnsurePage(int page)
        {
            if (disposed) throw new ObjectDisposedException(label);
            if (complete) return;
            if (workers == null) Begin();
            ThrowIfFailed();
            if (!ReferenceEquals(materials[page, 0], null)) return;
            var clock = Stopwatch.StartNew();
            pageWaits++;
            foreach (int index in new[] { page * 2, page * 2 + 1 })
            {
                if (Volatile.Read(ref state[index]) == Realized) continue;
                if (Interlocked.CompareExchange(ref state[index], UnityClaimed, Pending) == Pending)
                {
                    // No thread has this file yet: verify it here and let Unity's own decoder build it.
                    Item item;
                    try { item = Load(index, false, out _, out _, out _); }
                    catch (Exception ex) { Fail(ex); throw new InvalidOperationException("Hospitaller art unavailable", ex); }
                    unityRealized++;
                    try { Realize(item); }
                    catch (Exception ex) { Fail(ex); throw new InvalidOperationException("Hospitaller art unavailable", ex); }
                    continue;
                }
                // A background thread has it: upload what arrives until this file is realized.
                while (Volatile.Read(ref state[index]) != Realized)
                {
                    Item item;
                    lock (gate)
                    {
                        while (ready.Count == 0 && failure == null && !cancelled && workersRunning > 0) Monitor.Wait(gate);
                        if (failure == null && ready.Count == 0)
                            failure = new InvalidDataException("Hospitaller art workers stopped before every page file");
                        if (failure != null) throw new InvalidOperationException("Hospitaller art unavailable", failure);
                        item = ready.Dequeue();
                        Monitor.PulseAll(gate);
                    }
                    try { Realize(item); }
                    catch (Exception ex) { Fail(ex); throw new InvalidOperationException("Hospitaller art unavailable", ex); }
                }
            }
            double ms = clock.Elapsed.TotalMilliseconds;
            waitMs += ms; maxWaitMs = Math.Max(maxWaitMs, ms);
            ThrowIfFailed(); // a page whose rectangles failed has no materials
        }

        // Unity thread: finish everything still outstanding now (used by checks; Draw needs only its page).
        internal void EnsureReady()
        {
            for (int p = 0; p < manifestPages.Length && !complete; p++) EnsurePage(p);
            ThrowIfFailed();
        }

        private void ThrowIfFailed()
        {
            Exception error = Failure;
            if (error != null) throw new InvalidOperationException("Hospitaller art unavailable", error);
        }

        private void Fail(Exception ex)
        {
            lock (gate) { failure = failure ?? ex; cancelled = true; ready.Clear(); Monitor.PulseAll(gate); }
        }

        private void Realize(Item item)
        {
            var clock = Stopwatch.StartNew();
            Texture2D tex;
            // Each texture is owned (Keep) before it is filled, so a failed fill is still destroyed by Dispose (0.1.4).
            if (item.Pixels != null)
            {
                tex = new Texture2D(item.Width, item.Height, upload.Format, false);
                Keep(tex);
                tex.LoadRawTextureData(item.Pixels);
                tex.Apply(false, true); // same as LoadImage(..., markNonReadable: true): no mipmaps, no CPU copy kept
                Return(item.Pixels);
                item.Pixels = null;
                managedDecodes++;
            }
            else
            {
                tex = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                Keep(tex);
                if (!ImageConversion.LoadImage(tex, item.Encoded, true)) throw new InvalidDataException(item.Name);
                item.Encoded = null;
                nativeDecodes++;
                if (firstFallback == null && item.Fallback != null) firstFallback = item.Name + ": " + item.Fallback;
            }
            tex.filterMode = FilterMode.Point; tex.wrapMode = TextureWrapMode.Clamp;
            int p = item.Index / 2;
            if ((item.Index & 1) == 0) pages[p] = tex; else masks[p] = tex;
            Volatile.Write(ref state[item.Index], Realized);
            realized++;
            if (!ReferenceEquals(pages[p], null) && !ReferenceEquals(masks[p], null))
            {
                foreach (Cell c in cellsByPage[p])
                    if (c.x + c.w > pages[p].width || c.y + c.h > pages[p].height)
                        throw new InvalidDataException("Invalid atlas cell");
                for (int cut = 0; cut < 7; cut++)
                {
                    var mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
                    mat.SetTexture("_TeamMask", masks[p]);
                    mat.SetFloat("_SpriteCutoff", cut == 0 ? 0 : (cut + 4) / 20f);
                    materials[p, cut] = mat; Keep(mat);
                }
            }
            double ms = clock.Elapsed.TotalMilliseconds;
            realizeMs += ms; maxRealizeMs = Math.Max(maxRealizeMs, ms);
            if (realized == fileCount) Finish();
            else if (realized % ProgressEvery == 0) Progress();
        }

        private string WorkerSummary(out double wall)
        {
            lock (gate)
            {
                wall = workersRunning == 0 ? workersWallMs : -1;
                return $"background {decoded}/{fileCount} verified and decoded by {workerCount} thread(s): read {readMs:F0} ms, " +
                    $"SHA-256 {shaMs:F0} ms, decode {decodeMs:F0} ms summed, slowest file {maxFileMs:F0} ms, {verifiedBytes} bytes";
            }
        }

        private void Progress()
        {
            string background = WorkerSummary(out _);
            info?.Invoke($"{label} progress: {realized}/{fileCount} files uploaded {since.Elapsed.TotalMilliseconds:F0} ms after startup " +
                $"over {frames} frames ({managedDecodes} decoded off the Unity thread, {nativeDecodes} by Unity LoadImage, {unityRealized} realized " +
                $"for a first use); {background}; Unity-thread uploads {realizeMs:F0} ms (max {maxRealizeMs:F1} ms).");
        }

        private void Finish()
        {
            complete = true;
            lock (gate) pool.Clear();
            if (finishLogged) return;
            finishLogged = true;
            string background = WorkerSummary(out double wall);
            info?.Invoke($"{label} ready {since.Elapsed.TotalMilliseconds:F0} ms after startup: {realized} page files; " +
                $"{managedDecodes} decoded off the Unity thread, {nativeDecodes} by Unity LoadImage" +
                (firstFallback != null ? " (first fallback: " + firstFallback + ")" : "") +
                $", {unityRealized} realized for a first use; {background}" + (wall >= 0 ? $", threads done at {wall:F0} ms" : "") +
                $"; Unity-thread uploads {realizeMs:F0} ms over {frames} frames (max {maxRealizeMs:F1} ms); " +
                $"first-use page waits {pageWaits} ({waitMs:F0} ms, max {maxWaitMs:F0} ms).");
        }

        private void Keep(UnityEngine.Object asset)
        {
            asset.hideFlags = HideFlags.HideAndDontSave;
            roots.Add(asset);
        }

        internal void Draw(SpriteRenderer renderer, string key, int frame, int facing, int chop)
        {
            Clip clip = Clips[key]; frame = Math.Max(0, Math.Min(clip.count - 1, frame));
            int index = frame * 8 + (facing & 7);
            Cell c = clip.cells[index];
            EnsurePage(c.page);
            Sprite[] bank = sprites[key];
            Sprite sprite = bank[index];
            if (ReferenceEquals(sprite, null))
            {
                sprite = bank[index] = Sprite.Create(pages[c.page], new Rect(c.x, c.y, c.w, c.h),
                    new Vector2(c.pivotX / c.w, c.pivotY / c.h), 64, 0, SpriteMeshType.FullRect);
                Keep(sprite);
            }
            renderer.sprite = sprite;
            renderer.sharedMaterial = materials[c.page, Math.Max(0, Math.Min(6, chop))];
        }

        // Unity thread. Stops the threads (they never touch Unity objects) and destroys every texture, material and
        // sprite this bank created, newest first. Safe to call more than once; the bank refuses draws afterwards.
        public void Dispose()
        {
            disposed = true;
            Cancel();
            for (int i = roots.Count - 1; i >= 0; i--)
                if (!ReferenceEquals(roots[i], null)) UnityEngine.Object.Destroy(roots[i]);
            roots.Clear();
            lock (gate) pool.Clear();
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
