namespace ByzantineCombatAudio
{
    internal static class RangedHurtPolicy
    {
        internal static bool IsVocal(short type, uint health, byte specialHitFlag, short shieldCrew)
        {
            // The ranged routine has no melee 11%-health cutoff. Zero-health and
            // special victim branches stay native; siege/wood is never throttled.
            return type != 55 && health > 0 && (type != 60 || shieldCrew > 0) &&
                HurtSoundPolicy.IsVocal(type, 100, specialHitFlag, shieldCrew);
        }
    }
}
