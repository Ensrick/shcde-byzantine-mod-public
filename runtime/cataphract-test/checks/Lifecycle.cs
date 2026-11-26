using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using ByzantineCataphractTest;
using ByzantineUnits;
using UnityEngine;
static class Lifecycle
{
 static int n;static void Check(bool ok,string s){if(!ok)throw new Exception(s);n++;}
 static string Hash(string p){using(var h=SHA256.Create())return Convert.ToHexString(h.ComputeHash(File.ReadAllBytes(p))).ToLowerInvariant();}
 static void Assets(string root,bool wrong)
 {
  var actions=new[]{"mace_walk","lance_walk","mace_canter","lance_canter","mace_rest","lance_rest","mace_rare_rest","lance_rare_rest","medium_lance","downward_lance","mace_melee","mace_cheer","lance_cheer","mace_death","mace_arrow_death","lance_death","lance_arrow_death"};
  Directory.CreateDirectory(root);File.WriteAllText(Path.Combine(root,"units.sha256"),wrong?new string('0',64):Hash(typeof(UnitVariant).Assembly.Location));
  File.WriteAllLines(Path.Combine(root,"catalog.tsv"),actions.Select(x=>x+"\t"+(x.Contains("walk")||x.Contains("canter")?128:x.Contains("rest")?72:x.Contains("death")?97:x.Contains("cheer")?90:x=="mace_melee"?36:50)+"\t"+(x.Contains("walk")||x.Contains("canter")?"3.2":x.Contains("rest")?"3.6":x.Contains("death")?"4.8":x.Contains("cheer")?"4.5":x=="mace_melee"?"1.8":"2.5")));
  foreach(var action in actions)
  {
   string dir=Path.Combine(root,action);Directory.CreateDirectory(dir);File.WriteAllBytes(Path.Combine(dir,"page0.png"),new byte[]{1});File.WriteAllBytes(Path.Combine(dir,"page0_m.png"),new byte[]{1});
   int phases=action.Contains("walk")||action.Contains("canter")?128:action.Contains("rest")?72:action.Contains("death")?97:action.Contains("cheer")?90:action=="mace_melee"?36:50;
   File.WriteAllLines(Path.Combine(dir,"frames.tsv"),new[]{"slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu"}.Concat(Enumerable.Range(0,phases*8).Select(i=>i+"\t0\t0\t0\t0\t1\t1\t0\t0\t64")));
  }
  File.WriteAllLines(Path.Combine(root,"sha256.tsv"),Directory.GetFiles(root,"*",SearchOption.AllDirectories).Select(p=>Hash(p)+"\t"+Path.GetRelativePath(root,p).Replace('\\','/')));
 }
 static unsafe (Chimp,SpriteRenderer) Unit(int id,int global,int weapon,bool tagged)
 {
  var r=new SpriteRenderer();var c=new Chimp{objectID=id,sprRenderer=r};UnitSprites.bindings[r]=new UnitSprites.Binding{UnitId=id,Chimp=c};
  if(tagged){UnitSprites.placement.Globals[id]=global;UnitSprites.placement.Appearances[global]=new ByzantineHorse.CataphractAppearance{Weapon=(ByzantineHorse.CataphractWeapon)weapon};}
  IntPtr ptr=Marshal.AllocHGlobal(sizeof(SHCDESE.API.GameUnit));*(SHCDESE.API.GameUnit*)ptr=new SHCDESE.API.GameUnit{r_GlobalId=(uint)global,r_UnitChimp=28,r_ControllableForPlayerId=1};SHCDESE.API.GameUnitManagerAPI.Instance.Units[id]=ptr;return(c,r);
 }
 static void Paint(Chimp c)=>SpriteMapping.SetBodySprite(c.sprRenderer,c.file1,c.image1,c.colour1,c.altFrame1Set,c.chopFeet,c.transparency);
 static unsafe int Main(string[] args)
 {
  try{Run(args);return 0;}
  catch(Exception error){Console.Error.WriteLine(error);return 1;}
 }
 static unsafe void Run(string[] args)
 {
  string mode=args[0],folder=args[1];Directory.CreateDirectory(folder);Assets(Path.Combine(folder,"art"),mode=="hash");var log=new BepInEx.Logging.ManualLogSource();
  if(mode=="missing")File.Delete(Path.Combine(folder,"art","mace_rest","page0.png"));
  bool delay=mode=="delay";if(delay)spriteLoader.instance.spritesLoaded=false;
  Runtime.Begin(log,folder);Runtime.Tick();
  if(mode=="hash"||mode=="missing"){Check(log.Lines.Any(x=>x.Contains("refused")||x.Contains("disabled")),"bad prerequisite refused");Check(MonoMod.RuntimeDetour.Hook.Active==null,"no hook after refusal");}
  else
  {
   if(delay){Check(MonoMod.RuntimeDetour.Hook.Active==null,"delayed readiness inert");spriteLoader.instance.spritesLoaded=true;Runtime.Tick();}
   Check(log.Lines.Any(x=>x.Contains("art-route-ready")),"actual production initialization");
   var (a,ra)=Unit(1,101,0,true);var (b,rb)=Unit(2,102,1,true);var (stock,rs)=Unit(3,103,0,false);
   int before=SpriteMapping.Calls;Paint(a);Check(SpriteMapping.Calls==before+1,"forward exactly once");Paint(b);Paint(stock);
   Check(ra.sprite.name.StartsWith("CAT_TEST_mace_rest_"),"exact saved mace");Check(rb.sprite.name.StartsWith("CAT_TEST_lance_rest_"),"exact saved lance");Check(rs.sprite.name.StartsWith("NATIVE_"),"ordinary Knight retained");
   SHCDESE.API.GameTimeManagerAPI.Instance.Ticks=20;Runtime.Tick();Check(ra.sprite.name.EndsWith("_80"),"simulation source phase");var paused=ra.sprite;Runtime.Tick();Check(ReferenceEquals(paused,ra.sprite),"paused sprite stable");
   ra.sprite=new Sprite{name="ByzantineUnits_body_knight-384"};Camera.Before();Check(ra.sprite.name.StartsWith("CAT_TEST_"),"late legacy repaint repaired");
   var other=new Sprite{name="OTHER_MOD"};ra.sprite=other;Runtime.Tick();Check(ReferenceEquals(ra.sprite,other),"third-party replacement retained");Paint(a);
   ((SHCDESE.API.GameUnit*)SHCDESE.API.GameUnitManagerAPI.Instance.Units[1])->r_ControllableForPlayerId=4;Runtime.Tick();Check(ra.color.r==4,"current owner palette");
   Camera.After();Check(log.Lines.Any(x=>x.Contains("observed-outcome")&&x.Contains("match=True")),"bounded camera assignment evidence");
   UnitSprites.placement.Globals.Remove(1);a.image1=401;a.colour1=7;Runtime.Tick();Check(ra.sprite.name=="NATIVE_400"&&ra.color.r==7,"pooled untagged renderer uses current native request");
   SHCDESE.API.GameTimeManagerAPI.Instance.Ticks=0;Runtime.Tick();Check(rb.sprite.name.EndsWith("_0"),"load tick reset");
   if(mode=="bound") BoundRegressions(log,b,rb);
   if(mode=="observe") ObservationRegressions(log,b,rb);
   foreach(IntPtr ptr in SHCDESE.API.GameUnitManagerAPI.Instance.Units.Values)Marshal.FreeHGlobal(ptr);
  }
  Console.WriteLine("PASS production lifecycle "+mode+" "+n+" checks; Unity/texture/shader/native-store/MonoMod are explicit test doubles, not game acceptance.");
 }


