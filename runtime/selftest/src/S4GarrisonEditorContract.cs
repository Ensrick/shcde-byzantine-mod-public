// Pure classification of supplied observations; these rules collect no native evidence.
using System;
using System.Collections.Generic;

namespace ByzantineSelfTest
{
    internal enum S4EventKind { Start, Mapper, Build, Validation, Spawn }
    internal struct S4Event
    {
        internal long Sequence, Return;
        internal S4EventKind Kind;
        internal int Phase, Mapper, X, Y, Size, Player;
        // S4GarrisonBindings.Sampler assigns these exact fields through the
        // qualified Expression.MemberInit bindings; C# cannot see those writes.
#pragma warning disable CS0649
        internal int Mouse;
#pragma warning restore CS0649
        internal int Type, Unknown1;
#pragma warning disable CS0649
        internal bool InGame, Constructing, Skip;
#pragma warning restore CS0649
        internal bool Free, ForceBlock;
    }
    internal readonly struct S4Area
    {
        internal readonly int X, Y, CursorX, CursorY;
        internal const int Width=17;
        // SE5cb uses an 800-grid diamond centered at400,400 for every map size.
        // Preserve the original pair's32-tile separation; native checks remain mandatory.
        internal const int EditorMapSize=160;
        internal static readonly S4Area EditorControl=new S4Area(376,376), EditorGarrison=new S4Area(408,408);
        internal S4Area(int x,int y) { X=x; Y=y; CursorX=x+8; CursorY=y+8; }
        internal bool Contains(int x,int y,int scale) => scale>0 && x>=X && y>=Y &&
            (long)x+scale<=(long)X+Width && (long)y+scale<=(long)Y+Width;
    }
    internal readonly struct S4Aux
    {
        internal readonly int Slot, Owner, Type, X, Y, Scale, Alive, ParentMainSlot;
        internal readonly uint Global;
        internal S4Aux(int slot,uint global,int owner,int type,int x,int y,int scale,int alive,int parentMainSlot)
        { Slot=slot; Global=global; Owner=owner; Type=type; X=x; Y=y; Scale=scale; Alive=alive; ParentMainSlot=parentMainSlot; }
        internal bool SameIdentity(S4Aux b) => Slot==b.Slot && Global==b.Global && Owner==b.Owner &&
            Type==b.Type && X==b.X && Y==b.Y && Scale==b.Scale && ParentMainSlot==b.ParentMainSlot;
    }
    internal readonly struct S4Building
    {
        internal readonly int Slot, Owner, Type, X, Y, Scale, Alive, Tick, Registry;
        internal readonly uint Global;
        internal readonly bool Custom;
        internal readonly IReadOnlyList<S4Aux> Grounds;
        internal S4Building(int slot,uint global,int owner,int type,int x,int y,int scale,int alive,
            int tick,int registry,bool custom,IReadOnlyList<S4Aux> grounds)
        {
            Slot=slot; Global=global; Owner=owner; Type=type; X=x; Y=y; Scale=scale; Alive=alive;
            Tick=tick; Registry=registry; Custom=custom;
            var copy=new S4Aux[grounds==null?0:grounds.Count];
            for(int i=0;i<copy.Length;i++) copy[i]=grounds[i];
            Grounds=Array.AsReadOnly(copy);
        }
        internal bool SameIdentity(S4Building b) => Slot==b.Slot && Global==b.Global && Owner==b.Owner &&
            Type==b.Type && X==b.X && Y==b.Y && Scale==b.Scale;
    }
    internal enum S4Operation { ControlArm, ControlPreview, ControlCommit, Reset, GarrisonArm, GarrisonPreview, GarrisonCommit }
    internal enum S4Step
    {
        ControlArm, ControlArming, ControlPreview, ControlPreviewing, ControlCommit, ControlCommitting,
        ControlReadback, Reset, Resetting, GarrisonArm, GarrisonArming, GarrisonPreview, GarrisonPreviewing,
        GarrisonCommit, GarrisonCommitting, GarrisonReadback, Cleanup, Complete, Refused
    }
    internal sealed class S4GarrisonEditorContract
    {
        internal const int EventLimit=128, BaselineLimit=256;
        internal S4Step Step { get; private set; }=S4Step.ControlArm;
        internal string Failure { get; private set; }
        internal int Epoch { get; private set; }
        private readonly int mapper,type,alive,owner,miss,light,heavy;
        private readonly HashSet<uint> beforeGlobals=new HashSet<uint>();
        private long boundary,lastAfter,lastStart,commitBoundary;
        private int reservedTick=-1,commitTick=-1,previewX,previewY,commitX,commitY;
        private S4Building control;
        private S4Area controlArea;
        internal S4GarrisonEditorContract(int mapperValue,int nativeType,int aliveValue,int player,
            int missType,int lightType,int heavyType,IReadOnlyList<S4Aux> beforeBuildings)
        {
            mapper=mapperValue; type=nativeType; alive=aliveValue; owner=player;
            miss=missType; light=lightType; heavy=heavyType;
            if(mapper<=0 || type<=0 || alive<=0 || owner<1 || owner>8 || miss<=0 || light<=0 || heavy<=0 ||
                miss==light || miss==heavy || light==heavy || miss==type || light==type || heavy==type)
            { Abort("Invalid exact native identities"); return; }
            if(beforeBuildings==null || beforeBuildings.Count>BaselineLimit)
            { Abort("Missing or oversized native baseline"); return; }
            var slots=new HashSet<int>();
            foreach(var b in beforeBuildings)
                if(b.Slot<=0 || b.Global==0 || !slots.Add(b.Slot) || !beforeGlobals.Add(b.Global))
                { Abort("Ambiguous preexisting native identities"); return; }
        }
        internal bool Abort(string problem)
        {
            if(Step==S4Step.Complete || Step==S4Step.Refused) return false;
            Failure=string.IsNullOrEmpty(problem)?"Unspecified refusal":problem; Step=S4Step.Refused; return false;
        }
        internal bool Refuse(string problem) => Abort(problem);
        private bool Expect(S4Step expected)
            => Step==expected || Abort("Out-of-order step "+Step+"; expected "+expected);
        // Reservation changes state BEFORE the adapter performs the side effect.
        internal bool Reserve(S4Operation operation,long eventBoundary,int tick)
        {
            S4Step expected,pending;
            switch(operation)
            {
                case S4Operation.ControlArm: expected=S4Step.ControlArm; pending=S4Step.ControlArming; break;
                case S4Operation.ControlPreview: expected=S4Step.ControlPreview; pending=S4Step.ControlPreviewing; break;
                case S4Operation.ControlCommit: expected=S4Step.ControlCommit; pending=S4Step.ControlCommitting; break;
                case S4Operation.Reset: expected=S4Step.Reset; pending=S4Step.Resetting; break;
                case S4Operation.GarrisonArm: expected=S4Step.GarrisonArm; pending=S4Step.GarrisonArming; break;
                case S4Operation.GarrisonPreview: expected=S4Step.GarrisonPreview; pending=S4Step.GarrisonPreviewing; break;
                case S4Operation.GarrisonCommit: expected=S4Step.GarrisonCommit; pending=S4Step.GarrisonCommitting; break;
                default: return Abort("Unknown operation");
            }
            if(!Expect(expected)) return false;
            if(eventBoundary<lastAfter || eventBoundary<0 || tick<0 || tick<reservedTick)
                return Abort("Operation boundary or tick regressed");
            boundary=eventBoundary; reservedTick=tick; Epoch++; Step=pending;
            if(operation==S4Operation.ControlCommit || operation==S4Operation.GarrisonCommit)
            { commitBoundary=boundary; commitTick=tick; }
            return true;
        }
        private string CheckEvents(IReadOnlyList<S4Event> events,long after)
        {
            if(events==null || events.Count>EventLimit || after<boundary || after<lastAfter)
                return "Missing, overflowing or regressed event interval";
            long previous=0;
            foreach(var e in events)
            {
                if(e.Sequence<=previous || e.Sequence>after || (int)e.Kind<0 || (int)e.Kind>(int)S4EventKind.Spawn ||
                    (e.Phase!=0 && e.Phase!=1)) return "Unordered, duplicate or invalid raw event";
                previous=e.Sequence;
            }
            return previous==after ? null : "After-boundary is not represented by the captured buffer";
        }
        internal bool Arm(bool custom,IReadOnlyList<S4Event> events,long after,bool returned,int action,int subaction)
        {
            if(!Expect(custom?S4Step.GarrisonArming:S4Step.ControlArming)) return false;
            string error=CheckEvents(events,after); if(error!=null) return Abort(error);
            int count=0; S4Event start=default;
            foreach(var e in events) if(e.Sequence>boundary)
            {
                if(e.Kind!=S4EventKind.Start) return Abort("Cursor arm produced a non-start event");
                count++; start=e;
            }
            if(!returned || action!=5 || subaction!=mapper || count!=1 || start.Phase!=1 ||
                start.Mapper!=mapper || start.Return<0 || start.Sequence<=lastStart)
                return Abort("Handler did not establish a distinct fresh successful stone-Barracks cursor");
            lastStart=start.Sequence; lastAfter=after;
            Step=custom?S4Step.GarrisonPreview:S4Step.ControlPreview; return true;
        }
        internal static string MapperCall(IReadOnlyList<S4Event> events,long before,long after,
            int mapper,int x,int y,int player,bool preview,bool custom)
        {
            if(events==null || events.Count>EventLimit || before<0 || after<before) return "Invalid mapper event interval";
            int pre=0,post=0; long preSequence=0,postSequence=0,previous=0;
            foreach(var e in events)
            {
                if(e.Sequence<=previous || e.Sequence>after) return "Mapper event sequence is invalid";
                previous=e.Sequence;
                if(e.Sequence<=before) continue;
                if((int)e.Kind<0 || (int)e.Kind>(int)S4EventKind.Spawn) return "Unknown raw callback kind";
                if(e.Kind==S4EventKind.Start) return "Cursor epoch changed inside mapper call";
                if(e.Phase!=0 && e.Phase!=1) return "Unknown native callback phase";
                if(e.Kind!=S4EventKind.Mapper)
                {
                    if(preview && (e.Kind==S4EventKind.Build || e.Kind==S4EventKind.Spawn))
                        return "Preview produced a build or spawn callback";
                    continue;
                }
                if(e.Mapper!=mapper || e.X!=x || e.Y!=y || e.Player!=player || e.Size!=0 || e.InGame ||
                    e.Constructing!=preview || e.Mouse!=(preview?0:1))
                    return "Observed mapper arguments differ from the exact building call";
                if(e.Phase==0)
                { pre++; preSequence=e.Sequence; if(e.Skip && (preview || !custom)) return "Unexpected pre-suppressed native mapper"; }
                else
                { post++; postSequence=e.Sequence; if(e.Skip!=(!preview && custom)) return "SDK final SkipOriginal differs"; }
            }
            return pre==1 && post==1 && preSequence<postSequence ? null : "Missing, reversed or duplicate mapper Pre/Post";
        }
        internal bool Mapper(bool custom,bool preview,IReadOnlyList<S4Event> events,long after,int x,int y,int player)
        {
            var expected=custom?(preview?S4Step.GarrisonPreviewing:S4Step.GarrisonCommitting):
                (preview?S4Step.ControlPreviewing:S4Step.ControlCommitting);
            if(!Expect(expected)) return false;
            string error=CheckEvents(events,after) ?? MapperCall(events,boundary,after,mapper,x,y,player,preview,custom);
            if(error!=null) return Abort(error);
            if(player!=owner) return Abort("Mapper player differs from the admitted owner");
            if(x<0 || y<0 || (!preview && (x!=previewX || y!=previewY)))
                return Abort("Committed cursor differs from the observed preview");
            if(custom && !preview)
            {
                error=CustomBuildInputs(events,boundary,after,mapper,x,y,player);
                if(error!=null) return Abort(error);
            }
            if(preview) { previewX=x; previewY=y; }
            else { commitX=x; commitY=y; }
            lastAfter=after;
            Step=custom?(preview?S4Step.GarrisonCommit:S4Step.GarrisonReadback):
                (preview?S4Step.ControlCommit:S4Step.ControlReadback);
            return true;
        }
        // The first captured outer Pre is at this observer's subscriber position.
        // The final outer Post is reconstructed by SE5cb from public call inputs.
        // Neither is a final-native-argument trace or proof of later-writer absence.
        // Do not assume Native Original cannot produce additional nested Build rows.
        internal static string CustomBuildInputs(IReadOnlyList<S4Event> events,long before,long after,
            int mapper,int cursorX,int cursorY,int player)
        {
            S4Event firstPre=default,lastPost=default; bool hasPre=false,hasPost=false;
            if(events==null || cursorX<2 || cursorY<2) return "Custom public-prefab inputs are unavailable";
            foreach(var e in events)
            {
                if(e.Sequence<=before || e.Sequence>after || e.Kind!=S4EventKind.Build) continue;
                if(e.Phase==0 && !hasPre) { firstPre=e; hasPre=true; }
                if(e.Phase==1) { lastPost=e; hasPost=true; }
            }
            bool Matches(S4Event e) => e.Player==player && e.Mapper==mapper &&
                e.X==cursorX-2 && e.Y==cursorY-2 && e.Size==5 && e.Unknown1==0 && e.Free;
            return hasPre && hasPost && firstPre.Sequence<lastPost.Sequence && Matches(firstPre) && Matches(lastPost)
                ? null : "Custom public-prefab captured Pre/original-input echo Post is missing, reversed or differs";
        }
        internal bool Reset(IReadOnlyList<S4Event> events,long after,int action)
        {
            if(!Expect(S4Step.Resetting)) return false;
            string error=CheckEvents(events,after); if(error!=null) return Abort(error);
            int count=0; S4Event start=default;
            foreach(var e in events) if(e.Sequence>boundary)
            {
                if(e.Kind!=S4EventKind.Start) return Abort("Cancel produced a non-start event");
                count++; start=e;
            }
            // This pinned public StopAllPlacement route emits mapper0/result-1;
            // arming has its separate nonnegative-result guard above.
            if(action!=0 || count!=1 || start.Phase!=1 || start.Mapper!=0 || start.Return!=-1 || start.Sequence<=lastStart)
                return Abort("Cancel did not establish a distinct mapper-zero epoch");
            lastStart=start.Sequence; lastAfter=after; Step=S4Step.GarrisonArm; return true;
        }
        private string NativeParts(S4Building b,S4Area area,bool custom,bool fresh)
        {
            if(area.X<0 || area.Y<0 || b.Slot<=0 || b.Global==0 || b.Owner!=owner || b.Type!=type ||
                b.Alive!=alive || b.Custom!=custom || b.Scale!=5 || b.X!=area.CursorX-2 || b.Y!=area.CursorY-2 ||
                !area.Contains(b.X,b.Y,b.Scale) || (fresh && beforeGlobals.Contains(b.Global)))
                return "Main identity, freshness, owner, footprint or live state differs";
            if(b.Grounds==null || b.Grounds.Count!=3) return "Native auxiliary count is not exactly three";
            var slots=new HashSet<int>{b.Slot}; var globals=new HashSet<uint>{b.Global}; var types=new HashSet<int>();
            foreach(var g in b.Grounds)
                if(g.Slot<=0 || g.Global==0 || g.Owner!=owner || g.Alive!=alive || g.ParentMainSlot!=b.Slot ||
                    !area.Contains(g.X,g.Y,g.Scale) || (g.Type!=miss && g.Type!=light && g.Type!=heavy) ||
                    !slots.Add(g.Slot) || !globals.Add(g.Global) || !types.Add(g.Type) ||
                    (fresh && beforeGlobals.Contains(g.Global)))
                    return "Native auxiliary identity, linkage, freshness, type or footprint differs";
            return null;
        }
        private static bool SameParts(S4Building a,S4Building b)
        {
            if(!a.SameIdentity(b) || a.Grounds==null || b.Grounds==null || a.Grounds.Count!=b.Grounds.Count) return false;
            foreach(var x in a.Grounds)
            {
                bool found=false;
                foreach(var y in b.Grounds) if(x.SameIdentity(y)) { found=true; break; }
                if(!found) return false;
            }
            return true;
        }
        private static bool Aliases(S4Building a,S4Building b)
        {
            if(a.Slot==b.Slot || a.Global==b.Global) return true;
            foreach(var x in a.Grounds)
            {
                if(x.Slot==b.Slot || x.Global==b.Global) return true;
                foreach(var y in b.Grounds) if(x.Slot==y.Slot || x.Global==y.Global) return true;
            }
            foreach(var y in b.Grounds) if(a.Slot==y.Slot || a.Global==y.Global) return true;
            return false;
        }
        private string SpawnJoin(S4Building b,IReadOnlyList<S4Event> events)
        {
            int count=0; var seen=new HashSet<int>();
            foreach(var e in events)
            {
                if(e.Sequence<=commitBoundary || e.Kind!=S4EventKind.Spawn || e.Phase!=1) continue;
                count++;
                if(e.Return<=0 || e.Return>int.MaxValue || e.Player!=owner || !seen.Add((int)e.Return))
                    return "Spawn Post has an invalid, duplicate or foreign identity";
                bool match=e.Return==b.Slot && e.Type==b.Type && e.X==b.X && e.Y==b.Y && e.Size==b.Scale;
                foreach(var g in b.Grounds)
                    if(e.Return==g.Slot && e.Type==g.Type && e.X==g.X && e.Y==g.Y && e.Size==g.Scale) match=true;
                if(!match) return "Spawn Post does not join the exact reacquired main/auxiliary records";
            }
            return count==4 ? null : "Exactly four fresh matching Spawn Post records are required";
        }
        internal bool Readbacks(bool custom,S4Area area,S4Building first,S4Building second,
            S4Building controlAgain,IReadOnlyList<S4Event> events)
        {
            if(!Expect(custom?S4Step.GarrisonReadback:S4Step.ControlReadback)) return false;
            if(area.CursorX!=commitX || area.CursorY!=commitY)
                return Abort("Readback area differs from the committed cursor");
            long after=events==null || events.Count==0?0:events[events.Count-1].Sequence;
            string error=CheckEvents(events,after) ?? NativeParts(first,area,custom,true) ?? NativeParts(second,area,custom,true);
            if(error!=null) return Abort(error);
            if(first.Tick<=commitTick || second.Tick<=first.Tick || !SameParts(first,second))
                return Abort("Independent main/auxiliary samples are stale or changed");
            error=SpawnJoin(first,events); if(error!=null) return Abort(error);
            lastAfter=after;
            if(!custom)
            {
                if(first.Registry!=first.Slot || second.Registry!=first.Slot) return Abort("Ordinary registry does not own the control");
                control=second; controlArea=area; reservedTick=second.Tick; Step=S4Step.Reset; return true;
            }
            error=NativeParts(controlAgain,controlArea,false,true);
            if(error!=null || !SameParts(control,controlAgain) || controlAgain.Tick<=commitTick ||
                controlAgain.Tick<second.Tick || controlAgain.Registry!=control.Slot ||
                first.Registry!=control.Slot || second.Registry!=control.Slot || Aliases(control,second))
                return Abort("Ordinary control was not freshly reacquired unchanged or aliases the Garrison");
            reservedTick=controlAgain.Tick; Step=S4Step.Cleanup; return true;
        }
        internal bool FinishCleanup(bool detached,int inFlight,int faults,bool overflow)
        {
            if(!Expect(S4Step.Cleanup)) return false;
            if(!detached || inFlight!=0 || faults!=0 || overflow)
                return Abort("Observer cleanup is not detached, quiescent and fault-free");
            Step=S4Step.Complete; return true;
        }
    }
}
