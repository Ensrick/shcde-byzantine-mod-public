using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using ByzantineUnits;
using ByzantineFlamePrototype;

internal static class FireStreamChecks
{
    internal static void Check(string game, string units, Action<bool, string> report)
    {
        bool Hit(double x, double y, int age = 30, double stop = 56, double bottom = 0) =>
            FireStreamRule.Hits(x, y, bottom, 100, 100, 30, 1, 0, 0, stop, age);
        report(FireStreamRule.RangeFine == 56 && FireStreamRule.RangeTiles == 7,
            "Fire stream: 7 tiles / 56 native fine units, separate from the carrier range table");
        report(!Hit(148, 100, 0) && Hit(148, 100) && !Hit(148, 100, 46),
            "Fire stream: flame front travels; its tail clears a victim after emission ends");
        report(Hit(148, 103) && !Hit(148, 124) && !Hit(99, 100),
            "Fire stream: hits its widening line, rejects beside/behind the source");
        report(!Hit(148, 100, stop: 40) && Hit(132, 100, stop: 40),
            "Fire stream: obstruction stops contacts behind it, keeps contacts before it");
        report(!Hit(148, 100, bottom: 80) && !Hit(148, 100, bottom: -80),
            "Fire stream: a level shot cannot damage a wall-top unit or one far below it");
        report(FireStreamRule.Hits(148, 100, 80, 100, 100, 30, 1, 0, 2, 56, 30),
            "Fire stream: elevated aim reaches a victim's body at the matching height");
        int ignition = Enumerable.Range(1, 10000).Count(i => FireStreamRule.Ignites(17, 1234, i));
        report(ignition >= 1700 && ignition <= 2300 && Enumerable.Range(1, 1000).All(i =>
            FireStreamRule.Ignites(17, 1234, i) == FireStreamRule.Ignites(17, 1234, i)),
            "Fire stream: deterministic per-burst/per-cell ignition about 20%, no repeated frame rolls");
        report(AuraRule.Scale(600, FireStreamRule.DamageTakenPercent) == 60 &&
            AuraRule.Scale(AuraRule.Scale(600, FireStreamRule.DamageTakenPercent), 70) == 42,
            "Fire stream: Siphoner takes 10% fire damage, composing with Icon Bearer resistance");
        report(Enumerable.Range(30, 10000).All(age => FireStreamRule.Hits(148, 100, 0,
            100, 100, 30, 1, 0, 0, 56, age, int.MaxValue)) && !FireStreamRule.Finished(10000, int.MaxValue),
            "Fire stream: sustained contact has no burst gaps and continuous lifetime does not overflow");
        report(FireStreamRule.Hits(148, 100, 0, 100, 100, 30, 1, 0, 0, 56, 1010, 1000) &&
            !FireStreamRule.Hits(148, 100, 0, 100, 100, 30, 1, 0, 0, 56, 1030, 1000) &&
            FireStreamRule.Finished(1030, 1000), "Fire stream: stop advances the tail and ends it after 30 ticks");
        report(FireStreamRule.PulseTicks == 4 && FireStreamRule.DamagePerPulse * 40.0 / FireStreamRule.PulseTicks == 8340 &&
            FireStreamRule.DamagePerPulse * 11 < 10000 && FireStreamRule.DamagePerPulse * 12 >= 10000,
            "Fire stream: 0.1s contacts; 10000-HP Spearman survives eleven and dies on twelve, about 1.2s exposure");
        report(Enumerable.Range(1, 100).All(global => Enumerable.Range(0, 1000).Count(window =>
            FireStreamRule.IgnitionWindowEnabled(global, window)) == 500),
            "Fire stream: exactly half the original-cadence ignition windows, for every sampled unit identity");
        var samples = new System.Collections.Generic.List<FlameParticle>();
        var profile = new FlameProfile { BurstTicks = int.MaxValue, Speed = 9.65 };
        bool bounded = new[] { 30, 600, 10000, 60000 }.All(age =>
        {
            FlamePlan.Sample(profile, age, 1, 0, samples);
            return samples.Count == 30 && samples.All(p => p.Age >= 0 && p.Age < 30 && p.Sprite >= 0 && p.Sprite < 32);
        });
        report(bounded, "Fire stream: long-running visual emits every tick with only 30 live particles, no growing pool");
        profile.BurstTicks = 1000;
        FlamePlan.Sample(profile, 1030, 1, 0, samples);
        report(samples.Count == 0, "Fire stream: visual particles all expire after continuous emission stops");

        report(FireStreamRule.ContactDamage(0, true, 75) == 75 &&
            FireStreamRule.ContactDamage(100, true, 75) == 75 &&
            FireStreamRule.ContactDamage(0, false, 75) == 0 &&
            FireStreamRule.ContactDamage(100, false, 75) == 100 &&
            FireStreamRule.ContactDamage(100, true, 0) == 100,
            "Fire stream: exact contact overrides a zero native table value; unscoped burns remain native");
        report(Math.Abs(FireStreamRule.SpriteScale - .9) < .000001 && FireStreamRule.RangeFine == 7 * 8,
            "Fire stream: 10% smaller sprite bounds and seven-tile contact range");
        string melee = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerMelee.cs"));
        // The deferred loader (startup-art L6) builds the sprites now; it carries the Fire Siphoner scale.
        string loader = File.ReadAllText(Path.Combine(units, "..", "startup-art-20261012", "UnitsLoader.cs"));
        string flames = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerFlames.cs"));
        report(loader.Contains("PixelsPerUnit = entry.PixelsPerUnit / (variant.Key == \"byzantine:fire_siphoner\" ? 0.9f : 1f)") &&
            flames.Contains("Speed = 40.0 / FireStreamRule.TravelTicks") && flames.Contains("Combat.TryGetAim(") &&
            flames.Split(new[] {"* FireStreamRule.SpriteScale"}, StringSplitOptions.None).Length == 3,
            "Fire stream: exact identity scale adjusts every sprite and both nozzle coordinates; flame travel also shorter");
        report(melee.Contains("unit.N0000005B = 1;") && melee.Contains("unit.r_AIState == 106 || unit.r_AIState == 107") &&
            melee.Contains("placement.IsLiveFireSiphoner(i + 1") &&
            !melee.Contains("OnUnitTakeMeleeDamage") && !melee.Contains("OnMelee") &&
            !melee.Contains("SoundDelegate") && !melee.Contains("GetDelegateForFunctionPointer") &&
            !melee.Contains("soundManager") && !melee.Contains("sound("),
            "Fire Siphoner: exact visual cadence retained; custom attack sound producer and damage subscriptions removed");

        string combat = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerCombat.cs"));
        string hook = File.ReadAllText(Path.Combine(units, "src", "FireDamageHook.cs"));
        string range = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerRange.cs"));
        report(combat.Contains("EventHookPhase.Pre") && combat.Contains("args.SkipOriginalFunction = true;") &&
            combat.Contains("(int)args.ProjectileType != 0x22 && (int)args.ProjectileType != 0x24") &&
            combat.Contains("variant.Key != FireSiphonerFlames.Key") && combat.Contains("!GameNetworkAPI.IsMultiplayerGame()"),
            "Fire stream: replaces both unit/ground grenades only for exact live identities in singleplayer");
        report(hook.Contains("finally { streamVictim = oldVictim; streamGlobal = oldGlobal; streamAmount = oldAmount;") &&
            hook.Contains("unit->r_GlobalId == (uint)streamGlobal") && combat.Contains("burns.ApplyStreamBurn(") &&
            !combat.Contains("r_Hitpoints ="), "Fire stream: scoped exact victim uses native burn routine, never manual health writes");
        report(combat.Contains("b.GroundChecked.Add(tile)") && combat.Contains("obstruction > ground || gap < 0 || gap > 35") &&
            combat.Contains("b.Fires < FireStreamRule.MaxIgnitions") && combat.Contains("int id = i + 1;"),
            "Fire stream: ground-fire cap, support-height check and native span-to-ID mapping");
        report(combat.Contains("source->r_RangedAttackTargetUnitId != b.Target") &&
            combat.Contains("target->r_GlobalId != b.TargetGlobal") && combat.Contains("state != 6 || !KeepFiring(") &&
            combat.Contains("source->r_AnimationTimer = FireStreamRule.RecoveryCounter;") &&
            combat.Contains("b.GroundWindow != window") && combat.Contains("FireStreamRule.IgnitionWindowEnabled(b.Global, window)"),
            "Fire stream: held channel validates target identity/order, exits into recovery, and gates ignition by time");
        report(range.Contains("private delegate int RangeDelegate") && range.Contains("Registers = X64SmartCPUContextRegs.Volatile") &&
            range.Contains("registers->RAX = FireStreamRule.RangeTiles;") && range.Contains("return range.Original(manager, source, target);") &&
            !range.Contains("SetAttackRange"), "Fire stream: 32-bit native EAX range ABI, exact search/distance hooks, vanilla range remains untouched");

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
        Pin(range, "SearchEntrySha256", 0x18E9A0, 64); Pin(range, "PlanSha256", 0x196280, 64);
        Pin(range, "ReadySha256", 0x171049, 32);
        Pin(combat, "FiringSequenceSha256", 0x330820, 33);
        byte[] sequence = native.AsSpan(Offset(0x330820), 33).ToArray();
        var sockets = File.ReadAllLines(Path.Combine(units, "assets", "fire_siphoner_sockets.tsv"))
            .Where(l => l.Length > 0 && l[0] != '#').Select(l => l.Split('\t')).Where(f => f[1] == "0")
            .ToDictionary(f => int.Parse(f[0]), f => f[6] == "1");
        report(sequence[FireStreamRule.HoldCounter] == 20 && sequence[FireStreamRule.HoldCounter + 1] == 21 &&
            sequence[FireStreamRule.RecoveryCounter + 1] == 25 &&
            new[] { 384, 2856, 3112 }.All(bank => new[] { 19, 20 }.All(phase =>
                Enumerable.Range(0, 8).All(facing => sockets[bank + phase * 8 + facing]))) &&
            new[] { 384, 2856, 3112 }.All(bank => Enumerable.Range(0, 8).All(facing => !sockets[bank + 24 * 8 + facing])),
            "Fire stream: native hold stays within all eight facings/three held aim banks; recovery enters the first lowering pose");
    }
}
