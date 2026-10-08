using System;

namespace ByzantineUnits
{
    /// <summary>
    /// Native requests that miss our authored layout (the celebrates, and the Vanguard's idles),
    /// corrected per carrier file. A remap
    /// of slots that other animations also request is gated on the unit's AI state (see
    /// <see cref="EffectiveState"/>) as well as the slot. The sprite hook still compares the native
    /// slot for its conflict guard; only the art it draws comes from the remapped slot. No Unity
    /// types, so the offline checks run the same code.
    /// </summary>
    public static class SlotRemap
    {
        /// <summary>CARRIER_KNIGHT.md, "Celebrate (state 3)": the Knight's celebrate AI state.</summary>
        public const int KnightCelebrateState = 3;
        /// <summary>CARRIER_ARCHER.md, "Celebrate (state 7)": the Archer's celebrate AI state.</summary>
        public const int ArcherCelebrateState = 7;
        /// <summary>CARRIER_SKIRMISHER.md, "Idle (states 8 and 11)": the Skirmisher's alert and relaxed idle states.</summary>
        public const int SkirmisherAlertState = 8, SkirmisherRelaxedState = 11;
        /// <summary>Loop A and loop B of each Skirmisher idle kit are 16 phases (128 slots) apart.</summary>
        public const int SkirmisherLoopOffset = 128;
        /// <summary>CARRIER_SKIRMISHER.md, "Attack a building (state 107)": the thrust's slots 512-639.</summary>
        public const int SkirmisherBuildingAttackState = 107, SkirmisherThrustFirst = 512, SkirmisherThrustLast = 639;
        /// <summary>
        /// The building attack sounds its hit on phase 8, the Vanguard's thrust meets the target on
        /// phase 12, so state 107 draws each phase 4 later.
        /// </summary>
        public const int SkirmisherBuildingHitShift = 4;
        public const int KnightGm = 44, ArcherGm = 18, SkirmisherGm = 212;

        /// <summary>
        /// The slot of our atlas to draw for a native request. <paramref name="facing"/> is the
        /// unit's live facing, 0-7. <paramref name="hasFrame"/> says whether our atlas has a frame
        /// at a slot; a remap never picks a slot without one, and an unmapped or unmatched request
        /// returns the native slot (per-slot fallback as usual).
        /// </summary>
        public static int ArtSlot(int gm, int nativeSlot, int aiState, int facing, Func<int, bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            // Knight, CARRIER_KNIGHT.md "Celebrate (state 3)" and KnightUpdate case 3 (DEC:188347-188376):
            // image = facing + 8 x phase + 0x17A (0x44A for odd unit indices), phases 13-24, so slots
            // 481-576 and 1201-1296, one after the authored 480-575 and 1200-1295: every celebrate frame
            // would show the neighbouring facing, and phase 24 facing 7 the first melee frame. 576 and
            // 1296 are real melee slots (states 106 and 107) too, hence the state gate. The pass ends
            // without a new image, so there is no end-of-pass request to correct.
            if (gm == KnightGm && aiState == KnightCelebrateState &&
                ((nativeSlot >= 481 && nativeSlot <= 576) || (nativeSlot >= 1201 && nativeSlot <= 1296)) &&
                hasFrame(nativeSlot - 1))
                return nativeSlot - 1;
            if (gm == ArcherGm)
            {
                // Archer, CARRIER_ARCHER.md "Celebrate (state 7)" and ArcherUpdate case 7
                // (DEC:183869-183878): during a pass image = facing / 2 + 0x280 + 4 x phase, so slot
                // 639 + 4 x phase + pair (643-690); our Sentinel frame for phase p, pair h sits at that
                // requested slot. At the end of a pass image = facing / 2 + 0x281, so slot 640 + pair
                // (640-643): pairs 0-2 would draw stock art there, so they get their phase 1 at 643-645.
                // That end request is the only native request of 640-642, so the slot alone decides
                // and no state gate can flicker at the change of state.
                if (nativeSlot >= 640 && nativeSlot <= 642 && hasFrame(nativeSlot + 3)) return nativeSlot + 3;
                // Pair 3's end request is 643, the same slot as pair 0's phase 1, so the slot cannot
                // tell them apart; in state 7 draw phase 1 of the live facing pair (facing / 2, the
                // game's own halving), read from r_Direction as the Expansion mod's Archer route does
                // (runtime-research/PrivateSpriteRuntime.cs, TryReadContext). A unit that turned since
                // the request also gets the pose of the way it now faces.
                if (aiState == ArcherCelebrateState && nativeSlot == 643)
                {
                    int pair = (facing & 7) / 2;
                    if (pair > 0 && hasFrame(643 + pair)) return 643 + pair;
                }
                // Phase 12 of pairs 1-3 requests 688-690, the first idle frames, which the idles
                // (states 8 and 11) need, hence the state gate. Those three frames belong at 640-642,
                // which nothing draws directly once the end-of-pass requests above are moved. Until
                // they are in the atlas, phase 11 of the same pair (684-686) stands in, so the cheer
                // never shows an idle pose.
                if (aiState == ArcherCelebrateState && nativeSlot >= 688 && nativeSlot <= 690)
                {
                    if (hasFrame(nativeSlot - 48)) return nativeSlot - 48;
                    if (hasFrame(nativeSlot - 4)) return nativeSlot - 4;
                }
            }
            // Skirmisher (the Vanguard), CARRIER_SKIRMISHER.md "Idle (states 8 and 11)": the alert idle
            // (state 8) plays loop A for odd unit indices and loop B for even ones (RVA 0x179DE7 and
            // 0x179DF3). Our loop B is the relaxed posture of state 11, with its clips (RelaxedIdle), so
            // in state 8 a loop B request (phases 17-32 of either kit) draws the same step of loop A,
            // 16 phases earlier, and every alert Vanguard stands on guard.
            if (gm == SkirmisherGm && aiState == SkirmisherAlertState && RelaxedIdle.IsLoopB(nativeSlot, out _, out _) &&
                hasFrame(nativeSlot - SkirmisherLoopOffset))
                return nativeSlot - SkirmisherLoopOffset;
            // Each pass of loop B ends with one update of the end-of-pass frame, loop A's first frame
            // (RelaxedIdle.IsEndOfPass: DEC:213022, the table at RVA 0x3210D8 ending in 0). In the
            // relaxed idle it would flash the on-guard pose between two relaxed passes, so in state 11
            // it draws loop B's first pose, 128 slots later. A playing clip draws its own phase instead.
            if (gm == SkirmisherGm && aiState == SkirmisherRelaxedState && RelaxedIdle.IsEndOfPass(nativeSlot, out _) &&
                hasFrame(nativeSlot + SkirmisherLoopOffset))
                return nativeSlot + SkirmisherLoopOffset;
            // The building attack (state 107) plays the thrust's slots 512-639: slot = 8 x phase +
            // 504 + facing, phases 1-16 (table 0x320FF8), 2 updates each. At the end of a pass it
            // draws phase 1's slot again (DEC:213254-213256). Its hit sound comes when the counter
            // reaches 7, on phase 8 (DEC:213262-213273), which is the Vanguard's held pull-back; his
            // blade meets the target on phase 12. So in state 107 each request draws the phase 4
            // later, wrapping 13-16 to 1-4. The loop keeps its order, and the sound comes on phase 12.
            if (gm == SkirmisherGm && aiState == SkirmisherBuildingAttackState &&
                nativeSlot >= SkirmisherThrustFirst && nativeSlot <= SkirmisherThrustLast)
            {
                int phase = (nativeSlot - (SkirmisherThrustFirst - 8)) >> 3; // 1-16; 504 is a multiple of 8
                int shifted = (phase - 1 + SkirmisherBuildingHitShift) % 16 + 1;
                int slot = 8 * shifted + (SkirmisherThrustFirst - 8) + (nativeSlot & 7);
                if (hasFrame(slot)) return slot;
            }
            return nativeSlot;
        }

