using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;
using SHCDESE.EventAPI;
using SHCDESE.EventAPI.Projectiles;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

if(args.Length!=3 && args.Length!=4) throw new ArgumentException("Pass candidate DLL, maintained game directory, [captured native DLL], output JSON.");
string game=Path.GetFullPath(args[1]), output=Path.GetFullPath(args[^1]);
AssemblyLoadContext.Default.Resolving += (context,name) => {
    foreach(string dir in new[]{"BepInEx/core","BepInEx/plugins/000shcdese","Stronghold Crusader Definitive Edition_Data/Managed","BepInEx/plugins/ByzantineSdk"}) {
        string path=Path.Combine(game,dir,name.Name+".dll"); if(File.Exists(path)) return context.LoadFromAssemblyPath(path);
    } return null;
};
var scenarios=new List<Scenario>();
string failure=null;
try { Run(); }
catch(Exception error) { failure=error.ToString(); Console.Error.WriteLine("FAIL "+error.Message); Environment.ExitCode=1; }
string Hash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
File.WriteAllText(output,JsonSerializer.Serialize(new {
    schema="fire_production_startup_checks/1",passed=failure==null,failure,
    candidateVersion=AssemblyName.GetAssemblyName(args[0]).Version.ToString(),candidateSha256=Hash(args[0]),
    nativeSha256=Hash(args.Length==4?args[2]:Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll")),
    scriptExtenderVersion=AssemblyName.GetAssemblyName(Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll")).Version.ToString(),
    scriptExtenderSha256=Hash(Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll")),
    scenarios,startupScenarios=scenarios.Where(s=>!s.name.StartsWith("planner/",StringComparison.Ordinal)).ToArray(),
    plannerScenarios=scenarios.Where(s=>s.name.StartsWith("planner/",StringComparison.Ordinal)).ToArray(),
    actualProductionConstructorAttempted=true,
    actualProductionConstructorSucceeded=scenarios.Any(s=>s.name=="startup/production_constructor_registers_all_se_routes" && s.passed),
    actualRegisteredSESubject=scenarios.Any(s=>s.name=="startup/registered_release_22_suppresses_and_creates_stream_and_visual_request" && s.passed),
    limits="Private mapped native DLL; synthetic map/unit/tick state and native leaf callees. Pinned native hash independently checked then hash cache populated because allocation has no loader filename. Full production constructors, hooks and subscribed callbacks execute. No game launch, path traversal, Unity visual playback or live native damage acceptance."
},new JsonSerializerOptions{WriteIndented=true})+"\n");
unsafe void Run()
{
    void Check(bool value,string label) { scenarios.Add(new Scenario(label,value)); if(!value) throw new Exception(label); Console.WriteLine("PASS "+label); }
    using var fixture=new StartupFixture(game,args[0],args.Length==4?Path.GetFullPath(args[2]):null);
    string assetRoot=Path.Combine(game,"BepInEx/plugins/ByzantineUnits/units");
    object flames=fixture.CreateFlames(assetRoot), combat=null;
    ProjectileSpawnEventArgs Release(int unit,ProjectileType type=(ProjectileType)0x22,EventHookPhase phase=EventHookPhase.Pre)
    {
        var shot=new ProjectileSpawnEventArgs(phase,unit,1,1,800,800,0,840,800,30,type,0);
        StartupFixture.Raise(ProjectileR3EventHooks.OnProjectileSpawn,shot); return shot;
    }
    int BurstCount()=>((IDictionary)StartupFixture.Get(combat,"bursts")).Count;
    int PendingCount()=> (int)StartupFixture.Get(flames,"pending").GetType().GetProperty("Count").GetValue(StartupFixture.Get(flames,"pending"));
    void ClearPending()=>StartupFixture.Get(flames,"pending").GetType().GetMethod("Clear").Invoke(StartupFixture.Get(flames,"pending"),null);
    bool Rejects(Action action,string contains)
    {
        try { action(); return false; }
        catch(Exception error) { while(error is TargetInvocationException && error.InnerException!=null) error=error.InnerException; return error.Message.Contains(contains,StringComparison.OrdinalIgnoreCase); }
    }
    try {
        combat=fixture.CreateCombat(flames);
        Check(fixture.TickSubscriptions==1,"startup/production_constructor_registers_tick_after_expected_se_planner_hook");
        Check(((IList)StartupFixture.Get(combat,"subscriptions")).Count==7,"startup/production_constructor_registers_all_se_routes");
        fixture.Spawn(1,1001); fixture.Spawn(2,1002); fixture.SetTick(100);
        var shot=Release(1);
        Check(shot.SkipOriginalFunction && shot.ReturnValue==0 && BurstCount()==1 && PendingCount()==1,"startup/registered_release_22_suppresses_and_creates_stream_and_visual_request");
        shot=Release(2,(ProjectileType)0x24);
        Check(shot.SkipOriginalFunction && shot.ReturnValue==0 && BurstCount()==2 && PendingCount()==2,"startup/registered_release_24_suppresses_and_creates_stream_and_visual_request");
        shot=Release(1,(ProjectileType)0x24);
        Check(shot.SkipOriginalFunction && BurstCount()==2 && PendingCount()==2,"startup/duplicate_release_suppresses_without_extra_stream_or_visual");
        object pausedBurst=((IDictionary)StartupFixture.Get(combat,"bursts"))[1];
        fixture.Tick(paused:true);
        Check(BurstCount()==2 && PendingCount()==2 && (int)StartupFixture.Get(pausedBurst,"LastPulse")==-1 &&
            (long)StartupFixture.Get(combat,"damageApplied")==0 && (long)StartupFixture.Get(combat,"fires")==0 &&
            ((Array)StartupFixture.Get(combat,"renderStops")).Length==0 && fixture.Unit(1)->r_AnimationTimer==0,
            "startup/paused_SE_frame_does_not_emit_damage_or_advance_burst");
        Check(!Release(1,phase:EventHookPhase.Post).SkipOriginalFunction && BurstCount()==2,"startup/post_phase_never_suppresses_native_route");
        Check(!Release(1,(ProjectileType)0).SkipOriginalFunction && BurstCount()==2,"startup/unrelated_projectile_unchanged");
        fixture.Spawn(3,1003,false);
        Check(!Release(3).SkipOriginalFunction && BurstCount()==2,"startup/untagged_stock_fire_thrower_unchanged");
        fixture.Spawn(4,1004); fixture.Unit(4)->r_UnitChimp=eChimps.CHIMP_TYPE_ARCHER;
        Check(!Release(4).SkipOriginalFunction && BurstCount()==2,"startup/tagged_wrong_native_carrier_unchanged");
        fixture.Spawn(5,1005); fixture.Unit(5)->r_AliveState=AliveState.MarkedForDeletion;
        Check(!Release(5).SkipOriginalFunction && BurstCount()==2,"startup/dead_tagged_identity_unchanged");
        fixture.Spawn(6,1006); fixture.Unit(6)->r_GlobalId=2006;
        Check(!Release(6).SkipOriginalFunction && BurstCount()==2,"startup/recycled_slot_does_not_inherit_tag");
        fixture.SetMultiplayer(true);
        Check(!Release(1).SkipOriginalFunction && BurstCount()==2,"startup/multiplayer_remains_native");
        fixture.SetMultiplayer(false);
        StartupFixture.Set(fixture.Placement,"saveRegistered",false);
        Check(!Release(1).SkipOriginalFunction && BurstCount()==2,"startup/inactive_identity_provider_remains_native");
        StartupFixture.Set(fixture.Placement,"saveRegistered",true);
        fixture.Spawn(7,1007); StartupFixture.Set(flames,"failed",true);
        Check(!Release(7).SkipOriginalFunction && BurstCount()==2,"startup/failed_visual_capture_never_suppresses_carrier");
        StartupFixture.Set(flames,"failed",false);
        ClearPending();
        MethodInfo capture=flames.GetType().GetMethod("CaptureRelease",StartupFixture.Fields);
        for(int i=0;i<128;i++) if(!(bool)capture.Invoke(flames,new object[]{1,1001,100L})) throw new Exception("fixture pending fill");
        Check(!Release(7).SkipOriginalFunction && BurstCount()==2 && PendingCount()==128,"startup/full_visual_queue_never_suppresses_new_stream");
        ClearPending();
        for(int id=20;id<82;id++) { fixture.Spawn(id,1000+id); if(!Release(id).SkipOriginalFunction) throw new Exception("fixture stream fill "+id); }
        Check(BurstCount()==64,"startup/registered_release_fills_exact_bounded_stream_capacity");
        fixture.Spawn(82,1082);
        Check(!Release(82).SkipOriginalFunction && BurstCount()==64,"startup/stream_capacity_preserves_new_carrier_attack");
        Check(Release(1).SkipOriginalFunction && BurstCount()==64,"startup/existing_stream_keeps_suppression_at_capacity");
        foreach(string hookName in new[]{"OnUnloadMap","OnLoadMap","OnLoadSave","OnStartMap"}) {
            object hook=typeof(MapLoaderR3EventHooks).GetField(hookName,StartupFixture.Fields).GetValue(null);
            Type eventType=hook.GetType().GetGenericArguments()[0];
            StartupFixture.Raise(hook,RuntimeHelpers.GetUninitializedObject(eventType));
            Check(!Release(1).SkipOriginalFunction && PendingCount()==0,"startup/"+hookName+"_blocks_release_and_clears_visual_queue");
            fixture.Tick();
            Check(BurstCount()==0 && fixture.TickSubscriptions==1,"startup/"+hookName+"_tick_clears_streams_without_losing_driver");
            Check(Release(1).SkipOriginalFunction && BurstCount()==1,"startup/"+hookName+"_resumes_registered_release_after_clear");
        }
        fixture.Unit(1)->r_AIState=99; fixture.Tick();
        Check(BurstCount()==0,"startup/cancelled_source_state_removes_stream");
        fixture.Unit(1)->r_AIState=6;
        fixture.Spawn(8,1008); fixture.Unit(8)->r_ControllableForPlayerId=2; fixture.Unit(8)->r_CurrentWorldPositionX=1000;
        fixture.Unit(1)->r_AI_LastIssuedTribeCommand=4; fixture.Unit(1)->r_AI_ContextTargetUnitId=8; fixture.Unit(1)->r_AI_ContextTargetUnitGlobalId=1008;
        object range=StartupFixture.Get(combat,"range"); MethodInfo acquire=range.GetType().GetMethod("Acquire",StartupFixture.Fields);
        fixture.ResetPlanner(1L<<40); fixture.SetTick(1000);
        int result=(int)acquire.Invoke(range,new object[]{fixture.ImageBase+0x67E8400,1});
        Check(result==1 && fixture.Unit(1)->r_AIState==101 && fixture.PlannerCalls==1,"startup/actual_range_acquire_accepts_positive_int64_plan");
        Check(fixture.Unit(1)->r_AI_LastIssuedTribeCommand==4 && fixture.Unit(1)->r_AI_ContextTargetUnitId==8 && fixture.Unit(1)->r_AI_ContextTargetUnitGlobalId==1008,"startup/actual_range_acquire_preserves_attack_order_and_target");
        fixture.ResetPlanner(long.MinValue); fixture.SetTick(1100); fixture.Unit(1)->r_AIState=6;
        result=(int)acquire.Invoke(range,new object[]{fixture.ImageBase+0x67E8400,1});
        Check(result==0 && fixture.Unit(1)->r_AIState==6 && fixture.PlannerCalls==1,"startup/actual_range_acquire_rejects_negative_int64_plan");
        PlannerCases.Run(fixture,Check);
        AcquireCases.Run(fixture,combat,Check);
        ProjectileCases.Run(fixture,combat,Check);
    } finally {
        fixture.SetMultiplayer(false);
        if(combat is IDisposable disposable) disposable.Dispose();
    }
    Check(fixture.TickSubscriptions==0,"startup/production_disposal_unregisters_tick_driver");
    Check(((IList)StartupFixture.Get(combat,"subscriptions")).Count==0,"startup/production_disposal_releases_all_event_subscriptions");
    Check(!Release(1).SkipOriginalFunction,"startup/disposed_combat_no_longer_intercepts_registered_projectile_route");
    foreach(int entry in new[]{0x18E9A0,0x171049,0x19B630,0x18EB2F}) {
        byte before=Marshal.ReadByte(fixture.ImageBase,entry); Marshal.WriteByte(fixture.ImageBase,entry,0xe9);
        try {
            Check(Rejects(()=>fixture.CreateCombat(flames),"already changed"),"startup/unknown_exclusive_patch_rejected_"+entry.ToString("X"));
            Check(fixture.TickSubscriptions==0 && !Release(1).SkipOriginalFunction,"startup/unknown_patch_failure_leaves_no_partial_combat_"+entry.ToString("X"));
        } finally { Marshal.WriteByte(fixture.ImageBase,entry,before); }
    }
    ((IDisposable)flames).Dispose();
    string missing=Path.Combine(Path.GetTempPath(),"byzantine-missing-"+Guid.NewGuid().ToString("N"));
    Check(Rejects(()=>fixture.CreateFlames(missing),"Could not find"),"startup/missing_visual_assets_rejected_before_combat_creation");
    // A real disposed SE subject throws while the second subscription is being
    // installed, after the first route and all four native range hooks exist.
    object damageHook=UnitR3EventHooks.OnUnitTakeProjectileDamage;
    ((IDisposable)StartupFixture.Get(damageHook,"_subject")).Dispose();
    Check(Rejects(()=>fixture.CreateCombat(flames),"disposed"),"startup/actual_subscription_failure_propagates");
    Check(fixture.TickSubscriptions==0 && !Release(1).SkipOriginalFunction,"startup/partial_subscription_failure_disposes_earlier_projectile_subscription");
    foreach(int entry in new[]{0x18E9A0,0x171049,0x19B630,0x18EB2F})
        Check(Enumerable.Range(0,16).All(i=>Marshal.ReadByte(fixture.ImageBase,entry+i)==fixture.Image[entry+i]),"startup/partial_subscription_failure_restores_native_site_"+entry.ToString("X"));
}
internal sealed record Scenario(string name,bool passed);
