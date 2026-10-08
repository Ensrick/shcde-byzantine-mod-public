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
        // Project the combat fan's lateral span onto the visual ray's normal.
        // Cross is the live map projection of (-dy, dx), per fine-world unit;
        // the isometric view foreshortens it differently in each direction.
        public static double ProjectedWidth(double along, double axisX, double axisY, double crossX, double crossY)
        {
            double length = Math.Sqrt(axisX * axisX + axisY * axisY);
            if (!Finite(along) || !Finite(length) || length <= 1e-8 || !Finite(crossX) || !Finite(crossY)) return 0;
            return 2 * FireStreamRule.Width(along) * Math.Abs(crossX * axisY - crossY * axisX) / length;
        }
        private static bool Finite(double value) => !double.IsNaN(value) && !double.IsInfinity(value);
    }
}