 // This mode drives the actual Base AfterCamera event entry. The reused Camera,
 // inert managed sprite getter and warmed duplicate log path exclude fixture
 // camera construction, painting, native reads and new-sample logging from the
 // allocation interval. Unity visibility/scheduling and real logging remain
 // explicit boundaries; no frame-time or live-game claim follows.
 static int Outcomes(BepInEx.Logging.ManualLogSource log)=>log.Lines.Count(x=>x.StartsWith("[BZSTAT] observed-outcome writer=CataphractTest ",StringComparison.Ordinal));
 static int Readbacks(BepInEx.Logging.ManualLogSource log)=>log.Lines.Count(x=>x.StartsWith("[BZSTAT] readback writer=CataphractTest ",StringComparison.Ordinal));
 static void RepeatAfter(Camera camera,int rounds){for(int i=0;i<rounds;i++)Camera.After(camera);}
 static unsafe void ObservationRegressions(BepInEx.Logging.ManualLogSource log,Chimp chimp,SpriteRenderer renderer)
 {
  const int warmupRounds=512,measuredRounds=4096;
  var camera=new Camera();int initial=Outcomes(log);Check(initial==2,"existing first camera samples both native identities");
  RepeatAfter(camera,warmupRounds);int lines=log.Lines.Count;GC.GetAllocatedBytesForCurrentThread();
  long start=GC.GetAllocatedBytesForCurrentThread();RepeatAfter(camera,measuredRounds);
  long allocated=GC.GetAllocatedBytesForCurrentThread()-start;
  Check(log.Lines.Count==lines&&Outcomes(log)==initial,"duplicate visible samples below64 emit no repeated logs or counters");
  long ticks=System.Diagnostics.Stopwatch.GetTimestamp();RepeatAfter(camera,measuredRounds);ticks=System.Diagnostics.Stopwatch.GetTimestamp()-ticks;
  long controlStart=GC.GetAllocatedBytesForCurrentThread();for(int i=0;i<128;i++){var positive=new byte[64];GC.KeepAlive(positive);}
  long control=GC.GetAllocatedBytesForCurrentThread()-controlStart;Check(control>0,"observation allocation counter positive control");
  Console.WriteLine("OBSERVATION_ALLOCATION "+System.Text.Json.JsonSerializer.Serialize(new{warmupRounds,measuredRounds,visibleUnits=1,allocatedBytes=allocated,positiveControlBytes=control,timingTicks=ticks,timingFrequency=System.Diagnostics.Stopwatch.Frequency,intervalsSeparate=true,candidateDuplicateZeroExpected=true,runtime=Environment.Version.ToString(),assemblySha256=Hash(typeof(Runtime).Assembly.Location),scope="actual Base AfterCamera duplicate branch; no painting/new-sample logging; managed Unity/MonoMod/native leaves; not live-game or FPS proof"}));
  // Match is part of the key; returning to the previous match is a duplicate.
  Sprite expected=renderer.sprite;renderer.sprite=new Sprite{name="OTHER_MOD"};Camera.After(camera);
  Check(Outcomes(log)==initial+1&&log.Lines.Last().Contains("match=False"),"lost assignment admits exactly one distinct sample");
  Camera.After(camera);Check(Outcomes(log)==initial+1,"duplicate lost assignment is suppressed");
  renderer.sprite=expected;Camera.After(camera);Check(Outcomes(log)==initial+1,"returning match reuses original sample");
  // Visibility gates admission, then a new action for the same ID is distinct.
  renderer.isVisible=false;chimp.image1=1;Paint(chimp);Camera.After(camera);
  Check(Outcomes(log)==initial+1,"offscreen new action does not consume sample");
  renderer.isVisible=true;Camera.After(camera);Check(Outcomes(log)==initial+2&&log.Lines.Any(x=>x.Contains("global=102 bank=lance_walk")),"visible new action for same global is distinct");
  var previousCulture=System.Globalization.CultureInfo.CurrentCulture;
  try{var changed=(System.Globalization.CultureInfo)previousCulture.Clone();changed.NumberFormat.NegativeSign="!";System.Globalization.CultureInfo.CurrentCulture=changed;Camera.After(camera);Check(Outcomes(log)==initial+2,"positive global and ordinal action remain duplicate after culture sign change");}
  finally{System.Globalization.CultureInfo.CurrentCulture=previousCulture;}
  var (other,otherRenderer)=Unit(4,104,1,true);Paint(other);Camera.After(camera);
  Check(Outcomes(log)==initial+3&&otherRenderer.sprite.name.StartsWith("CAT_TEST_lance_rest_"),"same action on another global is distinct");
  // Fill through public fixture units only. Do not inspect/mutate the runtime
  // set or prescribe its representation. Overflow units must stay unlogged.
  for(int i=0;i<70;i++){var (next,unused)=Unit(100+i,1000+i,1,true);Paint(next);Camera.After(camera);}
  Check(Outcomes(log)==64&&Readbacks(log)==64,"exact64 paired samples; later identities consume no log slots");
  int cappedLines=log.Lines.Count;renderer.sprite=new Sprite{name="AFTER_CAP"};RepeatAfter(camera,16);
  Check(log.Lines.Count==cappedLines&&Outcomes(log)==64,"cap remains closed for later matches and duplicate cameras");
  Console.WriteLine("OBSERVATION_BEHAVIOR_PASS samples=64 duplicatesBelow64=True matchActionGlobalDistinct=True pairedLogs=True");
  // A genuine old source is expected to fail THIS regression only, after the
  // same behavior/positive-control observations have been recorded. Root owns
  // old/new compilation and comparison; never relax this to an allowance.
  Check(allocated==0,"OBSERVATION_DUPLICATE_ALLOCATION: warmed actual AfterCamera duplicate branch allocated managed bytes");
 }

