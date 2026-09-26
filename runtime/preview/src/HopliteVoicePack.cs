using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>One DAT holding only the author's 27 Hoplite recordings. No stock WAV is touched.</summary>
    internal sealed class HopliteVoicePack : IDisposable
    {
        internal const string PathPrefix = "hoplitepack://";
        private const string KeyMaterial = "ByzantineMod/HopliteVoices/v1";
        private const string Magic = "HPLTVOX1";

        private sealed class Entry
        {
            internal int Rate, Channels, Samples;
            internal byte[] Nonce, Payload;
        }

        private readonly Dictionary<string, Entry> entries = new Dictionary<string, Entry>(StringComparer.OrdinalIgnoreCase);
        private readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>(StringComparer.OrdinalIgnoreCase);
        private readonly byte[] key;
        private bool disposed;

        private HopliteVoicePack(byte[] key) { this.key = key; }
        internal int Count => entries.Count;
        internal bool Contains(string name) => entries.ContainsKey(name);
        internal string MarkerFor(string name) => PathPrefix + name;
        internal string NameFromMarker(string path) =>
            path != null && path.StartsWith(PathPrefix, StringComparison.OrdinalIgnoreCase)
                ? path.Substring(PathPrefix.Length) : null;

        internal static HopliteVoicePack Load(string path)
        {
            byte[] raw = File.ReadAllBytes(path);
            using (var sha = SHA256.Create())
            {
                var pack = new HopliteVoicePack(sha.ComputeHash(Encoding.UTF8.GetBytes(KeyMaterial)));
                using (var input = new BinaryReader(new MemoryStream(raw, false), Encoding.UTF8))
                {
                    if (Encoding.ASCII.GetString(input.ReadBytes(8)) != Magic)
                        throw new InvalidDataException("Hoplite voice pack magic differs.");
                    int count = input.ReadInt32();
                    if (count != 27) throw new InvalidDataException("Hoplite voice pack must contain 27 clips, found " + count);
                    for (int index = 0; index < count; index++)
                    {
                        int nameLength = input.ReadUInt16();
                        if (nameLength < 8 || nameLength > 80) throw new InvalidDataException("Invalid Hoplite clip name length.");
                        string name = Encoding.UTF8.GetString(input.ReadBytes(nameLength));
                        int rate = input.ReadInt32(), channels = input.ReadUInt16(), samples = input.ReadInt32();
                        byte[] nonce = input.ReadBytes(16);
                        int length = input.ReadInt32();
                        if (rate != 44100 || channels != 1 || samples <= 0 ||
                            length != checked(samples * 2) || nonce.Length != 16 ||
                            length > input.BaseStream.Length - input.BaseStream.Position ||
                            !HopliteVoiceNames.IsExpected(name) || pack.entries.ContainsKey(name))
                            throw new InvalidDataException("Invalid Hoplite voice entry: " + name);
                        byte[] payload = input.ReadBytes(length);
                        if (payload.Length != length) throw new InvalidDataException("Truncated Hoplite voice: " + name);
                        pack.entries.Add(name, new Entry { Rate = rate, Channels = channels,
                            Samples = samples, Nonce = nonce, Payload = payload });
                    }
                    if (input.BaseStream.Position != input.BaseStream.Length)
                        throw new InvalidDataException("Trailing Hoplite voice pack bytes.");
                }
                if (!HopliteVoiceNames.AllPresent(pack.Contains))
                    throw new InvalidDataException("Hoplite voice pack misses a required clip.");
                return pack;
            }
        }

        /// <summary>Build a clip on the Unity main thread, rebuilding if the game's loader destroyed it.</summary>
        internal AudioClip GetClip(string name)
        {
            if (disposed || !entries.TryGetValue(name, out Entry entry)) return null;
            if (clips.TryGetValue(name, out AudioClip cached) && cached != null &&
                cached.samples > 0 && cached.channels > 0) return cached;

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
            float[] samples = new float[entry.Samples * entry.Channels];
            for (int i = 0; i < samples.Length; i++) samples[i] = BitConverter.ToInt16(pcm, i * 2) / 32768f;
            Array.Clear(pcm, 0, pcm.Length);
            AudioClip clip = AudioClip.Create(Path.GetFileNameWithoutExtension(name), entry.Samples,
                entry.Channels, entry.Rate, false);
            clip.SetData(samples, 0);
            clips[name] = clip;
            return clip;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            foreach (AudioClip clip in clips.Values) if (clip != null) UnityEngine.Object.Destroy(clip);
            clips.Clear();
            entries.Clear();
        }
    }
}
