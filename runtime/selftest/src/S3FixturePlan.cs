using System;

namespace ByzantineSelfTest
{
    // Pure S3 planning/topology. Managed checks control only the tile inspector;
    // native construction, field access, lifecycle and hiring are not emulated.
    internal readonly struct S3Footprint
    {
        internal readonly int X, Y, Scale, Width, Height;
        internal S3Footprint(int x, int y, int scale) : this(x, y, scale, scale, scale) { }
        internal S3Footprint(int x, int y, int scale, int width, int height)
        { X = x; Y = y; Scale = scale; Width = width; Height = height; }
        internal int Left => X - S3FixturePlan.Clearance;
        internal int Top => Y - S3FixturePlan.Clearance;
        internal int Right => X + Width - 1 + S3FixturePlan.Clearance;
        internal int Bottom => Y + Height - 1 + S3FixturePlan.Clearance;
        internal bool Contains(int x, int y, int scale) => scale > 0 && x >= Left && y >= Top &&
            (long)x + scale - 1 <= Right && (long)y + scale - 1 <= Bottom;
        internal bool Overlaps(S3Footprint other) => X < (long)other.X + other.Width && other.X < (long)X + Width &&
            Y < (long)other.Y + other.Height && other.Y < (long)Y + Height;
    }

    internal readonly struct S3FixturePart
    {
        internal readonly int Type;
        internal readonly S3Footprint Footprint;
        internal S3FixturePart(int type, S3Footprint footprint) { Type = type; Footprint = footprint; }
    }

    internal readonly struct S3TileCheck
    {
        internal readonly string Problem;
        internal readonly int Height;
        internal S3TileCheck(string problem, int height) { Problem = problem; Height = height; }
    }

    internal static class S3FixturePlan
    {
        // Exact FBCB mapper decoder + a7=0 Keep74DA0/Stores76E80 constructor tables.
        // This is a file-identity contract, not a claim about the whole loaded image.
        internal const string NativeSha256 = "fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2";
        internal const int Count = 5, ExpectedCreated = 13, Clearance = 2, MaximumScale = 7, Pitch = 20, MaximumCandidates = 64;
        internal const int MaximumTileChecks = (12 + 4) * (15 + 4) + 4 * (4 + 4) * (4 + 4);
        private static readonly int[] Types = { 40, 1, 19, 11, 15 };
        private static readonly S3FixturePart[] KeepParts =
        {
            new S3FixturePart(40, new S3Footprint(0, 0, 7)),
            new S3FixturePart(71, new S3Footprint(2, 7, 1)),
            new S3FixturePart(73, new S3Footprint(3, 7, 1)),
            new S3FixturePart(72, new S3Footprint(4, 7, 1)),
            new S3FixturePart(55, new S3Footprint(0, 8, 7)),
            new S3FixturePart(10, new S3Footprint(7, 2, 2)),
            new S3FixturePart(10, new S3Footprint(10, 2, 2)),
            new S3FixturePart(10, new S3Footprint(7, 5, 2)),
            new S3FixturePart(10, new S3Footprint(10, 5, 2)),
        };

        internal static bool AcceptsNativeHash(string actual) => string.Equals(actual, NativeSha256, StringComparison.OrdinalIgnoreCase);
        internal static int ExpectedType(int index) => Types[index];
        internal static int ExpectedCreatedFor(bool placeKeep) => placeKeep ? ExpectedCreated : Count - 1;

        internal static S3Footprint[] Create(int[] actualScales)
        {
            if (actualScales == null || actualScales.Length != Count) throw new ArgumentException("S3 requires exactly five native scales.");
            var result = new S3Footprint[Count];
            int[] columns = { 0, 1, 0, 1, 2 }, rows = { 0, 0, 1, 1, 0 };
            for (int i = 0; i < Count; i++)
            {
                int expected = i == 0 ? 7 : 4;
                if (actualScales[i] != expected) throw new ArgumentException("S3 FBCB native scale differs at index " + i + ": " + actualScales[i] + ", expected " + expected);
                result[i] = new S3Footprint(376 + columns[i] * Pitch, 386 + rows[i] * Pitch, expected, i == 0 ? 12 : 4, i == 0 ? 15 : 4);
            }
            return result;
        }

