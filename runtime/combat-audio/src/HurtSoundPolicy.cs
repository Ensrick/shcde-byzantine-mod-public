using System;

namespace ByzantineCombatAudio
{
    internal static class HurtSoundPolicy
    {
        // Only used at the ordinary melee contact sound entry, never at damage/death.
        internal static bool IsVocal(short type, short health, byte silentFlag, short shieldCrew)
        {
            if (health < 11 || silentFlag != 0 || type < 1) return false;
            // These native types emit woodhit, not pain vocals.
            switch (type)
            {
                case 39: case 40: case 41: case 58: case 59: case 61: case 77:
                    return false;
            }
            return type != 60 || shieldCrew != 0;
        }

        internal static bool KeepRoll(int percent, int roll)
        {
            if (percent < 0 || percent > 100) throw new ArgumentOutOfRangeException(nameof(percent));
            if (roll < 0 || roll >= 100) throw new ArgumentOutOfRangeException(nameof(roll));
            return roll < percent;
        }
    }

    internal sealed class HurtSoundChance
    {
        // A separate RNG: no native or Unity random state is read or changed.
        private readonly Random random;
        private readonly object sync = new object();
        internal HurtSoundChance() : this(new Random()) { }
        internal HurtSoundChance(Random random) { this.random = random ?? throw new ArgumentNullException(nameof(random)); }

        internal bool Keep(int percent)
        {
            if (percent >= 100) return true;
            if (percent <= 0) return false;
            lock (sync) return HurtSoundPolicy.KeepRoll(percent, random.Next(100));
        }
    }
}
