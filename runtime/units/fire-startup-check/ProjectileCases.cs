using System;
using R3;
using SHCDESE.EventAPI;

internal static class ProjectileCases
{
    internal static void Run(StartupFixture fixture,object combat,Action<bool,string> check)
    {
        Delegate ignite=(Delegate)StartupFixture.Get(combat,"ignite");
        int Call()=> (int)ignite.DynamicInvoke(1,2,3,4,5,6);
        fixture.ResetIgnition(); int pre=0,post=0;
        using(ProjectileR3EventHooks.OnSpawnFire.Observable.Subscribe(e=>{
            if(e.Phase==EventHookPhase.Pre) pre++; else if(e.Phase==EventHookPhase.Post) post++;
        })) {
            check(Call()==71 && pre==1 && post==1 && fixture.IgnitionCalls==1,"ignition/production_callable_chains_SE_Pre_Original_Post_once");
            check(fixture.LastIgnitionArgs==(1,2,3,4,5,6),"ignition/six_int_arguments_reach_original");
        }
        fixture.ResetIgnition(); pre=post=0;
        using(ProjectileR3EventHooks.OnSpawnFire.Observable.Subscribe(e=>{
            if(e.Phase==EventHookPhase.Pre) {pre++; e.SourcePlayerId=11; e.WorldTileX=12; e.WorldTileY=13; e.HeightElevation=14; e.SpreadRadius=15; e.A6=16; }
            else if(e.Phase==EventHookPhase.Post) {post++; e.ReturnValue=99;}
        })) {
            check(Call()==99 && pre==1 && post==1 && fixture.IgnitionCalls==1,"ignition/Post_return_mutation_preserved");
            check(fixture.LastIgnitionArgs==(11,12,13,14,15,16),"ignition/Pre_mutation_forwarded_to_original");
        }
        fixture.ResetIgnition(); pre=post=0;
        using(ProjectileR3EventHooks.OnSpawnFire.Observable.Subscribe(e=>{
            if(e.Phase==EventHookPhase.Pre) {pre++; e.SkipOriginalFunction=true; e.ReturnValue=-7; }
            else if(e.Phase==EventHookPhase.Post) post++;
        })) check(Call()==-7 && pre==1 && post==0 && fixture.IgnitionCalls==0,"ignition/Pre_skip_prevents_original_and_Post");
        fixture.Spawn(9,1009); long before=fixture.ProjectileCalls;
        check(fixture.ReleaseThroughSE(9,0x22)==0 && fixture.ProjectileCalls==before,"projectile/actual_SE_wrapper_suppresses_native_grenade_22");
        fixture.Spawn(10,1010);
        check(fixture.ReleaseThroughSE(10,0x24)==0 && fixture.ProjectileCalls==before,"projectile/actual_SE_wrapper_suppresses_native_grenade_24");
        fixture.Spawn(11,1011,false); int stockPre=0,stockPost=0;
        using(ProjectileR3EventHooks.OnProjectileSpawn.Observable.Subscribe(e=>{
            if(e.SourceUnitId==11) {if(e.Phase==EventHookPhase.Pre) stockPre++; else if(e.Phase==EventHookPhase.Post) stockPost++;}
        })) check(fixture.ReleaseThroughSE(11,0x22)==73 && fixture.ProjectileCalls==before+1 && stockPre==1 && stockPost==1,"projectile/stock_carrier_retains_original_once_and_Post");
    }
}
