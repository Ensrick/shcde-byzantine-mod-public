using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace HospitallerTest
{
    internal sealed class VoicePack
    {
        internal sealed class Recording
        {
            internal int Rate, Samples;
            internal byte[] Pcm;
            internal float[] Decode()
            {
                var result = new float[Samples];
                for (int i = 0; i < result.Length; i++) result[i] = BitConverter.ToInt16(Pcm, i * 2) / 32768f;
                return result;
            }
        }
        private readonly Dictionary<string, Recording> recordings = new Dictionary<string, Recording>(StringComparer.Ordinal);
        internal int Count => recordings.Count;
        internal Recording Get(string name) => name != null && recordings.TryGetValue(name, out Recording r) ? r : null;
        internal static VoicePack Load(string manifest)
        {
            var pack = new VoicePack();
            using (JsonDocument doc = JsonDocument.Parse(File.ReadAllText(manifest)))
            {
                JsonElement root = doc.RootElement;
                if (root.GetProperty("schema").GetInt32() != 1 || root.GetProperty("mountedIncluded").GetBoolean())
                    throw new InvalidDataException("Unsupported or mounted Hospitaller voice manifest.");
                foreach (JsonElement entry in root.GetProperty("clips").EnumerateArray())
                {
                    string name = entry.GetProperty("name").GetString();
                    if (!VoicePolicy.IsExpected(name) || pack.recordings.ContainsKey(name))
                        throw new InvalidDataException("Unexpected or duplicate foot recording: " + name);
                    string path = Path.Combine(Path.GetDirectoryName(manifest), name);
                    if (new FileInfo(path).Length > 1024 * 1024) throw new InvalidDataException("Voice file too large.");
                    byte[] raw = File.ReadAllBytes(path);
                    using (var sha = SHA256.Create())
                        if (BitConverter.ToString(sha.ComputeHash(raw)).Replace("-", "").ToLowerInvariant() != entry.GetProperty("sha256").GetString())
                            throw new InvalidDataException("Voice hash differs: " + name);
                    pack.recordings.Add(name, ParseWave(raw));
                }
            }
            if (pack.Count != VoicePolicy.Required.Length) throw new InvalidDataException("Incomplete foot voice set.");
            return pack;
        }
        internal static Recording ParseWave(byte[] raw)
        {
            if (raw == null || raw.Length < 44 || raw.Length > 1024 * 1024) throw new InvalidDataException("Invalid WAV length.");
            try
            {
                using (var reader = new BinaryReader(new MemoryStream(raw, false), Encoding.ASCII))
                {
                    if (Encoding.ASCII.GetString(reader.ReadBytes(4)) != "RIFF" || reader.ReadUInt32() != raw.Length - 8 ||
                        Encoding.ASCII.GetString(reader.ReadBytes(4)) != "WAVE") throw new InvalidDataException("Invalid WAV header.");
                    bool format = false;
                    byte[] pcm = null;
                    while (reader.BaseStream.Position < raw.Length)
                    {
                        string chunk = Encoding.ASCII.GetString(reader.ReadBytes(4));
                        uint size = reader.ReadUInt32();
                        long end = reader.BaseStream.Position + size;
                        if (end > raw.Length) throw new InvalidDataException("Truncated WAV chunk.");
                        if (chunk == "fmt ")
                        {
                            if (format || size < 16 || reader.ReadUInt16() != 1 || reader.ReadUInt16() != 1 ||
                                reader.ReadInt32() != 44100 || reader.ReadInt32() != 88200 || reader.ReadUInt16() != 2 || reader.ReadUInt16() != 16)
                                throw new InvalidDataException("Voices must be mono 44100 Hz PCM16.");
                            format = true;
                        }
                        else if (chunk == "data")
                        {
                            if (pcm != null || size == 0 || size % 2 != 0 || size > 44100 * 2 * 10)
                                throw new InvalidDataException("Invalid WAV PCM.");
                            pcm = reader.ReadBytes((int)size);
                        }
                        reader.BaseStream.Position = end + (size % 2);
                        if (reader.BaseStream.Position > raw.Length) throw new InvalidDataException("Missing WAV padding.");
                    }
                    if (!format || pcm == null) throw new InvalidDataException("Missing WAV format/data.");
                    return new Recording { Rate = 44100, Samples = pcm.Length / 2, Pcm = pcm };
                }
            }
            catch (EndOfStreamException ex) { throw new InvalidDataException("Truncated WAV.", ex); }
        }
    }
}
