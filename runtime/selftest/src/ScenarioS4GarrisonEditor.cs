// Finite S4: ordinary Barracks, public cancel, actual Garrison handler, readback.
// Test-only; no desktop input, new hook, direct variant creation or native repair.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using R3;
using SHCDESE.API;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Buildings;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineSelfTest
{
    internal sealed unsafe class ScenarioS4GarrisonEditor : IDisposable
    {
        internal const string CheckInputs="S4 exact Garrison controller admitted";
        internal const string CheckControl="S4 ordinary Barracks control retained";
        internal const string CheckGarrison="S4 actual Imperial Garrison editor placement";
        internal const string CheckCleanup="S4 observers detached and quiescent";
        private enum Phase { Init, Menu, ControlWait, ControlDrain, Reset, GarrisonArm, GarrisonWait, Cleanup, Done }
        private readonly SelfTestRun run;
        private readonly object bufferLock=new object();
        private readonly List<IDisposable> subscriptions=new List<IDisposable>(5);
        private readonly S4Event[] events=new S4Event[S4GarrisonEditorContract.EventLimit];
        private readonly S4Area controlArea=S4Area.EditorControl, customArea=S4Area.EditorGarrison;
        private S4GarrisonBindings bindings;
        private S4GarrisonEditorContract contract;
        private Phase phase;
        private int count, inFlight, faults, detached, accepting, window, primary, commitTick;
        private long sequence, clickLogBoundary, lastWrittenSequence;
        private bool overflow, disposed, emitted, hasFirst;
        private string problem;
        private float deadline, waitUntil;
        private S4Building first, second, controlSecond, controlAgain;
        internal string Progress => phase+" window="+window+" callbacks="+count;
        internal ScenarioS4GarrisonEditor(SelfTestRun owner) { run=owner; }

        internal bool Tick(float now)
        {
            if(phase==Phase.Done) return true;
            try
            {
                if(phase!=Phase.Init && now>deadline && phase!=Phase.Cleanup) throw new InvalidOperationException("S4 exceeded its finite45-second editor probe");
                if(phase!=Phase.Cleanup && (Volatile.Read(ref faults)!=0 || Volatile.Read(ref overflow)))
                    throw new InvalidOperationException("Observer fault or128-record bound exceeded");
                switch(phase)
                {
                    case Phase.Init:
                        deadline=now+45f;
                        if(run.SecondsLeft<50f) throw new InvalidOperationException("Insufficient whole-run deadline for bounded S4");
                        bindings=new S4GarrisonBindings(run); // file/declared-member gates before any action
                        waitUntil=now+5f; phase=Phase.Menu; bindings.OpenMenu(); break;
                    case Phase.Menu:
                        if(!bindings.AcquireOwner()) { if(now>=waitUntil) throw new InvalidOperationException("Exact retained current four-button owner did not become ready"); break; }
                        List<S4Aux> baseline;
                        lock(run.EngineLock)
                        {
                            bindings.NativeContext();
                            InspectArea(controlArea); InspectArea(customArea);
                            baseline=Baseline();
                        }
                        contract=new S4GarrisonEditorContract((int)eMappers.MAPPER_BARRACKS_STONE,(int)eStructs.STRUCT_BARRACKS_STONE,
                            (int)AliveState.IsAlive,bindings.Player,(int)eStructs.STRUCT_PARADEGROUND_MISS,
                            (int)eStructs.STRUCT_PARADEGROUND_LGT,(int)eStructs.STRUCT_PARADEGROUND_HVY,baseline);
                        Subscribe(); StartWindow(1); phase=Phase.ControlWait; ArmAndCommit(false,now); break;
                    case Phase.ControlWait:
                    case Phase.GarrisonWait:
                        bool custom=phase==Phase.GarrisonWait;
                        if(now>waitUntil) throw new InvalidOperationException("Native placement/readback did not establish a live main and linked grounds within8seconds; no retry");
                        bindings.Context(false); // Noesis and all UI calls are outside engine lock
                        if(primary==0) primary=FindPrimary();
                        if(primary==0 || SelfTestDriver.Ticks<=commitTick) break;
                        S4Building current;
                        lock(run.EngineLock)
                        {
                            bindings.NativeContext();
                            if(!TryRead(primary,custom?customArea:controlArea,out current)) break;
                        }
                        if(!hasFirst) { first=current; hasFirst=true; WriteBuilding("first",custom,current); break; }
                        if(current.Tick<=first.Tick) break;
                        second=current; WriteBuilding("second",custom,current);
                        if(custom)
                        {
                            lock(run.EngineLock)
                            {
                                if(!TryRead(controlSecond.Slot,controlArea,out controlAgain)) throw new InvalidOperationException("Original ordinary main could not be independently reacquired");
                            }
                            WriteBuilding("ordinary-after-garrison",false,controlAgain);
                            BeginCleanup(); // disable/detach before final evidence verdict and PASS
                        }
                        else { controlSecond=second; StopCapture(); phase=Phase.ControlDrain; }
                        break;
                    case Phase.ControlDrain:
                        if(Volatile.Read(ref inFlight)!=0) break;
                        Require(contract.Readbacks(false,controlArea,first,second,default,Snapshot()),"Ordinary native readback rejected");
                        WriteEvents(); phase=Phase.Reset; break;
                    case Phase.Reset:
                        bindings.Context(true); ResumeWindow();
                        long resetBefore=Sequence;
                        Require(contract.Reserve(S4Operation.Reset,resetBefore,SelfTestDriver.Ticks),"Cancel reservation refused");
                        phase=Phase.GarrisonArm; // reserve state before actual public cancel
                        bindings.Reset();
                        int resetAction=global::MainControls.instance.CurrentAction;
                        long resetAfter=Sequence;
                        run.Ev.Json("type","s4-reset-observation","beforeSequence",resetBefore,"afterSequence",resetAfter,
                            "currentAction",resetAction,"tick",SelfTestDriver.Ticks);
                        Require(contract.Reset(Snapshot(),resetAfter,resetAction),"Public cancel rejected");
                        StopCapture(); break;
                    case Phase.GarrisonArm:
                        if(Volatile.Read(ref inFlight)!=0) break;
                        WriteEvents(); // preserve reset callbacks before resetting the bounded buffer
                        bindings.Context(true); StartWindow(2); phase=Phase.GarrisonWait; ArmAndCommit(true,now); break;
                    case Phase.Cleanup:
                        if(Volatile.Read(ref inFlight)!=0)
                        { if(now>deadline+2f) { problem=problem??"Observer copies did not quiesce within cleanup bound"; Emit(false); phase=Phase.Done; } break; }
                        WriteEvents();
                        if(problem==null)
                        {
                            RequireFreshClickTrace();
                            Require(contract.Readbacks(true,customArea,first,second,controlAgain,Snapshot()),"Garrison native readback rejected");
                            Require(contract.FinishCleanup(detached==5,Volatile.Read(ref inFlight),Volatile.Read(ref faults),Volatile.Read(ref overflow)),"Final observer cleanup rejected");
                        }
                        Emit(problem==null); phase=Phase.Done; break;
                }
            }
            catch(Exception ex)
            {
                problem=problem??Inner(ex).GetType().Name+": "+Inner(ex).Message;
                contract?.Abort(problem);
                BeginCleanup();
            }
            return phase==Phase.Done;
        }
        private static Exception Inner(Exception e) => e is System.Reflection.TargetInvocationException t && t.InnerException!=null?t.InnerException:e;
        private void Require(bool success,string reason)
        { if(!success) throw new InvalidOperationException(contract?.Failure??reason); }
        private void ArmAndCommit(bool custom,float now)
        {
            bindings.Context(true); primary=0; hasFirst=false; first=second=default;
            S4Area area=custom?customArea:controlArea;
            Require(contract.Reserve(custom?S4Operation.GarrisonArm:S4Operation.ControlArm,Sequence,SelfTestDriver.Ticks),"Arm reservation refused");
            clickLogBoundary=run.Capture.LastSeq;
            bool returned=bindings.Arm(custom);
            Require(contract.Arm(custom,Snapshot(),Sequence,returned,global::MainControls.instance.CurrentAction,global::MainControls.instance.CurrentSubAction),"Fresh cursor rejected");
            MapperCall(custom,true,area);
            bindings.Context(true);
            lock(run.EngineLock) { bindings.NativeContext(); InspectArea(area); } // scalar/native inspection only
            MapperCall(custom,false,area);
            waitUntil=now+8f;
        }
        private void MapperCall(bool custom,bool preview,S4Area area)
        {
            bindings.Context(true);
            if(global::MainControls.instance.CurrentAction!=5 ||
                global::MainControls.instance.CurrentSubAction!=(int)eMappers.MAPPER_BARRACKS_STONE)
                throw new InvalidOperationException("Current building action/subaction changed before mapper call");
            int tick=SelfTestDriver.Ticks;
            Require(contract.Reserve(custom?(preview?S4Operation.GarrisonPreview:S4Operation.GarrisonCommit):
                (preview?S4Operation.ControlPreview:S4Operation.ControlCommit),Sequence,tick),"Mapper call reservation refused");
            if(!preview) commitTick=tick;
            // The published wrapper owns EngineInterface.threadLock. Do not add
            // an outer lock containing UI/readiness/Noesis calls.
            global::EngineInterface.PlaceMapperItem(global::MainControls.instance.CurrentSubAction,
                area.CursorX,area.CursorY,0,bindings.Player,false,preview,preview?0:1);
            Require(contract.Mapper(custom,preview,Snapshot(),Sequence,area.CursorX,area.CursorY,bindings.Player),"Mapper call evidence rejected");
        }
        private void Subscribe()
        {
            subscriptions.Add(bindings.SubscribeSdk(false,a=>Capture(()=>bindings.CopyStarted(a))));
            subscriptions.Add(bindings.SubscribeSdk(true,a=>Capture(()=>bindings.CopyPlacement(a))));
            subscriptions.Add(BuildingR3EventHooks.OnBuildingSpawn.Observable.Subscribe(a=>Capture(()=>new S4Event
            { Kind=S4EventKind.Spawn,Phase=PhaseOf(a),Player=a.PlayerId,X=a.TileX,Y=a.TileY,Type=(int)a.Building,Size=a.BuildingScale,Return=a.ReturnValue })));
            subscriptions.Add(BuildingR3EventHooks.OnBuildStructure.Observable.Subscribe(a=>Capture(()=>new S4Event
            { Kind=S4EventKind.Build,Phase=PhaseOf(a),Player=a.PlayerId,X=a.TileX,Y=a.TileY,Mapper=(int)a.Mappers,
                Size=a.BuildingScaleUnknown,Unknown1=a.Unknown1,Free=a.IsFree })));
            subscriptions.Add(BuildingR3EventHooks.OnPlacementValidation.Observable.Subscribe(a=>Capture(()=>new S4Event
            { Kind=S4EventKind.Validation,Phase=PhaseOf(a),Player=a.PlayerId,X=a.TileX,Y=a.TileY,Mapper=(int)a.Mappers,Size=a.Unknown1,ForceBlock=a.ForceBlockPlacementState })));
        }
        private static int PhaseOf(EventHookBase a) => a.Phase==EventHookPhase.Pre?0:a.Phase==EventHookPhase.Post?1:-1;
        private void Capture(Func<S4Event> copy)
        {
            Interlocked.Increment(ref inFlight);
            bool admitted=Volatile.Read(ref accepting)!=0;
            try
            {
                if(!admitted) return;
                S4Event e=copy(); // prebound SDK sampler or declared typed scalar getters only
                lock(bufferLock)
                {
                    if(count==events.Length) { overflow=true; return; }
                    e.Sequence=++sequence; events[count++]=e;
                }
            }
            catch { Interlocked.Increment(ref faults); }
            finally { Interlocked.Decrement(ref inFlight); }
        }
        private long Sequence { get { lock(bufferLock) return sequence; } }
        private S4Event[] Snapshot() { lock(bufferLock) { var result=new S4Event[count]; Array.Copy(events,result,count); return result; } }
        private void StartWindow(int number)
        {
            if(Volatile.Read(ref inFlight)!=0) throw new InvalidOperationException("Previous callback window is not quiescent");
            lock(bufferLock) { count=0; window=number; }
            ResumeWindow();
        }
        private void ResumeWindow() { if(disposed) throw new ObjectDisposedException(nameof(ScenarioS4GarrisonEditor)); Volatile.Write(ref accepting,1); }
        private void StopCapture() => Volatile.Write(ref accepting,0);
        private int FindPrimary()
        {
            int slot=0;
            foreach(var e in Snapshot()) if(e.Kind==S4EventKind.Spawn && e.Phase==1 && e.Type==(int)eStructs.STRUCT_BARRACKS_STONE)
            {
                if(slot!=0 || e.Player!=bindings.Player || e.Return<=0 || e.Return>int.MaxValue)
                    throw new InvalidOperationException("Missing/duplicate/foreign native primary spawn identity");
                slot=(int)e.Return;
            }
            return slot;
        }
        private List<S4Aux> Baseline()
        {
            var result=new List<S4Aux>();
            var span=GameBuildingManagerAPI.Instance.GetBuildingsAsSpan();
            for(int i=0;i<span.Length;i++)
            {
                ref GameBuilding b=ref span[i];
                if(b.r_AliveState!=AliveState.IsAlive && b.r_AliveState!=AliveState.NeedsInit) continue;
                if(result.Count>=256) throw new InvalidOperationException("Disposable editor live-baseline bound256 exceeded");
                result.Add(Aux(i+1,b));
            }
            return result;
        }
        private static S4Aux Aux(int slot,GameBuilding b) => new S4Aux(slot,b.r_GlobalId,b.r_PlayerIdOwner,
            (int)b.r_BuildingType,b.r_TilePositionXBegin,b.r_TilePositionYBegin,checked((int)b.r_OccupyTileGridSize),
            (int)b.r_AliveState,b.r_StoneQuarry_StockPileBuildingId);
        private bool TryRead(int slot,S4Area area,out S4Building value)
        {
            bindings.NativeContext();
            value=default;
            var api=GameBuildingManagerAPI.Instance;
            if(!api.TryGetBuildingById(slot,out GameBuilding* b) || b==null || b->r_AliveState!=AliveState.IsAlive) return false;
            var grounds=new List<S4Aux>(3); var span=api.GetBuildingsAsSpan();
            for(int i=0;i<span.Length;i++)
            {
                ref GameBuilding g=ref span[i];
                if(g.r_StoneQuarry_StockPileBuildingId!=slot ||
                    (g.r_AliveState!=AliveState.IsAlive && g.r_AliveState!=AliveState.NeedsInit)) continue;
                if(grounds.Count>=4) throw new InvalidOperationException("Native linked-auxiliary bound exceeded");
                if(g.r_AliveState!=AliveState.IsAlive) return false;
                grounds.Add(Aux(i+1,g));
            }
            if(grounds.Count<3) return false; // bounded wait only; never re-create/repair
            value=new S4Building(slot,b->r_GlobalId,b->r_PlayerIdOwner,(int)b->r_BuildingType,
                b->r_TilePositionXBegin,b->r_TilePositionYBegin,checked((int)b->r_OccupyTileGridSize),
                (int)b->r_AliveState,SelfTestDriver.Ticks,bindings.Ordinary(bindings.Player),
                bindings.IsCustom(b->r_GlobalId,bindings.Player),grounds);
            return true;
        }
        private static void InspectArea(S4Area area)
        {
            var tiles=GameTileManagerAPI.Instance;
            int mapSize=tiles.GetCurrentMapSize();
            if(mapSize!=S4Area.EditorMapSize)
                throw new InvalidOperationException("Reserved editor map size differs: expected="+S4Area.EditorMapSize+"; actual="+mapSize);
            for(int y=area.Y;y<area.Y+S4Area.Width;y++) for(int x=area.X;x<area.X+S4Area.Width;x++)
            {
                bool inside=tiles.IsTileInsideMapBounds(x,y);
                string detail="; x="+x+"; y="+y+"; mapSize="+mapSize+"; nativeBounds="+inside;
                if(!inside) throw new InvalidOperationException("Reserved editor tile is outside map"+detail);
                int id=tiles.GetTileId(x,y);
                if(!tiles.IsValidTileId(id) || tiles.GetTileBuildingId(id)!=0 || !tiles.IsTileWalkableAndUnoccupied(id))
                    throw new InvalidOperationException("Reserved editor tile is occupied or invalid"+detail+"; tileId="+id);
            }
        }
        private void RequireFreshClickTrace()
        {
            string[] stages={"stage=entry","stage=begin","stage=cursor-armed"}; int i=0;
            foreach(var line in run.Capture.Lines(clickLogBoundary))
                if(i<stages.Length && line.Text.Contains("GARRISON_CLICK ") && line.Text.Contains(stages[i])) i++;
            if(i!=stages.Length) throw new InvalidOperationException("Fresh capped production GARRISON_CLICK trace is incomplete");
        }
        private void WriteEvents()
        {
            foreach(var e in Snapshot())
            {
                if(e.Sequence<=lastWrittenSequence) continue;
                run.Ev.Json("type","s4-event","window",window,"sequence",e.Sequence,
                "kind",e.Kind.ToString(),"phase",e.Phase,"mapper",e.Mapper,"x",e.X,"y",e.Y,"size",e.Size,
                "player",e.Player,"mouse",e.Mouse,"inGame",e.InGame,"constructing",e.Constructing,"skipOriginal",e.Skip,
                "free",e.Free,"buildUnknown1",e.Unknown1,"forceBlock",e.ForceBlock,"nativeType",e.Type,
                "return",e.Kind==S4EventKind.Start || e.Kind==S4EventKind.Spawn?(object)e.Return:null);
                lastWrittenSequence=e.Sequence;
            }
        }
        private void WriteBuilding(string sample,bool custom,S4Building b)
        {
            run.Ev.Json("type","s4-native-main","sample",sample,"customAttempt",custom,"slot",b.Slot,"global",b.Global,
                "owner",b.Owner,"nativeType",b.Type,"x",b.X,"y",b.Y,"scale",b.Scale,"alive",b.Alive,"tick",b.Tick,
                "ordinaryRegistry",b.Registry,"productionIsLiveCustomOrigin",b.Custom);
            foreach(var g in b.Grounds) run.Ev.Json("type","s4-native-linked","sample",sample,"mainSlot",b.Slot,
                "slot",g.Slot,"global",g.Global,"owner",g.Owner,"nativeType",g.Type,"x",g.X,"y",g.Y,"scale",g.Scale,"alive",g.Alive,"parent",g.ParentMainSlot);
        }
        private void BeginCleanup()
        {
            if(phase==Phase.Done) return;
            StopCapture(); phase=Phase.Cleanup; Dispose();
        }
        public void Dispose()
        {
            StopCapture();
            if(disposed) return;
            disposed=true;
            foreach(var s in subscriptions)
            { try { s.Dispose(); detached++; } catch { Interlocked.Increment(ref faults); } }
            // Keep all five subscription/delegate, binding and controller roots
            // in this scenario, itself held by SelfTestRun through application quit.
            // In-flight primitive copies complete before terminal PASS.
        }
        private void Emit(bool success)
        {
            if(emitted) return; emitted=true;
            run.Ev.Json("type","s4-cleanup","detached",detached,"expected",5,"inFlight",Volatile.Read(ref inFlight),
                "observerFaults",Volatile.Read(ref faults),"overflow",overflow,"reason",problem,"desktopInput",false,
                "noesisHitTestingVerified",false,"appearanceVerified",false);
            foreach(string check in new[]{CheckInputs,CheckControl,CheckGarrison,CheckCleanup})
                if(success) run.Ev.Pass(check,"Exact pinned production handler/native API route and independent identities; observers detached/quiescent. GUI hit testing/appearance remain untested.");
                else run.Ev.Fail(check,problem??"S4 did not complete its finite production route");
        }
    }
}
