using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Threading;

namespace ByzantinePerf02
{
    // Managed I/O only. The caller must perform every Unity operation, including
    // texture creation and upload, on the original Unity owner thread.
    internal sealed class VerifiedPagePrefetch : IDisposable
    {
        internal enum TakeState { Missing, Pending, Ready, Failed }

        private sealed class Job
        {
            internal string Key, Path, Hash;
            internal int Width, Height, Reserved;
            internal Action<byte[], int, int> Validate;
            internal byte[] Bytes;
            internal Exception Failure;
            internal bool Started, Complete, Abandoned;
            internal LinkedListNode<Job> Node;
        }

        private readonly object gate = new object();
        private readonly Dictionary<string, Job> jobs = new Dictionary<string, Job>(StringComparer.OrdinalIgnoreCase);
        private readonly LinkedList<Job> queue = new LinkedList<Job>();
        private readonly long byteLimit;
        private readonly int entryLimit;
        private long reservedBytes;
        private bool workerRunning, disposed;

        internal VerifiedPagePrefetch(long byteLimit, int entryLimit)
        {
            if (byteLimit <= 0 || entryLimit <= 0) throw new ArgumentOutOfRangeException();
            this.byteLimit = byteLimit;
            this.entryLimit = entryLimit;
        }

        private static string Key(string path, string hash, int width, int height)
        {
            return Path.GetFullPath(path) + "|" + hash.ToUpperInvariant() + "|" + width + "x" + height;
        }

        // False means the caller must use its original synchronous, verified path.
        // The callback is managed header/dimension validation, never a Unity call.
        internal bool Request(string path, string hash, int width, int height,
            Action<byte[], int, int> validate)
        {
            if (path == null || hash == null || validate == null || width <= 0 || height <= 0)
                throw new ArgumentException("Incomplete page prefetch declaration.");
            if (hash.Length != 64) throw new ArgumentException("Invalid page digest.", nameof(hash));
            foreach (char c in hash)
                if (!((c >= '0' && c <= '9') || (c >= 'A' && c <= 'F') || (c >= 'a' && c <= 'f')))
                    throw new ArgumentException("Invalid page digest.", nameof(hash));
            string full = Path.GetFullPath(path), key = Key(full, hash, width, height);
            long size = new FileInfo(full).Length;
            if (size <= 0 || size > int.MaxValue || size > byteLimit) return false;
            lock (gate)
            {
                if (disposed) return false;
                if (jobs.ContainsKey(key)) return true;
                // Only completed entries can be evicted. An in-flight read remains
                // reserved, including when its page is abandoned by a sync fallback.
                while (jobs.Count >= entryLimit || size > byteLimit - reservedBytes)
                {
                    Job victim = null;
                    foreach (Job candidate in jobs.Values)
                        if (candidate.Complete)
                        { victim = candidate; break; }
                    if (victim == null) break;
                    Remove(victim);
                }
                if (jobs.Count >= entryLimit || size > byteLimit - reservedBytes) return false;
                var job = new Job { Key = key, Path = full, Hash = hash, Width = width,
                    Height = height, Reserved = (int)size, Validate = validate };
                jobs.Add(key, job);
                reservedBytes += size;
                job.Node = queue.AddLast(job);
                if (!workerRunning)
                {
                    workerRunning = true;
                    try
                    {
                        if (!ThreadPool.QueueUserWorkItem(_ => Pump()))
                            throw new InvalidOperationException("Prefetch worker could not start.");
                    }
                    catch
                    {
                        workerRunning = false;
                        Remove(job);
                        return false;
                    }
                }
                return true;
            }
        }

        internal TakeState TryTake(string path, string hash, int width, int height,
            out byte[] bytes, out Exception failure)
        {
            bytes = null; failure = null;
            string key = Key(path, hash, width, height);
            lock (gate)
            {
                Job job;
                if (!jobs.TryGetValue(key, out job)) return TakeState.Missing;
                if (!job.Complete) return TakeState.Pending;
                bytes = job.Bytes; failure = job.Failure;
                Remove(job);
                return failure == null ? TakeState.Ready : TakeState.Failed;
            }
        }

        // A demand load that used the normal synchronous route discards a queued
        // request. A running read is allowed to finish, then its bytes are dropped.
        internal void Abandon(string path, string hash, int width, int height)
        {
            string key = Key(path, hash, width, height);
            lock (gate)
            {
                Job job;
                if (!jobs.TryGetValue(key, out job)) return;
                job.Abandoned = true;
                if (!job.Started || job.Complete) Remove(job);
            }
        }

        private void Pump()
        {
            while (true)
            {
                Job job;
                lock (gate)
                {
                    if (queue.Count == 0) { workerRunning = false; return; }
                    job = queue.First.Value;
                    queue.RemoveFirst();
                    job.Node = null;
                    if (job.Abandoned || !jobs.ContainsKey(job.Key)) continue;
                    job.Started = true;
                }
                byte[] data = null;
                Exception error = null;
                try
                {
                    // Reject growth before allocation. The same full-content hash
                    // check also detects a replacement with unchanged length.
                    using (var stream = new FileStream(job.Path, FileMode.Open, FileAccess.Read, FileShare.Read))
                    {
                        if (stream.Length != job.Reserved)
                            throw new InvalidDataException("Prefetched page size changed.");
                        data = new byte[job.Reserved];
                        int offset = 0, count;
                        while (offset < data.Length &&
                               (count = stream.Read(data, offset, data.Length - offset)) > 0)
                            offset += count;
                        if (offset != data.Length || stream.ReadByte() != -1)
                            throw new InvalidDataException("Prefetched page changed during read.");
                    }
                    using (SHA256 sha = SHA256.Create())
                    {
                        string actual = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "");
                        if (!string.Equals(actual, job.Hash, StringComparison.OrdinalIgnoreCase))
                            throw new InvalidDataException("Prefetched page hash changed.");
                    }
                    job.Validate(data, job.Width, job.Height);
                }
                catch (Exception ex) { error = ex; data = null; }
                lock (gate)
                {
                    job.Complete = true;
                    if (job.Abandoned || disposed) Remove(job);
                    else { job.Bytes = data; job.Failure = error; }
                }
            }
        }

        private void Remove(Job job)
        {
            Job current;
            if (!jobs.TryGetValue(job.Key, out current) || !ReferenceEquals(current, job)) return;
            jobs.Remove(job.Key);
            if (job.Node != null) { queue.Remove(job.Node); job.Node = null; }
            reservedBytes -= job.Reserved;
            job.Bytes = null;
        }

        internal long ReservedBytes { get { lock (gate) return reservedBytes; } }
        internal int EntryCount { get { lock (gate) return jobs.Count; } }
        internal int QueuedCount { get { lock (gate) return queue.Count; } }

        public void Dispose()
        {
            lock (gate)
            {
                disposed = true;
                foreach (Job job in jobs.Values) { job.Abandoned = true; job.Bytes = null; }
                // Active reads retain their reservation until Pump drops them.
                var removable = new List<Job>();
                foreach (Job job in jobs.Values) if (!job.Started || job.Complete) removable.Add(job);
                foreach (Job job in removable) Remove(job);
            }
        }
    }
}
