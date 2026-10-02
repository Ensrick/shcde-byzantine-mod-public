using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ByzantineUnits;

internal static class CataphractVoiceChecks
{
    internal static void Check(string game, string units, string artRoot, string layout, Action<bool, string> report)
    {
        string voices = File.ReadAllText(Path.Combine(units, "src", "CataphractVoices.cs"));
        string plugin = File.ReadAllText(Path.Combine(units, "src", "UnitsPlugin.cs"));
        string placement = File.ReadAllText(Path.Combine(units, "src", "UnitPlacement.cs"));
        report(voices.Contains("if (GameNetworkAPI.IsMultiplayerGame() ||") &&
               voices.Contains("UnitVariant variant = placement.LiveLocalVariant(unitId);") &&
               voices.Contains("return variant != null && variant.Key == CataphractKey ? clip : null;") &&
               plugin.Contains("if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == \"byzantine:cataphract\"))") &&
               plugin.Contains("CataphractVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));"),
            "Cataphract speech uses exact live local identity in single player and registers only with its live atlas");
        report(voices.Contains("!route.placement.IsLocalVoiceRecruitmentIdentity(item.Unit, item.Global, CataphractKey, item.Paid)") &&
               voices.Contains("route.pending.Clear();") && voices.Contains("TotalSeconds < 1.25") &&
               plugin.Contains("CataphractVoices.Tick();") &&
               placement.Contains("CataphractVoices.QueueRecruitment(unitId, globalId, variant, true);") &&
               placement.Contains("CataphractVoices.QueueRecruitment(id, global, variant, false);") &&
               placement.Contains("CataphractVoices.ClearPendingRecruitment();"),
            "Cataphract recruitment uses verified paid/editor identity, main-thread recheck, cooldown and unload cleanup");
        string troops = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "StreamingAssets", "EnglishSpeech", "Troops");
        if (Directory.Exists(troops))
        {
            string[] native = Directory.GetFiles(troops, "Knight_*.wav").Select(Path.GetFileName).ToArray();
            report(native.Length == 19 && native.OrderBy(n => n, StringComparer.Ordinal).SequenceEqual(
                CataphractVoiceNames.Native.OrderBy(n => n, StringComparer.Ordinal)),
                "Cataphract voice table covers all 19 installed Knight files, preserving spelling");
            bool maps = native.All(n => new[] { n, @"fx\speech\" + n.ToLowerInvariant(), "fx/speech/" + n.ToUpperInvariant() }
                .All(path => CataphractVoiceNames.TryMapNative(path, out string clip) &&
                    clip == "Cataphract_" + n.Substring("Knight_".Length)));
            report(maps, "Every Knight speech path maps to its matching Cataphract recording in either case and slash style");
        }
        report(new[] { "Sword_s1.wav", "Pike_S1.wav", "Knight_s7.wav", "Knight_s1.wav.bak",
                      "Cataphract_Recruit1.wav", "Cataphract_s1.wav", "", null }
            .All(n => !CataphractVoiceNames.TryMapNative(n, out _)),
            "Unknown Knight entries, stock other-unit families and recruitment never enter the Cataphract native mapping");

        string dat = layout == "installed" ? Path.Combine(artRoot, "..", "CataphractVoices.dat")
            : Path.Combine(artRoot, "audio", "CataphractVoices.dat");
        if (!File.Exists(dat)) { Console.WriteLine("INFO Cataphract voice pack not built/installed; Knight speech remains."); return; }
        byte[] raw = File.ReadAllBytes(dat);
        CataphractVoicePack pack;
        try { pack = CataphractVoicePack.Parse(raw); }
        catch (Exception ex) { report(false, "Cataphract voice pack rejected: " + ex.Message); return; }
        report(CataphractVoiceNames.Required.All(pack.Contains) && pack.Count == 19 + (pack.Contains(CataphractVoiceNames.Recruit) ? 1 : 0),
            "Cataphract pack loads with the production parser and contains every required clip");
        byte[] badMagic = (byte[])raw.Clone();
        Encoding.ASCII.GetBytes("VRNGVOX1").CopyTo(badMagic, 0);
        byte[] badCount = (byte[])raw.Clone();
        BitConverter.GetBytes(18).CopyTo(badCount, 8);
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
            Rejects(badMagic) && Rejects(badCount),
            "Cataphract production parser rejects truncated data, trailing bytes, wrong-unit packs and missing clips");
        if (layout == "source")
        {
            using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.ChangeExtension(dat, ".json")));
            report(manifest.RootElement.GetProperty("containerSHA256").GetString() ==
                Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant() &&
                manifest.RootElement.GetProperty("clips").GetInt32() == pack.Count,
                "Cataphract manifest records the actual pack checksum and clip count");
        }
        string masters = Path.GetFullPath(Path.Combine(units, "..", "..", "art", "cataphract", "audio"));
        if (!Directory.Exists(masters) || Directory.GetFiles(masters, "Cataphract_*.wav").Length == 0)
        {
            Console.WriteLine("INFO Cataphract WAV masters absent beside this build source.");
            return;
        }
        bool identical = Directory.GetFiles(masters, "Cataphract_*.wav").Length == pack.Count;
        foreach (string name in pack.Names)
        {
            string path = Path.Combine(masters, name);
            if (!File.Exists(path)) { identical = false; continue; }
            var wav = VoiceChecks.ReadWav(path);
            CataphractVoicePack.Entry entry = pack.Get(name);
            identical &= wav.Rate == entry.Rate && wav.Channels == entry.Channels && wav.Bits == 16 &&
                entry.Samples == wav.Pcm.Length / 2 && pack.DecodePcm(name).AsSpan().SequenceEqual(wav.Pcm);
        }
        report(identical, "Cataphract runtime decoder reproduces all WAV masters byte for byte, including recruitment");
    }

    private static bool Rejects(byte[] raw)
    {
        try { CataphractVoicePack.Parse(raw); return false; }
        catch (InvalidDataException) { return true; }
    }
}



