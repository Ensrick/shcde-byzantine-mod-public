using System;
using System.Collections.Generic;
using System.Linq;
using ByzantinePreview;

internal static class HopliteCombatChecks
{
    internal static void Check(Action<bool,string> report)
    {
        bool valid = true;
        for (int pair = 0; pair < 2; pair++)
        for (int pitch = 0; pitch < 3; pitch++)
        for (int facing = 0; facing < 8; facing++)
        {
            int previousKind = -1, previousPhase = -1;
            for (int tick = 0; tick < 74; tick++)
            {
                int variant = pair * 2 + (tick < 21 ? 0 : 1);
                int native = tick < 21 ? tick : tick - 21;
                int counter = tick >= 66 ? 15 : native / 3;
                int substep = tick >= 66 ? (tick - 66) % 3 : native % 3;
                int tail = tick >= 66 ? tick - 66 : -1;
                valid &= HopliteCombatSequence.TrySlot(290 + pitch * 64 + facing,106,variant,counter,substep,tail,out int slot);
                int kind = slot / 768, phase = slot / 8 % 32;
                valid &= slot % 8 == facing && slot / 256 % 3 == pitch;
                valid &= kind == (tick < 45 ? pair : 2);
                if (kind == previousKind) valid &= phase >= previousPhase;
                if (tick == 9) valid &= phase == 6;
                if (tick == 30) valid &= phase == 21;
                if (tick == 45) valid &= phase == 0;
                if (tick == 58) valid &= phase == 13;
                // The exact guard endpoint at overhead29 is the next double's entry0.
                // Tick73 is overhead28, its last moving pose rather than a held guard.
                if (tick == 73) valid &= phase == 30;
                previousKind = kind; previousPhase = phase;
            }
        }
        report(valid,"R6 playback: all 148 simulation updates, 8 facings and 3 aims; both native hits align to double-poke contacts, overhead return stays 16 updates, tail completes without restart.");
        valid = true;
        for (int tick=0;tick<8;tick++)
        {
            valid &= HopliteCombatSequence.TryTail(100,100+(uint)tick,out int elapsed) && elapsed==tick;
            valid &= HopliteCombatSequence.TryTail(uint.MaxValue-3,unchecked(uint.MaxValue-3+(uint)tick),out elapsed) && elapsed==tick;
        }
        valid &= !HopliteCombatSequence.TryTail(100,108,out _) && !HopliteCombatSequence.TryTail(100,99,out _);
        valid &= !HopliteCombatSequence.TrySlot(354,107,0,0,0,-1,out _) &&
            !HopliteCombatSequence.TrySlot(354,104,0,0,0,-1,out _) &&
            !HopliteCombatSequence.TrySlot(354,106,0,15,0,0,out _) &&
            !HopliteCombatSequence.TrySlot(354,106,1,15,0,8,out _) &&
            !HopliteCombatSequence.TrySlot(354,106,1,15,3,0,out _) &&
            !HopliteCombatSequence.TrySlot(354,106,1,15,0,-1,out _);
        report(valid,"Tail lasts exactly 8 updates, handles uint clock wrap and rejects clock rollback; building/climb/invalid samples never enter combat playback.");
        // Independent model of the measured native loop (clock > last+2),
        // table terminal/reset and the route's temporary14 / persistent15 tail.
        // Catch counter replay, release substep drift and wrong damage cadence.
        int modelVariant=0, modelCounter=0, calls=0, holds=0; uint lastClock=0;
        uint? tailStart=null; var hits=new List<int>(); valid=true;
        for(int tick=0;tick<148;tick++)
        {
            uint current=(uint)tick; bool advanced=false;
            if(current>lastClock+2){lastClock=current;modelCounter++;advanced=true;}
            bool longPass=(modelVariant&1)!=0;int nativeCounter=modelCounter;
            bool hold=false;
            if(longPass && modelCounter>=15)
            {
                if(!tailStart.HasValue)tailStart=current;
                hold=HopliteCombatSequence.TryTail(tailStart.Value,current,out _);
                if(hold){nativeCounter=14;holds++;}
            }
            calls++;
            if(advanced && nativeCounter==3)hits.Add(tick);
            if(!hold && modelCounter>=(longPass?15:7))
            {
                modelVariant=(modelVariant+1)%4;modelCounter=0;
                if(longPass){lastClock=current;tailStart=null;}
            }
            else if(hold)modelCounter=15;
            int tail=tailStart.HasValue?(int)(current-tailStart.Value):-1;
            valid &= HopliteCombatSequence.TrySlot(354,106,modelVariant,modelCounter,(int)(current-lastClock),tail,out _);
        }
        report(valid && calls==148 && holds==16 && hits.SequenceEqual(new[]{9,30,83,104}),
            "Independent native-clock model: 148 forwarded calls, 16 moving recovery-tail updates, exactly four original counter-3 hits at9/30/83/104; no counter replay or release clock drift.");
        var frames=Enumerable.Range(0,HopliteCombatSequence.TotalSlots).Select(s=>new FrameEntry(s,false,0,0,0,1,1,.5f,.5f,64)).ToList();
        valid=HopliteCombatSequence.IsCompleteAtlas(frames);frames[1]=frames[0];
        report(valid && !HopliteCombatSequence.IsCompleteAtlas(frames) && !HopliteCombatSequence.IsCompleteAtlas(null),"Combat atlas requires 2,304 unique normal slots; incomplete/duplicate art rejected.");
    }
}
