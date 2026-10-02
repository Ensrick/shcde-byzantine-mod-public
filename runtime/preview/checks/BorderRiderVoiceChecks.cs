using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ByzantinePreview;

internal static class BorderRiderVoiceChecks
{
    internal static void Check(string game, string units, string artRoot, string layout, Action<bool, string> report)
    {
        string troops = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "StreamingAssets", "EnglishSpeech", "Troops");
        if (Directory.Exists(troops))
        {
            string[] native = Directory.GetFiles(troops, "Ahorse_*.wav").Select(Path.GetFileName).ToArray();
            report(native.Length == 19 && native.OrderBy(n => n, StringComparer.Ordinal).SequenceEqual(
                BorderRiderVoiceNames.Native.OrderBy(n => n, StringComparer.Ordinal)),
                "BorderRider voice table covers all 19 installed Horse Archer files, preserving spelling");
            bool maps = native.All(n => new[] { n, @"fx\speech\" + n.ToLowerInvariant(), "fx/speech/" + n.ToUpperInvariant() }
                .All(path => BorderRiderVoiceNames.TryMapNative(path, out string clip) &&
                    clip == "BorderRider_" + n.Substring("Ahorse_".Length)));
            report(maps, "Every Horse Archer speech path maps to its matching BorderRider recording in either case and slash style");
        }
        report(new[] { "Sword_s1.wav", "Pike_S1.wav", "Ahorse_S7.wav", "Ahorse_S1.wav.bak",
                      "BorderRider_Recruit1.wav", "BorderRider_s1.wav", "", null }
            .All(n => !BorderRiderVoiceNames.TryMapNative(n, out _)),
            "Unknown Horse Archer entries, stock other-unit families and recruitment never enter the BorderRider native mapping");

        string dat = layout == "installed" ? Path.Combine(artRoot, "..", "BorderRiderVoices.dat")
            : Path.Combine(artRoot, "audio", "BorderRiderVoices.dat");
        if (!File.Exists(dat)) { Console.WriteLine("INFO BorderRider voice pack not built/installed; Horse Archer speech remains."); return; }
        byte[] raw = File.ReadAllBytes(dat);
        BorderRiderVoicePack pack;
        try { pack = BorderRiderVoicePack.Parse(raw); }
        catch (Exception ex) { report(false, "BorderRider voice pack rejected: " + ex.Message); return; }
        report(BorderRiderVoiceNames.Required.All(pack.Contains) && pack.Count == 19 + (pack.Contains(BorderRiderVoiceNames.Recruit) ? 1 : 0),
            "BorderRider pack loads with the production parser and contains every required clip");
        byte[] badMagic = (byte[])raw.Clone();
        Encoding.ASCII.GetBytes("VRNGVOX1").CopyTo(badMagic, 0);
        byte[] badCount = (byte[])raw.Clone();
        BitConverter.GetBytes(23).CopyTo(badCount, 8);
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
            Rejects(badMagic) && Rejects(badCount),
            "BorderRider production parser rejects truncated data, trailing bytes, wrong-unit packs and missing clips");
        if (layout == "source")
        {
            using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.ChangeExtension(dat, ".json")));
            report(manifest.RootElement.GetProperty("containerSHA256").GetString() ==
                Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant() &&
                manifest.RootElement.GetProperty("clips").GetInt32() == pack.Count,
                "BorderRider manifest records the actual pack checksum and clip count");
        }
        string masters = Path.GetFullPath(Path.Combine(units, "..", "..", "art", "border_rider", "audio"));
        if (!Directory.Exists(masters) || Directory.GetFiles(masters, "BorderRider_*.wav").Length == 0)
        {
            Console.WriteLine("INFO BorderRider WAV masters absent beside this build source.");
            return;
        }
        bool identical = Directory.GetFiles(masters, "BorderRider_*.wav").Length == pack.Count;
        foreach (string name in pack.Names)
        {
            string path = Path.Combine(masters, name);
            if (!File.Exists(path)) { identical = false; continue; }
            var wav = ReadWav(path);
            BorderRiderVoicePack.Entry entry = pack.Get(name);
            identical &= wav.Rate == entry.Rate && wav.Channels == entry.Channels && wav.Bits == 16 &&
                entry.Samples == wav.Pcm.Length / 2 && pack.DecodePcm(name).AsSpan().SequenceEqual(wav.Pcm);
        }
        report(identical, "BorderRider runtime decoder reproduces all WAV masters byte for byte, including recruitment");
    }

    private static (int Rate, int Channels, int Bits, byte[] Pcm) ReadWav(string path)
    {
        using var input = new BinaryReader(File.OpenRead(path));
        if (Encoding.ASCII.GetString(input.ReadBytes(4)) != "RIFF") throw new InvalidDataException(path);
        input.ReadInt32();
        if (Encoding.ASCII.GetString(input.ReadBytes(4)) != "WAVE") throw new InvalidDataException(path);
        int rate = 0, channels = 0, bits = 0;
        while (input.BaseStream.Position < input.BaseStream.Length)
        {
            string id = Encoding.ASCII.GetString(input.ReadBytes(4));
            int size = input.ReadInt32();
            long end = input.BaseStream.Position + size;
            if (id == "fmt ")
            {
                if (input.ReadInt16() != 1) throw new InvalidDataException("PCM required");
                channels = input.ReadInt16(); rate = input.ReadInt32();
                input.ReadInt32(); input.ReadInt16(); bits = input.ReadInt16();
            }
            else if (id == "data") return (rate, channels, bits, input.ReadBytes(size));
            input.BaseStream.Position = end + (size & 1);
        }
        throw new InvalidDataException("No PCM data");
    }

    private static bool Rejects(byte[] raw)
    {
        try { BorderRiderVoicePack.Parse(raw); return false; }
        catch (InvalidDataException) { return true; }
    }
}