        /// <summary>The name of the correction a remapped request came from, for the sprite route's log.</summary>
        public static string Describe(int gm, int aiState) =>
            gm != SkirmisherGm ? "celebrate" :
            aiState == SkirmisherAlertState ? "alert idle" :
            aiState == SkirmisherRelaxedState ? "relaxed idle end-of-pass" :
            aiState == SkirmisherBuildingAttackState ? "building attack" : "remapped";

        /// <summary>
        /// The state that owns the image on show. State 0 is where both carriers decide their next
        /// state and it writes no image (ArcherUpdate DEC:183387-183510, KnightUpdate
        /// DEC:188285-188314), so while a unit is in state 0 its image still belongs to the state
        /// before; carrying that state through 0 keeps a cheer's last frame from flipping to the
        /// uncorrected slot for the update the unit spends deciding.
        /// </summary>
        public static int EffectiveState(int liveState, int lastNonZeroState) =>
            liveState == 0 ? lastNonZeroState : liveState;

        /// <summary>
        /// True when <see cref="ArtSlot"/> can move this request in some AI state or facing. The
        /// sprite route re-checks such a request whenever the unit's state may have changed, because the game
        /// does not repaint while the image number stays the same (GameMap.addUpdateChimp, noted in
        /// the Expansion mod's HOBILAR_RUNTIME_ROUTE.md): the Knight's last celebrate request 576 is
        /// also the first melee frame, and an even-index Skirmisher keeps its loop B image when it
        /// turns from relaxed (11) to alert (8).
        /// </summary>
        public static bool MayRemap(int gm, int nativeSlot) =>
            (gm == KnightGm && ((nativeSlot >= 481 && nativeSlot <= 576) || (nativeSlot >= 1201 && nativeSlot <= 1296))) ||
            (gm == ArcherGm && ((nativeSlot >= 640 && nativeSlot <= 643) || (nativeSlot >= 688 && nativeSlot <= 690))) ||
            (gm == SkirmisherGm && (RelaxedIdle.IsLoopB(nativeSlot, out _, out _) || RelaxedIdle.IsEndOfPass(nativeSlot, out _) ||
                (nativeSlot >= SkirmisherThrustFirst && nativeSlot <= SkirmisherThrustLast)));
    }
}