 // Optional attribution only. A renamed/removed private holder is UNKNOWN,
 // never a behavioral failure. No private identity/field layout is asserted.
 static object DiagnosticState(SpriteRenderer renderer)
 {
  try {var field=typeof(Runtime).GetField("bound",System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic);var map=field?.GetValue(null) as System.Collections.IDictionary;return map==null?null:map[renderer];}
  catch {return null;}
 }
 static bool? DiagnosticSame(object before,object after)=>before==null||after==null?(bool?)null:ReferenceEquals(before,after);
 static void RepeatWarm(Camera first,Camera second,int rounds)
 {for(int i=0;i<rounds;i++){Runtime.Tick();Camera.Before(first);Camera.Before(second);}}
 static void VisibleCat(SpriteRenderer renderer,string action,int tint,string label)
 {Check(renderer.sprite!=null&&renderer.sprite.name.StartsWith("CAT_TEST_"+action+"_")&&renderer.sharedMaterial!=null&&renderer.color.r==tint,label);}
 static unsafe void BoundRegressions(BepInEx.Logging.ManualLogSource log,Chimp chimp,SpriteRenderer renderer)
 {
  const int warmupRounds=512,measuredRounds=2048;
  var first=new Camera();var second=new Camera();RepeatWarm(first,second,warmupRounds);
  object before=DiagnosticState(renderer);Sprite sprite=renderer.sprite;Material material=renderer.sharedMaterial;Color tint=renderer.color;
  int writes=renderer.SpriteWrites;GC.GetAllocatedBytesForCurrentThread();
  long allocationStart=GC.GetAllocatedBytesForCurrentThread();RepeatWarm(first,second,measuredRounds);
  long allocated=GC.GetAllocatedBytesForCurrentThread()-allocationStart;int assignments=renderer.SpriteWrites-writes;
  bool? sameState=DiagnosticSame(before,DiagnosticState(renderer));
  Check(ReferenceEquals(sprite,renderer.sprite)&&ReferenceEquals(material,renderer.sharedMaterial)&&tint.r==renderer.color.r,"paused warm visible output stable");
  long ticks=System.Diagnostics.Stopwatch.GetTimestamp();RepeatWarm(first,second,measuredRounds);ticks=System.Diagnostics.Stopwatch.GetTimestamp()-ticks;
  long controlStart=GC.GetAllocatedBytesForCurrentThread();for(int i=0;i<512;i++){var positive=new byte[64];GC.KeepAlive(positive);}
  long control=GC.GetAllocatedBytesForCurrentThread()-controlStart;Check(control>0,"allocation counter positive control");
  Console.WriteLine("BOUND_ALLOCATION "+System.Text.Json.JsonSerializer.Serialize(new{warmupRounds,measuredRounds,callbacksPerRound=3,observedSpriteAssignments=assignments,allocatedBytes=allocated,positiveControlBytes=control,timingTicks=ticks,timingFrequency=System.Diagnostics.Stopwatch.Frequency,intervalsSeparate=true,privateStateIdentityDiagnosticOnly=sameState,totalZeroExpected=false,runtime=Environment.Version.ToString(),assemblySha256=Hash(typeof(Runtime).Assembly.Location),scope="actual Base Runtime; managed Unity/native/MonoMod leaves; compare genuine old/new bytes outside fixture; no game/FPS claim"}));
  // Distinct cameras in the SAME simulation tick must repair separate repaints.
  renderer.sprite=new Sprite{name="ByzantineUnits_body_knight-384"};Camera.Before(first);VisibleCat(renderer,"lance_rest",1,"first same-tick camera repairs native repaint");
  renderer.sprite=new Sprite{name="ByzantineUnits_body_knight-384"};Camera.Before(second);VisibleCat(renderer,"lance_rest",1,"second same-tick camera still repairs native repaint");
  // Use the existing public stub store to change a native association/owner.
  int oldGlobal=UnitSprites.placement.Globals[chimp.objectID],nextGlobal=oldGlobal+1000;
  UnitSprites.placement.Globals[chimp.objectID]=nextGlobal;UnitSprites.placement.Appearances[nextGlobal]=new ByzantineHorse.CataphractAppearance{Weapon=ByzantineHorse.CataphractWeapon.Lance};
  var native=(SHCDESE.API.GameUnit*)SHCDESE.API.GameUnitManagerAPI.Instance.Units[chimp.objectID];native->r_GlobalId=(uint)nextGlobal;native->r_ControllableForPlayerId=5;
  int forward=SpriteMapping.Calls;Paint(chimp);Check(SpriteMapping.Calls==forward+1,"generation change forwards original exactly once");VisibleCat(renderer,"lance_rest",5,"new native generation and owner draw current art/tint");
  // Two renderer slots can share immutable art but each follows current input.
  var secondary=new SpriteRenderer();chimp.sprRenderer2=secondary;chimp.file2=44;chimp.image2=385;chimp.colour2=3;
  UnitSprites.bindings[secondary]=new UnitSprites.Binding{UnitId=chimp.objectID,Chimp=chimp};
  SpriteMapping.SetBodySprite(secondary,44,385,3,false,0,0);VisibleCat(secondary,"lance_rest",5,"secondary renderer draws current association");
  UnitSprites.bindings.Remove(secondary);chimp.sprRenderer2=null;Runtime.Tick();Check(secondary.sprite==null&&secondary.sharedMaterial==null,"invalidated binding clears orphan renderer");
  chimp.sprRenderer2=secondary;UnitSprites.bindings[secondary]=new UnitSprites.Binding{UnitId=chimp.objectID,Chimp=chimp};SpriteMapping.SetBodySprite(secondary,44,385,3,false,0,0);VisibleCat(secondary,"lance_rest",5,"rebound renderer draws current art");
  UnitSprites.bindings.Remove(secondary);chimp.sprRenderer2=null;Runtime.Tick();
  // Native binding invalidation is modeled; original Unity Destroy is a no-op.
  // This deliberately claims no Unity fake-null or real destruction coverage.
  UnitSprites.placement.Globals.Remove(chimp.objectID);Runtime.Tick();Check(renderer.sprite.name=="NATIVE_"+(chimp.image1-1)&&renderer.color.r==chimp.colour1,"untagging restores current native request");
  UnitSprites.placement.Globals[chimp.objectID]=nextGlobal;Paint(chimp);VisibleCat(renderer,"lance_rest",5,"tagged rebind returns to current art");
  // Controlled setter reentry uses actual Runtime.Tick with the public stub
  // tag temporarily absent. No private runtime dictionary is touched by tests.
  bool setterReentered=false;
  renderer.AfterSpriteSet=(r,value)=>{if(value!=null&&value.name.StartsWith("CAT_TEST_")){r.AfterSpriteSet=null;UnitSprites.placement.Globals.Remove(chimp.objectID);Runtime.Tick();UnitSprites.placement.Globals[chimp.objectID]=nextGlobal;setterReentered=true;}};
  Paint(chimp);Check(setterReentered,"renderer setter reentry actually ran");Camera.Before(first);VisibleCat(renderer,"lance_rest",5,"later same-frame camera repairs after setter reentry");
  // The final getter can also reenter and invalidate an association; the
  // observable contract remains correct rendering at the later camera.
  int removalGets=0;bool getterReentered=false;
  renderer.BeforeSpriteGet=r=>{if(++removalGets==2){r.BeforeSpriteGet=null;UnitSprites.placement.Globals.Remove(chimp.objectID);Runtime.Tick();UnitSprites.placement.Globals[chimp.objectID]=nextGlobal;getterReentered=true;}};
  Paint(chimp);Check(getterReentered,"final getter reentry actually ran");Camera.Before(second);VisibleCat(renderer,"lance_rest",5,"later same-frame camera repairs after getter reentry");
  // Ghost and live role changes remain visible behavior, not object identity.
  renderer.name="cursor";UnitSprites.placement.ArmedVariant=new UnitVariant{Key="byzantine:cataphract"};Paint(chimp);VisibleCat(renderer,"mace_rest",chimp.colour1,"real to ghost uses editor art/tint");
  renderer.name=null;UnitSprites.placement.ArmedVariant=null;Paint(chimp);VisibleCat(renderer,"lance_rest",5,"ghost to real uses current unit appearance");
  // Successful same-association getter reentry must retain the camera's
  // captured observation. It returns the newly drawn sprite S1 while that
  // observation still compares against its captured S0; no private holder
  // identity/layout is tested. Real Unity getter reentry remains unqualified.
  Camera.After(first);int cameraLines=log.Lines.Count;Sprite priorCameraSprite=renderer.sprite;bool cameraReentered=false;
  renderer.BeforeSpriteGet=r=>{r.BeforeSpriteGet=null;SHCDESE.API.GameTimeManagerAPI.Instance.Ticks+=4;Runtime.Tick();cameraReentered=true;};
  Camera.After(first);Check(cameraReentered&&!ReferenceEquals(priorCameraSprite,renderer.sprite),"successful camera getter reentry draws a later source phase");
  Check(log.Lines.Skip(cameraLines).Any(x=>x.Contains("observed-outcome")&&x.Contains("global="+nextGlobal+" ")&&x.Contains("match=False")),"camera compares against its captured pre-reentry frame");
  // Last: one-shot final getter failure must execute normal failure cleanup.
  int gets=0;bool threw=false;renderer.BeforeSpriteGet=r=>{if(++gets==2){r.BeforeSpriteGet=null;threw=true;throw new InvalidOperationException("controlled final getter failure");}};
  Paint(chimp);Check(threw,"final publication getter failure actually injected");
  Check(MonoMod.RuntimeDetour.Hook.Active==null,"production failure disposes native hook");
  Check(renderer.sprite.name=="ByzantineUnits_body_knight-"+(chimp.image1-1)&&renderer.color.r==chimp.colour1,"failure restores current original request");
  Sprite stopped=renderer.sprite;Material stoppedMaterial=renderer.sharedMaterial;int stoppedWrites=renderer.SpriteWrites;Camera.Before(first);Camera.Before(second);
  Check(ReferenceEquals(stopped,renderer.sprite)&&ReferenceEquals(stoppedMaterial,renderer.sharedMaterial)&&renderer.SpriteWrites==stoppedWrites,"deactivated cameras do not repaint");
  Console.WriteLine("BOUND_BEHAVIOR_PASS privateIdentityIsNotAcceptance=True allocationComparisonPendingRoot=True");
 }
}
