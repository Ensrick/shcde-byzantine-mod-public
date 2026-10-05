using ByzantineCombatAudio;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using System.Security.Cryptography;
using System.Text.Json;

internal static class SwordImpactChecks
{
    private static void Check(bool value, string message) { if (!value) throw new Exception(message); }

    internal static void Run(string bankPath, string manifestPath, MetadataReader game)
    {
        // Ranged pain policy is unchanged from 0.1.6; keep its classification covered.
        var wood = new HashSet<short> { 39, 40, 41, 58, 59, 61, 77 };
        for (short type = 1; type <= 90; type++)
        {
            Check(RangedHurtPolicy.IsVocal(type, 1, 0, 1) == (!wood.Contains(type) && type != 55), "ranged native classification " + type);
            Check(!RangedHurtPolicy.IsVocal(type, 0, 0, 1), "fatal ranged damage untouched " + type);
            Check(!RangedHurtPolicy.IsVocal(type, 100, 1, 1), "special projectile reaction untouched " + type);
        }
        Check(!RangedHurtPolicy.IsVocal(60, 100, 0, 0) && !RangedHurtPolicy.IsVocal(60, 100, 0, -1), "uncrewed portable shield silent");

        // Exactly the sixteen clips of native banks 65/66, all present in the installed game's string table.
        var strings = new HashSet<string>();
        for (var h = MetadataTokens.UserStringHandle(1); !h.IsNil; h = game.GetNextHandle(h)) strings.Add(game.GetUserString(h));
        Check(SwordImpactPolicy.NativeImpactNames.Length == 16 && SwordImpactPolicy.NativeImpactNames.Distinct().Count() == 16, "sixteen distinct sword impact clips");
        foreach (string name in SwordImpactPolicy.NativeImpactNames)
        {
            Check(strings.Contains("fx\\" + name), "native bank entry exists in installed Assembly-CSharp: " + name);
            Check(SwordImpactPolicy.IsImpact(name) && SwordImpactPolicy.IsImpact("FX\\" + name.ToUpperInvariant() + ".wav"), "impact name normalization " + name);
        }
        foreach (string name in new[] { "swish1", "swish13", "swdth_02", "hit_18", "woodrollover7", "Shieldrollover", "axehit", "armourhit_01",
            "bowtwang 22k", "arrowhit4", "Byzantine sword shield hit 1", "swclang", "swclang10", "", null })
            Check(!SwordImpactPolicy.IsImpact(name), "unrelated sound left native: " + name);
        foreach (string name in SwordImpactPolicy.NativeImpactNames) Check(!BowShotPolicy.IsRelease(name, true), "bow and sword scopes disjoint " + name);

        // Configured share, complete custom bags and no adjacent custom repeat.
        foreach (int percent in new[] { 0, 25, 50, 100 })
        {
            var selector = new SwordImpactSelector(7, percent, 20261005 + percent);
            int custom = 0, previous = -1, adjacent = 0;
            var bag = new List<int>();
            for (int i = 0; i < 1000000; i++)
            {
                int choice = selector.Next();
                if (choice < 0) continue;
                Check(choice < 7, "custom index bound");
                custom++; if (choice == previous) adjacent++; previous = choice;
                bag.Add(choice);
                if (bag.Count == 7) { Check(bag.Distinct().Count() == 7, "complete seven-clip bag"); bag.Clear(); }
            }
            double share = custom / 1000000.0 * 100;
            Check(Math.Abs(share - percent) < 0.5, $"custom share {share:0.00}% for {percent}%");
            Check(adjacent == 0, "no adjacent custom repeat at " + percent + "%");
        }
        bool threw = false;
        try { new SwordImpactSelector(7, 101, 1); } catch (ArgumentOutOfRangeException) { threw = true; }
        Check(threw, "percent bound");

        // Production shield pack: the seven author-supplied single strikes.
        var bank = ShieldHitPack.Read(bankPath);
        using var manifest = JsonDocument.Parse(File.ReadAllText(manifestPath));
        var meta = manifest.RootElement;
        string Sha(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        Check(bank.Length == 7 && meta.GetProperty("clips").GetArrayLength() == 7, "seven shield sources");
        byte[] packed = File.ReadAllBytes(bankPath);
        Check(Sha(packed) == meta.GetProperty("pack_sha256").GetString(), "shield pack manifest identity");
        var unique = new HashSet<string>();
        for (int i = 0; i < bank.Length; i++)
        {
            byte[] pcm = new byte[bank[i].Samples.Length * 2]; Buffer.BlockCopy(bank[i].Samples, 0, pcm, 0, pcm.Length);
            var entry = meta.GetProperty("clips")[i];
            Check(entry.GetProperty("detected_strikes").GetInt32() == 1 && bank[i].Rate == 48000 &&
                bank[i].Samples.Length == entry.GetProperty("samples").GetInt32() && Sha(pcm) == entry.GetProperty("pcm_sha256").GetString(), "shield source/PCM identity");
            Check(bank[i].Samples[0] == 0 && bank[i].Samples.Last() == 0 && bank[i].Samples.Max(x => Math.Abs((int)x)) <= 20675, "shield fade and peak ceiling");
            Check(bank[i].Samples.Length <= 48000 * 0.5, "shield hit no longer than half a second");
            unique.Add(Sha(pcm));
        }
        Check(unique.Count == 7, "seven distinct shield PCMs");
        string temp = Path.GetTempFileName();
        try
        {
            var wrongRate = (byte[])packed.Clone(); BitConverter.GetBytes(44100).CopyTo(wrongRate, 12);
            var huge = (byte[])packed.Clone(); BitConverter.GetBytes(int.MaxValue).CopyTo(huge, 16);
            foreach (var bytes in new[] { packed.Take(7).ToArray(), packed.Take(packed.Length - 1).ToArray(), packed.Concat(new byte[] { 0 }).ToArray(), wrongRate, huge })
            {
                File.WriteAllBytes(temp, bytes); bool rejected = false;
                try { ShieldHitPack.Read(temp); } catch (Exception ex) when (ex is IOException || ex is InvalidDataException) { rejected = true; }
                Check(rejected, "malformed shield bank rejected");
            }
        }
        finally { File.Delete(temp); }
        Console.WriteLine("PASS: ranged pain classification; 16 native sword-impact clips (banks 65/66) found in the installed game, everything else left native; " +
            "custom share within 0.5% at 0/25/50/100% over 1,000,000 impacts each, complete bags, no adjacent repeats; seven distinct production shield PCMs; malformed-pack rejection.");
    }
}
