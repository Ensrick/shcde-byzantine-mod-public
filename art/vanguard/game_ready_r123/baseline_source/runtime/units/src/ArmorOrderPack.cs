using System;
using System.IO;
using System.Text;

namespace ByzantineUnits
{
    /// <summary>The five local armor order accents, stored as exact PCM from the author's WAVs.</summary>
    internal sealed class ArmorOrderPack
    {
        internal const string FileName = "ArmorOrders.dat";
        internal const int Clips = 5;
        internal readonly Entry[] Entries;

        internal sealed class Entry
        {
            internal readonly int Rate, Channels, Frames;
            internal readonly short[] Pcm;
            internal Entry(int rate, int channels, int frames, short[] pcm)
            { Rate = rate; Channels = channels; Frames = frames; Pcm = pcm; }
        }

        private ArmorOrderPack(Entry[] entries) { Entries = entries; }

        internal static ArmorOrderPack Read(string path) => Parse(File.ReadAllBytes(path));

        internal static ArmorOrderPack Parse(byte[] raw)
        {
            if (raw == null) throw new InvalidDataException("Missing armor order pack.");
            using (var stream = new MemoryStream(raw, writable: false))
            using (var reader = new BinaryReader(stream))
            {
                if (Encoding.ASCII.GetString(reader.ReadBytes(8)) != "ARMRORD1" || reader.ReadInt32() != Clips)
                    throw new InvalidDataException("Invalid ArmorOrders.dat header.");
                var entries = new Entry[Clips];
                for (int index = 0; index < Clips; index++)
                {
                    int rate = reader.ReadInt32(), channels = reader.ReadInt32();
                    int frames = reader.ReadInt32(), bytes = reader.ReadInt32();
                    int expectedFrames = index < 3 ? 96000 : 153600;
                    if (rate != 48000 || channels != 2 || frames != expectedFrames || bytes != frames * channels * 2)
                        throw new InvalidDataException("Invalid armor order clip dimensions at " + index);
                    byte[] pcm = reader.ReadBytes(bytes);
                    if (pcm.Length != bytes) throw new InvalidDataException("Truncated armor order clip " + index);
                    var samples = new short[frames * channels];
                    Buffer.BlockCopy(pcm, 0, samples, 0, bytes);
                    entries[index] = new Entry(rate, channels, frames, samples);
                }
                if (stream.Position != stream.Length) throw new InvalidDataException("Trailing armor order pack bytes.");
                return new ArmorOrderPack(entries);
            }
        }
    }
}
