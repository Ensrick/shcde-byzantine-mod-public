using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineArmorerUI
{
    internal enum ArmorChoice : byte { Heavy = 0, Medium = 1 }

    // Requested UI choice only. This is deliberately separate from batch identity:
    // no completed or carried Heavy item may be reclassified by a UI click.
    internal readonly struct ArmorerIdentity : IEquatable<ArmorerIdentity>
    {
        internal readonly uint Global;
        internal readonly byte Owner;
        internal ArmorerIdentity(uint global, byte owner) { Global = global; Owner = owner; }
        internal bool Valid => Global > 0 && Owner >= 1 && Owner <= 8;
        public bool Equals(ArmorerIdentity other) => Global == other.Global && Owner == other.Owner;
        public override bool Equals(object other) => other is ArmorerIdentity id && Equals(id);
        public override int GetHashCode() => unchecked((int)Global * 397 ^ Owner);
    }

    internal sealed class ArmorerSelection
    {
        private const int Magic = 0x41554942, Version = 1, Limit = 10000;
        private readonly object gate = new object();
        private Dictionary<ArmorerIdentity, ArmorChoice> requested = new Dictionary<ArmorerIdentity, ArmorChoice>();
        internal bool FinishExistingBatchesOnly { get; }
        internal ArmorerSelection(bool finishExistingBatchesOnly = false) =>
            FinishExistingBatchesOnly = finishExistingBatchesOnly;

        // Effective choice. The drain leaves the requested rows untouched for a restart.
        // Existing batch progress is tracked separately and never takes its identity from Get.
        internal ArmorChoice Get(ArmorerIdentity id)
        {
            if (FinishExistingBatchesOnly) return ArmorChoice.Heavy;
            lock (gate) return id.Valid && requested.TryGetValue(id, out ArmorChoice mode) ? mode : ArmorChoice.Heavy;
        }
        internal bool Select(ArmorerIdentity displayed, ArmorerIdentity live, int localPlayer,
            bool selectable, ArmorChoice choice)
        {
            if (FinishExistingBatchesOnly || !selectable || !displayed.Valid || !displayed.Equals(live) ||
                localPlayer != live.Owner ||
                (choice != ArmorChoice.Heavy && choice != ArmorChoice.Medium)) return false;
            lock (gate)
            {
                if (choice == ArmorChoice.Heavy) requested.Remove(live);
                else
                {
                    if (!requested.ContainsKey(live) && requested.Count >= Limit) return false;
                    requested[live] = choice;
                }
                return true;
            }
        }
        internal void Clear() { lock (gate) requested.Clear(); }
        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic); writer.Write(Version); writer.Write(requested.Count);
                foreach (var pair in requested.OrderBy(p => p.Key.Global).ThenBy(p => p.Key.Owner))
                { writer.Write(pair.Key.Global); writer.Write(pair.Key.Owner); writer.Write((byte)pair.Value); }
                return stream.ToArray();
            }
        }
        internal void Load(byte[] bytes)
        {
            var restored = new Dictionary<ArmorerIdentity, ArmorChoice>();
            if (bytes != null && bytes.Length != 0)
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version) throw new InvalidDataException("Unknown Armorer UI save format.");
                int count = reader.ReadInt32();
                if (count < 0 || count > Limit || stream.Length != 12L + count * 6L) throw new InvalidDataException("Invalid Armorer UI save length.");
                for (int i = 0; i < count; i++)
                {
                    var id = new ArmorerIdentity(reader.ReadUInt32(), reader.ReadByte());
                    var choice = (ArmorChoice)reader.ReadByte();
                    if (!id.Valid || choice != ArmorChoice.Medium || restored.ContainsKey(id)) throw new InvalidDataException("Invalid Armorer selection record.");
                    restored.Add(id, choice);
                }
            }
            lock (gate) requested = restored;
        }
    }
}
