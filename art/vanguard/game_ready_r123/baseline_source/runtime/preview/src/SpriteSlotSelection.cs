namespace ByzantinePreview
{
    /// <summary>
    /// Keep the native sprite requested by the game separate from a preview-only art slot.
    /// The conflict guard must always compare against NativeSlot, since the game has not
    /// drawn ArtSlot when this hook runs.
    /// </summary>
    internal readonly struct SpriteSlotSelection
    {
        internal int NativeSlot { get; }
        internal int ArtSlot { get; }

        internal SpriteSlotSelection(int image)
        {
            NativeSlot = image - 1;
            ArtSlot = NativeSlot;
        }

        private SpriteSlotSelection(int nativeSlot, int artSlot)
        {
            NativeSlot = nativeSlot;
            ArtSlot = artSlot;
        }

        internal SpriteSlotSelection WithArtSlot(int artSlot) =>
            new SpriteSlotSelection(NativeSlot, artSlot);
    }
}
