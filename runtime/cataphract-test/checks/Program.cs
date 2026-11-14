using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Mono.Cecil;
using ByzantineCataphractTest;
static class Program
{
 static int checks;
 static void Check(bool value,string name){if(!value)throw new Exception(name);checks++;}
 static TypeDefinition Find(AssemblyDefinition a,string n)=>a.MainModule.GetType(n)??throw new Exception("Missing "+n);
 static void Contract(AssemblyDefinition a)
 {
  var swap=Find(a,"ByzantineUnits.UnitSprites");var route=Find(a,"ByzantineUnits.UnitPlacement");var binding=swap.NestedTypes.Single(t=>t.Name=="Binding");
  foreach(var p in new[]{("placement","ByzantineUnits.UnitPlacement"),("cheerActive","System.Boolean")})Check(swap.Fields.Any(f=>f.Name==p.Item1&&f.FieldType.FullName==p.Item2&&f.IsStatic),p.Item1);
  Check(swap.Fields.Single(f=>f.Name=="bindings").FieldType.FullName.StartsWith("System.Collections.Generic.Dictionary`2<UnityEngine.SpriteRenderer,ByzantineUnits.UnitSprites/Binding>"),"binding dictionary");
  Check(binding.Fields.Any(f=>f.Name=="UnitId"&&f.FieldType.FullName=="System.Int32"),"bound id");Check(binding.Fields.Any(f=>f.Name=="Chimp"&&f.FieldType.FullName=="Chimp"),"bound chimp");
  var tag=route.Methods.Single(m=>m.Name=="TryReadTag");Check(tag.ReturnType.FullName=="System.Boolean"&&tag.Parameters.Select(p=>p.ParameterType.FullName).SequenceEqual(new[]{"System.Int32","System.Int32&","ByzantineUnits.UnitVariant&","System.Int32&","System.Int32&"}),"exact Tag signature");
  Check(route.Properties.Any(p=>p.Name=="ArmedVariant"&&p.PropertyType.FullName=="ByzantineUnits.UnitVariant"),"armed variant");
  var app=route.Methods.Single(m=>m.Name=="CataphractAppearanceFor");Check(app.ReturnType.FullName=="ByzantineHorse.CataphractAppearance"&&app.Parameters.Count==1&&app.Parameters[0].ParameterType.FullName=="System.Int32","appearance signature");
  Check(Find(a,app.ReturnType.FullName).Fields.Any(f=>f.Name=="Weapon"&&f.FieldType.FullName=="ByzantineHorse.CataphractWeapon"),"weapon field");
  Check(swap.Methods.Any(m=>m.Name=="IsEditorCursor"&&m.IsStatic&&m.ReturnType.FullName=="System.Boolean"&&m.Parameters.Count==1&&m.Parameters[0].ParameterType.FullName=="UnityEngine.SpriteRenderer"),"cursor signature");
 }
 // Explicit input/output traces exercise the production selector, not a second
 // selector implementation. Repeating the trace also crosses a real tick rewind.
 readonly struct ClockSample
 {
  internal readonly int Slot,Tick;internal readonly bool Alternate,Selected,Cheer;
  internal ClockSample(int slot,int tick,bool alternate=false,bool selected=false,bool cheer=false)
  {Slot=slot;Tick=tick;Alternate=alternate;Selected=selected;Cheer=cheer;}
 }
 static ClockSample[] ClockSamples()=>new[]{
  new ClockSample(387,0),new ClockSample(387,576),new ClockSample(387,576,selected:true),
  new ClockSample(3,600),new ClockSample(3,601,alternate:true),new ClockSample(131,602),
  new ClockSample(579,700),new ClockSample(579,800),new ClockSample(579,900),
  new ClockSample(387,1000,cheer:true),new ClockSample(387,1178),new ClockSample(387,1180),
  new ClockSample(1443,1200),new ClockSample(1443,1392),new ClockSample(1635,1400),new ClockSample(1635,1592)};
 static void ExactClockNames()
 {
  var samples=ClockSamples();
  string[][] names={
   new[]{"mace_rest","mace_rare_rest","mace_rest","mace_walk","mace_walk","mace_canter",
    "mace_melee","mace_melee","mace_melee","mace_cheer","mace_cheer","mace_rest",
    "mace_death","mace_death","mace_arrow_death","mace_arrow_death"},
   new[]{"lance_rest","lance_rare_rest","lance_rest","lance_walk","lance_walk","lance_canter",
    "medium_lance","downward_lance","medium_lance","lance_cheer","lance_cheer","lance_rest",
    "lance_death","lance_death","lance_arrow_death","lance_arrow_death"}};
  int[][] phases={new[]{0,0,0,0,1,0,0,14,28,0,89,0,0,96,0,96},new[]{0,0,0,0,1,0,0,0,0,0,89,0,0,96,0,96}};
  for(int weapon=0;weapon<2;weapon++)
  {
   var clock=new ActionClock();
   for(int replay=0;replay<2;replay++)for(int i=0;i<samples.Length;i++)
   {
    var s=samples[i];var draw=clock.Select(s.Slot,s.Alternate,s.Tick,weapon,7,s.Selected,s.Cheer);
    Check(draw.HasValue&&draw.Value.Action==names[weapon][i]&&draw.Value.Phase==phases[weapon][i]&&draw.Value.Facing==3,
     "exact action/phase/facing trace "+weapon+"/"+replay+"/"+i);
   }
   var folded=new ActionClock();var walk=folded.Select(723,false,0,weapon,7,false,false).Value;
   Check(walk.Action==names[weapon][3]&&walk.Phase==0&&walk.Facing==3,"folded native walk route");
   var canter=folded.Select(851,false,1,weapon,7,false,false).Value;
   Check(canter.Action==names[weapon][5]&&canter.Phase==0&&canter.Facing==3,"folded native canter route");
  }
  // Weapon selection is current-call data, even when the action kind is stable.
  var changed=new ActionClock();changed.Select(3,false,0,0,7,false,false);
  var swap=changed.Select(3,false,1,1,7,false,false).Value;
  Check(swap.Action=="lance_walk"&&swap.Phase==0&&swap.Facing==3,"same-kind weapon change remains immediate");
  var rare=new ActionClock();rare.Select(387,false,0,0,7,false,false);
  swap=rare.Select(387,false,576,1,7,false,false).Value;
  Check(swap.Action=="lance_rare_rest"&&swap.Phase==0&&swap.Facing==3,"weapon change preserves existing rest timing");
  var guarded=new ActionClock();guarded.Select(387,false,100,0,7,false,false);
  Check(!guarded.Select(-1,false,101,0,7,false,false).HasValue&&!guarded.Select(1824,false,101,0,7,false,false).HasValue&&
   !guarded.Select(387,false,-1,0,7,false,false).HasValue&&!guarded.Select(387,false,101,-1,7,false,false).HasValue&&
   !guarded.Select(387,false,101,2,7,false,false).HasValue&&!guarded.Select(387,false,101,0,0,false,false).HasValue,
   "invalid slot/tick/weapon/global inputs remain refusals");
  swap=guarded.Select(387,false,102,0,7,false,false).Value;
  Check(swap.Action=="mace_rest"&&swap.Phase==1&&swap.Facing==3,"refused calls leave clock progression intact");
 }
 static ActionClock[] ClockPair()=>new[]{new ActionClock(),new ActionClock()};
 static int ClockWorkload(ActionClock[] clocks,ClockSample[] samples,int rounds)
 {
  int checksum=0;
  for(int n=0;n<rounds;n++)for(int weapon=0;weapon<2;weapon++)for(int i=0;i<samples.Length;i++)
  {
   var s=samples[i];var draw=clocks[weapon].Select(s.Slot,s.Alternate,s.Tick,weapon,7,s.Selected,s.Cheer);
   if(!draw.HasValue)throw new Exception("Measured valid clock route was refused");
   var value=draw.Value;checksum=unchecked(checksum*31+value.Action.Length*17+value.Phase*7+value.Facing);
  }
  return checksum;
 }
 static int ClockStringConcatCalls()
 {
  // Metadata observation is separate from both measured intervals. Struct Draw
  // and nullable constructors are not evidence of a managed heap allocation.
  using(var a=AssemblyDefinition.ReadAssembly(typeof(ActionClock).Assembly.Location))
   return Find(a,"ByzantineCataphractTest.ActionClock").Methods.Single(m=>m.Name=="Select").Body.Instructions.Count(i=>
    i.Operand is MethodReference method&&method.DeclaringType.FullName=="System.String"&&method.Name=="Concat");
 }
 static void ClockAllocationRegression()
 {
  const int warmupRounds=256,measuredRounds=4096;
  var samples=ClockSamples();var allocationClocks=ClockPair();var timingClocks=ClockPair();
  ClockWorkload(allocationClocks,samples,warmupRounds);ClockWorkload(timingClocks,samples,warmupRounds);
  GC.GetAllocatedBytesForCurrentThread();
  long before=GC.GetAllocatedBytesForCurrentThread();
  int allocationChecksum=ClockWorkload(allocationClocks,samples,measuredRounds);
  long allocated=GC.GetAllocatedBytesForCurrentThread()-before;
  // Time is a distinct repetition, with no allocation assertion or console work
  // inside either interval. Timing is reported without a speed threshold.
  long started=System.Diagnostics.Stopwatch.GetTimestamp();
  int timingChecksum=ClockWorkload(timingClocks,samples,measuredRounds);
  long elapsedTicks=System.Diagnostics.Stopwatch.GetTimestamp()-started;
  int concatCalls=ClockStringConcatCalls();string assembly=typeof(ActionClock).Assembly.Location;
  string assemblySha256;
  using(var sha=System.Security.Cryptography.SHA256.Create())
   assemblySha256=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(assembly))).Replace("-","").ToLowerInvariant();
  Console.WriteLine("CLOCK_ALLOCATION "+System.Text.Json.JsonSerializer.Serialize(new{
   schema="cataphract-action-clock-allocation/1",assembly,assemblySha256,runtimeVersion=Environment.Version.ToString(),
   semanticChecksBeforeAllocation=checks,warmupRounds,measuredRounds,invocationsPerInterval=measuredRounds*2*samples.Length,
   allocatedBytes=allocated,allocationPassed=allocated==0,allocationChecksum,timingChecksum,
   timingElapsedTicks=elapsedTicks,timingFrequency=System.Diagnostics.Stopwatch.Frequency,stringConcatCallsInSelect=concatCalls,
   intervalsAreSeparate=true,currentThreadAllocationsOnly=true,
   scope="Actual linked ActionClock; controlled input/tick traces. No Unity/game/cache/renderer calls or FPS claim."}));
  Check(allocationChecksum==timingChecksum,"disjoint clock repetitions retain equivalent results");
  Check(allocated==0,"ActionClock.Select allocated managed memory after warm-up");
 }

 readonly struct RetentionBinding
 {
  internal readonly int Global;internal readonly bool Ghost;
  internal RetentionBinding(int global,bool ghost=false){Global=global;Ghost=ghost;}
 }
 static Dictionary<int,RetentionBinding> RetentionBindings(params RetentionBinding[] rows)
 {
  var bindings=new Dictionary<int,RetentionBinding>();
  for(int i=0;i<rows.Length;i++)bindings.Add(i,rows[i]);
  return bindings;
 }
 static Dictionary<int,ActionClock> RetentionClocks(params int[] globals)
 {
  var clocks=new Dictionary<int,ActionClock>();
  foreach(int global in globals)clocks.Add(global,new ActionClock());
  return clocks;
 }
 // Test-only baseline: the former production cleanup expression. The candidate
 // calls the linked production helper, without a second pruning implementation.
 static void OriginalRetention(Dictionary<int,RetentionBinding> bound,Dictionary<int,ActionClock> clocks)
 {
  var globals=new HashSet<int>(bound.Values.Where(b=>!b.Ghost).Select(b=>b.Global));foreach(int g in clocks.Keys.Where(g=>!globals.Contains(g)).ToArray())clocks.Remove(g);
 }
 static void CurrentRetention(ClockRetention retention,Dictionary<int,RetentionBinding> bound,Dictionary<int,ActionClock> clocks)
 {
  retention.Begin();foreach(var b in bound.Values)if(!b.Ghost)retention.Keep(b.Global);retention.Prune(clocks);
 }
 static void RetentionCase(ClockRetention retention,Dictionary<int,RetentionBinding> bindings,Dictionary<int,ActionClock> original,string name)
 {
  var expected=new Dictionary<int,ActionClock>(original);var actual=new Dictionary<int,ActionClock>(original);
  OriginalRetention(bindings,expected);CurrentRetention(retention,bindings,actual);
  Check(actual.Count==expected.Count,"clock retention count: "+name);
  foreach(var pair in expected)
   Check(actual.TryGetValue(pair.Key,out var clock)&&ReferenceEquals(clock,pair.Value),"clock retention identity: "+name+"/"+pair.Key);
 }
 static int RetentionWorkload(bool baseline,ClockRetention retention,Dictionary<int,RetentionBinding> bindings,
  KeyValuePair<int,ActionClock>[] seed,Dictionary<int,ActionClock> clocks,int rounds)
 {
  int checksum=0;
  for(int round=0;round<rounds;round++)
  {
   // Reinsert preallocated clocks so every pass includes real stale removals.
   // This common fixture setup is measured in both paths; capacity is warmed.
   clocks.Clear();foreach(var pair in seed)clocks.Add(pair.Key,pair.Value);
   if(baseline)OriginalRetention(bindings,clocks);else CurrentRetention(retention,bindings,clocks);
   int keySum=0;foreach(int global in clocks.Keys)keySum=unchecked(keySum+global);
   checksum=unchecked(checksum*31+clocks.Count*17+keySum);
  }
  return checksum;
 }
 static void RetentionMeasurement(string name,Dictionary<int,RetentionBinding> bindings,Dictionary<int,ActionClock> clocks,int rounds)
 {
  const int warmupRounds=32;
  var seed=clocks.ToArray();var oldAllocation=new Dictionary<int,ActionClock>();var newAllocation=new Dictionary<int,ActionClock>();
  var oldTiming=new Dictionary<int,ActionClock>();var newTiming=new Dictionary<int,ActionClock>();
  var allocationRetention=new ClockRetention();var timingRetention=new ClockRetention();
  RetentionWorkload(true,null,bindings,seed,oldAllocation,warmupRounds);
  RetentionWorkload(false,allocationRetention,bindings,seed,newAllocation,warmupRounds);
  RetentionWorkload(true,null,bindings,seed,oldTiming,warmupRounds);
  RetentionWorkload(false,timingRetention,bindings,seed,newTiming,warmupRounds);
  GC.GetAllocatedBytesForCurrentThread();
  long before=GC.GetAllocatedBytesForCurrentThread();
  int oldAllocationChecksum=RetentionWorkload(true,null,bindings,seed,oldAllocation,rounds);
  long oldBytes=GC.GetAllocatedBytesForCurrentThread()-before;
  before=GC.GetAllocatedBytesForCurrentThread();
  int newAllocationChecksum=RetentionWorkload(false,allocationRetention,bindings,seed,newAllocation,rounds);
  long newBytes=GC.GetAllocatedBytesForCurrentThread()-before;
  // Timing repetitions are separate from allocation repetitions. There is no
  // console, metadata inspection or setup allocation inside a measured interval.
  long started=System.Diagnostics.Stopwatch.GetTimestamp();
  int oldTimingChecksum=RetentionWorkload(true,null,bindings,seed,oldTiming,rounds);
  long oldTicks=System.Diagnostics.Stopwatch.GetTimestamp()-started;
  started=System.Diagnostics.Stopwatch.GetTimestamp();
  int newTimingChecksum=RetentionWorkload(false,timingRetention,bindings,seed,newTiming,rounds);
  long newTicks=System.Diagnostics.Stopwatch.GetTimestamp()-started;
  Console.WriteLine("CLOCK_RETENTION "+System.Text.Json.JsonSerializer.Serialize(new{
   schema="cataphract-clock-retention/1",name,runtimeVersion=Environment.Version.ToString(),
   bindings=bindings.Count,seedClocks=seed.Length,warmupRounds,measuredRounds=rounds,
   baselineAllocatedBytes=oldBytes,candidateAllocatedBytes=newBytes,oldAllocationChecksum,newAllocationChecksum,
   oldTimingChecksum,newTimingChecksum,baselineTimingTicks=oldTicks,candidateTimingTicks=newTicks,
   timingFrequency=System.Diagnostics.Stopwatch.Frequency,intervalsAreSeparate=true,currentThreadAllocationsOnly=true,
   scope="Former LINQ expression versus actual linked ClockRetention with caller-shaped ghost/global projection; common preallocated dictionary reseeding included. No Unity/native/render/cache/FPS claim."}));
  Check(oldAllocationChecksum==newAllocationChecksum&&oldTimingChecksum==newTimingChecksum&&oldAllocationChecksum==oldTimingChecksum,
   "clock retention measured results agree: "+name);
  Check(oldBytes>0,"former clock retention allocation remains observable: "+name);
  Check(newBytes==0,"clock retention allocates no managed memory after capacity warm-up: "+name);
 }
 static void ClockRetentionRegression()
 {
  int existingChecks=checks;var retention=new ClockRetention();
  var empty=RetentionBindings();var ghost=RetentionBindings(new RetentionBinding(7,true));
  var duplicates=RetentionBindings(new RetentionBinding(7),new RetentionBinding(7),new RetentionBinding(8,true));
  RetentionCase(retention,empty,RetentionClocks(),"empty");
  RetentionCase(retention,empty,RetentionClocks(7,8),"no bindings removes all stale clocks");
  RetentionCase(retention,ghost,RetentionClocks(7,8),"ghosts do not retain clocks");
  RetentionCase(retention,duplicates,RetentionClocks(7,8,9),"duplicate live globals retain one original clock");
  RetentionCase(retention,RetentionBindings(new RetentionBinding(0),new RetentionBinding(-7),new RetentionBinding(7,true)),
   RetentionClocks(0,-7,7,8),"integer IDs retain former set semantics");
  RetentionCase(retention,RetentionBindings(new RetentionBinding(8)),RetentionClocks(7,8),"second pass clears previous keep set");
  RetentionCase(retention,empty,RetentionClocks(8),"empty pass after live pass removes previous global");
  var large=new Dictionary<int,RetentionBinding>();var largeClocks=new Dictionary<int,ActionClock>();
  for(int i=1;i<=10000;i++){large.Add(i,new RetentionBinding(i));largeClocks.Add(i,new ActionClock());}
  large.Add(10001,new RetentionBinding(10000));large.Add(10002,new RetentionBinding(10002,true));
  largeClocks.Add(10001,new ActionClock());largeClocks.Add(10002,new ActionClock());
  RetentionCase(retention,large,largeClocks,"growth to 10000 distinct live IDs with boundary duplicate/ghost/stale");
  RetentionCase(retention,RetentionBindings(new RetentionBinding(10000)),largeClocks,"small second pass after growth");
  RetentionCase(retention,empty,largeClocks,"empty second pass after growth");
  var mixed=new Dictionary<int,RetentionBinding>();var mixedClocks=new Dictionary<int,ActionClock>();
  for(int i=1;i<=256;i++){mixed.Add(i,new RetentionBinding(i,i%4==0));mixedClocks.Add(i,new ActionClock());}
  mixed.Add(257,new RetentionBinding(1));mixedClocks.Add(257,new ActionClock());
  Console.WriteLine("CLOCK_RETENTION_SEMANTICS "+System.Text.Json.JsonSerializer.Serialize(new{
   existingClockAndMetadataChecks=existingChecks,retentionChecks=checks-existingChecks,
   scope="Original LINQ results and exact retained ActionClock instances; no Unity lifecycle execution."}));
  RetentionMeasurement("empty",empty,RetentionClocks(),4096);
  RetentionMeasurement("ghost-only",ghost,RetentionClocks(7,8),4096);
  RetentionMeasurement("duplicate-live-and-stale",duplicates,RetentionClocks(7,8,9),4096);
  RetentionMeasurement("mixed256",mixed,mixedClocks,1024);
  RetentionMeasurement("growth10000",large,largeClocks,32);
 }

 // The expected allocation regression is a managed test failure, not an
 // unhandled CLR fault that can activate desktop error reporting. Both images
 // execute this identical entry and preserve the real exception on stderr.
 static int Main(string[] args)
 {
  try{Run(args);return 0;}
  catch(Exception error){Console.Error.WriteLine(error);return 1;}
 }
 static void Run(string[] args)
 {
  string path=args.Length>0?args[0]:@"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins\ByzantineUnits\ByzantineUnits.dll";
  using(var a=AssemblyDefinition.ReadAssembly(path))Contract(a);
  string managed=Path.GetFullPath(Path.Combine(Path.GetDirectoryName(path),"../../..","Stronghold Crusader Definitive Edition_Data","Managed","Assembly-CSharp.dll"));
  using(var a=AssemblyDefinition.ReadAssembly(managed))Check(Find(a,"EngineInterface").Fields.Any(f=>f.Name=="threadLock"&&f.IsStatic&&f.IsPrivate&&f.FieldType.FullName=="System.Object"),"actual EngineInterface lock contract");
  foreach(string mutation in new[]{"placement","cheerActive","bindings"})using(var a=AssemblyDefinition.ReadAssembly(path))
  {Find(a,"ByzantineUnits.UnitSprites").Fields.Single(f=>f.Name==mutation).Name+="_changed";bool refused=false;try{Contract(a);}catch{refused=true;}Check(refused,"actual metadata mutation refused "+mutation);}
  foreach(int weapon in new[]{0,1})
  {
   for(int facing=0;facing<8;facing++)
   {
    var c=new ActionClock();var first=c.Select(384+facing,false,100,weapon,7,false,false).Value;Check(first.Action==(weapon==0?"mace_rest":"lance_rest")&&first.Phase==0&&first.Facing==facing,"idle eight facings");
    Check(c.Select(384+facing,false,100,weapon,7,false,false).Value.Phase==0,"paused simulation");
    Check(c.Select(384+facing,false,244,weapon,7,false,false).Value.Phase==0,"full idle loop");
    Check(c.Select(384+facing,false,676,weapon,7,false,false).Value.Action.Contains("rare_rest"),"rare fifth idle only");
    Check(!c.Select(384+facing,false,676,weapon,7,true,false).Value.Action.Contains("rare_rest"),"selected no head shake");
    Check(c.Select(384+facing,false,20,weapon,7,false,false).Value.Phase==0,"load/reset clock");
   }
   var gait=new ActionClock();int tick=1;
   for(int cycle=0;cycle<8;cycle++)for(int p=0;p<32;p++)
   {var d=gait.Select((p/2)*8+3,(p&1)==1,tick++,weapon,8,false,false).Value;Check(d.Phase==(cycle%4)*32+p&&d.Facing==3,"full128 gait/alternate/cloth period");}
   var attack=new ActionClock();attack.Select(576,false,0,weapon,2,false,false);
   double length=weapon==0?1.8:2.5;var late=attack.Select(576,false,(int)(length*40)-1,weapon,2,false,false).Value;
   Check(late.Phase==(weapon==0?35:49),"full attack recovery survives native phase reset");
   var death=new ActionClock();death.Select(1440,false,0,weapon,2,false,false);
   Check(death.Select(1631,false,192,weapon,2,false,false).Value.Phase==96,"full death source endpoint");
   Check(death.Select(1631,false,400,weapon,2,false,false).Value.Phase==96,"corpse hold");
   var existing=new ActionClock();Check(existing.Select(1631,false,900,weapon,2,false,false).Value.Phase==96,"existing corpse no replay");
   var cheer=new ActionClock();Check(cheer.Select(384,false,0,weapon,2,false,true).Value.Action.EndsWith("cheer"),"developer cheer");
   Check(cheer.Select(384,false,170,weapon,2,false,false).Value.Phase==85,"cheer complete tail");
  }
  Check(!new ActionClock().Select(384,false,0,0,0,false,false).HasValue,"untagged global rejected");
  Check(!new ActionClock().Select(256,false,0,0,1,false,false).HasValue,"unknown native slots retained");
  ExactClockNames();ClockAllocationRegression();
  ClockRetentionRegression();
  DiagnosticHistoryChecks.Run(Check);
  Console.WriteLine("PASS "+checks+" production clock/retention/diagnostic/private actual-metadata checks; Unity/MonoMod/native lifecycle and actual rendering not exercised by this offline suite.");
 }
}
