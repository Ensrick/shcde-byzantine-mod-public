using System;
using System.Collections.Generic;

namespace ByzantineStats
{
    internal enum ExactShotKind
    {
        SentinelArrow,
        BorderRiderArrow,
        VanguardJavelin
    }

    internal enum ExactShotTarget
    {
        Other,
        Crossbowman,
        HorseArcher,
        Maceman,
        CamelLancer,
        HeavyCamel,
        Knight
    }

    internal readonly struct ExactShot
    {
        internal readonly int Slot, SourceSlot, ProjectileType;
        internal readonly uint ProjectileGlobal, SourceGlobal;
        internal readonly ExactShotKind Kind;

        internal ExactShot(int slot, uint projectileGlobal, int sourceSlot, uint sourceGlobal,
            int projectileType, ExactShotKind kind)
        {
            Slot = slot;
            ProjectileGlobal = projectileGlobal;
            SourceSlot = sourceSlot;
            SourceGlobal = sourceGlobal;
            ProjectileType = projectileType;
            Kind = kind;
        }
    }

    /// <summary>
    /// Native projectile slots are recycled. A positive source slot alone can never attribute a
    /// hit to a custom unit; the projectile's global ID and its spawn-time exact source global ID
    /// are retained until deletion, replacement or map transition. No game APIs are used here.
    /// </summary>
    internal sealed class ExactShotTracker
    {
        // SE's projectile array has 6,000 entries and reserves slot zero. If delete callbacks
        // are missed, the ledger still has a fixed memory ceiling in a long-running match.
        internal const int MaxProjectileSlot = 5999;
        private readonly Dictionary<int, ExactShot> shots = new Dictionary<int, ExactShot>();

        internal int Count => shots.Count;

        internal void Forget(int slot) => shots.Remove(slot);

        internal bool Contains(int slot) => shots.ContainsKey(slot);

        // Deletion is authoritative for the slot, so clear even if the global ID differs.
        // Returning false exposes an unverified or stale delete receipt for diagnostics.
        internal bool Retire(int slot, uint liveProjectileGlobal)
        {
            bool verified = shots.TryGetValue(slot, out ExactShot shot) &&
                liveProjectileGlobal != 0 && shot.ProjectileGlobal == liveProjectileGlobal;
            Forget(slot);
            return verified;
        }

        internal void Clear() => shots.Clear();

        internal bool Record(ExactShot shot)
        {
            // Caller forgets the previous occupant on every successful Post spawn, including
            // ordinary projectiles. Keep this rule here too for pure-test callers.
            Forget(shot.Slot);
            if (shot.Slot <= 0 || shot.Slot > MaxProjectileSlot ||
                shot.ProjectileGlobal == 0 || shot.SourceSlot <= 0 ||
                shot.SourceGlobal == 0 || shot.ProjectileType <= 0) return false;
            shots.Add(shot.Slot, shot);
            return true;
        }

        internal bool TryMatch(int slot, uint projectileGlobal, int eventSourceSlot,
            int nativeSourceSlot, int projectileType, out ExactShot shot)
        {
            shot = default(ExactShot);
            if (!shots.TryGetValue(slot, out ExactShot saved)) return false;
            if (projectileGlobal == 0 || saved.ProjectileGlobal != projectileGlobal)
            {
                // A missed spawn/delete callback must not allow a recycled slot to inherit art
                // or damage. A future hit of the old projectile cannot be trusted either.
                Forget(slot);
                return false;
            }
            if (eventSourceSlot != saved.SourceSlot || nativeSourceSlot != saved.SourceSlot ||
                projectileType != saved.ProjectileType) return false;
            shot = saved;
            return true;
        }
    }

    /// <summary>
    /// Ratios are relative to each defender's live Archer/Skirmisher damage row. They preserve
    /// a player's Tweaker matrix edit and compose with global ranged multipliers on either side
    /// of the Pre observer, modulo integer rounding. A non-exceptional shot is untouched.
    /// </summary>
    internal static class ExactProjectileRules
    {
        internal static bool TryFactor(ExactShotKind kind, ExactShotTarget target,
            out int numerator, out int denominator)
        {
            numerator = denominator = 1;
            switch (kind)
            {
                case ExactShotKind.SentinelArrow:
                    switch (target)
                    {
                        case ExactShotTarget.Crossbowman: numerator = 3750; denominator = 1500; break;
                        case ExactShotTarget.HorseArcher: numerator = 2000; denominator = 1250; break;
                        case ExactShotTarget.Maceman: numerator = 1400; denominator = 1000; break;
                        case ExactShotTarget.CamelLancer: numerator = 1600; denominator = 1250; break;
                        case ExactShotTarget.HeavyCamel: numerator = 700; denominator = 250; break;
                    }
                    break;
                case ExactShotKind.VanguardJavelin:
                    switch (target)
                    {
                        case ExactShotTarget.HorseArcher:
                        case ExactShotTarget.CamelLancer: numerator = 4500; denominator = 3000; break;
                        case ExactShotTarget.HeavyCamel: numerator = 1800; denominator = 300; break;
                        case ExactShotTarget.Knight: numerator = 1200; denominator = 200; break;
                    }
                    break;
                // The Border Rider currently uses the live Horse Archer/Archer arrow row without
                // any target exception. It is still attributed independently for future tuning.
                case ExactShotKind.BorderRiderArrow:
                    break;
                default:
                    throw new ArgumentOutOfRangeException(nameof(kind));
            }
            return numerator != denominator;
        }

        internal static int Scale(int damage, int numerator, int denominator)
        {
            if (damage <= 0 || numerator <= 0 || denominator <= 0) return damage;
            return (int)Math.Max(1L, Math.Min(int.MaxValue,
                ((long)damage * numerator + denominator / 2) / denominator));
        }
    }
}
