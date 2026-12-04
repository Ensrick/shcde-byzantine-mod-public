#if CAT_DDS
using System.IO;

// CataphractTest's ready-only hand-off from the shared DDS prefetch store (Codex ffd5f61ca, CataphractTest 0.1.1.8).
// It lives here as the second part of the shared loader's partial classes, so the loader source that ByzantineUnits,
// ByzantinePreview and the other DDS owners compile stays byte-for-byte their installed code (main reconcile 2026-12-03).
namespace ByzantineTroopDds
{
    internal static partial class DdsTexture
    {
        // Nonblocking hand-off for deferred owners: unlike ReadVerified this never
        // waits for a worker and never performs a fallback read on the Unity thread.
        internal static bool TryTakePrefetched(string path, string hash, int width, int height, out byte[] data)
        {
            if (!DdsPrefetch.TryTakeReady(path, hash, width, height, out data)) return false;
            try
            {
                using (ArtOperation taken = ArtEvidence.Begin("prefetch-take", path))
                    taken.Complete(DdsBufferPool.LogicalLength(data));
                return true;
            }
            catch { DdsBufferPool.Return(data); data = null; throw; }
        }
    }

    internal static partial class DdsPrefetch
    {
        internal static bool TryTakeReady(string path, string hash, int width, int height, out byte[] data)
        {
            data = null;
            lock (gate)
            {
                string key = KeyOf(path, hash, width, height);
                if (!entries.TryGetValue(key, out Entry entry) || !entry.Done) return false;
                entries.Remove(key); stats.Resident = entries.Count;
                if (entry.Error != null) throw new InvalidDataException("Troop DDS background verification failed: " + Path.GetFileName(path), entry.Error);
                if (entry.Data == null) return false;
                data = entry.Data; entry.Data = null; stats.Hits++; return true;
            }
        }
    }
}
#endif
