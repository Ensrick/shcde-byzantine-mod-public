using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantinePreview
{
    /// <summary>Persistent global IDs, separate from the native Horse Archer's unit slots.</summary>
    internal sealed class BorderRiderIdentities
    {
        private const int Magic = 0x42524452; // BRDR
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
                        throw new InvalidDataException("Unsupported Border Rider identity data.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid Border Rider identity count.");
                    for (int i = 0; i < count; i++)
                    {
                        int global = reader.ReadInt32();
                        if (global <= 0 || !loaded.Add(global))
                            throw new InvalidDataException("Invalid or duplicate Border Rider global ID.");
                    }
                    if (stream.Position != stream.Length)
                        throw new InvalidDataException("Trailing Border Rider identity data.");
                }
                catch (EndOfStreamException ex)
                {
                    throw new InvalidDataException("Truncated Border Rider identity data.", ex);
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
