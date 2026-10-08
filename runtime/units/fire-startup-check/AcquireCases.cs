using System;
using System.Reflection;
using R3;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Units;

// A positive SE/native return cannot by itself authorize the original unit's
// pursuit state after another subscriber cancels/redirects/recycles the order.
internal static unsafe class AcquireCases
{
    internal static void Run(StartupFixture fixture,object combat,Action<bool,string> check)
    {
        object range=StartupFixture.Get(combat,"range");
        MethodInfo acquire=range.GetType().GetMethod("Acquire",StartupFixture.Fields);
        long tick=2000;
        void Reset()
        {
            fixture.SetMultiplayer(false);
            StartupFixture.Set(fixture.Placement,"saveRegistered",true);
            fixture.Spawn(1,1001); fixture.Spawn(8,1008); fixture.Spawn(19,1019);
            fixture.Unit(1)->r_AIState=6;
            fixture.Unit(1)->r_AI_LastIssuedTribeCommand=4;
            fixture.Unit(1)->r_AI_ContextTargetUnitId=8;
            fixture.Unit(1)->r_AI_ContextTargetUnitGlobalId=1008;
            fixture.Unit(8)->r_ControllableForPlayerId=2;
            fixture.Unit(8)->r_CurrentWorldPositionX=1000;
            fixture.Unit(19)->r_AIState=77;
            fixture.ResetPlanner(1); fixture.SetTick(tick); tick+=100;
        }
        int Call() => (int)acquire.Invoke(range,new object[]{fixture.ImageBase+0x67E8400,1});
        void Reject(string name,EventHookPhase phase,Action<UnitMoveHereEventArgs> mutate,long expectedOriginalCalls=1)
        {
            Reset();
            using(UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e=>{if(e.Phase==phase) mutate(e);}))
                check(Call()==0 && fixture.Unit(1)->r_AIState!=101 && fixture.Unit(19)->r_AIState==77 && fixture.PlannerCalls==expectedOriginalCalls,
                    "acquire/"+phase+"_"+name+"_cannot_authorize_original_source");
        }
        Reject("redirected_unit",EventHookPhase.Pre,e=>e.UnitId=19);
        Reject("redirected_tile",EventHookPhase.Pre,e=>{e.TileX+=7; e.TileY-=3;});
        Reject("changed_flags",EventHookPhase.Pre,e=>e.Unknown=42);
        Reject("positive_skip",EventHookPhase.Pre,e=>{e.SkipOriginalFunction=true;e.ReturnValue=1;},0);
        foreach(EventHookPhase phase in new[]{EventHookPhase.Pre,EventHookPhase.Post}) {
            Reject("cancelled_order",phase,e=>fixture.Unit(1)->r_AI_LastIssuedTribeCommand=0);
            Reject("changed_target_order",phase,e=>fixture.Unit(1)->r_AI_ContextTargetUnitId=19);
            Reject("changed_target_context_global",phase,e=>fixture.Unit(1)->r_AI_ContextTargetUnitGlobalId=1019);
            Reject("recycled_source_global",phase,e=>fixture.Unit(1)->r_GlobalId=2001);
            Reject("dead_source",phase,e=>fixture.Unit(1)->r_AliveState=SHCDESE.Interop.Enums.AliveState.MarkedForDeletion);
            Reject("changed_source_owner",phase,e=>fixture.Unit(1)->r_ControllableForPlayerId=3);
            Reject("recycled_target_global",phase,e=>fixture.Unit(8)->r_GlobalId=2008);
            Reject("dead_target",phase,e=>fixture.Unit(8)->r_AliveState=SHCDESE.Interop.Enums.AliveState.MarkedForDeletion);
            Reject("target_now_allied_owner",phase,e=>fixture.Unit(8)->r_ControllableForPlayerId=1);
            Reject("identity_provider_withdrawn",phase,e=>StartupFixture.Set(fixture.Placement,"saveRegistered",false));
            Reject("multiplayer_activated",phase,e=>fixture.SetMultiplayer(true));
        }
        Reject("changed_native_path_destination",EventHookPhase.Post,e=>fixture.Unit(1)->r_TargetTilePositionX2++);
        Reject("missing_native_planned_bit",EventHookPhase.Post,e=>fixture.Unit(1)->r_PathPlanStateBitFlags=0);
        Reject("missing_native_path_length",EventHookPhase.Post,e=>fixture.Unit(1)->r_PathPlanLength=0);
        Reset(); fixture.PlannerProducesPath=false;
        check(Call()==0 && fixture.Unit(1)->r_AIState!=101 && fixture.PlannerCalls==1,
            "acquire/positive_return_without_native_path_cannot_authorize_source");
        Reset(); fixture.PlannerReturn=0;
        using(UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(e=>{if(e.Phase==EventHookPhase.Post) e.ReturnValue=1;}))
            check(Call()==0 && fixture.Unit(1)->r_AIState!=101 && fixture.PlannerCalls==1 && fixture.Unit(1)->r_PathPlanLength==0,
                "acquire/Post_positive_after_native_zero_without_path_cannot_authorize_source");
        Reset();
        check(Call()==1 && fixture.Unit(1)->r_AIState==101 && fixture.PlannerCalls==1 &&
            fixture.Unit(1)->r_AI_LastIssuedTribeCommand==4 && fixture.Unit(1)->r_AI_ContextTargetUnitId==8 &&
            fixture.Unit(1)->r_AI_ContextTargetUnitGlobalId==1008,
            "acquire/unchanged_exact_call_still_authorizes_preserved_attack_order");
    }
}
