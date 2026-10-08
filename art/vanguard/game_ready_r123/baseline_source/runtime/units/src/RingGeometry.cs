using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// The aura circle on the game's isometric grid. Positions are continuous cell coordinates
    /// (u, v): cell (x, y) of the game's Unity Grid covers u in [x, x + 1) and v in [y, y + 1). The
    /// Grid is isometric with cell size (1, 0.5) at the origin (the scene's Grid; MainControls
    /// .getCellCentre adds (0, 0.25) to Grid.CellToWorld), so a cell corner (u, v) is at world
    /// ((u - v) / 2, (u + v) / 4) before its tile height. Native tiles map to cells by a swap and a
    /// reflection (GameMap.mapGameTileToTilemapCoord), which keeps distances, so a circle of R tiles
    /// on the map is a circle of R in (u, v), in any map rotation. No Unity types, so the offline
    /// checks run the same code.
    /// </summary>
    public static class RingGeometry
    {
        /// <summary>A piece of the circle that lies inside one cell.</summary>
        public readonly struct Piece
        {
            public Piece(int cellX, int cellY, double u0, double v0, double u1, double v1)
            {
                CellX = cellX; CellY = cellY; U0 = u0; V0 = v0; U1 = u1; V1 = v1;
            }
            public int CellX { get; }
            public int CellY { get; }
            public double U0 { get; }
            public double V0 { get; }
            public double U1 { get; }
            public double V1 { get; }
        }

        /// <summary>World X of a cell-space point, before height.</summary>
        public static double WorldX(double u, double v) => (u - v) / 2;

        /// <summary>World Y of a cell-space point, before height.</summary>
        public static double WorldY(double u, double v) => (u + v) / 4;

        /// <summary>The cell-space point under a world position on flat ground.</summary>
        public static void ToCell(double x, double y, out double u, out double v)
        {
            u = x + 2 * y;
            v = 2 * y - x;
        }

        /// <summary>
        /// Walk the circle of radius r around (u0, v0) in steps equal arcs, and cut every arc where it
        /// crosses a whole u or v, so each piece lies inside one cell (and so in one tile row).
        /// </summary>
        public static void Build(double u0, double v0, double r, int steps, List<Piece> into)
        {
            into.Clear();
            if (r <= 0 || steps < 8) return;
            var cuts = new List<double>(8);
            for (int i = 0; i < steps; i++)
            {
                double a0 = 2 * Math.PI * i / steps, a1 = 2 * Math.PI * (i + 1) / steps;
                double ua = u0 + r * Math.Cos(a0), va = v0 + r * Math.Sin(a0);
                double ub = u0 + r * Math.Cos(a1), vb = v0 + r * Math.Sin(a1);
                cuts.Clear();
                cuts.Add(0);
                AddCuts(ua, ub, cuts);
                AddCuts(va, vb, cuts);
                cuts.Add(1);
                cuts.Sort();
                for (int k = 0; k + 1 < cuts.Count; k++)
                {
                    double t0 = cuts[k], t1 = cuts[k + 1];
                    if (t1 - t0 < 1e-9) continue;
                    double tm = (t0 + t1) / 2;
                    into.Add(new Piece((int)Math.Floor(ua + (ub - ua) * tm), (int)Math.Floor(va + (vb - va) * tm),
                        ua + (ub - ua) * t0, va + (vb - va) * t0, ua + (ub - ua) * t1, va + (vb - va) * t1));
                }
            }
        }

        private static void AddCuts(double a, double b, List<double> cuts)
        {
            if (a == b) return;
            double lo = Math.Min(a, b), hi = Math.Max(a, b);
            for (double k = Math.Floor(lo) + 1; k < hi; k++)
                cuts.Add((k - a) / (b - a));
        }
    }
}
