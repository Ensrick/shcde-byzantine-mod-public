using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using ByzantineUnits;

internal static class FireStreamChecks
{
    internal static void Check(string game, string units, Action<bool, string> report)
    {
        bool Hit(double x, double y, int age = 24, double stop = 112, double bottom = 0) =>
            FireStreamRule.Hits(x, y, bottom, 100, 100, 30, 1, 0, 0, stop, age);
        report(FireStreamRule.RangeFine == 112 && FireStreamRule.RangeTiles == 14,
            "Fire stream: 14 tiles / 112 native fine units, separate from the carrier range table");
        report(!Hit(180, 100, 0) && Hit(180, 100) && !Hit(180, 100, 46),
            "Fire stream: flame front travels; its tail clears a victim after emission ends");
        report(Hit(180, 103) && !Hit(180, 116) && !Hit(99, 100),
            "Fire stream: hits its widening line, rejects beside/behind the source");
        report(!Hit(180, 100, stop: 70) && Hit(160, 100, stop: 70),
            "Fire stream: obstruction stops contacts behind it, keeps contacts before it");
        report(!Hit(180, 100, bottom: 80) && !Hit(180, 100, bottom: -80),
            "Fire stream: a level shot cannot damage a wall-top unit or one far below it");
        report(FireStreamRule.Hits(180, 100, 80, 100, 100, 30, 1, 0, 1, 112, 24),
            "Fire stream: elevated aim reaches a victim's body at the matching height");
        int ignition = Enumerable.Range(1, 10000).Count(i => FireStreamRule.Ignites(17, 1234, i));
        report(ignition >= 1700 && ignition <= 2300 && Enumerable.Range(1, 1000).All(i =>
            FireStreamRule.Ignites(17, 1234, i) == FireStreamRule.Ignites(17, 1234, i)),
            "Fire stream: deterministic per-burst/per-cell ignition about 20%, no repeated frame rolls");
        report(AuraRule.Scale(600, FireStreamRule.DamageTakenPercent) == 150 &&
            AuraRule.Scale(AuraRule.Scale(600, FireStreamRule.DamageTakenPercent), 70) == 105,
            "Fire stream: Siphoner takes 25% fire damage, composing with Icon Bearer resistance");

        string combat = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerCombat.cs"));
        string hook = File.ReadAllText(Path.Combine(units, "src", "FireDamageHook.cs"));
        string range = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerRange.cs"));
        report(combat.Contains("EventHookPhase.Pre") && combat.Contains("args.SkipOriginalFunction = true;") &&
            combat.Contains("(int)args.ProjectileType != 0x22 && (int)args.ProjectileType != 0x24") &&
            combat.Contains("variant.Key != FireSiphonerFlames.Key") && combat.Contains("!GameNetworkAPI.IsMultiplayerGame()"),
            "Fire stream: replaces both unit/ground grenades only for exact live identities in singleplayer");
        report(hook.Contains("finally { streamVictim = oldVictim; streamGlobal = oldGlobal; streamAmount = oldAmount; }") &&
            hook.Contains("unit->r_GlobalId == (uint)streamGlobal") && combat.Contains("burns.ApplyStreamBurn(") &&
            !combat.Contains("r_Hitpoints ="), "Fire stream: scoped exact victim uses native burn routine, never manual health writes");
        report(combat.Contains("b.GroundChecked.Add(tile)") && combat.Contains("obstruction > ground || gap < 0 || gap > 35") &&
            combat.Contains("b.Fires < FireStreamRule.MaxIgnitions") && combat.Contains("int id = i + 1;"),
            "Fire stream: ground-fire cap, support-height check and native span-to-ID mapping");
        report(range.Contains("private delegate byte RangeDelegate") && range.Contains("Registers = X64SmartCPUContextRegs.Volatile") &&
            range.Contains("registers->RAX = FireStreamRule.RangeTiles;") && range.Contains("return range.Original(manager, source, target);") &&
            !range.Contains("SetAttackRange"), "Fire stream: one-byte native bool ABI, exact search/distance hooks, vanilla range remains untouched");

        byte[] native = File.ReadAllBytes(Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll"));
        int pe = BitConverter.ToInt32(native, 0x3c), count = BitConverter.ToUInt16(native, pe + 6), optional = BitConverter.ToUInt16(native, pe + 20);
        int Offset(int rva)
        {
            for (int i = 0; i < count; i++)
            {
                int at = pe + 24 + optional + i * 40, va = BitConverter.ToInt32(native, at + 12), size = BitConverter.ToInt32(native, at + 16);
                if (rva >= va && rva < va + size) return BitConverter.ToInt32(native, at + 20) + rva - va;
            }
            throw new InvalidDataException("Native RVA outside file sections.");
        }
        void Pin(string source, string constant, int rva, int bytes)
        {
            string sha = Regex.Match(source, constant + " = \"([a-f0-9]{64})\"").Groups[1].Value;
            string actual = Convert.ToHexString(SHA256.HashData(native.AsSpan(Offset(rva), bytes))).ToLowerInvariant();
            report(sha == actual, "Fire stream: installed native code matches " + constant + " at 0x" + rva.ToString("X"));
        }
        Pin(combat, "HeightSha256", 0x6B990, 64); Pin(combat, "IgniteSha256", 0x9C120, 64);
        Pin(range, "SearchSha256", 0x18EB2F, 16); Pin(range, "RangeSha256", 0x19B630, 64);
    }
}
