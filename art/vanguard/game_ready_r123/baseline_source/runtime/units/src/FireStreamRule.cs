using System;

namespace ByzantineUnits
{
    // Native fine-world coordinates (8 per map tile), not Unity coordinates.
    public static class FireStreamRule
    {
        // Short-range candidate: same bound for acquisition, contact and visuals.
        public const int RangeTiles = 7, RangeFine = 56;
        public const float SpriteScale = 0.9f;
        public const int EmitTicks = 16, TravelTicks = 30, PulseTicks = 4;
        // 40 simulation updates/s: four ticks = 0.1s. Twelve contacts kill a
        // default 10,000-HP Spearman (ceil(10000 / 12)), roughly 1.2s exposure.
        public const int DamagePerPulse = 834, DamageTakenPercent = 10;
        public const int IgnitionPercent = 20, MaxIgnitions = 2;
        public const int IgnitionWindowTicks = 143, IgnitionTimePercent = 50;
        public const int HoldCounter = 2, RecoveryCounter = 6;
        public static int ContactDamage(int nativeAmount, bool exactContact, int contactAmount) =>
            exactContact && contactAmount > 0 ? contactAmount : nativeAmount;
        public static double Front(int age) => Math.Min(RangeFine, Math.Max(0, age) * (double)RangeFine / TravelTicks);
        public static double Tail(int age, int emittedTicks = EmitTicks) => Math.Max(0L, (long)age - emittedTicks) * (double)RangeFine / TravelTicks;
        public static bool Finished(long age, int emittedTicks) => emittedTicks <= 0 || age < 0 || age >= (long)emittedTicks + TravelTicks;
        // One of every two original-cadence windows may create ground fire. This
        // halves the old opportunities without multiplying rolls by particle rate.
        public static bool IgnitionWindowEnabled(int global, long window) =>
            ((window + ((unchecked((uint)global * 747796405u) >> 16) & 1)) & 1) == 0;
        // Radius in fine-world units: cover every nearest-facing target sector,
        // with the same widening cone and seven-tile rounded cap in the visuals.
        public const double SectorSlope = .4142135623730951; // tan(22.5 degrees)
        public static double Width(double along)
        {
            along = Math.Max(0, Math.Min(RangeFine, along));
            // Cover the entire nearest-facing sector; round off the tip at the
            // same seven-tile circle used by native acquisition and approach.
            return Math.Min(2 + SectorSlope * along,
                Math.Sqrt(Math.Max(0, RangeFine * RangeFine - along * along)));
        }
        public static bool InReach(double dx, double dy) =>
            dx * dx + dy * dy <= RangeFine * RangeFine + 1e-7;
        public static bool CanPursue(int order,uint targetGlobal,uint expectedGlobal,bool alive,bool samePlayer) =>
            order == 4 && expectedGlobal > 0 && targetGlobal == expectedGlobal && alive && !samePlayer;
        public static bool PursuitPoint(double sx, double sy, double tx, double ty, out int x, out int y)
        {
            x = y = -1;
            double dx = tx - sx, dy = ty - sy, distance = Math.Sqrt(dx * dx + dy * dy);
            if (double.IsNaN(distance) || double.IsInfinity(distance) || InReach(dx,dy)) return false;
            // One tile of margin absorbs tile rounding and the victim's motion.
            double standOff = RangeFine - 8;
            x = (int)Math.Round((tx - dx * standOff / distance) / 8);
            y = (int)Math.Round((ty - dy * standOff / distance) / 8);
            return x >= 0 && y >= 0 && x < 800 && y < 800;
        }

        public static bool Hits(double x, double y, double bottom, double sx, double sy, double sh,
            double dx, double dy, double slope, double stop, int age, int emittedTicks = EmitTicks)
        {
            if (!InReach(x - sx, y - sy)) return false;
            double along = (x - sx) * dx + (y - sy) * dy;
            if (along < Math.Max(4, Tail(age, emittedTicks)) || along > Math.Min(stop, Front(age)) + 1e-7) return false;
            double across = Math.Abs((x - sx) * dy - (y - sy) * dx);
            double height = sh + slope * along;
            return across <= Width(along) + 1e-7 && height >= bottom + 2 && height <= bottom + 48;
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
