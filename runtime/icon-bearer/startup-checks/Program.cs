using System;
using System.IO;
using System.Linq;
using System.Reflection;
using BepInEx.Bootstrap;
using ByzantineIconBearer;
using ByzantineUnits;
using SHCDESE.API;
using SHCDESE.API.LowLevel;
using UnityEngine;
internal static partial class Program {
 private static int assertions;
 private static Plugin plugin;
 private static void Check(bool condition,string message){assertions++;if(!condition)throw new Exception(message);}
 private static void Call(object instance,string name)=>instance.GetType().GetMethod(name,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(instance,null);
 private static Plugin.Driver Driver()=>GameObject.Hosts.SelectMany(h=>h.Components).OfType<Plugin.Driver>().Single();
 private static void Tick(int count=30){for(int i=0;i<count;i++){Time.realtimeSinceStartup+=1f/60;Call(Driver(),"Update");}}
 private static bool Stage(string stage)=>plugin.Logger.Messages.Any(m=>m.Contains("stage="+stage+" "));
 private static bool Reason(string reason)=>plugin.Logger.Messages.Any(m=>m.Contains("reason="+reason));
 private static void Reset(bool register=true) {
  var flags=BindingFlags.Static|BindingFlags.NonPublic;
  (typeof(Plugin).GetField("attacks",flags).GetValue(null) as IDisposable)?.Dispose();
  (typeof(Plugin).GetField("victory",flags)?.GetValue(null) as IDisposable)?.Dispose();
  (typeof(Plugin).GetField("scaledSprites",flags)?.GetValue(null) as IDisposable)?.Dispose();
  (typeof(Plugin).GetField("diagnostics",flags).GetValue(null) as IDisposable)?.Dispose();
  foreach(var field in typeof(Plugin).GetFields(flags))field.SetValue(null,field.FieldType.IsValueType?Activator.CreateInstance(field.FieldType):null);
  GameObject.Hosts.Clear();Camera.Reset();Time.realtimeSinceStartup=0;
  Chainloader.PluginInfos.Clear();CrusaderLibrary.Instance=new CrusaderLibrary();
  UnitSprites.Reset();UnitsPlugin.placement=new Placement();
  if(register)Register();plugin=new Plugin();
  IconBearerController.FailInstall=false;IconBearerController.Installs=IconBearerController.Disposals=0;IconBearerController.Motions.Clear();
  Shader.Available=true;GameNetworkAPI.Multiplayer=false;GameUnitManagerAPI.Instance.Crossbow=2;
 }
 private static void Register()=>Chainloader.PluginInfos["ByzantineUnits"]=new PluginInfo{Instance=new UnitsPlugin{Destroyed=true}};
 private static void Start(bool replay=true){if(replay)CrusaderLibrary.Instance.Raise();Call(plugin,"Awake");if(!replay)CrusaderLibrary.Instance.Raise();Tick();}
 private static SpriteRenderer Bind(int id=7,int global=30,int nativeSlot=1472,int speed=2,int facing=0,string key="byzantine:icon_bearer") {
  UnitsPlugin.placement.Tags[id]=Tuple.Create(global,new UnitVariant{Key=key});
  var r=new SpriteRenderer{sprite=new Sprite("native-run"),sharedMaterial=new Material("native")};
  UnitSprites.bindings[r]=new UnitSprites.Binding{UnitId=id,File=209,Image=nativeSlot+1};
  IconBearerController.Motions[global]=new IconBearerController.Motion{Global=(uint)global,State=101,Speed=speed,Facing=facing,LastBeat=40};return r;
 }
 private static void Paint()=>Call(Driver(),"LateUpdate");
 private static bool SameScaled(Sprite actual,Sprite original) =>
  !ReferenceEquals(actual,original)&&ReferenceEquals(actual.texture,original.texture)&&
  actual.rect.x==original.rect.x&&actual.rect.y==original.rect.y&&actual.rect.width==original.rect.width&&actual.rect.height==original.rect.height&&
  Math.Abs(actual.pivot.x-original.pivot.x)<0.0001&&Math.Abs(actual.pivot.y-original.pivot.y)<0.0001&&
  Math.Abs(original.pixelsPerUnit/actual.pixelsPerUnit-0.95)<0.00001;
 private static void RejectLoader(string atlas,string message) {
  bool rejected=false;try{using(var art=new AttackArt(atlas)) {}}
  catch(InvalidDataException){rejected=true;}
  Check(rejected,message);Check(UnityEngine.Object.Assets.Count==0,message+" cleanup");
 }
 // Actual production Paint/loader with controlled Unity/native boundaries.
 private static int CutClockChecks() {
  int updates=IconBearerRule.CutUpdates;
  if(updates!=61||IconBearerRule.CombatPhase(60,106,0)!=63) {
   Console.WriteLine("EXPECTED_LEGACY_CUT_CLOCK: updates="+updates+" phase60="+IconBearerRule.CombatPhase(60,106,0));return 17;
  }
  Check(Math.Abs(updates/40.0-1.53125)<=1.0/80,"Approved80% cut duration quantized within half a native beat");
  Reset();Start();
  var art=(AttackArt)typeof(Plugin).GetField("attacks",BindingFlags.NonPublic|BindingFlags.Static).GetValue(null);
  foreach(int state in new[]{106,107})for(int facing=0;facing<8;facing++) {
   int global=1000+state*8+facing;
   var renderer=Bind(id:global,global:global,facing:facing);
   var motion=IconBearerController.Motions[global];motion.State=state;motion.Variant=0;motion.Started=0;
   for(int tick=0;tick<61;tick++) {
    motion.LastBeat=(uint)tick;Paint();int expected=tick*63/60;
    art.Frame(expected,facing,false,out Sprite frame,out Material[] materials);
    Check(SameScaled(renderer.sprite,frame)&&ReferenceEquals(renderer.sharedMaterial,materials[0]),"R19 full cut Paint phase/facing/state "+tick+"/"+facing+"/"+state);
   }
   motion.Started=motion.LastBeat=61;Paint();
   art.Frame(0,facing,false,out Sprite first,out Material[] firstMaterials);
   Check(SameScaled(renderer.sprite,first),"Next native cycle starts phase0 immediately after final recovery, no standing tail");
  }
  // Original thrust mapping/complete runtime presentation remains byte-compatible.
  for(int facing=0;facing<8;facing++) {
   int global=3000+facing;var renderer=Bind(id:global,global:global,facing:facing);
   var motion=IconBearerController.Motions[global];motion.State=106;motion.Variant=1;motion.Started=0;
   for(int tick=0;tick<64;tick++) {
    motion.LastBeat=(uint)tick;Paint();int expected=Math.Min(55,tick*64/73);
    art.Frame(expected,facing,true,out Sprite frame,out Material[] materials);
    Check(SameScaled(renderer.sprite,frame)&&ReferenceEquals(renderer.sharedMaterial,materials[0]),"Original thrust Paint preserved "+tick+"/"+facing);
   }
  }
  Check(IconBearerRule.CombatPhase(-1,106,0)==0&&IconBearerRule.CombatPhase(600,106,0)==63,"Cut phase clamps safely at both boundaries");
  Console.WriteLine("CUT_CLOCK_PASS: "+assertions+" production Paint/clock checks,61 beats/full64-phase cut,8facings, original thrust, next-cycle reset. Unity/native snapshot controlled; real native FSM chaining tested separately.");return 0;
 }
 public static int Main(string[] args) {
  if(args.Length<1||args.Length>2)throw new ArgumentException("Supply the verified private attack atlas directory, optional --presentation-regression.");
  string atlas=Path.Combine(AppContext.BaseDirectory,"attacks");Directory.CreateDirectory(atlas);
  foreach(string file in new[]{"manifest.json","frames.tsv","page0.png","page0_m.png"})
   File.Copy(Path.Combine(args[0],file),Path.Combine(atlas,file),true);
  if(args.Length==2 && args[1]=="--cut-clock-regression") return CutClockChecks();
  if(args.Length==2 && args[1]=="--victory-regression")
   return VictoryChecks(Environment.GetEnvironmentVariable("ICON_BEARER_TEST_VICTORY_ATLAS"));
  if(args.Length==2) {
   if(args[1]!="--presentation-regression")throw new ArgumentException("Unknown fixture mode");
   Reset();Start();var renderer=Bind(facing:3);Paint();
   bool size=SameScaled(renderer.sprite,UnitSprites.artByVariant[0].Normal[3].Sprite);
   bool timing=IconBearerRule.CutUpdates==61&&IconBearerRule.ThrustUpdates==64;
   Console.WriteLine(size?"PRESENTATION_SIZE_PASS":"EXPECTED_PREVIOUS_SIZE: production Paint retains original full-size sprite.");
   Console.WriteLine(timing?"PRESENTATION_TIMING_PASS":"EXPECTED_PREVIOUS_TIMING: production attack clocks remain 195/98 updates.");
   return size&&timing?0:17;
  }
  Reset();var owner=Chainloader.PluginInfos["ByzantineUnits"].Instance;
  Check(owner==null&&!ReferenceEquals(owner,null),"Destroyed Unity shell fixture");
  var adapter=new IdentityAdapter();Check(adapter.Initialize(),"Production adapter must survive owner Unity destruction");
  Reset();plugin.Config.Values["General/Enabled"]=false;Call(plugin,"Awake");CrusaderLibrary.Instance.Raise();
  Check(Stage("awake")&&Stage("disabled")&&GameObject.Hosts.Count==0,"Disabled startup must explain itself");
  Reset();Call(plugin,"Awake");Check(Stage("library-subscribed")&&GameObject.Hosts.Count==0&&!Stage("controller-ready"),"No library: no false readiness");
  CrusaderLibrary.Instance.Raise();Tick();Check(Stage("controller-ready"),"Deferred library callback startup");
  Reset();Start();Check(Stage("library-captured")&&Stage("driver-created")&&Stage("driver-update")&&Stage("owner-ready")&&Stage("attack-art-ready")&&Stage("controller-ready"),"Complete replay startup pipeline");
  Check(GameObject.Hosts.Single().Persistent&&IconBearerController.Installs==1,"Persistent driver, one native attach");
  CrusaderLibrary.Instance.Raise();Check(GameObject.Hosts.Count==1,"Duplicate event cannot create duplicate driver");
  Reset(false);Start();Check(Reason("owner-not-registered")&&!Stage("controller-ready"),"Missing owner emits precise waiting reason");
  Tick(1770);Check(Stage("startup-stalled"),"Prolonged startup wait is explicit and continues retrying");
  Register();Tick();Check(Stage("controller-ready"),"Delayed owner can recover");
  Reset();Chainloader.PluginInfos["ByzantineUnits"].Instance=null;Start();Check(Reason("owner-managed-instance-missing"),"Real null explained");
  Register();Tick();Check(Stage("controller-ready"),"Managed instance arrival recovers");
  Reset();UnitsPlugin.placement=null;Start();Check(Reason("placement-not-created"),"Placement waiting reason");
  UnitsPlugin.placement=new Placement();Tick();Check(Stage("controller-ready"),"Placement creation recovers");
  Reset();UnitsPlugin.placement.IsReady=false;Start();Check(Reason("identity-save-handler-not-ready"),"Save handler waiting reason");
  UnitsPlugin.placement.IsReady=true;Tick();Check(Stage("controller-ready"),"Save readiness recovers");
  foreach(var pair in new[]{Tuple.Create(640,"idle"),Tuple.Create(0,"walk"),Tuple.Create(1472,"sprint")}) {
   Reset();var held=UnitSprites.artByVariant[0].Normal[pair.Item1];UnitSprites.artByVariant[0].Normal[pair.Item1]=null;
   Start();Check(Reason(pair.Item2+"-art-not-ready")&&!Stage("controller-ready"),"Missing "+pair.Item2+" blocks native attach");
   UnitSprites.artByVariant[0].Normal[pair.Item1]=held;Tick();Check(Stage("controller-ready"),"Restored art recovers");
  }
  Reset();Shader.Available=false;Start();Check(Stage("inactive")&&!Stage("controller-ready")&&IconBearerController.Installs==0,"Production atlas shader failure fails closed");
  Check(UnityEngine.Object.Assets.Count==0,"Shader failure leaves no owned texture/material/sprite assets");
  Reset();IconBearerController.FailInstall=true;Start();Check(Stage("inactive")&&!Stage("controller-ready")&&IconBearerController.Disposals==1&&UnityEngine.Object.Assets.Count==0,"Hook failure disposes actual loaded resources");
  Reset();Start();
  Check(UnityEngine.Object.Assets.OfType<Sprite>().Count()==1024,"Complete production loader creates all private frames");
  Check(UnityEngine.Object.Assets.OfType<Material>().Count()==7&&UnityEngine.Object.Assets.OfType<Material>().All(m=>m.Textures.ContainsKey("_TeamMask")),"Production team mask and seven chop materials");
  for(int facing=0;facing<8;facing++) {
   var r=Bind(id:7+facing,global:30+facing,nativeSlot:1472+8*5+facing,facing:facing);Paint();
   Check(SameScaled(r.sprite,UnitSprites.artByVariant[0].Normal[8*5+facing].Sprite),"Default walk scales both axes 5%, preserves UV/pivot/texture, facing "+facing);
   Check(ReferenceEquals(r.sharedMaterial,UnitSprites.artByVariant[0].Normal[8*5+facing].ChopMaterials[0]),"Walk actual material facing "+facing);
  }
  Camera.Observe();Check(plugin.Logger.Messages.Any(m=>m.Contains("finalMatches=true")),"Camera verifies selected sprite survives to observation");
  var fast=Bind(id:20,global:50,speed:1,facing:3);Paint();Check(SameScaled(fast.sprite,UnitSprites.artByVariant[0].Normal[1475].Sprite),"Faster override actual sprint frame scaled once");
  var slow=Bind(id:21,global:51,speed:3,facing:4);Paint();Check(SameScaled(slow.sprite,UnitSprites.artByVariant[0].Normal[4].Sprite),"Slower override remains walk at matching scale");
  var cached=slow.sprite;Paint();Check(ReferenceEquals(cached,slow.sprite),"Repeated assignment reuses geometry, never compounds scale");
  var idle=Bind(id:25,global:55,facing:6);IconBearerController.Motions[55].State=1;Paint();
  Check(SameScaled(idle.sprite,UnitSprites.artByVariant[0].Normal[640+8*8+6].Sprite),"Idle has identical world scale and foot pivot");
  for(int variant=0;variant<2;variant++)for(int facing=0;facing<8;facing++) {
   var fighting=Bind(id:40+variant*8+facing,global:70+variant*8+facing,facing:facing);
   var motion=IconBearerController.Motions[70+variant*8+facing];motion.State=106;motion.Variant=variant;
   motion.Started=0;motion.LastBeat=(uint)(variant==0?60:64);Paint();
   var art=(AttackArt)typeof(Plugin).GetField("attacks",BindingFlags.NonPublic|BindingFlags.Static).GetValue(null);
   art.Frame(variant==0?63:55,facing,variant==1,out Sprite last,out Material[] material);
   Check(SameScaled(fighting.sprite,last)&&ReferenceEquals(fighting.sharedMaterial,material[0]),"Complete scaled attack bank/recovery with original texture/pivot/team material, variant/facing "+variant+"/"+facing);
  }
  Check(IconBearerRule.CombatPhase(30,106,0)==31&&IconBearerRule.CombatPhase(60,106,0)==63&&
   IconBearerRule.CombatPhase(50,106,1)==43&&IconBearerRule.CombatPhase(64,106,1)==55,"Approved R19 cut includes complete recovery; original thrust timing preserved");
  var normal=Bind(id:22,global:52);Paint();normal.sprite=new Sprite("later-plugin-overwrite");Camera.Observe();
  Check(plugin.Logger.Messages.Any(m=>m.Contains("global=52")&&m.Contains("finalMatches=false")),"Later renderer overwrite detected");
  var stock=Bind(id:23,global:53,key:"stock:healer");Paint();Check(stock.sprite.name=="native-run","Ordinary Healer renderer unchanged");
  var mp=Bind(id:24,global:54);GameNetworkAPI.Multiplayer=true;Paint();Check(mp.sprite.name=="native-run"&&Reason("multiplayer-disabled"),"Multiplayer untouched");GameNetworkAPI.Multiplayer=false;
  UnitSprites.bindings[normal].CheerDrawn=true;var cheer=new Sprite("cheer");normal.sprite=cheer;Paint();Check(SameScaled(normal.sprite,cheer),"Cheer override retained with matching body scale");
  var corpse=Bind(id:26,global:56);IconBearerController.Motions.Remove(56);var death=new Sprite("native-death");corpse.sprite=death;Paint();
  Check(SameScaled(corpse.sprite,death),"Death without living snapshot keeps native pose/material and same scale");
  var deathScaled=corpse.sprite;Paint();Check(ReferenceEquals(corpse.sprite,deathScaled),"Death fallback cannot shrink repeatedly");
  UnitsPlugin.placement=new Placement();normal.sprite=new Sprite("owner-replaced");Paint();Check(normal.sprite.name=="owner-replaced"&&Reason("identity-not-ready"),"Owner replacement suspends stale adapter");
  Reset();string manifestPath=Path.Combine(atlas,"manifest.json"),manifest=File.ReadAllText(manifestPath);
  string maskPath=Path.Combine(atlas,"page0_m.png");byte[] mask=File.ReadAllBytes(maskPath);
  try {
   File.WriteAllText(manifestPath,manifest.Replace("IconBearerAttacks","WrongUnit"));RejectLoader(atlas,"Wrong manifest unit fails closed");
   File.WriteAllText(manifestPath,"{\"unit\":\"x\",\"unit\":\"y\"}");RejectLoader(atlas,"Duplicate manifest keys fail closed");
   File.WriteAllText(manifestPath,manifest.Replace("\"width\": 4096","\"width\": 4095"));RejectLoader(atlas,"Declared/decoded dimensions must agree");
   File.WriteAllText(manifestPath,manifest);var bad=(byte[])mask.Clone();bad[bad.Length-1]^=1;File.WriteAllBytes(maskPath,bad);
   RejectLoader(atlas,"Changed team mask checksum fails closed after partial page load");
  } finally {File.WriteAllText(manifestPath,manifest);File.WriteAllBytes(maskPath,mask);}
  Reset();var logger=new BepInEx.Logging.ManualLogSource();
  using(var d=new Diagnostics(logger,true,Path.Combine(AppContext.BaseDirectory,"out","trace-cap"))) {
   for(int i=0;i<Diagnostics.MaxRecords+5;i++)d.Event("fixture");
   Check(logger.Messages.Count==Diagnostics.MaxRecords+1,"Trace cap emits one warning, no unbounded output");
  }
  Console.WriteLine("ALL ICON BEARER STARTUP CHECKS PASSED: "+assertions+" assertions; real entry point, adapter, entire atlas loader and renderer assignment. Native hook and Unity hosting are doubles.");
  return 0;
 }
}