        // Candidate zero preserves Create's geometry at the supplied seed. Then
        // visit the closest pitch-sized lattice offsets, ties by Y then X. The
        // first 64 offsets all fit [-4,4]; this finite search cannot expand.
        internal static S3Footprint[] CreateCandidate(int[] actualScales, int candidate, int seedX, int seedY)
        {
            if (candidate < 0 || candidate >= MaximumCandidates) throw new ArgumentOutOfRangeException(nameof(candidate));
            var result = Create(actualScales);
            int next = 0, dx = 0, dy = 0;
            bool found = false;
            for (int distance = 0; distance <= 32 && !found; distance++)
                for (int y = -4; y <= 4 && !found; y++)
                    for (int x = -4; x <= 4; x++)
                    {
                        if (x * x + y * y != distance) continue;
                        if (next++ != candidate) continue;
                        dx = x; dy = y; found = true; break;
                    }
            if (!found) throw new InvalidOperationException("S3 candidate lattice is incomplete.");
            for (int i = 0; i < result.Length; i++)
            {
                var item = result[i];
                long x = (long)seedX + item.X - 376 + dx * Pitch;
                long y = (long)seedY + item.Y - 386 + dy * Pitch;
                // Validate the entire clearance envelope before converting to
                // int, including seeds that are outside the actual map bounds.
                if (x - Clearance < int.MinValue || y - Clearance < int.MinValue ||
                    x + item.Width - 1 + Clearance > int.MaxValue || y + item.Height - 1 + Clearance > int.MaxValue)
                    throw new OverflowException("S3 candidate coordinates overflow the reservation envelope.");
                result[i] = new S3Footprint(checked((int)x), checked((int)y), item.Scale, item.Width, item.Height);
            }
            return result;
        }

        internal static string ValidateParts(int index, S3Footprint area, S3FixturePart[] actual)
        {
            if (index < 0 || index >= Count || actual == null) return "invalid prefab index or missing captured parts";
            int count = index == 0 ? KeepParts.Length : 1;
            if (actual.Length != count) return "captured part count " + actual.Length + " differs from " + count;
            int matched = 0;
            foreach (var part in actual)
            {
                int found = -1;
                for (int i = 0; i < count; i++)
                {
                    S3FixturePart expected = index == 0 ? KeepParts[i] : new S3FixturePart(Types[index], new S3Footprint(0, 0, 4));
                    if (part.Type == expected.Type && part.Footprint.Scale == expected.Footprint.Scale &&
                        part.Footprint.Width == part.Footprint.Scale && part.Footprint.Height == part.Footprint.Scale &&
                        (long)part.Footprint.X == (long)area.X + expected.Footprint.X &&
                        (long)part.Footprint.Y == (long)area.Y + expected.Footprint.Y) { found = i; break; }
                }
                if (found < 0) return "unexpected type/position/scale in captured part set";
                if ((matched & (1 << found)) != 0) return "duplicate captured part";
                matched |= 1 << found;
            }
            return matched == (1 << count) - 1 ? null : "missing captured part";
        }

        internal static string ValidateAll(S3Footprint[] plan, Func<int, int, S3TileCheck> inspect, out int height) =>
            ValidateActive(plan, true, inspect, out height);

        // A reused Keep main record is separately identity-validated by the native
        // fixture. Its occupied reservation must not be inspected as new land.
        // All four new envelopes still require disjoint, open, flat terrain.
        internal static string ValidateActive(S3Footprint[] plan, bool placeKeep, Func<int, int, S3TileCheck> inspect, out int height)
        {
            height = -1;
            if (plan == null || plan.Length != Count || inspect == null) return "five reservations and a tile inspector are required";
            int first = placeKeep ? 0 : 1;
            for (int i = first; i < plan.Length; i++)
            {
                if (!ValidReservation(plan[i])) return "invalid reservation at index " + i;
                for (int j = first; j < i; j++)
                    if (plan[i].Left <= plan[j].Right && plan[j].Left <= plan[i].Right &&
                        plan[i].Top <= plan[j].Bottom && plan[j].Top <= plan[i].Bottom)
                        return "clearance envelopes overlap at indices " + j + "/" + i;
            }
            for (int i = first; i < plan.Length; i++)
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
            if (!ValidReservation(item) || inspect == null) return "invalid reservation or tile inspector";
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

        private static bool ValidReservation(S3Footprint item) => item.Scale >= 1 && item.Scale <= MaximumScale &&
            item.Width >= item.Scale && item.Width <= 12 && item.Height >= item.Scale && item.Height <= 15 &&
            item.X >= Clearance && item.Y >= Clearance && item.X <= 800 - item.Width - Clearance && item.Y <= 800 - item.Height - Clearance;
    }
}
