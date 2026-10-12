using System;

namespace ByzantineArmorerUI
{
    internal static class MediumMarketArt
    {
        // Exact alpha crop of the approved 100x100 inventory PNG, with no pixel resampling.
        internal const int Width = 81, Height = 84;
        internal static int[] Fit(int nativeWidth, int nativeHeight, int percent)
        {
            if (nativeWidth <= 0 || nativeHeight <= 0 || percent <= 0) throw new ArgumentOutOfRangeException();
            double scale = Math.Min((double)nativeWidth / Width, (double)nativeHeight / Height);
            // Match native SetSpriteWidth* integer scaling after fitting the full-size icon.
            return new[] { Math.Max(1, (int)(Width * scale) * percent / 100), Math.Max(1, (int)(Height * scale) * percent / 100) };
        }
    }
}
