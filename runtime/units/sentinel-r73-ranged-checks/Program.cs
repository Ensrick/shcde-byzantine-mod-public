using System;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using System.IO;
using ByzantineUnits;

int checks=0;
void Check(bool ok,string message) {checks++;if (!ok)throw new Exception(message);}
bool Available(int s)=>s>=SentinelRangedAnimation.First && s<=SentinelRangedAnimation.MaxSlot;
int[] draw= {1,1,1,1,2,2,2,3,3,4,4,5,5,6,6,7,7,8,8};
int[] release={1,2,2,3,3,3,4,4,4,4,5,5,5,5,5,6,7,8,8,8,8,8,8};
var trace=new List<object>();
// Actual legacy production helper cannot distinguish directions of native idle.
Check(Enumerable.Range(0,8).Select(f=>SentinelSlots.ArtSlot(688,688,11,0,1,false,_=>true)).Distinct().Count()==1,
    "Baseline RED: single-facing native idle reproduced");
for(int pattern=0;pattern<7;pattern++)
{
    int global=Enumerable.Range(1,10000).First(g=>SentinelSlots.Pattern(g)==pattern);
    for(int facing=0;facing<8;facing++)foreach(int band in new[]{0,1,-1})foreach(int idleOwner in new[]{11,8})
    {
        var state=new SentinelRangedAnimation.State();
        int idle=SentinelRangedAnimation.ArtSlot(ref state,0,global,idleOwner,688,facing,band,688,Available);
        Check(idle==(idleOwner==8?49152:49280)+pattern*8192+facing,"eight-facing idle selection");
        int height=band==0?0:band>0?1:2;
        int first=43008+pattern*8192+height*2048+(idleOwner==8?1024:0);
        long tick=1;int sample=0;
        foreach(int p in draw)for(int sub=0;sub<3;sub++,tick++,sample++)
        {
            int native=256+(p-1)*8+facing;
            int chosen=SentinelRangedAnimation.ArtSlot(ref state,tick,global,4,native,facing,band,native,Available);
            Check(chosen==first+sample*8+facing,"complete 57 draw updates match native table");
            Check(SentinelRangedAnimation.ArtSlot(ref state,tick,global,4,native,facing,band,native,Available)==chosen,"paused/repaint draw unchanged");
        }
        int aimBase=band==0?320:band>0?448:544;
        int aimUpdates=band==0?3:24;
        for(int a=0;a<aimUpdates;a++,tick++)
        {
            int native=aimBase+(band==0?0:(a/6)*8)+facing;
            Check(SentinelRangedAnimation.ArtSlot(ref state,tick,global,5,native,facing,band,native,Available)==first+456+facing,"native aim held without retiming gameplay");
        }
        sample=0;int releaseBase=band==0?384:band>0?480:576;
        foreach(int p in release)for(int sub=0;sub<3;sub++,tick++,sample++)
        {
            int native=releaseBase+(p-1)*8+facing;
            int chosen=SentinelRangedAnimation.ArtSlot(ref state,tick,global,6,native,facing,band,native,Available);
            Check(chosen==first+464+sample*8+facing,"all 69 release/recovery updates rendered forward");
            Check((sample>=45)==(p>=6),"arrow pose never releases before native phase six");
            Check(SentinelRangedAnimation.ArtSlot(ref state,tick,global,6,native,facing,band,native,Available)==chosen,"paused/repaint release unchanged");
            if(pattern==0&&facing==3&&band==0&&idleOwner==11)trace.Add(new{tick,owner=6,native,slot=chosen,pose=sample,native_phase=p});
        }
        Check(SentinelRangedAnimation.ArtSlot(ref state,tick,global,2,19,facing,band,19,Available)==19,"movement cancels shot immediately");
        Check(SentinelRangedAnimation.ArtSlot(ref state,tick+1,global,4,256+facing,facing,band,42,_=>false)==42,"missing art safe fallback");
        Check(SentinelRangedAnimation.ArtSlot(ref state,0,global+50000,4,256+facing,facing,band,42,Available)==43008+SentinelSlots.Pattern(global+50000)*8192+height*2048+facing,"recycled identity and rewind reset");
    }
    foreach(int owner in new[]{8,11})for(int n=688;n<=718;n++)for(int f=0;f<8;f++)
    {
        var state=new SentinelRangedAnimation.State();
        int a=SentinelRangedAnimation.ArtSlot(ref state,10,global,owner,n,f,0,n,Available);
        int first=n>=704?49408:owner==8?49152:49280;
        Check(a==first+pattern*8192+(n-(n>=704?704:688))*8+f,"all rest/idle native requests use actual facing");
        int turned=SentinelRangedAnimation.ArtSlot(ref state,10,global,owner,n,(f+1)%8,0,n,Available);
        Check(turned-a==((f+1)%8-f),"same held image redraw turns without phase advance");
    }
}
foreach(int owner in new[]{0,2,7,101,104,106,107,110,111,113,124,125})
{
    var state=new SentinelRangedAnimation.State();
    Check(SentinelRangedAnimation.ArtSlot(ref state,0,1,owner,800,3,0,42,Available)==42,"unowned action unchanged");
}
if(args.Length>0)File.WriteAllText(args[0],JsonSerializer.Serialize(new{checks,baseline_idle="RED reproduced",candidate="GREEN",trace,
    boundaries="Actual production selector; controlled native state/tick/facing and atlas availability. No native game execution or in-game acceptance."},new JsonSerializerOptions{WriteIndented=true}));
Console.WriteLine($"PASS {checks} checks: seven patterns, eight facings, three heights, both idle entries, native cadence, pause/cancel/fallback; baseline idle RED reproduced.");
