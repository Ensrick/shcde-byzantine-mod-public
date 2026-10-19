// Private fixture oracle. Does not call either production cheer selector.
// Native authority: CrusaderDE.dll SHA-256
// FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2.
// Retained exports/decompiled-functions.c: Archer 183856-183878;
// Spearman 185672-185704; Swordsman 187850-187876;
// Maceman 187151-187177; Knight 188347-188375;
// Arabian Swordsman 208206-208233; common direction update 218700-218711.
// Formula results below are zero-based slots: native image minus one.
// The explicit 28-pose tables preserve the existing developer audition policy;
// they do not claim full native phase order, repetition, or simulation timing.
internal static class NativeStockCheerChecks
{
    internal const int TotalUpdates = 140;
    private const int UpdatesPerPose = 5;

    // Each row is { GM, first accepted native idle slot, last accepted slot }.
    // Archer state-8 sit table 0x32DCB8 adds 704-714 (DEC183913-183925).
    // Knight odd idle table 0x32F480 includes phase 13, adding 1200-1207
    // under the state-1 formula at DEC188332-188337.
    internal static readonly int[][] Domains =
    {
        new[] { 18, 688, 714 },
        new[] { 39, 544, 559 },
        new[] { 39, 1688, 1719 },
        new[] { 42, 128, 223 },
        new[] { 43, 416, 447 },
        new[] { 44, 384, 479 },
        new[] { 44, 1104, 1207 },
        new[] { 195, 320, 335 }
    };

    // Logical native phases, including the selector's deliberate shortened loops.
    private static readonly int[] ArcherAudition =
    {
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 11, 10,
        9, 8, 7, 6, 5, 4, 3, 2, 1, 2, 3, 4, 5, 6
    };

    // Native even-index victory table RVA 0x32EFF0; the native odd-index
    // table is shorter. The existing audition deliberately uses this table.
    private static readonly int[] SpearmanAudition =
    {
        1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 6, 7, 8,
        7, 6, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16
    };

    // Native RVA 0x32F078 is 1-16 once; the fixed audition repeats it.
    private static readonly int[] SwordsmanAudition =
    {
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14,
        15, 16, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12
    };

    // Native RVA 0x32E438 is 1-16,15-1. The existing 28-pose audition
    // deliberately peaks at 14 twice and returns to 1.
    private static readonly int[] MacemanAudition =
    {
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14,
        14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1
    };

    // Native RVA 0x32F500 has a reversal motif. This ascending audition
    // remains intentional; only its stock slot coordinates are corrected.
    private static readonly int[] KnightAudition =
    {
        13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 13, 14,
        15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 13, 14, 15, 16
    };

    // Native RVA 0x330500 repeats this 32-entry motif three times.
    // Audition motif[4:] removes four redundant opening phase-1 holds,
    // preserving every subsequent phase change and terminal phase 16.
    private static readonly int[] ArabianNativeMotif =
    {
        1, 1, 1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
        11, 10, 9, 8, 7, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16
    };

    internal static int NativeChimp(int gm)
    {
        switch (gm)
        {
            case 18: return 22;
            case 39: return 24;
            case 42: return 27;
            case 43: return 26;
            case 44: return 28;
            case 195: return 75;
            default: return -1;
        }
    }

    internal static bool ExpectedSlot(int gm, int nativeSlot, int update,
        int relativeFacing, out int slot)
    {
        slot = -1;
        if (update < 0 || update >= TotalUpdates ||
            relativeFacing < 0 || relativeFacing > 7) return false;

        bool admitted = false;
        foreach (int[] domain in Domains)
            if (gm == domain[0] && nativeSlot >= domain[1] && nativeSlot <= domain[2])
            {
                admitted = true;
                break;
            }
        if (!admitted) return false;

        int pose = update / UpdatesPerPose;
        int pair = relativeFacing / 2;
        // r_Direction is already camera-relative (GameUnit+0x50).
        // The oracle must not subtract the map rotation again.
        switch (gm)
        {
            case 18:
                slot = 639 + 4 * ArcherAudition[pose] + pair;
                return true;
            case 39:
                slot = 476 + 4 * SpearmanAudition[pose] + pair;
                return true;
            case 42:
                slot = 444 + 4 * SwordsmanAudition[pose] + pair;
                return true;
            case 43:
                slot = 348 + 4 * MacemanAudition[pose] + pair;
                return true;
            case 44:
                slot = (nativeSlot >= 1104 ? 1097 : 377) +
                    8 * KnightAudition[pose] + relativeFacing;
                return true;
            case 195:
                slot = 303 + ArabianNativeMotif[pose + 4];
                return true;
            default:
                return false;
        }
    }

    internal static bool Run()
    {
        bool ok = true;
        foreach (int[] d in Domains)
            for (int native = d[1]; native <= d[2]; native++)
                for (int facing = 0; facing < 8; facing++)
                    for (int update = 0; update < TotalUpdates; update++)
                        ok &= ExpectedSlot(d[0], native, update, facing, out int expected) &&
                            ByzantineUnits.NativeStockCheerSequence.TrySlot(d[0], native, update, facing, out int actual) && actual == expected;
        foreach (int gm in new[] {18,39,42,43,44,195,40,41,190,196,208,209,210,212,214,215})
            for (int native = 0; native <= 1752; native++)
                foreach (int update in new[] {0,69,139})
                    foreach (int facing in new[] {0,7})
                    {
                        bool expected = ExpectedSlot(gm,native,update,facing,out int wanted);
                        bool actual = ByzantineUnits.NativeStockCheerSequence.TrySlot(gm,native,update,facing,out int selected);
                        ok &= actual == expected && selected == wanted;
                    }
        foreach (int[] d in Domains)
            foreach (int update in new[] {-1,140})
                for (int facing = 0; facing < 8; facing++)
                    ok &= !ByzantineUnits.NativeStockCheerSequence.TrySlot(d[0],d[1],update,facing,out int slot) && slot == -1;
        foreach (int[] d in Domains)
            foreach (int facing in new[] {-1,8})
                ok &= !ByzantineUnits.NativeStockCheerSequence.TrySlot(d[0],d[1],0,facing,out int slot) && slot == -1;
        foreach (int gm in new[] {18,39,42,43,44,195})
            foreach (int chimp in new[] {22,24,25,26,27,28,75})
                ok &= ByzantineUnits.NativeStockCheerSequence.MatchesCarrier(gm,chimp) == (NativeChimp(gm) == chimp);
        foreach (int rotation in new[] {-1,0,1,2,3,4,5,6,7,8,9})
            ok &= ByzantineUnits.NativeStockCheerSequence.IsSupportedRotation(rotation) == (rotation==1 || rotation==3 || rotation==5 || rotation==7);
        return ok;
    }
}
