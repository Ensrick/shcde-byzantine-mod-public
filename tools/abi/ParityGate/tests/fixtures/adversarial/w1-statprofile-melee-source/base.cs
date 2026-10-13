using System;
using System.Collections.Generic;
using System.Linq;

namespace ByzantineStats
{
    internal enum eChimps
    {
        CHIMP_TYPE_ARCHER = 22,
        CHIMP_TYPE_SPEARMAN = 23,
        CHIMP_TYPE_PIKEMAN = 24,
        CHIMP_TYPE_MACEMAN = 25,
        CHIMP_TYPE_KNIGHT = 27,
        CHIMP_TYPE_ARAB_SWORDSMAN = 60,
    }

    // Same constructor and table shape as runtime/shared/ExactUnitStatsRuntime.cs StatProfile (W1, A4).
    internal sealed class StatProfile
    {
        internal readonly string Key;
        internal readonly eChimps Carrier;
        internal readonly int NativeHp, Hp;
        internal readonly int NativeArrow, Arrow, NativeBolt, Bolt;
        internal readonly int NativeLight, Light, NativeHeavy, Heavy;
        internal readonly int NativeSpeed, Speed;
        internal readonly eChimps? MeleeSource;
        internal readonly bool UseLiveProjectileRows;
        internal readonly IReadOnlyDictionary<eChimps, (int Numerator, int Denominator)> MeleeOverrides;

        private StatProfile(string key, eChimps carrier, int nativeHp, int hp,
            int nativeArrow, int arrow, int nativeBolt, int bolt,
            int nativeLight, int light, int nativeHeavy, int heavy,
            int nativeSpeed, int speed, eChimps? meleeSource = null,
            bool useLiveProjectileRows = true,
            IReadOnlyDictionary<eChimps, (int Numerator, int Denominator)> meleeOverrides = null)
        {
            Key = key; Carrier = carrier; NativeHp = nativeHp; Hp = hp;
            NativeArrow = nativeArrow; Arrow = arrow; NativeBolt = nativeBolt; Bolt = bolt;
            NativeLight = nativeLight; Light = light; NativeHeavy = nativeHeavy; Heavy = heavy;
            NativeSpeed = nativeSpeed; Speed = speed;
            MeleeSource = meleeSource;
            UseLiveProjectileRows = useLiveProjectileRows;
            MeleeOverrides = meleeOverrides;
        }

        private static readonly Dictionary<string, StatProfile> Profiles = new[]
        {
            new StatProfile("byzantine:hoplite", eChimps.CHIMP_TYPE_PIKEMAN,
                50000, 20000, 1000, 1100, 3000, 1450, 20, 20, 20, 20, 2, 2,
                eChimps.CHIMP_TYPE_SPEARMAN, useLiveProjectileRows: true),
            new StatProfile("byzantine:sentinel", eChimps.CHIMP_TYPE_ARCHER,
                10000, 18000, 2000, 1500, 15000, 4500, 10, 22, 10, 15, 1, 2),
            new StatProfile("byzantine:vanguard", eChimps.CHIMP_TYPE_MACEMAN,
                15000, 19200, 2500, 350, 12000, 8500, 100, 90, 50, 45, 1, 2,
                eChimps.CHIMP_TYPE_ARAB_SWORDSMAN,
                meleeOverrides: new Dictionary<eChimps, (int, int)>
                {
                    [eChimps.CHIMP_TYPE_ARAB_SWORDSMAN] = (100, 100),
                }),
        }.ToDictionary(p => p.Key, StringComparer.Ordinal);

        internal static bool TryGet(string key, out StatProfile profile)
        {
            profile = null;
            return key != null && Profiles.TryGetValue(key, out profile);
        }
    }

    public static class Probe
    {
        public static string Describe(string key) => StatProfile.TryGet(key, out var p) ? p.Carrier + " hp=" + p.Hp : "none";
    }
}
