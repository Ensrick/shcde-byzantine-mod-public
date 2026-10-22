using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using BepInEx.Configuration;
using BepInEx.Logging;
using ByzantineStats;
using ByzantineUnits;
using IntentFixture;
using VanguardSourceBaseline;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

internal static unsafe class Program
{
    private const BindingFlags PrivateStatic=BindingFlags.Static|BindingFlags.NonPublic;
    private const BindingFlags PrivateInstance=BindingFlags.Instance|BindingFlags.NonPublic;
    private static ExactUnitStatsRuntime runtime;
    private static RosterIdentity identity;
    private static Placement placement;
    private static ManualLogSource log;
    private static bool allow=true,throwReady;
    private static Type ownerType;
    private static int passed,failed;
    private static readonly List<string> names=new();
    private static readonly eChimps Vanguard=eChimps.CHIMP_TYPE_BEDOUIN_SKIRMISHER;
    private static readonly eChimps Crossbow=eChimps.CHIMP_TYPE_XBOWMAN;
    private static int Main()
    {
        Case("actual_api_raw1_configured_walk",()=>Baseline(1));
        Case("actual_api_raw2_configured_walk",()=>Baseline(2));
        Case("actual_live_carrier_default_edit_faster_intent_raw2_run",()=>{
            Unit().r_CurrentSpeed=2;Manager.FixtureDefaultSpeeds[Vanguard]=0;
            Read(1,41,true,1,2);Check(Selected(10,10,2)==266,"edited intent selects run while raw stays2");Check(Unit().r_CurrentSpeed==2,"raw unchanged");
        });
        Case("actual_default_restore_and_slower_intent_walk",()=>{
            Manager.FixtureDefaultSpeeds[Vanguard]=0;Read(1,41,true,1,2);
            Manager.FixtureDefaultSpeeds[Vanguard]=1;Read(1,41,true,2,2);Check(Selected(10,10,2)==10,"restored walk");
            Manager.FixtureDefaultSpeeds[Vanguard]=2;Read(1,41,true,3,2);Check(Selected(10,10,2)==10,"slower walk");
        });
        Case("query_is_read_only_no_stats_or_record_creation",()=>{
            var before=Manager.GetUnitsAsSpan().ToArray();var held=Records()[41U];int count=Records().Count;
            for(int i=0;i<20;i++)Read(1,41,true,2,2);
            Check(before.SequenceEqual(Manager.GetUnitsAsSpan().ToArray()),"all controlled unit fields unchanged");
            Check(ReferenceEquals(held,Records()[41U])&&Records().Count==count&&runtime.HealthApplications==0&&runtime.MovementAdjustments==0&&log.Entries.Count==0,"record/counters/log untouched");
        });
        Case("invalid_slot_and_expected_global_refuse",()=>{Read(0,41,false);Read(-1,41,false);Read(1,0,false);Read(1,-1,false);Read(17,41,false);});
        Case("wrong_global_refuses",()=>Read(1,42,false));
        Case("dead_exact_unit_refuses",()=>{Unit().r_AliveState=AliveState.Dead;Read(1,41,false);});
        Case("wrong_carrier_refuses",()=>{Unit().r_UnitChimp=eChimps.CHIMP_TYPE_ARCHER;Read(1,41,false);});
        Case("invalid_native_owner_refuses",()=>{foreach(ushort value in new ushort[]{0,9}){Unit().r_ControllableForPlayerId=value;Read(1,41,false);}});
        Case("disabled_or_throwing_lifetime_refuses",()=>{allow=false;Read(1,41,false);allow=true;throwReady=true;Read(1,41,false);});
        Case("uninstalled_and_disposed_runtime_refuse",()=>{Set(runtime,"installed",false);Read(1,41,false);Set(runtime,"installed",true);runtime.Dispose();Read(1,41,false);});
        Case("runtime_without_movement_or_hp_refuses",()=>{Setup(speed:false);Read(1,41,false);Setup(hp:false,speed:false);Read(1,41,false);});
        Case("each_config_false_or_missing_refuses",()=>{
            foreach(string field in new[]{"balanceEnabled","health","movement"}){
                Configure(field,false);Read(1,41,false);PublishField(field,null);Read(1,41,false);Configure(field,true);
            }
        });
        Case("multiplayer_refuses",()=>{GameNetworkAPI.Multiplayer=true;Read(1,41,false);});
        Case("identity_not_ready_wrong_tag_or_replaced_owner_refuses",()=>{
            placement.Ready=false;Read(1,41,false);placement.Ready=true;placement.Variant.Key="byzantine:sentinel";Read(1,41,false);
            placement.Variant.Key="byzantine:vanguard";UnitsOwner.Set(new Placement());Read(1,41,false);
        });
        Case("missing_or_wrong_record_refuses",()=>{
            Records().Clear();Read(1,41,false);
            Check(Selected(354,354,2)==354&&Records().Count==0,"not-yet-created HP record stays unknown/native without initialization");
            PutRecord("byzantine:sentinel");Read(1,41,false);
        });
        Case("record_max_or_profile_mismatch_refuses",()=>{
            Unit().r_MaxHealth=17999;Read(1,41,false);Unit().r_MaxHealth=18000;
            Set(Records()[41U],"ProfileHp",17999);Read(1,41,false);
        });
        Case("unpublished_startup_and_removed_publication_refuse",()=>{
            PublishField("started",true);Publish(null);Read(1,41,false);Publish(runtime);Read(1,41,true,2,2);
            OnReferenceRead(()=>Publish(null));Read(1,41,false);
        });
        Case("replaced_publication_and_disabled_config_after_read_refuse",()=>{
            var other=NewRuntime(true,true);OnReferenceRead(()=>Publish(other));Read(1,41,false);other.Dispose();
            Setup();OnReferenceRead(()=>Configure("movement",false));Read(1,41,false);
        });
        Case("default_read_exception_and_invalid_values_refuse",()=>{
            Manager.FixtureBeforeDefaultSpeed=_=>throw new InvalidOperationException("default fixture");Read(1,41,false);Manager.FixtureBeforeDefaultSpeed=null;
            foreach(int value in new[]{-1,7}){Manager.FixtureDefaultSpeeds[Vanguard]=value;Read(1,41,false);}Manager.FixtureDefaultSpeeds[Vanguard]=1;
            foreach(int value in new[]{-1,7}){Manager.FixtureDefaultSpeeds[Crossbow]=value;Read(1,41,false);}
        });
        Case("reacquired_native_pointer_replacement_refuses",()=>{OnReferenceRead(()=>Manager.FixturePointerOffset=1);Read(1,41,false);});
        Case("native_identity_owner_or_health_drift_refuses",()=>{
            Action[] changes={()=>Unit().r_GlobalId=42,()=>Unit().r_ControllableForPlayerId=2,()=>Unit().r_AliveState=AliveState.Dead,()=>Unit().r_UnitChimp=eChimps.CHIMP_TYPE_ARCHER,()=>Unit().r_MaxHealth=17999};
            foreach(Action change in changes){Setup();OnReferenceRead(change);Read(1,41,false);}
        });
        Case("last_identity_callback_cannot_replace_record_or_native_owner",()=>{
            int reads=0;placement.OnRead=()=>{if(++reads==2)PutRecord("byzantine:vanguard");};Read(1,41,false);
            Setup();reads=0;placement.OnRead=()=>{if(++reads==2)Unit().r_ControllableForPlayerId=3;};Read(1,41,false);
        });
        Case("identity_exception_refuses_and_clears_outputs",()=>{placement.ThrowRead=true;Read(1,41,false);});
        Case("actual_owner_cleanup_unpublishes_before_release",()=>{
            Runtimes().Add(runtime);Cleanup();Read(1,41,false);Check(Runtimes().Count==0,"managed owner removed");
        });
        Case("failed_cleanup_still_unpublishes_and_retains_failed_owner",()=>{
            var failing=new FailingRelease();Runtimes().Add(runtime);Runtimes().Add(failing);
            Check(Error(Cleanup) is AggregateException,"actual cleanup failure retained");Read(1,41,false);
            Check(failing.SawUnpublished&&Runtimes().Count==1&&ReferenceEquals(Runtimes()[0],failing),"failed owner retained after refusing API");
        });
        Case("actual_reader_binds_and_calls_actual_public_api",()=>{using var reader=new VanguardMovementIntentReader(()=>typeof(RosterBalancePlugin),_=>{});Reader(reader,true,2,2);});
        Case("reader_late_owner_availability_and_failed_shape_replacement",()=>{
            ownerType=null;var warnings=new List<string>();using var reader=new VanguardMovementIntentReader(()=>ownerType,warnings.Add);
            Reader(reader,false);ownerType=typeof(BadReturn);Reader(reader,false);ownerType=typeof(RosterBalancePlugin);Reader(reader,true,2,2);
            Check(warnings.Count<=5,"bounded distinct reasons");
        });
        Case("reader_rejects_missing_wrong_return_ref_generic_inherited_contracts",()=>{
            foreach(Type type in new[]{typeof(object),typeof(BadReturn),typeof(BadRef),typeof(BadGeneric),typeof(InheritedOwner)}){
                using var reader=new VanguardMovementIntentReader(()=>type,_=>{});Reader(reader,false);Reader(reader,false);
            }
        });
        Case("reader_provider_and_reporter_exceptions_fail_closed",()=>{
            using var a=new VanguardMovementIntentReader(()=>typeof(ThrowingOwner),_=>throw new Exception("report fixture"));Reader(a,false);
            using var b=new VanguardMovementIntentReader(()=>throw new Exception("lookup fixture"),_=>throw new Exception("report fixture"));Reader(b,false);
        });
        Case("reader_invalid_or_false_provider_outputs_never_escape",()=>{
            foreach(Type type in new[]{typeof(InvalidOwner),typeof(FalseOwner)}){using var reader=new VanguardMovementIntentReader(()=>type,_=>{});Reader(reader,false);}
        });
        Case("reader_owner_replacement_during_call_refuses_then_recovers",()=>{
            ownerType=typeof(GoodOwner);GoodOwner.During=()=>ownerType=typeof(RosterBalancePlugin);
            using var reader=new VanguardMovementIntentReader(()=>ownerType,_=>{});Reader(reader,false);GoodOwner.During=null;Reader(reader,true,2,2);
        });
        Case("reader_dispose_before_and_during_call_refuses",()=>{
            var a=new VanguardMovementIntentReader(()=>typeof(RosterBalancePlugin),_=>{});a.Dispose();Reader(a,false);a.Dispose();
            ownerType=typeof(GoodOwner);var b=new VanguardMovementIntentReader(()=>ownerType,_=>{});GoodOwner.During=b.Dispose;Reader(b,false);GoodOwner.During=null;b.Dispose();
        });
        Case("gait_preserves_two_kits_all_phases_and_facings",()=>{
            foreach(int bank in new[]{0,256})for(int kit=0;kit<2;kit++)for(int phase=0;phase<16;phase++)for(int facing=0;facing<8;facing++){
                int local=kit*128+phase*8+facing,native=bank+local;
                Check(VanguardGait.Select(native,native,101,facing,2,2,true,_=>true)==local,"walk from either native bank preserves kit/phase/facing");
                Check(VanguardGait.Select(native,native,101,facing,1,2,true,_=>true)==256+local,"run from either native bank preserves kit/phase/facing");
            }
        });
        Case("gait_missing_frame_nonmovement_unknown_and_invalid_keep_mapping",()=>{
            Check(VanguardGait.Select(10,777,101,2,1,2,true,_=>false)==777,"missing frame fallback");
            Check(VanguardGait.Select(10,777,8,2,1,2,true,_=>true)==777,"nonmovement fallback");
            Check(VanguardGait.Select(10,777,101,2,1,2,false,_=>true)==777,"unknown fallback");
            Check(VanguardGait.Select(10,777,101,8,1,2,true,_=>true)==777,"invalid facing fallback");
            foreach(int bad in new[]{-1,7}){
                Check(VanguardGait.Select(10,777,101,2,bad,2,true,_=>true)==777,"invalid desired tier fallback");
                Check(VanguardGait.Select(10,777,101,2,2,bad,true,_=>true)==777,"invalid reference tier fallback");
            }
            foreach(int bad in new[]{-1,512})Check(VanguardGait.Select(bad,777,101,2,2,2,true,_=>true)==777,"invalid native slot fallback");
            Publish(null);Check(Selected(354,354,2)==354,"unknown owner keeps native mapping");
        });
        Reset();Check(Never.Calls==0,"no unrelated startup/native installer entered");
        Console.WriteLine("VANGUARD_INTENT_SUMMARY groups="+names.Count+" passed="+passed+" failed="+failed+" boundary=actual_api_runtime_identity_reader_gait_controlled_sdk_no_native");
        return failed==0?0:1;
    }
    private static GameUnitManagerAPI Manager=>GameUnitManagerAPI.Instance;
    private static ref GameUnit Unit()=>ref Manager.GetUnitsAsSpan()[0];
    private static void Check(bool value,string label){if(!value)throw new InvalidOperationException(label);}
    private static FieldInfo StaticField(string name)=>typeof(RosterBalancePlugin).GetField(name,PrivateStatic)??throw new MissingFieldException(name);
    private static void PublishField(string name,object value)=>StaticField(name).SetValue(null,value);
    private static void Publish(ExactUnitStatsRuntime value)=>PublishField("vanguardIntent",value);
    private static void Configure(string name,bool value)=>PublishField(name,new ConfigEntry<bool>(value));
    private static void Set(object owner,string name,object value)=>(owner.GetType().GetField(name,PrivateInstance)??throw new MissingFieldException(name)).SetValue(owner,value);
    private static IDictionary Records()=>(IDictionary)(typeof(ExactUnitStatsRuntime).GetField("records",PrivateInstance)??throw new MissingFieldException("records")).GetValue(runtime);
    private static IList Runtimes()=>(IList)StaticField("runtimes").GetValue(null);
    private static void PutRecord(string key)
    {
        Type type=typeof(ExactUnitStatsRuntime).GetNestedType("Record",BindingFlags.NonPublic)??throw new MissingMemberException("Record");
        object record=Activator.CreateInstance(type,PrivateInstance,null,new object[]{41U,key,18000U,15000U,18000},null);
        Records()[41U]=record;
    }
    private static ExactUnitStatsRuntime NewRuntime(bool hp,bool speed)
    {
        var resolve=(Func<int,string>)Delegate.CreateDelegate(typeof(Func<int,string>),typeof(RosterBalancePlugin).GetMethod("Resolve",PrivateStatic));
        var value=new ExactUnitStatsRuntime(log,resolve,()=>{if(throwReady)throw new InvalidOperationException("lifetime fixture");return allow&&identity!=null&&identity.Ready;},"private-intent-records",hp,speed,false,false);
        Set(value,"installed",true);return value;
    }
    private static void Reset()
    {
        Publish(null);Runtimes().Clear();if(runtime!=null)runtime.Dispose();runtime=null;
        Manager.FixturePointerOffset=0;Manager.FixtureBeforeDefaultSpeed=null;Manager.FixtureDefaultSpeeds.Clear();Manager.GetUnitsAsSpan().Clear();
        GameNetworkAPI.Multiplayer=false;GoodOwner.During=null;ownerType=null;allow=true;throwReady=false;identity=null;
        PublishField("identity",null);foreach(string field in new[]{"balanceEnabled","health","movement"})PublishField(field,null);
    }
    private static void Setup(bool hp=true,bool speed=true)
    {
        Reset();log=new ManualLogSource();placement=new Placement();UnitsOwner.Set(placement);_ = PreviewOwner.Hold();_ = UnitsOwner.Hold();
        identity=new RosterIdentity(typeof(PreviewOwner),typeof(UnitsOwner));PublishField("identity",identity);
        foreach(string field in new[]{"balanceEnabled","health","movement"})Configure(field,true);
        Unit()=new GameUnit{r_GlobalId=41,r_AliveState=AliveState.IsAlive,r_UnitChimp=Vanguard,r_ControllableForPlayerId=1,r_MaxHealth=18000,r_CurrentHealth=18000,r_CurrentSpeed=1,r_CurrentSpeed2=1,r_AIState=101,r_PathPlanStateBitFlags=2};
        Manager.GetUnitsAsSpan()[1]=Unit();Manager.FixtureDefaultSpeeds[Vanguard]=1;Manager.FixtureDefaultSpeeds[Crossbow]=2;
        runtime=NewRuntime(hp,speed);PutRecord("byzantine:vanguard");Publish(runtime);
    }
    private static void Read(int slot,int global,bool expected,int desired=-1,int reference=-1)
    {
        bool ok=RosterBalancePlugin.TryGetVanguardMovementIntent(slot,global,out int a,out int b);
        Check(ok==expected&&a==desired&&b==reference,"actual API result/cleared outputs");
    }
    private static int Selected(int native,int mapped,int facing)
    {
        using var reader=new VanguardMovementIntentReader(()=>typeof(RosterBalancePlugin),_=>{});
        bool known=reader.TryRead(1,41,out int desired,out int reference);
        return VanguardGait.Select(native,mapped,101,facing,desired,reference,known,_=>true);
    }
    private static void Baseline(ushort raw)
    {
        // Frozen original read/selector must reproduce the observed bad raw-input decision.
        var original=new OriginalPlacementMethods(41,"byzantine:vanguard",(int)Vanguard);
        // One retained reader/public owner across the transient sequence: no fresh-binding reset.
        using var reader=new VanguardMovementIntentReader(()=>typeof(RosterBalancePlugin),_=>{});
        foreach(ushort transient in new ushort[]{raw,(ushort)(3-raw),raw})
        {
            Unit().r_CurrentSpeed=transient;Read(1,41,true,2,2);
            bool oldKnown=original.TryReadVanguardMotion(1,41,out int oldDelay,out int oldReference);
            int oldSlot=OriginalGaitMethods.Select(354,354,101,2,oldDelay,oldReference,oldKnown,_=>true);
            Check(oldKnown&&oldSlot==(transient==1?354:98),"frozen original raw read/selector response");
            if(transient==1)Console.WriteLine("VANGUARD_INTENT_BASELINE requirement=default_walk result=RED raw=1 reference=2 assigned=run source=frozen_original_methods boundary=controlled_sdk_tags");
            bool known=reader.TryRead(1,41,out int desired,out int reference);
            Check(VanguardGait.Select(354,354,101,2,desired,reference,known,_=>true)==98,"stable configured walk through raw1/2/1 or2/1/2");
            Check(Unit().r_CurrentSpeed==transient,"query leaves every transient raw value unchanged");
        }
    }
    private static void Reader(VanguardMovementIntentReader reader,bool expected,int desired=-1,int reference=-1)
    {bool ok=reader.TryRead(1,41,out int a,out int b);Check(ok==expected&&a==desired&&b==reference,"reader result/cleared outputs");}
    private static void OnReferenceRead(Action action)=>Manager.FixtureBeforeDefaultSpeed=type=>{if(type==Crossbow)action();};
    private static void Cleanup()
    {try{typeof(RosterBalancePlugin).GetMethod("DisposeRuntimes",PrivateStatic).Invoke(null,null);}catch(TargetInvocationException e){throw e.InnerException??e;}}
    private static Exception Error(Action action){try{action();}catch(Exception e){return e;}throw new InvalidOperationException("Expected refusal");}
    private static void Case(string name,Action action)
    {
        Check(!names.Contains(name),"unique group");names.Add(name);
        try{Setup();action();Check(Never.Calls==0,"startup/native boundaries remain unentered");passed++;Console.WriteLine("VANGUARD_INTENT_CASE name="+name+" result=PASS");}
        catch(Exception e){failed++;Console.WriteLine("VANGUARD_INTENT_CASE name="+name+" result=FAIL");Console.Error.WriteLine(e.ToString());}
        finally{Reset();}
    }
    private sealed class FailingRelease:IDisposable
    {internal bool SawUnpublished;public void Dispose(){SawUnpublished=StaticField("vanguardIntent").GetValue(null)==null;throw new InvalidOperationException("controlled release refusal");}}
    private static class GoodOwner
    {internal static Action During;public static bool TryGetVanguardMovementIntent(int slot,int global,out int a,out int b){a=b=2;During?.Invoke();return true;}}
    private static class BadReturn {public static int TryGetVanguardMovementIntent(int s,int g,out int a,out int b){a=b=2;return 1;}}
    private static class BadRef {public static bool TryGetVanguardMovementIntent(int s,int g,ref int a,ref int b){return true;}}
    private static class BadGeneric {public static bool TryGetVanguardMovementIntent<T>(int s,int g,out int a,out int b){a=b=2;return true;}}
    private class BaseOwner {public static bool TryGetVanguardMovementIntent(int s,int g,out int a,out int b){a=b=2;return true;}}
    private sealed class InheritedOwner:BaseOwner{}
    private static class ThrowingOwner {public static bool TryGetVanguardMovementIntent(int s,int g,out int a,out int b){a=b=-1;throw new InvalidOperationException("provider fixture");}}
    private static class InvalidOwner {public static bool TryGetVanguardMovementIntent(int s,int g,out int a,out int b){a=-1;b=7;return true;}}
    private static class FalseOwner {public static bool TryGetVanguardMovementIntent(int s,int g,out int a,out int b){a=b=2;return false;}}
}
