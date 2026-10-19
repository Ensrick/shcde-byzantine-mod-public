// Actual production route + real native detours/trampolines. Only hosting,
// identity storage, network-mode query and unit API access are fixture doubles.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using ByzantinePreview;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

internal static unsafe class NetworkIsolationChecks
{
    private static int checks;
    private static int failed;
    private static readonly List<HopliteLadderRoute> heldFailedDisposals = new List<HopliteLadderRoute>();
    private static IntPtr loadedModule;
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int PermissionEntry(IntPtr manager,int id,int kind);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate void SharedEntry(IntPtr manager,int id);
    private static readonly BindingFlags Private = BindingFlags.Instance | BindingFlags.NonPublic;
    private static GameUnit* Unit(IntPtr manager,int id) => (GameUnit*)((byte*)manager+0x65C)+id;
    private static int Permission(HopliteLadderRoute route,IntPtr manager,int id,int kind=1) =>
        Marshal.GetDelegateForFunctionPointer<PermissionEntry>(loadedModule+0x181E00)(manager,id,kind);
    private static void Shared(HopliteLadderRoute route,IntPtr manager,int id) =>
        Marshal.GetDelegateForFunctionPointer<SharedEntry>(loadedModule+0x19AB10)(manager,id);
    private static Delegate Trampoline(HopliteLadderRoute route,string field)
    {
        object hook=typeof(HopliteLadderRoute).GetField(field,Private).GetValue(route);
        return (Delegate)hook.GetType().GetProperty("Trampoline").GetValue(hook);
    }
    private static byte[] Snapshot(GameUnit* unit) { byte[] bytes=new byte[0x490];Marshal.Copy((IntPtr)unit,bytes,0,bytes.Length);return bytes; }
    private static void Restore(GameUnit* unit,byte[] bytes) => Marshal.Copy(bytes,0,(IntPtr)unit,bytes.Length);
    private static void Check(bool pass,string name,object observed=null)
    { checks++;if(!pass)failed++;Console.WriteLine((pass?"PASS: ":"FAIL: ")+name); }
    private static void ClimbState(GameUnit* unit)
    {
        unit->r_AnimationFrame=1;unit->r_SpriteAnimationGroup=1;unit->N000000FE=16;
        unit->r_AIState=104;unit->r_SelectedConnectionRecordId=1;unit->r_SelectedConnectionRecordGlobalId=42;
        unit->connectionClass=1;unit->r_Direction=0;unit->rungTick=0;unit->rung=0;unit->descending=0;unit->r_HeightElevation=0;
    }
    private static int TrackedCount(HopliteLadderRoute route,string field) =>
        ((System.Collections.IDictionary)typeof(HopliteLadderRoute).GetField(field,Private).GetValue(route)).Count;
    private static bool HooksReleased(HopliteLadderRoute route) =>
        typeof(HopliteLadderRoute).GetField("permissionHook",Private).GetValue(route)==null &&
        typeof(HopliteLadderRoute).GetField("sharedHook",Private).GetValue(route)==null;
    private static void SetupOwnedPath(HopliteLadderRoute route,IntPtr module,byte[] original,IntPtr manager,HoplitePlacement placement)
    {
        GameNetworkAPI.Multiplayer=false;GameNetworkAPI.ThrowRead=false;
        GameUnit* unit=Unit(manager,1);new Span<byte>(unit,0x490).Clear();
        unit->r_AliveState=AliveState.IsAlive;unit->r_UnitChimp=eChimps.CHIMP_TYPE_PIKEMAN;unit->r_GlobalId=101;placement.Tags.Add(101);
        route.Install(module,original,HopliteLadderRoute.RouteMode.Enabled,true);
        Check(Permission(route,manager,1)==1 && unit->r_PathConnectionMode==1 && TrackedCount(route,"changedPathModes")==1,
            "dispose fixture first creates a genuine singleplayer-owned path mode1");
    }
    private static void CheckDisposalTransition(IntPtr module,byte[] original,IntPtr manager,string mode,bool recycled)
    {
        var placement=new HoplitePlacement();var route=new HopliteLadderRoute(new ManualLogSource(),placement);
        SetupOwnedPath(route,module,original,manager,placement);
        GameUnit* unit=Unit(manager,1);GameUnit* ordinary=Unit(manager,2);
        if(recycled)unit->r_GlobalId=999;
        GameNetworkAPI.Multiplayer=mode=="multiplayer";GameNetworkAPI.ThrowRead=mode=="unknown";
        byte[] before=Snapshot(unit),ordinaryBefore=Snapshot(ordinary),expected=(byte[])before.Clone();
        bool restore=mode=="singleplayer" && !recycled;
        if(restore){expected[0x35C]=0;expected[0x35D]=0;}
        int identityReads=placement.Reads,unitReads=GameUnitManagerAPI.Instance.LookupReads,spanReads=GameUnitManagerAPI.Instance.SpanReads,networkReads=GameNetworkAPI.Reads;
        string name="dispose "+mode+(recycled?" recycled ID":" matching ID");
        route.Dispose();
        Check(Snapshot(unit).SequenceEqual(expected) && Snapshot(ordinary).SequenceEqual(ordinaryBefore),name+" preserves all bytes except owned SP path1 to0");
        Check(mode=="singleplayer" ? (recycled?placement.Reads==identityReads:placement.Reads>identityReads) : placement.Reads==identityReads && GameUnitManagerAPI.Instance.LookupReads==unitReads && GameUnitManagerAPI.Instance.SpanReads==spanReads,
            name+" uses identity only for eligible SP restoration");
        Check(GameNetworkAPI.Reads>networkReads,name+" queries current network mode at teardown");
        Check(HooksReleased(route) && TrackedCount(route,"changedPathModes")==0 && TrackedCount(route,"climbPresentation")==0,name+" releases both hooks and clears managed tracking");
        Check(GameTimeManagerAPI.Instance.SubscriberCount==0 && Permission(route,manager,1)==0,name+" unsubscribes tick and native permission is restored");
        identityReads=placement.Reads;unitReads=GameUnitManagerAPI.Instance.LookupReads;networkReads=GameNetworkAPI.Reads;before=Snapshot(unit);
        route.Dispose();
        Check(Snapshot(unit).SequenceEqual(before) && placement.Reads==identityReads && GameUnitManagerAPI.Instance.LookupReads==unitReads && GameNetworkAPI.Reads==networkReads,name+" is idempotent without further reads or writes");
        GameNetworkAPI.Multiplayer=false;GameNetworkAPI.ThrowRead=false;
    }
    private static void CheckRestorationFaultCleanup(IntPtr module,byte[] original,IntPtr manager)
    {
        var placement=new HoplitePlacement();var route=new HopliteLadderRoute(new ManualLogSource(),placement);
        SetupOwnedPath(route,module,original,manager,placement);placement.ThrowRead=true;
        byte[] before=Snapshot(Unit(manager,1));Exception fault=null;
        try{route.Dispose();}catch(Exception error){fault=error;heldFailedDisposals.Add(route);}
        Check(fault is InvalidOperationException && Snapshot(Unit(manager,1)).SequenceEqual(before),"restoration fault is preserved without partial native unit writes");
        Check(HooksReleased(route) && TrackedCount(route,"changedPathModes")==0 && TrackedCount(route,"climbPresentation")==0 && GameTimeManagerAPI.Instance.SubscriberCount==0,
            "restoration fault still clears tracking, unsubscribes tick and releases both hooks");
        if(HooksReleased(route))Check(Permission(route,manager,1)==0,"restoration fault leaves the original native permission callable");
        else Check(false,"restoration fault leaves the original native permission callable");
        // A baseline route whose Dispose throws before detaching stays rooted only
        // until this standalone process exits. No further native calls are made.
    }
    internal static void Run(IntPtr module,byte[] original,IntPtr manager)
    {
        loadedModule=module;checks=0;failed=0;
        foreach(int id in new[]{1,2})new Span<byte>(Unit(manager,id),0x490).Clear();
            GameUnitManagerAPI.Instance.Manager=manager;var placement=new HoplitePlacement();var log=new ManualLogSource();
            GameUnit* hop=Unit(manager,1);GameUnit* ordinary=Unit(manager,2);
            foreach(int id in new[]{1,2}) {GameUnit* u=Unit(manager,id);u->r_AliveState=AliveState.IsAlive;u->r_UnitChimp=eChimps.CHIMP_TYPE_PIKEMAN;u->r_GlobalId=(uint)(100+id);}
            placement.Tags.Add(101);GameNetworkAPI.Multiplayer=false;
            using(var route=new HopliteLadderRoute(log,placement))
            {
                route.Install(module,original,HopliteLadderRoute.RouteMode.Enabled,true);
                Check(Permission(route,manager,1)==1,"singleplayer exact Hoplite still obtains permission");
                Check(Permission(route,manager,2)==0,"singleplayer ordinary Pikeman keeps native denial");
                GameNetworkAPI.Multiplayer=true;int reads=placement.Reads;
                Check(Permission(route,manager,1)==0,"after SP install, multiplayer exact Hoplite forwards native denial");
                Check(placement.Reads==reads,"multiplayer permission does not inspect identity registry");
                Check(Permission(route,manager,2)==0,"multiplayer ordinary Pikeman keeps native denial");
                ordinary->r_UnitChimp=eChimps.CHIMP_TYPE_SPEARMAN;
                Check(Permission(route,manager,2)==1,"multiplayer ordinary Spearman keeps native allowed result");
                ordinary->r_UnitChimp=eChimps.CHIMP_TYPE_PIKEMAN;
                hop->r_PathConnectionMode=0;ordinary->r_PathConnectionMode=0;reads=placement.Reads;
                GameTimeManagerAPI.Instance.RaiseTick();
                Check(hop->r_PathConnectionMode==0,"multiplayer tick does not grant a ladder path mode",hop->r_PathConnectionMode);
                Check(ordinary->r_PathConnectionMode==0,"multiplayer tick leaves ordinary Pikeman unchanged");
                Check(placement.Reads==reads,"multiplayer tick does not inspect identity registry");
                Marshal.WriteInt32(module+0x60AF684+0x204,1);Marshal.WriteInt32(module+0x60AF688+0x204,1);Marshal.WriteInt32(module+0x60AF68C+0x204,42);
                Marshal.WriteByte(module+0x4DDD350,75);ClimbState(hop);byte[] prior=Snapshot(hop);
                Trampoline(route,"sharedHook").DynamicInvoke(manager,1);byte[] nativeOnce=Snapshot(hop);int nativeTick=hop->rungTick;
                Restore(hop,prior);reads=placement.Reads;Shared(route,manager,1);byte[] actual=Snapshot(hop);
                Check(actual.SequenceEqual(nativeOnce),"multiplayer shared callback matches one real native trampoline update byte for byte",new{nativeTick,actualTick=hop->rungTick,nativeGroup=BitConverter.ToUInt32(nativeOnce,4),actualGroup=hop->r_SpriteAnimationGroup});
                Check(hop->rungTick==nativeTick && nativeTick==1,"multiplayer shared callback advances the native rung exactly once");
                Check(placement.Reads==reads,"multiplayer shared callback does not inspect identity registry");
                hop->r_AnimationFrame=889;hop->r_AIState=104;
                Check(!route.TryPrivateSlot(1,101,889,out _),"multiplayer presentation refuses private ladder art");
                GameNetworkAPI.Multiplayer=false;hop->r_PathConnectionMode=0;
                Check(Permission(route,manager,1)==1,"returning to singleplayer is checked dynamically");
                hop->r_PathConnectionMode=0;GameTimeManagerAPI.Instance.RaiseTick();
                Check(hop->r_PathConnectionMode==1 && ordinary->r_PathConnectionMode==0,"singleplayer tick retains exact-identity behavior");
                hop->r_GlobalId=999;Check(Permission(route,manager,1)==0,"recycled global ID remains refused");hop->r_GlobalId=101;
                hop->r_AliveState=AliveState.None;Check(Permission(route,manager,1)==0,"dead tagged Hoplite remains refused");hop->r_AliveState=AliveState.IsAlive;
                GameNetworkAPI.ThrowRead=true;hop->r_PathConnectionMode=0;
                Check(Permission(route,manager,1)==0,"unknown network mode fails closed to native permission");
                GameTimeManagerAPI.Instance.RaiseTick();Check(hop->r_PathConnectionMode==0,"unknown network mode tick performs no mutation");
                ClimbState(hop);prior=Snapshot(hop);Trampoline(route,"sharedHook").DynamicInvoke(manager,1);nativeOnce=Snapshot(hop);
                Restore(hop,prior);reads=placement.Reads;int unitReads=GameUnitManagerAPI.Instance.LookupReads;
                Shared(route,manager,1);
                Check(Snapshot(hop).SequenceEqual(nativeOnce),"unknown mode shared entry exactly forwards one native update");
                Check(placement.Reads==reads && GameUnitManagerAPI.Instance.LookupReads==unitReads,"unknown mode shared entry never inspects unit identity");
                hop->r_AnimationFrame=889;reads=placement.Reads;unitReads=GameUnitManagerAPI.Instance.LookupReads;
                Check(!route.TryPrivateSlot(1,101,889,out _),"unknown mode refuses private ladder art");
                Check(placement.Reads==reads && GameUnitManagerAPI.Instance.LookupReads==unitReads,"unknown mode private art never inspects unit identity");
                GameNetworkAPI.ThrowRead=false;hop->r_PathConnectionMode=0;GameTimeManagerAPI.Instance.RaiseTick();
                Check(hop->r_PathConnectionMode==1,"singleplayer disposal precondition is an actual owned path1 write");
            }
            Check(hop->r_PathConnectionMode==0,"singleplayer disposal restores an actual owned path1 to0");
            foreach (string mode in new[]{"singleplayer","multiplayer","unknown"})
                foreach (bool recycled in new[]{false,true})
                    CheckDisposalTransition(module,original,manager,mode,recycled);
            CheckRestorationFaultCleanup(module,original,manager);
        if(failed!=0)throw new Exception("Network isolation checks failed: "+failed+" of "+checks);
        Console.WriteLine("PASS: all "+checks+" ladder multiplayer, unknown-mode and teardown checks");
    }
}
