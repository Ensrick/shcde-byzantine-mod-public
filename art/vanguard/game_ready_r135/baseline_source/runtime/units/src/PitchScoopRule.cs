namespace ByzantineUnits
{
    /// <summary>
    /// The Vanguard scoops up enemy pitch as the Demolisher does (the author, 2026-09-29: "they'll
    /// also automatically scoop up pitch like Demolisher's"; DESIGN.md e81837e). These are the
    /// Demolisher's own numbers, read from his handler FUN_18017CF50 (unit table entry 85) in
    /// CrusaderDE.dll FBCB9319, so VanguardPitchScoop can drive a tagged Vanguard through the same
    /// scoop. No Unity or Script Extender types, so the offline checks run the same code.
    /// </summary>
    public static class PitchScoopRule
    {
        /// <summary>
        /// The scoop state, 0x82 (case 0x82, DEC:215737-215892). The Skirmisher's handler returns at
        /// once for any state above 125 (DEC:212545-212547), so for a Vanguard it is inert and the
        /// plugin drives it; nothing native gives state 0x82 to a Skirmisher.
        /// </summary>
        public const int ScoopState = 0x82;

        /// <summary>The walking state, 0x65 = 101, where the walking trigger runs (DEC:215295-215342).</summary>
        public const int WalkState = 0x65;

        /// <summary>
        /// The Skirmisher's standing states where the idle trigger runs: 0 (decide), 8 (alert idle)
        /// and 11 (relaxed idle) (CARRIER_SKIRMISHER.md). The Demolisher's idle trigger is in his
        /// state 0 (DEC:214911-214927); the Skirmisher leaves state 0 within the update.
        /// </summary>
        public const int DecideState = 0, AlertIdleState = 8, RelaxedIdleState = 11;

        /// <summary>The unit types: the Demolisher (0x55) and the Vanguard's carrier, the Skirmisher (0x52).</summary>
        public const int Demolisher = 0x55, Skirmisher = 0x52;

        /// <summary>+0x40 = 3: the unit loop steps the animation counter every 4 updates (DEC:215747).</summary>
        public const int Delay = 3;

        /// <summary>
        /// Pitch states: 1 dormant, 10 part-scooped, -1 for the pitch manager to remove
        /// (FUN_18007D280, DEC:71964-71969). Burning (2, 3) and unbuilt (0) pitch is left alone.
        /// </summary>
        public const int Dormant = 1, PartScooped = 10, Removed = -1;

        /// <summary>Pass 2 turns dormant pitch part-scooped; pass 5 removes part-scooped pitch
        /// (DEC:215776-215803). A pass is the 15-entry fill table at 4 updates each: 60 updates.</summary>
        public const int HalfPass = 2, LastPass = 5;

        /// <summary>FX_MOAT_DIG (0x45) at the unit's tile when the counter reaches 5: once a pass
        /// (DEC:215749-215751). No speech anywhere in the scoop.</summary>
        public const int DigSound = 0x45, SoundCounter = 5;

        /// <summary>The fill table (RVA 0x32E360): phases 15 down to 1, then 0 ends the pass.</summary>
        public static readonly int[] Fill = { 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0 };

        /// <summary>
        /// The Skirmisher's dig and fill block: image = facing + 8 x phase + 0x2F9, sprite slots
        /// 768-887 (CARRIER_SKIRMISHER.md), which the installed Vanguard atlas covers. The Demolisher
        /// draws the same layout from his own block at + 0x379, slots 896-1015 (DEC:215763).
        /// </summary>
        public const int DigImageBase = 0x2F9;

        /// <summary>
        /// The order in which a finished scoop looks at the 8 neighbouring tiles (RVA 0x3124D0,
        /// indexed by the movement direction): straight ahead, then fanning out, behind last.
        /// </summary>
        public static readonly int[] NeighbourSteps = { 0, 1, -1, 2, -2, 3, -3, 4 };

        public static bool IsIdle(int state) =>
            state == DecideState || state == AlertIdleState || state == RelaxedIdleState;

        public static bool IsScoopable(int pitchState) => pitchState == Dormant || pitchState == PartScooped;

        /// <summary>Moat work keeps its own animation: no idle scoop while the last command is dig (6) or fill (7).</summary>
        public static bool IsMoatCommand(int command) => command == 6 || command == 7;

        /// <summary>The k-th neighbour direction (0-7) for this movement direction.</summary>
        public static int NeighbourDirection(int direction, int k) => ((direction + NeighbourSteps[k]) % 8 + 8) % 8;

        /// <summary>
        /// The image for this animation counter: the fill phase's frame, or phase 1's frame when the
        /// table's 0 ends the pass (DEC:215756-215766).
        /// </summary>
        public static int Image(int facing, int counter, out int phase, out bool endOfPass)
        {
            phase = counter >= 0 && counter < Fill.Length ? Fill[counter] : 0;
            endOfPass = phase < 1;
            return (facing & 7) + 8 * (endOfPass ? 1 : phase) + DigImageBase;
        }

        /// <summary>
        /// What the end of a pass does (DEC:215776-215806). Returns true to keep scooping. The pitch
        /// state becomes newState when it changes; changed is false otherwise.
        /// </summary>
        public static bool AfterPass(int pass, bool pitchFound, int pitchState, out int newState, out bool changed)
        {
            newState = pitchState;
            changed = false;
            if (pass < LastPass && pass != HalfPass) return true;
            if (!pitchFound) return false;
            if (pass == HalfPass)
            {
                if (pitchState == Dormant) { newState = PartScooped; changed = true; }
                return true;
            }
            if (pitchState == PartScooped) { newState = Removed; changed = true; }
            return false;
        }
    }
}
