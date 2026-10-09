using System;
using ByzantineHorse;

namespace ByzantineUnits
{
    /// <summary>
    /// The native Knight chooses its art bank from unit-array index parity, which does
    /// not track Byzantine recruitment. The assigned Cataphract weapon is visual:
    /// equivalent movement, idle, celebrate and melee slots are 720 apart. Shared
    /// death slots have no second bank and remain unchanged.
    /// </summary>
    internal static class CataphractWeaponSlots
    {
        internal static int ArtSlot(int nativeArtSlot, CataphractWeapon weapon, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            int target = nativeArtSlot;
            if (weapon == CataphractWeapon.Lance &&
                ((nativeArtSlot >= 0 && nativeArtSlot <= 255) ||
                 (nativeArtSlot >= 384 && nativeArtSlot <= 719)))
                target = nativeArtSlot + 720;
            else if (weapon == CataphractWeapon.Mace &&
                     ((nativeArtSlot >= 720 && nativeArtSlot <= 975) ||
                      (nativeArtSlot >= 1104 && nativeArtSlot <= 1439)))
                target = nativeArtSlot - 720;
            return target != nativeArtSlot && hasFrame(target) ? target : nativeArtSlot;
        }
    }
}
