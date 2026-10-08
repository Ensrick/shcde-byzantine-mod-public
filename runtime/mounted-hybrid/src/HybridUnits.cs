using System;
using System.Collections.Generic;

namespace ByzantineMountedHybrid
{
    public sealed class HybridSettings
    {
        public int EngageTiles { get; }
        public int DefensiveLeashTiles { get; }
        public int AggressiveLeashTiles { get; }
        public HybridSettings(int engageTiles = 5, int defensiveLeashTiles = 8, int aggressiveLeashTiles = 16)
        {
            if (engageTiles < 1 || engageTiles > 32 || defensiveLeashTiles < engageTiles ||
                aggressiveLeashTiles < defensiveLeashTiles || aggressiveLeashTiles > 64)
                throw new ArgumentOutOfRangeException(nameof(engageTiles));
            EngageTiles = engageTiles; DefensiveLeashTiles = defensiveLeashTiles; AggressiveLeashTiles = aggressiveLeashTiles;
        }
    }

    // Owners supply their saved exact global identity, never a native carrier-wide flag.
    // Intended second consumer: Mameluk. Register only after its identity/save owner is ready.
    public static class HybridUnits
    {
        private static readonly object Gate = new object();
        private static readonly List<Provider> Providers = new List<Provider>();
        public static IDisposable RegisterIdentityProvider(string key, Func<int, int> readExactGlobalId, HybridSettings settings)
        {
            if (string.IsNullOrWhiteSpace(key) || readExactGlobalId == null || settings == null) throw new ArgumentException("An exact identity owner is required.");
            lock (Gate)
            {
                if (Providers.Count >= 16 || Providers.Exists(p => p.Key == key)) throw new InvalidOperationException("Duplicate/full mounted-hybrid registry.");
                var p = new Provider(key, readExactGlobalId, settings); Providers.Add(p); return p;
            }
        }
        internal static bool Read(int id, out int global, out HybridSettings settings)
        {
            global = 0; settings = null;
            Provider[] snapshot; lock (Gate) snapshot = Providers.ToArray();
            foreach (var p in snapshot)
            {
                int found = p.Read(id);
                if (found <= 0) continue;
                // Two owners claiming the same slot is ambiguous; refuse it.
                if (global != 0) { global = 0; settings = null; return false; }
                global = found; settings = p.Settings;
            }
            return global > 0;
        }
        private sealed class Provider : IDisposable
        {
            internal readonly string Key; internal readonly Func<int, int> Read; internal readonly HybridSettings Settings;
            internal Provider(string key, Func<int, int> read, HybridSettings settings) { Key = key; Read = read; Settings = settings; }
            public void Dispose() { lock (Gate) Providers.Remove(this); }
        }
    }
}
