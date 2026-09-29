namespace ByzantineUnits
{
    /// <summary>
    /// The native dig and fill numbers. From 0.1.24 to 0.1.29 tagged Vanguards were kept out of moat
    /// work with these (VanguardMoatGuard, retired as VanguardMoatGuard.cs.bak.v0.1.29). Since 0.1.30
    /// Vanguards dig and fill as their Skirmisher carrier does (the author, 2026-09-29: "I've changed
    /// my mind, they will dig"), and nothing in this plugin acts on moat work. The offline checks
    /// keep these numbers matched to the Script Extender. No Unity or Script Extender types.
    /// </summary>
    public static class MoatRule
    {
        /// <summary>
        /// The tribe order codes for dig (6, the Script Extender's TribeAICommand.DigMoatTileId) and
        /// fill (7). FUN_18011e960 (the Script Extender's c_game_tribe_issueorder_withtarget, RVA
        /// 0x11E960) moves the whole tribe first (DEC:166432), then writes the code to the last command
        /// (+0x398) of each member whose type can dig, the Skirmisher among them (cases 7 and 6,
        /// DEC:166413-166456). SkirmisherUpdate's state 0 then digs or fills (DEC:212572-212625).
        /// </summary>
        public const int DigCommand = 6, FillCommand = 7;

        /// <summary>
        /// 3, "move here". The tribe move writes it to every unit it moves (FUN_18011b520,
        /// DEC:164538), and SkirmisherUpdate's state 0 writes it back when it finds no moat work to
        /// reach (DEC:212598 and 212616). A Vanguard left with it stands where the order's move took
        /// it, as a unit type that cannot dig does.
        /// </summary>
        public const int NoMoatCommand = 3;

        /// <summary>The dig and fill states, 124 and 125, and their aliases 12 and 13 (CARRIER_SKIRMISHER.md).</summary>
        public const int DigState = 124, FillState = 125, DigAlias = 12, FillAlias = 13;

        public static bool IsMoatCommand(int command) => command == DigCommand || command == FillCommand;

        public static bool IsMoatState(int state) =>
            state == DigState || state == FillState || state == DigAlias || state == FillAlias;
    }
}
