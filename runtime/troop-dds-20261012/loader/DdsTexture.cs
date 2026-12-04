using System;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using ByzantineStartupHash;
using System.Runtime.InteropServices;
using System.Runtime.CompilerServices;
using UnityEngine;

namespace ByzantineTroopDds
{
    internal sealed class DdsStatistics
    {
        public long FileReads, FileBytes, HashAttempts, UploadAttempts, TexturesCreated, UploadedCompressedBytes, Failures;
    }

    internal static partial class DdsTexture
    {
        private static long fileReads, fileBytes, hashAttempts, uploadAttempts, texturesCreated, uploadBytes, failures;

        // Caller owns the transient bytes. Nothing stores the DDS buffer after the
        // upload/capture transaction; CaptureBytes uses the migrated DDS hash identity.
        public static byte[] ReadVerified(string path, string expectedHash, int width, int height)
        {
            // PERF-02 (Units 0.1.77.1 / Preview 0.1.18.2): bytes a background thread already read and checked with this
            // same method body, for this exact path, manifest hash and size, are taken instead of reading on the Unity
            // thread. A miss, a queued-but-unstarted entry or a background failure reads here exactly as before.
            // Units 0.1.77.8 / Preview 0.1.18.8: a take that must wait for a read already under way is a prefetch-wait row
            // (its elapsed time is the Unity thread's wait), so a wait for a slow background read is never invisible.
            bool took;
            byte[] ready;
            if (DdsPrefetch.InFlight(path, expectedHash, width, height))
                using (ArtOperation wait = ArtEvidence.Begin("prefetch-wait", path))
                {
                    took = DdsPrefetch.TryTake(path, expectedHash, width, height, out ready, out double _);
                    wait.Complete(took ? DdsBufferPool.LogicalLength(ready) : 0);
                }
            else took = DdsPrefetch.TryTake(path, expectedHash, width, height, out ready, out double _);
            if (took)
            {
                using (ArtOperation taken = ArtEvidence.Begin("prefetch-take", path))
                    taken.Complete(DdsBufferPool.LogicalLength(ready));
                return ready;
            }
            return ReadCore(path, expectedHash, width, height, true);
        }

        // The one read-and-verify body. evidence=false only on DdsPrefetch's own background threads, which emit no
        // ArtEvidence rows (those belong to the Unity-thread owner); every check, counter and the hash are identical.
        /// <summary>
        /// Units 0.1.77.9 / Preview 0.1.18.10: milliseconds slept before each page-file open, set only by the S1 read-delay
        /// hook (FramePhases.ConfigureReadDelay); 0 otherwise.
        /// </summary>
        internal static int ReadDelayMs { get; set; }
        internal static long DelayedReads;

        internal static void ApplyReadDelay()
        {
            int delay = ReadDelayMs;
            if (delay <= 0) return;
            Interlocked.Increment(ref DelayedReads);
            Thread.Sleep(delay);
        }

