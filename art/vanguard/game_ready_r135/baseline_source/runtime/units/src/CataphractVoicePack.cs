using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace ByzantineUnits
{
    /// <summary>
    /// CataphractVoices.dat, built by art/cataphract/audio/prepare_recordings.py: the HopliteVoices.dat
    /// layout with its own magic and key, holding only the author's recordings; no stock WAV is
    /// touched. The XOR keystream is obfuscation, not security. Parsing and decoding use no Unity type,
    /// so the offline checks run this exact code.
    /// </summary>
    internal sealed class CataphractVoicePack
    {
        internal const string Magic = "CTPHVOX1";
        internal const string KeyMaterial = "ByzantineMod/CataphractVoices/v1";

        internal sealed class Entry
        {
            internal int Rate, Channels, Samples;
            internal byte[] Nonce, Payload;
        }

        private readonly Dictionary<string, Entry> entries = new Dictionary<string, Entry>(StringComparer.OrdinalIgnoreCase);
        private readonly List<string> names = new List<string>();
        private readonly byte[] key;

        private CataphractVoicePack(byte[] key) { this.key = key; }

        internal int Count => entries.Count;
        internal IReadOnlyList<string> Names => names;
        internal bool Contains(string name) => name != null && entries.ContainsKey(name);
        internal Entry Get(string name) => name != null && entries.TryGetValue(name, out Entry entry) ? entry : null;

        /// <summary>
        /// Validate the whole file: the 19 required recordings, optionally Cataphract_Recruit1, nothing
        /// else, no truncation and no trailing byte. Throws InvalidDataException otherwise.
        /// </summary>
        internal static CataphractVoicePack Parse(byte[] raw)
        {
            if (raw == null) throw new ArgumentNullException(nameof(raw));
            byte[] key;
            using (var sha = SHA256.Create()) key = sha.ComputeHash(Encoding.UTF8.GetBytes(KeyMaterial));
            var pack = new CataphractVoicePack(key);
            try
            {
                using (var input = new BinaryReader(new MemoryStream(raw, false), Encoding.UTF8))
                {
                    if (Encoding.ASCII.GetString(input.ReadBytes(8)) != Magic)
                        throw new InvalidDataException("Cataphract voice pack magic differs.");
                    int count = input.ReadInt32();
                    int required = CataphractVoiceNames.Required.Length;
                    if (count != required && count != required + 1)
                        throw new InvalidDataException("Cataphract voice pack must hold 19 or 20 clips, found " + count);
                    for (int index = 0; index < count; index++)
                    {
                        int nameLength = input.ReadUInt16();
                        if (nameLength < 8 || nameLength > 80) throw new InvalidDataException("Invalid Cataphract clip name length.");
                        string name = Encoding.ASCII.GetString(input.ReadBytes(nameLength));
                        int rate = input.ReadInt32(), channels = input.ReadUInt16(), samples = input.ReadInt32();
                        byte[] nonce = input.ReadBytes(16);
                        int length = input.ReadInt32();
                        if (rate != 44100 || channels != 1 || samples <= 0 || samples > int.MaxValue / 2 || length != samples * 2 ||
                            nonce.Length != 16 || length > input.BaseStream.Length - input.BaseStream.Position ||
                            !CataphractVoiceNames.IsExpected(name) || pack.entries.ContainsKey(name))
                            throw new InvalidDataException("Invalid Cataphract voice entry: " + name);
                        byte[] payload = input.ReadBytes(length);
                        if (payload.Length != length) throw new InvalidDataException("Truncated Cataphract voice: " + name);
                        pack.entries.Add(name, new Entry { Rate = rate, Channels = channels, Samples = samples,
                            Nonce = nonce, Payload = payload });
                        pack.names.Add(name);
                    }
                    if (input.BaseStream.Position != input.BaseStream.Length)
                        throw new InvalidDataException("Trailing Cataphract voice pack bytes.");
                }
            }
            catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated Cataphract voice pack.", ex); }
            foreach (string name in CataphractVoiceNames.Required)
                if (!pack.entries.ContainsKey(name)) throw new InvalidDataException("Cataphract voice pack misses " + name);
            return pack;
        }

        /// <summary>A recording's signed 16-bit little-endian PCM, decoded into a new array; null if absent.</summary>
        internal byte[] DecodePcm(string name)
        {
            Entry entry = Get(name);
            if (entry == null) return null;
            byte[] pcm = new byte[entry.Payload.Length];
            Buffer.BlockCopy(entry.Payload, 0, pcm, 0, pcm.Length);
            using (var sha = SHA256.Create())
            {
                byte[] seed = new byte[key.Length + entry.Nonce.Length + 4];
                Buffer.BlockCopy(key, 0, seed, 0, key.Length);
                Buffer.BlockCopy(entry.Nonce, 0, seed, key.Length, entry.Nonce.Length);
                for (int offset = 0, counter = 0; offset < pcm.Length; offset += 32, counter++)
                {
                    int position = seed.Length - 4;
                    seed[position] = (byte)counter;
                    seed[position + 1] = (byte)(counter >> 8);
                    seed[position + 2] = (byte)(counter >> 16);
                    seed[position + 3] = (byte)(counter >> 24);
                    byte[] block = sha.ComputeHash(seed);
                    for (int i = 0; i < Math.Min(32, pcm.Length - offset); i++) pcm[offset + i] ^= block[i];
                }
            }
            return pcm;
        }
    }
}




