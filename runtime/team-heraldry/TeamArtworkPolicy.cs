using System;

namespace ByzantineTeamHeraldry
{
    // Pass the native SpriteRenderer.color AFTER SpriteMapping.SetBodySprite.
    // Owner/player numbers do not identify the displayed palette color.
    public static class TeamArtworkPolicy
    {
        public static bool IsDisplayedYellow(float red, float green, float blue)
        {
            const float tolerance = 0.003f;
            return Math.Abs(red - 1.0f) <= tolerance
                && Math.Abs(green - 0.823f) <= tolerance
                && Math.Abs(blue - 0.137f) <= tolerance;
        }

        // normal/yellowWhite must be the SAME frame, rect, pivot and page layout.
        // Existing white artwork can pass the same object for both arguments.
        public static T Choose<T>(T normal, T yellowWhite, float red, float green, float blue)
            where T : class
        {
            if (normal == null) throw new ArgumentNullException(nameof(normal));
            if (!IsDisplayedYellow(red, green, blue)) return normal;
            if (yellowWhite == null)
                throw new ArgumentException("Missing validated yellow artwork frame.", nameof(yellowWhite));
            return yellowWhite;
        }
    }
}
