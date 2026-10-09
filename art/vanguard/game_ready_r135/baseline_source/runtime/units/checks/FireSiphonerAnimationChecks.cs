using System;
using ByzantineUnits;

internal static class FireSiphonerAnimationChecks
{
    internal static void Check(Action<bool, string> report)
    {
        Func<int, bool> complete = s => s >= 0 && s <= FireSiphonerAnimation.MaxSlot;
        FireSiphonerAnimation.State state = default;
        int Slot(long tick, int owner, int native, int facing = 3, int speed = 2, int band = 0, int cheer = -1,
            int global = 3) => FireSiphonerAnimation.ArtSlot(ref state, tick, global, owner,
                native, facing, speed, band, cheer, complete);

        bool directions = true;
        for (int f = 0; f < 8; f++)
        {
            state = default;
            directions &= Slot(100, 8, 640, f) == FireSiphonerAnimation.ReadyFirst + f;
            state = default;
            directions &= Slot(100, 11, 655, f) == FireSiphonerAnimation.RestFirst + f;
        }
        report(directions, "Fire Siphoner: both private idles use all eight exact live facings");
        state = default;
        int start = Slot(100, 11, 655);
        int next = Slot(110, 11, 655);
        bool pause = next != start;
        for (int i = 0; i < 100; i++) pause &= Slot(110, 11, 655) == next;
        report(pause, "Fire Siphoner: frozen native idle image advances on simulation ticks; repeated/paused paints do not advance");
        report(Slot(111,108,655)==next && Slot(130,109,655)==next,
            "Fire Siphoner: native freeze/fade states retain the last private pose rather than reverting to front-only art");
        state = default;
        Slot(0, 11, 655);
        bool fidget = Slot(599, 11, 655) < FireSiphonerAnimation.InspectionFirst &&
            Slot(600, 11, 655) == FireSiphonerAnimation.InspectionFirst + 3 &&
            Slot(839, 11, 655) == FireSiphonerAnimation.InspectionFirst + 8*47 + 3 &&
            Slot(840, 11, 655) == FireSiphonerAnimation.RestFirst + 3;
        report(fidget, "Fire Siphoner: full six-second inspection after three five-second rests, with the last pose retained");
        report(Slot(900, 8, 640) == FireSiphonerAnimation.ReadyFirst + 3,
            "Fire Siphoner: alert interrupts the relaxed fidget immediately");
        state = default;
        bool run = Slot(0, 2, 0, speed:2) == 0 && Slot(1, 2, 8, speed:3) > 1255 &&
            Slot(2, 105, 16, speed:2) == 16 && Slot(3, 104, 680, speed:4) == 680;
        report(run, "Fire Siphoner: reserve run requires modified base speed and a walk state; ladder/death slots never run");
        state = default;
        bool melee = true;
        for (int p = 0; p < 32; p++) melee &= Slot(p*3, 106, 128+p*8+3) == 128+p*8+3;
        for (int p = 0; p < 32; p++)
        {
            int expected = FireSiphonerAnimation.VerticalFirst+p*8+3;
            melee &= Slot(96+p*3, 106, 128+p*8+3) == expected &&
                Slot(96+p*3, 106, 128+p*8+3) == expected;
        }
        melee &= Slot(192, 106, 131) == 131;
        report(melee, "Fire Siphoner: whole native combat passes alternate the two bashes; repaints cannot switch the action");
        bool death = true;
        foreach (int owner in new[] {111,112,113,114,115,116,110})
            for (int native = 680; native <= 1255; native++) death &= Slot(200, owner, native) == native;
        report(death, "Fire Siphoner: every death/corpse state stays in its approved native bank");
        state = default;
        bool pitch = Slot(0, 5, 384+18*8+2, facing:2, band:-1) == FireSiphonerAnimation.AimLowFirst+18*8+2 &&
            Slot(0, 5, 384+18*8+2, facing:2, band:1) == FireSiphonerAnimation.AimHighFirst+18*8+2 &&
            Slot(0, 5, 384+18*8+2, facing:2, band:0) == 384+18*8+2;
        report(pitch, "Fire Siphoner: low/middle/high retain native firing phases including projectile phase 19; no flame sprites");
        state = default;
        bool cheer = Slot(0, 11, 655, cheer:0) == FireSiphonerAnimation.CheerFirst+3 &&
            Slot(0, 11, 655, cheer:111) == FireSiphonerAnimation.CheerFirst+31*8+3 &&
            Slot(0, 106, 131, cheer:20) == 131;
        report(cheer, "Fire Siphoner: developer cheer is one complete action, only while idle; combat cannot be hidden by it");
        Slot(500, 11, 655);
        report(Slot(510, 11, 655, global:6) == FireSiphonerAnimation.RestFirst+3 &&
            Slot(1, 11, 655, global:6) == FireSiphonerAnimation.RestFirst+3,
            "Fire Siphoner: a reused global identity or reset tick rebases the animation");
        state = default;
        report(FireSiphonerAnimation.ArtSlot(ref state, 0, 3, 8, 640, 7, 2, 0, -1, s => s <= 1255) == 640,
            "Fire Siphoner: an old atlas with no private bank keeps the native replacement frame");
        int[] first = {1256,1512,1832,2216,2344,2600,2856,3112};
        int[] count = {32,40,48,16,32,32,32,32};
        bool layout = true;
        for (int i = 0; i < first.Length; i++)
            layout &= (i == 0 ? first[i] == 1256 : first[i] == first[i-1]+count[i-1]*8);
        report(layout && first[7]+count[7]*8-1 == FireSiphonerAnimation.MaxSlot,
            "Fire Siphoner: private blocks are contiguous 1256-3367 and separate from native slots 0-1255");
    }
}
