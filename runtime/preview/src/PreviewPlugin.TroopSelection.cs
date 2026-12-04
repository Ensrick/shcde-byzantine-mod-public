using System;

namespace ByzantinePreview
{
    public sealed partial class PreviewPlugin
    {
        /// <summary>
        /// Gets a saved-tag matcher for an initialized Preview troop kind, or null if unavailable.
        /// Resolve on Unity after the Preview startup callback. The returned matcher reads the
        /// current tag registry by global ID. The caller validates the live slot, carrier and world.
        /// (Codex 0a035b217; used only by ByzantineUnits' optional shared troop groups, default off.)
        /// </summary>
        public static Func<uint, bool> GetTroopSelectionMatcher(string categoryId)
        {
            switch (categoryId)
            {
                case "byzantine:hoplite" when hoplites != null && CoversTroop("Hoplite"):
                    return IsHopliteTagged;
                case "byzantine:border_rider" when borderRiders != null && CoversTroop("BorderRider"):
                    return IsBorderRiderTagged;
                default:
                    return null;
            }
        }

        private static bool CoversTroop(string name)
        {
            PreviewUnit unit = Array.Find(PreviewCatalog.Units, candidate => candidate.Name == name);
            return unit != null && SpriteSwap.Covers(unit);
        }

        private static bool IsHopliteTagged(uint globalId) =>
            globalId <= int.MaxValue && hoplites?.HasSelectionTag((int)globalId) == true;

        private static bool IsBorderRiderTagged(uint globalId) =>
            globalId <= int.MaxValue && borderRiders?.HasSelectionTag((int)globalId) == true;
    }
}
