using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ByzantineUnits;

internal static class SentinelVoiceChecks
{
    internal static void Check(string game, string units, string artRoot, string layout, Action<bool, string> report)
    {
        string troops = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "StreamingAssets", "EnglishSpeech", "Troops");
        if (Directory.Exists(troops))
        {
            string[] native = Directory.GetFiles(troops, "Arch_*.wav").Select(Path.GetFileName).ToArray();
            report(native.Length == 24 && native.OrderBy(n => n, StringComparer.Ordinal).SequenceEqual(
                SentinelVoiceNames.Native.OrderBy(n => n, StringComparer.Ordinal)),
                "Sentinel voice table covers all 24 installed Archer files, preserving spelling");
            bool maps = native.All(n => new[] { n, @"fx\speech\" + n.ToLowerInvariant(), "fx/speech/" + n.ToUpperInvariant() }
                .All(path => SentinelVoiceNames.TryMapNative(path, out string clip) &&
                    clip == "Sentinel_" + n.Substring("Arch_".Length)));
            report(maps, "Every Archer speech path maps to its matching Sentinel recording in either case and slash style");
        }
        report(new[] { "Sword_s1.wav", "Pike_S1.wav", "Arch_s7.wav", "Arch_s1.wav.bak",
                      "Sentinel_Recruit1.wav", "Sentinel_s1.wav", "", null }
            .All(n => !SentinelVoiceNames.TryMapNative(n, out _)),
            "Unknown Archer entries, stock other-unit families and recruitment never enter the Sentinel native mapping");

        string dat = layout == "installed" ? Path.Combine(artRoot, "..", "SentinelVoices.dat")
            : Path.Combine(artRoot, "audio", "SentinelVoices.dat");
        if (!File.Exists(dat)) { Console.WriteLine("INFO Sentinel voice pack not built/installed; Archer speech remains."); return; }
        byte[] raw = File.ReadAllBytes(dat);
        SentinelVoicePack pack;
        try { pack = SentinelVoicePack.Parse(raw); }
        catch (Exception ex) { report(false, "Sentinel voice pack rejected: " + ex.Message); return; }
        report(SentinelVoiceNames.Required.All(pack.Contains) && pack.Count == 24 + (pack.Contains(SentinelVoiceNames.Recruit) ? 1 : 0),
            "Sentinel pack loads with the production parser and contains every required clip");
        byte[] badMagic = (byte[])raw.Clone();
        Encoding.ASCII.GetBytes("VRNGVOX1").CopyTo(badMagic, 0);
        byte[] badCount = (byte[])raw.Clone();
        BitConverter.GetBytes(23).CopyTo(badCount, 8);
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
            Rejects(badMagic) && Rejects(badCount),
            "Sentinel production parser rejects truncated data, trailing bytes, wrong-unit packs and missing clips");
        if (layout == "source")
        {
            using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.ChangeExtension(dat, ".json")));
            report(manifest.RootElement.GetProperty("containerSHA256").GetString() ==
                Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant() &&
                manifest.RootElement.GetProperty("clips").GetInt32() == pack.Count,
                "Sentinel manifest records the actual pack checksum and clip count");
        }
        string masters = Path.GetFullPath(Path.Combine(units, "..", "..", "art", "sentinel", "audio"));
        if (!Directory.Exists(masters) || Directory.GetFiles(masters, "Sentinel_*.wav").Length == 0)
        {
            Console.WriteLine("INFO Sentinel WAV masters absent beside this build source.");
            return;
        }
        bool identical = Directory.GetFiles(masters, "Sentinel_*.wav").Length == pack.Count;
        foreach (string name in pack.Names)
        {
            string path = Path.Combine(masters, name);
            if (!File.Exists(path)) { identical = false; continue; }
            var wav = VoiceChecks.ReadWav(path);
            SentinelVoicePack.Entry entry = pack.Get(name);
            identical &= wav.Rate == entry.Rate && wav.Channels == entry.Channels && wav.Bits == 16 &&
                entry.Samples == wav.Pcm.Length / 2 && pack.DecodePcm(name).AsSpan().SequenceEqual(wav.Pcm);
        }
        report(identical, "Sentinel runtime decoder reproduces all WAV masters byte for byte, including recruitment");
    }

    private static bool Rejects(byte[] raw)
    {
        try { SentinelVoicePack.Parse(raw); return false; }
        catch (InvalidDataException) { return true; }
    }
}
