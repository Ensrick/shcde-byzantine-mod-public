using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using ByzantineIconBearer;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

// Loads only the native DLL into this isolated console process. No game, Steam or UI.
internal static unsafe class Program {
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void Bookkeeping(IntPtr context);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int NativeQuery(IntPtr context,int id);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void Building(IntPtr context,int id,int x,int y);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int TargetQuery(IntPtr context,int id,int tile,int height);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void TargetDirection(IntPtr context,int id,int target);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void Seed(int kind);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int Damage(IntPtr context,int id,int target,int amount);
 private static void Need(bool ok,string label) {if(!ok)throw new Exception("FAIL: "+label);Console.WriteLine("PASS: "+label);}
 private static int Main(string[] args) {
  try {
   string game=args[0];
   using(var owner=Mono.Cecil.AssemblyDefinition.ReadAssembly(Path.Combine(game,"BepInEx","plugins","ByzantineUnits","ByzantineUnits.dll"))) {
    var types=owner.MainModule.Types;
    var placement=types.Single(t=>t.FullName=="ByzantineUnits.UnitPlacement");
    var read=placement.Methods.Single(m=>m.Name=="TryReadTag");
    Need(read.Parameters.Count==5&&placement.Properties.Any(p=>p.Name=="IsReady"),"installed owner's exact-ID ABI matches adapter");
    Need(types.Single(t=>t.FullName=="ByzantineUnits.UnitsPlugin").Fields.Any(f=>f.Name=="placement"&&f.IsStatic),"installed owner exposes its static placement field");
    var sprites=types.Single(t=>t.FullName=="ByzantineUnits.UnitSprites");
    Need(sprites.Fields.Any(f=>f.Name=="bindings"&&f.IsStatic)&&sprites.Fields.Any(f=>f.Name=="artByVariant"&&f.IsStatic),"installed owner retains sprite binding and variant art ABI");
    var binding=sprites.NestedTypes.Single(t=>t.Name=="Binding");
    foreach(string name in new[]{"UnitId","File","Image","ChopFeet","Alternate","CheerDrawn"})
     if(!binding.Fields.Any(f=>f.Name==name))throw new Exception("Missing renderer binding "+name);
    foreach(var spec in new[]{("VariantArt",new[]{"Normal","Alternate","Variant"}),("FrameArt",new[]{"Sprite","ChopMaterials"}),("UnitVariant",new[]{"Key"})}) {
     var type=types.Single(t=>t.Name==spec.Item1);
     foreach(string name in spec.Item2)if(!type.Properties.Any(p=>p.Name==name))throw new Exception("Missing art ABI "+name);
    }
    Need(true,"all read-only renderer and frame adapter members exist in installed owner");
   }
   IntPtr module=NativeLibrary.Load(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data","Plugins","x86_64","CrusaderDE.dll"));
   byte[] image=new byte[IconBearerController.HealerUpdate+0xE8B];Marshal.Copy(module,image,0,image.Length);
   Need(Marshal.ReadInt16(module+0x32B960+79*4)==0&&Marshal.ReadInt16(module+0x32B960+27*4)==1,
    "pinned native Healer/Swordsman melee flags match audited spawn defaults");
   Need(Marshal.ReadInt16(module+0x3230C0+23*4)==2,"native Crossbowman default speed is tier2");
   GameUnitManagerAPI.Instance.Manager=module+0x67E8400;
   GameUnitManagerAPI.Instance.TryGetUnitById(1,out GameUnit* u);
   GameUnitManagerAPI.Instance.TryGetUnitById(2,out GameUnit* stock);
   new Span<byte>(u,0x490*2).Clear();
   u->r_UnitChimp=stock->r_UnitChimp=eChimps.CHIMP_TYPE_BEDOUIN_HEALER;
   u->r_GlobalId=101; stock->r_GlobalId=102;
   u->r_AliveState=stock->r_AliveState=AliveState.IsAlive;
   var identity=new IdentityAdapter();identity.Tags.Add(1,101);
   var log=new ManualLogSource();
   int scans=0,ends=0;
   Bookkeeping bk=_=>{};
   NativeQuery patient=(_,id)=>{scans++;return 0;};
   NativeQuery end=(_,id)=>{ends++;return 0;};
   Building building=(_,id,x,y)=>{};
   using var bookHook=new X64ManagedFunctionDetour<Bookkeeping>((ulong)(module+0x118660).ToInt64(),bk,true);
   using var patientHook=new X64ManagedFunctionDetour<NativeQuery>((ulong)(module+0x18DE10).ToInt64(),patient,true);
   using var endHook=new X64ManagedFunctionDetour<NativeQuery>((ulong)(module+0x1853F0).ToInt64(),end,true);
   using var buildingHook=new X64ManagedFunctionDetour<Building>((ulong)(module+0x197CF0).ToInt64(),building,true);
   using(var c=new IconBearerController(log,identity)) {
    c.Install(module,image);
    var native=Marshal.GetDelegateForFunctionPointer<IconBearerController.UpdateDelegate>(module+IconBearerController.HealerUpdate);
    void Call(int id) {Marshal.WriteInt32(module+IconBearerController.ActiveUnit,id);Marshal.WriteInt32(module+0x9302CC,0);native();}
    u->r_AIState=7;u->r_CurrentSpeed=u->r_CurrentSpeed2=1;Call(1);
    Need(scans==0&&u->r_AIState==1,"tagged healing state exits through actual fighter FSM without patient scan");
    Need(u->r_CurrentSpeed==2&&u->r_CurrentSpeed2==2,"default Icon Bearer pace is Crossbowman tier");
    Need(Marshal.ReadInt16((IntPtr)u,0x2CC)==1&&Marshal.ReadInt16((IntPtr)stock,0x2CC)==0,
     "melee targeting is enabled only on exact Icon Bearer, without changing ordinary Healer");
    stock->r_AIState=7;Call(2);Need(scans==1,"untagged stock Healer still scans patients through actual original trampoline");
    u->r_AIState=106;u->r_AnimationTimer=0;Marshal.WriteInt16((IntPtr)u,0x37C,0);Call(1);
    Need(u->r_AnimationFrame==225&&Marshal.ReadInt32((IntPtr)u,0x40)==8,"native horizontal sword attack executes with accelerated cut cadence");
    Need(u->r_UnitChimp==eChimps.CHIMP_TYPE_BEDOUIN_HEALER&&u->r_GlobalId==101,"fighter dispatch preserves carrier and exact save identity");
    // Actual common melee acquisition: minimal same-tile enemy fixture. Only map querying,
    // facing/bookkeeping and final damage dispatch are stubbed; acquisition/state entry are real.
    int meleeTarget=0;
    NativeQuery seedQuery=(_,id)=>0, clearPath=(_,id)=>0;
    Seed seed=_=>{};TargetQuery target=(_,id,tile,height)=>2;
    TargetDirection turn=(_,id,t)=>{};Damage damage=(_,id,t,amount)=>{meleeTarget=t;return 0;};
    using(var sq=new X64ManagedFunctionDetour<NativeQuery>((ulong)(module+0x0CE710).ToInt64(),seedQuery,true))
    using(var sr=new X64ManagedFunctionDetour<Seed>((ulong)(module+0x064D40).ToInt64(),seed,true))
    using(var tq=new X64ManagedFunctionDetour<TargetQuery>((ulong)(module+0x188A20).ToInt64(),target,true))
    using(var td=new X64ManagedFunctionDetour<TargetDirection>((ulong)(module+0x197B20).ToInt64(),turn,true))
    using(var cp=new X64ManagedFunctionDetour<NativeQuery>((ulong)(module+0x193B80).ToInt64(),clearPath,true))
    using(var dh=new X64ManagedFunctionDetour<Damage>((ulong)(module+0x199110).ToInt64(),damage,true)) {
     Marshal.WriteInt16((IntPtr)u,0x92,1);Marshal.WriteInt16((IntPtr)stock,0x92,2);
     Marshal.WriteInt32(module+0x37EDF3C+4,1);Marshal.WriteInt32(module+0x37EDF3C+8,2);
     Marshal.WriteInt32((IntPtr)u,0xD0,1);Marshal.WriteInt16((IntPtr)u,0xF4,8);
     Marshal.WriteInt16(module+0x4C559B0+2,2);u->r_AIState=1;
     var acquire=Marshal.GetDelegateForFunctionPointer<NativeQuery>(module+0x195170);
     Marshal.WriteInt32(module+IconBearerController.ActiveUnit,1);acquire(GameUnitManagerAPI.Instance.Manager,1);
     Need(u->r_AIState==106&&Marshal.ReadInt16((IntPtr)u,0x33A)==2&&meleeTarget==2,
      "actual common melee targeting acquires enemy, enters attack and invokes damage pipeline");
     Marshal.WriteInt16((IntPtr)u,0x33A,0);Marshal.WriteInt16((IntPtr)u,0x92,0);
    }
    for(short f=0;f<8;f++) {u->r_Direction=f;Call(1);Need(u->r_AnimationFrame==(uint)(225+f),"native attack faces direction "+f);}
    Marshal.WriteInt16((IntPtr)u,0x37C,1);Call(1);
    Need(u->r_AnimationFrame==320+1+7&&Marshal.ReadInt32((IntPtr)u,0x40)==4,"native thrust executes with accelerated thrust cadence");
    foreach(var spec in new[]{(106,0,15,144),(106,1,14,73),(107,0,15,144)}) {
     int total=0;
     for(uint phase=0;phase<spec.Item3;phase++) {
      u->r_AIState=(ushort)spec.Item1;Marshal.WriteInt16((IntPtr)u,0x37C,(short)spec.Item2);u->r_AnimationTimer=phase;Call(1);
      total+=Marshal.ReadInt32((IntPtr)u,0x40)+1;
     }
     Need(total==spec.Item4,"actual native troop/building sequence total interval " + spec.Item1+"/"+spec.Item2+" = "+total);
    }
    u->r_AIState=106;Marshal.WriteInt16((IntPtr)u,0x37C,1);
    // Native sequence's terminator toggles attacks and resets its counter. The real code owns that transition.
    int terminal=0;while(Marshal.ReadByte(module+0x32F050+terminal)!=0&&terminal<30)terminal++;
    Need(terminal>1&&terminal<30,"audited thrust sequence has bounded terminator");
    u->r_AnimationTimer=(uint)terminal;Call(1);Need(ends==1&&u->r_AnimationTimer==0&&Marshal.ReadInt16((IntPtr)u,0x37C)==0,"native attack cycle finishes and alternates to cut");
    u->r_AIState=107;u->r_AnimationTimer=5;Marshal.WriteInt32((IntPtr)u,0x3C,200);Call(1);
    Need(c.Snapshot(1,101,out var before)&&before.Started==200,"building attack starts independent visual clock");
    u->r_AnimationTimer=0;Marshal.WriteInt32((IntPtr)u,0x3C,210);Call(1);
    Need(c.Snapshot(1,101,out var after)&&after.Started==210,"repeated building swing resets clock at native counter wrap");
    u->r_AIState=111;Need(!c.Snapshot(1,101,out _),"death cannot reuse stale attack overlay even before alive flag changes");
    foreach(string mode in new[]{"recycled","dead","multiplayer","not-ready"}) {
     u->r_AIState=106;u->r_AnimationFrame=0;
     if(mode=="recycled")u->r_GlobalId=999;
     if(mode=="dead")u->r_AliveState=AliveState.None;
     if(mode=="multiplayer")GameNetworkAPI.Multiplayer=true;
     if(mode=="not-ready")identity.Ready=false;
     Call(1);Need(u->r_AnimationFrame==0,mode+" fails closed to native Healer");
     u->r_GlobalId=101;u->r_AliveState=AliveState.IsAlive;GameNetworkAPI.Multiplayer=false;identity.Ready=true;
    }
    Need(!log.Messages.Any(x=>x.Contains("failed")),"production callback reports no errors");
   }
   Need(Marshal.ReadByte(module+IconBearerController.HealerUpdate)==image[IconBearerController.HealerUpdate],"detour disposal restores native entry");
   Need(Marshal.ReadInt16((IntPtr)u,0x2CC)==0,"disposal restores per-unit melee capability");
   for(int f=0;f<8;f++)for(int phase=0;phase<16;phase++) {
    if(IconBearerRule.TravelSlot(1472+phase*8+f,2,2,f)!=phase*8+f)throw new Exception("default walk loses phase/facing");
    if(IconBearerRule.TravelSlot(phase*8+f,1,2,f)!=1472+phase*8+f)throw new Exception("edited sprint loses phase/facing");
   }
   Need(!IconBearerRule.Runs(3,2)&&IconBearerRule.Runs(1,2)&&!IconBearerRule.Runs(2,2),"sprint only when edited faster than Crossbowman");
   Need(true,"all 128 movement phases/facings preserve walk/sprint selection");
   Console.WriteLine("ALL ICON BEARER CHECKS PASSED; live targeting, rendering and saved-game acceptance remain pending.");return 0;
  }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
 }
}
