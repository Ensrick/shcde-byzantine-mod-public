using System;

namespace ByzantineUnits
{
    // Project the actual combat ray, preserving length and elevation. Basis values
    // come from the game's live map/grid, never from the eight baked gun facings.
    public static class FireAimRule
    {
        public static bool Endpoint(double dx, double dy, double slope, double range, double targetDistance,
            double xx, double xy, double yx, double yy, double nozzleX, double nozzleY,
            out double x, out double y)
        {
            x = y = 0;
            if (!Finite(targetDistance) || targetDistance < 1 || targetDistance > range) return false;
            // Pass THROUGH the target, rather than converging with the combat ray
            // only at maximum range. Keep the displayed nozzle as the visual origin.
            x = ((dx * xx + dy * yx) * targetDistance - nozzleX) * range / targetDistance;
            y = ((dx * xy + dy * yy + slope / 32.0) * targetDistance - nozzleY) * range / targetDistance;
            return Finite(x) && Finite(y) && range > 0 && x * x + y * y > 1e-8;
        }
        private static bool Finite(double value) => !double.IsNaN(value) && !double.IsInfinity(value);
    }
}
