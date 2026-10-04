using System;
using System.Collections.Generic;

namespace ByzantineFlamePrototype
{
    public sealed class StreamBurstProfile
    {
        // Experimental common-unit geometry, not finalized recruitment balance.
        public int SimulationHz=40,EmissionTicks=36,TravelLifetimeTicks=30,PulseTicks=4,DamagePerPulse=100;
        public double Speed=3.2;
        public bool FriendlyFire;
        public void Validate()
        {
            if(SimulationHz<=0||EmissionTicks<=0||EmissionTicks>400||TravelLifetimeTicks<=0||TravelLifetimeTicks>400||
                PulseTicks<=0||DamagePerPulse<=0||!FlameProfile.Finite(Speed)||Speed<=0)throw new ArgumentException("Invalid burst profile.");
        }
    }
    public readonly struct FireHitIntent
    {
        public readonly int SourceGlobalId,SourceOwner,VictimSlot,VictimGlobalId,Amount;
        public FireHitIntent(int source,int owner,StreamBody victim,int amount)
        { SourceGlobalId=source;SourceOwner=owner;VictimSlot=victim.Slot;VictimGlobalId=victim.GlobalId;Amount=amount; }
    }
    public sealed class StreamPulse
    {
        public readonly StreamPath Path;
        public readonly StreamTrace Trace;
        public readonly double ActiveStart,ActiveEnd;
        public readonly List<FireHitIntent> Hits=new List<FireHitIntent>();
        // Contact candidates only; not an ignition roll or native fire creation.
        public readonly List<StreamSolid> IgnitionCandidates=new List<StreamSolid>();
        public StreamPulse(StreamPath path,StreamTrace trace,double start,double end)
        { Path=path;Trace=trace;ActiveStart=start;ActiveEnd=end; }
    }
    public sealed class StreamBurst
    {
        public const string Identity="byzantine:fire_siphoner";
        private readonly StreamBurstProfile profile;
        private StreamPath path;
        private int global,owner;
        private long attackToken,started,lastTick;
        private bool active,hasBegun;
        private readonly HashSet<string> contactsSeen=new HashSet<string>(StringComparer.Ordinal);
        public StreamBurst(StreamBurstProfile profile) { this.profile=profile??throw new ArgumentNullException(nameof(profile));profile.Validate(); }
        public bool Begin(string identity,int exactGlobal,int sourceOwner,long token,long tick,StreamPath committedPath)
        {
            if(identity!=Identity||exactGlobal<=0||sourceOwner<=0||token<=0||tick<0||committedPath==null) return false;
            if(hasBegun&&global==exactGlobal&&token<=attackToken) return false;
            if(active) return false;
            global=exactGlobal;owner=sourceOwner;attackToken=token;started=lastTick=tick;path=committedPath;
            active=hasBegun=true;firstSampled=false;contactsSeen.Clear();return true;
        }
        public StreamPulse Step(string identity,int exactGlobal,int sourceOwner,long tick,bool alive,bool attackValid,
            bool stationary,IStreamMap map,IReadOnlyList<StreamBody> bodies)
        {
            if(!active)return null;
            if(identity!=Identity||exactGlobal!=global||sourceOwner!=owner||!alive||!attackValid||!stationary||tick<lastTick)
            { Cancel();return null; }
            if(tick==lastTick&&tick!=started)return null;
            // First emission tick can be sampled once; repainting it is also a no-op.
            if(tick==lastTick&&firstSampled)return null;
            firstSampled=true;lastTick=tick;long elapsed=tick-started;
            if(elapsed>=profile.EmissionTicks+profile.TravelLifetimeTicks) { Cancel();return null; }
            if(map==null||bodies==null) { Cancel();return null; }
            // Never repay skipped ticks with a burst of damage against a new map
            // snapshot. The caller supplies each simulation tick when live.
            StreamTrace trace;
            try { trace=WorldStream.Trace(path,map); }
            catch { Cancel();throw; } // host logs failure; no stale active effect
            double back=elapsed<profile.EmissionTicks?0:profile.Speed*(elapsed-profile.EmissionTicks+1)/profile.SimulationHz;
            double front=Math.Min(path.Range,profile.Speed*Math.Min(elapsed,profile.TravelLifetimeTicks-1)/profile.SimulationHz);
            var pulse=new StreamPulse(path,trace,back,Math.Min(front,trace.ClearDistance));
            if(pulse.ActiveEnd-back<1e-7)return pulse;
            if(elapsed%profile.PulseTicks==0)
            {
                var victims=new HashSet<int>();
                foreach(StreamBody body in bodies)
                {
                    if(!body.AuthorizedDamageTarget||body.GlobalId==global||(!profile.FriendlyFire&&body.Owner==owner)||!victims.Add(body.GlobalId))continue;
                    if(WorldStream.Intersects(path,body,back,pulse.ActiveEnd))pulse.Hits.Add(new FireHitIntent(global,owner,body,profile.DamagePerPulse));
                }
            }
            if(front>=trace.ClearDistance&&back<=trace.ClearDistance)
                foreach(StreamSolid solid in trace.Contacts)
                {
                    string key=((int)solid.Kind)+":"+solid.StableId;
                    if(solid.CanIgnite&&contactsSeen.Add(key))pulse.IgnitionCandidates.Add(solid);
                }
            return pulse;
        }
        private bool firstSampled;
        public void Cancel() { active=false;path=null;firstSampled=false;contactsSeen.Clear(); }
        public void ResetForMap() { Cancel();hasBegun=false;global=0;owner=0;attackToken=0; }
    }
}