        internal static byte[] ReadCore(string path, string expectedHash, int width, int height, bool evidence)
        {
            byte[] data = null;
            int length = 0;
            ArtOperation read = evidence ? ArtEvidence.Begin("read", path) : null;
            try
            {
                if (!ValidHash(expectedHash)) throw new InvalidDataException("Invalid troop DDS manifest hash.");
                Interlocked.Increment(ref fileReads);
                ApplyReadDelay();
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                {
                    byte[] prefix = DdsHeader.ReadPrefix(stream);
                    DdsInfo info = DdsHeader.Validate(prefix, stream.Length, Path.GetFileName(path));
                    Dimensions(info, width, height);
                    if (stream.Length > int.MaxValue) throw new InvalidDataException("Troop DDS is too large.");
                    length = (int)stream.Length;
                    // PERF-02d/e: a reused page buffer, possibly longer than this file; only [0, length) is this file.
                    data = DdsBufferPool.Rent(length);
                    Array.Copy(prefix, data, prefix.Length);
                    DdsHeader.ReadExact(stream, data, prefix.Length, length - prefix.Length);
                    Interlocked.Add(ref fileBytes, length);
                }
                read?.Complete(length);
            }
            catch (Exception error) { read?.Fail(error); DdsBufferPool.Return(data); throw; }
            finally { read?.Dispose(); }
            ArtOperation hash = evidence ? ArtEvidence.Begin("hash", path) : null;
            try
            {
                Interlocked.Increment(ref hashAttempts);
                using (SHA256 sha = FastHash.Create())
                    if (!string.Equals(BitConverter.ToString(sha.ComputeHash(data, 0, length)).Replace("-", ""),
                        expectedHash, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Troop DDS does not match its manifest hash: " + Path.GetFileName(path));
                hash?.Complete(length);
                return data;
            }
            catch (Exception error) { hash?.Fail(error); DdsBufferPool.Return(data); throw; }
            finally { hash?.Dispose(); }
        }

        /// <summary>PERF-02b: 0 not in the store, 1 queued or being read, 2 verified bytes waiting, 3 read failed (the
        /// taker falls back to its own verified read). Does not take or reorder anything.</summary>
        internal static int PrefetchState(string path, string expectedHash, int width, int height) =>
            DdsPrefetch.State(path, expectedHash, width, height);

        /// <summary>PERF-02: ask a background thread to read and verify this page file ahead of its first use.
        /// Any thread; never blocks on Unity work. urgent puts it first (the Unity thread is about to need it).</summary>
        internal static void Prefetch(string path, string expectedHash, int width, int height, bool urgent = false) =>
            DdsPrefetch.Request(path, expectedHash, width, height, urgent);

        internal static DdsPrefetch.Statistics GetPrefetchStatistics() => DdsPrefetch.Snapshot();

        public static Texture2D Load(string path, string expectedHash, int width, int height, string name)
        {
            byte[] verifiedBytes;
            return LoadWithVerifiedBytes(path, expectedHash, width, height, name, out verifiedBytes);
        }

        // Same transaction for callers that also capture the verified upload identity.
        // The caller owns this call-local buffer; the factory does not retain it.
        internal static Texture2D LoadWithVerifiedBytes(string path, string expectedHash, int width, int height, string name, out byte[] verifiedBytes)
        {
            verifiedBytes = null;
            ArtEvidence.ObserveOriginalArtContext();
            using (ArtOperation operation = ArtEvidence.Begin("texture-load", path))
            {
                try
                {
                    verifiedBytes = ReadVerified(path, expectedHash, width, height);
                    Texture2D texture = UploadCore(verifiedBytes, width, height, name, DdsBufferPool.LogicalLength(verifiedBytes)); // the caller keeps these bytes
                    operation.Complete(); return texture;
                }
                catch (Exception error) { operation.Fail(error); throw; }
            }
        }

        // Cache owners sum their actual colour and mask payloads. This is the single
        // mip's compressed GPU data size, not driver allocation or process memory.
        public static long PayloadBytes(Texture2D texture)
        {
            if (texture == null) throw new ArgumentNullException(nameof(texture));
            if (texture.mipmapCount != 1)
                throw new InvalidDataException("Troop texture payload accounting requires one mip.");
            return DdsHeader.PayloadBytes(texture.format, texture.width, texture.height);
        }

        // This factory performs no alpha multiplication, row flip, decompression, mip
        // generation or sharing. The validated single-mip payload is borrowed only for
        // the public Unity Raw call; no pointer or DDS buffer is retained.
        // Unity calls remain on the original loader's captured metadata owner thread.
        // PERF-02d: the verified-page callback (ByzantineTeamHeraldry's VerifiedDdsPage drops its reference before calling
        // it). Unity has copied the payload when UploadCore returns, so a page buffer this loader issued goes back to the pool.
        public static Texture2D Upload(byte[] data, int width, int height, string name)
        {
            try { return UploadCore(data, width, height, name, DdsBufferPool.LogicalLength(data)); }
            finally { DdsBufferPool.Return(data); }
        }

        // length: the file's own byte count inside data (a reused page buffer can be longer).
        private static Texture2D UploadCore(byte[] data, int width, int height, string name, long length)
        {
            ArtEvidence.ObserveOriginalArtContext();
            Texture2D texture = null;
            using (ArtOperation operation = ArtEvidence.Begin("upload", name))
            {
            try
            {
                if (string.IsNullOrEmpty(name)) throw new InvalidDataException("Troop DDS texture name is missing.");
                DdsInfo info = DdsHeader.Validate(data, data == null ? 0 : length, name);
                Dimensions(info, width, height);
                if (width > SystemInfo.maxTextureSize || height > SystemInfo.maxTextureSize)
                    throw new InvalidDataException("Troop DDS exceeds this graphics card's maximum texture size.");
                if (!SystemInfo.SupportsTextureFormat(info.Format))
                    throw new NotSupportedException("Graphics device cannot upload troop DDS format " + info.Format + ".");
                Interlocked.Increment(ref uploadAttempts);
                using (ArtOperation call = ArtEvidence.Begin("upload_call", name))
                {
                    try
                    {
                        texture = new Texture2D(width, height, info.Format, false, false);
                        GCHandle handle = GCHandle.Alloc(data, GCHandleType.Pinned);
                        try
                        {
                            texture.LoadRawTextureData(IntPtr.Add(handle.AddrOfPinnedObject(), info.HeaderBytes),
                                checked((int)info.PayloadBytes));
                        }
                        finally { handle.Free(); }
                        texture.Apply(false, true);
                        call.Stop(); call.Complete(payloadBytes: info.PayloadBytes);
                    }
                    catch (Exception error) { call.Fail(error); throw; }
                }
                if (texture == null) throw new InvalidDataException("Unity could not upload troop DDS " + name + ".");
                Interlocked.Increment(ref texturesCreated);
                if (texture.width != width || texture.height != height || texture.format != info.Format ||
                    texture.mipmapCount != 1 || texture.isReadable)
                    throw new InvalidDataException("Uploaded troop DDS texture contract changed: " + name);
                texture.name = name;
                texture.filterMode = FilterMode.Point;
                texture.wrapMode = TextureWrapMode.Clamp;
                texture.hideFlags = HideFlags.HideAndDontSave;
                UnityEngine.Object.DontDestroyOnLoad(texture);
                Interlocked.Add(ref uploadBytes, info.PayloadBytes);
                operation.Complete(payloadBytes: info.PayloadBytes);
                return texture;
            }
            catch (Exception error)
            {
                if (!ReferenceEquals(texture, null)) UnityEngine.Object.Destroy(texture);
                Interlocked.Increment(ref failures);
                operation.Fail(error);
                throw;
            }
            }
        }

        private static void Dimensions(DdsInfo info, int width, int height)
        {
            if (info.Width != width || info.Height != height)
                throw new InvalidDataException("Troop DDS dimensions do not match page metadata.");
        }
        private static bool ValidHash(string hash)
        {
            if (hash == null || hash.Length != 64) return false;
            foreach (char value in hash)
                if (!((value >= '0' && value <= '9') || (value >= 'a' && value <= 'f') || (value >= 'A' && value <= 'F')))
                    return false;
            return true;
        }
        public static DdsStatistics GetStatistics()
        {
            return new DdsStatistics {
                FileReads = Interlocked.Read(ref fileReads), FileBytes = Interlocked.Read(ref fileBytes),
                HashAttempts = Interlocked.Read(ref hashAttempts), UploadAttempts = Interlocked.Read(ref uploadAttempts),
                TexturesCreated = Interlocked.Read(ref texturesCreated), UploadedCompressedBytes = Interlocked.Read(ref uploadBytes),
                Failures = Interlocked.Read(ref failures)
            };
        }
    }

    /// <summary>
    /// PERF-02 bounded background verification store. At most MaxEntries files (16 MiB each for the 2048x2048
    /// uncompressed pages) are queued, being read or waiting; two below-normal threads run DdsTexture.ReadCore on
    /// them; an untaken result expires after ExpirySeconds. Only DdsTexture.ReadVerified takes results, for the
    /// identical (path, manifest hash, width, height), so the bytes handed to the verified upload are the bytes this
    /// same code hashed. Nothing here touches Unity.
    /// </summary>
    /// <summary>
    /// PERF-02d: S1 run-20261127-153351 showed every remaining over-limit frame next to a full GC (gen0/1/2 together, heap
    /// 0.6 to 1.0 GB, about 85 ms), and GCs every 0.5 to 1.3 s while units were placed against every 2.3 to 5 s otherwise,
    /// with 2 to 7 freshly allocated 16 MiB page buffers between them. Page files of 1 MiB or more are now read into
    /// buffers this pool reuses. PERF-02e (Units 0.1.77.6 / Preview 0.1.18.7): S1 run-20261127-163333 read 20 different
    /// page sizes, so exact-length reuse served only 6-13% (replay); a file now takes the smallest free buffer at least
    /// its length (82-92% on the same replay), and the buffer remembers the file's own length (LogicalLength): the hash,
    /// the header check and the upload use [0, length) only, so trailing bytes of an earlier page are never read. A buffer returns only when its last reader is done: after Unity copied it (Upload), when
    /// its read or hash failed, or when an untaken prefetch expired. Arrays the pool did not issue are ignored; at most
    /// MaxPooled buffers are kept (they hold no references, so the collector does not scan them).
    /// </summary>
    internal static class DdsBufferPool
    {
        internal const int MinimumBytes = 1 << 20, MaxPooled = 6;
        private sealed class Issued { internal int Length; }
        private static readonly object gate = new object();
        private static readonly System.Collections.Generic.List<byte[]> free = new System.Collections.Generic.List<byte[]>();
        private static readonly ConditionalWeakTable<byte[], Issued> issued = new ConditionalWeakTable<byte[], Issued>();
        private static long rented, reused, returned, dropped;
        internal static long Rented => Interlocked.Read(ref rented);
        internal static long Reused => Interlocked.Read(ref reused);
        internal static long Returned => Interlocked.Read(ref returned);
        internal static long Dropped => Interlocked.Read(ref dropped);
        internal static int Free { get { lock (gate) return free.Count; } }

        internal static byte[] Rent(int length)
        {
            if (length < MinimumBytes) return new byte[length];
            lock (gate)
            {
                int best = -1;
                for (int i = 0; i < free.Count; i++)
                    if (free[i].Length >= length && (best < 0 || free[i].Length < free[best].Length)) best = i;
                if (best >= 0)
                {
                    byte[] again = free[best]; free.RemoveAt(best); issued.Add(again, new Issued { Length = length }); reused++;
                    return again;
                }
            }
            byte[] fresh = new byte[length];
            lock (gate) { issued.Add(fresh, new Issued { Length = length }); rented++; }
            return fresh;
        }

        /// <summary>The file length a pooled buffer holds (its own length for any other array). Valid until Return.</summary>
        internal static int LogicalLength(byte[] buffer)
        {
            if (buffer == null) return 0;
            if (buffer.Length < MinimumBytes) return buffer.Length;
            lock (gate) return issued.TryGetValue(buffer, out Issued record) ? record.Length : buffer.Length;
        }

        internal static void Return(byte[] buffer)
        {
            if (buffer == null || buffer.Length < MinimumBytes) return;
            lock (gate)
            {
                if (!issued.TryGetValue(buffer, out Issued _)) return;
                issued.Remove(buffer);
                free.Add(buffer); returned++;
                if (free.Count > MaxPooled)
                {
                    int smallest = 0;
                    for (int i = 1; i < free.Count; i++) if (free[i].Length < free[smallest].Length) smallest = i;
                    free.RemoveAt(smallest); dropped++;
                }
            }
        }
    }

    internal static partial class DdsPrefetch
    {
        internal const int MaxEntries = 6, Threads = 2;
        internal const double ExpirySeconds = 30, TakeWaitSeconds = 5;

        internal sealed class Statistics
        {
            public long Requested, Duplicate, Dropped, Completed, Errors, Hits, WaitedHits, Misses, Unstarted, Expired;
            public double WorkMs, WaitMs, MaxWaitMs;
            public int Resident;
        }

        private sealed class Entry
        {
            internal string Key, Path, Hash;
            internal int Width, Height;
            internal byte[] Data;
            internal Exception Error;
            internal bool Started, Done;
            internal long DoneAt;
        }

        private static readonly object gate = new object();
        private static readonly System.Collections.Generic.Dictionary<string, Entry> entries =
            new System.Collections.Generic.Dictionary<string, Entry>(StringComparer.Ordinal);
        private static readonly System.Collections.Generic.LinkedList<Entry> queue = new System.Collections.Generic.LinkedList<Entry>();
        private static readonly Statistics stats = new Statistics();
        private static Thread[] workers;

        private static string KeyOf(string path, string hash, int width, int height) =>
            path + "|" + (hash ?? "").ToLowerInvariant() + "|" + width + "x" + height;

        internal static void Request(string path, string hash, int width, int height, bool urgent)
        {
            if (string.IsNullOrEmpty(path) || hash == null || width <= 0 || height <= 0) return;
            string key = KeyOf(path, hash, width, height);
            lock (gate)
            {
                stats.Requested++;
                Expire();
                if (entries.TryGetValue(key, out Entry known))
                {
                    stats.Duplicate++;
                    if (urgent && !known.Started) { queue.Remove(known); queue.AddFirst(known); }
                    return;
                }
                // An urgent request (a mask the Unity thread needs now) may exceed the bound by the two workers' worth.
                if (entries.Count >= MaxEntries + (urgent ? Threads : 0)) { stats.Dropped++; return; }
                var entry = new Entry { Key = key, Path = path, Hash = hash, Width = width, Height = height };
                entries.Add(key, entry);
                if (urgent) queue.AddFirst(entry); else queue.AddLast(entry);
                stats.Resident = entries.Count;
                EnsureWorkers();
                Monitor.PulseAll(gate);
            }
        }

        // Unity thread (inside ReadVerified). A started entry is waited for (bounded); an unstarted one is withdrawn so
        // the caller reads it now instead of waiting behind other files.
        internal static bool TryTake(string path, string hash, int width, int height, out byte[] data, out double waitedMs)
        {
            data = null; waitedMs = 0;
            string key = KeyOf(path, hash, width, height);
            lock (gate)
            {
                if (!entries.TryGetValue(key, out Entry entry)) { stats.Misses++; return false; }
                if (!entry.Started)
                {
                    queue.Remove(entry); entries.Remove(key); stats.Unstarted++; stats.Resident = entries.Count;
                    return false;
                }
                var clock = System.Diagnostics.Stopwatch.StartNew();
                while (!entry.Done && clock.Elapsed.TotalSeconds < TakeWaitSeconds) Monitor.Wait(gate, 50);
                entries.Remove(key); stats.Resident = entries.Count;
                if (!entry.Done || entry.Error != null || entry.Data == null) { stats.Misses++; return false; }
                waitedMs = clock.Elapsed.TotalMilliseconds;
                if (waitedMs > 0.05) { stats.WaitedHits++; stats.WaitMs += waitedMs; stats.MaxWaitMs = Math.Max(stats.MaxWaitMs, waitedMs); }
                stats.Hits++;
                data = entry.Data; entry.Data = null;
                return true;
            }
        }

        /// <summary>Units 0.1.77.8 / Preview 0.1.18.8: a worker is reading this file now, so a take would wait for it.</summary>
        internal static bool InFlight(string path, string hash, int width, int height)
        {
            string key = KeyOf(path, hash, width, height);
            lock (gate) return entries.TryGetValue(key, out Entry entry) && entry.Started && !entry.Done;
        }

        internal static int State(string path, string hash, int width, int height)
        {
            string key = KeyOf(path, hash, width, height);
            lock (gate)
            {
                if (!entries.TryGetValue(key, out Entry entry)) return 0;
                if (!entry.Done) return 1;
                return entry.Error == null && entry.Data != null ? 2 : 3;
            }
        }

        internal static Statistics Snapshot()
        {
            lock (gate)
                return new Statistics {
                    Requested = stats.Requested, Duplicate = stats.Duplicate, Dropped = stats.Dropped, Completed = stats.Completed,
                    Errors = stats.Errors, Hits = stats.Hits, WaitedHits = stats.WaitedHits, Misses = stats.Misses,
                    Unstarted = stats.Unstarted, Expired = stats.Expired, WorkMs = stats.WorkMs, WaitMs = stats.WaitMs,
                    MaxWaitMs = stats.MaxWaitMs, Resident = entries.Count };
        }

        private static void Expire()
        {
            long now = System.Diagnostics.Stopwatch.GetTimestamp(), limit = (long)(ExpirySeconds * System.Diagnostics.Stopwatch.Frequency);
            System.Collections.Generic.List<string> stale = null;
            foreach (var pair in entries)
                if (pair.Value.Done && now - pair.Value.DoneAt > limit) (stale ?? (stale = new System.Collections.Generic.List<string>())).Add(pair.Key);
            if (stale == null) return;
            foreach (string key in stale) { DdsBufferPool.Return(entries[key].Data); entries[key].Data = null; entries.Remove(key); stats.Expired++; }
            stats.Resident = entries.Count;
        }

        private static void EnsureWorkers()
        {
            if (workers != null) return;
            workers = new Thread[Threads];
            for (int i = 0; i < Threads; i++)
            {
                workers[i] = new Thread(Work) { IsBackground = true, Name = "Byzantine DDS verify " + (i + 1) };
                try { workers[i].Priority = System.Threading.ThreadPriority.BelowNormal; } catch (Exception) { }
                workers[i].Start();
            }
        }

        private static void Work()
        {
            for (;;)
            {
                Entry entry;
                lock (gate)
                {
                    while (queue.Count == 0) { Expire(); Monitor.Wait(gate, 1000); }
                    entry = queue.First.Value; queue.RemoveFirst();
                    entry.Started = true;
                }
                var clock = System.Diagnostics.Stopwatch.StartNew();
                byte[] data = null; Exception error = null;
                try { data = DdsTexture.ReadCore(entry.Path, entry.Hash, entry.Width, entry.Height, false); }
                catch (Exception ex) { error = ex; }
                lock (gate)
                {
                    entry.Data = data; entry.Error = error; entry.Done = true;
                    entry.DoneAt = System.Diagnostics.Stopwatch.GetTimestamp();
                    stats.Completed++; if (error != null) stats.Errors++;
                    stats.WorkMs += clock.Elapsed.TotalMilliseconds;
                    // A failed entry is kept only for the taker's fallback; it reads and reports the failure itself.
                    Monitor.PulseAll(gate);
                }
            }
        }
    }
}
