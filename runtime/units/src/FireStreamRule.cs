using System;

namespace ByzantineUnits
{
    // Native fine-world coordinates (8 per map tile), not Unity coordinates.
    public static class FireStreamRule
    {
        public const int RangeTiles = 14, RangeFine = RangeTiles * 8;
        public const int EmitTicks = 16, TravelTicks = 30, PulseTicks = 6;
        public const int DamagePerPulse = 600, DamageTakenPercent = 25;
        public const int IgnitionPercent = 20, MaxIgnitions = 2;
        public static double Front(int age) => Math.Min(RangeFine, Math.Max(0, age) * (double)RangeFine / TravelTicks);
        public static double Tail(int age) => Math.Max(0, age - EmitTicks) * (double)RangeFine / TravelTicks;
        public static double Width(double along) => 4 + 4 * Math.Max(0, Math.Min(1, along / RangeFine));

        public static bool Hits(double x, double y, double bottom, double sx, double sy, double sh,
            double dx, double dy, double slope, double stop, int age)
        {
            double along = (x - sx) * dx + (y - sy) * dy;
            if (along < Math.Max(4, Tail(age)) || along > Math.Min(stop, Front(age))) return false;
            double across = Math.Abs((x - sx) * dy - (y - sy) * dx);
            double height = sh + slope * along;
            return across <= Width(along) && height >= bottom + 2 && height <= bottom + 48;
        }

        // Stable per source, burst and reached tile. No per-frame reroll and no Unity RNG.
        public static bool Ignites(int global, long tick, int tile)
        {
            uint value = unchecked((uint)global * 747796405u + (uint)tick * 2891336453u + (uint)tile * 277803737u);
            value ^= value >> 16; value *= 2246822519u; value ^= value >> 13;
            return value % 100 < IgnitionPercent;
        }
    }
}
