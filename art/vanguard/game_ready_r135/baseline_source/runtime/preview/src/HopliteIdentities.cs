using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantinePreview
{
    /// <summary>
    /// Saved identities for editor-placed Hoplites. Native unit slots are recycled, so only the
    /// game's global unit ID can distinguish a Hoplite from an ordinary Pikeman after save/load.
    /// </summary>
    internal sealed class HopliteIdentities
    {
        private const int Magic = 0x48504C54; // HPLT
        private const int Version = 1;
        private const int MaxUnits = 100000;
        private readonly object gate = new object();
        private readonly HashSet<int> globals = new HashSet<int>();

        internal int Count { get { lock (gate) return globals.Count; } }
        internal bool Contains(int global) { lock (gate) return global > 0 && globals.Contains(global); }
        internal bool Add(int global)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            lock (gate) return globals.Add(global);
        }
        internal bool Remove(int global) { lock (gate) return globals.Remove(global); }
        internal void Clear() { lock (gate) globals.Clear(); }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(globals.Count);
                foreach (int global in globals.OrderBy(x => x)) writer.Write(global);
                return stream.ToArray();
            }
        }

        internal void Load(byte[] bytes)
        {
            if (bytes == null) throw new ArgumentNullException(nameof(bytes));
            var loaded = new HashSet<int>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Unsupported Hoplite identity data.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid Hoplite identity count.");
                    for (int i = 0; i < count; i++)
                    {
                        int global = reader.ReadInt32();
                        if (global <= 0 || !loaded.Add(global))
                            throw new InvalidDataException("Invalid or duplicate Hoplite global ID.");
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Hoplite identity data.");
                }
                catch (EndOfStreamException ex)
                {
                    throw new InvalidDataException("Truncated Hoplite identity data.", ex);
                }
            }
            lock (gate)
            {
                globals.Clear();
                globals.UnionWith(loaded);
            }
        }
    }
}
