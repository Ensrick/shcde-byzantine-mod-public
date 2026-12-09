namespace MamelukVoiceTest
{
    internal static class SpriteRoute
    {
        internal readonly struct Frame
        {
            internal Frame(string action, int phase, int phases, int facing, string lowerAction = null, int lowerPhase = 0)
            { Action = action; Phase = phase; Phases = phases; Facing = facing; LowerAction = lowerAction; LowerPhase = lowerPhase; }

            internal string Action { get; }
            internal int Phase { get; }
            internal int Phases { get; }
            internal int Facing { get; }
            internal string LowerAction { get; }
            internal int LowerPhase { get; }
            internal int Index(int exportedPhases) =>
                System.Math.Min(exportedPhases - 1, Phase * exportedPhases / Phases) * 8 + Facing;
        }

        internal static Frame Resolve(int lowerImage, int upperImage, bool alternate, bool slow, bool lance,
            bool attentive = false, int idlePhase = -1, int releaseAge = 2)
        {
            int lower = lowerImage - 1, upper = upperImage - 1;
            if (lower < 0) return default;
            int facing = lower & 7;
            string weapon = lance ? "lance_" : "saber_";
            if (lower < 128)
                return new Frame(weapon + (slow ? "walk" : "gallop"), (lower / 8) * 2 + (alternate ? 1 : 0), 32, facing);
            if (lower < 272)
                return new Frame(weapon + "melee", (lower - 128) / 8, 18, facing);
            if (upper >= 272 && upper < 528 && ((lower >= 272 && lower < 400) || (lower >= 944 && lower < 1200)))
            {
                // Source aim 1 is front-right. Native slot numbers rotate the other way.
                int aim = (facing - (upper & 7) + 8) & 7;
                bool riding = lower < 400;
                string mode = weapon + (riding ? "riding_" : "standing_");
                int gait = riding ? (lower - 272) / 8 * 2 + (alternate ? 1 : 0) : (lower - 944) / 8;
                int shot = (upper - 272) / 8;
                // The first two ticks of the native release slot still have a nocked arrow.
                if (shot == 21 && releaseAge < 2) shot = 20;
                return new Frame(mode + aim + "_upper", shot, 32, facing, mode + "0_lower", gait);
            }
            if (lower >= 560 && lower < 752)
                return new Frame(weapon + "death", (lower - 560) / 8, 24, facing);
            if (lower >= 752 && lower < 944)
                return new Frame(weapon + "arrow_death", (lower - 752) / 8, 24, facing);
            if (lower >= 1200 && lower < 1456)
                return new Frame(weapon + (attentive ? "attentive" : "idle"),
                    idlePhase >= 0 ? idlePhase % 32 : (lower - 1200) / 8, 32, facing);
            return default;
        }

        internal static bool InReleaseSlot(int lowerImage, int upperImage) =>
            upperImage >= 441 && upperImage <= 448 && ((lowerImage >= 273 && lowerImage <= 400) ||
                (lowerImage >= 945 && lowerImage <= 1200));
    }
}
