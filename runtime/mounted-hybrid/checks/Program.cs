using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using ByzantineMountedHybrid;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using R3;
internal static unsafe class Program
{
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void Book(IntPtr p);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate long Two(IntPtr p,int id);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void ContactFn(IntPtr manager,int id);
 private static int passed;
 private static void Need(bool b,string text) { if(!b)throw new Exception("FAIL "+text);passed++;Console.WriteLine("PASS "+text); }
 private static void W(GameUnit* u,int off,ushort v)=>NativeWorld.W(u,off,v);
 private static void I(GameUnit* u,int off,int v)=>*(int*)((byte*)u+off)=v;
 // RED probe builds (-p:DefineConstants=RED_PROBE) compile the two FWP-D2 coexistence probes
 // against older production sources and report them instead of stopping at the first one.
 private static readonly List<string> redFindings=new List<string>();
 private static void Probe(bool ok,string text)
 {
#if RED_PROBE
  Console.WriteLine((ok?"PASS ":"RED ")+text);if(!ok)redFindings.Add(text);
#else
  Need(ok,text);
#endif
 }
 private static byte[] Controller(IntPtr module)=>RedBird.Core.Memory.CodePatch.Read((ulong)(module+HybridController.UpdateRva).ToInt64(),NativeCallerRoutes.FunctionLength);
 private static string TryInstall(IntPtr module,byte[] image)
 {
  try{using var guest=new HybridController(new ManualLogSource());guest.Install(module,image);return null;}
  catch(InvalidOperationException ex){return ex.Message;}
 }
 private static int Main(string[] args)
 {
  try {
   if(args.Length>0&&args[0]=="--synthetic"){PatchPolicyChecks.Run(Need);Console.WriteLine("RESULT PASS checks="+passed+" synthetic-only installation=none");return 0;}
   Run(args[0],args.Length>1&&args[1]=="--coexistence");
#if RED_PROBE
   Console.WriteLine("RESULT RED-PROBE red="+redFindings.Count+" passed="+passed);return redFindings.Count==0?0:3;
#else
   Console.WriteLine("RESULT PASS checks="+passed+" installation=none liveQA=pending");return 0;
#endif
  }
  catch(Exception ex) { Console.Error.WriteLine(ex);return 1; }
 }
 private static void Run(string game,bool coexistence)
 {
  // FWP-D2-01/02 policy on synthetic byte images first; no game bytes involved.
  PatchPolicyChecks.Run(Need);
  string productionPlugin=Environment.GetEnvironmentVariable("MOUNTED_HYBRID_CANDIDATE_DLL") ??
   Path.Combine(game,"BepInEx","plugins","ByzantineMountedHybrid","ByzantineMountedHybrid.dll");
  using(var emitted=Mono.Cecil.AssemblyDefinition.ReadAssembly(productionPlugin)) {
   var dependency=emitted.MainModule.GetType("ByzantineMountedHybrid.Plugin").CustomAttributes.SingleOrDefault(a=>
    a.AttributeType.FullName=="BepInEx.BepInDependency"&&a.Constructor.Parameters.Count==2&&
    a.Constructor.Parameters[0].ParameterType.FullName=="System.String"&&
    a.Constructor.Parameters[1].ParameterType.FullName=="System.String"&&a.ConstructorArguments.Count==2&&
    a.ConstructorArguments[0].Value is string guid&&guid=="000shcdese"&&
    a.ConstructorArguments[1].Type.FullName=="System.String");
   Need(dependency!=null&&dependency.AttributeType.Scope is Mono.Cecil.AssemblyNameReference scope&&scope.Name=="BepInEx"&&
    dependency.ConstructorArguments[1].Value is string minimum&&minimum=="2.14.3",
    "emitted production DLL requires Script Extender minimum2.14.3: "+productionPlugin);
  }
  using(var assembly=Mono.Cecil.AssemblyDefinition.ReadAssembly(Path.Combine(game,"BepInEx","plugins","000shcdese","SHCDESE.dll"))) {
   int Offset(string type,string field) {
    var t=assembly.MainModule.GetType(type);int offset=0;
    foreach(var f in t.Fields) {
     if(f.IsStatic)continue;var ft=f.FieldType;var enumType=assembly.MainModule.GetType(ft.FullName);
     if(enumType!=null&&enumType.IsEnum)ft=enumType.Fields[0].FieldType;
     var fixedBuffer=System.Linq.Enumerable.FirstOrDefault(f.CustomAttributes,a=>a.AttributeType.FullName=="System.Runtime.CompilerServices.FixedBufferAttribute");
     if(fixedBuffer!=null)ft=(Mono.Cecil.TypeReference)fixedBuffer.ConstructorArguments[0].Value;
     int elementSize=ft.FullName switch {"System.Byte" or "System.SByte" or "System.Boolean"=>1,"System.Int16" or "System.UInt16"=>2,"System.Int32" or "System.UInt32" or "System.Single"=>4,"System.Int64" or "System.UInt64" or "System.Double"=>8,_=>throw new Exception("Unresolved layout field "+f.FullName)};
     int size=elementSize*(fixedBuffer==null?1:(int)fixedBuffer.ConstructorArguments[1].Value);
     int align=Math.Min(t.PackingSize>0?t.PackingSize:8,elementSize);offset=(offset+align-1)/align*align;
     if(f.Name==field)return offset;offset+=size;
    }throw new Exception("Missing native field "+field);
   }
   Need(Offset("SHCDESE.Interop.GameUnit","r_GlobalId")==0x94&&Offset("SHCDESE.Interop.GameUnit","r_AI_ContextTargetUnitId")==0x39A&&Offset("SHCDESE.Interop.GameUnit","r_AI_ContextTargetUnitGlobalId")==0x39C,"installed Script Extender metadata confirms actual command/global offsets despite inaccurate source comments");
   Need(Offset("SHCDESE.Interop.GameBuilding","r_GlobalId")==0xD8&&Offset("SHCDESE.Interop.GameBuilding","r_AliveState")==0xD0,"installed building metadata confirms audited global/alive offsets");
   foreach(var row in NativeLayoutContracts.UnitFields)
    Need(Offset("SHCDESE.Interop.GameUnit",row.Key)==row.Value,"actual installed metadata field: "+row.Key);
   var attackingGlobal=assembly.MainModule.GetType("SHCDESE.Interop.GameUnit").Fields.SingleOrDefault(f=>f.Name==nameof(GameUnit.r_AttackingUnitGlobalId));
   Need(attackingGlobal!=null&&attackingGlobal.IsPublic&&!attackingGlobal.IsStatic&&attackingGlobal.FieldType.FullName=="System.UInt32",
    "actual Script Extender metadata exposes public instance UInt32 attacking-unit global ID");
  }
  using(var assembly=Mono.Cecil.AssemblyDefinition.ReadAssembly(Path.Combine(game,"BepInEx","plugins","ByzantinePreview","ByzantinePreview.dll"))) {
   var t=assembly.MainModule.GetType("ByzantinePreview.BorderRiderPlacement");
   Need(t!=null&&System.Linq.Enumerable.Any(t.Properties,p=>p.Name=="Active")&&System.Linq.Enumerable.Any(t.Methods,m=>m.Name=="ReadIdentity"&&m.Parameters.Count==3),"installed Border Rider identity owner exposes the production adapter ABI");
  }
  var adapter=new BorderIdentity();
  Need(!adapter.Initialize(),"missing Border Rider owner waits");
  BepInEx.Bootstrap.Chainloader.PluginInfos.Add("ByzantinePreview",new BepInEx.Bootstrap.Info { Instance=new ByzantinePreview.OwnerShell() });
  Need(!adapter.Initialize(),"delayed placement Active waits despite managed owner shell");
  ByzantinePreview.BorderRiderPlacement.Active=new ByzantinePreview.BorderRiderPlacement();
  var tags=ByzantinePreview.BorderRiderPlacement.Active.Tags;tags.Add(1,101);
  Need(adapter.Initialize()&&adapter.Read(1)==101&&adapter.Read(2)==0,"production reflection adapter reads exact tags and preserves stock carriers");
  using var owner=HybridUnits.RegisterIdentityProvider("byzantine:border_rider",adapter.Read,new HybridSettings());
  using(var duplicate=HybridUnits.RegisterIdentityProvider("test:overlap",id=>id==1?101:0,new HybridSettings()))
   Need(!HybridUnits.Read(1,out _,out _),"overlapping identity owners fail closed");
  bool rejected=false;try { using var bad=HybridUnits.RegisterIdentityProvider("byzantine:border_rider",adapter.Read,new HybridSettings()); }catch(InvalidOperationException){rejected=true;}
  Need(rejected,"duplicate owner key rejected");
  using(var mam=HybridUnits.RegisterIdentityProvider("arabian:mameluk",id=>id==3?103:0,new HybridSettings(4,7,14)))
   Need(HybridUnits.Read(3,out int g,out var s)&&g==103&&s.EngageTiles==4,"Mameluk can register independent exact identity and pursuit settings");
  Need(!HybridUnits.Read(3,out _,out _),"provider unload releases Mameluk identity");
  IntPtr module=NativeLibrary.Load(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data","Plugins","x86_64","CrusaderDE.dll"));
  byte[] image=new byte[HybridController.ImageLength];Marshal.Copy(module,image,0,image.Length);
  ByzantineUnits.NativeGuard.RequirePinnedDll(module);
  IntPtr manager=module+0x67E8400;GameUnitManagerAPI.Instance.Manager=manager;Marshal.WriteInt32(manager,4);
  SHCDESE.Detours.BulkUnitDetours.Module=module;
  GameUnitManagerAPI.Instance.TryGetUnitById(1,out GameUnit* u);GameUnitManagerAPI.Instance.TryGetUnitById(2,out GameUnit* e);
  GameUnitManagerAPI.Instance.TryGetUnitById(3,out GameUnit* stock);
  new Span<byte>(u,0x490*3).Clear();
  foreach(int id in new[]{1,2,3}) {
   GameUnitManagerAPI.Instance.TryGetUnitById(id,out var p);p->r_GlobalId=(uint)(100+id);p->r_UnitChimp=eChimps.HorseArcher;p->r_AliveState=AliveState.IsAlive;
   W(p,0x92,(ushort)(id==2?2:1));W(p,0x2D4,1);W(p,0x2CC,1);I(p,0x434,1000);W(p,0xF4,8);
  }
  Marshal.WriteInt32(module+0x37EDF3C+4,1);Marshal.WriteInt32(module+0x37EDF3C+8,2);
  void Position(GameUnit* p,int x,int y) {W(p,0xC0,(ushort)x);W(p,0xC2,(ushort)y);W(p,0xB2,(ushort)(x*8+4));W(p,0xB4,(ushort)(y*8+4));I(p,0xD0,y*800+x);}
  for(int y=8;y<=18;y++) {
   Marshal.WriteInt32(module+0x402FF2C+y*12,y*800);
   for(int x=8;x<=22;x++){int tile=y*800+x;Marshal.WriteByte(module+0x3A11EA4+tile,1);Marshal.WriteInt16(module+0x50EC690+tile*2,1);Marshal.WriteInt16(module+0x3AAE2A4+tile*2,(short)y);}
  }
  Position(u,10,10);Position(e,15,10);Position(stock,10,12);
  var world=new NativeWorld(module);
  Need(world.Enemy(1,u,2,102,out _)&&!world.Enemy(1,u,2,999,out _),"actual native enemy eligibility accepts enemy and rejects recycled target global");
  Need(world.Contact(u,e,out int cx,out int cy)&&cx==14&&cy==9,"actual native PCL graph plus mounted contact selects closest valid contact tile");
  W(e,0xB6,48);Need(!world.Contact(u,e,out _,out _),"elevated wall enemy is not mounted-reachable");W(e,0xB6,0);
  for(int y=9;y<=11;y++)for(int x=14;x<=16;x++)if(x!=15||y!=10)Marshal.WriteInt32(module+0x48F71B0+(y*800+x)*4,0x100);
  Need(!world.Contact(u,e,out _,out _),"all obstructed contact tiles reject melee instead of charging wall");
  for(int y=9;y<=11;y++)for(int x=14;x<=16;x++)Marshal.WriteInt32(module+0x48F71B0+(y*800+x)*4,0);
  // Native graph query returns 0 between disconnected regions with no gates in this fixture.
  Marshal.WriteInt32(module+0x60AD660,1);
  for(int y=9;y<=11;y++)for(int x=14;x<=16;x++)Marshal.WriteInt16(module+0x50EC690+(y*800+x)*2,2);
  Need(!world.Contact(u,e,out _,out _),"actual graph rejects disconnected ground rather than comparing height alone");
  for(int y=9;y<=11;y++)for(int x=14;x<=16;x++)Marshal.WriteInt16(module+0x50EC690+(y*800+x)*2,1);
  W(u,0x332,1);I(u,0x39C,201);I(u,0x3A4,10*800+15);
  Marshal.WriteInt32(module+0x64CCBB0+0x32C+0x134,201);Marshal.WriteInt16(module+0x64CCBB0+0x32C+0x12C,2);
  Need(world.Building(u,out int bx,out int by)&&bx==15&&by==10,"reachable building preserves the engine's already chosen contact tile");
  I(u,0x39C,999);Need(!world.Building(u,out _,out _),"recycled building global refuses melee");
  W(u,0x332,4000);Need(!world.Building(u,out _,out _),"invalid building slot is bounded before pointer read");W(u,0x332,0);I(u,0x39C,0);
  // FWP-D2-02: another owner detours the two functions the hybrid only calls (0.1.2 refused both).
  using(var foreign=new CallOnlyOwners(module)) {
   string refusal=TryInstall(module,image);
   Probe(refusal==null,"controller installs while another owner detours call-only 0xE2610 (entry detour) and 0x1867A0 ("+foreign.EligibleDisplaced+"-byte inline hook)"+(refusal==null?"":": "+refusal));
   var through=new NativeWorld(module);int graphCalls=foreign.GraphCalls;
   Need(through.Enemy(1,u,2,102,out _)&&!through.Enemy(1,u,2,999,out _),"enemy eligibility called through another owner's 0x1867A0 inline hook keeps the native results");
   Need(through.Contact(u,e,out int gx,out int gy)&&gx==14&&gy==9&&foreign.GraphCalls>graphCalls,"region graph query reaches another owner's 0xE2610 detour and keeps the native contact tile");
  }
  using(var body=new RedBird.X64.Hooks.X64AssemblyPatch((ulong)(module+0x1867A0+5).ToInt64(),3)){
   body.Generate((asm,_)=>asm.nop());body.Enable();
   string refusal=TryInstall(module,image);
   Need(refusal!=null&&refusal.Contains("conflict at RVA 1867A0"),"call-only 0x1867A0 with a rewritten body behind an intact entry (not a detour) is refused");
  }
  // Named fixture boundaries: tribe stance API, move path builder, per-tribe housekeeping,
  // idle collision and path-completion; controller and native Horse Archer FSM are real.
  int moves=0,lastX=0,lastY=0,shots=0;bool moveWorks=true,writePath=true;
  NativeWorld.MoveFn move=(p,id,x,y,a)=>{moves++;lastX=x;lastY=y;GameUnitManagerAPI.Instance.TryGetUnitById(id,out var q);W(q,0xE8,(ushort)x);W(q,0xEA,(ushort)y);W(q,0xF2,(ushort)(moveWorks&&writePath?2:0));W(q,0xF8,(ushort)(moveWorks&&writePath?4:0));return moveWorks?1:0;};
  Book book=_=>{};Two idle=(_,id)=>0,completion=(_,id)=>0;
  using var mh=new X64ManagedFunctionDetour<NativeWorld.MoveFn>((ulong)(module+0x196280).ToInt64(),move,true);
  using var bh=new X64ManagedFunctionDetour<Book>((ulong)(module+0x118660).ToInt64(),book,true);
  using var ih=new X64ManagedFunctionDetour<Two>((ulong)(module+0x181890).ToInt64(),idle,true);
  using var ch=new X64ManagedFunctionDetour<Two>((ulong)(module+0x188340).ToInt64(),completion,true);
  // Native shot entry is a named sentinel, not actual projectiles/audio. Both
  // stock and inaccessible-target requests must still reach it exactly once.
  HybridController.ShootFn shot=id=>shots++;
  using var shotOwner=new X64ManagedFunctionDetour<HybridController.ShootFn>((ulong)(module+HybridController.ShootRva).ToInt64(),shot,true);
  // Reproduce the installed Fire Siphoner's target-search entry ownership. The
  // callback is a forwarding stand-in; the native entry/trampoline are real.
  using var priorQueryOwner=coexistence?new ExistingQueryOwner(module):null;
  byte[] sharedQueryBefore=new byte[32];Marshal.Copy(module+HybridController.QueryRva,sharedQueryBefore,0,32);
  // FWP-D2-01: SE 2.14.1 inline hooks at its three engage-range sites in this function
  // (BulkUnitDetours.cs:1136, 1153-1164), published like SE's UnitEngageRangedHooks (:1322).
  // They stay installed for the rest of the run, as in the live game.
  using var seStubs=new InlineOwners(module,"SE-style engage-range fixture",0x16E62C,0x16E73F,0x16E97A);
  SHCDESE.Detours.BulkUnitDetours.UnitEngageRangedHooks[eChimps.HorseArcher]=seStubs.Handles;
  var seSpans=seStubs.Handles.Select(h=>new {Start=(int)((long)h.Hook.TargetAddress-module.ToInt64()),Length=h.Hook.DisplacedByteCount}).ToArray();
  Need(seSpans.Select(s=>s.Start+s.Length).SequenceEqual(new[]{0x16E63C,0x16E74E,0x16E989}),
   "SE-style engage-range hooks displace "+string.Join(", ",seSpans.Select(s=>s.Start.ToString("X")+"+"+s.Length))+" and end exactly at hybrid CALLs 16E63C, 16E74E, 16E989");
  byte[] seInstalled=Controller(module);
  {
   string refusal=TryInstall(module,image);
   Probe(refusal==null,"controller installs beside SE 2.14 engage-range stubs inside the Horse Archer update (0.1.2 refused: conflict at RVA 16E62C)"+(refusal==null?"":": "+refusal));
   Need(Controller(module).AsSpan().SequenceEqual(seInstalled),"a controller installed beside SE stubs restores only its own bytes on disposal");
  }
#if RED_PROBE
  return;
#endif
  byte[] callsOriginal=RedBird.Core.Memory.CodePatch.Read((ulong)(module+HybridController.UpdateRva).ToInt64(),NativeCallerRoutes.FunctionLength);
  bool rollback=false;
  try{using var injected=new NativeCallerRoutes(module,image,(_,_)=>0,_=>{},n=>{if(n==3)throw new InvalidOperationException("injected third caller failure");});}
  catch(InvalidOperationException ex){rollback=ex.Message=="injected third caller failure";}
  Need(rollback&&RedBird.Core.Memory.CodePatch.Read((ulong)(module+HybridController.UpdateRva).ToInt64(),NativeCallerRoutes.FunctionLength).AsSpan().SequenceEqual(callsOriginal),"partial caller installation failure restores the complete native controller bytes");
  using(var collision=new RedBird.X64.Hooks.X64AssemblyPatch((ulong)(module+NativeCallerRoutes.QuerySites[0]).ToInt64(),5)){
   collision.Generate((asm,_)=>asm.call((ulong)(module+HybridController.QueryRva+5).ToInt64()));collision.Enable();
   byte[] conflicted=RedBird.Core.Memory.CodePatch.Read((ulong)(module+HybridController.UpdateRva).ToInt64(),NativeCallerRoutes.FunctionLength);
   bool refused=false;try{using var badController=new HybridController(new ManualLogSource());badController.Install(module,image);}catch(InvalidOperationException){refused=true;}
   Need(refused&&RedBird.Core.Memory.CodePatch.Read((ulong)(module+HybridController.UpdateRva).ToInt64(),NativeCallerRoutes.FunctionLength).AsSpan().SequenceEqual(conflicted),"unknown caller-site owner is refused before any other caller is changed");
  }
  // 0.1.3: an unknown interior owner outside the hybrid's spans is accepted and left intact
  // (0.1.2 refused it); one whose displaced bytes cover a hybrid CALL is still refused.
  using(var interior=new RedBird.X64.Hooks.X64AssemblyPatch((ulong)(module+HybridController.UpdateRva+0x120).ToInt64(),2)){
   interior.Generate((asm,_)=>asm.nop());interior.Enable();
   var changed=Controller(module);string refusal=null;bool routed=false;
   try{
    using var guest=new HybridController(new ManualLogSource());guest.Install(module,image);
    var during=Controller(module);int site=NativeCallerRoutes.QuerySites[0]-HybridController.UpdateRva;
    routed=!during.AsSpan(site,5).SequenceEqual(changed.AsSpan(site,5))&&during.AsSpan(0x120,2).SequenceEqual(changed.AsSpan(0x120,2));
   }catch(InvalidOperationException ex){refusal=ex.Message;}
   Need(refusal==null&&routed&&Controller(module).AsSpan().SequenceEqual(changed),
       "unknown interior owner outside the hybrid's spans is accepted, left intact while routed, and disposal restores only the hybrid's bytes"+(refusal==null?"":": "+refusal));
  }
  using(var overlap=new InlineOwners(module,"overlapping inline fixture",0x16E943)){
   var changed=Controller(module);string refusal=TryInstall(module,image);
   Need(refusal!=null&&refusal.Contains("conflict at RVA 16E945")&&Controller(module).AsSpan().SequenceEqual(changed),
       "another owner's inline hook at 16E943 displacing "+overlap.Handles[0].Hook.DisplacedByteCount+" bytes over hybrid CALL 16E945 is refused without changing any native bytes");
  }
  SHCDESE.Detours.BulkUnitDetours.c_game_unit_issueorder_movehere_hook.IsInstalled=false;
  bool plannerMissing=false;try{_=new NativePlanner(new ManualLogSource(),manager);}catch(InvalidOperationException){plannerMissing=true;}
  Need(plannerMissing,"missing Script Extender planner capability refuses activation");
  SHCDESE.Detours.BulkUnitDetours.c_game_unit_issueorder_movehere_hook.IsInstalled=true;
  var controllerLog=new ManualLogSource();
  using var c=new HybridController(controllerLog);c.Install(module,image);
  var tick=Marshal.GetDelegateForFunctionPointer<HybridController.UpdateFn>(module+HybridController.UpdateRva);
  void Call(int id,int beat){Marshal.WriteInt32(module+0x9302C4,id);Marshal.WriteInt32(module+0x9302CC,0);GameUnitManagerAPI.Instance.TryGetUnitById(id,out var p);I(p,0x3C,beat);tick();}
  void Attack(){c.Clear();u->r_AIState=0;W(u,0x398,4);W(u,0x39A,2);I(u,0x39C,102);W(u,0x420,5);W(u,0x340,2);}
  Attack();Call(1,100);
  Need(u->r_AIState==101&&moves==1&&lastX==14&&lastY==9&&NativeWorld.U(u,0x420)==0,"production hook converts explicit reachable attack to native mounted pursuit and retires bow sequence");
  Need(u->r_GlobalId==101&&(int)u->r_UnitChimp==74&&NativeWorld.U(u,0x398)==4,"pursuit preserves carrier, saved global and explicit order");
  Call(1,101);Need(moves==1,"pursuit replanning is throttled rather than reissued every native tick");
  byte[] saved=c.Save();c.Clear();c.Load(saved);Call(1,102);Need(moves==1,"save roundtrip preserves engagement without issuing a duplicate move");
  byte[] corrupt=(byte[])saved.Clone();corrupt[0]=99;bool badSave=false;try{c.Load(corrupt);}catch(InvalidDataException){badSave=true;}
  Need(badSave&&c.Save().Length==8,"invalid save clears ephemeral engagements and is rejected");
  Attack();u->r_AIState=4;W(e,0xB6,48);int oldMoves=moves,oldShots=shots;Call(1,103);
  Need(moves==oldMoves&&shots==oldShots+1,"inaccessible wall target retains one native bow request rather than a mounted charge");W(e,0xB6,0);
  Attack();u->r_AIState=4;oldShots=shots;Call(1,104);
  Need(u->r_AIState==101&&shots==oldShots&&NativeWorld.U(u,0x420)==0,"reachable target interrupts active bow action and pursues without a shot");
  Attack();W(u,0x398,9);W(u,0x332,1);I(u,0x39C,201);I(u,0x3A4,10*800+15);u->r_AIState=4;oldShots=shots;Call(1,104);
  Need(u->r_AIState==101&&lastX==15&&lastY==10&&NativeWorld.U(u,0x398)==9&&shots==oldShots,"explicit building attack keeps its native contact point and suppresses bow pursuit");W(u,0x332,0);
  using(SHCDESE.EventAPI.Units.UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(a=>{if(a.Phase==SHCDESE.EventAPI.EventHookPhase.Pre){a.SkipOriginalFunction=true;a.ReturnValue=1;}})){
   Attack();u->r_AIState=4;oldMoves=moves;Call(1,105);
   Need(moves==oldMoves&&u->r_AIState!=101&&NativeWorld.U(u,0x420)==5,"skipped planner returning positive cannot authorize pursuit or retire a bow sequence");
  }
  using(SHCDESE.EventAPI.Units.UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(a=>{if(a.Phase==SHCDESE.EventAPI.EventHookPhase.Pre)a.TileX=21;})){
   Attack();u->r_AIState=4;Call(1,106);
   Need(NativeWorld.U(u,0xE8)==21&&u->r_AIState!=101&&NativeWorld.U(u,0x420)==5,"redirected planner destination is preserved without forcing the original pursuit");
  }
  using(SHCDESE.EventAPI.Units.UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(a=>{if(a.Phase==SHCDESE.EventAPI.EventHookPhase.Pre)u->r_GlobalId=999;})){
   Attack();u->r_AIState=4;Call(1,107);
   Need(u->r_GlobalId==999&&u->r_AIState!=101&&NativeWorld.U(u,0x420)==5,"source recycled inside planner receives no custom state or bow write");u->r_GlobalId=101;
  }
  using(SHCDESE.EventAPI.Units.UnitR3EventHooks.OnUnitMoveHere.Observable.Subscribe(a=>{if(a.Phase==SHCDESE.EventAPI.EventHookPhase.Pre)W(u,0x398,3);} )){
   Attack();u->r_AIState=4;Call(1,108);
   Need(NativeWorld.U(u,0x398)==3&&u->r_AIState!=101&&NativeWorld.U(u,0x420)==5,"replacement order inside planner is not overwritten by stale attack commitment");
  }
  writePath=false;Attack();u->r_AIState=4;Call(1,109);
  Need(u->r_AIState!=101,"positive planner result without a native path cannot claim movement");writePath=true;
  // The preceding fault/redirect probes issue their own moves. Reset counters
  // for the original lifecycle cases without altering their expected scenarios.
  moves=1;
  c.Load(saved);W(u,0x398,3);W(u,0x39A,0);I(u,0x39C,0);W(u,0xE8,20);W(u,0xEA,14);u->r_AIState=1;
  Call(1,104);Need(moves==1&&NativeWorld.U(u,0xE8)==20,"replacement player move cancels obsolete melee commitment without restoring old order");
  GameTribeManagerAPI.Instance.Stance(TribeStance.Defensive);c.Clear();u->r_AIState=0;
  Marshal.WriteInt32(module+0x379CE58+0x583C,1);Marshal.WriteInt16(module+0x38C19E8+20000,2);Marshal.WriteInt32(module+0x38ED908+40000,102);
  Call(1,107);Need(moves==2&&u->r_AIState==101,"moving defensive hybrid acquires reachable visible enemy for melee");
  e->r_AliveState=AliveState.None;Call(1,108);Need(moves==3&&lastX==20&&lastY==14,"automatic engagement resumes original player destination after target dies");
  e->r_AliveState=AliveState.IsAlive;c.Clear();u->r_AIState=0;GameTribeManagerAPI.Instance.Stance(TribeStance.Hold);int before=moves;Call(1,119);
  Need(moves==before,"hold-ground stance does not chase opportunistic targets");
  Attack();GameNetworkAPI.Multiplayer=true;u->r_AIState=1;Call(1,120);Need(moves==before&&NativeWorld.U(u,0x420)==5,"multiplayer falls through without touching exact hybrid bow/pursuit");GameNetworkAPI.Multiplayer=false;
  c.Clear();u->r_AIState=1;u->r_GlobalId=999;Call(1,121);Need(moves==before,"recycled rider slot refuses old exact identity");u->r_GlobalId=101;
  c.Clear();stock->r_AIState=0;
  byte[] stockInitial=new ReadOnlySpan<byte>(stock,0x490).ToArray();Call(3,122);
  byte[] stockOutput=new ReadOnlySpan<byte>(stock,0x490).ToArray();
  Need(moves==before,"stock Horse Archer never receives custom melee route");
  // Compare the original native query from an identical fixture after detach.
  var qn=Marshal.GetDelegateForFunctionPointer<HybridController.QueryFn>(module+HybridController.QueryRva);
  byte[] queryInitial=new ReadOnlySpan<byte>(stock,0x490).ToArray();int priorQueryCount=priorQueryOwner?.Calls??0;long queryResult=qn(manager,3);
  if(coexistence)Need(priorQueryOwner.Calls==priorQueryCount+1,"unscoped query reaches existing RedBird shared entry owner exactly once");
  byte[] queryOutput=new ReadOnlySpan<byte>(stock,0x490).ToArray();
  // Independent review supplied this sparse real-native contact continuation.
  // Unit positions are set by the fixture; actual traversal remains live QA.
  Attack();Position(u,14,10);Position(e,15,10);u->r_AIState=101;W(u,0xF2,0);W(u,0xF4,8);W(u,0xF8,0);
  W(u,0x2A2,0);W(u,0x33A,0);I(u,0x33C,0);W(u,0x3CE,0);
  int[] offsets={-800,-799,1,801,800,799,-1,-801};
  for(int y=8;y<=18;y++)for(int d=0;d<8;d++)Marshal.WriteInt32(module+0x405EDB0+(y*8+d)*4,offsets[d]);
  Marshal.WriteInt16(module+0x4C559B0+(10*800+14)*2,1);Marshal.WriteInt16(module+0x4C559B0+(10*800+15)*2,2);
  Marshal.WriteByte(module+0x51D75F0+(10*800+15),2);
  Marshal.WriteInt32(module+0x9302C4,1);
  I(u,0x3C4,100000);I(u,0x3C8,100000);I(e,0x3C4,100000);I(e,0x3C8,100000);
  var contactNative=Marshal.GetDelegateForFunctionPointer<ContactFn>(module+0x195170);
  var completionNative=ch.Trampoline;
  Position(u,10,10);W(u,0xF2,2);W(u,0xF8,4);W(u,0x33A,0);I(u,0x33C,0);
  Marshal.WriteInt16(module+0x4C559B0+(10*800+14)*2,0);
  Marshal.WriteInt16(module+0x4C559B0+(10*800+10)*2,1);
  contactNative(manager,1);
  Need(u->r_AIState==101&&NativeWorld.U(u,0x33A)==0&&completionNative(manager,1)==0,"actual distant contact rejects melee and actual completion retains unfinished path");
  Attack();Call(1,300);int replanMoves=moves;Call(1,301);Call(1,312);
  Need(moves==replanMoves+1&&u->r_AIState==101,"explicit engagement replans only after the twelve-beat bound");
  Position(u,14,10);W(u,0xF2,0);W(u,0xF8,0);
  Marshal.WriteInt16(module+0x4C559B0+(10*800+10)*2,0);
  Marshal.WriteInt16(module+0x4C559B0+(10*800+14)*2,1);
  Need(completionNative(manager,1)==1,"actual native completion acknowledges terminal path flags");
  W(u,0xF4,0);contactNative(manager,1);
  Need(u->r_AIState==101&&NativeWorld.U(u,0x33A)==2&&NativeWorld.I(u,0x33C)==102&&NativeWorld.U(u,0x3CE)==1,"actual contact publishes victim/global and pending melee before the native movement boundary");
  W(u,0xF4,8);contactNative(manager,1);
  Need(u->r_AIState==106&&NativeWorld.U(u,0x33A)==2&&NativeWorld.I(u,0x33C)==102,"actual native contact enters melee at adjacent enemy with correct victim/global");
  int contactMoves=moves;Call(1,130);
  Need(u->r_AIState==106&&moves==contactMoves,"hybrid preserves actual native contact edge without replanning");
  Need(controllerLog.Messages.Any(message=>message.Contains("[HYBRID] native-melee-observed")&&message.Contains("victim=2 victim_global=102")),
   "production contact diagnostic reads the named native attacking-unit global ID unchanged");
  Position(u,10,10);Position(e,15,10);moves=before;
  Attack();u->r_AIState=106;W(u,0x33A,2);Call(1,130);Need(u->r_AIState==106&&moves==before,"native melee state is retained without extra movement or damage dispatch");
  c.Clear();Attack();u->r_AIState=0;moveWorks=false;Call(1,140);Need(NativeWorld.U(u,0x420)==0,"temporary path crowding keeps melee commitment and suppresses new bow sequence");moveWorks=true;
  c.Clear();moveWorks=true;
  for(int generation=201;generation<233;generation++){
   u->r_GlobalId=(uint)generation;tags[1]=generation;u->r_AIState=0;
   W(u,0x398,4);W(u,0x39A,2);I(u,0x39C,102);Call(1,generation+1000);
  }
  var singleGeneration=c.Save();
  Need(BitConverter.ToInt32(singleGeneration,4)==1,"recycled source slot retains only current engagement rather than historical globals");
  byte[] duplicateSlot=new byte[singleGeneration.Length*2-8];singleGeneration.CopyTo(duplicateSlot,0);
  Array.Copy(singleGeneration,8,duplicateSlot,singleGeneration.Length,singleGeneration.Length-8);
  BitConverter.GetBytes(2).CopyTo(duplicateSlot,4);BitConverter.GetBytes((uint)233).CopyTo(duplicateSlot,singleGeneration.Length);
  bool duplicateRejected=false;try{c.Load(duplicateSlot);}catch(InvalidDataException){duplicateRejected=true;}
  Need(duplicateRejected&&c.Save().Length==8,"save payload cannot reintroduce duplicate generations of a source slot");
  u->r_GlobalId=101;tags[1]=101;c.Clear();
  LateCallbackChecks.Run(c,module,(IntPtr)stock,stockInitial,priorQueryOwner,Need,()=>shots);
  byte[] sharedQueryAfter=new byte[32];Marshal.Copy(module+HybridController.QueryRva,sharedQueryAfter,0,32);
  Need(sharedQueryBefore.AsSpan().SequenceEqual(sharedQueryAfter),"hybrid disposal preserves pre-existing shared query entry bytes");
  Need(Controller(module).AsSpan().SequenceEqual(seInstalled),"hybrid disposal leaves the SE-style engage-range stubs installed and restores its own CALLs and entry");
  stockInitial.CopyTo(new Span<byte>(stock,0x490));Call(3,122);
  Need(new ReadOnlySpan<byte>(stock,0x490).SequenceEqual(stockOutput),"untagged carrier output matches original native update byte for byte after detachment");
  queryInitial.CopyTo(new Span<byte>(stock,0x490));
  Need(qn(manager,3)==queryResult&&new ReadOnlySpan<byte>(stock,0x490).SequenceEqual(queryOutput),"unscoped query matches original native return and output after detachment");
  using(var competing=new X64ManagedFunctionDetour<HybridController.UpdateFn>((ulong)(module+HybridController.UpdateRva).ToInt64(),()=>{},true)) {
   using var rejectedController=new HybridController(new ManualLogSource());bool conflict=false;
   try{rejectedController.Install(module,image);}catch(InvalidOperationException){conflict=true;}
   Need(conflict,"existing native detour conflict rejected without replacing other mod");
  }
  // Full production Awake -> library event -> persistent driver -> native hook route.
  // Unity/BepInEx/save host doubles are explicit; no game/Steam/desktop process runs.
  owner.Dispose();BepInEx.Settings.Enable=false;var disabled=new Plugin();
  var awake=typeof(Plugin).GetMethod("Awake",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
  awake.Invoke(disabled,null);Need(disabled.Logger.Messages.Exists(s=>s.Contains("disabled reason=config")),"production plugin disabled gate is observable");
  BepInEx.Settings.Enable=true;var plugin=new Plugin();awake.Invoke(plugin,null);
  SHCDESE.API.LowLevel.CrusaderLibrary.Instance.Raise(module,image);
  Need(ModSaveDataAPI.Instance.Registered&&UnityEngine.GameObject.LastDriver is Plugin.Driver,"production library callback installs hooks, registers save owner and creates driver");
  var driver=UnityEngine.GameObject.LastDriver;
  var driverUpdate=driver.GetType().GetMethod("Update",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
  for(int i=0;i<60;i++)driverUpdate.Invoke(driver,null);
  Need(HybridUnits.Read(1,out int finalGlobal,out _)&&finalGlobal==101,"production readiness driver registers exact Border Rider owner");
  u->r_AIState=0;W(u,0x398,4);W(u,0x39A,2);I(u,0x39C,102);int prior=moves;Call(1,200);
  Need(moves==prior+1&&u->r_AIState==101,"production startup reaches actual native hybrid decision and movement assignment");
  var payload=ModSaveDataAPI.Instance.Save(null);ModSaveDataAPI.Instance.Reset();ModSaveDataAPI.Instance.Load(payload,null);
  Need(ModSaveDataAPI.Instance.Save(null).Length==payload.Length,"production save callbacks preserve engagement payload");
  driver.GetType().GetMethod("OnDestroy",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).Invoke(driver,null);
  Need(!ModSaveDataAPI.Instance.Registered&&!HybridUnits.Read(1,out _,out _),"production driver teardown detaches hooks and unregisters identities/save owner");
  seStubs.Dispose();
  Need(Controller(module).AsSpan().SequenceEqual(image.AsSpan(HybridController.UpdateRva,NativeCallerRoutes.FunctionLength)),"SE-style stubs removed: the Horse Archer update equals the disk image again");
 }
}
