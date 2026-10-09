using System;

namespace ByzantineUnits
{
    // Eight-facing gun-aligned combat and presentation. Live grid basis scales
    // the projected fan; the displayed socket determines its direction.
    public static class FireAimRule
    {
        // Native eight-facing sprite order, verified against the socket bank and
        // the game's North map projection. World Y increases towards the front.
        public static void Facing(int facing, out double dx, out double dy)
        {
            double angle = (facing & 7) * Math.PI / 4;
            dx = Math.Sin(angle); dy = -Math.Cos(angle);
        }
        // Match the existing three rendered aim banks; never continuously pitch
        // toward a moving target that the sprite cannot follow.
        public static double Pitch(int band) => Math.Sign(band) * .258;
        // Keep the displayed nozzle's direction exactly. Projection supplies
        // physical reach only; target coordinates cannot rotate this vector.
        public static bool SocketEndpoint(double socketX, double socketY, double projectedX, double projectedY,
            out double x, out double y)
        {
            x = y = 0;
            double length = Math.Sqrt(socketX * socketX + socketY * socketY);
            double reach = Math.Sqrt(projectedX * projectedX + projectedY * projectedY);
            if (!Finite(length) || !Finite(reach) || length <= 1e-8 || reach <= 1e-8) return false;
            x = socketX * reach / length; y = socketY * reach / length;
            return true;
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
