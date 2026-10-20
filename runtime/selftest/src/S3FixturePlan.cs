using System;

namespace ByzantineSelfTest
{
    // Pure planning used by S3. The inspector is the sole controlled boundary in
    // managed checks; native tile validity/placement and hiring are not emulated.
    internal readonly struct S3Footprint
    {
        internal readonly int X, Y, Scale;
        internal S3Footprint(int x, int y, int scale) { X = x; Y = y; Scale = scale; }
        internal int Left => X - S3FixturePlan.Clearance;
        internal int Top => Y - S3FixturePlan.Clearance;
        internal int Right => X + Scale - 1 + S3FixturePlan.Clearance;
        internal int Bottom => Y + Scale - 1 + S3FixturePlan.Clearance;
        internal bool Contains(int x, int y, int scale) => scale > 0 && x >= Left && y >= Top &&
            (long)x + scale - 1 <= Right && (long)y + scale - 1 <= Bottom;
        internal bool Overlaps(S3Footprint other) => X < other.X + other.Scale && other.X < X + Scale &&
            Y < other.Y + other.Scale && other.Y < Y + Scale;
    }

    internal readonly struct S3TileCheck
    {
        internal readonly string Problem;
        internal readonly int Height;
        internal S3TileCheck(string problem, int height) { Problem = problem; Height = height; }
    }

    internal static class S3FixturePlan
    {
        internal const int Count = 6, Clearance = 2, MaximumScale = 7, Pitch = 12;
        internal const int MaximumTileChecks = Count * (MaximumScale + 2 * Clearance) * (MaximumScale + 2 * Clearance);

        internal static S3Footprint[] Create(int[] actualScales)
        {
            if (actualScales == null || actualScales.Length != Count) throw new ArgumentException("S3 requires exactly six native scales.");
            var result = new S3Footprint[Count];
            int[] columns = { 0, 1, 0, 1, 2, 2 }, rows = { 0, 0, 1, 1, 1, 0 };
            for (int i = 0; i < Count; i++)
            {
                int scale = actualScales[i];
                if (scale < 1 || scale > MaximumScale) throw new ArgumentException("S3 native scale outside1..7 at index " + i + ": " + scale);
                result[i] = new S3Footprint(386 + columns[i] * Pitch, 392 + rows[i] * Pitch, scale);
            }
            return result;
        }

        internal static string ValidateAll(S3Footprint[] plan, Func<int, int, S3TileCheck> inspect, out int height)
        {
            height = -1;
            if (plan == null || plan.Length != Count || inspect == null) return "six footprints and a tile inspector are required";
            for (int i = 0; i < plan.Length; i++)
            {
                if (!ValidScale(plan[i])) return "invalid footprint scale at index " + i;
                for (int j = 0; j < i; j++)
                    if (plan[i].Left <= plan[j].Right && plan[j].Left <= plan[i].Right &&
                        plan[i].Top <= plan[j].Bottom && plan[j].Top <= plan[i].Bottom)
                        return "clearance envelopes overlap at indices " + j + "/" + i;
            }
            for (int i = 0; i < plan.Length; i++)
            {
                string problem = ValidateOne(plan[i], inspect, height, out int seen);
                if (problem != null) return "index " + i + ": " + problem;
                height = seen;
            }
            return null;
        }

        internal static string ValidateOne(S3Footprint item, Func<int, int, S3TileCheck> inspect, int expectedHeight, out int height)
        {
            height = expectedHeight;
            if (!ValidScale(item) || inspect == null) return "invalid footprint or tile inspector";
            for (int y = item.Top; y <= item.Bottom; y++)
                for (int x = item.Left; x <= item.Right; x++)
                {
                    S3TileCheck tile = inspect(x, y);
                    if (tile.Problem != null) return x + "," + y + " " + tile.Problem;
                    if (tile.Height < 0) return x + "," + y + " invalid height";
                    if (height < 0) height = tile.Height;
                    if (height != tile.Height) return x + "," + y + " height " + tile.Height + " differs from " + height;
                }
            return null;
        }

        private static bool ValidScale(S3Footprint item) => item.Scale >= 1 && item.Scale <= MaximumScale &&
            item.X >= Clearance && item.Y >= Clearance && item.X <= 800 - item.Scale - Clearance && item.Y <= 800 - item.Scale - Clearance;
    }
}
