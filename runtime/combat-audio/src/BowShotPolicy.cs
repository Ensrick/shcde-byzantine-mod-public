using System;
using System.IO;

namespace ByzantineCombatAudio
{
    internal static class BowShotPolicy
    {
        internal static readonly string[] NativeReleaseNames = { "bowtwang 22k", "arrowswish1 22k", "arrowswish2 22k", "arrowshoot1 22k" };
        internal static bool IsRelease(string name, bool crossbows)
        {
            if (string.IsNullOrEmpty(name)) return false;
            name = name.Replace('\\', '/'); name = name.Substring(name.LastIndexOf('/') + 1).ToLowerInvariant();
            if (name.EndsWith(".wav", StringComparison.Ordinal)) name = name.Substring(0, name.Length - 4);
            switch (name)
            {
                case "bowtwang 22k": case "arrowswish1 22k": case "arrowswish2 22k": case "arrowshoot1 22k": return true;
                case "cbow_01": case "cbow_02": case "cbow_03": case "cbow_04": case "cbow_05": return crossbows;
                default: return false;
            }
        }
    }

    internal sealed class BowShotShuffle
    {
        private readonly Random random;
        private readonly int[] order;
        private int position, last = -1;
        internal BowShotShuffle(int count, int seed)
        {
            if (count < 2 || count > 64) throw new ArgumentOutOfRangeException(nameof(count));
            order = new int[count]; position = count; random = new Random(seed);
        }
        internal int Next()
        {
            if (position == order.Length)
            {
                for (int i = 0; i < order.Length; i++) order[i] = i;
                for (int i = order.Length - 1; i > 0; i--)
                { int j = random.Next(i+1), value = order[i]; order[i] = order[j]; order[j] = value; }
                if (order[0] == last)
                { int j = 1 + random.Next(order.Length-1), value = order[0]; order[0] = order[j]; order[j] = value; }
                position = 0;
            }
            return last = order[position++];
        }
    }

    internal static class BowShotPack
    {
        internal static (int Rate, short[] Samples)[] Read(string path)
        {
            using (var reader = new BinaryReader(File.OpenRead(path)))
            {
                if (System.Text.Encoding.ASCII.GetString(reader.ReadBytes(8)) != "BOWSFX01") throw new InvalidDataException("Invalid bow audio header.");
                int count = reader.ReadInt32();
                if (count < 2 || count > 64) throw new InvalidDataException("Invalid bow audio bank size.");
                var result = new (int Rate, short[] Samples)[count];
                for (int i = 0; i < count; i++)
                {
                    int rate = reader.ReadInt32(), frames = reader.ReadInt32(), length = reader.ReadInt32();
                    if (rate != 48000 || frames < 2400 || frames > 48000 || length != frames*2) throw new InvalidDataException("Invalid bow audio dimensions.");
                    byte[] pcm = reader.ReadBytes(length); if (pcm.Length != length) throw new EndOfStreamException("Truncated bow audio.");
                    var samples = new short[frames]; Buffer.BlockCopy(pcm,0,samples,0,length); result[i] = (rate,samples);
                }
                if (reader.BaseStream.Position != reader.BaseStream.Length) throw new InvalidDataException("Trailing bow audio data.");
                return result;
            }
        }
    }
}
