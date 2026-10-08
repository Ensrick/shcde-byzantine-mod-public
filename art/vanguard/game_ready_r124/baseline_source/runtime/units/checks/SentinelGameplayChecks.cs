using System;
using System.Linq;
using ByzantineUnits;

internal static class SentinelGameplayChecks
{
    internal static void Check(Action<bool,string> report)
    {
        int[] travel = {2,101,105,122,123,124,125};
        report(Enumerable.Range(0,150).All(s => SentinelGameplayRule.TravelState(s) == travel.Contains(s)),
            "Sentinel: walking route excludes ladder, idle, ranged, melee and death states");
        bool phases = true;
        for(int v=-1;v<=3;v++) for(int c=-1;c<=12;c++) for(int f=-1;f<=8;f++)
            phases &= SentinelGameplayRule.SweepSlot(v,c,f) == (v==1 && c>=0 && c<6 && f>=0 && f<8 ? 840+c*8+f : -1);
        report(phases,"Sentinel: alternate plays six forward entries across eight facings; primary and building attack preserved");
        bool audio = true;
        for(int cue=0;cue<329;cue++)
        {
            var row=new byte[42];
            void Put(int at,int n) {row[at]=(byte)n;row[at+1]=(byte)(n>>8);}
            Put(0,16);Put(2,12);Put(4,25);Put(6,cue);Put(0x16,-1);Put(0x18,-1);Put(0x1A,1);
            var before=(byte[])row.Clone();
            bool changed=SentinelGameplayRule.RouteKillRecord(row,12,25,10,24);
            int target=cue==118?240:cue==153?241:cue==187?242:cue;
            audio &= changed==(target!=cue) && (row[6]|row[7]<<8)==target;
            audio &= Enumerable.Range(0,42).Where(i=>i!=6&&i!=7).All(i=>row[i]==before[i]);
            audio &= !SentinelGameplayRule.RouteKillRecord(before,13,25,10,24);
        }
        report(audio,"Sentinel: only three fatal weapon cues change; all 329 other cue routes/record fields and wrong positions preserved");
    }
}
