using System;

namespace ByzantineUnits
{
    /// <summary>
    /// The Icon Bearer's aura (the author: "make the Icon Bearer's Aura make troops more resistant to
    /// Fire and Arrows, and give them a fairly large radious"; DESIGN.md at 92fcf88; the numbers are
    /// the lead's). Every unit of an Icon Bearer's owner inside the radius, the Icon Bearers included,
    /// takes less damage from arrows and from fire: once, however many Icon Bearers are in range.
    /// Each value is one named constant, so the author can tune it. No Unity or Script Extender
    /// types, so the offline checks run the same code.
    /// </summary>
    public static class AuraRule
    {
        /// <summary>
        /// 11 local tiles: the Fire Thrower's own attack range, gProjectileAttackRangeTiles[0x22] = 11
        /// (RVA 0x2DA978), which the native range check FUN_18019b630 tests as a circle
        /// (DEC:233931-233947). The stock Healer heals within 4 tiles (FUN_18018de10, DEC:225243);
        /// his widest search, on Aggressive stance, is 10 tiles (DEC:225196-225203).
        /// </summary>
        public const int RadiusTiles = 11;

        /// <summary>One local tile is 8 fine world units (the Script Extender's UnmanagedVector2Extensions).</summary>
        public const int FinePerTile = 8;

        public const int RadiusFine = RadiusTiles * FinePerTile;

        /// <summary>Damage taken inside the aura, in percent of the hit: 30% less.</summary>
        public const int ArrowDamagePercent = 70, FireDamagePercent = 70;

        /// <summary>
        /// Crossbow bolts are not arrows (the author said arrows). true lowers bolts by the arrow
        /// percentage too. Not a const, so code that tests it compiles without unreachable branches.
        /// </summary>
        public static readonly bool CrossbowBolts = false;

        // Live projectile types (the Script Extender's ProjectileType, after the native spawn
        // function FUN_18009b2b0 remaps the requested type).
        /// <summary>A bow's arrow at a unit: Archer (DEC:183370), Arabian Bow (204441), Horse Archer
        /// (217044), Heavy Camel (227621), Hunter (176053). Lit arrows are this type too.</summary>
        public const int ArcherArrow = 0x01;
        /// <summary>The same bow shooters at a spot rather than a unit (UnkMissile24; DEC:183764,
        /// 204747, 217010, 227587). It can still hit units there.</summary>
        public const int BowMissile = 0x18;
        /// <summary>Crossbowman at a unit (DEC:184926) and at a spot (Brazier2, DEC:184895).</summary>
        public const int CrossbowBolt = 0x07, BoltMissile = 0x19;
        /// <summary>Ballista bolts. The fire ballista's bolt is this type with the word at +0xE4
        /// (GameProjectile.N0000545F) set to 1; it deals 2/3 of a ballista hit (DEC:228136-228138).</summary>
        public const int BallistaBolt = 0x14;
        /// <summary>Other fire projectiles: the Engineer's boiling oil (EngineerLava), a fire object
        /// (StaticFire), burning-building embers (RockChipsFire1), the Fire Thrower's pot at a spot
        /// (GrenadierGrenade) and the requested fire-ballista type (ArabBallistaBolt, remapped to 0x14
        /// before it flies). Whether each ever reaches the damage event is [unverified]; a fire object
        /// never does (FUN_180192750 returns first for types 9 and 0x22).</summary>
        public const int EngineerLava = 0x08, StaticFire = 0x09, RockChipsFire = 0x20,
            GrenadierGrenade = 0x24, ArabBallistaBolt = 0x25;

        /// <summary>The circle test on fine world positions, height ignored, as the native range check.</summary>
        public static bool InRange(int dx, int dy) =>
            (long)dx * dx + (long)dy * dy <= (long)RadiusFine * RadiusFine;

        /// <summary>
        /// Whether a unit of this owner at this fine position is inside any of these auras: only
        /// Icon Bearers of the same owner count, and any number of them counts once.
        /// </summary>
        public static bool Covers(AuraSource[] sources, int owner, int x, int y)
        {
            if (sources == null) return false;
            for (int i = 0; i < sources.Length; i++)
                if (sources[i].Owner == owner && InRange(x - sources[i].X, y - sources[i].Y)) return true;
            return false;
        }

        /// <summary>A positive hit scaled to the given percent, rounded to nearest and never below 1:
        /// resistant, not immune. A hit of 0 or less stays as it is.</summary>
        public static int Scale(int damage, int percent)
        {
            if (damage <= 0) return damage;
            long scaled = ((long)damage * percent + 50) / 100;
            return (int)Math.Max(1L, Math.Min(damage, scaled));
        }

        /// <summary>What a projectile hit is to the aura; fireBallistaWord is the low word at +0xE4.</summary>
        public static AuraHit Classify(int projectileType, int fireBallistaWord)
        {
            switch (projectileType)
            {
                case ArcherArrow:
                case BowMissile:
                    return AuraHit.Arrow;
                case CrossbowBolt:
                case BoltMissile:
                    return AuraHit.Bolt;
                case BallistaBolt:
                    return fireBallistaWord == 1 ? AuraHit.Fire : AuraHit.None;
                case EngineerLava:
                case StaticFire:
                case RockChipsFire:
                case GrenadierGrenade:
                case ArabBallistaBolt:
                    return AuraHit.Fire;
                default:
                    return AuraHit.None;
            }
        }

        /// <summary>The percent of the hit a unit inside the aura takes; 100 = unchanged.</summary>
        public static int PercentFor(AuraHit hit)
        {
            switch (hit)
            {
                case AuraHit.Arrow: return ArrowDamagePercent;
                case AuraHit.Bolt: return CrossbowBolts ? ArrowDamagePercent : 100;
                case AuraHit.Fire: return FireDamagePercent;
                default: return 100;
            }
        }
    }

    public enum AuraHit { None, Arrow, Bolt, Fire }

    /// <summary>One Icon Bearer's aura on the map: his owner (the native WORD) and fine world position.</summary>
    public readonly struct AuraSource
    {
        public AuraSource(int owner, int x, int y) { Owner = owner; X = x; Y = y; }
        public int Owner { get; }
        public int X { get; }
        public int Y { get; }
    }
}
